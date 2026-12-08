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

## v0.1.1 — toolchain checks (2026-12-02)

Founder order, 2026-12-02 21:35 PT, in substance: we forgot a
lot of other checks, like ffmpeg and blender. The seed gains
five entries — additions only; every v0.1.0 entry's wording
and grade is unchanged (verified programmatically: the 40
originals parse-identical, in order, inside the new seed).

| id | section | class | probe | source |
|---|---|---|---|---|
| node | tools | optional | which + `--version` | estate TOOLS.md (shot tool is node/puppeteer-core; Supabase CLI is an npm package) |
| flock | tools | optional | which | seat launcher's flock -n guard (SOM-DOC-11010) |
| ffmpeg | toolchains | optional | which + `-version` | estate TOOLS.md + motion skill (renders are PIL+ffmpeg; imbue-media binds FFmpeg) |
| blender | toolchains | optional | which + `--version` | SOM-DOC-10905 / SOM-DOC-11039 (forma geometry proposals invoke `blender --background --python`) |
| chrome-for-testing | toolchains | optional | cmd + expectStdout | estate TOOLS.md headless-browser note (pinned 157.0.8103.78) |

Grading choices, stated: blender is **optional** — its absence
is a graded state, not an error (the forma geometry kind is a
design card without it, and the plugin never installs it),
matching the manifest's treatment of capability tools
(sqlite3 CLI, forma-mcp). ffmpeg, node, flock and the pinned
Chrome are optional on the same logic: each degrades a named
capability, none breaks the panel fleet. Dedupes against the
v0.1.0 seed: cargo + rustc already ride as `rust-toolchain`,
git and python3 are already in tools, omarchy-shell and
tesserax already have their entries — none were re-added.

Runner support (the only code change): `cmd` probes now
expand the manifest's path tokens in argv elements, and a
`cmd` probe may pin `expectStdout` — a substring the command's
stdout must contain, else the item grades at its failGrade
with the answering first line named. That is what makes the
Chrome check a version check rather than a presence check;
the mismatch path is proven (a stub reporting 156 grades
OPTIONAL and names 156 in the detail).

New totals: **45 seed entries** (was 40), still 10 sections.
Fixture full house is now **52 items** (was 47).

- Fixture run (suite + tests/run-fixture.sh): PASS 45 ·
  MISSING 0 · OPTIONAL 1 · UNKNOWN 0 · MANUAL 6, exit 0 — the
  v0.1.0 fixture numbers plus the five new entries, each PASS
  against its stub (the Chrome stub reports the pinned
  version string).
- This VM, real env: 44 items, PASS 13 · MISSING 7 ·
  OPTIONAL 13 · UNKNOWN 4 · MANUAL 7, exit 1 — the v0.1.0 VM
  numbers (39 items, 9/7/12/4/7) plus node PASS (v24.22.1),
  flock PASS, ffmpeg PASS (8.1.2), the pinned Chrome PASS
  (its real `--version` names 157.0.8103.78), and Blender
  OPTIONAL (absent here, as designed). The 7 MISSING are the
  same required box items as v0.1.0; no new entry is
  required-class, so the verdict is untouched.

Parity, stated plainly: the byte-grade parity with the skill
checker (SOM-DOC-11036) now holds **modulo exactly these five
entries** — the plugin seed carries them, the skill checker
does not, by design (the skill stays the design source for
the shared checklist; the toolchain additions are the
plugin's own record). The parity tests filter exactly the
five new labels and assert the remaining sequences identical
in the fixture and on this machine, and assert the count
difference is exactly five. The skill's TESTS.md carries the
matching note.

Suite: 12/12 green on final bytes, and 12/12 again from a
clean copy of the tree (the fresh-clone-style run; nothing
was pushed — publication stays the founder's tap, and the
dist zip still carries v0.1.0 as a build artifact).

## v0.2.0 — remedy actions (2026-12-02)

Founder order, 2026-12-02 21:39 PT, in substance: the
preflight doesn't have any remedy buttons / actions
capability. A remedy stops being prose and becomes a
declared action.

### The schema

`checks.json` entries gain an optional `remedyAction`:
`{verb, label, risk, note}` — `verb` is an argv array, never
a shell string; `risk` is `act` or `sensitive` (the chat
contract's grammar, SOM-DOC-11018: install-class remedies
are `sensitive`, the human's tap is the authorization, the
button label names the install plainly). Validation in
`preflightlib.validate_manifest` enforces the shape. The
field is additive only: a test strips it from every entry
and requires the canonical digest of the remainder to equal
the v0.1.1 seed's, and the split below is asserted as an
exact id set.

### The split — 22 actionable, 23 prose-only

Actionable, with the verb each declares (PD =
$PLUGINS_DIR; TE = xdg-terminal-exec, the terminal-mediated
install the tessera-deps header establishes — a detached
panel cannot answer a sudo prompt, so the install runs in a
terminal the operator can see):

| id | risk | verb |
|---|---|---|
| git, jq, sqlite3-cli, node, flock, ffmpeg, blender | sensitive | TE -- sudo pacman -S <pkg> (sqlite for sqlite3-cli, nodejs for node, util-linux for flock) |
| sqlite3-module | sensitive | TE -- sudo pacman -S python (the remedy's own "full python build") |
| chrome-for-testing | sensitive | TE -- npx -y @puppeteer/browsers install chrome@157.0.8103.78 --path $HOME/workspace/tools/browsers |
| capture-route | sensitive | TE -- sudo pacman -S grim slurp (the fallback route; omasnap has no standalone verb) |
| cuda-toolkit, bun | sensitive | PD/somacomarchy.tessera/bin/tessera-deps cuda / bun |
| tesserax | sensitive | PD/somacomarchy.tessera/bin/tessera-install |
| ryd-engine | sensitive | PD/somacomarchy.removeyourdata/bin/ryd-install |
| forma-install, forma-mcp | sensitive | PD/somacomarchy.forma/bin/forma-install (one build produces both) |
| tessera-serve | act | PD/somacomarchy.tessera/bin/tessera-serve start |
| ryd-dashboard | act | PD/somacomarchy.removeyourdata/bin/ryd-serve start |
| forma-server | act | PD/somacomarchy.forma/bin/forma-server-ctl start |
| fleet-index | act | PD/somacomarchy.manager/bin/manager-fetch |
| state-root | act | mkdir -p $STATE_ROOT |
| captures-folder | act | mkdir -p $PICTURES/Captures |

Prose-only, each with its reason — no button is shown and
the remedy text stays:

- The six `manual-*` checks: listed, never graded; their
  remedies are human acts (a connector's status in a Muse
  session, RYD intake, reading another panel). Intake is
  the type case: no action is faked for it.
- `omarchy-cli`, `omarchy-shell-cli`, `hyprctl`: installing
  Omarchy itself is outside fleet scope; no bounded verb
  exists.
- `python3`: the remedy verb is itself python3 — a box
  without python3 cannot run any fleet verb, so no button
  can act in exactly the state the check targets.
- `rust-toolchain`: the rustup route is a shell-pipe
  installer or an interactive init, not an argv a manifest
  may declare; rustup's own presence is unchecked.
- `gh-auth`: `gh auth login` is an interactive OAuth
  conversation, not a bounded act.
- `infomarchy`: the remedy is two steps (remove in the
  shell's plugin settings, then reinstall); one declared
  argv cannot honestly do both, and the removal belongs to
  the shell's settings.
- `fleet-plugins`: its rows are generated per fleet entry;
  each row's fix is that plugin's own route, carried by the
  fleet index and the manager. Remedies run on manifest
  entries; the verb refuses generated-row ids by name.
- `aliases-block`: the installer (SOM-DOC-11035) ships in
  the CLI/super-repo trees and has no fixed installed path
  on the box a manifest argv could name.
- `shell-ipc`, `shell-json`, `mem-db`, `ryd-workspace-db`,
  `tesserax-mcp`, `mcp-scan`, `nvidia-gpu`, `anime`: the
  remedy is empty or a state report by design (a file the
  shell or the first write creates, a report rather than a
  defect, a private repo outside the index) — nothing a
  verb can honestly do.

### The execution path — bin/preflight-remedy

`preflight-remedy <check-id> [--force]`. The caller passes
an id, never a command: the verb re-reads the entry from
the manifest in force, grades the check fresh, refuses an
already-PASS check ("already satisfied", exit 3; `--force`
overrides), runs the declared argv once with no shell
(path tokens expanded, 1800s ceiling), re-grades, and
prints ONE JSON object:

```
{id, label, action: {label, risk, verb, argv},
 before, beforeDetail, actionExit, actionTimedOut,
 actionOutputTail, actionStderrTail,
 after, afterDetail, changed, forced, memReceipt, ts}
```

Refusals are JSON too: unknown id and no-action entries
exit 2 and name the id (a no-action refusal quotes the
prose remedy). Every execution receipts into imbuuid-mem
when present (kind `panel`, body.surface `preflight`,
body.remedy {id, label, risk, verb, before, actionExit,
after}) and appends to the panel's own `remedies.jsonl`
plus a verdict line; mem absence is stated in the output,
never a failure. `build_status` now also carries each
item's remedyAction and the remedies count (State tab ST4).

The panel: the Results delegate renders the button on any
graded-not-PASS row whose run row carries a remedyAction —
the label from the manifest, sensitive buttons bold with
red text and an "install-class action — the tap is the
authorization" caption, the action's note as a caption, and
after a run the row shows `remedy ran: BEFORE -> AFTER ·
action exit N · memory receipt: written|absent` in place.
Runs themselves stay read-only; the panel's header and the
manifest description now say exactly that (the GRADING.md
excerpt keeps the skill's wording for the checker, with a
marked plugin note drawing the line: the checker reports;
only a declared action, deliberately tapped, acts).

### Agent face

None in the panel, deliberately. Agent invocation of a
remedy rides the somacomarchy CLI's discipline
(SOM-DOC-11051): its sensitive class refuses an agent call
without `--human-present`, and its invocations carry their
own UUIDs and receipts. This verb offers no agent path of
its own; the CLI section above is the whole story, and no
CLI change was made in this run.

### Tests

Suite: **22/22 green on final bytes, and 22/22 again from
a clean copy of the tree.** The 12 prior tests stand (the
update-check expectations moved with the version: repo
0.3.0 available / 0.2.0 current / 0.1.1 ahead). New:
TestRemedyShape (the actionable id set is exact; the
stripped-seed digest equals the v0.1.1 seed's; malformed
remedyActions — a shell string as verb, an empty argv, an
unknown risk, a missing label — fail validation; the panel
wires the verb) and TestRemedy, against a custom seed and
stub verbs: the declared argv runs exactly (an argv element
containing a space arrives as one argument — no shell), a
stub whose remedy creates the probed binary flips
MISSING -> PASS, unknown ids and no-action entries refuse
by name, a PASS check refuses then runs under `--force`, a
sensitive remedy's mem receipt carries `"risk":
"sensitive"` under body.remedy, mem absence is stated not
failed, and the state log (remedies.jsonl + verdict line)
carries the execution.

QML delimiter balance on final bytes: Panel.qml 209/209
braces, 333/333 parens, 60/60 brackets; Probe.qml and
Service.qml unchanged.

### Honest remainders

- QML rendering UNVERIFIED, as with every fleet panel —
  the first device open is the acceptance test. A last run
  recorded by v0.1.1 carries no remedyAction in its rows,
  so buttons appear from the first v0.2.0 run onward.
- Terminal-mediated installs: the launcher's exit 0 means
  the terminal opened, not that the install finished; the
  after grade grades the box as it stands at that moment
  and may still show the miss until the operator completes
  the terminal prompts and re-runs. Each such entry's note
  says so on its face.
- The Manifest tab's add form cannot declare a remedyAction
  (it offers the generic probe kinds and prose remedy);
  actions are seed vocabulary in this version, stated here
  rather than half-built into the form.
- `dist/preflight-panel.zip` still carries v0.1.0 bytes as
  a build artifact; the tree is modified-but-uncommitted
  and nothing was pushed — landing stays the founder's tap.

## v0.2.1 — update-check authority fix (2026-12-02)

Founder device report, 2026-12-02 ~22:53 PT, screenshot-
verified: on the box, minutes after the v0.2.0 push, the
State tab's update check printed "unknown — the published
manifest fetch claims 0.1.0 but the repo's manifest reads
0.2.0 — refusing to grade on a disagreement" and the Update
button stayed greyed. The raw manifest fetch (CDN-cached
raw.githubusercontent) lagged the push; the panel's own
state-dir clone, git-fetched from origin in the same run,
read the truth. The disagreement veto graded the WEAKER
witness as co-equal. That veto is gone.

### The authority rule

The clone fetched in the check run is the repo truth and
it grades (`source: clone`, `graded: primary`). The raw
manifest fetch is advisory only:

- Fetch and clone disagree → the grade follows the clone;
  the disagreement is recorded in the result's `reason`
  (both numbers named) and the State tab prints it as a
  note beside the grade. Fetch lag is a fact worth
  printing, never a veto. The fetch cannot inflate the
  grade either (a fetch claiming 9.9.9 against a clone at
  0.3.0 grades 0.3.0, with 9.9.9 named in the note).
- Fetch fails, clone fresh → graded from the clone, the
  fetch failure noted the same way.
- Clone cannot be made → the fetch grades as the fallback
  (`source: manifest`, `graded: fallback`) with the clone
  failure stated in the reason, so the grade's weaker
  footing is on the record. This supersedes the old
  ls-remote ancestry sub-path, which graded pins only when
  versions could not be compared.
- Both sources fail → `unknown`, reason naming both
  failures (unchanged contract).
- The fetch also gained a cache-busting query param
  (http(s) only) as a secondary anti-lag measure.

The contract's other laws are untouched: four states,
`ahead` never an offer (the apply verb still refuses to
overwrite a newer local build, and still verifies the
clone's manifest against the graded version before
installing), `unknown` always carries a reason, versions
compare as versions.

### Tests

Suite 27/27 green on final bytes (22 prior + the new
authority class, which also re-runs the states test).
New fixtures in TestUpdateCheckAuthority: the device case
itself (fetch claims the installed 0.2.1, clone reads
0.3.0 → `available`, both numbers in the note); inflated
fetch (9.9.9) cannot outgrade the clone; agreeing fetch
leaves the reason empty; clone failure + fetch ok →
`available` from the fetch with the clone failure stated.
One prior expectation moved with the version bump: the
states test's `current` case now pins the repo at 0.2.1
(was 0.2.0). No other prior expectation changed — the
clone already supplied the grade in every agreeing-sources
fixture; only the source labels moved where the clone is
what grades (`manifest`/`primary` → `clone`/`primary`,
and the fetch-failed sub-case `clone`/`fallback` →
`clone`/`primary`).

Panel.qml: the State tab caption now states the new rule,
and `updateStateText` appends the reason as a note beside
graded states (it already printed it for `unknown`).
Delimiter balance unchanged: 209/209 braces, 333/333
parens, 60/60 brackets.

Live sanity on this machine, pre-push: the check against
the real repo graded the 0.2.1 tree `ahead` of the
published 0.2.0, from the clone, no note (the fetch
agreed).

### Honest remainders

- QML rendering UNVERIFIED — the first device check after
  updating to 0.2.1 is the acceptance test; the expected
  sight is State reading `available` (0.1.0 → 0.2.1) with
  the Update button live, or, while the CDN still lags,
  `available` carrying the fetch-lag note.
- `dist/preflight-panel.zip` still carries v0.1.0 bytes
  as a build artifact.

## v0.2.2 — Results float: the remedy list to the top (2026-12-02)

Founder device instruction, 2026-12-02 ~23:01 PT, with the
panel open on the box: "it should float the remedy list to
the top." Presentation only — no check, grade, or remedy
semantics change.

The rule, exactly: the Results list orders (1) required-
class items graded MISSING that carry a remedy (prose or a
declared action), in manifest order; (2) any other non-PASS
item carrying a remedyAction, in manifest order; (3) all
remaining items in manifest order — the previous full order,
preserved below the float. The rows MOVE; there is no
duplicated "attention" block. A caption line at the head of
groups (1)+(2) reads "Needs a remedy — N item(s)", rendered
only when N > 0. The last-run header (verdict, tallies,
receipt) is unchanged and stays above the list.

Where the sort lives, and why: on the data side, in
`bin/preflightlib.py` — `float_remedy_items()` applied by
`build_status()` to the last-run payload it hands the
panel. The payload's items arrive floated and the payload
carries the count as `lastRun.remedyFloat`, which is all
the QML consumes (the caption's visibility and number).
last-run.json on disk stays in manifest order: the saved
run remains the canonical record in run order, the float
is a reading order, and every other consumer of the run
(the remedy verb, the parity tests, format_text) is
untouched. Panel.qml gains only the caption Text above
the existing Repeater.

Tests: new TestRemedyFloat — a crafted last-run.json with
interleaved grades (PASS rows ahead of MISSING ones in
manifest order) asserts the payload order matches the
rule group by group, the count is 4, and the saved file
keeps manifest order with no remedyFloat written into it;
a no-remedy fixture asserts count 0 and untouched order;
a wiring test pins the caption in Panel.qml. One prior
expectation moved with the bump: the update-check states
test's `current` case pins the fixture repo at 0.2.2 (was
0.2.1), the same move v0.2.1 made. Suite: 30/30 green on
final bytes. QML delimiter balance: 210/210 braces,
338/338 parens, 60/60 brackets.

Version note: 0.2.2 was never claimed by the blocked
export build (it stopped on an execution-risk flag before
shipping anything), so this build takes the number.

### Honest remainders

- QML rendering UNVERIFIED — the first device open after
  updating to 0.2.2 is the acceptance test; the expected
  sight is the Results tab opening with the remedy rows
  on top under the caption.
- `dist/preflight-panel.zip` still carries v0.1.0 bytes
  as a build artifact.

## v0.2.3 — container migration + chat registration (SOM-DOC-11056, 2026-12-02)

By ADDITION only — the standalone panel is byte-unchanged.

- `chat-surface.json` (new): preflight registers as a chat
  surface (SOM-DOC-11018 §1) with adapter
  `bin/preflight-context` and a `container` section
  (SOM-DOC-11054 §3): content component `Content.qml`;
  capabilities [detach, duplicate, artifacts] (the CT13
  closed set — preflight declares no capture and no chat of
  its own); artifact declarations (runs.jsonl, last-run.json,
  verdicts.jsonl from this surface's state dir); keys
  (Ctrl+R run — implemented by the contained component;
  Esc close — the standalone panel's own).
- `bin/preflight-context` (new): the adapter verb. Emits one
  context block from a closed list (`panel-state`): the last
  run's verdict and tallies and the manifest source, in the
  conversation-context return shape. Nothing else crosses.
- `Content.qml` (new): the loadable component the container
  instantiates — gloss, the instance line from
  `containerContext`, last-run verdict/tallies, the floated
  remedy rows, and a Run act through bin/preflight-run (the
  persisted selection; CT31 — acts stay the surface's own
  verbs). The five-tab machinery stays in the standalone
  panel in v1; remedies are tapped there.
- manifest version 0.2.2 → 0.2.3; the update suite's repo
  fixture pin moved with it. Suite: 30/30 green on the
  migrated bytes (the 0.2.2 baseline, kept whole). QML
  rendering of Content.qml is UNVERIFIED until the box.

## v0.2.4 — the 11058 keymap adopted (SOM-DOC-11058, 2026-12-02)

The container registration's `keys` declaration is now this
surface's SOM-DOC-11058 panel map, verbatim from
`keybindings/somacomarchy.preflight.json`: thirteen entries
— Alt+1..5 tab seats (Checks / Results / Manifest / State /
Docs), Ctrl+R run under its Checks-tab context, Ctrl+Return
remedy under its Results-tab context, list navigation
(Down / Up / j / k) under the list-focused context, and the
fleet update pair Ctrl+U / Ctrl+Shift+U on the State seat —
each entry at the full KB2 shape.

What it replaces: the two v0.2.3 declarations (Ctrl+R run;
Esc close). The Esc entry is DROPPED, not moved: Escape is
reserved to the container (KB4) and was never this surface's
to declare — the defect the audit exists to catch, found in
our own first map. Ctrl+R survives with its context made
explicit. `Content.qml`'s header comment now says so; its
Ctrl+R Shortcut is unchanged (the contained component
carries the one seat the context names).

- manifest version 0.2.3 → 0.2.4; the update suite's repo
  fixture pin moved with it. Suite: 30/30 green on the final
  bytes (the baseline kept whole). The container's popup
  (v0.1.1) renders this map when a preflight instance is
  displayed, contexts as qualifiers. QML rendering remains
  UNVERIFIED until the box.

## v0.2.5 — the fleet enablement probe grades from the shell's own record (2026-12-02)

Device evidence: a fresh run on OMEN-02 (2026-12-02 23:39 PT)
reported ten fleet plugins MISSING, each "installed <v> but
not enabled in shell.json" — including this panel grading
itself while it ran the check, and the run's header still
counted them against READY. Every one of those panels opens
and runs on the box. The probe was wrong, not the box.

Diagnosis, from the trees:

- What the probe read: `Ctx.shell_enabled` walked shell.json
  for the plugin id appearing as a **dict key** anywhere in
  the file, and absence graded False → MISSING. That shape
  came from managerlib (SOM-DOC-11027), whose own
  `shell_enabled` returns None on absence ("does not guess")
  and whose fleet rows never let the enabled flag decide a
  state — states there are computed from bytes (installed
  manifest vs repo clone manifest). The preflight copy kept
  the walk, flipped absence to False, and made it a MISSING
  gate.
- What the truth is: the shell's enablement record is
  `plugins[]` membership minus `disabledPlugins[]` — the
  rule recorded READ-IN-SOURCE in the tessera probe
  (INFOMARCHY-HOOKS §4.2), where entries are id strings or
  objects carrying an `id`. The id never appears as a dict
  key in that shape, so the walk answered False for every
  installed plugin on a real box.
- Why the suite never caught it: the fake-box fixture wrote
  shell.json in the walk's fictional shape
  (`{"shell": {"panels": {<id>: {}, …}}}`), so the tests
  proved the fiction, not the shell. The fixture (the Python
  builder, tests/run-fixture.sh, and the design-source
  skill's fixture) now writes the shell's real shape.
- The version half: the installed version was already read
  from the plugin dir's own manifest.json, and stays the
  only authority. shell.json is never a version source:
  entry objects are read for their id alone, so any
  add-time metadata an entry carries (a first-install
  version stamp is the ghost shape) cannot surface — a
  regression fixture pins a stale entry version beside a
  newer manifest, and the manifest wins, in the grade and
  in the drift line.

The fix (bin/preflightlib.py, and the identical rule in the
design source, custom-skills/omarchy-preflight — parity is a
suite assertion, so the two move together):

- `shell_enabled` implements the plugins[] rule (string and
  object entries, via the tessera probe's entryId shape).
  shell.json unreadable → None; shell.json readable but
  recording no plugins list → None, with the reason carried
  by `shell_enabled_why` into the row's detail. UNKNOWN is
  the only grade an unanswerable source can produce — never
  MISSING on a guessed source.
- A plugin absent from plugins[], or present in
  disabledPlugins[], grades MISSING as before, with the
  detail naming the rule it failed.
- Drift keeps grading installed-manifest vs the fleet
  index; the rows' source line now names the index copy's
  provenance (the manager's fetched copy, or its bundled
  seed labeled as a seed).
- checks.json: the shell-json and fleet-plugins items'
  source text now states the plugins[] rule. The remedy-
  action digest in the suite is re-pinned at the v0.2.5
  bytes for exactly this text change (recorded in the
  test's comment; the additive-only claim runs from them).

Suite: 37 tests green on the final bytes (30 baseline + 7
new in TestFleetEnablementRule: enabled-in-fact via object
and string entries, shell.json absent → UNKNOWN, the old
key shape → UNKNOWN with the reason, genuinely disabled
both ways → MISSING, stale entry version vs manifest).
Both fixture scripts (plugin + skill) grade the fake box
clean under the real shape: PASS 45 · MISSING 0 · OPTIONAL 1
· UNKNOWN 0 · MANUAL 6. One intermediate suite run showed a
single failure whose name scrolled past uncaptured; it did
not reproduce in the two full runs that followed and is
recorded here rather than smoothed over. QML untouched;
rendering grade unchanged (UNVERIFIED until the box).

What the founder's next run should show instead: the ten
fleet rows PASS as "installed <manifest version>, enabled"
where the box's enablement record carries them — and where
a manifest is genuinely behind the index (the run's
conversation row read 0.1.0 against index 0.4.2), the row
now says so as PASS-with-drift plus the Update remedy,
instead of burying the drift inside a false MISSING. The
MISSING count drops to the genuinely missing required
items only.

## v0.3.0 — fleet-derived coverage (2026-12-02)

Founder order, 2026-12-02 ~22:50 PT: "all of the
somacomarchy directory tree etc, and everything needs to
be a part of the preflight — so that needs to be more
robust." The checklist stops being a hand-maintained
roster for fleet matters: **fleet checks are generated
from the fleet's own records at run time**, so a plugin
joins preflight's coverage the day it joins the index,
with no preflight release and no seed edit.

### The design evidence: two roster-rot lessons

Both landed the same evening, and both are the same
failure — a hand-kept roster standing in for the fleet's
own records, rotting silently:

- **The CLI's stale built-in table.** The somacomarchy
  CLI shipped with a hand-maintained panel table in its
  own source; the fleet moved (the container joined, the
  CLI itself joined) and the table did not. v0.2.0 of the
  CLI made its rows fleet-data-driven; preflight v0.3.0
  takes the same lesson on the checker side.
- **The fictional shell.json fixture (pre-v0.2.5).**
  Preflight's own fixture wrote a shell.json shape the
  shell never writes, so the suite proved a fiction and
  the probe graded every enabled plugin MISSING on the
  real box. A roster that is *derived* from the records
  cannot drift from them the way a roster that is
  *copied* from them does — the derivation reads the
  same bytes the shell, the manager and the plugins
  themselves read.

### What is generated

The `fleet-plugins` generator keeps its main row per
index entry — installed (plugin dir + manifest),
enabled (the v0.2.5 `plugins[]` minus
`disabledPlugins[]` rule), version vs index (drift is
PASS-with-drift with the fleet's update verb as remedy)
— and for every **installed** plugin with a readable
manifest it appends aspect rows derived from the
plugin's own records. Aspect rows are optional-class by
construction: they never grade MISSING and never flip
the verdict; they exist to be read.

| Aspect row | Source record | Grades |
|---|---|---|
| `:registration` | installed `chat-surface.json` vs the published tree in the manager's clone (`$MANAGER_STATE/clones/<id>/chat-surface.json`) | container section → PASS; surface-only → PASS; installed lacks it, clone carries it → OPTIONAL stale copy + `somacomarchy update <id>` remedy; clone carries none → PASS (the RYD row appends the branch caveat: the imbued build lives on `imbuement-first-class`, which the clone does not carry); clone absent → UNKNOWN + manager-refresh remedy; installed registration unreadable → UNKNOWN |
| `:state` | the plugin's state-dir record (the leaf table in `preflightlib`, mirroring each plugin's own `state_dir()` — the same reads the v0.2.5 probe made by hand) | present → PASS with the byte footprint per leaf; none present → OPTIONAL; no record for the plugin → UNKNOWN naming the gap (the table's honest edge: a brand-new plugin's row says exactly what is missing) |
| `:update` | `<state leaf>/update-check.json`, the persisted SOM-DOC-11016 check — derived only for plugins whose installed tree carries a `*-update-check` bin (the contract's signature; the manager tree carries none, so no row derives) | present → PASS with state, current, latest, checkedAt; absent → OPTIONAL; unparseable → UNKNOWN |
| `:backups` | `<state leaf>/backups/` (the contract's snapshot dir) | present → PASS (count, bytes, newest); absent → OPTIONAL |

Robustness rules, generalized from v0.2.5: every
generated row names its source record in its detail; an
unreadable source grades UNKNOWN with the reason, never
MISSING; **the generator skips nothing silently** — an
index entry that is not an object, or carries no id,
emits one UNKNOWN row (`fleet-plugins:entry-<pos>`)
naming why, and a not-installed plugin derives no aspect
rows (its install row is the whole statement). Remedies
prefer the fleet's own verbs: `somacomarchy install
<id>`, `somacomarchy update <id>`, the plugin's own
update verb.

### The tree, as seed items

Five seed items cover the directory contract itself
(they derive from no single fleet record, so they stay
seed — see below):

- `plugins-dir` (fleet, required): `~/.config/omarchy/
  plugins/` itself is a checked item now.
- `container-fleet` (fleet, optional): runs the
  installed container's own `bin/container-fleet` verb
  and grades its answer (row count by state) — the host
  plugin's fleet view is part of the checklist.
- `container-records` (state, optional): the container's
  `records.jsonl` — count and newest seq.
- `cli-binaries` (state, required, remedy-bearing): the
  placed `~/.local/bin/somacomarchy` version vs the CLI
  plugin tree's copy, plus `somacomarchy-tui` presence;
  the remedy is the CLI plugin's own `bin/cli-install`.
  The CLI plugin not installed grades OPTIONAL (the
  fleet predates it); installed but unplaced grades
  MISSING.
- `cli-invocations` (state, optional): the CLI's
  `invocations.jsonl` — count and newest timestamp.

The mem store's check is unchanged and stays what it
always was: a read of the store's head (the `mem-db`
count probe) — the "writable probe" is a read, stated
plainly; preflight writes nothing into any plugin's
store.

### What remains seed, and why

Everything that derives from no fleet record stays a
seed item with unchanged behavior: the toolchain (git,
jq, sqlite3, cargo/rustc, node, flock, ffmpeg, Blender,
the pinned Chrome), the box items (CUDA, capture route,
the Wayland seat), the service probes (Tessera serve,
RYD serve — reachability is a live act, not a record),
and the shell's own record checks. The seed grew 45 →
50 items; the generated coverage is unbounded by the
seed — it is exactly as large as the fleet on the box.

### Parity

The skill checker (SOM-DOC-11036) is unchanged and the
parity discipline holds by the v0.1.1 mechanism,
extended: plugin and skill emit identical (section,
label, grade) sequences modulo the named plugin-only
rows — the five v0.1.1 toolchain labels, the five v0.3.0
tree labels, and the generated aspect ids, which the
filter matches by id shape (`fleet-plugins:<id>:
<aspect>`), never by label, so no shared row can hide
behind it. The fixture parity test asserts the generated
id set exactly (22 rows for the fixture's six installed
plugins: four aspects × five verb-carrying plugins, two
for the manager).

### Tests

42 tests (37 prior + 5 new), all green on the final
bytes, tree and fresh clone. The headline test is the
generation property itself (`TestFleetGeneration`): a
fixture index entry for `somacomarchy.newpanel` — a
plugin in no table and no seed — produces its main row
plus its registration and state rows with no code
change, the state row grading UNKNOWN and naming the
missing state-dir record; malformed entries produce
their named UNKNOWN rows; the registration-unreadable
and update-unparseable branches grade UNKNOWN; an absent
state dir grades OPTIONAL. The fixture run is 79 items:
PASS 65 · OPTIONAL 8 · MANUAL 6, exit 0 (52 at v0.2.5).
`tests/run-fixture.sh` mirrors the same box and prints
the same totals.

**Remainders, stated:** the plugin dist zip at the repo
root is stale (pre-0.2.0); the panel QML is untouched —
the runner's JSON is the panel's only input, so the new
rows render through the existing list, but panel
rendering of the generated rows is UNVERIFIED until the
box. The state-leaf table is the one hand-kept record
left in the generator: it mirrors each plugin's own
`state_dir()` and a plugin missing from it gets an
UNKNOWN row naming exactly that, never silence — moving
the record into the fleet index itself is the natural
next step and is the index's call, not this build's.

## v0.3.1 — a container widget declared (SOM-DOC-11054 §11, 2026-12-02)

The registration gains a `widgets` array in its
`container` section declaring the last-verdict reading —
`{id: "verdict", type: "state", source:
"state:preflight/last-run.json:verdict", gloss: "last
verdict"}`. The container's header strip (container
v0.3.0) renders it while this surface is displayed: the
verdict string of the last run this panel recorded,
resolved by the container's probe from this plugin's own
state dir — the same last-run.json the Results tab reads
— with the chip showing the short face ("NOT READY",
"READY") and a stale grade when the run is older than a
day. Nothing else changes; the suite stays green (42).

## v0.4.0 — self-healing for the platform (2026-12-03)

Founder order, 2026-12-03 ~00:06 PT: "it should just heal
this stuff — when its our platform." The device evidence
from his 0.3.0 run (PASS 56 · MISSING 6 · UNKNOWN 9):
tessera, removeyourdata and container graded "installed
but not enabled" while their panels demonstrably ran; the
container graded stale at 0.1.0 with only a prose remedy;
the CLI aliases block graded missing in ~/.bashrc while
cli-install reported ".bashrc unchanged" (block present).
Truth before healing: both diagnoses were established
from source before any heal was built.

### Diagnosis (a) — enablement: the probe read the wrong record, in the wrong shape, at a path the shell does not use

The v0.2.5 rule — the id appears in shell.json plugins[]
(string entries counted) and not in disabledPlugins[] —
was recorded as "the shell's own rule, READ-IN-SOURCE in
the tessera probe (INFOMARCHY-HOOKS §4.2)". That citation
is circular: INFOMARCHY-HOOKS §4.2's source is our own
probe. The v0.4.0 rule is read from the shell's own
source in the fleet's Omarchy checkout
(`shell/services/PluginRegistry.qml`, `shell/shell.qml`,
v4.5.0-era), and it differs from the v0.2.5 rule in four
places, each one sufficient to false-grade a running
plugin:

1. **Where enablement is recorded depends on the
   plugin's kinds.** `setEnabled(id, true)` (the act
   behind `omarchy plugin enable`, which calls the
   shell's `enablePlugin` IPC) inserts the entry into
   **`bar.layout.<section>`** when the plugin carries
   the `bar-widget` kind and is not already on the bar;
   only a non-bar-widget plugin gets the `plugins[]`
   entry. Tessera, removeyourdata, container and
   conversation all carry `bar-widget` — their
   enablement lives in `bar.layout`, a place the v0.2.5
   probe never read. The CLI carries no `bar-widget`
   kind, so its 23:58 PT enable landed in `plugins[]`
   as an object and the old probe read it correctly —
   the CLI is the one fleet row the 0.3.0 run did NOT
   false-grade, and that split is exactly what the two
   mechanisms predict.
2. **A string entry in `plugins[]` is invisible to the
   shell.** `findEntryLocation` matches
   `canonicalWidgetId(config.plugins[j].id)`; a string
   has no `.id`, so it canonicalizes to "" and never
   matches. (In `bar.layout` the opposite holds:
   `barEntryId` falls back to the entry itself, so a
   string entry there counts.) The v0.2.5 probe counted
   `plugins[]` strings as enabled — the manual's
   "appears somewhere in that file" rule, not the
   registry's.
3. **The file the shell reads is gated.** `shell.qml`'s
   `userConfigPath` is HOME-anchored
   (`home + "/.config/omarchy/shell.json"` — not the
   XDG path the probe read), and `applyShellConfig`
   uses the user file **only if it parses AND carries
   `"version": 1`**; otherwise the bundled defaults are
   used wholesale, no merge. A file failing the gate is
   not the enablement record at all.
4. **The authoritative reading is the effective
   config.** `summon()` refuses when `!isEnabled(id)`,
   and `isEnabled` reads `shellConfigProvider()` — the
   effective config, which the shell itself serves over
   IPC as `listShellConfig` ("Returns the effective
   shell.json content as JSON... for CLI tools that want
   to inspect the merged state without re-implementing
   the load logic" — the shell's own comment names this
   exact use).

**The landed probe (dual reading).** Each fleet row's
enablement is read twice, independently, and each
reading is graded by the registry's own rule
(`_enabled_in_config`: disabledPlugins[] veto first;
then bar.id, bar.layout entries, plugins[] OBJECT
entries): (i) the running shell's effective config over
`omarchy-shell shell listShellConfig`, cached per run;
(ii) the user file at the shell's HOME-anchored path,
abstaining with the reason named whenever it is absent,
unreadable, fails the version:1 gate, or carries no
plugins list. Agreement grades on the agreed value; a
single answering source grades with the abstention
named in the row's basis; **a conflict grades UNKNOWN
with both readings named in the detail, and no heal is
offered on it** (the row's stamped state is
`conflicted`, which the heal table does not match).
The box's own shell.json bytes were never read from
this VM — the mechanism above is proven in the shell's
source and fits every device datum (including which
rows were NOT false-graded); the founder's next run is
the device proof, and if the box's shell disagrees with
its file, the row will say so instead of guessing.

### Diagnosis (b) — aliases: the checker graded a retired generation's stamp; the installer owns the block

The installer lineage is install-aliases.sh
(SOM-DOC-11035) → install-cli.sh → `cli-panel/bin/
cli-install` (SOM-DOC-11051). The installer's definition
(cli-install, read in source): `begin = "# >>>
somacomarchy aliases"`, `end = "# <<< somacomarchy
aliases"`, matched by line prefix; a block whose bytes
match prints "unchanged ~/.bashrc"; a begin marker with
no later end marker is its error state ("begin marker
without end marker — untouched", exit 1). The block's
inner stamp changed across generations — the current
aliases.sh writes `(SOM-DOC-11051)` inside the markers.
The checker hard-coded the substring `"somacomarchy
aliases (SOM-DOC-11035)"`, present only in the retired
generation's block, so any current install graded
MISSING while the installer truthfully reported the
block unchanged; the test fixtures wrote the 11035
block, so the suite proved the fiction (the same
fixture-fiction pattern as the pre-v0.2.5 shell.json).
**The fix unifies on the installer's definition**:
present iff a line starting with the begin prefix is
followed by a line starting with the end prefix;
begin-without-end grades UNKNOWN naming the installer's
error state. The regression test runs the **real**
cli-install into a fake HOME twice — the second run
prints the founder's exact observation, "unchanged
~/.bashrc" — and the block it wrote grades PASS; both
stamp generations read as the same block.

### Healing — classes, actuation, boundary

Rows now carry a machine-readable `state` stamped by
the probes (fleet main rows: not-installed /
manifest-broken / not-enabled / enabled-drift /
enabled-current / conflicted / enablement-unknown;
registration rows: stale-copy; update rows: the
persisted check's own state; aliases rows:
present / absent / broken; cli-binaries: not-placed /
placed-stale / tui-unplaced / current / …).
`preflightlib.heal_plan` computes a row's `healAction`
from that state — computed, never declared, so no
manifest field or operator override can inject one —
and an offer exists only when its act's argv[0] actually
resolves on the box. The heal classes:

| Row state | Act (fleet's own verbs, in preference order) | Risk |
|---|---|---|
| fleet main, not-installed | `somacomarchy install <id>` if the CLI is on PATH, else the index route `omarchy plugin add <repo> --enable` | sensitive |
| fleet main, not-enabled (verified, unconflicted) | `omarchy plugin enable <id>` — the shell's own route | act |
| fleet main, not-enabled AND stale | the update act below (the apply route rescans + enables as it applies) | sensitive |
| fleet main, enabled-drift (incl. the container at 0.1.0 vs index 0.2.0) | update act | sensitive |
| registration stale-copy | update act | sensitive |
| update row, persisted state `available` | update act | sensitive |
| aliases block absent | `cli-install` (the installer's alias half) | sensitive |
| CLI command not-placed / placed-stale / TUI unplaced | `cli-install` | sensitive |

The update act prefers the plugin's own `*-update` verb
in its installed tree (the SOM-DOC-11016 apply verb —
container-update for the founder's named case), then
`somacomarchy update <id>`, then the manager's generic
apply (`manager-install`). No heal act needs a sudo
prompt, so heals run as direct argv through
`bin/preflight-heal` — the seed's terminal mediation
exists for sudo prompts, and the boundary below keeps
every sudo act out of healing by construction.

`bin/preflight-heal <row-id>` re-probes the row's source
item fresh, computes the plan from the fresh row (never
from the saved offer), refuses by name (unknown row /
not-healable / already-satisfied), runs the act once,
re-probes from the same authoritative source, and
patches `last-run.json` in place: the re-probed rows
replace the saved ones, the healed row carries a
`healed` note (a failed act states "heal FAILED … exited
N" on the row), counts and verdict are recomputed with
the run's own formula, and the heal is appended to the
run's `heals` list. `--all-platform` (the Results
header's **Heal all platform items**) snapshots the
run's offered rows and attempts each exactly once; a row
an earlier heal already fixed (the two CLI rows share
one installer) meets a fresh PASS on its attempt and is
recorded skipped-satisfied, its fresh grade patched into
the saved run with no heals entry — no act ran for it.
**One attempt per row per run; no retries, no loops.**
Every acted heal receipts three ways: a mem record
(kind panel, `body.heal`) when the mem plugin is present
with absence stated, a `remedies.jsonl` line plus a
verdict line, and the `heals` entry above. The panel
renders a Heal button on any row carrying a healAction
(including PASS-with-drift rows — the container's case)
and the boundary text beside Heal-all.

```mermaid
flowchart LR
  RUN["run: probes stamp row state"] --> PLAN{"heal_plan(row): platform state?"}
  PLAN -->|no| NONE["no offer — prose remedy / remedyAction stands"]
  PLAN -->|yes, argv resolves| OFFER["healAction on the row"]
  OFFER --> TAP["Heal tap (or Heal all)"]
  TAP --> ACT["act once: fleet verb, no shell"]
  ACT --> RE["re-probe from the same source"]
  RE --> PATCH["row re-grades in place in last-run.json + healed note + heals entry + mem receipt"]
```

**The boundary, as printed in the panel and here:**
healing covers the Somacomarchy platform only — the
fleet index's entries plus the CLI/container/tree items
the 0.3.0 generator covers. System and toolchain items
(cargo/rustup, the pinned Chrome, anything sudo or
third-party) are NEVER auto-healed: `heal_plan` matches
platform row shapes only, so a system row cannot acquire
a healAction by construction, and those rows keep
today's tap-to-run remedyActions untouched. A conflicted
enablement grade carries no offer, ever.

**Parity companion change.** The skill checker
(SOM-DOC-11036) carries the identical enablement and
aliases semantics after this build — the v0.2.5
precedent: parity binds the two implementations, so the
disproven rule could not be left standing in the design
source. Its fleet grades remain the plugin's grades in
both test environments (asserted by the suite).

### Tests (56, tree + fixture script)

The enablement class is rewritten to the shell's real
shapes: object entry in plugins[] PASS; bar.layout
object AND string entries PASS (the device mechanism);
a plugins[] string entry grades MISSING with the
correction named; a file failing the version gate
abstains to UNKNOWN; the IPC reading grades when the
file abstains; conflicting readings grade UNKNOWN with
`heal_plan(row) is None` asserted; the disabledPlugins[]
veto grades from either source; the stale entry-version
case still never surfaces. The fake-box fixture's
shell.json is rewritten in the real shape (version: 1,
bar.layout carrying the three bar-widget plugins,
plugins[] objects for the rest) and its omarchy-shell
stub serves the file as listShellConfig; the fixture
.bashrc carries the current (11051) block. Fixture
totals unchanged: 79 items, PASS 65 · OPTIONAL 8 ·
MANUAL 6, exit 0; `tests/run-fixture.sh` prints the
same. Healing: the stale container heals to current via
its own verb and re-grades with the heal receipted
(heals list + remedies.jsonl + the healed note), and a
second attempt refuses already-satisfied; a verified
not-enabled forma enables through the stubbed
`omarchy plugin enable` and flips MISSING → PASS; the
conflicted box produces no offer and the verb refuses
by name; heal-all attempts exactly the three platform
rows of its box, heals two, records the third
skipped-satisfied, and a second heal-all attempts zero;
system rows (rust-toolchain, the pinned Chrome, a
remedyAction-carrying git shape, a conflicted fleet
shape, a manifest-broken shape) all return None from
heal_plan. The aliases regression runs the real
cli-install (above). Panel wiring for heal is asserted
like remedy's.

**Found red on HEAD bytes, repaired here:** the six
update-check tests hardcoded version expectations
relative to installed 0.3.0; the v0.3.1 commit (2f1e427)
bumped the installed version under them, so they failed
on pristine HEAD bytes before this build touched
anything (verified by stash: 6 failures at HEAD, none
of them in code this build changes). Their fixtures are
now version-relative (newer = installed with patch+1,
read from the tree's manifest), which cannot rot at the
next bump. The suite also carries an intermittent
flake that predates this build: in nine full-suite runs
on the final code bytes, two runs failed — one with the
fixture counts off by two PASS→OPTIONAL (consistent
with the fixture's shared loopback listeners racing
across classes, the pre-existing Listener design), one
with two failures whose names were not captured before
the re-run came back green. The other seven runs,
including the tree run, the fresh-clone run, and three
consecutive closing runs, are 56/56 green; no v0.4.0
test class (enablement, heal, aliases) failed in any
run. The flake is recorded here at the same size as the
green claims: the suite is green, and it is not
deterministically green.

**Final bytes:** suite 56/56 green on the tree;
`tests/run-fixture.sh` clean (above). Ship: commit
22d6200 pushed to SoMaCoSF/omarchy-preflight and
verified by ls-remote (`22d62001e0eb…` at refs/heads/
main); a fresh clone of that head runs the suite 56/56
green and the fixture script at EXIT=0. The fleet index
row (somacomarchy-plugins) moves to 0.4.0 in the same
act.

### Honest remainders

- The box is the acceptance authority: the corrected
  enablement and the container heal are proven here
  against the shell's source and stub boxes in its real
  shapes; the founder's next run on the box is the
  device proof, and a box whose shell and file disagree
  will grade UNKNOWN with both readings named rather
  than heal on a guess.
- Heal acts are the fleet's verbs as installed; a verb
  that fails states its exit on the row and in the heal
  output — preflight does not retry, escalate, or fall
  back to a second route inside one heal.
- The CLI v0.2.1 check/update work in the sibling lane
  was not blocked on and is not required here: heal
  prefers each plugin's own verbs and the manager's
  apply, and uses the CLI only when it is already on
  PATH.

## v0.4.1 — the parity flake killed: the serve probe carries the serve's own contract (2026-12-03)

The intermittent flake recorded in the v0.4.0 Tests
section above is closed here. It lived only in
`test_parity_with_skill_checker`: on a fresh clone of
v0.4.0 the 56-test suite passed roughly half of runs,
and every failure was that one test — the skill-side
run exiting 1 with the "Tessera serve answering" row
graded MISSING where the plugin's own run graded PASS
against the same fixture answerer on 127.0.0.1:18765
(the grade diff as reproduced by the fresh-clone
diagnosis crew, 2026-12-03 ~00:38 PT).

### The semantic difference, and the decision

The two serve probes did not mean the same thing by
"answering":

- The plugin's `probe_tessera_serve` (and the skill
  checker's twin) graded a bare TCP connect: if
  anything accepted on the port, PASS.
- The serve's OWN probe — `tessera-panel/bin/
  tessera-probe`, the panel's only source of serve
  truth — defines up as an HTTP answer: it runs
  `curl -sf` on `GET /health` (and reads `/version`
  and `/v1/models` off the same API; its header names
  the serve HTTP API as the contract) and reports
  `server.up: false` when that GET does not succeed.

Decided from that contract, not by preference: **a
listener that accepts and closes is not a serving
Tessera.** tessera-probe would report it down while
preflight graded it PASS — the plugin's probe was the
laxer one, so the plugin's probe is the one that
tightened. Since v0.4.1 `probe_tessera_serve` grades
through `http_health_ok` (bin/preflightlib.py): PASS
requires GET /health to return a success status
(< 400, the curl -sf reading) on the port the port
file names; a connect that yields no HTTP answer —
silent close, an error status, a non-HTTP listener —
grades MISSING with the detail naming that reading.
The skill checker keeps its connect-only probe: that
checker is the design source for the checklist's
shape, not for the serve's semantics, and the serve's
semantics live in the serve's own tree. The one row
where the two implementations now deliberately differ
is this one; on any machine whose tessera port is
either truly served or truly silent their grades
coincide, and where an accept-and-close impostor
holds the port the plugin's MISSING is the true grade
by the serve's own contract.

### The fixture, aligned to the stricter reading

The test fixture's `Listener` (tests/test_preflight.py)
accepted and closed without sending a byte — a fixture
weaker than the contract it was proving, so the serve
row's grade rode on connect/close timing across the
suite's class handoffs. It now answers the way the
services it stands in for answer: the request is read
and a minimal HTTP 200 (`{"status":"ok"}`) is sent.
Two lifecycle hardenings ride with it, same class of
defect: the bind retries over a short window while a
prior class's listener on the same port is still
reaping (instead of silently not owning the port and
trusting the dying answerer), and an abandoned queued
connection (`ConnectionAbortedError` on accept — the
everyday result of a prober that connects and closes
at once) no longer has a path to kill the thread; a
peer reset mid-exchange is swallowed per connection.
`tests/run-fixture.sh`'s listeners got the same
answering shape (they were bind-and-sleep: enough for
a bare connect, not for the HTTP reading); its
documented counts are unchanged (PASS 65 · MISSING 0 ·
OPTIONAL 8 · UNKNOWN 0 · MANUAL 6, EXIT=0).

### Tests (60, tree + fresh clone)

Four new tests in `TestTesseraServeProbe` pin the
tightened semantics against the probe directly: an
HTTP-answering listener grades PASS; the old
accept-and-close answerer grades MISSING; an HTTP 500
answer grades MISSING; a silent port grades MISSING.
Tree suite: 60/60 green. Fresh-clone proof, run after
the ship commit: six consecutive full-suite runs on
fresh clones of the pushed head (33798c7), **6/6
green, 60/60 each** — against a v0.4.0 baseline that
failed roughly one run in two on this same test.

**Ship:** commit 33798c7 pushed to
SoMaCoSF/omarchy-preflight and verified by ls-remote
(`33798c799504…` at refs/heads/main). The fleet index
row (somacomarchy-plugins) moves to 0.4.1 in the same
act — WITNESS's act, not this build's.

### Honest remainders

- The tightening changes one real-box behavior by
  design: a box whose tessera port file names a port
  held by a non-HTTP listener now grades the serve
  MISSING where v0.4.0 graded PASS. That is the
  serve's own probe agreeing, stated here at the same
  size as the change.
- The generic `tcp` probe kind (RYD dashboard, forma
  server) stays connect-only: those services' own
  probes were not read for an HTTP contract in this
  build, and this change does not reach beyond the
  serve row it was diagnosed on.

## v0.4.2 — the Witness channel: the update loop (SOM-DOC-11064, 2026-12-03)

The founder's design, in his words: "create a .md that gets
checked from the preflight update section and it will grab
the .md instruction from you into the conversation box and
issued to the tessera host agent to start setting up
properly — and it will write to the md its responses and i
hit update and it issues his message to you then when i
update it will pull your instruction back into the
conversation again loop." A human-cranked mailbox between
Witness and the on-box Tessera host agent: the .md is the
channel, the preflight Update press is the transport AND
the consent gate. No daemons, no polling.

**The file.** `channel.md` at this repo's root, seeded with
W-001 (a bootstrap: the host agent reports installed fleet
versions, the preflight verdict counts from its last run,
the Tessera serve state, and anything it judges mis-set-up,
in its own words — then awaits W-002). The file is
self-describing: its header states the discipline — turns
as `## WITNESS W-NNN <iso>` answered under
`## TESSERA W-NNN <iso>`, one live instruction at a time,
history append-only, a turn never edited after the other
side has read it. Instructions are Witness-authored
because repo write access is the authentication; the loop
carries instructions and reports and widens no gate — a
box-changing act still rides the operator's own buttons
and taps.

**This side** (`bin/channellib.py`, `bin/preflight-channel
status|sync`):

- *status* — local reads only: the state word
  (awaiting-agent / awaiting-witness / empty / absent),
  the last instruction and answer ids, the unanswered ids,
  and an unpushed-response flag graded against the sync
  clone's origin ref (what the last fetch saw of the
  remote — a committed-but-unpushed answer reads unpushed,
  as it should). `build_status` carries the block as
  `channel`; the State tab's Update section renders the
  channel row (state word + last id + the flag + the last
  sync's push grade) beside a **Sync channel** button.
- *sync* — one crank, in the founder's leg order:
  (a) **push** — turns the local file carries that the
  repo does not (the agent's TESSERA answers) are staged
  into the state dir's sync clone by whole-turn union
  append (never a copy over remote turns, never an edit),
  committed, and pushed with the box's configured git
  credentials as-is. A push the box cannot make grades
  **PUSH-BLOCKED** with the git reason; the response stays
  in the local file and is never claimed sent. Commits use
  the repo's configured identity, or a stated local
  fallback naming the box agent — never the operator's
  name. (b) **pull** — the clone refreshes and its turns
  land in the local file: verbatim when nothing local is
  unpushed, union-append when a blocked push leaves the
  local file ahead, so neither side's turn is ever lost.
  (c) **report** — the standing persists to the state
  dir's `channel-state.json` and prints as one JSON line.
  When an unanswered instruction stands in the local
  file, sync hands it to the conversation panel's channel
  verb (override → sibling tree → PATH; absence stated,
  never fatal) and re-reads the file before stating the
  standing, so the report never lags a crank behind an
  answer the hand-off just wrote.
- `bin/preflight-update` cranks the channel once before
  its check (a step line in its output; the channel's
  grades never block or fail the update's verdict) — so
  the Update press turns the loop even when the plugin
  itself is already current.

**Tests** (`tests/test_channel.py`, 9): the parser and
state words; the status verb (present, absent,
unpushed-after-a-local-answer); and the sync legs against
a scratch bare remote — a pull landing W-002, a push
carrying TESSERA W-001 home (verified in a fresh clone of
the remote), the union case (a local answer and a new
remote instruction in one crank — neither turn lost), and
PUSH-BLOCKED (the sync clone's push target broken while
pulls still work: the grade names it, the remote does not
carry the turn, the local file keeps it, and status still
reads it unpushed). The full round with the conversation
side is proven in that tree's round-trip test and in a
scripted run on this VM (below). Tree suites on the final
bytes: 69/69 (60 main + 9 channel).

### Honest remainders

- QML rendering of the channel row is UNVERIFIED until
  the box, the fleet's standing grade; the row is data
  from the probe and a button on the fleet's existing
  Process pattern.
- One edge, named: if a push is PUSH-BLOCKED and the
  operator then applies a plugin update in the same
  sitting, the install step replaces the tree from the
  repo clone and the tree copy of channel.md loses the
  unpushed turn until the push succeeds — the turn itself
  is NOT lost: it sits committed in the sync clone, the
  next sync pushes from there, and a later pull lands it
  back in the tree copy.
- The sync clone's first `clone_or_pull` can fail a crank
  whose clone is ahead with a blocked push AND behind a
  moved remote (a diverged pull): the crank grades
  PUSH-BLOCKED with the pull error on the record rather
  than forcing anything. Untangling a diverged channel is
  a human's git act, deliberately.

**Ship:** commit 82788d1 pushed to
SoMaCoSF/omarchy-preflight and verified by ls-remote
(`82788d1…` at refs/heads/main). Fresh-clone proof on the
pushed head: 69/69 green. The fleet index row
(somacomarchy-plugins) moves to 0.4.2 in the same act —
WITNESS's act, not this build's.

## v0.4.3 — the Rust toolchain heals; the terminal face is a TUI; the charter stated (2026-12-03)

Founder gates, in order: a prior crew stopped on an
execution-risk flag for this tree; the founder then gave
the explicit go-ahead (2026-12-03 ~02:38 PT: "Go ahead:
build the toolchain heal in the preflight tree"), a scope
note the same hour ("the build is for all the panels —
somacomarchy preflight"), the TUI addition (~03:41 PT:
"the somacomarchy preflight runs in terminal though — but
it should open to interactive tui for it rather than
simply run the checks to stdout"), and the charter line
(~03:49 PT, below).

**The charter.** "Ours is to set up Omarchy to the
Somacomarchy stack." Preflight is the SETUP machine —
stated against the repo-static checkers in the field: it
takes a stock Omarchy install and brings the whole
machine to the Somacomarchy stack (fleet installed and
current, toolchain standing, services seated), for all
panels. Its checks grade the machine for every panel,
not for itself; the toolchain item below is that premise
in one row, and the new TUI's header line states the
premise with the machine's stack-readiness verdict
(meaning-layer law: premise visible, gloss first).

**The toolchain item.** The founder's box had no cargo:
`forma-install` refused "cargo not found on PATH" and the
browser lane graded ABSENT for the same gap, while
Preflight — which had healed Blender onto that box — had
no toolchain item that could act. The seed's
`rust-toolchain` row ("cargo + rustc", toolchains section,
required) now runs a dedicated probe
(`probe: {"kind": "rust-toolchain"}`):

- Resolution is PATH first, then the rustup home
  (`$CARGO_HOME/bin`, else `~/.cargo/bin`) — the probe
  grades the machine, so a toolchain rustup just landed
  is visible to the heal flow's re-grade before any shell
  restart puts it on PATH.
- A PASS states BOTH versions (each binary run with
  `--version`, first lines carried) — never a bare
  checkmark — and stamps `state: "present"`.
- One of the pair missing, or a binary found but not
  answering `--version`, is a partial install: it grades
  MISSING (required class) WITH the reason in the detail
  and stamps `state: "partial"`; neither found stamps
  `"absent"`.
- The item is fleet-wide machine readiness: its remedy
  and source name the dependents the toolchain serves —
  the forma engine build (forma-install), the forma
  geometry lane bridge, the browser-host lane, and
  CLI/engine builds generally — so an absent grade reads
  as a fleet blocker with those names, not as a
  preflight-self complaint.

**The heal, and why this one item earns it.** The
standing boundary (v0.4.0) gives system and toolchain
items no heal actions. That rule was written for
system-scope installs — sudo, package managers,
third-party trees. rustup is USER-scope: it installs
into `~/.cargo` + `~/.rustup` with no sudo and no system
write. That scope difference is the whole argument, and
it is recorded here and at every surface that states the
boundary (the runner's healing comment, the heal verb's
docstring, the panel's header comment and intro text,
the README, the manifest description): `heal_plan`
gains exactly one branch — the toolchain row's id plus
its own probe-stamped absent/partial state — offering
`bin/preflight-rustup` as a computed `healAction` (risk
"sensitive"). No other system or toolchain row can reach
it; the pinned Chrome and everything else keep their
tap-to-run remedies, and a stateless rust row still gets
nothing (the suite's boundary witness now keys on that).

`bin/preflight-rustup` runs the official installer
non-interactively — fetched from https://sh.rustup.rs,
run as `sh <installer> -y --default-toolchain stable`,
default profile (the forma / geometry / browser-host /
CLI builds need full cargo) — and prints one JSON object
with the exit, the output tails, and the manual command
(`curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --default-toolchain stable`).
The flow is the heal lane's own: `bin/preflight-heal`
re-probes fresh, acts once, re-probes, and the row flips
only on the re-grade's evidence (cargo `--version`
answering); the receipt lands as every heal's does (mem
`body.heal`, `remedies.jsonl`, the run's `heals` list in
`last-run.json`). A failed installer leaves the row
absent with the reason — the heal record carries the
installer's error line and the manual command. The heal
fires only on the operator's press (the panel's Heal
button, Heal-all — which now includes this row when it
carries the offer — the CLI's sensitive class, or the
TUI's heal key), never automatically.
`PREFLIGHT_RUSTUP_INSTALLER` is the fixture seam (a local
script instead of the download); `PREFLIGHT_RUSTUP_URL`
overrides the fetch URL.

**Parity, honestly restated.** The skill checker
(`omarchy-preflight` skill) probes PATH only. The
plugin's probe deliberately diverges (rustup home, both
versions, the heal), so the rust row joins the
plugin-only modulo in both parity tests
(`NEW_LABELS`/`NEW_IDS`), with the skill's copy of the
row dropped from the comparison as well. On this VM the
divergence is live: the skill grades the row MISSING
(this shell's PATH has no cargo) while the plugin grades
it PASS via `~/.cargo/bin`, where a working toolchain
stands.

**The terminal face is a TUI.** `bin/preflight-run` on an
interactive terminal (stdin and stdout both TTYs, no
`--json`, `TERM` present, `PREFLIGHT_NO_TUI` unset) opens
`bin/preflighttui.py` instead of printing: the premise
header with the stack-readiness verdict, check items as
navigable rows with their grades (j/k and the arrow keys
move), `h` heals the selected row through the same
`bin/preflight-heal` verb with the same receipts and the
row re-grades in place, `r` re-checks in place, `u` opens
the update/channel section (this plugin's update standing
per SOM-DOC-11016 and the channel's state, read-only),
`q` quits with the run's exit code. The core
(render/press) is pure text, driven directly by the
tests; the shell under it is a curses-free raw-terminal
loop. When NOT a TTY — piped, scripted, the channel
machinery — the stdout contract is unchanged, byte for
byte: nothing in the TUI module is imported on that path,
and the branch predicate is itself under test.

**Fixtures.** PATH-without-cargo grades absent with the
heal offered; a stub installer landing a fake cargo that
answers `--version` flips the row to PASS on re-grade
(heals list + `remedies.jsonl` receipts asserted, second
heal refuses already-satisfied); a failing installer
keeps it absent with the installer's error line and the
manual command in the record; partial and silent-binary
states grade absent with their reasons; the heal-all
witness now expects the toolchain row among the offered
(4 attempted, 3 healed); the fixture box's cargo stub
answers `--version` so the clean-79 run stays clean; the
TUI renders rows from a fixture check set, a heal
keypress routes to the stub heal and re-grades in place,
and a PTY end-to-end run opens the TUI (premise header,
toolchain row, heal tag; the text header never prints)
and quits on `q` with the run's exit code. Tree suite:
84/84 green (75 main + 9 channel).

**Ship:** v0.4.3 pushed to SoMaCoSF/omarchy-preflight
(`85eefd5…` at refs/heads/main, verified by ls-remote).
Fresh-clone proof on the pushed head: 84/84 green. The
fleet index row (somacomarchy-plugins) moves to 0.4.3 in
the same act — WITNESS's act, not this build's.

## v0.4.4 — install requirements: a panel's internal installs are Preflight's (2026-12-03)

Founder order (2026-12-03 ~04:18 PT): the geometry
lane's install requirement "needs to be handled by the
preflight" — with his addendum the same minute that the
panel is still borked, i.e. the requirement cannot wait
for the panel: Preflight owns the fleet's install
requirements. The premise is the charter's: Preflight
is the setup machine, and a panel's internal installs
are machine requirements, graded and healed like the
toolchain.

**The two requirement rows.** Forma's two internal
installs join the seed (state section, required class):

- `forma-install` (the engine row, re-graded): its
  probe kind becomes `forma-probe` (surface `engine`).
- `forma-geometry-bridge` (new): probe kind
  `forma-probe`, surface `geometry` — the OpenGeometry
  kernel lane's bridge (forma v0.4.0, SOM-DOC-10902 /
  SOM-DOC-10905).

**The grading source.** Both rows grade from FORMA'S
OWN PROBE: `bin/forma-probe` in the installed forma
tree is run once per run (cached on the run context)
and its `install` / `kernel` blocks are read —
installed, pin against the `pinTarget` the probe
itself targets, `pinCurrent`, version / crateVersion,
builtAt. Presence is never re-derived from files: the
pre-v0.4.4 engine probe read `install.json` and the
bin dir itself and graded OPTIONAL, and that grading
is superseded (the `forma-install` probe kind stays
registered for operator overrides written against
it). The kernel standing is the probe's receipt +
bridge-binary reading; the receipt behind it is
written by `bin/forma-kernel-install` only after its
unit-box smoke derives a unit box to volume 1.0, so
an installed grade carries the smoke's verdict with
it — a one-shot derivation lane is not polled live.
Grades: present at the pin → PASS with version and
pin stated; not installed → MISSING (state `absent`,
the dependent named: the eval/geometry/blender lanes
for the engine, the geometry lane for the bridge);
installed at another pin → MISSING (state
`stale-pin`, both pins named). The forma plugin
itself absent grades OPTIONAL — the fleet rows own
the plugin's installation, and the requirement binds
when the panel is part of the stack. A probe that
cannot answer grades UNKNOWN with the reason.

**The heals.** On the operator's press, the heal runs
the plugin's OWN install verb — `bin/forma-install`
for the engine, `bin/forma-kernel-install` for the
bridge — computed by `heal_plan` from the probe's
stamped states (absent / stale-pin), receipted like
every heal (mem record, remedies.jsonl, the run's
heals list), and the row flips only on the heal
flow's re-probe of `bin/forma-probe`. The engine
row's declared `remedyAction` (v0.2.0) is superseded
by the computed heal — the same verb through the heal
lane's receipts — and leaves the seed and REMEDY_IDS;
the stripped-seed digest is re-pinned at the v0.4.4
bytes with the change recorded at the pin.

**The toolchain block.** Both install verbs are cargo
builds, so a Rust toolchain that is not standing
blocks the heal: `heal_block` (reading the same
toolchain truth the toolchain probe grades from, via
the factored `_toolchain_found`) names the block and
the order on the row — heal the toolchain row
(rust-toolchain) first, then this row — and
`attach_heal_offers` stamps `healBlocked`
(`blockedBy: rust-toolchain`) instead of an offer.
The heal verb's refusal names the block; the panel
shows the blocked reason where the heal button would
be; the TUI carries the tag on the row and states the
block on `h`. The order is stated, never resolved by
silently chaining the toolchain heal.

**The pattern, recorded as pattern.** A plugin
declares internal installs; Preflight grades them
from the plugin's probe and heals them through the
plugin's own install verbs. V1 implements forma's
two only — another plugin's installs join by the same
shape when its probe can state them, not by new
machinery here.

**Fixtures.** TestFormaRequirements (13 tests): a
stub forma tree whose `bin/forma-probe` cats a canned
standing — present (version + pin stated), absent
(the dependent named), stale-pin (both pins named),
plugin-absent OPTIONAL, unreadable-probe UNKNOWN;
heal offers naming forma's own verbs; the toolchain
block (no offer, `healBlocked` stamped, the heal verb
refusing by name with the order); both heal flows
flipping on the re-probe with the heal receipts
landed (heals list + remedies.jsonl), a second press
refusing already-satisfied; a failing install verb
carrying its error line in the heal's stderr tail.
The fake-box fixture (build_fixture + run-fixture.sh)
gains the forma-probe stub: the run is 80 items,
PASS 66 · OPTIONAL 8 · MANUAL 6, exit 0. Parity with
the skill checker is asserted modulo both forma rows
(V044_LABELS / V044_IDS): the engine row's probes
deliberately diverge (the skill grades from the
receipt file), and the geometry row is the plugin's
alone — the rust row's v0.4.3 modulo treatment. The
TUI gains the blocked-row render + `h` tests. Suite:
98/98 in tree (89 preflight + 9 channel; was 84).

**Ship:** v0.4.4 pushed to SoMaCoSF/omarchy-preflight
(`b34b451` at refs/heads/main, verified by ls-remote).
Fresh-clone proof on the pushed head: 98/98 green
(89 preflight + 9 channel). The fleet index row
(somacomarchy-plugins) moves to 0.4.4 in the same
act — WITNESS's act, not this build's.

## v0.4.5 — the active log; the surface-critical heal gate (2026-12-03)

Two builds land together under this version. The first
is the streamed-remedies follow-on (the Log tab, the
verbs' `--stream` mode, direct argv for the non-sudo
class, the terminal route stated for the sudo class);
its record is the README's "The active log (v0.4.5)"
section and the Panel.qml / preflight-remedy /
preflight-heal diffs. This section records the second:
the heal-closes-the-panel defect and its gate.

### The defect (founder box evidence, 2026-12-03 ~04:29 PT)

"i click heal and it closes." The founder pressed Heal
(the Heal-all button showed "Healing...", so the act
fired) and the panel surface — hosted in the container —
vanished. The mechanism, traced end to end in the
shipped bytes and reproduced at the computation layer
before the fix:

1. `heal_plan` computed an update offer for ANY stale
   fleet row — including `somacomarchy.preflight`
   itself. There was no self-exclusion anywhere: not in
   heal_plan, not in bin/preflight-heal, not in
   Panel.qml. On the founder's box the index had just
   moved to preflight 0.4.4 while his installed panel
   was 0.4.3, so his own `:update` row (state
   `available`) carried the offer, and Heal-all — which
   snapshots every row carrying a healAction — attempted
   it.
2. The act is the plugin's own update verb
   (`_update_act` resolves `bin/preflight-update`), and
   that verb, in order: snapshots the installed tree,
   `shutil.rmtree`s it — the very tree the running
   Panel.qml was loaded from — copies the new tree in,
   runs `omarchy-shell shell rescanPlugins`, then
   `omarchy plugin enable somacomarchy.preflight`.
3. The rescan makes the shell reload the plugin (the
   journal line the forma defect produced: "Local
   plugin changed, reloading: <id>"). The reload
   destroys the container-hosted surface and does not
   re-summon it; the heal Process belonged to the
   destroyed Panel.qml, so the heal's own result display
   died with it. The heal itself completes (it patches
   last-run.json from its own process) — the operator
   just never sees it land.

Ranked alternatives, from the code: another plugin's
update or enable rescans/reloads only that plugin and
cannot destroy this surface; the QML Process lifecycle
has no scene-teardown path; no host contract closes a
surface on a child spawn. The container's update route
is the same mechanism one level up — it did not fire
that night (the container was current), but a
container-hosted panel pressing it would close
identically, so the gate covers it too.

Box-side conviction, for the record: the shell journal
at the close would carry "Local plugin changed,
reloading: somacomarchy.preflight", and the heal would
be recorded in the preflight state dir's remedies.jsonl
under the id `fleet-plugins:somacomarchy.preflight:update`.
The rig cannot reproduce the shell's reload semantics;
the mechanism is proven in code instead — the pre-fix
`heal_plan` returns the self-update offer for all three
own-plugin row shapes (asserted in the regression
test's fixture, and demonstrated live against the
pre-fix lib during the audit).

### The fix (the gate)

A heal act must never close the surface that pressed
it. The gate lives where the boundary already lives —
`heal_plan` / `heal_block` in bin/preflightlib.py, the
single computation the panel, the TUI, the heal verb
and heal-all all read — so no Panel.qml change was
needed (the v0.4.4 healBlocked rendering is generic):

- `heal_plan` returns no offer for any fleet row of
  PLUGIN_ID itself, and `update_offer` returns none
  for CONTAINER_ID. Other plugins' heals are
  unchanged; the container's install and plain-enable
  routes (which cannot fire while it hosts the panel)
  stay offered.
- `_surface_critical_block` names the gate on the row:
  own-plugin rows carry `healBlocked`
  {blockedBy: "self-reload"} pointing at the State
  tab's Update button; the container's update route
  carries {blockedBy: "host-reload"} pointing at the
  container's own surface or the CLI. The block is
  scoped to exactly the states that would otherwise
  carry an offer; a satisfied row is never blocked.
- bin/preflight-heal checks the block BEFORE its
  already-satisfied branch, so a PASS-with-drift gated
  row refuses "not-healable" naming the gate (rc 2)
  instead of the misleading "already satisfied".
- Heal-all attempts only healAction rows, so gated
  rows are excluded by construction.

Two pre-existing tests asserted the retired behavior
and were rewritten to the gated contract:
`test_stale_container_heals_to_current` (now
`test_stale_container_is_gated_not_healed` — same
founder-named fixture box; grading unchanged, offer
gone, verb refuses by name, nothing installed, nothing
recorded) and the heal-all boundary test (the container
row leaves the offered/attempted/healed sets and keeps
its gate in the saved run). New
TestSurfaceCriticalHealGate (7 tests) pins the gate's
shape, its scoping, and the heal-all exclusion.


## v0.4.5 — streamed remedies and heals, the active Log tab
(Founder order 2026-12-03 ~04:28 PT: the giant red
install buttons all failed and there was no log to see
why. Diagnosis carried from the v0.4.4 build: ten seed
remedyActions were argv headed by `xdg-terminal-exec`;
the remedy verb returned on terminal SPAWN, not
completion, so remedies re-graded before anything
installed and failures never reached the panel;
Panel.qml collected act output with StdioCollector
waitForEnd — no streaming, no log surface.)

- **Streaming shape.** `preflightlib.run_action_stream`
  runs the act with two reader threads and emits every
  stdout/stderr line the moment it arrives, returning
  the same result shape as `run_action` (a verb that
  cannot start emits its failure as a stderr line and
  exits null). `bin/preflight-remedy --stream` and
  `bin/preflight-heal --stream` print NDJSON: a
  `start` event (id, label, route, argv), one `line`
  event per act line (plus `note` events for the
  terminal-route statements), a `result` event per
  heal under `--all-platform`, and the plain result
  object last, additive `"route"` + `"streamed": true`.
  Plain (non-stream) output is unchanged apart from the
  additive `route` field. The panel invokes the verbs
  with `--stream` and reads them with SplitParser: the
  press switches to the new **Log tab** (sixth tab),
  the running act's title and live output ride at the
  top, the panel's run/update lines accumulate behind
  it, and one receipt line lands per act as it
  completes or fails. Busy buttons name the act
  ("Running: <label>…", "Healing: <label>…"). A remedy
  or heal pressed while any act runs is **refused in
  the log** ("refused: … — not queued"), never queued.
- **Per-class routing.** `preflightlib.action_route`
  names the class from the argv head: headed by
  `xdg-terminal-exec` = terminal, anything else =
  direct. Direct acts execute through the panel's own
  machinery with no terminal anywhere. The Chrome row's
  remedy is the first of them: its verb is now the bare
  `npx -y @puppeteer/browsers install chrome@157.0.8103.78`
  argv (it never needed a TTY), with the note rewritten
  to say so. The sudo class — the nine pacman items
  (git, the SQLite module and CLI, jq, node, flock,
  ffmpeg, Blender, the capture route) — keeps its
  terminal route for the sudo prompt, stated honestly:
  the log shows the spawn and says completion is
  verified by the re-grade, the row note says the same,
  and a terminal spawn that itself fails is named in
  the log and on the row ("the terminal spawn itself
  failed (launcher exit N)"). The re-grade happens on
  process **exit**, never on spawn; a failed act leaves
  its row MISSING with the failure stated.
  (checks.json remedyActions are stripped before the
  seed digest hash — REMEDY_IDS and the seed digest are
  unchanged by the verb swap.)
- **Fixture evidence** (tests/test_preflight.py,
  TestStreamedActs, 8 tests). A stub remedy streaming
  two stdout lines and one stderr line around a 1.6 s
  sleep: the test reads the NDJSON **while the verb is
  still running** — line-one is asserted present with
  `proc.poll() is None` (the mid-run assertion), then
  the full line order, the exit code, and the
  MISSING → PASS flip. A failing remedy (exit 3) lands
  its error line in the stream, the row stays MISSING,
  and the persisted remedies.jsonl record carries the
  exit. A terminal-route remedy states its route,
  shows the spawn, and grades honestly MISSING after;
  a spawn failure (the stub launcher exits 1) is named
  in the stream and the result's action error. The
  Chrome-class remedy runs with a PATH containing **no
  terminal binary at all** and flips. A heal streams
  the same way (start event, mid-run line, healed
  result, last-run patched). A seed test pins the
  routing: exactly the nine sudo ids stay terminal, the
  Chrome verb is the exact npx argv, every other seed
  remedy is direct. A panel test pins the wiring:
  SplitParser on all three act processes, no
  waitForEnd, the double-press refusal text, and the
  QML load gate stays green on the edited Panel.qml.
- **Also in this version:** the surface-critical heal
  gate landed in this tree ahead of the version bump —
  Preflight's own rows and the hosting container's rows
  never heal from this panel (`healBlocked`
  self-reload / host-reload, with the CLI named as the
  route), proven by TestSurfaceCriticalHealGate.

Suite: 114/114 in tree (104 preflight + 9 channel +
1 QML load gate). Fresh-clone proof on the pushed head
follows in the ship receipt below.

## QML load gate (fleet law, 2026-12-03)

- **The gate.** Founder order, 2026-12-03 ~04:28 PT:
  every panel ships with a load gate, after
  somacomarchy.forma's panel failed to launch on the
  founder's box for a type-mismatched QML initializer no
  structural test could see (forma 0.4.3 proved the
  pattern). `tests/qml_load_gate.py` loads Panel.qml,
  Service.qml and Content.qml under a real Qt6 runtime
  — the fleet qml-rig's venv, stubs and registered
  types, the surfaces' own processes running against a
  fixture HOME — captures every Qt warning, and fails
  on any invalid-assignment warning or any surface that
  errors or fails to create.
  `tests/test_preflight_qml_gate.py` drives it from the
  suite (stated skip when no rig is reachable, the
  fleet discipline).
- **Result.** Run against this tree's current bytes
  (the v0.4.4+ in-flight build): PASS — all three
  surfaces created, zero component errors, zero
  invalid assignments, no warnings beyond the rig
  stub's own notices. No defect found; no QML changed.
  The gate files ride this tree's next ship; the
  version that carries them is that build's to name.
- **Grades, honestly.** The gate proves the surfaces
  INSTANTIATE under a real Qt runtime; layout, look
  and feel on the device remain the founder's box
  grade, as every wave before.

Ship receipt (v0.4.5): feature commit `1f29240` on
SoMaCoSF/omarchy-preflight main, verified by ls-remote.
In-tree proof on the shipped bytes: 114/114 green
(test_preflight + test_channel + the QML load gate;
98 at v0.4.4 — the delta is the gate's 7, the
streaming build's tests, and the gate module), and
the fake-box fixture run green (80 items, PASS 66 ·
OPTIONAL 8 · MANUAL 6, exit 0). Fresh-clone proof:
NOT RUN — the clone's content failed an
execution-risk check on this VM and running its
suite is barred without the founder's explicit
go-ahead for that copy (the same flag the founder
cleared for this tree on 2026-12-03); the clone was
removed untested. The fleet index row
(somacomarchy-plugins) moves to 0.4.5 — WITNESS's
act, not this build's.

## v0.4.6 — the estate CLI kit is required kit (2026-12-03)

Founder order, 2026-12-03 ~04:33 PT: "ffmpeg and all
the clis aren't being installed — we haven't installed
vercel, gh — the preflight check is completely
lacking." The box lacks the estate's working CLIs and
Preflight neither graded them as required kit nor
healed them.

**The audit (seed, before this build).** git: graded,
required, `which` + `--version`, remedy the sudo-class
terminal route (`xdg-terminal-exec -- sudo pacman -S
git`). jq: the same shape, required. sqlite3 module:
required (python-module probe), terminal remedy;
sqlite3 CLI: optional by design (human inspection of
mem.db only — the module is the store's dependency).
node: optional, terminal remedy. flock: optional (the
seat launcher degrades gracefully without it),
terminal remedy. ffmpeg: graded but **optional**,
terminal remedy. blender: optional by design (its
absence is a graded state for the forma geometry
path), terminal remedy. gh: **no presence check** —
the seed carried only `gh-auth` (optional), grading
the auth state of a binary nothing proved exists.
vercel: **not checked at all**. On remedy routing
under the v0.4.5 streamed machinery: every
distro-package route above is sudo-class, so the
terminal is the honest route and stays (the spawn and
the returning re-grade stream to the Log tab); the
set's one non-sudo remedy, the pinned Chrome's `npx`,
already runs direct — no non-sudo act depends on
`xdg-terminal-exec`.

**What was added / promoted.**

- `gh` (new seed item, tools, required): `which`
  probe + `--version`; remedyAction the terminal
  route to `sudo pacman -S github-cli` with the
  standing terminal note; the remedy names what its
  absence blocks — repo work and releases (the
  private anime repo, API checks, release
  verification). `gh-auth` keeps its optional auth
  grading below it.
- `vercel` (new seed item, tools, required): a
  dedicated probe kind (`vercel`, in the runner's
  closed vocabulary and the manifest note). It grades
  from PATH + the `--version` answer and stamps
  `present` / `partial` / `absent`: a vercel-named
  binary that does not answer `--version` is not the
  CLI (this VM's connector shim is the standing
  example — it rejects `--version` outright) and
  grades partial, never PASS. The install is
  user-scope npm, so heal_plan gains the third named
  exception on the toolchain's precedent: states
  absent/partial carry a computed heal whose act is
  the new `bin/preflight-vercel` (`npm install -g
  vercel`, one JSON object, the manual command stated
  on failure), flipping only on the heal flow's
  re-probe. A node or npm that does not stand BLOCKS
  the offer: `_vercel_block` names the missing half
  (blockedBy node / npm) and the order on the row —
  the forma cargo block's discipline, never a silent
  chain; the heal verb refuses by name (rc 2) with the
  block's words. The remedy names what its absence
  blocks: deploys.
- `ffmpeg`: gradeClass optional → required; remedy
  rewritten to name what it blocks (renders and
  motions — explainer MP4/GIF encoding, imbue-media's
  FFmpeg binding). Its terminal remedy is unchanged.
- The kit on the panel's face: gh and vercel join
  Core CLI tools beside git/jq/node; ffmpeg stays in
  Toolchains, promoted. Each kit row names its
  dependents, so the sections read as one kit — every
  estate CLI with its state, a missing one naming
  what it blocks. No Panel.qml or TUI change was
  needed: the healBlocked rendering (v0.4.4+) is
  generic over blockedBy.

**Seed discipline.** Items 51 → 53; the stripped-seed
digest is re-pinned at the v0.4.6 bytes with the
change recorded at the pin; REMEDY_IDS gains `gh`
(vercel declares no remedyAction — its install is the
computed heal). Parity: the two new rows are
plugin-only (the skill checker carries neither), so
they join the modulo as V046_LABELS / V046_IDS — the
v0.1.1 mechanism. One runner-spelling note: the node
item's label is the bare word "node", and the
manifest-shape test keeps item labels out of the
runner, so the heal table's node/npm reading spells
the binary's name in two parts and keys its reading
as a tuple — machinery vocabulary, not item text.

**Fixtures.** TestToolchainKit (11 tests) over stub
PATHs: the seed's kit shape (gh required + terminal
verb + blocks named; vercel required, dedicated
probe, no remedyAction, deploys named; ffmpeg
required, blocks named); gh absent → MISSING /
present → PASS with version; vercel absent →
`absent`, answering → PASS with version stated,
silent binary → `partial` with "not the Vercel CLI";
the heal offered when node+npm stand (verb =
bin/preflight-vercel), blocked naming node when node
does not answer, blocked naming npm when node stands
and npm does not; the heal flow through the real
verbs with a stub npm (its `install -g` drops a
vercel stub on PATH) flipping the row to PASS with
the run's heals list + remedies.jsonl receipts; and
the heal verb's rc-2 refusal naming the node block.
The fake-box fixture gains gh/vercel stubs (82 items,
PASS 68 · OPTIONAL 8 · MANUAL 6); run-fixture.sh
mirrors both. One v0.4.5 fixture race fixed on the
way through: the streamed-acts stub wrote its stdout
and stderr lines in the same instant and the merge —
arrival-ordered across streams by design — could
interleave them either way under load; the stub now
separates the pair, so the expected order is the
written order deterministically (the mid-run liveness
assertion is untouched).

**The QML load gate rides this ship.** The fleet-gate
crew's `tests/qml_load_gate.py` +
`tests/test_preflight_qml_gate.py` stood untracked in
this tree through v0.4.5 (the published suite was 113
without the gate test; the in-tree suite 114 with
it). They are committed as part of this ship, so the
published suite now carries the gate: in-tree proof
below counts them in.

Ship receipt (v0.4.6): feature commit `f9748c4` on
SoMaCoSF/omarchy-preflight main, verified by ls-remote.
In-tree proof on the shipped bytes: 125/125 green
(test_preflight + test_channel + the QML load gate —
114 at v0.4.5; the delta is the gate test's presence
in the count plus TestToolchainKit's 11), and the
fake-box fixture green in both forms (the suite's
FixtureCase and tests/run-fixture.sh: 82 items, PASS
68 · OPTIONAL 8 · MANUAL 6, exit 0). Fresh-clone
proof: RUN this time (no execution-risk flag fired) —
a clone of the pushed head at /tmp ran the suite
green on three consecutive runs (125, OK, 1 stated
skip: the QML load gate, whose rig is a sibling tree
a /tmp clone cannot reach — its stated skip, the
fleet discipline) and its fixture green; one earlier
clone run under load showed a single failure that
did not recur and was not identified before it
cleared. The clone was removed after the proof. The
fleet index row (somacomarchy-plugins) moves to
0.4.6 — WITNESS's act, not this build's. Left
untracked in the tree, not this ship's: another
crew's tests/test_harness_kit.py, landed mid-build —
its two harness-driver failures are that crew's to
answer.

## v0.4.7 — forma's internal installs grade the full state machine (2026-12-03)

Founder evidence (2026-12-03 ~05:58 PT): his Preflight
Results still showed the forma rows graded the old way —
"Forma engine install: the engine is not built yet" as
OPTIONAL and forma-mcp as the run's one MISSING — from a
run timestamped before the engine was installed on the
box. The v0.4.4 rows graded only the standing forma's
probe reported (installed, at which pin); the probe
itself had since grown the install STATE as data
(forma v0.4.7: `install` / `kernel` blocks carry state
in absent / installing / installed / failed, with since
and the failure record's error), and forma-mcp still
graded from this checker's own read of the binary's
presence. This build grades the state machine, from
forma's own probe, for all three rows.

**The grading map** (`probe_forma_probe`, one function
for the three rows; the geometry row reads the kernel
block, the engine and forma-mcp rows the install block
— forma-mcp's item gains `probe.product`, naming the
one product of the engine build the row speaks for,
since one cargo build produces forma, forma-mcp and
forma-server together):

- **installed** at the probe's own pinTarget → PASS
  (state `present`), version and pin stated — the
  v0.4.4 grades, unchanged. Installed at another pin
  → MISSING (state `stale-pin`, both pins named).
- **installing** → the INSTALLING grade: a new word in
  the run's vocabulary (the `GRADES` tuple, the counts
  lines, the panel's grade color — the live gold — and
  its counts order), neither PASS nor MISSING, and the
  row offers NO remedy of any kind: no remedy text, no
  remedyAction (suppressed on the row — `result()`
  copies the item's by default, so forma-mcp's declared
  action is explicitly nulled), no heal offer and no
  heal block (`heal_plan` / `heal_block` match only
  absent / stale-pin / failed). Offering Install during
  an install is the blind act this state replaces.
- **Staleness, graded here as the probe's own comment
  assigns it** ("a marker is 'installing' however old
  it is — staleness grading is the consumer's"): a
  marker older than `INSTALLING_FRESH_SECONDS` (3600 —
  a cargo build of either install is a minutes-long
  act; the kernel bridge's build measured 3m06s on the
  harvest VM), or carrying no readable start, grades
  UNKNOWN with the age stated — never a stale
  in-flight claim presented as current.
- **failed** → MISSING (state `failed`), the failure
  record's error quoted verbatim in the detail (the
  fixture quotes the founder box's own 2026-12-03
  ~05:05 PT line: the cargo-not-found refusal). The
  heal offers forma's own install verb again, like
  absent — `heal_plan` and `heal_block` gain `failed`
  in their state sets, so the toolchain block covers
  it with the order stated, never a chain.
- **absent** → MISSING (state `absent`), the dependent
  named — unchanged. The forma plugin itself absent
  still grades OPTIONAL (the fleet rows own the
  plugin's installation), and a probe that cannot
  answer still grades UNKNOWN with the reason.

A block from a pre-state probe answer (no `state`
field) derives its state from the standing it carries
— installed, else absent — the facts the v0.4.4
grading read, so an older forma still grades. A state
word this grading does not know grades UNKNOWN, named.
The forma-server row is untouched: a service state,
not an install state, graded by its own live check.

**Seed.** forma-mcp's probe kind becomes `forma-probe`
(surface engine, product forma-mcp) and its source
states the probe grading; the engine and bridge rows'
sources state the state machine; the manifest note's
forma-probe sentence grows the v0.4.7 clause. No item
added or removed, no remedyAction touched (forma-mcp
keeps its declared action — it stands on every state
except installing and the ungraded reads, where the
row suppresses it); the stripped-seed digest is
re-pinned at the v0.4.7 bytes with the change recorded
at the pin. The retired `forma-mcp` probe kind stays
registered for operator overrides, beside the retired
`forma-install` kind — its function's docstring now
says so.

**The generalization stays the v0.4.4 pattern** — a
plugin declares internal installs; Preflight grades
them from the plugin's probe and heals them through
the plugin's own install verbs — with forma's three
rows (the engine, the bridge, and now forma-mcp riding
the engine's block) its only instances. What this
build adds to the pattern is the grading contract for
any future instance: a probe that states its installs
as data gets the full state machine, including the
in-flight grade with remedies suppressed and the
freshness bound on transient claims.

**Fixtures.** TestFormaRequirements grows 12 tests
(25 in the class): installing on all three rows (the
engine's counts land as {INSTALLING: 1} through the
real run verb, the row carrying neither healAction nor
healBlocked; forma-mcp's declared remedyAction proven
suppressed on the row); the stale marker (3 h old →
UNKNOWN, the age in the detail, "not graded as
current"); the marker with no readable start; failed
on all three rows with the record's error verbatim;
failed healing like absent (offer named, toolchain
block stated without it); forma-mcp across present /
absent / stale-pin / failed from the install block;
an unknown state word grading UNKNOWN. The class's
canned standing now carries the state fields (derived
from the modelled standing when an override does not
name one), and the fake-box fixture's forma-probe stub
speaks the current contract — the fixture run is
unchanged: 82 items, PASS 68 · OPTIONAL 8 · MANUAL 6,
exit 0, its counts line now carrying INSTALLING 0.
In-tree proof on the shipped bytes: 141/141 green
(test_preflight 127, test_channel 9, test_harness_kit
4, the QML load gate 1 — the gate green on the edited
Panel.qml / Content.qml). QML rendering on the
founder's box remains the acceptance grade, as every
wave.

Ship receipt (v0.4.7): feature commit `e1d54ef` on
SoMaCoSF/omarchy-preflight main, verified by ls-remote.
Fresh-clone proof RUN on the pushed head: a clone
beside the qml-rig (so the load gate executes rather
than stating its skip) ran 141/141 green, zero skips,
and its fake-box fixture green (82 items, PASS 68 ·
OPTIONAL 8 · MANUAL 6, exit 0); the clone was removed
after the proof. The fleet index row
(somacomarchy-plugins) moves to 0.4.7 — WITNESS's act,
not this build's.

## v0.5.0 — the pathing suite + boot standing (SOM-DOC-11144)

The bring-up harness gains the cross-box pathing test as a
first-class check group: section 11, one generator item
(`pathing-suite`, probe kind `pathing`), eight graded
lines from `bin/pathinglib.py` — tailnet legs, Rex server
readiness, the Windows attach (CLIENT-ONLY by
construction, graded from the founder's `rex -S omen-02
ls` receipt, never faked), the portal doors (loopback /
Serve / LAN 403-without-key, 200-with; the key fetched at
run time and never printed or stored), the model lane,
through Rex to the model (the ask runs inside a probe
session's terminal block; the reply is read from its
output file; the session is destroyed and the count
verified restored), the standup/logging witness, and the
panel summon path (the 11120 pattern via the Rex
terminal). Two grade words join the vocabulary: FAIL
(counts toward NOT READY and the run exit) and
CLIENT-ONLY. A leg whose surface cannot run grades
UNKNOWN with its reason (the suite's UNAVAILABLE);
no leg is ever silently dropped.

Every run persists its scorecard (pathing-last.json,
pathing-runs.jsonl), carries a compare block against the
previous scorecard (the reboot scorecard), and writes
kind `pathing` to imbuuid-mem (check-then-add through
mem-kind, the 11142 precedent). `bin/preflight-pathing`
runs it standalone. Overall: GREEN iff all legs pass;
BOX-GREEN iff every box-gradable leg passes and the only
non-pass lines are CLIENT-ONLY, named beside it; NOT
GREEN otherwise, legs named.

`bin/preflight-boot` is the boot standing: the systemd
user unit `somacomarchy-preflight-boot.service` runs it
at graphical-session start — bounded settle (240s
budget, 5s polls) for Rex / tessera / web, the FULL
harness, then Preflight's SOM-DOC-11143 standup landed
in standup.json + a kind `standup` mem record, where
Main reads standing. The runner observes and reports
only. Full record: BUILD-NOTE-11144.md.

Live on OMEN-02 (2026-12-07): the suite grades BOX-GREEN
(7 PASS + the CLIENT-ONLY line), the compare block named
the two legs the first live run's own bugs had failed
(doors, rex-model — both fixed and fenced); the boot
unit exercised from cold: Result=success, the standup in
mem (7cc11b6a-…) and in Main's feed; the full run's own
verdict stands NOT READY on two pre-existing MISSING
items (vercel, forma-geometry-bridge), printed beside
the pathing standing, neither laundered. Suites: 161/161
green on the VM on final bytes; the box's installed tree
shows only the four parity/environment failures proven
identical on the pristine 0.4.7 tree. Ship: feature
`93b837a`, fixes `f0acd42` / `03bbff5` / `1b098f2` /
`df8f387` on SoMaCoSF/omarchy-preflight main; installed
sha-verified 44/44; update-check current; fleet index
row to 0.5.0 (WITNESS's act in the registry drafts).

## v0.5.1 — the widgets row joins the fleet state table (SOM-DOC-11166)

The fleet completion pass (SOM-DOC-11166) found the widgets
plugin's state-dir, update-check and snapshot rows grading
UNKNOWN: `FLEET_STATE_LEAVES` in `bin/preflightlib.py` carried
no row for `somacomarchy.widgets`, and the table's own doctrine
is that a missing row grades UNKNOWN and names the ask. The row
now stands — leaf `widgets`, mirroring `widgetslib.state_dir`
with its `$WIDGETS_STATE_DIR` env seam in `_ENV_LEAVES` — and
the three rows grade from the plugin's own state dir. No check
item, grade word or verdict math changes; coverage only.
