# 1QTools

**67 Free Online Tools by 1QUANT**

Free browser-based tools — image, PDF, text, developer, calculator, video, audio, business and AI & smart tools. No install, no sign-up; most tools run fully in your browser so files stay on your device (the few exceptions, like speech recognition, say so on the tool).

- Live: https://1qtools.com
- Developed by: [1QUANT](https://1quant.dev)

## Highlights

- 67 tools: AI Chat (instant assistant + optional on-device SmolLM2 model), image compressor/resizer/converter/cropper, background remover (MediaPipe AI), PDF merge/split/rotate/editor, PDF to Word, Word to PDF, PDF compressor, JPG↔PNG converters, photo enhancer, WhatsApp DP & status maker, video compressor/trimmer/to-GIF, MP4 to MP3, QR/barcode, invoice generator, resume builder, OCR, speech to text, backlink listing helper and more
- Honest labelling: tools marked AI use a real on-device model; smart tools use fast on-device analysis (no AI model)
- Liquid Glass UI, compact tool tiles, clean per-tool URLs, share buttons
- Auto SEO agent (unique per-tool content), daily bot test agent and privacy-friendly visitor analytics (Admin)
- AdSense-ready placements (Auto Ads + optional manual slots; empty slots collapse)
- CDN libraries pinned with Subresource Integrity (SRI) hashes; strict CSP

## Tech Stack

- HTML / CSS / JavaScript (browser-based)
- Python (Admin, SEO & bot agents, licence verification)
- Nginx + Linux

## Clone

```bash
git clone https://github.com/wabubakar/1Qtools.git
cd 1Qtools
```

## Licence Required

1QTools is licence-protected software by 1QUANT. A cloned copy does not run
without a valid **1QTools licence** issued by 1QUANT:

```bash
pip install -r requirements.txt   # ML-DSA-87 verification library (dilithium-py)
python3 build_seo.py              # generate dist/ tool pages
python3 server.py                 # serve on PORT (default 8080)
```

Open the site and enter your licence key + the exact domain it was issued
for on the activation screen. The licence is checked online against the
1QUANT Licence System (Post-Quantum ML-DSA-87 signed, FIPS 204, RSA nowhere).
Every payload's ML-DSA-87 signature is cryptographically verified in
`licence.py`, and the licence server's public key is pinned on first
activation — a forged or tampered cached payload is rejected, including
offline. Run `python3 test_licence.py` to see the verification tests.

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
`licence.py`, `app.js`, `index.html`, `style.css`, `build_seo.py`,
`requirements.txt`) through a SHA-256 integrity chain checked at startup,
on every licence check and by a watchdog while running. Removing or
editing the licence gate, the licence module or any core asset crashes
the process and writes a persistent tamper lock — that copy never runs
again, even if the edited file is restored. A fresh official copy plus a
valid licence is the only way to run 1QTools. (As with any client-side
protection, this raises the bar; nothing is 100% crack-proof.)

Your licence key is stored only in `licence.json` on your server (mode
0600, git-ignored) — never commit it. To buy a licence, visit
https://1quant.dev/buy-licence/ — choose 1QTools, enter your exact domain,
pay by UPI and submit the UTR; your licence key is emailed after payment
verification. For renewal, use the secure payment link in your renewal email
or contact 1QUANT via https://1quant.dev.

> Note: binary image assets are not included in this source snapshot.

---

Built by [1QUANT](https://1quant.dev) · DESIGN. DEVELOP. DEPLOY. EVOLVE.
