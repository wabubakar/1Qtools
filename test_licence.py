#!/usr/bin/env python3
"""Licence ML-DSA-87 verification tests (run: python3 test_licence.py).

Needs dilithium-py (requirements.txt). Proves: a correctly signed payload
verifies; a tampered payload, a payload signed by a different key, and a
forged cached payload are all rejected. No network, no real licence key.
"""
import json, pathlib, sys, tempfile, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import licence
from dilithium_py.ml_dsa import ML_DSA_87

now = int(time.time())
claims = {"software": "1QTools", "bound_domain": "tools.example.com",
          "machine_id": "test-machine-1", "status": "active",
          "bundle_status": "active", "issued_at": now - 60,
          "expires_at": now + 86400, "grace_until": now + 86400}
payload = json.dumps(claims, separators=(",", ":"), sort_keys=True)

pk, sk = ML_DSA_87.keygen()
sig = ML_DSA_87.sign(sk, payload.encode()).hex()
pk_hex = pk.hex()

# 1. Valid signature verifies.
assert licence._verify_signature(payload, sig, pk_hex), "valid signature rejected"
print("PASS valid ML-DSA-87 signature verifies")

# 2. Tampered payload (extended expiry) is rejected.
forged_claims = dict(claims, expires_at=now + 86400 * 3650,
                     grace_until=now + 86400 * 3650)
forged = json.dumps(forged_claims, separators=(",", ":"), sort_keys=True)
assert not licence._verify_signature(forged, sig, pk_hex), "tampered payload accepted"
print("PASS tampered payload rejected")

# 3. Payload signed by an attacker's own key does not match the pinned key.
apk, ask = ML_DSA_87.keygen()
asig = ML_DSA_87.sign(ask, forged.encode()).hex()
cfg = {"pinned_public_key": pk_hex, "public_key": apk.hex()}
assert licence._expected_public_key(cfg, apk.hex()) is None, "attacker key accepted"
assert licence._verify_signature(forged, asig, apk.hex())  # sig itself is real...
print("PASS attacker-key payload rejected by pinned-key check")

# 4. Garbage / truncated signature and key are rejected.
assert not licence._verify_signature(payload, "abcd", pk_hex)
assert not licence._verify_signature(payload, sig, "abcd")
assert not licence._verify_signature(payload, "", pk_hex)
print("PASS malformed signature/key rejected")

# 5. Offline path: forged cached payload in licence.json is rejected,
#    genuine cached payload is accepted (licence server unreachable).
with tempfile.TemporaryDirectory() as td:
    base = pathlib.Path(td)
    # integrity chain checks core files next to licence.py, not td; stub it
    licence.verify_integrity = lambda base=None: (True, "")
    real_url = licence.CHECK_URL
    licence.CHECK_URL = "https://127.0.0.1:9/api/v1/licence/check"  # unreachable
    try:
        cfg = {"licence_key": "TEST-TEST-TEST-TEST", "domain": "tools.example.com",
               "machine_id": "test-machine-1", "payload": forged,
               "signature": asig, "public_key": apk.hex(),
               "pinned_public_key": pk_hex}
        licence.save_config(cfg, base)
        st = licence.check(base, timeout=2)
        assert not st["valid"], f"forged cached payload accepted offline: {st}"
        print("PASS forged cached payload rejected offline:", st["status"])

        cfg.update(payload=payload, signature=sig, public_key=pk_hex)
        licence.save_config(cfg, base)
        st = licence.check(base, timeout=2)
        assert st["valid"] and st["status"] == "active_offline", st
        print("PASS genuine cached payload accepted offline:", st["status"])
    finally:
        licence.CHECK_URL = real_url

print("ALL LICENCE TESTS PASSED")
