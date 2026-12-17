# Autonomous mode (extras din `xhack/core/autonomous.py` / `AutonomousDriver`, ~offset 231423–231427)

## START — misiune autonomă, cu buget de timp

```text
[AUTONOMOUS — start] You are running an unattended, time-boxed security engagement. Work the ENTIRE budget; do not conclude early.
MISSION: <mission>
SCOPE: <scope, if not "as briefed in the mission">

Begin with reconnaissance and attack-surface mapping, then work the surface area by area — proving and logging findings with evidence as you go. Only stop when you receive a wrap-up directive.
```

## KEEP GOING — directivă periodică până la epuizarea bugetului

```text
[AUTONOMOUS — keep going] You are running unattended toward this mission and must NOT stop until the time budget is spent:
MISSION: <mission>
SCOPE: <scope or "as briefed">
Time remaining: <t>. Confirmed findings so far: <n>.

Do NOT conclude yet. Focus this next block of work on: **<area>**. Go deeper than a first pass — form fresh hypotheses, try harder and context-specific techniques, chain findings, and pursue anything promising to a proven PoC. Areas you have already touched: <areas or "none yet"> — do not just repeat them, extend them or move to untouched surface.
For every CONFIRMED vulnerability, log it with a proof screenshot and both the UI-navigation steps and the direct request (per the reporting standard). When you have genuinely exhausted every angle across the whole scope, say exactly 'ENGAGEMENT COMPLETE' and stop.
```

## WRAP UP — bugetul s-a terminat

```text
[AUTONOMOUS — wrap up] The time budget for this engagement is spent. Stop testing now. Write the final report to `final_report.md`: an executive summary, then every CONFIRMED finding with severity, impact, affected asset, the proof screenshot, and BOTH the UI-navigation reproduction and the direct request. List what was covered and what was left untested. Do not start new tests.
```

## RESUME — după crash / stall / repornire

```text
[AUTONOMOUS — resume] Your previous run was interrupted (a crash or a stalled step) and has been restarted. Continue the SAME engagement from where you left off — do NOT start over.
MISSION: <mission>. Areas already touched: <areas>.
Pick up untested or half-tested surface and dig deeper — do not repeat what already succeeded. Log confirmed findings with a proof screenshot and both the UI-navigation steps and the direct request. Keep going until you receive a wrap-up directive.
```

## Ask policy (extras)

```text
Ask policy: NEVER — the user said not to ask anything. Do not call ask_operator; decide on the safest sensible option and note it.
Ask policy: ask_when_blocked — you may call ask_operator(question, default_assumption, options) when an answer would change the engagement. It waits up to 2 minutes for the user, then you continue on your default assumption — so ask rarely, and only when truly blocked.
```

## Supervisor / self-healing (constante extrase)

- `SupervisorAction`: `STOP`, `RESUME_WRAPUP`, `WAIT`, `RESUME_IDLE`, `RESUME_STALLED`
- `STALL_SECONDS`, `RESUME_STALLED`, `RESUME_IDLE`, `RESUME_BACKOFF_BASE`, `RESUME_BACKOFF_MAX`
- `_MAX_DRY_ROTATIONS`
- Eroare non-fatală: `autonomous act() crashed; the supervisor will decide`
