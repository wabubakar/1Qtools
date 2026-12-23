# 1QTools

**57 Free Online Tools by 1QUANT**

Free browser-based tools — image, PDF, text, developer, calculator, video, audio and AI tools. No install, no sign-up; files stay in the browser.

- Live: https://1qtools.com
- Developed by: [1QUANT](https://1quant.dev)

## Highlights

- 57 tools: image editor, background remover, PDF tools, QR/barcode, invoice generator, AI resume builder, backlink generator and more
- Liquid Glass UI, compact tool tiles, clean per-tool URLs
- Auto SEO agent, daily bot test agent and visitor analytics (Admin)
- AdSense-ready placements

## Tech Stack

- HTML / CSS / JavaScript (browser-based)
- Python (Admin, SEO & bot agents)
- Nginx + Linux

## Clone

```bash
git clone https://github.com/wabubakar/1qtools.git
cd 1qtools
```

## Licence Required

1QTools is licence-protected software by 1QUANT. A cloned copy does not run
without a valid **1QTools licence** issued by 1QUANT:

```bash
python3 build_seo.py   # generate dist/ tool pages
python3 server.py      # serve on PORT (default 8080)
```

Open the site and enter your licence key + the exact domain it was issued
for on the activation screen. The licence is checked online against the
1QUANT Licence System (Post-Quantum ML-DSA-87 signed, RSA nowhere):

- **Product-bound** — only a licence issued for 1QTools unlocks 1QTools.
- **Domain-bound** — 1 licence = 1 domain (exact host only).
- **Machine-bound** — first activation binds the licence to that machine;
  copying the key elsewhere does not work. Seat limit applies.
- **Expiry / suspend / revoke** — re-checked every 5 minutes; an expired,
  suspended or revoked licence locks the site again automatically, with a
  renewal payment link when payment is due.
- The Admin (`ads-admin/`) enforces the same licence when run with
  `LICENCE_REQUIRED=1`.

### Tamper Protection

The licence system is entangled with the core files (`server.py`,
`licence.py`, `app.js`, `index.html`, `style.css`, `build_seo.py`) through
a SHA-256 integrity chain checked at startup, on every licence check and
by a watchdog while running. Removing or editing the licence gate, the
licence module, the browser guard or any core asset crashes the process
and writes a persistent tamper lock — that copy never runs again, even if
the edited file is restored. Serving the files statically without the
licence server also fails: the app itself checks for a valid licence and
crashes to the licence screen. A fresh official copy plus a valid licence
is the only way to run 1QTools.

Your licence key is stored only in `licence.json` on your server (mode
0600, git-ignored) — never commit it. To buy a licence, visit
https://1quant.dev/buy-licence/ — choose 1QTools, enter your exact domain,
pay by UPI and submit the UTR; your licence key is emailed after payment
verification. For renewal, use the secure payment link in your renewal email
or contact 1QUANT via https://1quant.dev.

> Note: binary image assets are not included in this source snapshot.

---

Built by [1QUANT](https://1quant.dev) · DESIGN. DEVELOP. DEPLOY. EVOLVE.
