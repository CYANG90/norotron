# Install (Windows, generic)

1. Install a local model host from its official release page only.
   Verify SHA-256 against the publisher's checksum before running.
2. Download official base-model weights from the model publisher.
   Verify hash; keep weights outside this repo (see .gitignore).
3. Copy `config/*.example.json` to local config; fill placeholders locally.
   Never commit filled config.
4. `python scripts\verify.py` — checks Python, folders, config placeholders.
5. Start hands server on 127.0.0.1 only; confirm port, then stop and verify
   the port is closed when done.
6. Serve `mobile-pwa/` from localhost or your own HTTPS host for install;
   pair with a short-lived code. Never paste a bridge token into the phone.

Hardware note: size the model to your GPU VRAM/RAM; smaller quantized models
trade quality for speed. Measure tokens/sec and heat on your own machine.
