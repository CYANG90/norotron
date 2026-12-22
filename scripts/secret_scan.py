"""Scan for secret/personal patterns. Prints counts only, never values."""
import pathlib,re,sys
root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else ".")
pats={"api_key":r"(?i)(api[_-]?key|secret|password|bearer)\s*[:=]\s*[^\s{{]{8,}",
"aws":r"AKIA[0-9A-Z]{16}","private_key":r"BEGIN (RSA |EC )?PRIVATE KEY",
"email":r"[A-Za-z0-9._%+-]+@(?!example\.com)[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
"ipv4":r"\b(?!127\.0\.0\.1\b)(?:\d{1,3}\.){3}\d{1,3}\b"}
hits=0
for p in root.rglob("*"):
    if p.is_file() and p.suffix.lower() in {".md",".py",".js",".json",".html",".css",".txt",".ps1",".webmanifest"} and p.name!="secret_scan.py":
        t=p.read_text(errors="ignore")
        for name,pat in pats.items():
            n=len(re.findall(pat,t))
            if n: print(p.relative_to(root),name,n); hits+=n
print("total_hits",hits); sys.exit(1 if hits else 0)
