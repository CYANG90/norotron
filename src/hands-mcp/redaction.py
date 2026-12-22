"""Screenshot OCR redaction, clean-room.

Text redaction always available. Image box redaction uses Pillow when
installed. OCR engine is owner-wired interface, no upload by default.
Redact before storage or sharing.
"""
import hashlib, re

PATTERNS = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("phone", re.compile(r"\b\d{3}[-. ]\d{3}[-. ]\d{4}\b")),
    ("token", re.compile(r"\b(?:sk|ghp|github_pat|xox[baprs])[-_][A-Za-z0-9_-]{8,}\b")),
    ("card", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
]

def redact_text(text):
    hits = []
    out = text
    for name, pat in PATTERNS:
        out, n = pat.subn(f"[REDACTED:{name}]", out)
        if n: hits.append({"type": name, "count": n})
    return out, hits

def redact_boxes(image_bytes, boxes):
    """Black out boxes [(x0,y0,x1,y1)] in PNG/JPEG bytes, return PNG bytes."""
    from PIL import Image, ImageDraw
    import io
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    draw = ImageDraw.Draw(img)
    for box in boxes:
        draw.rectangle(box, fill=(0, 0, 0))
    buf = io.BytesIO(); img.save(buf, format="PNG")
    return buf.getvalue()

def observe_redacted(ocr_text, image_bytes=None, boxes=None):
    text, hits = redact_text(ocr_text or "")
    result = {"text": text, "hits": hits, "stored": False, "uploaded": False}
    if image_bytes is not None:
        redacted = redact_boxes(image_bytes, boxes or [])
        result["image_sha256"] = hashlib.sha256(redacted).hexdigest()
        result["image_bytes"] = len(redacted)
    return result
