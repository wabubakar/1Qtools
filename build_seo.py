#!/usr/bin/env python3
"""Generate 1QTools SEO pages into dist/ using the Auto SEO Agent engine
(ads-admin/seo_agent.py) so local builds and the live daily agent match.
Deploy dist/ to /var/www/quanttools (preserve ads*.html, ads.txt, seo-head.html
written by Admin on the server)."""
import pathlib, shutil, sys
ROOT = pathlib.Path(__file__).parent
sys.path.insert(0, str(ROOT / "ads-admin"))
import seo_agent

DIST = ROOT / "dist"
if DIST.exists(): shutil.rmtree(DIST)
DIST.mkdir()
for f in ["style.css", "app.js", "logo.svg", "logo.png", "favicon.svg",
          "favicon.png", "favicon-32.png", "apple-touch-icon.png", "og.jpg",
          "og-image.jpg", "og-pdf.jpg", "og-video.jpg", "og-audio.jpg",
          "og-ai.jpg", "og-text.jpg", "og-business.jpg", "og-dev.jpg",
          "og-calc.jpg"]:
    shutil.copy(ROOT / f, DIST / f)
shutil.copytree(ROOT / "vendor", DIST / "vendor")
seo_agent.WEB = DIST  # asset hashes + audit read from dist
cats, tools = seo_agent.parse_tools((ROOT / "app.js").read_text())
gen = seo_agent.Generator((ROOT / "index.html").read_text(), cats, tools,
                          seo_agent.now_ist().strftime("%Y-%m-%d"))
pages = gen.all_pages()
for rel, url, content in pages:
    dest = DIST / rel; dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content)
(DIST / "sitemap.xml").write_text(gen.sitemap(pages, {}))
(DIST / "manifest.webmanifest").write_text(gen.manifest())
for name in ["adsense-head.html", "seo-head.html", "ads-slot-home-top.html",
             "ads-slot-home-feed.html", "ads-slot-tool-top.html",
             "ads-slot-tool-bottom.html", "ads-slot-footer.html"]:
    (DIST / name).write_text("")
result = seo_agent.audit(pages)
share_pages = sum(1 for _, _, c in pages
                  if "data-share-row" in c and "https://wa.me/?text=" in c
                  and "data-share-copy" in c)
print(f"Share buttons: {share_pages}/{len(pages)} pages")
if share_pages != len(pages):
    raise SystemExit("Share row missing on some pages — build aborted")
print(f"Built {len(tools)} tools, {len(pages)} pages -> {DIST} | SEO score {result['score']}/100, issues {len(result['issues'])}")
for i in result["issues"][:10]: print(" ", i)
