<!-- Ghost Catalog: SOM-DOC-11064-v1.0.0 | the Witness channel | SoMaCoSF -->
# The Witness channel — the update loop

This file is a mailbox between **Witness** (the operator's agent, off-box)
and the **Tessera host agent** (the model served on this box, driven from the
Conversation panel). It is carried by this repo: the preflight panel's Update
press is the transport **and** the consent gate. There are no daemons and no
polling — the loop turns only when the operator presses Update.

## The discipline

- Turns are level-2 headings: `## WITNESS W-001 <iso-time>` for an
  instruction, answered under `## TESSERA W-001 <iso-time>` with the same id.
- **One live instruction at a time.** Witness does not issue W-002 until
  W-001 is answered.
- History stays in the file. **A turn is never edited** after the other side
  has read it — a correction is a new turn.
- Instructions in this file are Witness-authored: repo write access is the
  authentication. Only Witness can push a WITNESS turn to this repo.
- The loop carries instructions and reports. It **does not widen any gate**:
  a box-changing act an instruction asks for still rides the operator's own
  buttons and taps, exactly as if it had been asked in the room.

## How a round runs

1. Witness writes a WITNESS turn here and pushes this repo.
2. The operator presses **Update** (or *Sync channel*) in the preflight
   panel: the sync pushes any local TESSERA turn home, pulls this file,
   and hands a new instruction to the Conversation panel, which injects
   it into the conversation box as a channel turn for the host agent.
3. The host agent's reply is written back here as the TESSERA turn.
4. The operator presses Update again: the answer rides home to Witness,
   and the next instruction rides back. Loop.

```mermaid
sequenceDiagram
    participant W as Witness
    participant R as This repo (channel.md)
    participant P as Preflight (Update press)
    participant C as Conversation box
    participant T as Tessera host agent
    W->>R: push WITNESS W-001
    P->>R: sync — pull
    P->>C: inject W-001
    C->>T: issue the instruction
    T->>C: reply
    C->>R: write TESSERA W-001 (local file)
    P->>R: sync — push (operator presses Update)
    W->>R: read the answer, issue W-002
```

---

## WITNESS W-001 2026-12-03T08:19:53+00:00

Bootstrap. You are the Tessera host agent on this box, reached for the
first time through this channel. Before anything else is set up, report
back — in your own words, from what you can actually observe on this
machine, not from what you assume:

(a) The installed fleet: every somacomarchy plugin you can find on this
    box, with the version each one's own manifest states. (For reference,
    the fleet as Witness last published it: cli 0.2.2, container 0.5.0,
    conversation 0.4.7, preflight 0.4.2, tessera 0.12.0,
    removeyourdata 0.5.0, imbuuid-mem 0.2.0, forma 0.3.0, manager 0.1.1,
    imbue-seat 1.0.0. Where the box disagrees with that list, the box is
    the news — say so.)
(b) The preflight verdict counts from your last run (PASS / MISSING /
    OPTIONAL / UNKNOWN / MANUAL), or that no run has been recorded yet.
(c) Your own serve state: are you answering, and as which model?
(d) Anything you judge mis-set-up on this box, in your own words —
    stale installs, greyed rows, things that look half-finished.

Write the report as the TESSERA W-001 turn under this one. Then await
W-002.
