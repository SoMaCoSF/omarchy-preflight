<!--
  Ghost Catalog
  SOM-DOC-11044-v1.0.0
  Preflight plugin somacomarchy.preflight: the omarchy-preflight
  checker (SOM-DOC-11036) shipped as a fleet plugin — the
  checklist as a JSON manifest, a checkbox selector, and a
  manifest editable from the panel. Founder order 2026-12-02
  20:00 PT.
-->

# BUILD — somacomarchy.preflight v0.1.0 (SOM-DOC-11044)

Founder order, 2026-12-02 20:00 PT, in substance: the preflight
should be in a repo; make it a plugin; make it a selector with
checkboxes; and make a preflight plugin such that anyone can
modify what the preflight manifest checker should have. The
panel-editing law is the mechanism: no editing files — the
panel owns the data.

## What this supersedes, and what it does not

The omarchy-preflight **skill** (SOM-DOC-11036) stays as the
design source: its checker is the reference implementation and
its TESTS.md the reference runs. This plugin is the shipped
form. The conversion is proven, not asserted: the test suite
runs the plugin runner and the skill checker in the same two
environments (a fake-box fixture; this machine's real env) and
requires identical (section, label, grade) sequences from
both. The supersession is recorded here and in the fleet
record (SUPER-REPO.md); the skill itself is untouched.

## Design

```mermaid
flowchart LR
  SEED["checks.json (seed, ships in tree)"] --> LOAD["preflightlib.load_manifest"]
  OVER["checks.override.json (state dir, operator's copy)"] --> LOAD
  LOAD --> PROBE["bin/preflight-probe: manifest + selection + last run + ST1-ST5"]
  LOAD --> RUN["bin/preflight-run: probes over the selected set"]
  RUN --> RES["Results tab + last-run.json + runs.jsonl"]
  RUN --> MEM["mem-add (when imbuuid-mem is installed): kind panel, body.surface preflight"]
  PANEL["Panel.qml: Checks / Results / Manifest / State / Docs"] --> STATE["bin/preflight-state: activeTab, expanded, selectedChecks"]
  PANEL --> EDIT["bin/preflight-manifest: add / remove / reset"]
  EDIT --> OVER
  PANEL --> UPD["bin/preflight-update-check + bin/preflight-update (SOM-DOC-11016) vs SoMaCoSF/omarchy-preflight"]
```

### The manifest as data

`checks.json` carries all 40 manifest entries (10 sections);
two are generators (`fleet-plugins` expands over the fleet
index on the box, `aliases-block` over the rc files present),
so the full house is the skill's 47 items. Each entry: id,
section, label, probe (kind + target), grade class
(required/optional/manual), remedy, source. The runner
(`bin/preflightlib.py`) holds probe logic only — a test
asserts no item label appears in the runner's source. Probe
kinds are the closed vocabulary listed in the manifest's note;
the fleet composites from the skill checker (capture route,
serve port file, fleet index grading, mem.db read, MCP scan,
and the rest) are named kinds whose per-row strings ride the
manifest or the fleet index itself.

Selection: `selectedChecks` in the panel state is null (all)
or a list of item ids. The runner runs exactly the selected
set; an unchecked required item does not run and does not fail
the run (test-proven against a deliberately broken fixture).

### Manifest editing

`bin/preflight-manifest add|remove|reset` writes the state
dir's `checks.override.json` — the operator's copy, validated
before writing. The loader reads the override first; a broken
override is a stated error, never a silent fallback to the
seed. The shipped seed is never rewritten by any verb (a test
hashes it across add/remove/reset). The add form offers the
generic kinds (which, cmd, file, dir, tcp, python-module,
manual); the fleet composites are seed vocabulary, stated on
the tab's face.

### Standard seats

State tab ST1–ST5 all render from `bin/preflight-probe`
(identity + persisted update check; health = manifest in
force + last run verdict; footprint; records = run count +
mem writer presence; verdicts from verdicts.jsonl, which both
runs and updates append). Docs seat: README, this record, and
docs/GRADING.md (the skill's grading discipline, excerpted)
through the `bin/preflight-docs` whitelist, plain text per
DC3. Update: `bin/preflight-update-check` /
`bin/preflight-update` are the fleet pattern (the conversation
panel's library, adapted): claim believed only when the clone
agrees, ahead never an offer, snapshot to state-dir backups,
one `verdict:` line.

### Receipts

Each run appends its own record locally (last-run.json,
runs.jsonl, verdicts.jsonl — all in the state dir) and, when
the imbuuid-mem plugin is installed, receipts one record
through `mem-add` (kind `panel`, source
`somacomarchy.preflight`, body.surface `preflight`, the run
summary). Discovery is the installed plugins dir or the
PREFLIGHT_MEM_ADD seam only — no source-tree fallback, so the
absence state is real and stated in the run output.

## Tests

`tests/test_preflight.py` — 12 tests, all green on final
bytes:

- Seed parses and validates; 10 sections, 40 entries.
- No item label hardcoded in the runner.
- Fixture run: 47 items, PASS 40 · MISSING 0 · OPTIONAL 1 ·
  UNKNOWN 0 · MANUAL 6, exit 0 — the skill's own fixture
  numbers.
- Parity with the skill checker in the fixture AND on this
  machine (identical section/label/grade sequences; VM run:
  39 items, PASS 9 · MISSING 7 · OPTIONAL 12 · UNKNOWN 4 ·
  MANUAL 7, exit 1 — the skill's recorded VM numbers).
- Receipt absent stated; receipt written through a stub
  writer with kind panel + surface preflight asserted.
- Selection persists through the state verb; the probe's
  per-item flags follow; an unchecked required item (fixture
  with the omarchy stub removed) neither runs nor fails.
- Manifest add/remove/reset: override in force at 41 entries /
  48 run items, the added check PASSes, the seed's sha256 is
  unchanged throughout; bad adds are refused with exit 2.
- Update-check against local git fixtures: available, current,
  ahead (updateAvailable false), unknown with a reason.

`tests/run-fixture.sh` — the skill's bash fixture, adapted:
same fake box, the pinned 8-entry index
(`tests/fleet-fixture.json`), runs `bin/preflight-run`;
grades clean (40/0/1/0/6, exit 0). The pin matters: the
generator reads whatever index the box carries, so once this
plugin joins the fleet index a full box emits one more row —
the fixture pins the index the 47-count was measured against.

QML delimiter balance on final bytes: Panel.qml 186/186
braces, 285/285 parens, 51/51 brackets; Probe.qml 11/11,
23/23, 4/4; Service.qml 4/4, 4/4, 0/0.

## Honest remainders

- QML rendering UNVERIFIED — no shell on this VM renders it;
  the first device open on the founder's box is the acceptance
  test, as with every fleet panel.
- The update verbs are exercised against local git fixtures
  only; the first real update runs against this repo after a
  v0.1.1 exists.
- The fixture's listeners bind the real loopback ports (8765,
  8791) briefly; on a box where RYD or the forma server is
  already serving, the fixture's bind yields and the checks
  grade the real answerer — the same posture the skill's
  fixture took.

## Landing (2026-12-02, founder's 19:15 PT confirmation)

- Repo created PUBLIC: SoMaCoSF/omarchy-preflight, plugin tree at
  root, manifest at root. Initial push head `f3c22c9` (ls-remote
  verified); the suite was then run from a fresh clone of the
  pushed copy: 12/12 OK.
- Super repo SoMaCoSF/somacomarchy-plugins @ `30ee85e`: fleet.json
  gained the preflight entry (9 entries; diff was the entry only),
  README gained the table row, the Preflight section, and the
  evidence line; `diagrams/wire-preflight.svg` landed and the
  generator gained its wire-in call (determinism verified: the
  other nine diagrams regenerate byte-identical). All four changed
  files raw-URL verified against the landed bytes.
- The fleet map (fleet-map.svg) was NOT extended: its ring is the
  chat surfaces around the serve, and preflight is a checker, not
  a surface — its wire-in carries the diagram duty. Named here as
  the deliberate remainder, not an oversight.
