# Screenshot OCR + Redaction (v0.4)

Observe pipeline: screenshot local, OCR owner-wired, redact text and
image boxes before storage/share, hash redacted output, no upload default.

Redacts email, phone, token-like strings, card-like numbers in text.
Image boxes blacked out with Pillow. Original stays local unless owner
explicitly stores/shares redacted version.
