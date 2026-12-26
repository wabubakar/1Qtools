#!/usr/bin/env python3
"""1QTools Daily Bot Test Agent (by 1QUANT).

A real QA bot for 1QTools, running on a daily systemd timer for a
30-day programme (owner can pause / restart the 30 days from Admin).

Every run it behaves like a careful visitor + tester:
  1. Opens https://1qtools.com/ DIRECTLY (never via 1quant.dev first),
     then every tool page, category
     pages, privacy/about/terms, sitemap, ads.txt) and checks status,
     title, canonical and response time. Low concurrency, one pass a
     day — it is a test bot, not traffic/load/fake users.
  2. Checks every tool in app.js has a working render function and a
     generated SEO page with the right name/canonical/script.
  3. Runs the real app.js logic in Node with a DOM stub (tool list,
     slug uniqueness, render coverage, escaping, byte formatting,
     text-to-PDF generation, keyword frequency) plus `node --check`.
  4. Checks assets (style.css, vendor libraries), internal links,
     sitemap coverage and that no internal word leaks on public pages.
  5. Design Audit (approval mode): renders every tool
     like a user and scores its design. Auto-redesign is
     OFF by owner order (2026-12-23): findings are only
     logged as "Waiting for approval" and the design
     changes only after the owner approves.
  6. Writes a scored report + history, and a de-duplicated Bug Log:
     a failing check becomes an open bug with first/last seen + count;
     when it passes again the bug is marked fixed automatically.

User browser errors (window.onerror beacon from app.js) are recorded
via record_user_error() into the same Admin Bug Log section.

Honest limits: tools run in the visitor's browser, so the bot cannot
click through camera/mic/file flows on a real phone; it verifies the
pages, code and core logic those flows depend on. No fake visitors,
no ad clicks, no registration, no third-party site is touched.
"""
import datetime, hashlib, html, json, os, pathlib, re, shutil, subprocess
import threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

BASE = os.environ.get("BOT_BASE", "https://1qtools.com")
DATA = pathlib.Path(os.environ.get("ADS_DATA", "/opt/quanttools-ads"))
WEB = pathlib.Path(os.environ.get("ADS_WEB", "/var/www/quanttools"))
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
PROGRAMME_DAYS = 30
UA = "1QToolsBot/1.0 (+https://1qtools.com/ daily QA test)"
_lock = threading.Lock()
_err_lock = threading.Lock()
_err_hits = {}  # ip -> [timestamps] (in-memory rate limit for beacons)


def now_ist():
    return datetime.datetime.now(IST)


def today_ist():
    return now_ist().date()


def load_json(name, default):
    try:
        return json.loads((DATA / name).read_text())
    except Exception:
        return default


def save_json(name, obj):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = DATA / (name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1))
    os.chmod(tmp, 0o600)
    tmp.replace(DATA / name)


# ---------------- programme state (30 days) ----------------

def get_state():
    st = load_json("bot-state.json", {})
    if not st.get("started_on"):
        st = restart_programme()
    return st


def restart_programme():
    start = today_ist()
    st = {"started_on": start.isoformat(),
          "ends_on": (start + datetime.timedelta(days=PROGRAMME_DAYS - 1)).isoformat(),
          "days": PROGRAMME_DAYS, "paused": False, "runs": 0,
          "last_run_at": "", "last_run_date": ""}
    save_json("bot-state.json", st)
    return st


def set_paused(paused):
    st = get_state(); st["paused"] = bool(paused)
    save_json("bot-state.json", st)
    return st


def programme_status(st=None):
    st = st or get_state()
    start = datetime.date.fromisoformat(st["started_on"])
    end = datetime.date.fromisoformat(st["ends_on"])
    today = today_ist()
    day = (today - start).days + 1
    if today > end:
        phase, day = "completed", st.get("days", PROGRAMME_DAYS)
    elif st.get("paused"):
        phase = "paused"
    elif today < start:
        phase, day = "scheduled", 0
    else:
        phase = "running"
    return {"phase": phase, "day": max(0, min(day, st.get("days", PROGRAMME_DAYS))),
            "days": st.get("days", PROGRAMME_DAYS),
            "started_on": st["started_on"], "ends_on": st["ends_on"],
            "runs": st.get("runs", 0), "last_run_at": st.get("last_run_at", "")}


# ---------------- user error beacon ----------------

def record_user_error(payload, ip=""):
    """Store a sanitised browser error from a real visitor. Returns True if kept."""
    now = time.time()
    with _err_lock:
        hits = [t for t in _err_hits.get(ip, []) if t > now - 3600]
        if len(hits) >= 20:
            return False
        hits.append(now); _err_hits[ip] = hits
        msg = re.sub(r"\s+", " ", str(payload.get("message", "")))[:300].strip()
        url = str(payload.get("url", ""))[:200].strip()
        tool = re.sub(r"[^a-z0-9-]", "", str(payload.get("tool", ""))[:60])
        if not msg or len(msg) < 4:
            return False
        low = msg.lower()
        # Third-party / browser noise is not a 1QTools bug.
        if any(s in low for s in ("googlesyndication", "adsbygoogle", "doubleclick",
                                  "resizeobserver loop", "script error")):
            return False
        if url and not url.startswith("/tools"):
            return False
        key = hashlib.sha256((msg + "|" + url).encode()).hexdigest()[:16]
        errors = load_json("bot-user-errors.json", [])
        stamp = now_ist().strftime("%Y-%m-%d %H:%M IST")
        for e in errors:
            if e.get("key") == key:
                e["count"] = e.get("count", 1) + 1
                e["last_seen"] = stamp
                save_json("bot-user-errors.json", errors)
                return True
        errors.insert(0, {"key": key, "message": msg, "url": url, "tool": tool,
                          "count": 1, "first_seen": stamp, "last_seen": stamp})
        save_json("bot-user-errors.json", errors[:200])
        return True


def get_user_errors():
    return load_json("bot-user-errors.json", [])


def clear_user_errors():
    save_json("bot-user-errors.json", [])


# ---------------- test helpers ----------------

# Renamed tools keep their original URL slug (must match app.js/seo_agent).
SLUG_OVERRIDES = {"summarize": "ai-text-summarizer", "sentiment": "ai-sentiment-analyzer",
                  "keywords": "ai-keyword-extractor", "imganalyze": "ai-image-analyzer",
                  "resume": "ai-resume-builder", "enhance": "ai-photo-enhancer"}

def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("&", " and ")).strip("-")


def parse_tools(app_js):
    tools = []
    for m in re.finditer(r'\{id:"([^"]+)",cat:"([^"]+)",icon:"[^"]*",name:"([^"]+)",desc:"([^"]+)"', app_js):
        tools.append({"id": m.group(1), "cat": m.group(2), "name": m.group(3),
                      "desc": m.group(4),
                      "slug": SLUG_OVERRIDES.get(m.group(1), slugify(m.group(3)))})
    cats = []
    m = re.search(r"const CATS=\{([^}]+)\}", app_js)
    if m:
        cats = re.findall(r'(\w+):"', m.group(1))
    return cats, tools


def http_get(url, timeout=12):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read(600_000).decode("utf-8", "replace")
            return r.status, body, int((time.time() - t0) * 1000), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, "", int((time.time() - t0) * 1000), {}
    except Exception as e:
        return 0, str(e)[:200], int((time.time() - t0) * 1000), {}


NODE_TEST = r"""
const fs=require('fs');
function ctx2d(){return new Proxy({canvas:{width:300,height:150}},
  {get:(t,p)=>p in t?t[p]:(()=>{}),set:()=>true})}
function el(){const e={children:[],dataset:{},style:{setProperty(){},removeProperty(){}},
classList:{add(){},remove(){},toggle(){},contains:()=>false},
hidden:false,value:'',textContent:'',_html:'',addEventListener(){},focus(){},click(){},
remove(){},appendChild(){},setAttribute(){},getAttribute:()=>null,getContext:()=>ctx2d(),
getBoundingClientRect:()=>({width:300,height:200,left:0,top:0,right:300,bottom:200}),
querySelector(sel){const m=/^#([\w-]+)$/.exec(sel||'');const c=el();
  if(m&&e._html){const tag=new RegExp('id="'+m[1]+'"[^>]*').exec(e._html);
    if(tag){const v=/value="([^"]*)"/.exec(tag[0]);if(v)c.value=v[1];
      const after=e._html.slice(tag.index,tag.index+700);
      const opt=/<option[^>]*selected[^>]*>([^<]*)</.exec(after)||/<option[^>]*>([^<]*)</.exec(after);
      if(opt&&!v)c.value=opt[1];}}
  return c},
querySelectorAll:()=>[]};
Object.defineProperty(e,'innerHTML',{get:()=>e._html,set:v=>{e._html=String(v)}});return e}
global.document={querySelector:()=>el(),querySelectorAll:()=>[],createElement:()=>el(),body:el(),title:'',addEventListener(){}};
global.window={addEventListener(){},scrollTo(){},scrollY:0,innerWidth:390,innerHeight:800,devicePixelRatio:2,
location:{pathname:'/tools/',hash:'',search:''},matchMedia:()=>({matches:false,addEventListener(){}})};
global.requestAnimationFrame=cb=>cb();
global.setInterval=()=>0;global.clearInterval=()=>{};global.setTimeout=()=>0;global.clearTimeout=()=>{};
global.location=window.location;global.history={pushState(){},replaceState(){}};
global.navigator={userAgent:'1QToolsBot'};global.localStorage={getItem:()=>null,setItem(){},removeItem(){}};global.sessionStorage=global.localStorage;
global.Blob=class{constructor(parts){this.size=(parts||[]).reduce((n,x)=>n+(x&&x.length?x.length:String(x).length),0)}};
global.Image=class{};global.FileReader=class{};global.AudioContext=class{};
try{URL.createObjectURL=()=>'blob:bot';URL.revokeObjectURL=()=>{}}catch(e){}
let code=fs.readFileSync(process.argv[2],'utf8');
code+='\n;global.__T={TOOLS,RENDER,slugOf,bySlug,fmtBytes,esc,buildTextPdf,wordFreq,cardHTML,setDrawer,updateHeader,shareRowHTML};';
eval(code);
const T=global.__T,out=[];const chk=(n,c)=>out.push({n,ok:!!c});
chk('logic: tool list loaded ('+T.TOOLS.length+' tools)',T.TOOLS.length>=50);
chk('logic: every tool has render function',T.TOOLS.every(t=>typeof T.RENDER[t.id]==='function'));
chk('logic: tool URLs unique',new Set(T.TOOLS.map(T.slugOf)).size===T.TOOLS.length);
chk('logic: slug lookup round-trip',T.TOOLS.every(t=>T.bySlug(T.slugOf(t)).id===t.id));
chk('logic: byte formatting',T.fmtBytes(2048)==='2.0 KB'&&T.fmtBytes(500)==='500 B');
chk('logic: HTML escaping',T.esc('<a href="x">')==='&lt;a href=&quot;x&quot;&gt;');
try{const sh=T.shareRowHTML('AI Chat','https://1qtools.com/tools/ai-chat/');
chk('logic: share row links canonical URL',sh.includes('https://wa.me/?text=AI%20Chat%20https%3A%2F%2F1qtools.com%2Ftools%2Fai-chat%2F')&&sh.includes('t.me/share/url')&&sh.includes('x.com/intent/post')&&sh.includes('facebook.com/sharer')&&sh.includes('data-share-copy'));}catch(e){chk('logic: share row ('+e.message+')',false)}
chk('logic: compact tool card',/card-main/.test(T.cardHTML(T.TOOLS[0]))&&/card-arrow/.test(T.cardHTML(T.TOOLS[0])));
try{T.setDrawer(true);T.setDrawer(false);window.scrollY=200;T.updateHeader();chk('logic: side menu + scroll header',true);}catch(e){chk('logic: side menu + scroll header ('+e.message+')',false)}
try{const p=T.buildTextPdf(['Hello 1QTools','Invoice test'],'Test');
chk('logic: text-to-PDF generates file',!!p&&p.size>200);}catch(e){chk('logic: text-to-PDF ('+e.message+')',false)}
try{const f=T.wordFreq('hotel hotel room booking hotel');
chk('logic: keyword frequency',JSON.stringify(f).includes('hotel'));}catch(e){chk('logic: keyword frequency',false)}
const renders=[];
for(const t of T.TOOLS){const body=el();let ok=true,err='',h='';
  try{T.RENDER[t.id](body);h=body.innerHTML||''}catch(e){ok=false;err=String(e&&e.message||e).slice(0,160)}
  renders.push({id:t.id,ok,err,len:h.length,
    btn:/class="btn|btn gold|btn ghost/.test(h),
    input:/<input|<textarea|<select|class="drop|chat-input/.test(h),
    label:/label class="f"|aria-label|placeholder=/.test(h),
    result:/class="result|class="kv|preview|id="out|chat-box|class="work/.test(h),
    inline:(h.match(/style="/g)||[]).length});}
const renderedOk=renders.filter(r=>r.ok).length;
chk('logic: bot opened every tool ('+renderedOk+'/'+T.TOOLS.length+' rendered)',renderedOk===T.TOOLS.length);
console.log(JSON.stringify({checks:out,renders}));
"""


def node_checks(app_js_path):
    node = shutil.which("node")
    if not node:
        return ([{"tool": "core", "check": "node available", "ok": False,
                  "detail": "node not found on server"}], [])
    results = []
    r = subprocess.run([node, "--check", str(app_js_path)],
                       capture_output=True, text=True, timeout=60)
    results.append({"tool": "core", "check": "app.js syntax (node --check)",
                    "ok": r.returncode == 0,
                    "detail": (r.stderr or "syntax OK")[:300]})
    test_file = DATA / "bot-node-test.js"
    DATA.mkdir(parents=True, exist_ok=True)
    test_file.write_text(NODE_TEST)
    try:
        r = subprocess.run([node, str(test_file), str(app_js_path)],
                           capture_output=True, text=True, timeout=60)
        payload = json.loads(r.stdout.strip().splitlines()[-1])
        items = payload.get("checks", []) if isinstance(payload, dict) else payload
        renders = payload.get("renders", []) if isinstance(payload, dict) else []
        for item in items:
            results.append({"tool": "core", "check": item["n"], "ok": bool(item["ok"]),
                            "detail": "pass" if item["ok"] else "FAILED"})
        return results, renders
    except Exception as e:
        results.append({"tool": "core", "check": "logic tests run", "ok": False,
                        "detail": str(e)[:300]})
    return results, []



# ---------------- design audit (approval mode) ----------------
# The bot uses every tool (renders it) and judges the design
# like a user would. Owner order 2026-12-23: it must NEVER
# redesign by itself — findings go to the Design Log as
# "Waiting for approval" and CSS changes only after the
# owner approves.

DESIGN_START = "/* BOT-DESIGN-REDESIGN:START"
DESIGN_END = "/* BOT-DESIGN-REDESIGN:END */"

# Suggested-fix reference, keyed by audit issue code. Kept so the
# Design Log can name the fix a human would apply after approval;
# the bot itself never applies these.
DESIGN_SUGGESTED_FIX_CSS = {
    "tap-targets": (
        ".chip,.chat-chip{min-height:44px}"
        ".chat-copy{min-height:44px;padding:9px 15px}"
        ".footer-col a{min-height:44px}"
        ".resume-chiprow button,.resume-chiprow span{min-height:44px}"
    ),
    "card-readability": (
        ".card h3{font-size:16px;overflow-wrap:anywhere}"
        ".card p{font-size:13px;line-height:1.5;overflow-wrap:anywhere}"
        ".card .cat{font-size:10.5px}"
    ),
    "overflow-guard": (
        ".row>*{min-width:0}"
        ".tool-body img,.tool-body video,.tool-body canvas{max-width:100%;height:auto}"
        ".result,.filelist b,.tool-head h1,.tool-head p{overflow-wrap:anywhere}"
        ".tool-body table{display:block;max-width:100%;overflow-x:auto}"
        ".kv{grid-template-columns:repeat(auto-fit,minmax(min(140px,100%),1fr))}"
    ),
    "phone-actions": (
        "@media(max-width:560px){"
        ".btnrow .btn{flex:1 1 100%;min-width:0}"
        ".chat-actions .chat-mini{flex:1 1 42%}"
        ".drop{padding:30px 14px}"
        ".tool-head{gap:13px}"
        ".hero{padding-top:20px}"
        "}"
    ),
    "input-comfort": (
        "input[type=text],input[type=number],input[type=date],input[type=email],"
        "input[type=tel],select{min-height:50px}"
        "label.f{font-size:14.5px}"
    ),
    "focus-visibility": (
        "a:focus-visible,button:focus-visible,input:focus-visible,"
        "select:focus-visible,textarea:focus-visible,[tabindex]:focus-visible"
        "{outline:2px solid rgba(103,232,249,.95);outline-offset:3px}"
    ),
    "motion-safety": (
        "@media(prefers-reduced-motion:reduce){"
        "*,*::before,*::after{animation-duration:.01ms!important;"
        "transition-duration:.01ms!important}}"
    ),
    "phone-grid": (
        "@media(max-width:640px){"
        ".grid,.grid.small,.all-tools ul,.seo-content .seo-tool-links"
        "{grid-template-columns:repeat(2,1fr)}"
        ".chips{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none}"
        "}"
    ),
    "glass-polish": (
        ".tool-body{border-radius:24px}"
        ".card{border-radius:18px}"
        ".result{border-radius:16px}"
    ),
}


# Owner order 2026-12-23: auto-redesign is permanently OFF. The bot only
# audits and logs findings as "Waiting for approval"; a design change
# happens only after the owner approves it. There is no switch that can
# turn self-redesign back on from Admin.
SUGGESTED_FIX_TEXT = {
    "tap-targets": "Make chips, copy buttons and footer links at least 44px tall so they are easy to tap on a phone.",
    "card-readability": "Increase tool card text to 13px+ with comfortable line height.",
    "overflow-guard": "Add overflow guards so rows, media and tables never spill off a phone screen.",
    "phone-actions": "Make primary buttons full-width tap targets on phone screens.",
    "input-comfort": "Give inputs and selects a comfortable 50px height and larger labels.",
    "primary-button": "Make the primary button at least 48px tall.",
    "contrast": "Darken/lighten muted text until contrast is at least 4.5:1.",
    "focus-visibility": "Show a clear focus outline for keyboard users.",
    "motion-safety": "Respect prefers-reduced-motion: calm animations for those users.",
    "phone-grid": "Keep tools in a compact 2-column grid on phone.",
    "liquid-glass": "Restore the liquid glass design layer (background drift + ripple).",
    "scroll-header": "Restore the scroll-hide header with the side menu button.",
    "glass-polish": "Restore rounded glass corners on tool panels and cards.",
    "tool-design": "Improve this tool page: clear primary button, labelled input, and a visible result area.",
}


def design_config():
    # Always approval mode, whatever an old config file says.
    return {"auto_redesign": False, "mode": "approval",
            "status": "Waiting for approval"}


def set_auto_redesign(enabled):
    # Kept for old Admin forms: the request is recorded as OFF, always.
    save_json("bot-design.json",
              {"auto_redesign": False, "mode": "approval"})
    return design_config()


def get_design():
    return load_json("bot-design-report.json", {})


def get_redesign_log():
    """Past auto-redesigns from before the owner stopped the bot."""
    return load_json("bot-redesign-log.json", [])


def get_design_log():
    """Design findings waiting for owner approval (newest first)."""
    return load_json("bot-design-log.json", [])


def log_design_findings(before):
    """Log real audit findings for owner approval. No design change."""
    issues = before.get("issues") or []
    stamp = now_ist().strftime("%Y-%m-%d %H:%M IST")
    entries = []
    for i in issues:
        entries.append({
            "where": i.get("tool", "site design"),
            "code": i.get("code", ""),
            "what_is_wrong": i.get("message", ""),
            "suggested_fix": SUGGESTED_FIX_TEXT.get(
                i.get("code", ""),
                "Review this area and improve it after owner approval."),
        })
    entry = {
        "run_at": stamp,
        "last_seen": stamp,
        "count": 1,
        "score": before.get("score"),
        "grade": before.get("grade"),
        "global_score": before.get("global_score"),
        "tool_avg": before.get("tool_avg"),
        "status": ("Waiting for approval" if entries
                   else "No design issue found"),
        "issues": entries,
    }
    log = get_design_log()
    sig = json.dumps(entries, sort_keys=True)
    if log and json.dumps(log[0].get("issues") or [],
                          sort_keys=True) == sig:
        log[0]["last_seen"] = stamp
        log[0]["count"] = log[0].get("count", 1) + 1
        log[0]["score"] = entry["score"]
        log[0]["grade"] = entry["grade"]
    else:
        log.insert(0, entry)
    save_json("bot-design-log.json", log[:30])
    return entry


def _css_last_px(css, selector, prop):
    """Last declared px value for selector{prop:...} (later rules win,
    selector may be one entry in a comma-separated selector list)."""
    found = None
    for selectors, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        if selector in [x.strip() for x in selectors.split(",")]:
            m = re.search(re.escape(prop) + r"\s*:\s*([\d.]+)px", body)
            if m:
                found = float(m.group(1))
    return found


def _contrast_ratio(fg, bg):
    def lum(hexv):
        hexv = hexv.lstrip("#")
        rgb = [int(hexv[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        rgb = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
               for c in rgb]
        return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    try:
        l1, l2 = lum(fg), lum(bg)
        hi, lo = max(l1, l2), min(l1, l2)
        return round((hi + 0.05) / (lo + 0.05), 2)
    except Exception:
        return 0


def _render_segments(app_js):
    """RENDER.<id> source segment (controls live here for file tools)."""
    segs = {}
    hits = list(re.finditer(r"RENDER\.([a-z0-9]+)\s*=", app_js))
    for i, m in enumerate(hits):
        end = hits[i + 1].start() if i + 1 < len(hits) else len(app_js)
        segs[m.group(1)] = app_js[m.start():min(end, m.start() + 9000)]
    return segs


def design_audit(app_js, style_css, tools, renders):
    """Score the design overall and per tool. Returns a report dict."""
    issues = []

    def issue(code, tool, message, fix=""):
        issues.append({"code": code, "tool": tool, "message": message,
                       "fix": fix})

    # ---- global design system checks (weight, ok, code, message) ----
    muted = re.search(r"--muted:\s*(#[0-9a-fA-F]{6})", style_css)
    contrast = _contrast_ratio(muted.group(1) if muted else "#a7aed6",
                               "#0d1330")
    chip_h = _css_last_px(style_css, ".chip", "min-height") or 0
    copy_h = _css_last_px(style_css, ".chat-copy", "min-height") or 0
    foot_h = _css_last_px(style_css, ".footer-col a", "min-height") or 0
    btn_h = _css_last_px(style_css, ".btn", "min-height") or 0
    card_p = _css_last_px(style_css, ".card p", "font-size") or 0
    global_checks = [
        ("tap-targets", 12, chip_h >= 44 and copy_h >= 44 and foot_h >= 44,
         f"tap targets chip {chip_h:g}px / copy {copy_h:g}px / footer {foot_h:g}px (want 44px+)"),
        ("card-readability", 8, card_p >= 13,
         f"tool card text {card_p:g}px (want 13px+)"),
        ("overflow-guard", 10, ".row>*{min-width:0}" in style_css.replace(" ", ""),
         "row children can overflow on phone (min-width guard missing)"),
        ("phone-actions", 8, "@media(max-width:560px)" in style_css.replace(" ", "")
         and ".btnrow.btn{flex:11" in style_css.replace(" ", ""),
         "primary buttons are not full-width tap targets on phone"),
        ("input-comfort", 6, (_css_last_px(style_css, "select", "min-height") or 0) >= 50,
         "inputs/selects have no comfortable 50px height"),
        ("primary-button", 6, btn_h >= 48,
         f"primary button height {btn_h:g}px (want 48px+)"),
        ("contrast", 8, contrast >= 4.5,
         f"muted text contrast {contrast}:1 (want 4.5:1+)"),
        ("focus-visibility", 6, ":focus-visible" in style_css,
         "keyboard focus is not clearly visible"),
        ("motion-safety", 6, "prefers-reduced-motion" in style_css,
         "reduced-motion users are not protected"),
        ("phone-grid", 8, "repeat(2,1fr)" in style_css.replace(" ", ""),
         "tools are not a compact 2-column grid on phone"),
        ("liquid-glass", 8, "liquid-drift-a" in style_css
         and ".liquid-ripple" in style_css,
         "liquid glass design layer missing"),
        ("scroll-header", 6, "body.header-hidden .topbar" in style_css
         and ".menu-fab" in style_css,
         "scroll-hide header + side menu button missing"),
        ("glass-polish", 8, ".tool-body{border-radius:24px}" in style_css.replace(" ", ""),
         "tool panel / card corner polish missing"),
    ]
    total_w = sum(w for _, w, _, _ in global_checks)
    got_w = 0
    for code, weight, ok, message in global_checks:
        if ok:
            got_w += weight
        else:
            issue(code, "site design", message,
                  code if code in DESIGN_SUGGESTED_FIX_CSS else "")
    global_score = round(got_w * 100 / total_w) if total_w else 0

    # ---- per-tool design checks (bot rendered each tool) ----
    segs = _render_segments(app_js)
    by_id = {r.get("id"): r for r in (renders or [])}
    auto_result = {"unit", "percent", "gst", "emi", "bmi", "age",
                   "wordcount", "color", "slug", "case"}
    tool_scores = []
    for t in tools:
        r = by_id.get(t["id"], {})
        seg = segs.get(t["id"], "")
        score, notes = 100, []
        if renders and not r.get("ok", False):
            score -= 45
            notes.append("tool did not render: " + str(r.get("err", ""))[:90])
        has_btn = bool(r.get("btn")) or 'class="btn' in seg
        has_input = bool(r.get("input")) or any(
            x in seg for x in ("<input", "<textarea", "<select", 'class="drop',
                               "getUserMedia", "SpeechRecognition"))
        has_label = bool(r.get("label")) or 'label class="f"' in seg \
            or "aria-label" in seg or "placeholder=" in seg \
            or 'class="drop' in seg or "Tap Start" in seg \
            or "dropHTML(" in seg \
            or any(h in seg for h in ("imageTool(", "pdfTool(",
                                      "videoTool(", "audioTool("))
        has_result = bool(r.get("result")) or any(
            x in seg for x in ('class="result', 'class="kv', "preview",
                               'id="out', "chat-box", "toast("))
        if not has_btn and t["id"] not in auto_result:
            score -= 14; notes.append("no clear primary action button")
        if not has_input:
            score -= 14; notes.append("no input / drop area found")
        if not has_label:
            score -= 8; notes.append("inputs have no label")
        if not has_result:
            score -= 10; notes.append("no result / feedback area")
        if t["cat"] in ("image", "pdf", "video", "audio") \
                and t["id"] not in ("voicerecorder",) \
                and 'class="drop' not in seg and not r.get("input"):
            score -= 8; notes.append("file tool has no drop zone")
        if len(t["name"]) > 30:
            score -= 4; notes.append("tool name may overflow its card")
        if len(t["desc"]) > 120:
            score -= 4; notes.append("card description is very long")
        inline = seg.count('style="')
        if inline > 10:
            score -= 6; notes.append(f"{inline} inline styles (design drift)")
        score = max(0, min(100, score))
        tool_scores.append({"id": t["id"], "name": t["name"],
                            "score": score, "notes": notes})
        if score < 78:
            issue("tool-design", t["name"],
                  f"design score {score}/100 — " + "; ".join(notes[:3]))
    tool_avg = round(sum(x["score"] for x in tool_scores) / len(tool_scores)) \
        if tool_scores else 0
    worst = sorted(tool_scores, key=lambda x: x["score"])[:8]
    score = round(global_score * 0.55 + tool_avg * 0.45)
    grade = ("Excellent" if score >= 92 else "Good" if score >= 82 else
             "Needs polish" if score >= 70 else "Redesign needed")
    return {"score": score, "grade": grade, "global_score": global_score,
            "tool_avg": tool_avg, "contrast": contrast,
            "issues": issues, "worst_tools": worst,
            "tools_scored": len(tool_scores)}

def auto_redesign(app_js, tools, renders, before):
    """Approval mode (owner order 2026-12-23): NEVER change the design.

    The audit findings are written to the Design Log with status
    "Waiting for approval" so Muse can send them to the owner; CSS is
    changed only after the owner approves, by a human-reviewed deploy.
    This function contains no file-writing path to style.css at all.
    """
    entry = log_design_findings(before)
    wanted = sorted({i["code"] for i in entry["issues"] if i["code"]})
    if entry["issues"]:
        reason = ("Auto-redesign is OFF. "
                  f"{len(entry['issues'])} design finding(s) logged — "
                  "Waiting for approval. No design change was made.")
    else:
        reason = ("Auto-redesign is OFF. Design audit found no issue — "
                  "nothing waiting for approval. No design change was made.")
    info = {"applied": False, "auto_redesign": False, "mode": "approval",
            "status": entry["status"], "fixes": wanted, "reason": reason,
            "score_before": before["score"],
            "score_after": before["score"],
            "findings": len(entry["issues"])}
    return before, info


# ---------------- main run ----------------

def run_bot(force=False, source="manual"):
    if not _lock.acquire(blocking=False):
        return {"skipped": "already running"}
    try:
        return _run_bot(force, source)
    finally:
        _lock.release()


def _run_bot(force, source):
    st = get_state()
    status = programme_status(st)
    if not force:
        if status["phase"] == "completed":
            return {"skipped": "30-day programme completed", **status}
        if status["phase"] == "paused":
            return {"skipped": "paused by admin", **status}
        if st.get("last_run_date") == today_ist().isoformat():
            return {"skipped": "already ran today", **status}

    checks = []

    def add(tool, check, ok, detail=""):
        checks.append({"tool": tool, "check": check, "ok": bool(ok),
                       "detail": str(detail)[:300]})

    app_js_path = WEB / "app.js"
    app_js = app_js_path.read_text() if app_js_path.exists() else ""
    cats, tools = parse_tools(app_js)
    add("core", "app.js present", bool(app_js), f"{len(app_js)} bytes")
    add("core", "tool list parsed", len(tools) >= 50, f"{len(tools)} tools, {len(cats)} categories")

    for asset in ("style.css", "index.html", "vendor/qrcode.min.js",
                  "vendor/pdf-lib.min.js", "vendor/JsBarcode.all.min.js"):
        p = WEB / asset
        add("core", f"asset {asset}", p.exists() and p.stat().st_size > 100,
            f"{p.stat().st_size if p.exists() else 0} bytes")

    style_css = (WEB / "style.css").read_text() if (WEB / "style.css").exists() else ""
    add("core", "liquid glass CSS present",
        "liquid-drift-a" in style_css and ".liquid-ripple" in style_css
        and "prefers-reduced-motion" in style_css, "whole-site glass motion")
    add("core", "category chips do not shrink or clip",
        ".chips .chip{flex:0 0 auto}" in style_css
        and "body.header-hidden .searchbox{padding-left:76px}" in style_css,
        "phone chips keep full label, scroll sideways; menu button clears search")
    add("core", "liquid glass JS present", "initLiquidGlass" in app_js,
        "pointer shine + ripple")
    admin_py = DATA / "ads_admin.py"
    admin_src = admin_py.read_text() if admin_py.exists() else ""
    add("core", "admin liquid glass present", "LIQUID_CSS" in admin_src
        and "liquid-login-in" in admin_src, "Admin login + dashboard")
    add("core", "admin design section link present",
        'data-panel="design"' in admin_src and "bot_design_run" in admin_src
        and "#design" in admin_src,
        "Design Audit opens its own section, not Bot Test")
    add("core", "design approval mode in Admin",
        "Waiting for approval" in admin_src
        and "Auto-Redesign is OFF" in admin_src,
        "bot logs findings only; design changes after owner approval")
    add("core", "overview quick actions horizontal compact",
        'class="qic"' in admin_src and 'class="qtx"' in admin_src
        and ".quick{display:flex;align-items:center" in admin_src
        and ".quick-grid{grid-template-columns:repeat(2,minmax(0,1fr))" in admin_src,
        "icon-left compact cards, 2 per row on phone")
    add("core", "visitor analytics present",
        "visitor-log" in app_js and "trackVisit" in app_js
        and "record_visit" in admin_src and "visitors_card" in admin_src
        and "analytics_summary" in admin_src,
        "real-time visitors + top tools in Admin")
    add("core", "backlink auto fill present",
        "bl-autofill" in app_js and "/tools/backlink-fetch" in app_js
        and "bl-ai-status" in app_js and "/backlink-fetch" in app_js
        and "backlink_ai_autofill" in admin_src and "_bl_validate_url" in admin_src
        and ".backlink-url-row" in style_css and ".backlink-ai-status" in style_css,
        "URL fetch fills brand/keyword/niche/location/campaign/description")
    add("core", "backlink direct submit links present",
        "directSites" in app_js and "bl-next-site" in app_js
        and "futuretools.io/submit-a-tool" in app_js
        and "saashub.com/services/submit" in app_js
        and "launchingnext.com/submit" in app_js
        and "data-direct-done" in app_js
        and ".backlink-direct-bar" in style_css,
        "12 free direct submit pages, copy listing, done progress")
    add("core", "share buttons present",
        "data-share-row" in app_js and "navigator.share" in app_js
        and "https://wa.me/?text=" in app_js and "t.me/share/url" in app_js
        and "x.com/intent/post" in app_js
        and "facebook.com/sharer/sharer.php" in app_js
        and "data-share-copy" in app_js and "renderShareRows" in app_js
        and ".share-row" in style_css and ".share-btn" in style_css,
        "native/WhatsApp/Telegram/X/Facebook/copy link on home + tools")

    add("core", "honest AI labelling",
        "AI Text Summarizer" not in app_js and "AI Resume Builder" not in app_js
        and "AI Photo Enhancer" not in app_js and "SLUG_OVERRIDES" in app_js,
        "rule-based tools not labelled AI; original URLs kept")
    add("core", "CDN scripts have SRI hashes",
        "SCRIPT_SRI" in app_js and app_js.count("sha384-") >= 6,
        "pdf.js/Tesseract/MediaPipe/lamejs/pdf-lib/JsBarcode pinned by SRI")
    add("core", "file size guard present",
        "MAX_FILE_BYTES" in app_js and "too large for in-browser" in app_js,
        "oversized files rejected with a clear message")

    renders = set(re.findall(r"RENDER\.([a-z0-9]+)\s*=", app_js))
    sitemap = (WEB / "sitemap.xml").read_text() if (WEB / "sitemap.xml").exists() else ""

    for t in tools:
        add(t["name"], "render function in app.js", t["id"] in renders,
            f"RENDER.{t['id']}")
        page = WEB / t["slug"] / "index.html"
        body = page.read_text() if page.exists() else ""
        add(t["name"], "SEO page generated", bool(body), f"/tools/{t['slug']}/")
        if body:
            name_ok = (t["name"] in body or html.escape(t["name"]) in body
                       or t["name"].replace("&", "&amp;") in body)
            add(t["name"], "page shows tool name", name_ok, t["name"])
            add(t["name"], "canonical URL", f"{BASE}/tools/{t['slug']}/" in body, "canonical")
            add(t["name"], "app script loaded", "/tools/app.js" in body, "app.js")
            add(t["name"], "share buttons on page",
                "data-share-row" in body and "https://wa.me/?text=" in body
                and "t.me/share/url" in body and "data-share-copy" in body
                and "data-share-native" in body,
                "share row with canonical URL")
            add(t["name"], "no internal word on page",
                "licence" not in body.lower() and "license system" not in body.lower(),
                "public page clean")
        add(t["name"], "in sitemap", f"/tools/{t['slug']}/" in sitemap, "sitemap.xml")

    renders = []
    if app_js_path.exists():
        node_results, renders = node_checks(app_js_path)
        checks.extend(node_results)

    # Design Audit (approval mode): bot used every tool above; now it
    # judges the design and only LOGS findings for owner approval.
    design_before = design_audit(app_js, style_css, tools, renders)
    design, redesign = auto_redesign(app_js, tools, renders, design_before)
    design["score_before"] = design_before["score"]
    design["redesign"] = redesign
    design["run_at"] = now_ist().strftime("%Y-%m-%d %H:%M IST")
    save_json("bot-design-report.json", design)
    add("site design", "design score 82+", design["score"] >= 82,
        f"design {design['score']}/100 ({design['grade']}), "
        f"global {design['global_score']}, tools avg {design['tool_avg']}")
    add("site design", "auto-redesign OFF (approval only)",
        not redesign.get("applied")
        and redesign.get("mode") == "approval",
        redesign.get("reason", ""))
    for iss in design["issues"]:
        if iss["code"] == "tool-design":
            add(iss["tool"], "tool design score 78+", False, iss["message"])

    # Live HTTP pass — the bot actually visits the public site.
    # Owner order 2026-12-23: bot goes DIRECTLY to 1qtools.com and
    # uses the tools there; it does not open 1quant.dev first.
    if os.environ.get("BOT_HTTP", "1") != "0":
        home_code, home_body, home_ms, _ = http_get(f"{BASE}/")
        add("1QTools home", "direct open HTTP 200", home_code == 200,
            f"{BASE}/ -> {home_code} in {home_ms}ms (direct, no 1quant.dev)")
        if home_code == 200:
            add("1QTools home", "tools visible on home",
                "1QTools" in home_body and "/tools/" in home_body,
                "home -> tools grid")
            add("1QTools home", "live page has title", "<title>" in home_body,
                "title tag")
            add("1QTools home", "brand SEO title/site_name/schema",
                "<title>1QTools" in home_body
                and 'property="og:site_name" content="1QTools"' in home_body
                and '"name": "1QTools"' in home_body
                and '"QTools"' in home_body
                and "QuantTools —" not in home_body,
                "Google brand signals: 1QTools + QTools alternateName")
            add("1QTools home", "share buttons live on home",
                "data-share-row" in home_body
                and "https://wa.me/?text=" in home_body
                and "data-share-copy" in home_body,
                "share row on live home page")
            add("1QTools home", "response under 4s", home_ms < 4000,
                f"{home_ms}ms")
        urls = [(f"{BASE}/tools/{t['slug']}/", t["name"]) for t in tools]
        urls += [(f"{BASE}/tools/category/{c}/", f"category {c}") for c in cats]
        urls += [(f"{BASE}/tools/privacy/", "privacy page"),
                 (f"{BASE}/tools/about/", "about page"),
                 (f"{BASE}/tools/terms/", "terms page"),
                 (f"{BASE}/tools/sitemap.xml", "sitemap"),
                 (f"{BASE}/ads.txt", "ads.txt")]
        if home_code == 0:
            add("core", "live site reachable", False,
                "home page unreachable from server (network/DNS) — HTTP pass skipped")
        else:
            with ThreadPoolExecutor(max_workers=4) as pool:
                for (url, label), (code, body, ms, headers) in zip(
                        urls, pool.map(lambda u: http_get(u[0]), urls)):
                    add(label, "live page HTTP 200", code == 200, f"{url} -> {code} in {ms}ms")
                    if code == 200 and url.endswith("/") and "sitemap" not in url:
                        add(label, "live page has title", "<title>" in body, "title tag")
                        add(label, "response under 4s", ms < 4000, f"{ms}ms")

    passed = sum(1 for c in checks if c["ok"])
    failed = [c for c in checks if not c["ok"]]
    stamp = now_ist().strftime("%Y-%m-%d %H:%M IST")
    report = {"run_at": stamp, "source": source, "tools": len(tools),
              "checks": len(checks), "passed": passed, "failed": len(failed),
              "score": round(passed * 100 / len(checks)) if checks else 0,
              "failures": failed[:50], "programme": programme_status(st),
              "design": {"score": design["score"],
                         "score_before": design["score_before"],
                         "grade": design["grade"],
                         "global_score": design["global_score"],
                         "tool_avg": design["tool_avg"],
                         "redesign": redesign}}
    save_json("bot-report.json", report)

    # Bug log: de-dupe failures, auto-mark fixed when they pass again.
    bugs = load_json("bot-bugs.json", [])
    by_key = {b["key"]: b for b in bugs}
    failing_keys = set()
    for c in failed:
        key = hashlib.sha256(f"{c['tool']}|{c['check']}".encode()).hexdigest()[:16]
        failing_keys.add(key)
        if key in by_key:
            b = by_key[key]
            b.update(status="open", last_seen=stamp, detail=c["detail"])
            b["count"] = b.get("count", 1) + 1
            b.pop("fixed_at", None)
        else:
            by_key[key] = {"key": key, "tool": c["tool"], "check": c["check"],
                           "detail": c["detail"], "status": "open", "count": 1,
                           "first_seen": stamp, "last_seen": stamp}
    for key, b in by_key.items():
        if b.get("status") == "open" and key not in failing_keys:
            b["status"] = "fixed"; b["fixed_at"] = stamp
    bugs = sorted(by_key.values(),
                  key=lambda b: (b["status"] != "open", b.get("last_seen", "")),
                  reverse=False)
    save_json("bot-bugs.json", bugs[:300])
    report["open_bugs"] = sum(1 for b in bugs if b["status"] == "open")
    save_json("bot-report.json", report)

    history = load_json("bot-history.json", [])
    history.insert(0, {"run_at": stamp, "source": source, "tools": len(tools),
                       "checks": len(checks), "passed": passed,
                       "failed": len(failed), "score": report["score"],
                       "design_score": design["score"],
                       "day": programme_status(st)["day"]})
    save_json("bot-history.json", history[:60])

    st["runs"] = st.get("runs", 0) + 1
    st["last_run_at"] = stamp
    st["last_run_date"] = today_ist().isoformat()
    save_json("bot-state.json", st)
    report["programme"] = programme_status(st)
    save_json("bot-report.json", report)
    return report


def get_report():
    return load_json("bot-report.json", {})


def get_bugs():
    return load_json("bot-bugs.json", [])


def get_history():
    return load_json("bot-history.json", [])


if __name__ == "__main__":
    import sys
    if "--init" in sys.argv:
        print(json.dumps(restart_programme(), indent=1))
    rep = run_bot(force="--force" in sys.argv,
                  source="timer" if "--timer" in sys.argv else "cli")
    print(json.dumps({k: rep.get(k) for k in
                      ("run_at", "tools", "checks", "passed", "failed",
                       "score", "open_bugs", "skipped", "programme",
                       "design")}, indent=1))
