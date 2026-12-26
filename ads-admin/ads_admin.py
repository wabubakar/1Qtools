#!/usr/bin/env python3
"""1QTools Admin — Lucent-style glass dashboard (AdSense + SEO + Bot) for https://1qtools.com/ .
Owner pastes AdSense code; service writes SSI include files + ads.txt.
Only Google AdSense publisher/slot IDs are extracted from pasted code;
raw HTML/JS from the paste is never served.
SEO Agent (seo_agent.py, same folder): daily auto audit + auto-fix of all
tool pages, sitemap, verification meta tags and IndexNow ping."""
import datetime, gzip, hashlib, hmac, html, http.client, ipaddress, json, os, pathlib, re, secrets, socket, ssl, threading, time, urllib.parse, zlib
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs
try:
    import seo_agent
except Exception:
    seo_agent = None
try:
    import bot_agent
except Exception:
    bot_agent = None

# ---- 1QTools licence gate (1QUANT Licence System) ----
# A cloned deployment runs with LICENCE_REQUIRED=1 (and licence.json created
# by server.py activation): the Admin then stays locked until the 1QTools
# licence for the exact domain is active. The owner's live deployment does
# not set the flag, so it is never locked by this code alone.
try:
    import sys as _sys
    _sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
    import licence as _licence
except Exception:
    _licence = None
_LICENCE_STATE = {"valid": False, "status": "checking", "last_check": 0}
def licence_gate_ok():
    if os.environ.get("LICENCE_REQUIRED", "") not in ("1", "true", "True"):
        return True
    if _licence is None:
        return False
    if time.time() - _LICENCE_STATE.get("last_check", 0) < 300 and \
            _LICENCE_STATE.get("status") != "checking":
        return bool(_LICENCE_STATE.get("valid"))
    st = _licence.check(pathlib.Path(__file__).resolve().parent.parent)
    _LICENCE_STATE.update(st)
    return bool(st.get("valid"))

DATA = pathlib.Path(os.environ.get("ADS_DATA", "/opt/quanttools-ads"))
WEB = pathlib.Path(os.environ.get("ADS_WEB", "/var/www/quanttools"))
PORT = int(os.environ.get("ADS_PORT", "3600"))
SLOTS = [("home_top", "Home — top (below hero)"), ("home_feed", "Home — below tools grid"),
         ("tool_top", "Tool page — above tool"), ("tool_bottom", "Tool page — below tool"),
         ("footer", "Footer (all pages)")]
FAILS = {}
# Sessions are persisted (hashed) on disk so a service restart / deploy
# does NOT log the owner out on refresh. 14-day expiry, cookie matches.
SESSION_TTL = 14 * 24 * 3600
_SESSION_LOCK = threading.Lock()

def _session_key(token):
    return hashlib.sha256(token.encode()).hexdigest()

def _load_sessions():
    data = load("sessions.json", {})
    if not isinstance(data, dict):
        return {}
    now = time.time()
    return {k: float(v) for k, v in data.items()
            if isinstance(v, (int, float)) and float(v) > now}

def create_session():
    token = secrets.token_hex(32)
    with _SESSION_LOCK:
        sessions = _load_sessions()
        sessions[_session_key(token)] = time.time() + SESSION_TTL
        save("sessions.json", sessions)
    return token

def valid_session(token):
    if not token:
        return False
    with _SESSION_LOCK:
        sessions = _load_sessions()
        return _session_key(token) in sessions

def touch_session(token):
    """Sliding expiry: active owner stays logged in (refresh once the
    session has less than 7 days left, so writes stay rare)."""
    if not token:
        return
    with _SESSION_LOCK:
        sessions = _load_sessions()
        key = _session_key(token)
        if key in sessions and sessions[key] < time.time() + 7 * 24 * 3600:
            sessions[key] = time.time() + SESSION_TTL
            save("sessions.json", sessions)

def delete_session(token):
    if not token:
        return
    with _SESSION_LOCK:
        sessions = _load_sessions()
        sessions.pop(_session_key(token), None)
        save("sessions.json", sessions)

def delete_other_sessions(token):
    with _SESSION_LOCK:
        sessions = _load_sessions()
        keep = _session_key(token) if token else None
        save("sessions.json", {k: v for k, v in sessions.items() if k == keep})


def load(name, default):
    try: return json.loads((DATA / name).read_text())
    except Exception: return default

def save(name, obj):
    DATA.mkdir(parents=True, exist_ok=True)
    tmp = DATA / f"{name}.{os.getpid()}.{threading.get_ident()}.tmp"
    tmp.write_text(json.dumps(obj))
    os.chmod(tmp, 0o600)
    tmp.replace(DATA / name)

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 200_000)
    return salt, dk.hex()

def write_web(name, content):
    WEB.mkdir(parents=True, exist_ok=True)
    tmp = WEB / (name + ".tmp")
    tmp.write_text(content)
    tmp.replace(WEB / name)

def publish(cfg):
    pub = cfg.get("publisher", "")
    enabled = bool(cfg.get("enabled")) and bool(pub)
    if enabled:
        head = (f'<meta name="google-adsense-account" content="{pub}">\n'
                f'<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client={pub}" '
                f'crossorigin="anonymous"></script>\n')
    else:
        head = ""
    write_web("adsense-head.html", head)
    for key, _ in SLOTS:
        slot = (cfg.get("slots") or {}).get(key, "")
        if enabled and slot:
            body = (f'<ins class="adsbygoogle" style="display:block" data-ad-client="{pub}" '
                    f'data-ad-slot="{slot}" data-ad-format="auto" data-full-width-responsive="true"></ins>\n'
                    f'<script>(adsbygoogle = window.adsbygoogle || []).push({{}});</script>\n')
        else:
            body = ""
        write_web(f"ads-slot-{key.replace('_', '-')}.html", body)
    if pub:
        # ads.txt spec wants pub-XXXX (no ca- prefix)
        write_web("ads.txt", f"google.com, {pub.removeprefix('ca-')}, DIRECT, f08c47fec0942fa0\n")
    else:
        write_web("ads.txt", "# QuantTools by 1QUANT — AdSense publisher ID not set yet.\n")

def extract_publisher(text):
    m = re.search(r'ca-pub-\d{10,}', text or "")
    if m: return m.group(0)
    m = re.search(r'\bpub-\d{10,}\b', text or "")
    return ("ca-" + m.group(0)) if m else ""

def extract_slot(text):
    text = (text or "").strip()
    m = re.search(r'data-ad-slot=["\'](\d{6,})["\']', text)
    if m: return m.group(1)
    return text if re.fullmatch(r'\d{6,}', text) else ""

# ---------------- visitor analytics (real-time, privacy-friendly) ----------------
# Counts real browser visits only: the public pages send a small beacon
# (page/tool, device type, referrer host, random browser ID). The raw IP
# is used only for an in-memory rate limit and is never written to disk; visitor /
# session IDs are stored only as SHA-256 hashes. Known bots/crawlers and
# the daily QA bot (plain HTTP, no JS) are not counted. "Live now" =
# browsers that sent a view/heartbeat in the last 90 seconds.
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
_ANALYTICS_LOCK = threading.Lock()
_ANALYTICS_HITS = {}  # ip -> [timestamps], in-memory rate limit only
_BOT_UA = ("bot", "crawler", "spider", "headless", "lighthouse", "pingdom",
           "uptimerobot", "quanttoolsbot", "python", "curl", "wget",
           "facebookexternalhit", "whatsapp", "telegram", "discordbot",
           "slackbot", "preview", "scrapy", "phantom", "selenium")

def _ist_now():
    return datetime.datetime.now(IST)

def _analytics_default():
    return {"started_on": _ist_now().strftime("%Y-%m-%d"), "total_views": 0,
            "total_tool_views": 0, "days": {}, "tools": {}, "active": {},
            "recent": [], "last_view": {}}

def _hash_id(value):
    return hashlib.sha256(("1qtools-visitor:" + value).encode()).hexdigest()[:24]

def record_visit(payload, ip="", user_agent=""):
    """Store one sanitised visitor beacon. Returns True if counted/kept."""
    if not isinstance(payload, dict):
        return False
    ua = (user_agent or "").lower()
    if any(s in ua for s in _BOT_UA):
        return False
    kind = str(payload.get("type", "view"))
    if kind not in ("view", "heartbeat"):
        return False
    path = str(payload.get("path", ""))[:120].strip().lower()
    if not re.fullmatch(r"/[a-z0-9/_-]*", path or ""):
        return False
    if any(s in path for s in ("admin", "visitor-log", "error-log")):
        return False
    tool = re.sub(r"[^a-z0-9-]", "", str(payload.get("tool", ""))[:60].lower())
    name = re.sub(r"[^A-Za-z0-9 &/()+'-]", "", str(payload.get("name", ""))[:60]).strip()
    if tool and not name:
        name = tool.replace("-", " ").title()
    device = str(payload.get("device", "unknown")).lower()
    if device not in ("mobile", "tablet", "desktop"):
        device = "unknown"
    ref = re.sub(r"[^a-z0-9.-]", "", str(payload.get("ref", ""))[:80].lower())
    if not ref or ref in ("1qtools.com", "www.1qtools.com"):
        ref = "direct"
    vid = str(payload.get("vid", ""))
    sid = str(payload.get("sid", ""))
    if not re.fullmatch(r"[A-Za-z0-9-]{8,64}", vid or ""):
        vid = sid if re.fullmatch(r"[A-Za-z0-9-]{8,64}", sid or "") else ""
    if not re.fullmatch(r"[A-Za-z0-9-]{8,64}", sid or ""):
        sid = vid
    if not vid:
        return False
    now = time.time()
    with _ANALYTICS_LOCK:
        hits = [t for t in _ANALYTICS_HITS.get(ip, []) if t > now - 3600]
        if len(hits) >= 900:  # heartbeat is 2/min; this only stops abuse
            return False
        hits.append(now); _ANALYTICS_HITS[ip] = hits
        data = load("analytics.json", None)
        if not isinstance(data, dict) or "days" not in data:
            data = _analytics_default()
        stamp = _ist_now()
        day_key = stamp.strftime("%Y-%m-%d")
        day = data["days"].setdefault(day_key, {
            "views": 0, "visitors": [], "sessions": [], "tools": {},
            "pages": {}, "devices": {}, "referrers": {}, "hours": {}})
        vhash, shash = _hash_id(vid), _hash_id(sid)
        # Live presence (both views and heartbeats refresh it).
        active = {k: v for k, v in (data.get("active") or {}).items()
                  if isinstance(v, dict) and v.get("last", 0) > now - 900}
        active[shash] = {"last": now, "path": path, "tool": tool,
                         "name": name, "device": device,
                         "since": (active.get(shash) or {}).get("since", now)}
        data["active"] = dict(list(active.items())[-5000:])
        if kind == "heartbeat":
            save("analytics.json", data)
            return True
        # De-dupe double-fired SPA route events (same session+path < 3s).
        last = data.setdefault("last_view", {})
        if now - float(last.get(shash, {}).get("ts", 0) if isinstance(last.get(shash), dict) else 0) < 3 \
                and (last.get(shash) or {}).get("path") == path:
            save("analytics.json", data)
            return True
        last[shash] = {"ts": now, "path": path}
        data["last_view"] = dict(list(last.items())[-2000:])
        data["total_views"] = int(data.get("total_views", 0)) + 1
        day["views"] = int(day.get("views", 0)) + 1
        if vhash not in day["visitors"] and len(day["visitors"]) < 20000:
            day["visitors"].append(vhash)
        new_session = shash not in day["sessions"]
        if new_session and len(day["sessions"]) < 20000:
            day["sessions"].append(shash)
        day["pages"][path] = int(day["pages"].get(path, 0)) + 1
        day["devices"][device] = int(day["devices"].get(device, 0)) + 1
        if new_session:  # referrer = where the session started, not every click
            day["referrers"][ref] = int(day["referrers"].get(ref, 0)) + 1
        hour = str(stamp.hour)
        day["hours"][hour] = int(day["hours"].get(hour, 0)) + 1
        if tool:
            data["total_tool_views"] = int(data.get("total_tool_views", 0)) + 1
            day["tools"][tool] = int(day["tools"].get(tool, 0)) + 1
            entry = data["tools"].setdefault(tool, {"name": name, "views": 0})
            entry["name"] = name or entry.get("name", tool)
            entry["views"] = int(entry.get("views", 0)) + 1
            entry["last_seen"] = stamp.strftime("%Y-%m-%d %H:%M IST")
        data["recent"] = ([{"time": stamp.strftime("%d %b %H:%M IST"),
                             "path": path, "tool": tool, "name": name,
                             "device": device, "ref": ref}]
                          + list(data.get("recent") or []))[:100]
        # Keep 90 days of daily aggregates.
        cutoff = (stamp.date() - datetime.timedelta(days=90)).isoformat()
        data["days"] = {k: v for k, v in data["days"].items() if k >= cutoff}
        save("analytics.json", data)
        return True

def analytics_summary():
    data = load("analytics.json", None)
    if not isinstance(data, dict) or "days" not in data:
        data = _analytics_default()
    now = time.time(); today = _ist_now().date()
    live = [v for v in (data.get("active") or {}).values()
            if isinstance(v, dict) and v.get("last", 0) > now - 90]
    live.sort(key=lambda v: v.get("last", 0), reverse=True)
    def day_of(d):
        return data["days"].get(d.isoformat(), {})
    def top(counter, names=None, limit=10):
        items = sorted((counter or {}).items(), key=lambda kv: -int(kv[1]))[:limit]
        total = sum(int(v) for v in (counter or {}).values()) or 1
        return [{"key": k, "name": (names or {}).get(k, k), "views": int(v),
                 "pct": round(int(v) * 100 / total)} for k, v in items]
    tool_names = {k: v.get("name", k) for k, v in (data.get("tools") or {}).items()}
    all_tools = {k: int(v.get("views", 0)) for k, v in (data.get("tools") or {}).items()}
    last7 = []
    for i in range(6, -1, -1):
        d = today - datetime.timedelta(days=i); dd = day_of(d)
        last7.append({"date": d.isoformat(), "label": d.strftime("%d %b"),
                      "views": int(dd.get("views", 0)),
                      "visitors": len(dd.get("visitors") or [])})
    td, yd = day_of(today), day_of(today - datetime.timedelta(days=1))
    top_today = top(td.get("tools"), tool_names)
    return {
        "updated_at": _ist_now().strftime("%d %b %H:%M:%S IST"),
        "started_on": data.get("started_on", ""),
        "live_now": len(live),
        "live": [{"path": v.get("path", "/"), "name": v.get("name", ""),
                  "tool": v.get("tool", ""), "device": v.get("device", ""),
                  "minutes": max(0, int((now - v.get("since", now)) // 60))}
                 for v in live[:20]],
        "today_visitors": len(td.get("visitors") or []),
        "today_sessions": len(td.get("sessions") or []),
        "today_views": int(td.get("views", 0)),
        "yesterday_visitors": len(yd.get("visitors") or []),
        "yesterday_views": int(yd.get("views", 0)),
        "total_views": int(data.get("total_views", 0)),
        "total_tool_views": int(data.get("total_tool_views", 0)),
        "most_used_today": top_today[0] if top_today else None,
        "top_tools_today": top_today,
        "top_tools_all": top(all_tools, tool_names),
        "top_pages_today": top(td.get("pages"), limit=8),
        "devices_today": top(td.get("devices"), limit=5),
        "referrers_today": top(td.get("referrers"), limit=8),
        "hours_today": [{"hour": h, "views": int((td.get("hours") or {}).get(str(h), 0))}
                        for h in range(24)],
        "last7": last7,
        "recent": list(data.get("recent") or [])[:30],
    }

def clear_analytics():
    with _ANALYTICS_LOCK:
        save("analytics.json", _analytics_default())


# ---------------- Backlink Generator AI Auto Fill ----------------
# Public, rate-limited metadata fetcher. The browser cannot reliably read
# another website because of CORS, so this service fetches the public page
# server-side and extracts real title/meta/schema/heading details. Local
# heuristics then suggest keyword/niche/location/campaign. No URL or fetched
# page is stored. SSRF guards: http/https only, standard ports only, no URL
# credentials, every DNS answer and redirect hop must be a global IP, and
# the socket connects to that validated IP (Host/TLS hostname preserved).
_BACKLINK_HITS = {}
_BACKLINK_LOCK = threading.Lock()

class BacklinkFetchError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status

def _bl_clean(value, limit=500):
    text = html.unescape(str(value or ""))
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" \t\r\n|—–-")
    return text[:limit].strip()

def _bl_slug(value):
    return re.sub(r"[^a-z0-9]+", "-", _bl_clean(value, 100).lower()).strip("-")

def _bl_rate_limit(ip):
    now = time.time()
    with _BACKLINK_LOCK:
        hits = [t for t in _BACKLINK_HITS.get(ip, []) if t > now - 3600]
        recent = [t for t in hits if t > now - 60]
        if len(recent) >= 20 or len(hits) >= 100:
            raise BacklinkFetchError(
                "Too many AI Auto Fill requests. Please wait a minute and try again.", 429)
        hits.append(now)
        _BACKLINK_HITS[ip] = hits[-100:]
        if len(_BACKLINK_HITS) > 5000:
            for key in list(_BACKLINK_HITS)[:1000]:
                _BACKLINK_HITS.pop(key, None)

def _bl_validate_url(raw):
    value = _bl_clean(raw, 2048)
    if not value:
        raise BacklinkFetchError("Enter your website URL first.")
    if not re.match(r"^https?://", value, re.I):
        value = "https://" + value
    try:
        parsed = urllib.parse.urlparse(value)
        port = parsed.port
    except Exception:
        raise BacklinkFetchError("Enter a valid public website URL.")
    if parsed.scheme.lower() not in ("http", "https"):
        raise BacklinkFetchError("Only public http:// or https:// websites can be fetched.")
    if parsed.username or parsed.password:
        raise BacklinkFetchError("Remove the username/password from the URL and try again.")
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    if not host or "." not in host or host == "localhost" or host.endswith(
            (".localhost", ".local", ".internal", ".home", ".lan")):
        raise BacklinkFetchError("Enter a valid public website URL.")
    try:
        host_idna = host.encode("idna").decode("ascii")
    except Exception:
        raise BacklinkFetchError("Enter a valid public website URL.")
    labels = host_idna.split(".")
    if any(not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", x) for x in labels):
        raise BacklinkFetchError("Enter a valid public website URL.")
    default_port = 443 if parsed.scheme.lower() == "https" else 80
    use_port = port or default_port
    if use_port not in (80, 443):
        raise BacklinkFetchError("Only standard website ports (80/443) can be fetched.")
    try:
        answers = socket.getaddrinfo(host_idna, use_port, type=socket.SOCK_STREAM)
    except Exception:
        raise BacklinkFetchError("Website domain could not be found. Check the URL.", 422)
    ips = []
    for answer in answers:
        try:
            ip = ipaddress.ip_address(answer[4][0])
        except Exception:
            continue
        if not ip.is_global:
            raise BacklinkFetchError("That URL does not point to a public website.", 422)
        if str(ip) not in ips:
            ips.append(str(ip))
    if not ips:
        raise BacklinkFetchError("Website domain could not be resolved. Check the URL.", 422)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    return parsed, host_idna, use_port, ips, path

def _bl_fetch_once(parsed, host, port, ips, path, deadline):
    last_error = None
    for ip in ips[:4]:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        raw_sock = None
        conn = None
        try:
            raw_sock = socket.create_connection((ip, port), timeout=min(5, remaining))
            raw_sock.settimeout(min(6, max(1, deadline - time.monotonic())))
            sock = raw_sock
            if parsed.scheme.lower() == "https":
                context = ssl.create_default_context()
                sock = context.wrap_socket(raw_sock, server_hostname=host)
                raw_sock = None
            conn = http.client.HTTPConnection(host, port, timeout=min(6, remaining))
            conn.sock = sock
            host_header = "[%s]" % host if ":" in host else host
            conn.request("GET", path, headers={
                "Host": host_header,
                "User-Agent": "1QToolsBacklinkAI/1.0 (+https://1qtools.com/tools/backlink-generator/)",
                "Accept": "text/html,application/xhtml+xml;q=0.9,text/plain;q=0.5",
                "Accept-Encoding": "gzip",
                "Connection": "close",
            })
            resp = conn.getresponse()
            status = resp.status
            headers = {k.lower(): v for k, v in resp.getheaders()}
            if status in (301, 302, 303, 307, 308):
                location = headers.get("location", "")
                resp.read(4096)
                if not location:
                    raise BacklinkFetchError("Website redirected without a destination.", 502)
                return status, headers, b"", urllib.parse.urljoin(parsed.geturl(), location)
            if status < 200 or status >= 300:
                resp.read(4096)
                raise BacklinkFetchError(
                    "Website returned HTTP %s. Check that the page is public." % status, 422)
            ctype = headers.get("content-type", "").lower()
            if ctype and not any(x in ctype for x in ("text/html", "application/xhtml", "text/plain")):
                raise BacklinkFetchError("That URL is not a web page that AI Auto Fill can read.", 422)
            data = resp.read(2_000_001)
            if len(data) > 2_000_000:
                data = data[:2_000_000]
            if "gzip" in headers.get("content-encoding", "").lower():
                try:
                    inflater = zlib.decompressobj(31)
                    data = inflater.decompress(data, 2_000_001)
                except Exception:
                    raise BacklinkFetchError("Website response could not be read.", 502)
            charset = "utf-8"
            m = re.search(r"charset=([a-z0-9._-]+)", ctype)
            if m:
                charset = m.group(1)
            try:
                text = data.decode(charset, "replace")
            except Exception:
                text = data.decode("utf-8", "replace")
            return status, headers, text, ""
        except BacklinkFetchError:
            raise
        except ssl.SSLError:
            last_error = BacklinkFetchError(
                "Website SSL certificate could not be verified. Try the http:// URL or fill manually.", 422)
        except Exception:
            last_error = BacklinkFetchError(
                "Website could not be fetched. It may be offline, blocking bots, or too slow.", 502)
        finally:
            try:
                if conn:
                    conn.close()
            except Exception:
                pass
            try:
                if raw_sock:
                    raw_sock.close()
            except Exception:
                pass
    raise last_error or BacklinkFetchError("Website fetch timed out. Try again.", 504)

def _bl_fetch_page(raw_url):
    deadline = time.monotonic() + 12
    current = raw_url
    for hop in range(5):
        parsed, host, port, ips, path = _bl_validate_url(current)
        status, headers, text, redirect = _bl_fetch_once(
            parsed, host, port, ips, path, deadline)
        if redirect:
            if hop == 4:
                raise BacklinkFetchError("Website redirected too many times.", 502)
            current = redirect
            continue
        final_url = parsed._replace(fragment="").geturl()
        return final_url, host, text
    raise BacklinkFetchError("Website redirected too many times.", 502)

class _BacklinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.meta = {}
        self.title = ""
        self.headings = []
        self.paragraphs = []
        self.jsonld = []
        self.text_parts = []
        self._capture = None
        self._buf = []
        self._skip = 0
        self._script_type = ""

    def handle_starttag(self, tag, attrs):
        a = {str(k).lower(): str(v or "") for k, v in attrs}
        if tag == "meta":
            key = (a.get("property") or a.get("name") or a.get("itemprop") or "").lower()
            if key and a.get("content"):
                self.meta.setdefault(key, _bl_clean(a["content"], 800))
        elif tag == "link" and "canonical" in a.get("rel", "").lower():
            self.meta.setdefault("canonical", a.get("href", ""))
        elif tag in ("script", "style", "noscript", "svg"):
            self._script_type = a.get("type", "").lower() if tag == "script" else ""
            if tag == "script" and "ld+json" in self._script_type:
                self._capture = "jsonld"; self._buf = []
            else:
                self._skip += 1
        elif tag == "title":
            self._capture = "title"; self._buf = []
        elif tag in ("h1", "h2") and len(self.headings) < 12:
            self._capture = tag; self._buf = []
        elif tag == "p" and len(self.paragraphs) < 20:
            self._capture = "p"; self._buf = []

    def handle_endtag(self, tag):
        if tag in ("style", "noscript", "svg") and self._skip:
            self._skip -= 1
            return
        if tag == "script":
            if self._capture == "jsonld":
                raw = "".join(self._buf).strip()
                if raw and len(raw) < 300000:
                    self.jsonld.append(raw)
                self._capture = None; self._buf = []
            elif self._skip:
                self._skip -= 1
            return
        if self._capture == tag or (self._capture == "p" and tag == "p"):
            value = _bl_clean(" ".join(self._buf), 1000)
            if self._capture == "title" and value:
                self.title = value
            elif self._capture in ("h1", "h2") and value:
                self.headings.append(value)
            elif self._capture == "p" and len(value) >= 45:
                self.paragraphs.append(value)
            self._capture = None; self._buf = []

    def handle_data(self, data):
        if self._capture:
            self._buf.append(data)
        if not self._skip and self._capture != "jsonld":
            value = _bl_clean(data, 500)
            if value and sum(len(x) for x in self.text_parts) < 30000:
                self.text_parts.append(value)

def _bl_schema_objects(parser):
    objects = []
    def walk(value):
        if isinstance(value, dict):
            objects.append(value)
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    for raw in parser.jsonld[:10]:
        try:
            walk(json.loads(raw))
        except Exception:
            pass
    return objects[:200]

def _bl_first(*values):
    for value in values:
        clean = _bl_clean(value, 800)
        if clean:
            return clean
    return ""

def _bl_title_parts(title):
    return [_bl_clean(x, 160) for x in re.split(r"\s+(?:\||—|–|-|:)\s+", title or "")
            if _bl_clean(x, 160)]

def _bl_brand(parser, objects, host):
    schema_name = ""
    for obj in objects:
        typ = str(obj.get("@type", "")).lower()
        if any(x in typ for x in ("organization", "website", "localbusiness", "store", "corporation")):
            schema_name = _bl_clean(obj.get("name"), 100)
            if schema_name:
                break
    brand = _bl_first(parser.meta.get("og:site_name"),
                      parser.meta.get("application-name"), schema_name)
    if not brand:
        parts = _bl_title_parts(parser.title)
        domain_word = re.sub(r"[-_]+", " ", host.removeprefix("www.").split(".")[0]).lower()
        matching = [p for p in parts if domain_word.replace(" ", "") in
                    re.sub(r"[^a-z0-9]", "", p.lower())]
        brand = (matching[0] if matching else (parts[-1] if len(parts) > 1 else
                 (parts[0] if parts else domain_word.title())))
    brand = re.sub(r"^(welcome to|official website of)\s+", "", brand, flags=re.I)
    brand = re.sub(r"\s+(official website|home|homepage)$", "", brand, flags=re.I)
    return _bl_clean(brand, 80) or host

def _bl_description(parser, objects, brand):
    schema_desc = ""
    for obj in objects:
        if obj.get("description"):
            schema_desc = _bl_clean(obj.get("description"), 500)
            break
    desc = _bl_first(parser.meta.get("description"), parser.meta.get("og:description"),
                     parser.meta.get("twitter:description"), schema_desc,
                     parser.paragraphs[0] if parser.paragraphs else "")
    if len(desc) > 320:
        cut = desc[:317].rsplit(" ", 1)[0].rstrip(" ,;:")
        desc = cut + "…"
    return desc

def _bl_keyword(parser, brand, desc):
    candidates = []
    keywords = parser.meta.get("keywords", "")
    if keywords:
        candidates.extend(_bl_clean(x, 90) for x in re.split(r"[,;|]", keywords))
    candidates.extend(_bl_title_parts(parser.title))
    candidates.extend(_bl_title_parts(parser.meta.get("og:title", "")))
    candidates.extend(parser.headings[:3])
    brand_norm = re.sub(r"[^a-z0-9]", "", brand.lower())
    generic = {"home", "homepage", "official website", "welcome", "website", "online"}
    for candidate in candidates:
        value = _bl_clean(candidate, 90)
        value = re.sub(r"^(welcome to|official website of)\s+", "", value, flags=re.I)
        value = re.sub(re.escape(brand) + r"\s*[-—|:]*\s*", "", value, flags=re.I).strip()
        value = re.sub(r"^\d+\s+", "", value).strip()
        value = re.sub(r"\s+by\s+[A-Za-z0-9 .&-]{2,40}$", "", value, flags=re.I).strip()
        norm = re.sub(r"[^a-z0-9]", "", value.lower())
        if (not value or norm == brand_norm or value.lower() in generic
                or re.fullmatch(r"[a-z0-9-]+\.[a-z]{2,}", value.lower())
                or value.startswith(".") or len(norm) < 3
                or (len(value.split()) <= 2 and norm and norm in brand_norm)):
            continue
        words = value.split()
        if len(words) > 9:
            value = " ".join(words[:9])
        if len(value) >= 4:
            return value[0].lower() + value[1:] if value[:2].islower() else value
    patterns = [
        r"\b(?:offers?|provides?|speciali[sz]es in)\s+([^.,;]{4,70})",
        r"\b([a-z][a-z0-9 /&-]{3,60}?(?:software|tools|services|solutions|products|store|shop|platform))\b",
    ]
    for pattern in patterns:
        m = re.search(pattern, desc, re.I)
        if m:
            return _bl_clean(m.group(1), 80).lower()
    return brand

def _bl_niche(text, keyword):
    hay = (" " + text.lower() + " ")
    rules = [
        (("kashmir", "saffron", "pashmina", "walnut", "kashmiri"), "Kashmir products and handicrafts"),
        (("hotel", "hospitality", "resort", "guest house", "property management"), "hotels and hospitality"),
        (("online tools", "free tools", "image compressor", "pdf tools", "productivity tools"), "online tools and productivity"),
        (("restaurant", "cafe", "food delivery", "bakery", "catering"), "restaurant and food services"),
        (("ecommerce", "e-commerce", "online store", "shop online", "buy online"), "ecommerce and online retail"),
        (("real estate", "property for sale", "apartments", "homes for sale"), "real estate"),
        (("travel", "tour package", "holiday", "flight booking", "tourism"), "travel and tourism"),
        (("school", "college", "course", "education", "training institute", "academy"), "education and training"),
        (("clinic", "hospital", "doctor", "healthcare", "dental", "pharmacy"), "healthcare"),
        (("fashion", "clothing", "beauty", "cosmetics", "jewellery", "jewelry"), "fashion and beauty"),
        (("finance", "loan", "insurance", "investment", "accounting", "tax"), "finance and accounting"),
        (("digital marketing", "seo services", "social media marketing", "advertising agency"), "digital marketing"),
        (("software", "saas", "app development", "web development", "technology"), "software and technology"),
        (("construction", "interior design", "renovation", "architect"), "construction and interiors"),
        (("fitness", "gym", "yoga", "workout"), "fitness and wellness"),
        (("legal", "law firm", "lawyer", "attorney"), "legal services"),
    ]
    for needles, niche in rules:
        if any(n in hay for n in needles):
            return niche
    if keyword and keyword.lower() not in ("website", "online"):
        return keyword.lower()
    return "business services"

def _bl_location(parser, objects, host, text):
    for obj in objects:
        address = obj.get("address")
        if isinstance(address, dict):
            parts = [_bl_clean(address.get(k), 80) for k in
                     ("addressLocality", "addressRegion", "addressCountry")]
            parts = [p for p in parts if p]
            # Drop a bare country code when a fuller place is present.
            if len(parts) > 1 and len(parts[-1]) == 2:
                parts.pop()
            if parts:
                return ", ".join(dict.fromkeys(parts))
        area = obj.get("areaServed")
        if isinstance(area, str) and _bl_clean(area, 80):
            return _bl_clean(area, 80)
        if isinstance(area, dict) and area.get("name"):
            return _bl_clean(area.get("name"), 80)
    geo = _bl_first(parser.meta.get("geo.placename"), parser.meta.get("placename"))
    if geo:
        return geo
    patterns = [
        r"\b(?:based|located|headquartered)\s+in\s+([A-Z][A-Za-z .'-]{2,45}?)(?:[.,;]| and | with |$)",
        r"\bserving\s+([A-Z][A-Za-z .'-]{2,45}?)(?:[.,;]| and | with |$)",
    ]
    for pattern in patterns:
        m = re.search(pattern, text)
        if m:
            value = _bl_clean(m.group(1), 70)
            if value and value.lower() not in ("the", "our", "your"):
                return value
    if re.search(r"\b(worldwide|globally|around the world)\b", text, re.I):
        return "worldwide"
    tld = host.rsplit(".", 1)[-1].lower()
    countries = {"in": "India", "pk": "Pakistan", "bd": "Bangladesh", "lk": "Sri Lanka",
                 "np": "Nepal", "ae": "UAE", "sa": "Saudi Arabia", "qa": "Qatar",
                 "kw": "Kuwait", "om": "Oman", "gb": "United Kingdom", "uk": "United Kingdom",
                 "au": "Australia", "ca": "Canada", "de": "Germany", "fr": "France",
                 "sg": "Singapore", "my": "Malaysia", "id": "Indonesia", "za": "South Africa"}
    return countries.get(tld, "")

def backlink_ai_autofill(raw_url, ip=""):
    _bl_rate_limit(ip or "unknown")
    final_url, host, page = _bl_fetch_page(raw_url)
    parser = _BacklinkParser()
    try:
        parser.feed(page[:2_000_000])
    except Exception:
        pass
    objects = _bl_schema_objects(parser)
    brand = _bl_brand(parser, objects, host)
    desc = _bl_description(parser, objects, brand)
    keyword = _bl_keyword(parser, brand, desc)
    combined = " ".join([parser.title, desc, keyword, " ".join(parser.headings),
                         parser.meta.get("keywords", ""), " ".join(parser.text_parts[:80])])
    niche = _bl_niche(combined, keyword)
    location = _bl_location(parser, objects, host, combined)
    campaign = (_bl_slug(brand) + "-backlinks")[:60].strip("-") or "backlink-launch"
    fields = {
        "url": final_url,
        "brand": brand,
        "keyword": keyword,
        "niche": niche,
        "location": location,
        "campaign": campaign,
        "description": desc,
    }
    return {
        "ok": True,
        "fields": fields,
        "final_url": final_url,
        "title": parser.title,
        "filled": [k for k, v in fields.items() if v],
        "note": "Fetched from the public website. Please review before generating.",
    }


PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>1QTools Admin — Overview</title><style>
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{font-family:system-ui,-apple-system,'Segoe UI',Arial,sans-serif;color:#eef1ff;margin:0;min-height:100vh;
background:radial-gradient(900px 520px at 88% -8%,rgba(217,70,239,.28),transparent 60%),
radial-gradient(820px 520px at -12% 8%,rgba(34,211,238,.22),transparent 60%),
radial-gradient(700px 500px at 55% 110%,rgba(124,58,237,.30),transparent 60%),
linear-gradient(160deg,#070b1d,#0d1330 60%,#0a0f28)}
a{color:#93c5fd;text-decoration:none}
.sidebar{position:fixed;left:0;top:0;bottom:0;width:244px;z-index:40;padding:22px 16px;display:flex;flex-direction:column;gap:6px;
background:rgba(255,255,255,.055);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
border-right:1px solid rgba(255,255,255,.13)}
.side-brand{display:flex;align-items:center;gap:11px;padding:2px 8px 18px;border-bottom:1px solid rgba(255,255,255,.11);margin-bottom:14px}
.side-brand img{width:42px;height:42px;border-radius:12px;box-shadow:0 8px 24px rgba(124,58,237,.5)}
.side-brand strong{font-size:19px;line-height:1.05;display:block}
.side-brand small{color:#a7aed6;font-size:10.5px;letter-spacing:.15em;text-transform:uppercase}
.side-label{color:#8b93bd;font-size:10.5px;font-weight:800;letter-spacing:.16em;text-transform:uppercase;margin:12px 10px 6px}
.side-nav a{display:flex;align-items:center;gap:11px;color:#c6cbf0;padding:11px 12px;border-radius:13px;font-size:15px;border:1px solid transparent}
.side-nav a:hover{color:#fff;background:rgba(255,255,255,.09);border-color:rgba(255,255,255,.12)}
.side-nav a .ic{width:22px;text-align:center}
.side-foot{margin-top:auto;color:#8b93bd;font-size:12.5px;line-height:1.6;padding:12px 10px 0;border-top:1px solid rgba(255,255,255,.11)}
.main{margin-left:244px;padding:26px 28px 60px;max-width:1180px}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:20px}
.topbar h1{font-size:29px;margin:0;letter-spacing:-.02em}
.topbar .sub{color:#a7aed6;margin:5px 0 0;font-size:14.5px}
.pill{display:inline-flex;align-items:center;gap:8px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);
border-radius:999px;padding:9px 16px;font-size:13.5px;color:#c6cbf0}
.dot{width:9px;height:9px;border-radius:50%;background:#22c55e;box-shadow:0 0 12px #22c55e}
.kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:18px}
.kpi{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.13);border-radius:20px;padding:19px;
backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px)}
.kpi .k-label{color:#a7aed6;font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase}
.kpi .k-num{font-size:37px;font-weight:850;line-height:1.1;margin:7px 0 3px}
.kpi .k-sub{color:#a7aed6;font-size:13px;line-height:1.5}
.card{background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.13);border-radius:22px;
padding:25px;margin-bottom:18px;backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);scroll-margin-top:22px}
h2{font-size:20px;color:#ddd6fe;margin:0 0 8px}
label{display:block;margin:16px 0 6px;color:#a7aed6;font-size:14px}
input,textarea{width:100%;background:rgba(0,0,0,.30);border:1px solid rgba(255,255,255,.18);
border-radius:12px;color:#fff;padding:13px;font-size:16px;font-family:inherit}
textarea{min-height:84px}
.btn{background:linear-gradient(135deg,#7c3aed,#2563eb);color:#fff;border:0;border-radius:13px;
padding:14px 24px;font-size:15.5px;font-weight:650;cursor:pointer;min-height:50px;width:100%;margin-top:16px}
.btn:hover{filter:brightness(1.14)}
.msg{background:rgba(34,197,94,.15);border:1px solid #22c55e;border-radius:14px;padding:14px 16px;margin-bottom:16px}
.err{background:rgba(239,68,68,.15);border-color:#ef4444}
.note{color:#a7aed6;line-height:1.65;font-size:14px}
.check{display:flex;gap:10px;align-items:center;margin-top:16px}.check input{width:22px;height:22px;flex:none}
.status b{color:#f5b942}
.score{font-size:52px;font-weight:850;color:#22c55e;line-height:1}
.kpis{display:flex;gap:24px;flex-wrap:wrap;align-items:center}.kpis .note{margin:0}
.issue{border-top:1px solid rgba(255,255,255,.11);padding:9px 0;font-size:14px;color:#a7aed6;line-height:1.55}
.att-grid{display:grid;grid-template-columns:repeat(10,1fr);gap:8px;margin:14px 0 6px}
.att{border:1px solid rgba(255,255,255,.13);background:rgba(255,255,255,.045);border-radius:13px;
padding:9px 2px;text-align:center;font-size:12px;color:#a7aed6;line-height:1.35}
.att b{display:block;font-size:15px;color:#eef1ff}
.att.present{background:rgba(34,197,94,.16);border-color:rgba(34,197,94,.55);color:#86efac}
.att.present b{color:#fff}
.att.missed{background:rgba(239,68,68,.15);border-color:rgba(239,68,68,.55);color:#fca5a5}
.att.today{border-color:#f5b942;box-shadow:0 0 0 2px rgba(245,185,66,.35)}
.att.future{opacity:.45}
.att-legend{display:flex;gap:16px;flex-wrap:wrap;color:#a7aed6;font-size:12.5px;margin-top:10px}
.auth-wrap{max-width:440px;margin:0 auto;padding:9vh 18px 40px}
.auth-brand{text-align:center;margin-bottom:20px}
.auth-brand img{width:64px;height:64px;border-radius:18px;box-shadow:0 14px 36px rgba(124,58,237,.55)}
.auth-brand h1{font-size:27px;margin:13px 0 4px}

.side-nav a.active{color:#fff;background:linear-gradient(90deg,rgba(34,211,238,.18),rgba(124,58,237,.30),rgba(217,70,239,.16));border-color:rgba(196,181,253,.45);box-shadow:inset 0 1px 0 rgba(255,255,255,.22),0 12px 28px rgba(99,102,241,.22)}
.panel[hidden]{display:none!important}
.mobile-bar{display:none}
.side-overlay{display:none}
.status-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:18px}
.status-card{background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.13);border-radius:20px;padding:20px;backdrop-filter:blur(16px)}
.status-card h3{margin:0 0 7px;font-size:17px}.status-card p{margin:0;color:#a7aed6;line-height:1.6;font-size:14px}
.quick-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px}
.quick{display:flex;align-items:center;gap:11px;min-height:64px;padding:11px 13px;border-radius:16px;background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.13);color:#eef1ff;transition:transform .22s ease,border-color .22s ease,background .22s ease}
.quick:hover{border-color:rgba(196,181,253,.55);background:rgba(255,255,255,.09);transform:translateY(-1px)}
.quick:active{transform:scale(.985)}
.qic{width:40px;height:40px;flex:none;display:grid;place-items:center;border-radius:12px;font-size:19px;background:linear-gradient(145deg,rgba(34,211,238,.22),rgba(124,58,237,.30),rgba(217,70,239,.20));border:1px solid rgba(255,255,255,.16);box-shadow:inset 0 1px 0 rgba(255,255,255,.22)}
.qtx{min-width:0;flex:1}
.quick b{display:block;font-size:14.5px;line-height:1.25;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.quick small{display:block;margin-top:2px;color:#a7aed6;font-size:11.5px;line-height:1.35}
.qarr{flex:none;color:#8b93bd;font-size:20px;line-height:1}
@media(max-width:1180px) and (min-width:901px){.quick-grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.bar-row{display:grid;grid-template-columns:minmax(110px,1.2fr) 2fr 64px;gap:12px;align-items:center;padding:8px 0;border-top:1px solid rgba(255,255,255,.09);font-size:14px}
.bar-row:first-child{border-top:0}.bar-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar-track{height:12px;border-radius:999px;background:rgba(255,255,255,.09);overflow:hidden}
.bar-fill{height:100%;border-radius:999px;background:linear-gradient(90deg,#22d3ee,#7c3aed,#d946ef);min-width:3px;transition:width .6s ease}
.bar-num{text-align:right;color:#c6cbf0;font-weight:700}
.chart{display:flex;align-items:flex-end;gap:8px;height:150px;padding-top:18px}
.chart-col{flex:1;display:flex;flex-direction:column;align-items:center;gap:7px;min-width:0}
.chart-bar{width:100%;max-width:54px;border-radius:10px 10px 4px 4px;background:linear-gradient(180deg,#d946ef,#7c3aed 55%,#2563eb);min-height:4px;transition:height .6s ease}
.chart-col small{color:#8b93bd;font-size:11px;white-space:nowrap}.chart-col b{font-size:13px}
.two-col{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.live-badge{display:inline-flex;align-items:center;gap:8px;color:#86efac;font-weight:800}
@media(max-width:900px){.two-col{grid-template-columns:1fr}.bar-row{grid-template-columns:minmax(92px,1.1fr) 1.6fr 54px;gap:9px}}
@media(max-width:900px){
.mobile-bar{display:flex;position:sticky;top:0;z-index:60;align-items:center;gap:12px;padding:12px 15px;background:rgba(8,12,32,.82);backdrop-filter:blur(22px);border-bottom:1px solid rgba(255,255,255,.13)}
.menu-btn{width:46px;height:46px;border-radius:14px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.08);color:#fff;font-size:23px;cursor:pointer}
.mobile-brand{display:flex;align-items:center;gap:10px;font-weight:800}.mobile-brand img{width:38px;height:38px;border-radius:11px}
.mobile-brand small{display:block;color:#a7aed6;font-weight:600;font-size:11px;letter-spacing:.12em;text-transform:uppercase}
.sidebar{position:fixed;left:0;top:0;bottom:0;width:min(84vw,310px);height:100dvh;z-index:80;display:flex;flex-direction:column;flex-wrap:nowrap;align-items:stretch;padding:22px 16px;border-right:1px solid rgba(255,255,255,.16);border-bottom:0;transform:translateX(-105%);visibility:hidden;transition:transform .38s cubic-bezier(.22,1,.36,1),visibility 0s linear .38s;overflow-y:auto;background:linear-gradient(165deg,rgba(17,24,58,.98),rgba(8,12,34,.98) 60%,rgba(35,16,62,.98));backdrop-filter:blur(24px) saturate(170%);-webkit-backdrop-filter:blur(24px) saturate(170%)}
body.nav-open{overflow:hidden}
body.nav-open .sidebar{transform:none;visibility:visible;transition:transform .38s cubic-bezier(.22,1,.36,1);box-shadow:30px 0 70px rgba(0,0,0,.55)}
.side-overlay{display:block;position:fixed;inset:0;z-index:70;background:rgba(2,4,14,.62);backdrop-filter:blur(3px);opacity:0;pointer-events:none;transition:opacity .3s}
body.nav-open .side-overlay{opacity:1;pointer-events:auto}
.side-brand{border-bottom:1px solid rgba(255,255,255,.11);margin-bottom:14px;padding:2px 8px 18px}
.side-label{display:block}.side-foot{display:block}.side-nav{display:block;width:100%}.side-nav a{display:flex;width:100%;padding:12px;font-size:15px}
.status-grid{grid-template-columns:1fr}
.quick-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}
.quick{gap:9px;min-height:62px;padding:10px}
.qic{width:36px;height:36px;border-radius:11px;font-size:17px}
.quick b{font-size:13.5px}.quick small{font-size:10.5px}
.qarr{display:none}
.quick-grid .quick:last-child{grid-column:span 2}
}
@media(max-width:900px){
.main{margin-left:0;padding:20px 15px 50px}
.kpi-grid{grid-template-columns:1fr 1fr}
.att-grid{grid-template-columns:repeat(6,1fr)}
.card{padding:19px 16px}
}
@media(max-width:430px){.kpi-grid{grid-template-columns:1fr 1fr;gap:10px}.kpi{padding:15px}.kpi .k-num{font-size:29px}
.att-grid{grid-template-columns:repeat(5,1fr)}}
</style></head><body>
<div class="mobile-bar"><button class="menu-btn" id="menuBtn" aria-label="Open menu" aria-expanded="false">☰</button>
<div class="mobile-brand"><img src="https://1qtools.com/logo.png" alt="1QTools"><div>1QTools<small>Admin Panel</small></div></div></div>
<div class="side-overlay" id="sideOverlay"></div>
<aside class="sidebar" id="sidebar">
<div class="side-brand"><img src="https://1qtools.com/logo.png" alt="1QTools">
<div><strong>1QTools</strong><small>Admin Panel</small></div></div>
<nav class="side-nav" aria-label="Admin sections">
<div class="side-label">Main</div>
<a href="#overview" data-nav="overview"><span class="ic">▦</span>Overview</a>
<a href="#visitors" data-nav="visitors"><span class="ic">📊</span>Visitors</a>
<div class="side-label">Agents</div>
<a href="#bot" data-nav="bot"><span class="ic">🧪</span>Bot Test Agent</a>
<a href="#design" data-nav="design"><span class="ic">🎨</span>Design Audit</a>
<a href="#attendance" data-nav="attendance"><span class="ic">🗓</span>Attendance</a>
<a href="#seo" data-nav="seo"><span class="ic">🤖</span>SEO Agent</a>
<div class="side-label">Money</div>
<a href="#adsense" data-nav="adsense"><span class="ic">💰</span>AdSense</a>
<div class="side-label">System</div>
<a href="#settings" data-nav="settings"><span class="ic">⚙</span>Settings</a>
<a href="https://1qtools.com/" target="_blank" rel="noopener"><span class="ic">↗</span>Open 1QTools</a>
<a href="https://1quant.dev/" target="_blank" rel="noopener"><span class="ic">↗</span>Open 1QUANT</a>
</nav>
<div class="side-foot">1QTools by 1QUANT<br>Daily bot + SEO agents run automatically.</div>
</aside>
<main class="main">
<div class="topbar"><div><h1 id="pageTitle">Overview</h1>
<p class="sub" id="pageSub">Complete system status at a glance.</p></div>
<span class="pill"><span class="dot"></span>1qtools.com live</span></div>
{body}</main>
<script>
(function(){try{
var meta={overview:["Overview","Complete system status at a glance."],
visitors:["Visitors","Real-time visits, live users and most-used tools."],
bot:["Bot Test Agent","Daily tool testing, bug log and user errors."],
design:["Design Audit","Design score and findings waiting for approval. Auto-redesign is OFF."],
attendance:["Attendance","Daily bot attendance for the 30-day programme."],
seo:["SEO Agent","Automatic SEO audit, fixes and IndexNow."],
adsense:["AdSense","Ad code, publisher ID and ad unit slots."],
settings:["Settings","Admin password and account security."]};
function current(){var h=(location.hash||"#overview").slice(1);return meta[h]?h:"overview";}
function show(){var id=current();
document.querySelectorAll("[data-panel]").forEach(function(el){el.classList.add("panel");el.hidden=(el.getAttribute("data-panel")!==id);});
Object.keys(meta).forEach(function(k){var el=document.getElementById(k);if(el&&!el.hasAttribute("data-panel")){el.classList.add("panel");el.hidden=(k!==id);}});
document.querySelectorAll("[data-nav]").forEach(function(a){var on=a.getAttribute("data-nav")===id;a.classList.toggle("active",on);if(on)a.setAttribute("aria-current","page");else a.removeAttribute("aria-current");});
var t=document.getElementById("pageTitle"),sub=document.getElementById("pageSub");
if(t)t.textContent=meta[id][0];if(sub)sub.textContent=meta[id][1];
document.title="1QTools Admin — "+meta[id][0];
document.body.classList.remove("nav-open");
var b=document.getElementById("menuBtn");if(b)b.setAttribute("aria-expanded","false");
window.scrollTo({top:0,behavior:"auto"});}
var btn=document.getElementById("menuBtn"),ov=document.getElementById("sideOverlay");
if(btn)btn.addEventListener("click",function(){var open=document.body.classList.toggle("nav-open");btn.setAttribute("aria-expanded",open?"true":"false");});
if(ov)ov.addEventListener("click",function(){document.body.classList.remove("nav-open");if(btn)btn.setAttribute("aria-expanded","false");});
document.querySelectorAll('a[href^="#"]').forEach(function(a){var id=(a.getAttribute("href")||"").slice(1);
if(!meta[id])return;a.addEventListener("click",function(ev){ev.preventDefault();
if(location.hash==="#"+id){show();}else{location.hash=id;}});});
window.addEventListener("hashchange",show);show();
/* Real-time visitor analytics: refresh numbers every 10 seconds while
   the Overview or Visitors section is open. */
function esc(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c];});}
function setText(id,v){var el=document.getElementById(id);if(el)el.textContent=v;}
function bars(id,rows,empty){var el=document.getElementById(id);if(!el)return;
if(!rows||!rows.length){el.innerHTML='<div class="issue">'+esc(empty)+'</div>';return;}
var max=Math.max.apply(null,rows.map(function(r){return r.views||0;}))||1;
el.innerHTML=rows.map(function(r){return '<div class="bar-row"><span class="bar-name" title="'+esc(r.name)+'">'+esc(r.name)+'</span><span class="bar-track"><span class="bar-fill" style="display:block;width:'+Math.max(3,Math.round((r.views||0)*100/max))+'%"></span></span><span class="bar-num">'+(r.views||0)+' · '+(r.pct||0)+'%</span></div>';}).join("");}
function renderAnalytics(d){if(!d)return;
setText("ov-live",d.live_now);setText("ov-today-visitors",d.today_visitors);
setText("ov-today-views",d.today_views);setText("ov-total-views",d.total_views);
setText("ov-most-tool",d.most_used_today?d.most_used_today.name:"—");
setText("ov-most-tool-sub",d.most_used_today?(d.most_used_today.views+" views today · sabse zyada use"):"Aaj abhi koi tool view nahi");
setText("v-live",d.live_now);setText("v-today-visitors",d.today_visitors);
setText("v-today-views",d.today_views);setText("v-total-views",d.total_views);
setText("v-sessions",d.today_sessions);setText("v-yesterday",d.yesterday_visitors+" visitors · "+d.yesterday_views+" views");
setText("v-updated","Updated "+d.updated_at+" · har 10 second mein auto-refresh");
setText("v-most-tool",d.most_used_today?d.most_used_today.name:"—");
setText("v-most-tool-sub",d.most_used_today?(d.most_used_today.views+" views aaj ("+d.most_used_today.pct+"%)"):"Aaj abhi koi tool view nahi");
bars("v-top-today",d.top_tools_today,"Aaj abhi koi tool use nahi hua.");
bars("v-top-all",d.top_tools_all,"Abhi tak koi tool view record nahi hua.");
bars("v-devices",d.devices_today,"Aaj ka device data abhi nahi.");
bars("v-referrers",d.referrers_today,"Aaj ka referrer data abhi nahi.");
var live=document.getElementById("v-live-list");
if(live){live.innerHTML=(d.live&&d.live.length)?d.live.map(function(v){return '<div class="issue">🟢 <b>'+esc(v.name||v.path)+'</b> <small>'+esc(v.path)+' · '+esc(v.device)+(v.minutes?" · "+v.minutes+" min se online":" · abhi aya")+'</small></div>';}).join(""):'<div class="issue">Abhi koi visitor live nahi hai.</div>';}
var recent=document.getElementById("v-recent");
if(recent){recent.innerHTML=(d.recent&&d.recent.length)?d.recent.map(function(v){return '<div class="issue"><b>'+esc(v.name||v.path)+'</b> <small>'+esc(v.path)+' · '+esc(v.device)+' · '+esc(v.ref)+' · '+esc(v.time)+'</small></div>';}).join(""):'<div class="issue">Abhi tak koi visit record nahi hua. Counting aaj se start hui hai.</div>';}
var chart=document.getElementById("v-last7");
if(chart&&d.last7){var max=Math.max.apply(null,d.last7.map(function(x){return x.views||0;}))||1;
chart.innerHTML=d.last7.map(function(x){return '<div class="chart-col" title="'+esc(x.date)+': '+x.visitors+' visitors"><b>'+x.views+'</b><div class="chart-bar" style="height:'+Math.max(4,Math.round((x.views||0)*92/max))+'px"></div><small>'+esc(x.label)+'</small></div>';}).join("");}
var hours=document.getElementById("v-hours");
if(hours&&d.hours_today){var peak=d.hours_today.reduce(function(a,b){return b.views>a.views?b:a;},{hour:0,views:0});
hours.textContent=peak.views?("Sabse busy hour aaj: "+peak.hour+":00–"+((peak.hour+1)%24)+":00 IST ("+peak.views+" views)"):"Aaj ke hourly views abhi nahi aye.";}}
function pollAnalytics(){var h=(location.hash||"#overview").slice(1);
if(document.hidden||(h!=="overview"&&h!=="visitors"))return;
fetch(location.pathname+"?analytics=1",{credentials:"same-origin",cache:"no-store"})
.then(function(r){return r.ok?r.json():null;}).then(renderAnalytics).catch(function(){});}
setInterval(pollAnalytics,10000);
}catch(e){}})();
</script>
</body></html>"""

PAGE_AUTH = """<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>1QTools Admin Login</title><style>
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{font-family:system-ui,-apple-system,'Segoe UI',Arial,sans-serif;color:#eef1ff;margin:0;min-height:100vh;
background:radial-gradient(900px 520px at 88% -8%,rgba(217,70,239,.28),transparent 60%),
radial-gradient(820px 520px at -12% 8%,rgba(34,211,238,.22),transparent 60%),
radial-gradient(700px 500px at 55% 110%,rgba(124,58,237,.30),transparent 60%),
linear-gradient(160deg,#070b1d,#0d1330 60%,#0a0f28)}
a{color:#93c5fd;text-decoration:none}
.sidebar{position:fixed;left:0;top:0;bottom:0;width:244px;z-index:40;padding:22px 16px;display:flex;flex-direction:column;gap:6px;
background:rgba(255,255,255,.055);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);
border-right:1px solid rgba(255,255,255,.13)}
.side-brand{display:flex;align-items:center;gap:11px;padding:2px 8px 18px;border-bottom:1px solid rgba(255,255,255,.11);margin-bottom:14px}
.side-brand img{width:42px;height:42px;border-radius:12px;box-shadow:0 8px 24px rgba(124,58,237,.5)}
.side-brand strong{font-size:19px;line-height:1.05;display:block}
.side-brand small{color:#a7aed6;font-size:10.5px;letter-spacing:.15em;text-transform:uppercase}
.side-label{color:#8b93bd;font-size:10.5px;font-weight:800;letter-spacing:.16em;text-transform:uppercase;margin:12px 10px 6px}
.side-nav a{display:flex;align-items:center;gap:11px;color:#c6cbf0;padding:11px 12px;border-radius:13px;font-size:15px;border:1px solid transparent}
.side-nav a:hover{color:#fff;background:rgba(255,255,255,.09);border-color:rgba(255,255,255,.12)}
.side-nav a .ic{width:22px;text-align:center}
.side-foot{margin-top:auto;color:#8b93bd;font-size:12.5px;line-height:1.6;padding:12px 10px 0;border-top:1px solid rgba(255,255,255,.11)}
.main{margin-left:244px;padding:26px 28px 60px;max-width:1180px}
.topbar{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:20px}
.topbar h1{font-size:29px;margin:0;letter-spacing:-.02em}
.topbar .sub{color:#a7aed6;margin:5px 0 0;font-size:14.5px}
.pill{display:inline-flex;align-items:center;gap:8px;background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14);
border-radius:999px;padding:9px 16px;font-size:13.5px;color:#c6cbf0}
.dot{width:9px;height:9px;border-radius:50%;background:#22c55e;box-shadow:0 0 12px #22c55e}
.kpi-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:18px}
.kpi{background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.13);border-radius:20px;padding:19px;
backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px)}
.kpi .k-label{color:#a7aed6;font-size:12px;font-weight:700;letter-spacing:.1em;text-transform:uppercase}
.kpi .k-num{font-size:37px;font-weight:850;line-height:1.1;margin:7px 0 3px}
.kpi .k-sub{color:#a7aed6;font-size:13px;line-height:1.5}
.card{background:rgba(255,255,255,.055);border:1px solid rgba(255,255,255,.13);border-radius:22px;
padding:25px;margin-bottom:18px;backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);scroll-margin-top:22px}
h2{font-size:20px;color:#ddd6fe;margin:0 0 8px}
label{display:block;margin:16px 0 6px;color:#a7aed6;font-size:14px}
input,textarea{width:100%;background:rgba(0,0,0,.30);border:1px solid rgba(255,255,255,.18);
border-radius:12px;color:#fff;padding:13px;font-size:16px;font-family:inherit}
textarea{min-height:84px}
.btn{background:linear-gradient(135deg,#7c3aed,#2563eb);color:#fff;border:0;border-radius:13px;
padding:14px 24px;font-size:15.5px;font-weight:650;cursor:pointer;min-height:50px;width:100%;margin-top:16px}
.btn:hover{filter:brightness(1.14)}
.msg{background:rgba(34,197,94,.15);border:1px solid #22c55e;border-radius:14px;padding:14px 16px;margin-bottom:16px}
.err{background:rgba(239,68,68,.15);border-color:#ef4444}
.note{color:#a7aed6;line-height:1.65;font-size:14px}
.check{display:flex;gap:10px;align-items:center;margin-top:16px}.check input{width:22px;height:22px;flex:none}
.status b{color:#f5b942}
.score{font-size:52px;font-weight:850;color:#22c55e;line-height:1}
.kpis{display:flex;gap:24px;flex-wrap:wrap;align-items:center}.kpis .note{margin:0}
.issue{border-top:1px solid rgba(255,255,255,.11);padding:9px 0;font-size:14px;color:#a7aed6;line-height:1.55}
.att-grid{display:grid;grid-template-columns:repeat(10,1fr);gap:8px;margin:14px 0 6px}
.att{border:1px solid rgba(255,255,255,.13);background:rgba(255,255,255,.045);border-radius:13px;
padding:9px 2px;text-align:center;font-size:12px;color:#a7aed6;line-height:1.35}
.att b{display:block;font-size:15px;color:#eef1ff}
.att.present{background:rgba(34,197,94,.16);border-color:rgba(34,197,94,.55);color:#86efac}
.att.present b{color:#fff}
.att.missed{background:rgba(239,68,68,.15);border-color:rgba(239,68,68,.55);color:#fca5a5}
.att.today{border-color:#f5b942;box-shadow:0 0 0 2px rgba(245,185,66,.35)}
.att.future{opacity:.45}
.att-legend{display:flex;gap:16px;flex-wrap:wrap;color:#a7aed6;font-size:12.5px;margin-top:10px}
.auth-wrap{max-width:440px;margin:0 auto;padding:9vh 18px 40px}
.auth-brand{text-align:center;margin-bottom:20px}
.auth-brand img{width:64px;height:64px;border-radius:18px;box-shadow:0 14px 36px rgba(124,58,237,.55)}
.auth-brand h1{font-size:27px;margin:13px 0 4px}
@media(max-width:900px){
.sidebar{position:static;width:auto;flex-direction:row;flex-wrap:wrap;align-items:center;padding:14px 16px;border-right:0;border-bottom:1px solid rgba(255,255,255,.13)}
.side-brand{border-bottom:0;margin:0;padding:0 10px 0 0}
.side-label,.side-foot{display:none}
.side-nav{display:flex;gap:4px;flex-wrap:wrap}
.side-nav a{padding:9px 11px;font-size:14px}
.main{margin-left:0;padding:20px 15px 50px}
.kpi-grid{grid-template-columns:1fr 1fr}
.att-grid{grid-template-columns:repeat(6,1fr)}
.card{padding:19px 16px}
}
@media(max-width:430px){.kpi-grid{grid-template-columns:1fr 1fr;gap:10px}.kpi{padding:15px}.kpi .k-num{font-size:29px}
.att-grid{grid-template-columns:repeat(5,1fr)}}
</style></head><body>
<div class="auth-wrap"><div class="auth-brand">
<img src="https://1qtools.com/logo.png" alt="1QTools"><h1>1QTools Admin</h1>
<p class="note">Bot Test Agent · SEO Agent · AdSense</p></div>
{body}</div></body></html>"""


# Liquid Glass layer for Admin login + dashboard (owner request 2026-12-23).
LIQUID_CSS = """
:root{--liquid-ease:cubic-bezier(.22,1,.36,1);--glass-fill:linear-gradient(145deg,rgba(255,255,255,.105),rgba(255,255,255,.035) 48%,rgba(96,165,250,.055));--glass-edge:rgba(255,255,255,.18);--glass-shadow:0 18px 45px rgba(0,0,0,.28),inset 0 1px 0 rgba(255,255,255,.22),inset 0 -1px 0 rgba(255,255,255,.045)}
html{background:#070b1d}body{position:relative;isolation:isolate;overflow-x:hidden}
body::before,body::after{content:"";position:fixed;z-index:-1;pointer-events:none;border-radius:50%;filter:blur(54px) saturate(165%);opacity:.72;will-change:transform}
body::before{width:min(62vw,720px);height:min(62vw,720px);left:-18vw;top:-24vh;background:radial-gradient(circle at 35% 35%,rgba(34,211,238,.52),rgba(59,130,246,.24) 42%,transparent 72%);animation:liquid-admin-a 18s ease-in-out infinite alternate}
body::after{width:min(68vw,780px);height:min(68vw,780px);right:-24vw;top:18vh;background:radial-gradient(circle at 62% 38%,rgba(217,70,239,.42),rgba(139,92,246,.25) 44%,transparent 72%);animation:liquid-admin-b 22s ease-in-out infinite alternate}
@keyframes liquid-admin-a{from{transform:translate3d(0,0,0) scale(1)}to{transform:translate3d(11vw,9vh,0) scale(1.16)}}
@keyframes liquid-admin-b{from{transform:translate3d(0,0,0) scale(1.08)}to{transform:translate3d(-10vw,13vh,0) scale(.94)}}
.sidebar{background:linear-gradient(165deg,rgba(255,255,255,.09),rgba(255,255,255,.035) 55%,rgba(217,70,239,.055));border-right-color:var(--glass-edge);box-shadow:24px 0 64px rgba(0,0,0,.34),inset -1px 0 0 rgba(255,255,255,.14);backdrop-filter:blur(28px) saturate(175%);-webkit-backdrop-filter:blur(28px) saturate(175%)}
.side-brand img,.auth-brand img{transition:transform .45s var(--liquid-ease),filter .3s ease}
.side-brand:hover img{transform:translateY(-2px) rotate(-3deg) scale(1.05);filter:brightness(1.12)}
.side-nav a{position:relative;overflow:hidden;isolation:isolate;transition:color .25s ease,background .25s ease,border-color .25s ease,transform .38s var(--liquid-ease),box-shadow .3s ease}
.side-nav a:hover{transform:translateX(4px);background:linear-gradient(90deg,rgba(34,211,238,.14),rgba(139,92,246,.18),rgba(217,70,239,.10));border-color:rgba(255,255,255,.16);box-shadow:inset 0 1px 0 rgba(255,255,255,.2),0 12px 28px rgba(59,130,246,.16)}
.main{position:relative;z-index:1;animation:liquid-admin-page .58s var(--liquid-ease) both}
@keyframes liquid-admin-page{from{opacity:0;transform:translateY(16px);filter:blur(5px)}to{opacity:1;transform:none;filter:none}}
.pill{background:var(--glass-fill);border-color:var(--glass-edge);box-shadow:var(--glass-shadow);backdrop-filter:blur(18px) saturate(170%);-webkit-backdrop-filter:blur(18px) saturate(170%)}
.dot{animation:liquid-live-pulse 2.2s ease-in-out infinite}
@keyframes liquid-live-pulse{0%,100%{box-shadow:0 0 8px #22c55e}50%{box-shadow:0 0 18px #22c55e,0 0 0 6px rgba(34,197,94,.12)}}
.kpi,.card{position:relative;overflow:hidden;isolation:isolate;background:var(--glass-fill);border-color:var(--glass-edge);box-shadow:var(--glass-shadow);backdrop-filter:blur(22px) saturate(175%);-webkit-backdrop-filter:blur(22px) saturate(175%);transition:transform .42s var(--liquid-ease),border-color .28s ease,box-shadow .35s ease;animation:liquid-admin-card .62s var(--liquid-ease) backwards}
.kpi:nth-child(2){animation-delay:.05s}.kpi:nth-child(3){animation-delay:.1s}.kpi:nth-child(4){animation-delay:.15s}
@keyframes liquid-admin-card{from{opacity:0;transform:translateY(18px) scale(.97);filter:blur(4px)}to{opacity:1;transform:none;filter:none}}
.kpi:hover,.card:hover{transform:translateY(-4px);border-color:rgba(196,181,253,.62);box-shadow:0 24px 54px rgba(37,99,235,.26),inset 0 1px 0 rgba(255,255,255,.3)}
.liquid-surface{--mx:50%;--my:50%}
.liquid-surface::before{content:"";position:absolute;inset:0;z-index:0;pointer-events:none;border-radius:inherit;background:radial-gradient(260px circle at var(--mx) var(--my),rgba(255,255,255,.22),rgba(103,232,249,.10) 34%,transparent 68%);opacity:0;transition:opacity .32s ease}
.liquid-surface:hover::before,.liquid-surface:focus-within::before{opacity:1}
.liquid-surface>*{position:relative;z-index:1}
.liquid-ripple{position:absolute;z-index:2;border-radius:50%;pointer-events:none;background:radial-gradient(circle,rgba(255,255,255,.48),rgba(103,232,249,.20) 45%,transparent 70%);transform:translate(-50%,-50%) scale(0);animation:liquid-admin-ripple .68s var(--liquid-ease) forwards}
@keyframes liquid-admin-ripple{to{transform:translate(-50%,-50%) scale(1);opacity:0}}
input,textarea{background:linear-gradient(145deg,rgba(255,255,255,.075),rgba(0,0,0,.24));border-color:rgba(255,255,255,.16);box-shadow:inset 0 1px 0 rgba(255,255,255,.12),inset 0 10px 24px rgba(0,0,0,.12);outline:none;transition:border-color .25s ease,box-shadow .32s ease,transform .32s var(--liquid-ease)}
input:focus,textarea:focus{border-color:rgba(103,232,249,.78);box-shadow:0 0 0 4px rgba(34,211,238,.13),0 16px 38px rgba(59,130,246,.18),inset 0 1px 0 rgba(255,255,255,.2)}
.btn{position:relative;overflow:hidden;isolation:isolate;background:linear-gradient(135deg,rgba(34,211,238,.92),rgba(59,130,246,.94) 38%,rgba(124,58,237,.96) 72%,rgba(217,70,239,.9));box-shadow:0 16px 38px rgba(99,102,241,.34),inset 0 1px 0 rgba(255,255,255,.42),inset 0 -12px 24px rgba(0,0,0,.13);transition:transform .38s var(--liquid-ease),filter .25s ease,box-shadow .32s ease}
.btn::after{content:"";position:absolute;inset:-40% auto -40% -35%;width:34%;z-index:0;pointer-events:none;background:linear-gradient(100deg,transparent,rgba(255,255,255,.46),transparent);transform:skewX(-18deg);transition:left .65s var(--liquid-ease)}
.btn:hover{transform:translateY(-2px);filter:brightness(1.08);box-shadow:0 21px 46px rgba(99,102,241,.42),inset 0 1px 0 rgba(255,255,255,.48)}
.btn:hover::after{left:112%}.btn:active{transform:scale(.965)}
.att{transition:transform .35s var(--liquid-ease),border-color .25s ease,background .25s ease}
.att:hover{transform:translateY(-3px) scale(1.04)}
.msg{backdrop-filter:blur(18px) saturate(165%);-webkit-backdrop-filter:blur(18px) saturate(165%);box-shadow:var(--glass-shadow)}
.auth-wrap{position:relative;z-index:1;animation:liquid-login-in .72s var(--liquid-ease) both}
@keyframes liquid-login-in{from{opacity:0;transform:translateY(28px) scale(.965);filter:blur(7px)}to{opacity:1;transform:none;filter:none}}
.auth-brand img{animation:liquid-login-float 4.8s ease-in-out infinite}
@keyframes liquid-login-float{0%,100%{transform:translateY(0) rotate(-1deg)}50%{transform:translateY(-6px) rotate(2deg)}}
.auth-wrap .card{border-radius:28px;padding:30px 26px}
a:focus-visible,button:focus-visible,input:focus-visible,textarea:focus-visible{outline:2px solid rgba(103,232,249,.9);outline-offset:3px}
@media(max-width:640px){body::before{filter:blur(42px) saturate(155%);opacity:.58}body::after{filter:blur(46px) saturate(155%);opacity:.55}.kpi,.card{backdrop-filter:blur(14px) saturate(160%);-webkit-backdrop-filter:blur(14px) saturate(160%)}}
@media(hover:none){.kpi:hover,.card:hover,.side-nav a:hover{transform:none}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}body::before,body::after,.dot,.auth-brand img{animation:none!important}.main,.kpi,.card,.auth-wrap{animation:none!important}*,*::before,*::after{transition-duration:.01ms!important}}
"""
LIQUID_JS = """
<script>
(function(){try{
var reduce=window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches;
if(reduce)return;
var surfaces=".card,.kpi,.side-nav a,.btn,.pill";
var ripples=".side-nav a,.btn";
var frame=0,pending=null;
function paint(){frame=0;if(!pending)return;var p=pending;pending=null;var r=p.el.getBoundingClientRect();if(!r.width||!r.height)return;
p.el.style.setProperty("--mx",Math.max(0,Math.min(100,(p.x-r.left)/r.width*100))+"%");
p.el.style.setProperty("--my",Math.max(0,Math.min(100,(p.y-r.top)/r.height*100))+"%");}
document.addEventListener("pointermove",function(e){if(!e.target.closest)return;var el=e.target.closest(surfaces);if(!el)return;
el.classList.add("liquid-surface");pending={el:el,x:e.clientX,y:e.clientY};if(!frame)frame=requestAnimationFrame(paint);},{passive:true});
document.addEventListener("pointerdown",function(e){if(!e.target.closest)return;var el=e.target.closest(ripples);if(!el)return;
el.classList.add("liquid-surface");var r=el.getBoundingClientRect();if(!r.width||!r.height)return;
var s=document.createElement("span"),size=Math.max(r.width,r.height)*2.15;s.className="liquid-ripple";
s.style.width=size+"px";s.style.height=size+"px";s.style.left=(e.clientX-r.left)+"px";s.style.top=(e.clientY-r.top)+"px";
el.appendChild(s);setTimeout(function(){s.remove();},720);},{passive:true});
document.body.classList.add("liquid-glass-ready");
}catch(e){}})();
</script>
"""
PAGE = PAGE.replace("</style>", LIQUID_CSS + "</style>", 1).replace("</body>", LIQUID_JS + "</body>", 1)
PAGE_AUTH = PAGE_AUTH.replace("</style>", LIQUID_CSS + "</style>", 1).replace("</body>", LIQUID_JS + "</body>", 1)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send_html(self, body, code=200, headers=None, app=False):
        data = (PAGE if app else PAGE_AUTH).replace("{body}", body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Robots-Tag", "noindex,nofollow")
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(data)
    def base(self):
        """Admin base path from nginx (secret link). All Admin links,
        forms and redirects are built from this absolute path, so a
        click can never resolve relative to the wrong page."""
        b = self.headers.get("X-Admin-Base", "")
        if re.fullmatch(r"/[A-Za-z0-9._~/-]+/", b or "") and ".." not in b:
            return b
        return "./"
    def url(self, path=""):
        return self.base() + path.lstrip("/")
    def redirect(self, to="./", headers=None):
        if to in ("", "/") or to.startswith("./"):
            to = self.base() + to[2:] if to.startswith("./") else self.base()
        self.send_response(303); self.send_header("Location", to)
        for k, v in (headers or {}).items(): self.send_header(k, v)
        self.end_headers()
    def session(self):
        if getattr(self, "_session_cache", None) is not None:
            return self._session_cache or None
        cookie = self.headers.get("Cookie", "")
        # Accept ANY valid ads_session cookie: browsers can send an old
        # duplicate cookie alongside the new one, and picking only the
        # first used to log the owner out on click.
        token = ""
        for m in re.finditer(r'ads_session=([a-f0-9]+)', cookie):
            if valid_session(m.group(1)):
                token = m.group(1)
                touch_session(token)
                break
        self._session_cache = token
        return token or None
    def csrf(self):
        tok = self.session() or ""
        return hmac.new(tok.encode(), b"quanttools-admin", hashlib.sha256).hexdigest()[:32]
    def csrf_field(self):
        return f'<input type="hidden" name="csrf" value="{self.csrf()}">'
    def form(self):
        n = int(self.headers.get("Content-Length", 0))
        return {k: v[0] for k, v in parse_qs(self.rfile.read(n).decode()).items()}


    def seo_card(self):
        if not seo_agent:
            return '<div class="card" id="seo" data-panel="seo"><h2>🤖 Auto SEO Agent</h2><p class="note">SEO Agent module not installed.</p></div>'
        cfg = seo_agent.get_config(); rep = seo_agent.get_report()
        score = rep.get("score", "—")
        issues = rep.get("issues", [])[:8]
        issue_html = "".join(
            f'<div class="issue">⚠ {html.escape(i["issue"])}<br><small>{html.escape(i["url"])}</small></div>'
            for i in issues) or '<div class="issue">✅ No SEO issues found in the last run.</div>'
        fixes = "".join(f'<div class="issue">✔ {html.escape(f)}</div>' for f in rep.get("fixes", []))
        chk = lambda k: "checked" if cfg.get(k) else ""
        return f'''<div class="card" id="seo" data-panel="seo"><h2>🤖 Auto SEO Agent</h2>
        <div class="kpis"><div class="score">{score}<small style="font-size:18px;color:#a7aed6">/100</small></div>
        <p class="note">SEO score<br>Last run: <b>{html.escape(str(rep.get("run_at", "not run yet")))}</b>
        ({html.escape(str(rep.get("source", "-")))})<br>
        Pages: <b>{rep.get("pages", "-")}</b> · Tools: <b>{rep.get("tools", "-")}</b> ·
        Issues: <b>{rep.get("issue_count", "-")}</b><br>
        IndexNow (Bing/Yandex): <b>{html.escape(str((rep.get("indexnow") or {}).get("status", "-")))}</b></p></div>
        <p class="note">Daily auto-run audits every tool page and auto-fixes titles, descriptions, content,
        schema, internal links and sitemap, then pings IndexNow. For Google, submit
        <b>https://1qtools.com/sitemap.xml</b> once in Google Search Console.</p>
        {fixes}{issue_html}
        <form method="post" action="{self.url('seo_run')}">{self.csrf_field()}
        <button class="btn">▶ Run SEO Agent Now</button></form>
        <p class="note" style="margin-top:12px"><a href="{self.url('?report=1')}">⬇ Download SEO report (JSON)</a> ·
        <a href="https://1qtools.com/sitemap.xml" target="_blank">Sitemap</a></p>
        <form method="post" action="{self.url('seo_save')}">{self.csrf_field()}
        <div class="check"><input type="checkbox" name="auto" id="seo-auto" {chk("auto")}>
        <label for="seo-auto" style="margin:0">Daily auto SEO run (3:30 AM IST)</label></div>
        <div class="check"><input type="checkbox" name="autofix" id="seo-fix" {chk("autofix")}>
        <label for="seo-fix" style="margin:0">Auto-fix pages + sitemap</label></div>
        <div class="check"><input type="checkbox" name="indexnow" id="seo-idx" {chk("indexnow")}>
        <label for="seo-idx" style="margin:0">IndexNow ping on changes (Bing/Yandex)</label></div>
        <label>Google Search Console verification (paste meta tag or code, optional)</label>
        <input name="google_verification" value="{html.escape(cfg.get("google_verification", ""))}"
               placeholder="google-site-verification code">
        <label>Bing Webmaster verification (paste meta tag or code, optional)</label>
        <input name="bing_verification" value="{html.escape(cfg.get("bing_verification", ""))}"
               placeholder="msvalidate.01 code">
        <button class="btn">Save SEO Settings</button></form></div>'''

    def bot_card(self):
        if not bot_agent:
            return '<div class="card" id="bot" data-panel="bot"><h2>🧪 Daily Bot Test Agent</h2><p class="note">Bot module not installed.</p></div>'
        st = bot_agent.programme_status(); rep = bot_agent.get_report()
        bugs = [b for b in bot_agent.get_bugs() if b.get("status") == "open"]
        fixed = [b for b in bot_agent.get_bugs() if b.get("status") == "fixed"][:5]
        uerrs = bot_agent.get_user_errors()
        bug_html = "".join(
            f'<div class="issue">🐛 <b>{html.escape(b["tool"])}</b> — {html.escape(b["check"])}'
            f'<br><small>{html.escape(b.get("detail", ""))} · first {html.escape(b.get("first_seen", ""))}'
            f' · seen {b.get("count", 1)}x</small></div>' for b in bugs[:10]) \
            or '<div class="issue">✅ No open bugs. All tools passed the last bot run.</div>'
        fixed_html = "".join(
            f'<div class="issue">✔ Fixed: {html.escape(b["tool"])} — {html.escape(b["check"])}'
            f' <small>({html.escape(b.get("fixed_at", ""))})</small></div>' for b in fixed)
        uerr_html = "".join(
            f'<div class="issue">⚠ {html.escape(e["message"])}<br><small>{html.escape(e.get("url", ""))}'
            f' · {html.escape(e.get("last_seen", ""))} · {e.get("count", 1)}x</small></div>'
            for e in uerrs[:10]) \
            or '<div class="issue">✅ No user browser errors reported yet.</div>'
        pause_btn = ('<button class="btn" style="background:rgba(255,255,255,.12)">▶ Resume Daily Bot</button>'
                     if st["phase"] == "paused" else
                     '<button class="btn" style="background:rgba(255,255,255,.12)">⏸ Pause Daily Bot</button>')
        return f'''<div class="card" id="bot" data-panel="bot"><h2>🧪 Daily Bot Test Agent — 30 Days</h2>
        <div class="kpis"><div class="score">{rep.get("score", "—")}<small style="font-size:18px;color:#a7aed6">/100</small></div>
        <p class="note">Test score · <b>Day {st["day"]} of {st["days"]}</b> ({html.escape(st["phase"])})<br>
        Programme: <b>{html.escape(st["started_on"])}</b> → <b>{html.escape(st["ends_on"])}</b> ·
        Runs: <b>{st["runs"]}</b><br>
        Last run: <b>{html.escape(str(rep.get("run_at", "not run yet")))}</b>
        ({html.escape(str(rep.get("source", "-")))})<br>
        Tools: <b>{rep.get("tools", "-")}</b> · Checks: <b>{rep.get("passed", "-")}/{rep.get("checks", "-")} passed</b> ·
        Open bugs: <b>{len(bugs)}</b> · User errors: <b>{len(uerrs)}</b></p></div>
        <p class="note">Every day at 4:00 AM IST the bot opens <b>1qtools.com directly</b>,
        visits every tool page live, checks each
        tool's code and core logic, and logs any bug below. Real visitor browser errors also
        appear here automatically. After day {st["days"]} it stops by itself — restart anytime.</p>
        <h2 style="margin-top:18px">🐛 Bug Log</h2>{bug_html}{fixed_html}
        <h2 style="margin-top:18px">👤 User Error Log</h2>{uerr_html}
        <form method="post" action="{self.url('bot_run')}">{self.csrf_field()}
        <button class="btn">▶ Run Bot Test Now</button></form>
        <form method="post" action="{self.url('bot_pause')}">{self.csrf_field()}{pause_btn}</form>
        <form method="post" action="{self.url('bot_restart')}">{self.csrf_field()}
        <button class="btn" style="background:rgba(255,255,255,.12)">↻ Restart 30 Days From Today</button></form>
        <form method="post" action="{self.url('bot_clear_errors')}">{self.csrf_field()}
        <button class="btn" style="background:rgba(255,255,255,.12)">Clear User Error Log</button></form>
        <p class="note" style="margin-top:12px"><a href="{self.url('?botreport=1')}">⬇ Download bot report (JSON)</a></p></div>'''

    def design_card(self):
        """Design Audit, approval mode: the bot only logs findings as
        "Waiting for approval". It never changes the design itself;
        changes happen only after the owner approves (2026-12-23)."""
        if not bot_agent or not hasattr(bot_agent, "get_design"):
            return ""
        d = bot_agent.get_design()
        redesign = d.get("redesign") or {}
        past_log = bot_agent.get_redesign_log()
        design_log = (bot_agent.get_design_log()
                      if hasattr(bot_agent, "get_design_log") else [])
        issues = d.get("issues") or []
        issue_html = "".join(
            f'<div class="issue">🎨 <b>{html.escape(str(i.get("tool", "")))}</b> — '
            f'{html.escape(str(i.get("message", "")))}</div>'
            for i in issues[:8]) \
            or '<div class="issue">✅ Design looks right — no design issue found.</div>'
        worst = d.get("worst_tools") or []
        worst_html = "".join(
            f'<div class="issue">{html.escape(str(w.get("name", "")))} — '
            f'<b>{w.get("score", "-")}/100</b>'
            + (f'<br><small>{html.escape("; ".join(w.get("notes") or []))}</small>'
               if w.get("notes") else "") + '</div>'
            for w in worst[:5]) \
            or '<div class="issue">No tool design scores yet.</div>'

        def log_entry_html(x):
            rows = "".join(
                f'<br>• <b>{html.escape(str(i.get("where", "")))}</b>: '
                f'{html.escape(str(i.get("what_is_wrong", "")))}'
                f'<br><small>Suggested fix: '
                f'{html.escape(str(i.get("suggested_fix", "")))}</small>'
                for i in (x.get("issues") or []))
            return (f'<div class="issue">📋 <b>{html.escape(str(x.get("status", "Waiting for approval")))}</b>'
                    f' — {html.escape(str(x.get("run_at", "")))}'
                    f' · Design score <b>{x.get("score", "-")}/100</b>'
                    f' ({html.escape(str(x.get("grade", "")))})'
                    f' · Site {x.get("global_score", "-")}/100'
                    f' · Tools avg {x.get("tool_avg", "-")}/100'
                    + (f' · seen {x.get("count", 1)} time(s), last '
                       f'{html.escape(str(x.get("last_seen", "")))}'
                       if x.get("count", 1) > 1 else "")
                    + rows + '</div>')

        log_html = "".join(log_entry_html(x) for x in design_log[:5]) \
            or ('<div class="issue">No design log yet. Run the Design Audit '
                'and any finding will appear here as Waiting for approval.</div>')
        past_html = "".join(
            f'<div class="issue">✔ Past auto-redesign '
            f'{html.escape(str(x.get("run_at", "")))} — '
            f'score {x.get("score_before", "-")} → '
            f'{x.get("score_after", "-")} · '
            f'{html.escape(", ".join(x.get("fixes") or []))}</div>'
            for x in past_log[:5]) \
            or '<div class="issue">No past auto-redesign on record.</div>'
        if redesign.get("reason"):
            state = html.escape(str(redesign["reason"]))
        else:
            state = "The bot will check the design on its next run and log any finding here."
        return f'''<div class="card" id="design" data-panel="design"><h2>🎨 Design Audit — Approval Mode</h2>
        <div class="kpis"><div class="score">{d.get("score", "—")}<small style="font-size:18px;color:#a7aed6">/100</small></div>
        <p class="note">Design score · <b>{html.escape(str(d.get("grade", "not run yet")))}</b><br>
        Site design: <b>{d.get("global_score", "-")}/100</b> ·
        Tools design avg: <b>{d.get("tool_avg", "-")}/100</b> ·
        Tools checked: <b>{d.get("tools_scored", "-")}</b><br>
        Last design check: <b>{html.escape(str(d.get("run_at", "not run yet")))}</b><br>{state}</p></div>
        <p class="note"><b>Auto-Redesign is OFF.</b> On every run the bot opens
        <b>1qtools.com</b> directly, uses every tool, and judges the design —
        tap targets, labels, primary button, result area, phone layout, contrast
        and overflow. If something looks wrong, the bot only writes it in the
        Design Log below as <b>Waiting for approval</b>. It never changes the
        design or CSS itself. A design change is made only after the owner
        approves the logged finding.</p>
        <h2 style="margin-top:18px">📋 Design Log — Waiting for Approval</h2>{log_html}
        <h2 style="margin-top:18px">🎨 Current Design Issues</h2>{issue_html}
        <h2 style="margin-top:18px">🛠 Lowest Design Score Tools</h2>{worst_html}
        <h2 style="margin-top:18px">✔ Past Auto-Redesign Log (stopped)</h2>{past_html}
        <form method="post" action="{self.url('bot_design_run')}">{self.csrf_field()}
        <button class="btn">▶ Run Design Audit Now</button></form>
        <div class="check"><input type="checkbox" id="auto-redesign" disabled>
        <label for="auto-redesign" style="margin:0">Auto-Redesign OFF — approval mode only (bot logs findings, owner approves, then design changes)</label></div>
        </div>'''

    def visitors_card(self):
        a = analytics_summary()
        def bar_rows(rows, empty):
            if not rows:
                return f'<div class="issue">{html.escape(empty)}</div>'
            peak = max(r["views"] for r in rows) or 1
            return "".join(
                f'<div class="bar-row"><span class="bar-name" title="{html.escape(r["name"])}">'
                f'{html.escape(r["name"])}</span><span class="bar-track">'
                f'<span class="bar-fill" style="display:block;width:{max(3, round(r["views"] * 100 / peak))}%"></span></span>'
                f'<span class="bar-num">{r["views"]} · {r["pct"]}%</span></div>' for r in rows)
        live_html = "".join(
            f'<div class="issue">🟢 <b>{html.escape(v["name"] or v["path"])}</b> '
            f'<small>{html.escape(v["path"])} · {html.escape(v["device"])}'
            f'{" · " + str(v["minutes"]) + " min se online" if v["minutes"] else " · abhi aya"}</small></div>'
            for v in a["live"]) or '<div class="issue">Abhi koi visitor live nahi hai.</div>'
        recent_html = "".join(
            f'<div class="issue"><b>{html.escape(v.get("name") or v.get("path", ""))}</b> '
            f'<small>{html.escape(v.get("path", ""))} · {html.escape(v.get("device", ""))} · '
            f'{html.escape(v.get("ref", ""))} · {html.escape(v.get("time", ""))}</small></div>'
            for v in a["recent"]) or \
            '<div class="issue">Abhi tak koi visit record nahi hua. Counting aaj se start hui hai.</div>'
        peak7 = max((x["views"] for x in a["last7"]), default=0) or 1
        chart_html = "".join(
            f'<div class="chart-col" title="{x["date"]}: {x["visitors"]} visitors"><b>{x["views"]}</b>'
            f'<div class="chart-bar" style="height:{max(4, round(x["views"] * 92 / peak7))}px"></div>'
            f'<small>{html.escape(x["label"])}</small></div>' for x in a["last7"])
        peak_hour = max(a["hours_today"], key=lambda x: x["views"], default={"hour": 0, "views": 0})
        hour_text = (f'Sabse busy hour aaj: {peak_hour["hour"]}:00–{(peak_hour["hour"] + 1) % 24}:00 IST '
                     f'({peak_hour["views"]} views)') if peak_hour["views"] else \
            "Aaj ke hourly views abhi nahi aye."
        most = a["most_used_today"]
        return f'''<section id="visitors" data-panel="visitors">
        <div class="kpi-grid">
        <div class="kpi"><div class="k-label"><span class="live-badge"><span class="dot"></span>Live Now</span></div>
        <div class="k-num" id="v-live">{a["live_now"]}</div>
        <div class="k-sub">Abhi site par online visitors<br>(last 90 seconds)</div></div>
        <div class="kpi"><div class="k-label">👥 Aaj Ke Visitors</div>
        <div class="k-num" id="v-today-visitors">{a["today_visitors"]}</div>
        <div class="k-sub"><span id="v-sessions">{a["today_sessions"]}</span> sessions aaj<br>
        Kal: <span id="v-yesterday">{a["yesterday_visitors"]} visitors · {a["yesterday_views"]} views</span></div></div>
        <div class="kpi"><div class="k-label">👀 Aaj Ke Page Views</div>
        <div class="k-num" id="v-today-views">{a["today_views"]}</div>
        <div class="k-sub">Home + tool + category pages<br><span id="v-hours">{html.escape(hour_text)}</span></div></div>
        <div class="kpi"><div class="k-label">🏆 Sabse Zyada Use Tool</div>
        <div class="k-num" id="v-most-tool" style="font-size:25px;line-height:1.25">{html.escape(most["name"]) if most else "—"}</div>
        <div class="k-sub" id="v-most-tool-sub">{(str(most["views"]) + " views aaj (" + str(most["pct"]) + "%)") if most else "Aaj abhi koi tool view nahi"}</div></div>
        </div>
        <div class="card"><h2>📊 Visitor Analytics — Real-Time</h2>
        <p class="note">Total views counting start se: <b id="v-total-views">{a["total_views"]}</b>
        · Counting start: <b>{html.escape(a["started_on"])}</b><br>
        <span id="v-updated">Updated {html.escape(a["updated_at"])} · har 10 second mein auto-refresh</span><br>
        Sirf asli browser visits count hote hain — bot/crawler aur daily QA bot count nahi hota.
        Visitor ka IP store nahi hota; sirf page/tool, device type aur referrer website count hoti hai.</p>
        <h2 style="margin-top:20px">🟢 Live Visitors Abhi</h2><div id="v-live-list">{live_html}</div></div>
        <div class="two-col">
        <div class="card"><h2>🏆 Aaj Sabse Zyada Use Hone Wale Tools</h2>
        <div id="v-top-today">{bar_rows(a["top_tools_today"], "Aaj abhi koi tool use nahi hua.")}</div></div>
        <div class="card"><h2>📈 All-Time Top Tools</h2>
        <div id="v-top-all">{bar_rows(a["top_tools_all"], "Abhi tak koi tool view record nahi hua.")}</div></div>
        </div>
        <div class="card"><h2>🗓 Last 7 Days — Page Views</h2>
        <div class="chart" id="v-last7">{chart_html}</div>
        <p class="note">Bar par hover/tap se us din ke visitors dikhte hain. Din IST (India time) se count hota hai.</p></div>
        <div class="two-col">
        <div class="card"><h2>📱 Device — Aaj</h2>
        <div id="v-devices">{bar_rows(a["devices_today"], "Aaj ka device data abhi nahi.")}</div></div>
        <div class="card"><h2>🔗 Kahan Se Aye — Aaj</h2>
        <div id="v-referrers">{bar_rows(a["referrers_today"], "Aaj ka referrer data abhi nahi.")}</div></div>
        </div>
        <div class="card"><h2>🕐 Recent Visits</h2><div id="v-recent">{recent_html}</div>
        <p class="note" style="margin-top:14px"><a href="{self.url('?visitorreport=1')}">⬇ Download visitor report (JSON)</a></p>
        <form method="post" action="{self.url('visitors_clear')}">{self.csrf_field()}
        <button class="btn" style="background:rgba(255,255,255,.12)">Clear Visitor Data</button></form></div>
        </section>'''

    def attendance_card(self):
        """Small 30-day calendar: bot ki daily attendance.
        Present = us din run hua, missed = din gaya run nahi hua,
        paused/completed ho to wahi Admin mein saaf dikhta hai."""
        if not bot_agent:
            return ""
        import datetime as _dt
        st = bot_agent.programme_status()
        hist = bot_agent.get_history()
        run_days = {str(h.get("run_at", ""))[:10] for h in hist}
        start = _dt.date.fromisoformat(st["started_on"])
        today = bot_agent.today_ist()
        cells, present, missed = [], 0, 0
        for i in range(st["days"]):
            d = start + _dt.timedelta(days=i)
            iso = d.isoformat()
            if iso in run_days:
                cls, mark = "present", "✓"; present += 1
            elif d < today:
                cls, mark = "missed", "✕"; missed += 1
            elif d == today:
                cls, mark = "today", "•"
            else:
                cls, mark = "future", "·"
            if d == today and iso in run_days:
                cls += " today"
            cells.append(f'<div class="att {cls}" title="{iso}"><b>{d.day}</b>'
                         f'{d.strftime("%b")}<br>{mark}</div>')
        if st["phase"] == "paused":
            state = "⏸ <b>Bot ruk gaya hai (paused).</b> Neeche Bot section se Resume dabao."
        elif st["phase"] == "completed":
            state = "🏁 <b>30-day programme complete.</b> Bot ruk gaya hai — Restart 30 Days se phir start hoga."
        elif missed:
            state = f"⚠ <b>{missed} din attendance miss hui</b> (bot us din nahi chala)."
        else:
            state = "✅ Bot roz attendance laga raha hai."
        return f'''<div class="card" id="attendance" data-panel="attendance"><h2>🗓 Bot Attendance — 30 Days</h2>
        <p class="note">Day <b>{st["day"]} of {st["days"]}</b> · {html.escape(st["started_on"])} → {html.escape(st["ends_on"])}
        · Present: <b>{present}</b> · Missed: <b>{missed}</b> · Phase: <b>{html.escape(st["phase"])}</b><br>{state}</p>
        <div class="att-grid">{"".join(cells)}</div>
        <div class="att-legend"><span>✓ Present (run hua)</span><span>✕ Missed</span>
        <span>• Aaj</span><span>· Aane wala din</span></div>
        <p class="note">Har run mein bot seedha <b>1qtools.com</b> kholta hai aur wahi
        saare tools use karke test karta hai.</p></div>'''

    def do_GET(self):
        if not licence_gate_ok():
            return self.send_html(f'''<div class="card"><h2>Licence Required</h2>
            <p class="note">This copy of 1QTools is licence-protected. The Admin is locked
            until a valid 1QTools licence from 1QUANT is activated for this domain
            (status: {html.escape(str(_LICENCE_STATE.get("status", "locked")))}).
            Activate it from the site activation screen, then reload this page.</p>
            <p class="note">Post-Quantum ML-DSA-87 Protected · Developed by 1QUANT</p></div>''', 402)
        if self.path.split("?")[0].rstrip("/").endswith(("error-log", "visitor-log", "backlink-fetch")):
            # Public beacon endpoint is POST-only; never show Admin here.
            self.send_response(404); self.send_header("Cache-Control", "no-store")
            self.end_headers(); return
        admin = load("admin.json", {})
        if not admin.get("hash"):
            return self.send_html(f'''<div class="card"><h2>Create Admin Password</h2>
            <p class="note">First time setup. Choose a strong password (minimum 10 characters) for this AdSense Admin.</p>
            <form method="post" action="{self.url('setup')}"><label>New password</label>
            <input type="password" name="password" required minlength="10" autocomplete="new-password">
            <label>Confirm password</label>
            <input type="password" name="confirm" required minlength="10" autocomplete="new-password">
            <button class="btn">Create Password &amp; Open Admin</button></form></div>''')
        if not self.session():
            return self.send_html(f'''<div class="card"><h2>Admin Login</h2>
            <form method="post" action="{self.url('login')}"><label>Password</label>
            <input type="password" name="password" required autocomplete="current-password">
            <button class="btn">Log In</button></form></div>''')
        if "analytics=1" in self.path:
            data = json.dumps(analytics_summary()).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex,nofollow")
            self.end_headers(); self.wfile.write(data); return
        if "visitorreport=1" in self.path:
            data = json.dumps(analytics_summary(), indent=1).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Disposition", "attachment; filename=1qtools-visitor-report.json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex,nofollow")
            self.end_headers(); self.wfile.write(data); return
        if "botreport=1" in self.path and bot_agent:
            data = json.dumps({"report": bot_agent.get_report(),
                               "bugs": bot_agent.get_bugs(),
                               "user_errors": bot_agent.get_user_errors(),
                               "history": bot_agent.get_history(),
                               "design": bot_agent.get_design(),
                               "redesign_log": bot_agent.get_redesign_log(),
                               "design_log": (bot_agent.get_design_log()
                                              if hasattr(bot_agent, "get_design_log") else []),
                               "design_config": bot_agent.design_config(),
                               "programme": bot_agent.programme_status()},
                              indent=1).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Disposition", "attachment; filename=quanttools-bot-report.json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex,nofollow")
            self.end_headers(); self.wfile.write(data); return
        if "report=1" in self.path and seo_agent:
            data = json.dumps(seo_agent.get_report(), indent=1).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Disposition", "attachment; filename=quanttools-seo-report.json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex,nofollow")
            self.end_headers(); self.wfile.write(data); return
        cfg = load("config.json", {})
        pub = cfg.get("publisher", "")
        slots = cfg.get("slots") or {}
        msg = ""
        if "saved=1" in self.path:
            msg = '<div class="msg">Saved. AdSense code is updated on 1qtools.com.</div>'
        elif "seo=done" in self.path:
            msg = '<div class="msg">SEO Agent run complete. Score and fixes are shown below.</div>'
        elif "seo=saved" in self.path:
            msg = '<div class="msg">SEO settings saved.</div>'
        elif "design=done" in self.path:
            msg = '<div class="msg">Design Audit complete. Any finding is in the Design Log below, waiting for approval. No design change was made.</div>'
        elif "bot=done" in self.path:
            msg = '<div class="msg">Bot test complete. Score and Bug Log are shown below.</div>'
        elif "visitors=cleared" in self.path:
            msg = '<div class="msg">Visitor data cleared. Counting fresh start ho gayi hai.</div>'
        elif "bot=saved" in self.path:
            msg = '<div class="msg">Bot settings saved.</div>'
        elif "error=" in self.path:
            msg = '<div class="msg err">Could not find a valid AdSense publisher ID (ca-pub-...) in the pasted code. Check and paste again.</div>'
        slot_fields = "".join(
            f'<label>{label} — paste ad unit code or slot ID (optional)</label>'
            f'<textarea name="slot_{key}" placeholder="Paste the full ad unit code here">{html.escape(slots.get(key,""))}</textarea>'
            for key, label in SLOTS)
        checked = "checked" if cfg.get("enabled") else ""
        va = analytics_summary()
        brep = bot_agent.get_report() if bot_agent else {}
        srep = seo_agent.get_report() if seo_agent else {}
        bst = bot_agent.programme_status() if bot_agent else {}
        open_bugs = len([b for b in bot_agent.get_bugs() if b.get("status") == "open"]) if bot_agent else "-"
        body = f'''{msg}<section id="overview" data-panel="overview"><div class="kpi-grid">
        <div class="kpi"><div class="k-label">🧪 Bot Test Score</div>
        <div class="k-num">{brep.get("score", "—")}<small style="font-size:16px;color:#a7aed6">/100</small></div>
        <div class="k-sub">Day {bst.get("day", "-")} of {bst.get("days", "-")} · {html.escape(str(bst.get("phase", "-")))}<br>
        {brep.get("passed", "-")}/{brep.get("checks", "-")} checks passed<br>
        🎨 Design {(brep.get("design") or {}).get("score", "—")}/100</div></div>
        <div class="kpi"><div class="k-label">🤖 SEO Score</div>
        <div class="k-num">{srep.get("score", "—")}<small style="font-size:16px;color:#a7aed6">/100</small></div>
        <div class="k-sub">{srep.get("pages", "-")} pages · {srep.get("issue_count", "-")} issues<br>
        Last run {html.escape(str(srep.get("run_at", "-")))}</div></div>
        <div class="kpi"><div class="k-label">🐛 Open Bugs</div>
        <div class="k-num">{open_bugs}</div>
        <div class="k-sub">Bug Log + user errors<br>Bot section mein</div></div>
        <div class="kpi"><div class="k-label">💰 AdSense</div>
        <div class="k-num">{"ON" if cfg.get("enabled") and pub else "OFF"}</div>
        <div class="k-sub">Publisher: {html.escape(pub) if pub else "not set"}<br>
        <a href="https://1qtools.com/ads.txt" target="_blank">ads.txt</a> ·
        <a href="https://1qtools.com/" target="_blank" rel="noopener">Open 1QTools</a></div></div>
        </div>
        <div class="status-grid">
        <div class="status-card"><h3>🧪 Bot + Design</h3><p>Bot score <b>{brep.get("score", "—")}/100</b> · Design <b>{(brep.get("design") or {}).get("score", "—")}/100</b><br>Open bugs: <b>{open_bugs}</b> · Day {bst.get("day", "-")} of {bst.get("days", "-")}</p></div>
        <div class="status-card"><h3>🤖 SEO + AdSense</h3><p>SEO score <b>{srep.get("score", "—")}/100</b> · {srep.get("pages", "-")} pages<br>AdSense: <b>{"ON" if cfg.get("enabled") and pub else "OFF"}</b></p></div>
        </div>
        <div class="kpi-grid">
        <div class="kpi"><div class="k-label"><span class="live-badge"><span class="dot"></span>Live Visitors</span></div>
        <div class="k-num" id="ov-live">{va["live_now"]}</div><div class="k-sub">Abhi site par online</div></div>
        <div class="kpi"><div class="k-label">👥 Aaj Ke Visitors</div>
        <div class="k-num" id="ov-today-visitors">{va["today_visitors"]}</div>
        <div class="k-sub"><span id="ov-today-views">{va["today_views"]}</span> page views aaj</div></div>
        <div class="kpi"><div class="k-label">👀 Total Views</div>
        <div class="k-num" id="ov-total-views">{va["total_views"]}</div>
        <div class="k-sub">Counting start {html.escape(va["started_on"])} se</div></div>
        <div class="kpi"><div class="k-label">🏆 Top Tool Aaj</div>
        <div class="k-num" id="ov-most-tool" style="font-size:25px;line-height:1.25">{html.escape(va["most_used_today"]["name"]) if va["most_used_today"] else "—"}</div>
        <div class="k-sub" id="ov-most-tool-sub">{(str(va["most_used_today"]["views"]) + " views today · sabse zyada use") if va["most_used_today"] else "Aaj abhi koi tool view nahi"}</div></div>
        </div>
        <div class="card"><h2>Quick Actions</h2><div class="quick-grid">
        <a class="quick" href="#visitors"><span class="qic">📊</span><span class="qtx"><b>Visitors</b><small>Live + top tools</small></span><span class="qarr">›</span></a>
        <a class="quick" href="#bot"><span class="qic">🧪</span><span class="qtx"><b>Bot Test</b><small>Bugs + user errors</small></span><span class="qarr">›</span></a>
        <a class="quick" href="#design"><span class="qic">🎨</span><span class="qtx"><b>Design Audit</b><small>Score + approval log</small></span><span class="qarr">›</span></a>
        <a class="quick" href="#attendance"><span class="qic">🗓</span><span class="qtx"><b>Attendance</b><small>30-day calendar</small></span><span class="qarr">›</span></a>
        <a class="quick" href="#seo"><span class="qic">🤖</span><span class="qtx"><b>SEO Agent</b><small>Run + verify</small></span><span class="qarr">›</span></a>
        <a class="quick" href="#adsense"><span class="qic">💰</span><span class="qtx"><b>AdSense</b><small>Code + ad slots</small></span><span class="qarr">›</span></a>
        <a class="quick" href="#settings"><span class="qic">⚙</span><span class="qtx"><b>Settings</b><small>Password + log out</small></span><span class="qarr">›</span></a>
        </div></div></section>
        {self.visitors_card()}
        {self.attendance_card()}
        {self.bot_card()}
        {self.design_card()}
        {self.seo_card()}
        <div class="card" id="adsense" data-panel="adsense"><h2>💰 AdSense Code</h2>
        <form method="post" action="{self.url('save')}">{self.csrf_field()}
        <label>1. Paste Auto Ads / verification code from AdSense (or publisher ID ca-pub-...)</label>
        <textarea name="publisher_code" placeholder="&lt;script async src=&quot;https://pagead2.googlesyndication.com/...client=ca-pub-...&quot;&gt;">{html.escape(pub)}</textarea>
        <div class="check"><input type="checkbox" name="enabled" id="en" {checked}>
        <label for="en" style="margin:0">Enable ads on QuantTools</label></div>
        <h2 style="margin-top:26px">2. Ad Unit Slots (optional)</h2>
        <p class="note">Auto Ads alone is enough. If you create manual ad units in AdSense, paste each unit code in its place below.</p>
        {slot_fields}
        <button class="btn">Save AdSense Code</button></form></div>
        <div class="card" id="settings" data-panel="settings"><h2>⚙ Settings — Change Password</h2>
        <form method="post" action="{self.url('password')}">{self.csrf_field()}<label>Current password</label>
        <input type="password" name="current" required autocomplete="current-password">
        <label>New password</label><input type="password" name="password" required minlength="10" autocomplete="new-password">
        <button class="btn">Change Password</button></form>
        <form method="post" action="{self.url('logout')}">{self.csrf_field()}<button class="btn" style="background:rgba(255,255,255,.12)">Log Out</button></form></div>'''
        self.send_html(body, app=True)

    def do_POST(self):
        if not licence_gate_ok():
            data = json.dumps({"ok": False, "error": "1QTools licence required. "
                               "Activate a valid 1QTools licence from 1QUANT."}).encode()
            self.send_response(402)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.end_headers(); self.wfile.write(data); return
        path = self.path.split("?")[0].rstrip("/").split("/")[-1]
        if path == "backlink-fetch":
            # Public Backlink Generator AI Auto Fill. Fetches only public
            # websites with SSRF guards + rate limit; returns JSON fields.
            try:
                n = min(int(self.headers.get("Content-Length", 0)), 4096)
                payload = json.loads(self.rfile.read(n).decode("utf-8", "replace") or "{}")
                if not isinstance(payload, dict):
                    raise BacklinkFetchError("Enter your website URL first.")
                ip = self.headers.get("X-Real-IP", self.client_address[0])
                result = backlink_ai_autofill(str(payload.get("url", ""))[:2048], ip)
                data = json.dumps(result).encode()
                self.send_response(200)
            except BacklinkFetchError as e:
                data = json.dumps({"ok": False, "error": str(e)}).encode()
                self.send_response(e.status)
            except Exception:
                data = json.dumps({"ok": False, "error": "AI could not fetch this website. Fill the form manually."}).encode()
                self.send_response(502)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Robots-Tag", "noindex,nofollow")
            self.end_headers(); self.wfile.write(data); return
        if path == "error-log":
            # Public beacon from QuantTools pages (visitor browser errors).
            # Sanitised + rate-limited inside bot_agent; always 204.
            try:
                n = min(int(self.headers.get("Content-Length", 0)), 4096)
                payload = json.loads(self.rfile.read(n).decode("utf-8", "replace") or "{}")
                if bot_agent and isinstance(payload, dict):
                    ip = self.headers.get("X-Real-IP", self.client_address[0])
                    bot_agent.record_user_error(payload, ip)
            except Exception:
                pass
            self.send_response(204)
            self.send_header("Cache-Control", "no-store")
            self.end_headers(); return
        if path == "visitor-log":
            # Public beacon from 1QTools pages (anonymous visitor counting).
            # Sanitised + bot-filtered + rate-limited; always 204.
            try:
                n = min(int(self.headers.get("Content-Length", 0)), 4096)
                payload = json.loads(self.rfile.read(n).decode("utf-8", "replace") or "{}")
                ip = self.headers.get("X-Real-IP", self.client_address[0])
                record_visit(payload, ip, self.headers.get("User-Agent", ""))
            except Exception:
                pass
            self.send_response(204)
            self.send_header("Cache-Control", "no-store")
            self.end_headers(); return
        f = self.form()
        admin = load("admin.json", {})
        if path == "setup":
            if admin.get("hash"): return self.redirect("./")
            pw = f.get("password", "")
            if len(pw) < 10 or pw != f.get("confirm", ""):
                return self.send_html(f'<div class="card"><div class="msg err">Password must be 10+ characters and both entries must match.</div><p><a href="{self.url()}">Try again</a></p></div>')
            salt, h = hash_pw(pw); save("admin.json", {"salt": salt, "hash": h})
            return self.login_ok()
        if path == "login":
            ip = self.client_address[0]
            fails = [t for t in FAILS.get(ip, []) if t > time.time() - 900]
            if len(fails) >= 8:
                return self.send_html('<div class="card"><div class="msg err">Too many attempts. Try again after 15 minutes.</div></div>', 429)
            _, h = hash_pw(f.get("password", ""), admin.get("salt", "00"))
            if admin.get("hash") and hmac.compare_digest(h, admin["hash"]):
                FAILS.pop(ip, None); return self.login_ok()
            FAILS[ip] = fails + [time.time()]
            return self.send_html(f'<div class="card"><div class="msg err">Wrong password.</div><p><a href="{self.url()}">Try again</a></p></div>', 401)
        if not self.session(): return self.redirect("./")
        if not hmac.compare_digest(f.get("csrf", ""), self.csrf()):
            return self.send_html(f'<div class="card"><div class="msg err">Session expired. Go back and try again.</div><p><a href="{self.url()}">Back to Admin</a></p></div>', 403)
        if path == "seo_run" and seo_agent:
            seo_agent.run_agent(force=True, source="admin")
            return self.redirect("./?seo=done#seo")
        if path == "seo_save" and seo_agent:
            seo_agent.save_config({
                "auto": f.get("auto") == "on", "autofix": f.get("autofix") == "on",
                "indexnow": f.get("indexnow") == "on",
                "google_verification": f.get("google_verification", ""),
                "bing_verification": f.get("bing_verification", "")})
            return self.redirect("./?seo=saved#seo")
        if path == "bot_run" and bot_agent:
            bot_agent.run_bot(force=True, source="admin")
            return self.redirect("./?bot=done#bot")
        if path == "bot_design_run" and bot_agent:
            # Run from Design Audit must come back to Design Audit,
            # not open the Bot Test section (owner bug report).
            bot_agent.run_bot(force=True, source="admin-design")
            return self.redirect("./?design=done#design")
        if path == "bot_pause" and bot_agent:
            bot_agent.set_paused(bot_agent.programme_status()["phase"] != "paused")
            return self.redirect("./?bot=saved#bot")
        if path == "bot_restart" and bot_agent:
            bot_agent.restart_programme()
            return self.redirect("./?bot=saved#bot")
        if path == "bot_design_save" and bot_agent:
            bot_agent.set_auto_redesign(False)  # approval mode: always OFF
            return self.redirect("./?bot=saved#design")
        if path == "visitors_clear":
            clear_analytics()
            return self.redirect("./?visitors=cleared#visitors")
        if path == "bot_clear_errors" and bot_agent:
            bot_agent.clear_user_errors()
            return self.redirect("./?bot=saved#bot")
        if path == "logout":
            delete_session(self.session())
            return self.redirect("./", {"Set-Cookie": "ads_session=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax"})
        if path == "save":
            pub = extract_publisher(f.get("publisher_code", ""))
            if f.get("publisher_code", "").strip() and not pub:
                return self.redirect("./?error=publisher#adsense")
            cfg = {"publisher": pub, "enabled": f.get("enabled") == "on",
                   "slots": {k: extract_slot(f.get(f"slot_{k}", "")) for k, _ in SLOTS}}
            save("config.json", cfg); publish(cfg)
            return self.redirect("./?saved=1#adsense")
        if path == "password":
            _, h = hash_pw(f.get("current", ""), admin.get("salt", "00"))
            pw = f.get("password", "")
            if not hmac.compare_digest(h, admin.get("hash", "")) or len(pw) < 10:
                return self.send_html(f'<div class="card"><div class="msg err">Current password wrong or new password too short.</div><p><a href="{self.url()}#settings">Back</a></p></div>')
            salt, nh = hash_pw(pw); save("admin.json", {"salt": salt, "hash": nh})
            delete_other_sessions(self.session())
            return self.redirect("./?saved=1#settings")
        self.send_html(f'<div class="card">Not found.<p><a href="{self.url()}">Back to Admin</a></p></div>', 404)

    def login_ok(self):
        token = create_session()
        self.redirect("./", {"Set-Cookie": f"ads_session={token}; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age={SESSION_TTL}"})

if __name__ == "__main__":
    DATA.mkdir(parents=True, exist_ok=True)
    publish(load("config.json", {}))
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
