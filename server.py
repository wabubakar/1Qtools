#!/usr/bin/env python3
"""1QTools server — licence-protected.

Run a cloned copy of 1QTools:

    pip install -r requirements.txt   # ML-DSA-87 verification library
    python3 build_seo.py     # generate dist/ tool pages
    python3 server.py        # serve on PORT (default 8080)

Without a valid 1QTools licence from 1QUANT (bound to your exact domain,
checked online against the 1QUANT Licence System, ML-DSA-87 signed), every
page shows the activation screen instead of the tools. After activation the
licence is re-checked every 5 minutes; if it expires, is suspended or is
revoked, the site locks again automatically. A pending/expired licence
shows the public 1QUANT payment page so it can be renewed.

Environment: PORT, HOST (default 0.0.0.0), LICENCE_CONFIG (path of
licence.json, default next to this file).
"""
import hashlib, html, mimetypes, os, pathlib, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

import licence

ROOT = pathlib.Path(__file__).resolve().parent
DIST = ROOT / "dist"
PORT = int(os.environ.get("PORT", "8080"))
HOST = os.environ.get("HOST", "0.0.0.0")
RECHECK_SECONDS = 300

# Pin of the official licence module. Deleting or editing licence.py (or
# this gate) breaks the hash chain in licence.INTEGRITY and the process
# crashes permanently instead of running unlicensed.
EXPECTED_LICENCE_SHA256 = "30bf914c878e754fff7be29473fcd9bdda217b3259d179501c3d7bd469d252bb"

_state = {"valid": False, "status": "checking", "message": "", "last_check": 0}
_lock = threading.Lock()


def _fatal_tamper(reason):
    print(f"FATAL: 1QTools licence integrity check failed ({reason}). "
          "This copy is permanently disabled. Obtain a fresh official "
          "copy from 1QUANT and activate a valid licence.", file=sys.stderr)
    os._exit(78)


def _verify_integrity_or_crash():
    try:
        digest = hashlib.sha256((ROOT / "licence.py").read_bytes()).hexdigest()
    except Exception:
        _fatal_tamper("licence module missing")
    if digest != EXPECTED_LICENCE_SHA256:
        _fatal_tamper("licence module modified")
    ok, reason = licence.verify_integrity(ROOT)
    if not ok:
        _fatal_tamper(reason)


def _watchdog():
    # Tampering while running crashes the whole process, permanently.
    while True:
        time.sleep(30)
        _verify_integrity_or_crash()


def refresh_state(force=False):
    with _lock:
        if not force and time.time() - _state.get("last_check", 0) < RECHECK_SECONDS \
                and _state.get("status") != "checking":
            return dict(_state)
    st = licence.check(ROOT)
    if st.get("status") == "tampered" or \
            st.get("integrity_token") != licence.integrity_token(st.get("status")):
        _fatal_tamper("licence state failed integrity verification")
    with _lock:
        _state.update(st)
        return dict(_state)


def activation_page(state, error=""):
    msg = error or state.get("message") or ""
    pay = state.get("payment_url") or ""
    pay_btn = (f'<a class="pay" href="{html.escape(pay)}">Pay / Renew Licence</a>'
               if pay else "")
    status = html.escape(state.get("status") or "not_activated")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="robots" content="noindex,nofollow">
<title>1QTools — Licence Activation</title>
<style>
*{{box-sizing:border-box}}body{{margin:0;min-height:100vh;display:flex;align-items:center;
justify-content:center;padding:20px;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;
background:radial-gradient(900px 500px at 20% 0%,#123a6b,transparent),#050b1d;color:#eef2ff}}
.card{{width:100%;max-width:440px;background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.14);
border-radius:22px;padding:30px 26px;backdrop-filter:blur(14px);box-shadow:0 24px 60px rgba(0,0,0,.45)}}
.logo{{width:54px;height:54px;border-radius:15px;display:flex;align-items:center;justify-content:center;
font-weight:800;font-size:21px;color:#fff;background:linear-gradient(135deg,#06b6d4,#6366f1,#d946ef)}}
h1{{font-size:23px;margin:16px 0 6px}}p{{color:#aeb9dd;line-height:1.55;font-size:14.5px;margin:0 0 14px}}
.badge{{display:inline-block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:#7dd3fc;
border:1px solid rgba(125,211,252,.4);border-radius:999px;padding:4px 10px;margin-bottom:12px}}
.err{{background:rgba(244,63,94,.14);border:1px solid rgba(244,63,94,.45);color:#fecdd3;
border-radius:12px;padding:11px 13px;font-size:14px;margin-bottom:14px;line-height:1.5}}
label{{display:block;font-size:13px;color:#c7d0f2;margin:14px 0 6px}}
input{{width:100%;padding:13px 14px;border-radius:12px;border:1px solid rgba(255,255,255,.18);
background:rgba(0,0,0,.28);color:#fff;font-size:15px;outline:none}}
input:focus{{border-color:#38bdf8}}
button,.pay{{display:block;width:100%;text-align:center;margin-top:18px;padding:14px;border:0;border-radius:12px;
font-size:15.5px;font-weight:700;cursor:pointer;text-decoration:none;color:#081018;
background:linear-gradient(135deg,#f5c451,#f59e0b)}}
.pay{{background:rgba(255,255,255,.1);color:#fff;border:1px solid rgba(255,255,255,.25)}}
.foot{{margin-top:18px;font-size:12.5px;color:#8492bd;text-align:center;line-height:1.6}}
.foot a{{color:#7dd3fc;text-decoration:none}}
</style></head><body><main class="card">
<div class="logo">1Q</div>
<h1>1QTools Licence Activation</h1>
<span class="badge">{status}</span>
<p>This copy of 1QTools is licence-protected. Enter the licence key issued
by 1QUANT for this exact domain to activate it. One licence works on one
domain and one machine.</p>
{f'<div class="err">{html.escape(msg)}</div>' if msg else ''}
<form method="post" action="/licence/activate">
<label for="key">Licence Key</label>
<input id="key" name="licence_key" required autocomplete="off" autocapitalize="characters"
 placeholder="XXXX-XXXX-XXXX-XXXX">
<label for="domain">Domain</label>
<input id="domain" name="domain" required autocomplete="off" autocapitalize="none"
 placeholder="tools.example.com" value="{html.escape(state.get('domain') or '')}">
<button type="submit">Activate Licence</button>
</form>
{pay_btn}
<div class="foot">Post-Quantum ML-DSA-87 Protected<br>
Developed by <a href="https://1quant.dev">1QUANT</a> · Beyond The Next Dimension</div>
</main></body></html>"""


class H(BaseHTTPRequestHandler):
    server_version = "1QTools"

    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="text/html; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def do_GET(self):
        self._handle()

    def do_HEAD(self):
        self._handle()

    def do_POST(self):
        path = urlparse(self.path).path
        if path.rstrip("/") == "/licence/activate":
            n = min(int(self.headers.get("Content-Length") or 0), 8192)
            form = {k: v[0] for k, v in
                    parse_qs(self.rfile.read(n).decode(errors="ignore")).items()}
            st = licence.activate(form.get("licence_key", ""),
                                  form.get("domain", ""), ROOT)
            with _lock:
                _state.update(st)
            if st["valid"]:
                self.send_response(303)
                self.send_header("Location", "/")
                self.end_headers()
            else:
                self._send(402, activation_page(st),
                           extra={"Cache-Control": "no-store"})
            return
        self._send(404, "Not found", "text/plain")

    def _handle(self):
        path = unquote(urlparse(self.path).path)
        if path == "/health":
            st = refresh_state()
            self._send(200 if st["valid"] else 402,
                       '{"product":"1QTools","licence_valid":%s,"status":"%s"}'
                       % ("true" if st["valid"] else "false", st["status"]),
                       "application/json", {"Cache-Control": "no-store"})
            return
        st = refresh_state()
        if not st["valid"]:
            # Locked: no tool page, asset or API is served without licence.
            self._send(402, activation_page(st),
                       extra={"Cache-Control": "no-store",
                              "X-Robots-Tag": "noindex,nofollow"})
            return
        self._serve_static(path)

    def _serve_static(self, path):
        # Live layout: / = home, /tools/<slug>/ = tool, /tools/<asset> = asset.
        rel = path.lstrip("/")
        if rel.startswith("tools/"):
            rel = rel[len("tools/"):]
        candidates = []
        if rel in ("", "index.html"):
            candidates = [DIST / "index.html", ROOT / "index.html"]
        else:
            candidates = [DIST / rel, ROOT / rel]
            if rel.endswith("/"):
                candidates = [DIST / rel / "index.html", ROOT / rel / "index.html"]
            elif "." not in pathlib.Path(rel).name:
                candidates += [DIST / rel / "index.html"]
        for cand in candidates:
            try:
                cand = cand.resolve()
            except Exception:
                continue
            if ROOT not in cand.parents and cand != ROOT:
                continue
            # Never serve licence config, source secrets or admin data.
            if cand.name in ("licence.json", ".env") or \
                    "ads-admin" in cand.parts or cand.suffix in (".py", ".json.tmp"):
                continue
            if cand.is_file():
                ctype = mimetypes.guess_type(str(cand))[0] or "application/octet-stream"
                self._send(200, cand.read_bytes(), ctype)
                return
        self._send(404, "Not found", "text/plain")


if __name__ == "__main__":
    _verify_integrity_or_crash()
    threading.Thread(target=_watchdog, daemon=True).start()
    st = refresh_state(force=True)
    print(f"1QTools licence: {'ACTIVE' if st['valid'] else 'LOCKED'} "
          f"({st['status']}) — {st.get('message','')}")
    print(f"1QTools serving on http://{HOST}:{PORT}/")
    ThreadingHTTPServer((HOST, PORT), H).serve_forever()
