"""Mobile PWA pairing, clean-room reference.

Short-lived pairing codes, hashed at rest, rate limited, revocable.
No long-lived token storage in PWA mock. Owner approves pairing.
Loopback/LAN exposure is explicit owner choice, never default public.
"""
import hashlib, secrets, time

class Pairing:
    def __init__(self, ttl_seconds=300, max_attempts=5):
        self.ttl = ttl_seconds; self.max_attempts = max_attempts
        self._code_hash = None; self._expires = 0; self._attempts = 0
        self.paired = False; self.audit = []

    def _hash(self, code): return hashlib.sha256(code.encode()).hexdigest()

    def issue_code(self):
        code = f"{secrets.randbelow(1000000):06d}"
        self._code_hash = self._hash(code)
        self._expires = time.time() + self.ttl
        self._attempts = 0
        self.audit.append({"event": "code_issued", "at": time.time()})
        return code

    def redeem(self, code, owner_approved=False):
        if not owner_approved:
            return {"ok": False, "error": "owner_approval_required"}
        if time.time() > self._expires:
            return {"ok": False, "error": "expired"}
        if self._attempts >= self.max_attempts:
            return {"ok": False, "error": "rate_limited"}
        self._attempts += 1
        if self._code_hash and secrets.compare_digest(self._hash(code), self._code_hash):
            self.paired = True; self._code_hash = None
            self.audit.append({"event": "paired", "at": time.time()})
            return {"ok": True, "paired": True}
        return {"ok": False, "error": "invalid_code"}

    def revoke(self):
        self.paired = False; self._code_hash = None
        self.audit.append({"event": "revoked", "at": time.time()})
        return {"ok": True, "paired": False}
