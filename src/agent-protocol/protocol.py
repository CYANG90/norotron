"""Agent protocol: negotiate, dedupe, integrity, compression threshold."""
import hashlib, gzip, json, uuid
SCHEMA="norotron-link/1"
def negotiate(peer): return {"schema":SCHEMA,"format":"json"} if SCHEMA in peer.get("schemas",[]) else {"error":"E_SCHEMA"}
def envelope(payload, msg_id=None):
    body=json.dumps(payload,sort_keys=True).encode()
    return {"id":msg_id or str(uuid.uuid4()),"schema":SCHEMA,
            "sha256":hashlib.sha256(body).hexdigest(),
            "gzip":len(body)>=1024 and len(gzip.compress(body))<len(body),
            "payload":payload}
class Deduper:
    def __init__(self): self.seen=set()
    def accept(self,msg):
        if msg["id"] in self.seen: return "E_DUPLICATE"
        body=json.dumps(msg["payload"],sort_keys=True).encode()
        if hashlib.sha256(body).hexdigest()!=msg["sha256"]: return "E_INTEGRITY"
        self.seen.add(msg["id"]); return "OK"
RETRYABLE={"E_TIMEOUT","E_TEMPORARY"}
def should_retry(code,attempt): return code in RETRYABLE and attempt<2
