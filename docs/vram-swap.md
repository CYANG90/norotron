# VRAM swap: one GPU, two tenants

A local model host and an image/video renderer (ComfyUI) cannot both
hold a 16 GB card. Loading both does not fail fast — it grinds, at
100% GPU, for tens of minutes. `src/vram-swap/vram_swap.py` swaps
tenants in a verified order instead:

```text
unload LLM -> verify VRAM free -> submit render -> wait
           -> free ComfyUI -> reload LLM -> verify loaded
```

Measured on the reference machine: the same animation took 37m33s
with both tenants resident and 2m20s after a clean swap.

## Rules

- **Fail closed.** Unload must be confirmed twice: the host's
  `/health` reports `loaded: false`, and free VRAM clears the
  threshold. If either check fails, the render is never submitted.
  An auth failure on unload is fatal, not a warning.
- **Restore always.** ComfyUI is freed and the model host reloaded
  even when the render errors. Reload is polled until `/health`
  reports `loaded: true`; a restore failure is reported alongside,
  never instead of, the render error.
- **Loopback only.** Non-loopback service URLs are refused before
  any request is sent.
- **Secrets stay out of files you ship.** The host API key comes from
  `STRATA_API_KEY` (rename with `--api-key-env`), or is read in memory
  from the host's own run-config JSON (`--strata-config`). It is never
  printed, logged, or copied into this repo.
- **Dynamic host port.** The model host is discovered by probing a
  small loopback range for a `/health` payload naming the service.
  Pin it with `--strata-url` to skip discovery.

## Verified host contract (Strata-style)

- `GET /health` — public; reports `service`, `loaded`, `model`.
- `POST /unload`, `POST /load` — empty JSON body, Bearer API key.
- ComfyUI: `POST /prompt`, `GET /history/<id>`, `POST /free` with
  `{"unload_models": true, "free_memory": true}`.

## Usage

```bash
# set STRATA_API_KEY from your OS vault; never a file in the repo
python3 src/vram-swap/vram_swap.py workflow_api.json --dry-run   # state only
python3 src/vram-swap/vram_swap.py workflow_api.json             # swap, render, restore
python3 src/vram-swap/vram_swap.py workflow_api.json --no-reload # leave host unloaded
```

The agent-facing pattern is one button: the agent queues the job,
the swap helper unloads the agent's own model, renders, opens the
result, and reloads the agent. The agent cannot chat mid-render —
that is the honest cost of one GPU — so the prompt must be complete
before the swap starts.
