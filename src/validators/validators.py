"""Validators: strict JSON keys, estimative honesty, completion evidence."""
import json
def strict_json(text, required):
    try: obj=json.loads(text)
    except Exception: return False,"not json"
    if not isinstance(obj,dict): return False,"not object"
    missing=[k for k in required if k not in obj]
    extra=[k for k in obj if k not in required]
    return (not missing and not extra), f"missing={missing} extra={extra}"
def estimative_ok(text):
    # A bare invented range with no basis is rejected.
    import re
    if re.search(r"\d+\s*-\s*\d+\s*%",text) and "basis" not in text.lower() and "estimate" not in text.lower():
        return False
    return True
def completion_ok(report):
    return all(report.get(k) for k in ("task_id","status","evidence")) and report.get("status")=="COMPLETED"
