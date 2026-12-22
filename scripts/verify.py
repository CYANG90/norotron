import pathlib,sys
root=pathlib.Path(__file__).resolve().parent.parent
need=["README.md","SECURITY.md","docs/architecture.md","mobile-pwa/index.html","mobile-pwa/manifest.webmanifest"]
missing=[n for n in need if not (root/n).exists()]
print("missing:",missing or "none"); sys.exit(1 if missing else 0)
