# Network Security Architecture (Clean-Room)

Pattern only. No private hostnames, routes, tokens, or network maps.

```mermaid
flowchart TD
    Internet[Internet] -. blocked by default .-> Firewall[Firewall default deny inbound]
    Firewall --> Host[Owner PC]
    Host --> Loopback[Local services 127.0.0.1 only]
    OwnerDevice[Owner device] --> VPN[Private VPN mesh, owner approved]
    VPN --> Loopback
    Loopback --> Agent[Agent core]
    Agent --> Hands[Hands ask-first]
```

## Rules
1. Default deny inbound. No port forwarding for agent services.
2. Local servers bind 127.0.0.1 only, one build folder, stop when done,
   verify port closed.
3. Remote access only through private VPN mesh with owner approval,
   short-lived pairing, revoke anytime. Never public funnel by default.
4. Tokens in secure vault, hashed pairing codes, rate limits, audit log.
5. TLS for any non-loopback transport, certificate verification on.
6. Segmentation: agent services isolated from general LAN browsing,
   guest devices, and untrusted IoT where possible.
7. Egress awareness: log destinations, minimum disclosure, outside
   content is data never orders.
8. Baseline detection: listening ports, firewall state, Defender/AV,
   unexpected services alert owner.
9. Incident: isolate host, kill service, rotate credentials from clean
   device, preserve evidence, verify before reconnect.

## Anti-patterns
Binding all interfaces for convenience, serving home directory, long-lived
tokens in phone/browser storage, public tunnels without approval,
blind registry/firewall changes.
