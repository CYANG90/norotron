# Security

- Local-first: model, memory, and hands run on the owner's machine.
- Loopback only: every local server binds 127.0.0.1, serves one folder,
  stops when done, port verified closed. LAN/public exposure needs explicit
  owner approval naming bind, folder, port, and reach.
- Secrets never in repo, chat, logs, or PWA storage. Use OS credential store /
  Secure Vault flows. Pairing uses short-lived codes, not pasted tokens.
- Ask-first by default; auto mode only inside an owner-named scope.
  No login/send/delete/spend/registry/account actions in drills.
- Evidence before classification; quarantine over delete; never weaken
  endpoint protection; official-source downloads with SHA-256 verification.
- Report vulnerabilities privately to the owner; do not include secrets.
