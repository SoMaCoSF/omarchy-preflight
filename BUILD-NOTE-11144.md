<!--
  Ghost Catalog: SOM-DOC-11144-v1.0.0
  Package: somacomarchy.preflight 0.5.0 — the pathing suite + boot standing
  Authority: founder directive 2026-12-07 (pathing in the bring-up harness) + founder steering 2026-12-07 (the suite is also the machine's boot standing)
  Registry: SoMaCoSF/omarchy-preflight (public)
-->

# BUILD NOTE — SOM-DOC-11144 — Preflight 0.5.0: the pathing suite + boot standing

## TOP HEADER

- **STAMP:** SOM-DOC-11144 (pre-assigned by Prime, ledgered before dispatch).
- **BUILDER:** WIT (this note's author), on the VM tree
  `~/workspace/omarchy-plugin/preflight-panel`. Exact build commands:
  - tests: `python3 -m unittest discover -s tests` (repo root)
  - publish: `git push origin main` (repo `SoMaCoSF/omarchy-preflight`)
  - install on OMEN-02: tar of `git ls-files` → chunked SSH transfer →
    extract into `~/.config/omarchy/plugins/somacomarchy.preflight` →
    `sha256sum -c` against the locally generated list (44/44 OK)
  - unit install: `cp systemd/somacomarchy-preflight-boot.service
    ~/.config/systemd/user/ && systemctl --user daemon-reload &&
    systemctl --user enable somacomarchy-preflight-boot.service`
- **VALIDATOR:** anyone with the repo + box access. Exact validation commands:
  - VM: `python3 -m unittest discover -s tests` → **161 tests, OK** on final bytes (commit `df8f387`)
  - box, installed tree: same discover → 159 run; the only failures are the
    3 failures + 1 error proven pre-existing on the pristine 0.4.7 tree
    (`a70adc0dd7910ffc79a922923b44cc1baf890ab6`) in the same box environment
    (see Honest seams)
  - box, live suite: `~/.config/omarchy/plugins/somacomarchy.preflight/bin/preflight-pathing`
  - box, boot runner: `systemctl --user restart somacomarchy-preflight-boot.service`
    then `journalctl --user -u somacomarchy-preflight-boot.service`
- **THE MATH:** leg inventory = 7 legs, 8 graded lines (leg 2 splits into
  rex-server + windows-attach). Grade accounting for a run: counts sum over
  the 8 lines; overall = GREEN iff all 8 PASS; BOX-GREEN iff every non-PASS
  line is CLIENT-ONLY; otherwise NOT GREEN with the non-passing legs named.
  Preflight row mapping: PASS→PASS, FAIL→FAIL, CLIENT-ONLY→CLIENT-ONLY,
  UNAVAILABLE→UNKNOWN (the harness rule: a surface that cannot run grades
  UNKNOWN with its reason, never a pass). Run exit: 1 iff MISSING>0 or
  FAIL>0. Settle bounds: budget 240s, poll 5s (env `PREFLIGHT_BOOT_SETTLE` /
  `PREFLIGHT_BOOT_POLL`).

## What shipped

**The pathing suite** (`bin/pathinglib.py`, new): a first-class Preflight
check group — section 11 in `checks.json`, one generator item
(`pathing-suite`, probe kind `pathing`, gradeClass required), one row per
leg line. Two grade words join the harness vocabulary: **FAIL** (a surface
answered and the path did not hold; counts toward NOT READY and the run
exit) and **CLIENT-ONLY** (a leg the box cannot run by construction;
graded from its own receipt, never faked, never fails a run). The group is
the one deliberate exercise exception to the read-only rule, documented in
`docs/GRADING.md` (v0.5.0 plugin note): legs 5 and 7 create their own probe
Rex session, exercise it, destroy it, and verify the session count and the
panel window set return to baseline; the keepalive session is read, never
written.

**The legs** (each exercised from the box, live surfaces read through the
plugins' own verbs):

1. `tailnet` — OS `tailscale status --json` (BackendState Running, Self
   Online) + rex-probe `config.tailscale.state == running`.
2. `rex-server` — rex-probe server up, Tailscale leg running with HTTPS
   available, `witness-keepalive` session present.
3. `windows-attach` — **CLIENT-ONLY by construction**; receipt cites the
   founder-reported `rex -S omen-02 ls` on OMEN-01 (2026-12-07) listing
   witness-keepalive.
4. `doors` — loopback 200; `tailscale serve` mapping + HTTPS GET on the
   Self DNS name 200; LAN door 403 without the key, 200 with it. The key
   is fetched at run time via `web-ctl lan-url`; **it is never printed,
   stored, or carried in any receipt** (a unit test asserts the key string
   appears nowhere in the record or the formatted scorecard).
5. `model-lane` — tessera port file → `GET /v1/models` (model id +
   max_model_len cross-checked against `serve-launch.json` recipe /
   serveCtx) + a bounded `conversation-ask` round trip (done event,
   non-empty reply; graded on the round trip, not content).
6. `rex-model` — rex-act create-session `pathing-probe` → write the ask
   (absolute path) into its terminal block, output redirected to
   `/tmp/preflight-pathing-<nonce>.jsonl` → poll the **output file** for
   the done event → destroy the session → verify count restored.
7. `witness` — `mem-tail --kind standup`: latest standup present for both
   somacomarchy.rex and somacomarchy.tessera; rex `receipts.jsonl` tail
   (50 lines) all parse.
8. `summon` — the 11120 pattern via a Rex terminal: `omarchy-shell shell
   summon <panel>` → shell replies `ok` → window witnessed via
   `hyprctl -j clients` → `shell hide` → absence witnessed; a panel open
   at baseline is re-summoned so the final window set equals baseline.

**Scorecard + compare:** every run persists `pathing-last.json` +
appends `pathing-runs.jsonl` in the preflight state dir, and writes the
record to imbuuid-mem as kind **`pathing`** (registered by check-then-add
through `mem-kind`, per the 11142 precedent; record ids
`d16cc35c-…` first run, `b56843ee-…` BOX-GREEN run, `23019476-…` boot
run, `a2e12407-…` latest). The record carries a compare block against the
previous stored scorecard — changed legs named with before→after grades,
unchanged counted. This is the reboot scorecard: run before, run after,
diff. `bin/preflight-pathing` runs the suite standalone (`--json`,
`--compare`, `--no-write`).

**Boot standing** (founder steering, same stamp): `bin/preflight-boot` +
`systemd/somacomarchy-preflight-boot.service` (Type=oneshot,
After/Wants network-online + graphical-session, WantedBy
graphical-session.target, TimeoutStartSec 1200). The runner settles
first — polls rex-probe server up, tessera /health via the port file,
web-ctl running; absent surfaces are settled-absent at once; on deadline
it proceeds and grades what stands — then runs the **full** Preflight
(all manifest ids, regardless of panel selection), then composes
Preflight's SOM-DOC-11143 standup (trigger `launch`; elements = the 8 leg
lines + run-verdict + not-ready-count, §4 verdict mapping against the
previous `standup.json`) and lands it where Main reads standing:
`standup.json` + `standup-log.jsonl` in the preflight state dir and a
kind `standup` mem record (id backfilled into the statement). The runner
observes and reports only; it changes no serve's autostart policy. Its
exit code is 0 whenever the standing was produced and published — a NOT
GREEN standing is a published result, not a runner failure (and with a
CLIENT-ONLY leg, all-PASS is unreachable by construction, so a failure
exit would leave the unit permanently "failed").

## Live scorecard (OMEN-02, 2026-12-07 20:33:30 -07:00, standalone run)

```
PATHING — cross-box, end to end (SOM-DOC-11144) · somacomarchy.preflight · v0.5.0
[PASS       ] tailnet        OS node omarchy.tailb01fad.ts.net online (BackendState Running); rex device rex.tail4e97f2.ts.net running
[PASS       ] rex-server     server up (rex 1.0.1); tailscale leg running, HTTPS available; keepalive session present (session:01a25202-4bfc-71c8-85d4-f48c1f08223e)
[CLIENT-ONLY] windows-attach founder-reported 2026-12-07: rex -S omen-02 ls on OMEN-01 listed witness-keepalive (the Windows Rex attach, seen from the client side)
[PASS       ] doors          doors: loopback 200 · serve-door 200 · lan-no-key 403 · lan-with-key 200
[PASS       ] model-lane     serve port 38401; model qwen3-0.6b; window 16384; recipe qwen3-0.6b; ask round trip returned (48 chars, finish stop)
[PASS       ] rex-model      probe session session:01a253b6-9230-7c24-bf1a-878ce026caa9: ask ran inside its terminal block, reply read back (48 chars, finish stop), session destroyed, count restored
[PASS       ] witness        somacomarchy.rex standup 30644485-5de7-84c5-a505-cf4cf8250084 (2026-12-07T20:04:38-07:00); somacomarchy.tessera standup d419886e-3180-8ae8-a4de-d2bf28c6c16d (2026-12-07T20:06:57-07:00); rex receipts parse (50/50 tail lines)
[PASS       ] summon         via the Rex terminal path (the 11120 pattern): session session:01a253b6-a2c9-7954-a1bd-9310b6bb54d4 summoned somacomarchy.preflight, window witnessed, hidden, absence witnessed; window set restored as found
compare vs 2026-12-07T20:31:47-0700: 2 changed (doors FAIL → PASS, rex-model FAIL → PASS), 6 unchanged
overall: BOX-GREEN — every box-gradable leg passes; windows-attach is CLIENT-ONLY (graded from its own receipt, never from the box)
memory: mem record b56843ee-0280-89d0-9b88-b6c178e89fb6
```

The first live run (20:31:47) graded doors and rex-model FAIL — both were
suite bugs, not box failures, and both are fixed and fenced by tests
(see Receipts): the serve-door GET used the tailscale DNS name with its
trailing dot, which Python's TLS stack rejects (curl tolerates it), and
the rex-model leg trusted the terminal **echo** of the sentinel — the
typed command line contains the sentinel the moment it is written, so
the leg read the ask's output file mid-ask. The leg now polls the output
file itself for the done event.

## Boot exercise (cold start of the unit, NOT a machine reboot)

`systemctl --user restart somacomarchy-preflight-boot.service`
(2026-12-07 20:35 -07:00) → `Result=success`, `ExecMainStatus=0`.
Journal, in order: `settle: ready after 0.1s — rex up, tessera up, web
up`; the pathing scorecard (BOX-GREEN, compare: no leg changed, 8
unchanged); the full-run text (counts PASS 87 · MISSING 2 · OPTIONAL 7 ·
UNKNOWN 2 · MANUAL 6 · CLIENT-ONLY 1; verdict NOT READY — the 2 MISSING
are `vercel` and `forma-geometry-bridge`, pre-existing box state graded
by the full manifest, unrelated to pathing); and the standup line:
`standup somacomarchy.preflight 0.5.0 · launch · pathing BOX-GREEN —
7/8 legs pass · run NOT READY · settle ready in 0.1s (rex up, tessera
up, web up)` — mem record `7cc11b6a-7e24-8c1c-85b7-75f7ba48cece`,
backfilled into `standup.json`. Main's agent feed
(`main-agent-context`) carries the line. The unit is **enabled**
(`graphical-session.target.wants/` symlink present), so the next real
boot produces the standing on its own; the founder's hard reboot remains
his own act.

Two runner bugs were caught by this exercise before it went green —
`load_manifest()` and `run_checks()` both return tuples and `main()`
misread both; each fix carries a fence (the boot-main test's stub now
returns the real tuple shapes).

## Receipts

- Commits on `SoMaCoSF/omarchy-preflight` main: `93b837a` (feature),
  `f0acd42` (tailnet UNAVAILABLE rule), `03bbff5` (live-run fixes),
  `1b098f2` + `df8f387` (boot tuple fixes). Pushed; `preflight-update-check`
  on the box reads **current**.
- Install: sha256 44/44 files verified on the box against the local list.
- Suites: VM 161/161 OK on final bytes. Box installed tree: 159 run —
  155 pass; the 4 non-passes are pre-existing (below).
- Fences held: sessions after every exercise = exactly
  `witness-keepalive` `session:01a25202-4bfc-71c8-85d4-f48c1f08223e`,
  identical before and after (baseline captured pre-install); no server
  restarts; Conversation settings as found (maxTokens 4000,
  historyDepth 8, machineContext true); no other plugin's code changed.
- Fleet registry: preflight row 0.4.7 → **0.5.0** in
  `~/workspace/omarchy-plugin/fleet-repo-drafts/fleet.json`
  (backup `fleet.json.bk-11144`).

## Honest seams

- The box-installed test suite shows 3 failures + 1 error that are
  **pre-existing box-environment failures**, proven by running the same
  four tests against a pristine 0.4.7 checkout in the same box
  environment: identical results. They are the two skill-checker parity
  tests (the skill checker lives on the VM, not the box), the selection
  test whose fixture expectation depends on the VM environment, and the
  aliases installer test that reads the machine's real installer block.
  VM grade for the shipped bytes is 161/161.
- The full-manifest boot run grades the box NOT READY on 2 pre-existing
  MISSING items (vercel CLI, forma geometry bridge). The boot standing
  prints both standings side by side — pathing BOX-GREEN, run NOT
  READY — neither laundered into the other.
- `windows-attach` can never PASS from the box; the standing vocabulary
  (BOX-GREEN) exists so that fact neither fakes a pass nor makes green
  unreachable. After the founder's reboot, his own `rex -S omen-02 ls`
  re-receipts the leg from the client side.
- The settle exercise ran against an already-up stack (ready in 0.1s);
  the bounded-wait path against a half-booted stack is covered by unit
  tests (slow-ready and deadline-expired fakes), not by a live boot —
  the founder's hard reboot is the live proof.
- QML: the panel gains FAIL / CLIENT-ONLY colors and count order; the
  QML load gate passes in the suite. Rendered-panel acceptance on the
  box remains the founder's grade, as every wave.
