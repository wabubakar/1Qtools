#!/usr/bin/env python3
"""1QTools Auto SEO Agent (by 1QUANT).

Runs inside the secret 1QTools Admin and on a daily systemd timer.
What it really does, on every run:
  1. Audits every 1QTools page (title/description length + uniqueness,
     canonical, H1, schema JSON-LD, Open Graph, word count, internal links
     and broken /tools/ link targets, sitemap coverage).
  2. Auto-fixes by regenerating all SEO pages from the live tool list:
     unique titles/descriptions, rich unique content per tool, FAQ + HowTo +
     SoftwareApplication + Breadcrumb schema, smart internal linking
     (keyword-overlap related tools), visible breadcrumbs, asset cache-hash
     versioning, sitemap.xml with real lastmod dates.
  3. Publishes Google/Bing site-verification meta tags pasted in Admin.
  4. Pings IndexNow (Bing/Yandex/DuckDuckGo...) with changed URLs.
  5. Saves a scored report (JSON) shown in Admin.

Honest limits: no paid AI/SEO API is used; content is generated on-server
from each tool's real data. Google ranking/indexing is Google's decision —
the owner should still submit the sitemap in Google Search Console.
Only /var/www/quanttools SEO pages are touched. AdSense slot files, ads.txt,
app.js, style.css, vendor/ and other projects are never modified.
"""
import datetime, hashlib, html, json, os, pathlib, re, secrets, shutil
import urllib.parse, urllib.request

BASE = "https://1qtools.com"
ORG = "https://1quant.dev"
DATA = pathlib.Path(os.environ.get("ADS_DATA", "/opt/quanttools-ads"))
WEB = pathlib.Path(os.environ.get("ADS_WEB", "/var/www/quanttools"))
TEMPLATE = pathlib.Path(os.environ.get("SEO_TEMPLATE", str(DATA / "seo-template.html")))
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
DEFAULT_CFG = {"auto": True, "autofix": True, "indexnow": True,
               "google_verification": "", "bing_verification": ""}

CAT_META = {
 "image": dict(
   intro="Image tools for everyday photo work — compress, resize, convert, crop and enhance pictures for websites, social media, documents and online forms, without installing software.",
   uses=["Reduce photo size before uploading to a website, form or marketplace listing",
         "Prepare images in the exact size and format a platform asks for",
         "Clean up personal photos privately, with no upload to any server"],
   tips=["Keep a copy of the original photo before editing.",
         "For websites, WebP usually gives the smallest file at the same quality.",
         "Resize first, then compress — the result is smaller and sharper."],
   steps=["Choose or drop your image into the tool above.",
          "Pick the size, format or effect options you need.",
          "Preview the result, then download the finished image."]),
 "pdf": dict(
   intro="PDF tools to merge, split, rotate and read PDF documents in your browser — handy for office documents, study material, invoices and government or bank forms.",
   uses=["Combine scanned pages or documents into one PDF for submission",
         "Extract only the pages you need from a long PDF",
         "Fix sideways scanned pages before sharing or printing"],
   tips=["Check page order before merging important documents.",
         "Keep the original PDF until you have verified the new file opens correctly.",
         "For very large PDFs, work on Wi-Fi and a desktop browser for speed."],
   steps=["Choose your PDF file (or files) in the tool above.",
          "Select pages, order or rotation options.",
          "Download the new PDF and verify it opens correctly."]),
 "video": dict(
   intro="Video tools to shrink, trim and grab thumbnails from videos directly in your browser — useful for WhatsApp sharing, social media uploads and saving storage space.",
   uses=["Shrink a large video before sending it on WhatsApp or email",
         "Cut the best clip out of a long recording",
         "Extract a sharp thumbnail frame for a reel or video post"],
   tips=["Shorter, lower-resolution clips compress much faster.",
         "Processing happens in real time in your browser, so keep the tab open.",
         "Downloaded videos are WebM, which plays in modern browsers and most players."],
   steps=["Choose your video file in the tool above.",
          "Set resolution, bitrate or start/end time.",
          "Let it process, then download the result."]),
 "audio": dict(
   intro="Audio tools to trim, convert, compress and record sound in your browser — for ringtones, voice notes, podcasts and smaller audio files.",
   uses=["Make a ringtone from your favourite part of a song",
         "Convert recordings to a format every device can play",
         "Shrink audio files before sharing them"],
   tips=["Trim silence from the start and end for a cleaner clip.",
         "Mono audio is much smaller and fine for voice recordings.",
         "Use headphones while recording to avoid echo."],
   steps=["Choose your audio file, or allow microphone access to record.",
          "Set trim points or conversion options.",
          "Preview and download the finished audio."]),
 "ai": dict(
   intro="AI tools that run on your own device — chat, summarize, check writing, extract keywords and text, and turn speech into text, with your data staying private.",
   uses=["Draft emails, captions and messages faster with AI help",
         "Understand long articles and documents in seconds",
         "Extract text from photos and screenshots without typing"],
   tips=["Give the AI clear, specific instructions for better results.",
         "Always review AI output before sending or publishing it.",
         "On-device AI keeps your text private — nothing is sent to a server."],
   steps=["Type or paste your text, or add your image or voice input.",
          "Choose the options you need and run the tool.",
          "Review the result, then copy or download it."]),
 "text": dict(
   intro="Text tools for writers, students and developers — count words, change case, clean lists, generate secure passwords and format text in seconds.",
   uses=["Check essay, article or caption length before publishing",
         "Clean copied lists and remove duplicate lines",
         "Generate strong passwords and unique IDs safely on your device"],
   tips=["Paste plain text for the most accurate counts.",
         "Use a unique password for every account.",
         "Keep a backup of long text before bulk find-and-replace."],
   steps=["Paste or type your text into the tool above.",
          "Choose the options you need.",
          "Copy or download the processed text."]),
 "business": dict(
   intro="Business tools for shops, freelancers and job seekers — professional invoices with GST, AI-designed resumes and digital signatures, ready to download as PDF or PNG.",
   uses=["Create a GST invoice for a customer in under a minute",
         "Build a professional, ATS-friendly resume with AI help",
         "Add your signature to documents without printing and scanning"],
   tips=["Double-check GST numbers, amounts and totals before sending an invoice.",
         "Tailor your resume keywords to each job description.",
         "Use a transparent PNG signature so it sits cleanly on any document."],
   steps=["Fill in your details in the tool above.",
          "Preview the design and adjust options or template.",
          "Download the finished PDF or PNG."]),
 "dev": dict(
   intro="Developer tools for everyday coding tasks — QR codes, barcodes, JSON formatting, encoding, hashing and color conversion, all instant and private.",
   uses=["Generate QR codes and barcodes for products, menus and links",
         "Format and validate JSON while debugging an API",
         "Encode, decode and hash text without sending it to a server"],
   tips=["Test QR codes and barcodes with a phone before printing.",
         "Hashes are one-way — keep the original text safe.",
         "Minified JSON is smaller for APIs; formatted JSON is easier to read."],
   steps=["Enter your text, link or data in the tool above.",
          "Choose format and options.",
          "Copy the result or download it as a file."]),
 "calc": dict(
   intro="Free calculators for money, health and daily life — GST, EMI, percentage, BMI, age and unit conversions with instant, clear results. Made for India.",
   uses=["Work out GST, discounts and loan EMIs before you buy",
         "Convert units for travel, cooking, fitness and work",
         "Check BMI and exact age in seconds"],
   tips=["For loans, compare total interest — not just the monthly EMI.",
         "GST results show CGST and SGST split for intra-state billing.",
         "BMI is a guide only; consult a doctor for health decisions."],
   steps=["Enter your numbers in the calculator above.",
          "Adjust the options if needed — results update instantly.",
          "Copy or note the result."]),
}

# Accurate privacy notes where a tool is not 100% offline.
PRIVACY_NOTES = {
 "aichat": "The instant assistant works fully on your device. If you choose Load AI Model, a small AI model downloads once from a CDN and then chats run on your device; your messages are not uploaded.",
 "speech2text": "Speech recognition uses your browser's speech service, which in Chrome may process audio online. Your transcript stays in the page.",
 "ocr": "The OCR engine downloads once from a CDN; your image itself is processed in your browser and is not uploaded.",
 "bgremove": "The AI cutout model loads from a CDN; your photo is processed in your browser and is not uploaded.",
 "voicerecorder": "Recording happens on your device after you allow microphone access; the audio file is created locally for download.",
}
POPULAR = ["aichat", "compress", "bgremove", "pdfmerge", "resume", "invoice",
           "ocr", "qr", "videocompress", "password", "gst", "meme"]

def esc(s): return html.escape(str(s), quote=True)
def now_ist(): return datetime.datetime.now(IST)
def slugify(name): return re.sub(r'[^a-z0-9]+', '-', name.lower().replace('&', ' and ')).strip('-')

def load_json(path, default):
    try: return json.loads(pathlib.Path(path).read_text())
    except Exception: return default

def save_json(path, obj):
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1)); os.chmod(tmp, 0o600); tmp.replace(path)

def get_config():
    cfg = dict(DEFAULT_CFG); cfg.update(load_json(DATA / "seo-config.json", {})); return cfg

def save_config(cfg):
    clean = dict(DEFAULT_CFG)
    for k in ("auto", "autofix", "indexnow"): clean[k] = bool(cfg.get(k))
    for k in ("google_verification", "bing_verification"):
        v = str(cfg.get(k, "")).strip()
        m = re.search(r'content=["\']([A-Za-z0-9_\-]{10,120})["\']', v)
        if m: v = m.group(1)
        clean[k] = v if re.fullmatch(r'[A-Za-z0-9_\-]{10,120}', v) else ""
    save_json(DATA / "seo-config.json", clean)
    publish_verification(clean)
    return clean

def write_web(rel, content):
    """Write under WEB via tmp+replace; return True if content changed."""
    dest = WEB / rel
    try:
        if dest.read_text() == content: return False
    except Exception: pass
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".seo-tmp")
    tmp.write_text(content); os.chmod(tmp, 0o644); tmp.replace(dest)
    return True

def publish_verification(cfg=None):
    cfg = cfg or get_config()
    lines = []
    if cfg.get("google_verification"):
        lines.append(f'<meta name="google-site-verification" content="{esc(cfg["google_verification"])}">')
    if cfg.get("bing_verification"):
        lines.append(f'<meta name="msvalidate.01" content="{esc(cfg["bing_verification"])}">')
    return write_web("seo-head.html", ("\n".join(lines) + "\n") if lines else "")

def parse_tools(app_js):
    cats = dict(re.findall(r'(\w+):"([^"]+)"', re.search(r'const CATS=\{([^}]+)\}', app_js).group(1)))
    tools = []
    for m in re.finditer(r'\{id:"([^"]+)",cat:"([^"]+)",icon:"([^"]*)",name:"([^"]+)",desc:"([^"]+)",kw:"([^"]*)"\}', app_js):
        tid, cat, icon, name, desc, kw = m.groups()
        tools.append(dict(id=tid, cat=cat, icon=icon, name=name, desc=desc, kw=kw, slug=slugify(name)))
    return cats, tools

def trim_desc(text, limit=158):
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= limit: return text
    cut = text[:limit].rsplit(' ', 1)[0].rstrip(' ,;:—-')
    return cut + "…"

# Share row shipped pre-filled in every generated page (home + tools);
# app.js re-renders the same row on SPA navigation. Keep the two in sync.
_SHARE_ICONS = {
 "native": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 13.5 6.8 4M15.4 6.5l-6.8 4"/></svg>',
 "wa": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 11.5a8.5 8.5 0 0 1-12.4 7.5L3 21l2-5.4A8.5 8.5 0 1 1 21 11.5z"/></svg>',
 "tg": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M22 2 11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>',
 "x": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M4 4l16 16M20 4L4 20"/></svg>',
 "fb": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M18 2h-3a5 5 0 0 0-5 5v3H7v4h3v8h4v-8h3l1-4h-4V7a1 1 0 0 1 1-1h3z"/></svg>',
 "copy": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>',
}

def share_row_html(title, url):
    """Share buttons for the canonical 1qtools.com URL, title = tool name."""
    q = lambda s: urllib.parse.quote(s, safe="")
    t, u, tu = q(title), q(url), q(title + " " + url)
    i = _SHARE_ICONS
    return (
        '<span class="share-label">Share</span>'
        f'<button type="button" class="share-btn share-native" data-share-native aria-label="Share">{i["native"]}<span>Share</span></button>'
        f'<a class="share-btn share-wa" href="https://wa.me/?text={tu}" target="_blank" rel="noopener" aria-label="Share on WhatsApp">{i["wa"]}<span>WhatsApp</span></a>'
        f'<a class="share-btn share-tg" href="https://t.me/share/url?url={u}&amp;text={t}" target="_blank" rel="noopener" aria-label="Share on Telegram">{i["tg"]}<span>Telegram</span></a>'
        f'<a class="share-btn share-x" href="https://x.com/intent/post?text={t}&amp;url={u}" target="_blank" rel="noopener" aria-label="Share on X">{i["x"]}<span>X</span></a>'
        f'<a class="share-btn share-fb" href="https://www.facebook.com/sharer/sharer.php?u={u}" target="_blank" rel="noopener" aria-label="Share on Facebook">{i["fb"]}<span>Facebook</span></a>'
        f'<button type="button" class="share-btn share-copy" data-share-copy aria-label="Copy link">{i["copy"]}<span>Copy Link</span></button>'
    )

def asset_hash(rel):
    try: return hashlib.sha256((WEB / rel).read_bytes()).hexdigest()[:8]
    except Exception: return "1"

class Generator:
    def __init__(self, template, cats, tools, lastmod):
        self.template, self.cats, self.tools, self.lastmod = template, cats, tools, lastmod
        self.css_v, self.js_v = asset_hash("style.css"), asset_hash("app.js")
        self.qr_v = asset_hash("vendor/qrcode.min.js")

    def head_meta(self, title, desc, canonical, graph, keywords=""):
        return f'''<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{f'<meta name="keywords" content="{esc(keywords)}">' if keywords else ''}
<meta name="author" content="1QUANT">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="en" href="{canonical}">
<link rel="alternate" hreflang="x-default" href="{canonical}">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">
<meta name="theme-color" content="#070b1d">
<meta property="og:type" content="website">
<meta property="og:site_name" content="1QTools">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{BASE}/og.jpg">
<meta property="og:image:alt" content="1QTools by 1QUANT — free online tools">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{BASE}/og.jpg">
<link rel="manifest" href="/tools/manifest.webmanifest">
<link rel="dns-prefetch" href="https://cdn.jsdelivr.net">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@graph": graph})}</script>
<!--# include virtual="/tools/seo-head.html" -->
<!--# include virtual="/tools/adsense-head.html" -->'''

    def page(self, title, desc, canonical, graph, seo_html="", tool=None, keywords="", static=False, share_title=None):
        p = self.template
        p = re.sub(r'<title>.*?</title>\n<meta name="description"[^>]*>',
                   lambda m: self.head_meta(title, desc, canonical, graph, keywords), p, flags=re.S)
        p = re.sub(r'/tools/style\.css\?v=[^"]+', f'/tools/style.css?v={self.css_v}', p)
        p = re.sub(r'/tools/app\.js\?v=[^"]+', f'/tools/app.js?v={self.js_v}', p)
        p = re.sub(r'/tools/vendor/qrcode\.min\.js\?v=[^"]+', f'/tools/vendor/qrcode.min.js?v={self.qr_v}', p)
        if tool:
            # Exactly one H1 per page: demote the hidden home hero heading.
            p = p.replace('<h1>1QTools Free Online Tools,', '<div class="hero-h1">1QTools Free Online Tools,')
            p = p.replace('<span class="grad">Fast &amp; Private</span></h1>',
                          '<span class="grad">Fast &amp; Private</span></div>')
            p = p.replace('<section id="home-view">', '<section id="home-view" hidden>')
            p = p.replace('<section id="tool-view" hidden>', '<section id="tool-view">')
            p = p.replace('<span class="tool-icon big" id="tool-icon"></span>',
                          f'<span class="tool-icon big" id="tool-icon">{tool["icon"]}</span>')
            p = p.replace('<h1 id="tool-title"></h1>', f'<h1 id="tool-title">{esc(tool["name"])}</h1>')
            p = p.replace('<p id="tool-desc"></p>', f'<p id="tool-desc">{esc(tool["desc"])}</p>')
        if static:
            # About/Privacy/Terms are real pages: do not show the tools home
            # above their content, and keep exactly one H1 (the page title).
            p = p.replace('<h1>1QTools Free Online Tools,', '<div class="hero-h1">1QTools Free Online Tools,')
            p = p.replace('<span class="grad">Fast &amp; Private</span></h1>',
                          '<span class="grad">Fast &amp; Private</span></div>')
            p = p.replace('<section id="home-view">', '<section id="home-view" hidden>')
        if not tool:
            # Exactly one H1 per page: demote the hidden tool heading.
            p = p.replace('<h1 id="tool-title"></h1>', '<div id="tool-title"></div>')
        if seo_html:
            p = p.replace('</main>', seo_html + '\n</main>')
        # Share row: fill the template placeholders (home + tool views)
        # with this page's canonical URL so daily regeneration keeps the
        # buttons; inject them if an older template has no placeholder.
        share_inner = share_row_html(share_title or title, canonical)
        if 'data-share-row' in p:
            p = re.sub(r'(<div class="share-row[^"]*" data-share-row[^>]*>).*?(</div>)',
                       lambda m: m.group(1) + share_inner + m.group(2), p, flags=re.S)
        else:
            home_row = ('<div class="share-row" data-share-row aria-label="Share 1QTools">'
                        + share_inner + '</div>\n    ')
            tool_row = ('<div class="share-row share-row-tool" data-share-row aria-label="Share this tool">'
                        + share_inner + '</div>\n    ')
            p = p.replace('<div class="ad-slot"><!--# include virtual="/tools/ads-slot-home-top.html" --></div>',
                          home_row + '<div class="ad-slot"><!--# include virtual="/tools/ads-slot-home-top.html" --></div>', 1)
            p = p.replace('<div class="ad-slot"><!--# include virtual="/tools/ads-slot-tool-top.html" --></div>',
                          tool_row + '<div class="ad-slot"><!--# include virtual="/tools/ads-slot-tool-top.html" --></div>', 1)
        return p

    def org(self):
        return {"@type": "Organization", "@id": ORG + "/#org", "name": "1QUANT",
                "url": ORG + "/", "logo": ORG + "/favicon.png",
                "founder": {"@type": "Person", "name": "Abubakar"},
                "brand": {"@type": "Brand", "name": "1QTools", "url": BASE + "/"},
                "sameAs": ["https://www.instagram.com/1quant.dev/"]}

    def website(self):
        return {"@type": "WebSite", "@id": BASE + "/#website",
                "name": "1QTools", "alternateName": ["1Q Tools", "QTools", "1qtools.com", "QuantTools"],
                "url": BASE + "/", "description": "1QTools is a free online tools website by 1QUANT.",
                "inLanguage": "en", "publisher": {"@id": ORG + "/#org"},
                "potentialAction": {"@type": "SearchAction",
                    "target": {"@type": "EntryPoint", "urlTemplate": BASE + "/?q={search_term_string}"},
                    "query-input": "required name=search_term_string"}}

    def crumbs_ld(self, items):
        return {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": u}
            for i, (n, u) in enumerate(items)]}

    def crumbs_html(self, items):
        parts = []
        for i, (n, u) in enumerate(items):
            parts.append(f'<a href="{u}">{esc(n)}</a>' if i < len(items) - 1 else f'<span aria-current="page">{esc(n)}</span>')
        return '<nav class="breadcrumbs" aria-label="Breadcrumb">' + ' <span aria-hidden="true">›</span> '.join(parts) + '</nav>'

    def related(self, t, n=6):
        kw = set(t['kw'].split())
        def score(x):
            return len(kw & set(x['kw'].split())) * 3 + (4 if x['cat'] == t['cat'] else 0) \
                   + (1 if x['id'] in POPULAR else 0)
        return sorted([x for x in self.tools if x['id'] != t['id']],
                      key=lambda x: (-score(x), x['name']))[:n]

    def faq(self, t):
        privacy = PRIVACY_NOTES.get(t['id'],
            f"No. The {t['name']} runs in your browser, so your files and text stay on your device and are never uploaded to a server.")
        return [
            (f"Is the {t['name']} free to use?",
             f"Yes. The {t['name']} on 1QTools is completely free, with no sign-up, no watermark and no usage limits."),
            (f"Are my files uploaded when I use the {t['name']}?", privacy),
            (f"Does the {t['name']} work on mobile?",
             f"Yes. The {t['name']} works on Android and iPhone browsers as well as tablets and desktop computers — nothing to install."),
            (f"Do I need an account for the {t['name']}?",
             "No account or login is needed. Open the tool, use it, and download or copy your result."),
            (f"How fast is the {t['name']}?",
             "Most tasks finish in seconds because processing happens on your own device. Very large files depend on your phone or computer speed."),
        ]

    def tool_page(self, t):
        cat_label = self.cats[t['cat']]; meta = CAT_META[t['cat']]
        url = f"{BASE}/tools/{t['slug']}/"
        title = f"{t['name']} Online Free — 1QTools"
        if len(title) > 62: title = f"{t['name']} Online Free"
        full = (f"{t['desc']} Free {t['name'].lower()} online — no sign-up, "
                f"works on phone and desktop, files stay on your device.")
        if len(full) <= 158:
            desc = full
        else:
            first = t['desc'].split(' — ')[0].split('. ')[0].rstrip('.')
            desc = trim_desc(f"Free {t['name']} online: {(first[0].lower() + first[1:]) if first and (len(first) < 2 or first[1].islower()) else first}. "
                             "No sign-up, works on phone, files stay on your device.")
        qa = self.faq(t)
        rel = self.related(t)
        kw_phrases = [w for w in t['kw'].split() if len(w) > 2][:8]
        graph = [self.org(), self.website(),
            {"@type": "WebPage", "@id": url + "#page", "url": url, "name": title,
             "description": desc, "inLanguage": "en", "dateModified": self.lastmod,
             "isPartOf": {"@id": BASE + "/#website"}},
            {"@type": "SoftwareApplication", "name": t['name'],
             "applicationCategory": "UtilitiesApplication", "operatingSystem": "Any (web browser)",
             "url": url, "description": t['desc'], "inLanguage": "en",
             "featureList": ", ".join(kw_phrases),
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "INR"},
             "publisher": {"@id": ORG + "/#org"}},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]},
            {"@type": "HowTo", "name": f"How to use the {t['name']}",
             "step": [{"@type": "HowToStep", "position": i + 1, "text": s}
                      for i, s in enumerate(meta['steps'])]},
            self.crumbs_ld([("1QTools", BASE + "/"),
                            (cat_label, f"{BASE}/tools/category/{t['cat']}/"),
                            (t['name'], url)])]
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in qa)
        rel_html = "".join(
            f'<li><a href="/tools/{x["slug"]}/">{x["icon"]} {esc(x["name"])}</a> — {esc(x["desc"])}</li>'
            for x in rel)
        uses = "".join(f"<li>{esc(u)}</li>" for u in meta['uses'])
        tips = "".join(f"<li>{esc(u)}</li>" for u in meta['tips'])
        steps = "".join(f"<li>{esc(s)}</li>" for s in meta['steps'])
        seo = f'''<section class="seo-content">
{self.crumbs_html([("1QTools", "/"), (cat_label, f"/tools/category/{t['cat']}/"), (t['name'], url)])}
<h2>{esc(t['name'])} online — free, private, no sign-up</h2>
<p>{esc(t['desc'])} This free online {esc(t['name'].lower())} by 1QTools (1QUANT) works directly in your browser on phone and desktop — no installation, no account and no watermark. {esc(meta['intro'])}</p>
<p>People use this tool for {esc(', '.join(kw_phrases[:5]))} and similar everyday tasks. Because everything runs on your device, results are fast and your personal files stay private.</p>
<h2>How to use the {esc(t['name'])}</h2><ol>{steps}</ol>
<h2>What you can do with it</h2><ul>{uses}</ul>
<h2>Tips for the best result</h2><ul>{tips}</ul>
<h2>Why use 1QTools?</h2>
<ul><li><strong>Private:</strong> processed locally in your browser; files are not uploaded.</li>
<li><strong>Free:</strong> no sign-up, no watermark, no limits.</li>
<li><strong>Fast:</strong> works on phone and desktop, results in seconds.</li>
<li><strong>One place:</strong> {len(self.tools)} free tools for image, PDF, video, audio, AI, business and more.</li></ul>
<h2>Frequently asked questions</h2>{faq_html}
<h2>Related free tools</h2><ul>{rel_html}</ul>
<p>Browse all <a href="/">free online tools</a> or explore <a href="/tools/category/{t['cat']}/">{esc(cat_label)}</a>.</p>
</section>'''
        keywords = f"{t['name'].lower()} online free, {t['name'].lower()}, {t['kw']}, free online tools"
        return url, self.page(title, desc, url, graph, seo, tool=t, keywords=keywords, share_title=t['name'])

    def home_page(self):
        url = BASE + "/"
        title = f"1QTools — {len(self.tools)} Free Online Tools by 1QUANT"
        desc = trim_desc(f"1QTools (1qtools.com) offers {len(self.tools)} free online tools: AI chat, image compressor, background remover, "
                         "PDF, video and audio tools, invoice and AI resume builder, OCR and more. "
                         "No sign-up, files never uploaded.")
        qa = [("What is 1QTools?",
               "1QTools is the official name of 1qtools.com, a free online tools website by 1QUANT. It is also searched as 1Q Tools or QTools."),
              ("Are 1QTools really free?",
               f"Yes. All {len(self.tools)} tools are free with no sign-up, no watermark and no usage limits."),
              ("Are my files uploaded to a server?",
               "No. Tools run in your browser and files stay on your device. A few tools download libraries or AI models from a CDN, and speech recognition may use your browser's online speech service — this is stated on those tools."),
              ("Does 1QTools work on mobile?",
               "Yes. 1QTools is designed for phones first and also works on tablets and desktop browsers."),
              ("Who made 1QTools?",
               "1QTools is made by 1QUANT, a software company founded by Abubakar.")]
        graph = [self.org(), self.website(),
            {"@type": "WebPage", "@id": url + "#page", "url": url, "name": title,
             "description": desc, "inLanguage": "en", "dateModified": self.lastmod},
            {"@type": "ItemList", "name": "1QTools — Free Online Tools",
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t['name'],
                                  "url": f"{BASE}/tools/{t['slug']}/"} for i, t in enumerate(self.tools)]},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]}]
        cat_sections = ""
        for cat, label in self.cats.items():
            items = [t for t in self.tools if t['cat'] == cat]
            links = "".join(f'<li><a href="/tools/{t["slug"]}/">{t["icon"]} {esc(t["name"])}</a></li>' for t in items)
            cat_sections += (f'<h3><a href="/tools/category/{cat}/">{esc(label)}</a> ({len(items)})</h3>'
                             f'<p>{esc(CAT_META[cat]["intro"])}</p><ul class="seo-tool-links">{links}</ul>')
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in qa)
        seo = f'''<section class="seo-content">
<h2>All {len(self.tools)} free online tools</h2>
<p>1QTools by 1QUANT gives you {len(self.tools)} fast, private tools in one place — AI chat, image and PDF tools, video and audio tools, an invoice generator, an AI resume builder, OCR, calculators and developer utilities. Every tool is free, needs no sign-up, and runs in your browser so your files never leave your device.</p>
{cat_sections}
<h2>Frequently asked questions</h2>{faq_html}
</section>'''
        return url, self.page(title, desc, url, graph, seo,
                              keywords="1qtools, 1q tools, qtools, 1qtools.com, free online tools, ai chat, image compressor, background remover, pdf tools, resume builder, invoice generator, ocr",
                              share_title=f"1QTools — {len(self.tools)} Free Online Tools")

    def category_page(self, cat):
        label = self.cats[cat]; meta = CAT_META[cat]
        items = [t for t in self.tools if t['cat'] == cat]
        url = f"{BASE}/tools/category/{cat}/"
        title = f"{label} Online Free — 1QTools"
        desc = trim_desc(f"Free online {label.lower()}: " + ", ".join(t['name'] for t in items[:5]) +
                         ". No sign-up, works on phone, files never uploaded.")
        qa = [(f"Are these {label.lower()} free?",
               f"Yes. All {len(items)} {label.lower()} on 1QTools are free with no sign-up or watermark."),
              ("Are my files uploaded?",
               "No. These tools run in your browser; your files stay on your device."),
              (f"Do {label.lower()} work on mobile?",
               "Yes, on Android and iPhone browsers as well as desktop.")]
        graph = [self.org(), self.website(),
            {"@type": "CollectionPage", "@id": url + "#page", "url": url, "name": title,
             "description": desc, "inLanguage": "en", "dateModified": self.lastmod},
            {"@type": "ItemList", "name": label,
             "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t['name'],
                                  "url": f"{BASE}/tools/{t['slug']}/"} for i, t in enumerate(items)]},
            {"@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": q,
                 "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qa]},
            self.crumbs_ld([("1QTools", BASE + "/"), (label, url)])]
        links = "".join(f'<li><a href="/tools/{t["slug"]}/">{t["icon"]} {esc(t["name"])}</a> — {esc(t["desc"])}</li>'
                        for t in items)
        uses = "".join(f"<li>{esc(u)}</li>" for u in meta['uses'])
        tips = "".join(f"<li>{esc(u)}</li>" for u in meta['tips'])
        faq_html = "".join(f"<h3>{esc(q)}</h3><p>{esc(a)}</p>" for q, a in qa)
        other = "".join(f'<li><a href="/tools/category/{c}/">{esc(l)}</a></li>'
                        for c, l in self.cats.items() if c != cat)
        seo = f'''<section class="seo-content">
{self.crumbs_html([("1QTools", "/"), (label, url)])}
<h2>{esc(label)} — free online, no sign-up</h2>
<p>{esc(meta['intro'])} 1QTools offers {len(items)} free {esc(label.lower())} that run directly in your browser on phone and desktop.</p>
<h2>Tools in this category</h2><ul>{links}</ul>
<h2>Common uses</h2><ul>{uses}</ul>
<h2>Tips</h2><ul>{tips}</ul>
<h2>Frequently asked questions</h2>{faq_html}
<h2>More tool categories</h2><ul>{other}</ul>
<p><a href="/">Browse all {len(self.tools)} free tools</a></p>
</section>'''
        return url, self.page(title, desc, url, graph, seo,
                              keywords=f"{label.lower()} online free, " + ", ".join(t['name'].lower() for t in items[:6]), share_title=label)

    def static_page(self, slug, title, desc, body):
        url = f"{BASE}/tools/{slug}/"
        graph = [self.org(), self.website(),
                 {"@type": "WebPage", "@id": url + "#page", "url": url, "name": title,
                  "description": desc, "inLanguage": "en", "dateModified": self.lastmod},
                 self.crumbs_ld([("1QTools", BASE + "/"), (title.split(" — ")[0], url)])]
        body = re.sub(r'<h2>(.*?)</h2>', r'<h1>\1</h1>', body, count=1, flags=re.S)
        seo = (f'<section class="seo-content static-page">'
               f'{self.crumbs_html([("1QTools", "/"), (title.split(" — ")[0], url)])}'
               f'{body}</section>')
        return url, self.page(title, desc, url, graph, seo, static=True, share_title=title.split(' — ')[0])

    def all_pages(self):
        pages = [("index.html",) + self.home_page()]
        for cat in self.cats:
            url, content = self.category_page(cat)
            pages.append((f"category/{cat}/index.html", url, content))
        for t in self.tools:
            url, content = self.tool_page(t)
            pages.append((f"{t['slug']}/index.html", url, content))
        privacy = '''<h2>Privacy Policy — 1QTools</h2>
<p>1QTools by 1QUANT provides free online tools that run in your browser. Files and text you process with our tools are handled locally on your device and are not uploaded to our servers, except where a tool clearly states otherwise (for example, speech recognition may use your browser's online speech service, and some tools download libraries or AI models from a content delivery network).</p>
<h3>Cookies and advertising</h3>
<p>We may use Google AdSense to show advertisements on this website. Google and its partners may use cookies, including the DoubleClick cookie, to serve ads based on your visits to this and other websites. You can opt out of personalised advertising by visiting Google Ads Settings, and you can control cookies in your browser settings.</p>
<h3>Analytics and logs</h3>
<p>We count visits anonymously to understand which tools are used most: the page or tool visited, device type (mobile, tablet or desktop) and the referring website's name. A random ID stored in your browser helps us count unique visitors; it is stored on our server only in hashed form, and your IP address is not stored in our analytics. If your browser sends a Do Not Track signal, we do not count your visit. Our server may also record standard technical logs for security and reliability. We do not sell personal data.</p>
<h3>Contact</h3><p>Questions about privacy: <a href="mailto:admin@1quant.dev">admin@1quant.dev</a></p>
<p><a href="/">Back to all free tools</a></p>'''
        pages.append(("privacy/index.html",) + self.static_page(
            "privacy", "Privacy Policy — 1QTools by 1QUANT",
            "1QTools privacy policy: tools run in your browser, files are not uploaded. Information about cookies and Google AdSense advertising.",
            privacy))
        about = f'''<h2>About 1QTools</h2>
<p><strong>1QTools</strong> is the official name of <a href="https://1qtools.com/">1qtools.com</a>. People may also search for it as “1Q Tools” or “QTools”. It is a free online tools website by <a href="{ORG}/">1QUANT</a>, a software company founded by Abubakar. It offers {len(self.tools)} fast, private tools for images, PDFs, video, audio, AI, text, business documents, development and everyday calculations.</p>
<p>Every tool is designed to run in your browser so your files stay on your device. No sign-up and no installation are needed.</p>
<h3>Contact</h3><p>Email: <a href="mailto:admin@1quant.dev">admin@1quant.dev</a> · Instagram: <a href="https://www.instagram.com/1quant.dev/">@1quant.dev</a></p>
<p><a href="/">Browse all free tools</a></p>'''
        pages.append(("about/index.html",) + self.static_page(
            "about", "About 1QTools — Free Online Tools by 1QUANT",
            "1QTools by 1QUANT: free, private online tools for image, PDF, video, audio, AI and business tasks. No sign-up, files never uploaded.",
            about))
        terms = '''<h2>Terms of Use — 1QTools</h2>
<p>1QTools by 1QUANT provides free online tools for personal and business use. By using this website you agree to these terms.</p>
<h3>Use of tools</h3>
<p>Tools are provided "as is" without warranties. Always keep a backup of your original files and verify results (especially invoices, resumes and calculations) before relying on them.</p>
<h3>Your files</h3>
<p>Files and text you process stay on your device, except where a tool clearly states otherwise. You are responsible for having the right to use the files and content you process.</p>
<h3>Advertising</h3>
<p>This website may show advertisements, including Google AdSense ads. Ad content is provided by third parties.</p>
<h3>Contact</h3><p>Questions: <a href="mailto:admin@1quant.dev">admin@1quant.dev</a></p>
<p><a href="/">Back to all free tools</a> · <a href="/tools/privacy/">Privacy Policy</a></p>'''
        pages.append(("terms/index.html",) + self.static_page(
            "terms", "Terms of Use — 1QTools by 1QUANT",
            "1QTools terms of use: free online tools provided as-is, your files stay on your device, advertising disclosure.",
            terms))
        return pages

    def sitemap(self, pages, lastmods):
        prio_cat = {"ai": "0.9", "image": "0.9", "pdf": "0.9", "business": "0.8",
                    "video": "0.8", "audio": "0.7", "text": "0.7", "dev": "0.7", "calc": "0.8"}
        tool_cat = {t['slug']: t['cat'] for t in self.tools}
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
               'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
        for rel, url, _ in pages:
            if url == BASE + "/": pr, cf = "1.0", "daily"
            elif "/category/" in url: pr, cf = "0.8", "weekly"
            elif url.rstrip("/").split("/")[-1] in tool_cat:
                pr, cf = prio_cat.get(tool_cat[url.rstrip("/").split("/")[-1]], "0.7"), "weekly"
            else: pr, cf = "0.5", "monthly"
            lm = lastmods.get(url, self.lastmod)
            out.append(f"<url><loc>{url}</loc><lastmod>{lm}</lastmod><changefreq>{cf}</changefreq>"
                       f"<priority>{pr}</priority>"
                       f"<image:image><image:loc>{BASE}/og.jpg</image:loc><image:title>1QTools — Free Online Tools by 1QUANT</image:title></image:image></url>")
        out.append("</urlset>")
        return "\n".join(out) + "\n"

    def manifest(self):
        return json.dumps({
            "name": "1QTools", "short_name": "1QTools",
            "description": f"{len(self.tools)} free online tools by 1QUANT. No sign-up, files never uploaded.",
            "start_url": "/", "scope": "/", "display": "standalone",
            "background_color": "#070b1d", "theme_color": "#070b1d", "lang": "en",
            "icons": [{"src": f"{BASE}/favicon.png", "sizes": "512x512",
                       "type": "image/png", "purpose": "any"}]}, indent=1)

def visible_text(page_html):
    txt = re.sub(r'<script.*?</script>|<style.*?</style>', ' ', page_html, flags=re.S)
    txt = re.sub(r'<!--.*?-->', ' ', txt, flags=re.S)
    txt = re.sub(r'<[^>]+>', ' ', txt)
    return re.sub(r'\s+', ' ', html.unescape(txt)).strip()

def audit(pages):
    """pages: list of (rel, url, content). Returns score + issues."""
    issues, titles, descs, page_rows = [], {}, {}, []
    known = {url for _, url, _ in pages}
    for rel, url, content in pages:
        p_issues = []
        def issue(sev, msg, fix=""):
            p_issues.append({"url": url, "severity": sev, "issue": msg, "fix": fix})
        m = re.search(r'<title>(.*?)</title>', content, re.S)
        title = html.unescape(m.group(1)).strip() if m else ""
        if not title: issue("high", "Missing title")
        elif len(title) > 65: issue("medium", f"Title too long ({len(title)} chars)")
        elif len(title) < 15: issue("low", f"Title too short ({len(title)} chars)")
        if title in titles: issue("high", f"Duplicate title with {titles[title]}")
        titles.setdefault(title, url)
        m = re.search(r'<meta name="description" content="([^"]*)"', content)
        desc = html.unescape(m.group(1)) if m else ""
        if not desc: issue("high", "Missing meta description")
        elif len(desc) > 165: issue("medium", f"Description too long ({len(desc)} chars)")
        elif len(desc) < 70: issue("low", f"Description too short ({len(desc)} chars)")
        if desc and desc in descs: issue("medium", f"Duplicate description with {descs[desc]}")
        descs.setdefault(desc, url)
        m = re.search(r'<link rel="canonical" href="([^"]*)"', content)
        if not m: issue("high", "Missing canonical")
        elif m.group(1) != url: issue("high", f"Canonical mismatch: {m.group(1)}")
        h1 = len(re.findall(r'<h1[\s>]', content))
        if h1 != 1: issue("medium", f"H1 count is {h1}, expected 1")
        if 'property="og:title"' not in content: issue("medium", "Missing Open Graph tags")
        if 'property="og:site_name" content="1QTools"' not in content: issue("high", "Brand site_name is not 1QTools")
        if '"name": "1QTools"' not in content or '"QTools"' not in content: issue("high", "WebSite brand/alternateName schema missing")
        if "QuantTools" in title: issue("high", "Old QuantTools brand in title")
        if ('data-share-row' not in content or 'https://wa.me/?text=' not in content
                or 'data-share-copy' not in content
                or urllib.parse.quote(url, safe="") not in content):
            issue("high", "Share buttons missing or not sharing the canonical URL")
        if 'name="viewport"' not in content: issue("high", "Missing viewport meta")
        if '<html lang="en">' not in content: issue("low", "Missing lang=en")
        schema_types = []
        for sm in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', content, re.S):
            try:
                data = json.loads(sm.group(1))
                for node in data.get("@graph", [data]):
                    if node.get("@type"): schema_types.append(node["@type"])
            except Exception:
                issue("high", "Invalid JSON-LD schema")
        if not schema_types: issue("medium", "No structured data (schema)")
        words = len(visible_text(content).split())
        if words < 250: issue("medium", f"Thin content ({words} words)")
        links = re.findall(r'href="(/tools/[^"#?]*)"', content)
        broken = []
        for link in set(links):
            full = BASE + (link if link.endswith("/") or "." in link.rsplit("/", 1)[-1] else link + "/")
            if full not in known and not (WEB / link.replace("/tools/", "", 1)).exists():
                broken.append(link)
        if broken: issue("high", f"Broken internal links: {', '.join(sorted(broken)[:5])}")
        if len(set(links)) < 5: issue("low", f"Few internal links ({len(set(links))})")
        for img in re.findall(r'<img[^>]*>', content):
            if 'alt=' not in img: issue("low", "Image without alt text"); break
        deduct = {"high": 12, "medium": 5, "low": 2}
        score = max(0, 100 - sum(deduct[i["severity"]] for i in p_issues))
        page_rows.append({"url": url, "score": score, "words": words,
                          "title_chars": len(title), "desc_chars": len(desc),
                          "schema": sorted(set(schema_types)),
                          "internal_links": len(set(links)), "issues": len(p_issues)})
        issues.extend(p_issues)
    overall = round(sum(r["score"] for r in page_rows) / len(page_rows)) if page_rows else 0
    return {"score": overall, "pages": len(page_rows), "issues": issues,
            "page_rows": sorted(page_rows, key=lambda r: r["score"])}

def read_existing_pages(expected):
    pages = []
    for rel, url in expected:
        try: pages.append((rel, url, (WEB / rel).read_text()))
        except Exception: pages.append((rel, url, ""))
    return pages

def indexnow_ping(urls, cfg, state):
    if not cfg.get("indexnow") or not urls:
        return {"status": "skipped", "urls": 0}
    key = state.get("indexnow_key") or secrets.token_hex(16)
    state["indexnow_key"] = key
    write_web(f"{key}.txt", key + "\n")
    payload = json.dumps({"host": "1qtools.com", "key": key,
                          "keyLocation": f"{BASE}/{key}.txt",
                          "urlList": urls[:10000]}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=payload,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"status": f"sent (HTTP {resp.status})", "urls": len(urls)}
    except Exception as e:
        return {"status": f"failed: {type(e).__name__}", "urls": len(urls)}

def backup_files(rels):
    stamp = now_ist().strftime("%Y%m%d-%H%M%S")
    dest = DATA / "seo-backups" / stamp
    saved = 0
    for rel in rels:
        src = WEB / rel
        if src.exists():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest / rel); saved += 1
    # keep only the 5 newest backups
    root = DATA / "seo-backups"
    if root.exists():
        for old in sorted(root.iterdir())[:-5]:
            shutil.rmtree(old, ignore_errors=True)
    return saved

def run_agent(force=False, source="manual"):
    cfg = get_config()
    if not force and not cfg.get("auto"):
        return {"skipped": True, "reason": "Auto SEO is OFF in Admin"}
    lock = DATA / "seo.lock"
    DATA.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
    except FileExistsError:
        if lock.stat().st_mtime > __import__("time").time() - 600:
            return {"skipped": True, "reason": "Another SEO run is in progress"}
        lock.unlink(missing_ok=True)
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.close(fd)
    try:
        started = now_ist()
        template = TEMPLATE.read_text()
        app_js = (WEB / "app.js").read_text()
        cats, tools = parse_tools(app_js)
        state = load_json(DATA / "seo-state.json", {})
        today = started.strftime("%Y-%m-%d")
        gen = Generator(template, cats, tools, today)
        new_pages = gen.all_pages()
        expected = [(rel, url) for rel, url, _ in new_pages]
        before = audit(read_existing_pages(expected))
        changed, fixes = [], []
        lastmods = dict(state.get("lastmods", {}))
        if cfg.get("autofix"):
            to_write = []
            for rel, url, content in new_pages:
                try: old = (WEB / rel).read_text()
                except Exception: old = None
                # dateModified churn alone must not count as a change
                norm = lambda s: re.sub(r'"dateModified": "[^"]*"', '"dateModified": "X"', s or "")
                if old is None or norm(old) != norm(content):
                    to_write.append((rel, url, content))
            if to_write:
                backup_files([rel for rel, _, _ in to_write] + ["sitemap.xml"])
            for rel, url, content in to_write:
                if write_web(rel, content):
                    changed.append(url); lastmods[url] = today
            if changed:
                fixes.append(f"Regenerated {len(changed)} page(s) with unique meta, content, schema and internal links")
            if publish_verification(cfg):
                fixes.append("Updated Google/Bing verification meta tags")
            sitemap = gen.sitemap(new_pages, lastmods)
            if write_web("sitemap.xml", sitemap):
                fixes.append(f"Updated sitemap.xml ({len(new_pages)} URLs, real lastmod dates)")
                if BASE + "/" not in changed: changed.append(BASE + "/")
            if write_web("manifest.webmanifest", gen.manifest()):
                fixes.append("Updated web app manifest")
            state["lastmods"] = lastmods
        after_pages = read_existing_pages(expected)
        after = audit(after_pages)
        # First ever run: submit every URL to IndexNow; later only changed ones.
        submit = changed if state.get("indexnow_done") else [url for _, url, _ in new_pages]
        ping = indexnow_ping(submit, cfg, state)
        if ping["status"].startswith("sent"): state["indexnow_done"] = True
        report = {
            "run_at": started.strftime("%Y-%m-%d %H:%M IST"), "source": source,
            "tools": len(tools), "pages": after["pages"],
            "score_before": before["score"], "score": after["score"],
            "issues_before": len(before["issues"]), "issues": after["issues"][:100],
            "issue_count": len(after["issues"]),
            "changed_urls": changed, "fixes": fixes, "indexnow": ping,
            "worst_pages": after["page_rows"][:10],
            "config": {k: cfg[k] for k in ("auto", "autofix", "indexnow")},
            "note": "Submit https://1qtools.com/sitemap.xml in Google Search Console. "
                    "IndexNow covers Bing/Yandex/DuckDuckGo; Google indexing/ranking is Google's decision.",
        }
        history = state.get("history", [])
        history.append({"run_at": report["run_at"], "source": source, "score": after["score"],
                        "changed": len(changed), "issues": len(after["issues"])})
        state["history"] = history[-30:]
        state["last_run"] = report["run_at"]; state["last_score"] = after["score"]
        save_json(DATA / "seo-state.json", state)
        save_json(DATA / "seo-report.json", report)
        return report
    finally:
        lock.unlink(missing_ok=True)

def get_report():
    return load_json(DATA / "seo-report.json", {})

if __name__ == "__main__":
    import sys
    if "--audit-only" in sys.argv:
        template = TEMPLATE.read_text(); cats, tools = parse_tools((WEB / "app.js").read_text())
        gen = Generator(template, cats, tools, now_ist().strftime("%Y-%m-%d"))
        expected = [(rel, url) for rel, url, _ in gen.all_pages()]
        result = audit(read_existing_pages(expected))
        print(json.dumps({"score": result["score"], "pages": result["pages"],
                          "issues": result["issues"][:20]}, indent=1))
    else:
        result = run_agent(force="--force" in sys.argv,
                           source="timer" if "--timer" in sys.argv else "cli")
        print(json.dumps({k: result.get(k) for k in
                          ("skipped", "reason", "run_at", "score_before", "score",
                           "issue_count", "fixes", "indexnow")}, indent=1))
