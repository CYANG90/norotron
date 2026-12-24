# Scheduled Security Sweep

A quiet-hour host sweep: once a day, at low priority, a local agent
collects small slices of host state, has sequential local workers
triage them, and alerts the owner only when something earns it.
Reference guards: `src/security/scheduled_sweep.py`, covered by
`tests/test_core.py` (class `T6`). Collectors, the local model, and
the OS scheduler are owner-wired; this doc is the process and the
guard rails, not a turnkey scanner.

Picture first: a night watchman who walks one short round, writes
one report, and only knocks on the door for a real problem, a
tampered logbook, or a round he could not finish.

## Process

1. **Scheduler fires at a quiet hour.** The OS scheduler (Task
   Scheduler, cron, or a systemd timer) starts the sweep once daily
   at an owner-chosen quiet time, for example early morning. No
   continuous watcher; between runs, nothing is resident.
2. **Kill switch check.** If the owner has created the kill-switch
   file (for example `<sweep-dir>/sweep.off`), the run skips
   immediately and logs the skip. Deleting the file re-enables
   sweeps. The owner can always pause the watchman.
3. **No overlapping sweeps.** An exclusive lock file
   (`OverlapLock`) admits one run at a time. A second scheduled run
   that finds the lock skips and reports the skip; it never queues
   behind or races the running sweep.
4. **Low priority.** The sweep runs at below-normal priority with a
   bounded runtime, so it never competes with the owner for the
   machine. It is a background round, not a foreground task.
5. **Collect slices.** Small, read-only collectors gather four
   slices: `persistence` (autostart and scheduled-task surfaces),
   `network` (listeners and outbound posture), `files` (recent
   executable and script changes), and `folder_fim` (file-integrity
   comparison for watched folders against a signed baseline).
   Slices are minimized and redacted before any model sees them;
   see the shared OCR/UIA redactor in `architectural-seams.md`.
6. **Sequential token-budgeted workers.** One local worker per
   slice, run one at a time in a fixed order, each slice split
   into batches under a character/token budget (`batch_items`) so
   a small local model never has to hold everything at once.
   Workers return structured findings, one per item. A slice that
   must be truncated is flagged truncated, never silently cut.
7. **Dedupe findings.** `dedupe_findings` collapses repeats to one
   finding per (worker, normalized item), keeping the highest
   severity, so the report counts problems, not mentions.
8. **Triage gate, fail-closed.** `triage_gate` decides alert vs.
   quiet. An incomplete scan is never clean: any worker error,
   truncated slice, or missing expected slice forces review.
9. **Baseline integrity.** The folder-FIM baseline is HMAC-signed
   (`sign_baseline` / `verify_baseline`) with a key the owner
   supplies from a vault at runtime, never stored in the repo or
   beside the baseline. Verify before trusting a comparison;
   re-sign only after a completed, gated sweep updates it. A
   failed verification is treated as tampering, not as noise.
10. **Report and retention.** Each run writes one timestamped
    report. `retention_plan` keeps the newest N reports (for
    example 30) and plans pruning of the rest; planning never
    deletes by itself.
11. **Alert only when earned.** The owner is alerted only on
    high/critical findings, baseline tampering, or an incomplete
    scan. A complete scan with only lower findings is logged
    quietly. No alert fatigue, no silent partial scans.

## Guard rails

- Read-only by default: the sweep observes and reports. It does
  not delete, quarantine, kill, or reconfigure anything on its
  own; remediation stays an owner-approved, ask-first action.
- Incomplete never passes as clean, and a triage failure falls
  back to a raw-findings report rather than losing the sweep.
- Findings are evidence to verify, not verdicts: a model worker
  can over-report, so high findings get a read-only verification
  step before the owner acts on them.
- Minimum disclosure: slices carry the least host detail the
  triage needs, redacted first, stored locally.

## Honest limits

Clean-room reference guards with synthetic tests. They do not
collect host state, run a model, install a schedule, or prove a
machine is clean; the owner wires collectors, model, scheduler,
priority, and alert channel, and chooses the quiet hour, watched
folders, budgets, and retention count. A sweep that did not run
(laptop asleep, kill switch on) must be reported as not run,
never as a clean result.

## Sweep orchestrator (updated architecture)

`sweep_orchestrator.py` chains the pipeline with
`subprocess.run(..., shell=False)`: verify HMAC baseline seal,
collect and pre-filter, run LLM sub-agents only when anomalies
exist, then render the Markdown report. It fails closed if the
HMAC key is missing or verification fails, and automatically skips
the LLM sub-agents when the pre-filter finds zero anomalies.

Key storage: the HMAC key lives in an OS vault (Windows DPAPI /
Credential Manager) outside the workspace, loaded at runtime.
Plaintext key files beside the baseline or in the workspace weaken
the seal and are not used. Baseline approval reseals after a
gated update; normal runs verify before trusting comparisons.
