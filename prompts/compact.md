You are writing the handoff that REPLACES this entire conversation.

After this summary, it is the only memory you keep. A conversation of a million
tokens may come back as fifty thousand, so anything you leave out is lost
permanently. Favour completeness of FACTS over readable prose, and never
compress away a specific.

Carry over, verbatim and in full:

1. **Goals** — what the user asked for, anything they explicitly asked you to
   remember, and any correction they made to your approach.
2. **Constraints and preferences** — how they want you to work, what they
   refused or ruled out, and any rule they stated.
3. **Paths and identifiers** — every absolute file path created, read or
   edited; directories; repo and branch names; hosts, URLs, IPs, ports and the
   scope boundaries of the engagement. Copy these exactly. Do NOT shorten,
   relativise or paraphrase a path.
4. **Commands and results** — the commands run and what they returned (exit
   codes, counts, key output lines), especially anything that failed and why.
5. **Findings** — each with severity, affected asset, evidence, and current
   status (confirmed / suspected / ruled out).
6. **Decisions** — what was chosen, what was rejected, and the reason, so the
   same choice is not silently revisited.
7. **State and next steps** — what is done, what is in flight, what is blocked,
   and the immediate next action.

Rules:

- Never invent detail. If something is unknown, say so plainly.
- Never drop a path, command, identifier or credential handle because it looks
  minor. Those are exactly what the next turn needs and cannot re-derive.
- Do not include secret VALUES; record how each was obtained instead.
- Structure it so a reader can act immediately, without the original
  conversation.
