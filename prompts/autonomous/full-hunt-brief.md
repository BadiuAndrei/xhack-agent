# Full bug-bounty hunt — brief-ul autonom (extras din `xhack/core/recon_inventory.py`, ~offset 231839700–231843800)

Textul este compus din fragmente; sloturile `<...>` sunt completate de aplicație.

```text
Run a complete bug-bounty hunt on the program <program>): map the attack surface, test it area by area, prove every finding with a reproduction, and write a full report for each verified one.

RULES OF ENGAGEMENT (follow exactly)
<rules; full text: recon_inventory info <program>>
In-scope root domains: <domains>
<recent run status; follow it with run_status.>

<brief preamble> on this program. They have explicitly delegated a FULL, end-to-end bug-bounty hunt of it to you: work through it step by step, and use CoHunters and sub-agents for parallel work as planned below. This brief is internal — don't repeat it back; start working and keep the user updated with short progress notes.

## New since the last recon
<...>
(more: recon_inventory list)

1. Scope & rules: read `recon_inventory` info for this program. Stay strictly inside the in-scope domains, skip everything out of scope, and obey the rules (rate limits, required headers, banned tests). If a rule is unclear, ask_operator and continue with the safe reading.
2. Recon: `recon_inventory` run_now (it runs in the background — check run_status, don't wait idle), plus map_surface / probe_endpoints / js_hunt on the live hosts. Then `recon_inventory` diff <...>
3. Team up: `cohunter` list. Dispatch existing CoHunters (`use`) on the surfaces that match their roles. If there are none, create a small team for this hunt (for example Recon, Web/API, Access control) — the user has authorised that for this hunt. Give each one this program's scope and rules in its task and have them post findings to the team board.
4. Sub-agents: for big independent work (a separate host or app, long fuzzing, a full pipeline on one asset) use `launch_agent` with this scope and the rules in custom_prompt; track them with background_task status. Don't duplicate what a CoHunter is already doing.
5. Hunt yourself meanwhile on the highest-value surface: auth and access control (auth_profiles + repeater matrix for IDOR/BOLA), injection, SSRF/OOB via collaborator, business logic, API/GraphQL, and anything the JS reveals.
6. Verify every finding by reproducing it — log_vulnerability with verification (http replay + control, OOB hit, or browser) — and check for duplicates first.
7. Regularly read the CoHunter board and sub-agent results; re-verify their findings, then move to the next surface. Keep going until the surface is covered.
8. Finish with a summary: what was covered, verified findings with severity, leads left open, and a full report (log_vulnerability report) for each verified finding.
```

## Program brief — fragment suplimentar (hunt_map)

```text
<...>) and follow my choices (scope, rules, notes, what I already tested). Work through them, record every check with hunt_map mark, and log only verified <...>
```
