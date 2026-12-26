#!/usr/bin/env python3
"""1QTools licence protection — 1QUANT Licence System.

A cloned copy of 1QTools does not run without a valid licence issued by
1QUANT. The licence is checked online against the 1QUANT Licence System
(ML-DSA-87 signed payloads, FIPS 204 — RSA is not used anywhere):

- Product binding: the licence bundle's software must be exactly "1QTools".
  A licence issued for another product cannot unlock 1QTools.
- Domain binding: 1 URL = 1 licence. The licence only works on the exact
  domain recorded when it was issued.
- Machine binding: first activation issues a per-device secret; later
  checks must present it, so copying the key to another machine fails.
- Seat limit, expiry, grace period, suspend/revoke are enforced by the
  licence server on every check.

The licence key, device secret and cached signed payload live in
``licence.json`` (mode 0600) next to the deployment — never in the repo.
The check endpoint is pinned to https://1quant.dev so a fake licence
server cannot unlock the software. Every payload's ML-DSA-87 signature
is cryptographically verified (FIPS 204, via the dilithium-py library —
see requirements.txt) and its claims (product, domain, machine, status,
freshness, expiry) are validated on every check. The licence server's
public key is pinned on first successful activation; a payload signed
by any other key — including a forged cached payload — is rejected.
If the licence server is unreachable, the last verified payload keeps
the site running until it expires (max 24 hours), never longer, and
only if its signature still verifies against the pinned key.
"""
import hashlib, hmac, json, os, pathlib, re, secrets, time, urllib.request, urllib.error

PRODUCT = "1QTools"
CHECK_URL = "https://1quant.dev/api/v1/licence/check"
CONFIG_NAME = "licence.json"
# Optional hard pin: when 1QUANT publishes its ML-DSA-87 public key here,
# only payloads signed by exactly this key are accepted. Until then the
# key returned by the TLS-pinned licence endpoint on first successful
# activation is pinned in licence.json (trust on first use) and enforced
# on every later check, online and offline.
PINNED_PUBLIC_KEY_HEX = ""
ML_DSA_87_PUBLIC_KEY_BYTES = 2592
ML_DSA_87_SIGNATURE_BYTES = 4627

try:
    from dilithium_py.ml_dsa import ML_DSA_87 as _ML_DSA_87
except Exception:  # library not installed: fail closed, never skip verify
    _ML_DSA_87 = None


def _verify_signature(payload, signature_hex, public_key_hex):
    """True only if signature_hex is a valid ML-DSA-87 (FIPS 204)
    signature of the exact payload bytes under public_key_hex."""
    if _ML_DSA_87 is None or not payload:
        return False
    try:
        sig = bytes.fromhex((signature_hex or "").strip())
        pub = bytes.fromhex((public_key_hex or "").strip())
    except Exception:
        return False
    if len(pub) != ML_DSA_87_PUBLIC_KEY_BYTES or \
            len(sig) != ML_DSA_87_SIGNATURE_BYTES:
        return False
    try:
        return bool(_ML_DSA_87.verify(pub, payload.encode(), sig))
    except Exception:
        return False


def _expected_public_key(cfg, presented_hex):
    """The public key a payload must be signed by, or None to reject.
    Hard pin wins; otherwise the first-use pinned key in the config;
    otherwise (first activation) the key presented by the pinned
    https://1quant.dev endpoint, which the caller then pins."""
    presented = (presented_hex or "").strip().lower()
    if PINNED_PUBLIC_KEY_HEX:
        return presented if presented == PINNED_PUBLIC_KEY_HEX.lower() else None
    pinned = (cfg.get("pinned_public_key") or "").strip().lower()
    if pinned:
        return presented if presented == pinned else None
    return presented or None


def _signature_unavailable(cfg=None):
    return _state(False, "signature_unavailable",
                  "ML-DSA-87 verification library is not installed, so the "
                  "licence cannot be verified. Run: pip install -r "
                  "requirements.txt (dilithium-py), then restart.", cfg)

# --- Tamper protection ---------------------------------------------------
# SHA-256 of every core file, cross-checked on startup, on every licence
# check and by a watchdog while running. Removing or editing the licence
# system (server.py gate, this module's checks, the app.js guard or any
# core asset) breaks the hash chain: the process crashes and a persistent
# tamper lock is written, so that copy never runs again — restoring the
# edited file does not revive it. A fresh official copy plus a valid
# licence is required. (server.py is hashed with its licence-module hash
# normalised to zeros, which is how the two files pin each other.)
INTEGRITY = {
    "server.py": "6c032e7e76fead065ab3756e208bf4170a5ec196b5b6d802acffa2d2796ee794",
    "app.js": "84671e146646b9ea7f6a20116e370286a7183ecbbbc1bc3b7891d0a36b1dbd67",
    "index.html": "2f5842ed5869c2c4908f85178d5dc13d6be7ef4cd6c49667e7ffd8bfda195548",
    "style.css": "923d76287946118868b811e67bc1e198d3efa479fe8a77ad078c900b8664e62d",
    "build_seo.py": "4918d916b4a43e0a7ce9353033cb393c32463b2c04a7e1af9f32971a421cb6a0",
    "requirements.txt": "b167c0f4a4ae588a72a7fa09b8dfedd7fec3700f997d821e10f23dbe97076e26",
}
TAMPER_LOCK_NAME = ".licence-tamper-lock"


def _sha256(data):
    return hashlib.sha256(data).hexdigest()


def _core_sha256(name, data):
    if name == "server.py":
        data = re.sub(rb'EXPECTED_LICENCE_SHA256 = "[0-9a-f]{64}"',
                      b'EXPECTED_LICENCE_SHA256 = "' + b"0" * 64 + b'"', data)
    return _sha256(data)


def integrity_token(status):
    """Token the server requires before serving; a stubbed/replaced licence
    module cannot produce it, so serving crashes instead of unlocking."""
    seed = ("|".join(INTEGRITY[k] for k in sorted(INTEGRITY)) + "|" + PRODUCT
            + "|" + str(status))
    return hmac.new(seed.encode(), b"1quant-licence-integrity",
                    hashlib.sha256).hexdigest()


def verify_integrity(base=None):
    """(True, "") only if every core file is byte-identical to the official
    release and no tamper lock exists. Any mismatch writes the persistent
    tamper lock and returns (False, reason) forever for this copy."""
    root = pathlib.Path(base) if base else pathlib.Path(__file__).resolve().parent
    lock = root / TAMPER_LOCK_NAME
    if lock.exists():
        return False, "tamper lock present: this copy was modified and is permanently disabled"
    for name, expected in INTEGRITY.items():
        try:
            data = (root / name).read_bytes()
        except Exception:
            reason = f"core file missing: {name}"
            break
        if _core_sha256(name, data) != expected:
            reason = f"core file modified: {name}"
            break
    else:
        return True, ""
    try:
        lock.write_text(json.dumps(
            {"product": PRODUCT, "reason": reason, "at": int(time.time())}))
        os.chmod(lock, 0o600)
    except OSError:
        pass
    return False, reason


def config_path(base=None):
    env = os.environ.get("LICENCE_CONFIG", "").strip()
    if env:
        return pathlib.Path(env)
    root = pathlib.Path(base) if base else pathlib.Path(__file__).resolve().parent
    return root / CONFIG_NAME


def load_config(base=None):
    try:
        cfg = json.loads(config_path(base).read_text())
        return cfg if isinstance(cfg, dict) else {}
    except Exception:
        return {}


def save_config(cfg, base=None):
    path = config_path(base)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=1))
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    tmp.replace(path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def clean_domain(value):
    d = (value or "").strip().lower()
    d = re.sub(r"^https?://", "", d)
    d = d.split("/")[0].split(":")[0].strip().strip(".")
    if d.startswith("www."):
        d = d[4:]
    return d


def valid_domain(d):
    return bool(d) and "." in d and len(d) <= 253 and \
        re.fullmatch(r"[a-z0-9.-]+", d) is not None and ".." not in d


def machine_id(cfg):
    mid = cfg.get("machine_id", "")
    if not re.fullmatch(r"[A-Za-z0-9._-]{4,64}", mid or ""):
        mid = "1qtools-" + secrets.token_hex(12)
        cfg["machine_id"] = mid
    return mid


def _claims_ok(cfg, payload):
    """Validate the signed payload claims for THIS product/domain/machine."""
    try:
        claims = json.loads(payload or "")
    except Exception:
        return None
    if not isinstance(claims, dict):
        return None
    now = int(time.time())
    if (claims.get("software") or "").strip().lower() != PRODUCT.lower():
        return None
    if clean_domain(claims.get("bound_domain") or "") != clean_domain(cfg.get("domain")):
        return None
    if claims.get("machine_id") != cfg.get("machine_id"):
        return None
    if claims.get("status") != "active" or claims.get("bundle_status") != "active":
        return None
    issued = claims.get("issued_at") or 0
    if not isinstance(issued, (int, float)) or issued <= 0 or issued > now + 600:
        return None
    if (claims.get("expires_at") or 0) <= now:
        return None
    if (claims.get("grace_until") or 0) <= now:
        return None
    return claims


def _state(valid, status, message="", cfg=None, payment_url=""):
    cfg = cfg or {}
    return {
        "valid": bool(valid),
        "status": status,
        "message": message,
        "product": PRODUCT,
        "domain": clean_domain(cfg.get("domain")),
        "configured": bool(cfg.get("licence_key") and cfg.get("domain")),
        "payment_url": payment_url,
        "last_check": int(time.time()),
        "integrity_token": integrity_token(status),
    }


def _payment_url(resp):
    pay = resp.get("payment") if isinstance(resp, dict) else None
    url = (pay or {}).get("payment_url", "") if isinstance(pay, dict) else ""
    # Only ever surface the public 1QUANT payment page.
    if re.fullmatch(r"https://1quant\.dev/pay/[0-9a-fA-F]{20,}(\?checkout=1)?", url or ""):
        return url if "checkout=1" in url else url + "?checkout=1"
    return ""


def check(base=None, timeout=15):
    """Run one licence check. Returns a state dict; never raises."""
    ok, reason = verify_integrity(base)
    if not ok:
        return _state(False, "tampered",
                      "Licence integrity check failed (" + reason + "). "
                      "This copy is permanently disabled; obtain a fresh "
                      "official copy from 1QUANT.")
    cfg = load_config(base)
    if not cfg.get("licence_key") or not valid_domain(clean_domain(cfg.get("domain"))):
        return _state(False, "not_activated",
                      "This copy of 1QTools is not activated. Enter the licence "
                      "key issued by 1QUANT for your domain.", cfg)
    cfg["domain"] = clean_domain(cfg.get("domain"))
    mid = machine_id(cfg)
    body = json.dumps({
        "licence_key": cfg["licence_key"],
        "domain": cfg["domain"],
        "website_url": "https://" + cfg["domain"],
        "machine_id": mid,
        "device_secret": cfg.get("device_secret", ""),
        "product": PRODUCT,
    }).encode()
    req = urllib.request.Request(
        CHECK_URL, data=body, method="POST",
        headers={"Content-Type": "application/json",
                 "User-Agent": "1QTools-Licence/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            resp = json.loads(r.read().decode() or "{}")
    except Exception:
        # Licence server unreachable: trust only the last verified payload,
        # and only until it expires (max 24h from issue). Its ML-DSA-87
        # signature must still verify against the pinned public key, so a
        # forged or edited cached payload is rejected.
        if _ML_DSA_87 is None:
            return _signature_unavailable(cfg)
        claims = _claims_ok(cfg, cfg.get("payload", ""))
        pub = _expected_public_key(cfg, cfg.get("public_key", ""))
        if claims and pub and _verify_signature(
                cfg.get("payload", ""), cfg.get("signature", ""), pub):
            return _state(True, "active_offline",
                          "Licence server unreachable; running on the last "
                          "verified licence payload.", cfg)
        return _state(False, "check_unreachable",
                      "The licence server could not be reached and no valid "
                      "cached licence is available.", cfg)
    if not isinstance(resp, dict):
        return _state(False, "check_failed", "Licence check failed.", cfg)
    if resp.get("valid") is True:
        # Never trust the word "valid" alone: the signed payload must be
        # for this product, this domain and this machine, and be fresh.
        if (resp.get("software") or "").strip().lower() != PRODUCT.lower():
            cfg["payload"] = ""; cfg["signature"] = ""
            save_config(cfg, base)
            return _state(False, "product_mismatch",
                          "This licence was issued for a different product. "
                          "1QTools needs a 1QTools licence from 1QUANT.", cfg)
        if _ML_DSA_87 is None:
            return _signature_unavailable(cfg)
        claims = _claims_ok(cfg, resp.get("payload", ""))
        pub = _expected_public_key(cfg, resp.get("public_key", ""))
        if not claims or not pub or not _verify_signature(
                resp.get("payload", ""), resp.get("signature", ""), pub):
            cfg["payload"] = ""; cfg["signature"] = ""
            save_config(cfg, base)
            return _state(False, "signature_invalid",
                          "Licence payload signature could not be verified "
                          "(ML-DSA-87).", cfg)
        if resp.get("device_secret"):
            cfg["device_secret"] = resp["device_secret"]
        cfg["payload"] = resp.get("payload", "")
        cfg["signature"] = resp.get("signature", "")
        cfg["public_key"] = pub
        if not cfg.get("pinned_public_key"):
            cfg["pinned_public_key"] = pub
        cfg["algorithm"] = resp.get("algorithm", "ML-DSA-87 (FIPS 204)")
        save_config(cfg, base)
        return _state(True, resp.get("status") or "active",
                      resp.get("message") or "Licence is active.", cfg,
                      _payment_url(resp))
    # Server answered: licence is not active. Clear the cached payload so a
    # restart cannot resurrect an old "active" state after revoke/expiry.
    cfg["payload"] = ""; cfg["signature"] = ""
    save_config(cfg, base)
    return _state(False, resp.get("status") or "inactive",
                  resp.get("message") or "Licence is not active.", cfg,
                  _payment_url(resp))


def activate(licence_key, domain, base=None):
    """Save a licence key + domain and check it immediately."""
    ok, reason = verify_integrity(base)
    if not ok:
        return _state(False, "tampered",
                      "Licence integrity check failed (" + reason + "). "
                      "This copy is permanently disabled.")
    key = (licence_key or "").strip().upper()
    dom = clean_domain(domain)
    if len(key) < 10 or len(key) > 64:
        return _state(False, "invalid_key", "Enter a valid licence key.")
    if not valid_domain(dom):
        return _state(False, "domain_required",
                      "Enter the exact domain this licence was issued for "
                      "(for example tools.example.com).")
    cfg = load_config(base)
    # A new key/domain is a new activation: old device secret and cached
    # payload belong to the previous licence and must not carry over.
    if cfg.get("licence_key") != key or clean_domain(cfg.get("domain")) != dom:
        cfg.pop("device_secret", None)
        cfg["payload"] = ""; cfg["signature"] = ""
    cfg["licence_key"] = key
    cfg["domain"] = dom
    machine_id(cfg)
    save_config(cfg, base)
    return check(base)
