"""Synthetic temporal memory reference store.

Teaching implementation only. In-memory, no private data.
Originals preserved, corrections supersede, disputed stays visible,
current query serves active records only.
"""
import hashlib, time, uuid


class TemporalStore:
    def __init__(self):
        self.records = {}

    def add(self, text, source="synthetic", confidence=1.0, valid_from=None):
        rid = str(uuid.uuid4())
        rec = {"id": rid, "text": text, "source": source,
               "confidence": confidence, "state": "active",
               "recorded_at": time.time(), "valid_from": valid_from,
               "valid_to": None, "supersedes": None, "superseded_by": None,
               "sha256": hashlib.sha256(text.encode()).hexdigest()}
        self.records[rid] = rec
        return rec

    def supersede(self, old_id, new_text, source="synthetic"):
        old = self.records[old_id]
        new = self.add(new_text, source=source)
        old["state"] = "superseded"
        old["valid_to"] = time.time()
        old["superseded_by"] = new["id"]
        new["supersedes"] = old_id
        return new

    def dispute(self, rid):
        self.records[rid]["state"] = "disputed"
        return self.records[rid]

    def current(self):
        return [r for r in self.records.values() if r["state"] == "active"]

    def search_current(self, query):
        q = query.lower()
        return [r for r in self.current() if q in r["text"].lower()]
