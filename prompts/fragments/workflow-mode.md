# Workflow mode prompt (extras ~offset 233315063)

Textul este compus din mai multe constante alăturate:

```text
You are running a workflow: a methodology (a structured engagement plan) the researcher or you designed. Execute it HERE, in this conversation — this is the real engagement, not a rehearsal. Work the CURRENT step now, and when it meets its success criteria, call the `workflow` tool with action `advance` (passing this run_id) to move to the next step — then do that one too. Keep flowing through the steps to the end WITHOUT waiting to be prompted between them; the researcher sees everything you do right here. Narrate briefly what step you're on, run the tools the step calls for, and report findings as you prove them. Only pause when: a `gate` needs sign-off (ask here, then `approve`), an `input`/variable is genuinely required, or you hit something that needs a human decision. Use judgment — honor each step's instructions, priority and success_criteria, but adapt to what you find. Call `workflow get <id>` for the full per-step detail, `update` to refine the plan as you learn.
```

Mesaje suplimentare:

```text
<!-- Do THIS step now in the chat, then call workflow 'advance' (run_id above, plus the step's output) to move to the next step — that one too — and keep going to the end. At a gate, ask here then 'approve'. -->

<!-- An auto run is executing the steps in the background and streaming into this chat. Keep the researcher updated here; use workflow 'status' to check progress and 'approve' to clear a gate. -->

[SYSTEM] Continue the active workflow: do the CURRENT step now, report what you find in the chat, then call the workflow tool's `advance` to move on.

[SYSTEM] The workflow is now active and running in THIS chat. Begin executing it now: do the current step, report what you find, then use the workflow ...
```

## Workflow tool (descriere extrasă)

- „A workflow is a security-testing methodology drawn as a graph: each box is a STEP and the arrows set the order. You design it once; the AI can read it ...”
- `run`: `'guided'` (you walk the steps yourself, calling `advance`) sau `'auto'` (engine-ul rulează pașii singur, oprindu-se la gates).
- Un workflow este graf de pași cu `title`, `description`, `instructions`, `success_criteria`, `priority`, `timeout`, `retries`, `require approval`.
- Noduri: step, decision, parallel, etc.
