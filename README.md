<!--
  Ghost Catalog
  SOM-DOC-11044-v1.0.0
  somacomarchy.preflight — the fleet box checker as an Omarchy
  plugin: the checklist as a shipped JSON manifest, a checkbox
  selector, and a manifest anyone can edit from the panel.
  Design source: the omarchy-preflight skill (SOM-DOC-11036).
-->

# Preflight

The fleet box checker, as a panel. It grades everything a
somacomarchy fleet box needs — shell and compositor, core CLI
tools, toolchains and the GPU lane, the capture stack, the
Tessera serve stack, the fleet plugins against the fleet index,
state and data, loopback services, MCP servers, and the manual
checks no script may grade — and prints PASS / MISSING /
OPTIONAL / UNKNOWN / MANUAL with the remedy for every miss.

A run changes nothing on the box: no installs, no writes
outside its own state dir, no service starts. A check that
could not run reports UNKNOWN and says why.

## Remedy actions

A remedy is prose until the manifest entry declares a
`remedyAction`: `{verb, label, risk, note}`, where `verb` is
an argv array (never a shell string) and `risk` is `act` (a
bounded fleet verb: a serve start, a fetch, a directory
creation) or `sensitive` (the install class: package installs
and plugin/engine installers). The Results tab shows the
action's button on any graded-not-PASS row whose entry
declares one — sensitive buttons render distinct, and the
human's tap is the authorization. `bin/preflight-remedy
<check-id>` is the only execution path: it re-reads the entry
from the manifest in force (the panel passes an id, never a
command), grades the check fresh, refuses when it already
reads PASS (`--force` overrides), runs the declared argv
once with no shell, re-grades, and prints one JSON object
with before -> after. Entries whose remedy is genuinely
manual — intake, an interactive login, installing Omarchy
itself — declare no action and show no button; their prose
stays. Agent invocation of a remedy rides the somacomarchy
CLI's sensitive class (SOM-DOC-11051), refused there without
its human-present discipline; the panel offers no agent path
of its own.

## The active log (v0.4.5)

Remedies and heals run streamed. The panel invokes the
verbs with `--stream`: the act's stdout/stderr arrive line
by line (NDJSON events over the same verbs) and land in the
panel's **Log tab** as they happen — the running act's live
output at the top, the panel's run log behind it, and one
receipt line per act as it completes or fails. The re-grade
happens when the act's process **exits**, never when a
launcher spawns, and a second press while an act runs is
refused in the log, not queued. Routing is per class:
non-sudo remedies run their argv directly in the panel —
the pinned Chrome's `npx` remedy first, it never needed a
terminal — while the sudo class (the pacman installs) keeps
its terminal route for the prompt, stated in the log: the
spawn is shown, completion is verified by the re-grade
after the terminal work, and a spawn that itself fails is
named in the log and on the row.

## Healing (the platform only, v0.4.0; one toolchain exception, v0.4.3)

A heal is computed, not declared. Each graded row carries a
machine-readable `state`, and the runner computes a
`healAction` for exactly the states the Somacomarchy
platform owns: a fleet plugin **not installed** (install via
the CLI's install verb or the index route), **not enabled**
on a verified reading (enable via `omarchy plugin enable` —
the shell's own route), or **stale against the index** (the
plugin's own `*-update` verb, else the CLI's update verb,
else the manager's generic apply — a stale-and-not-enabled
row takes the update act, which enables as it applies); a
registration **stale copy** and a persisted update check
reading **available** (the same update act); the **CLI
aliases block** absent and the **CLI command** unplaced or
stale (the CLI's own `cli-install`). `bin/preflight-heal
<row-id>` acts once, re-probes the row from the same
authoritative source, and re-grades it in place in
`last-run.json` with a healed note (or a heal-FAILED note
with the act's exit) — one attempt per row per run, no
retries. `bin/preflight-heal --all-platform`, behind the
Results header's **Heal all platform items** button, attempts
each offered row once. Every heal receipts (mem `body.heal`,
`remedies.jsonl`, and the run's `heals` list in
`last-run.json`).

The boundary is structural: system and toolchain items
(the pinned Chrome, anything sudo or third-party) can
never carry a healAction — the classification matches
platform row shapes only — and keep their tap-to-run
remedies. The one exception (v0.4.3, founder order) is
the **Rust toolchain**: the boundary was drawn for
system-scope installs, and rustup is user-scope
(`~/.cargo` + `~/.rustup`, no sudo), so the
`cargo + rustc` row carries a computed heal whose act is
this plugin's own `bin/preflight-rustup` (the official
installer, non-interactive, default toolchain stable,
default profile), receipted like every heal and proven
by the re-probe — cargo `--version` answering — never by
the installer's say-so. The item is fleet-wide machine
readiness, not a preflight-self check: its absent grade
is a fleet blocker naming the dependents (the forma
engine build, the forma geometry lane bridge, the
browser-host lane, CLI/engine builds), and its probe
states both versions on a pass, checking PATH and the
rustup home. Enablement itself is graded from
the running shell's effective config (`shell
listShellConfig`, the object the shell's registry reads)
cross-checked against the user `shell.json` under the
shell's own rule and version gate; where the two readings
conflict, the row grades UNKNOWN with both named and
carries no heal offer — a heal never acts on a conflicted
grade.

The second extension (v0.4.4, founder order) is a panel's
**internal installs**: they are machine requirements,
graded and healed like the toolchain. Forma's two — its
engine and its geometry bridge (the OpenGeometry kernel
lane) — are the first instances. Each grades from forma's
own probe (`bin/forma-probe` in the installed forma tree):
present with the version and pin stated, or MISSING
(absent, or standing at a stale pin) with the dependent
named; presence is never re-derived from files. On the
operator's press the heal runs forma's own install verb
(`bin/forma-install` / `bin/forma-kernel-install`),
receipted like every heal, and the row flips only on the
re-probe. Both acts are cargo builds, so a Rust toolchain
that is not standing **blocks** the heal: the row carries
`healBlocked` with the block and the order stated (the
toolchain row heals first) — never a silent chain. The
pattern is the general one (a plugin declares internal
installs; Preflight grades them from the plugin's probe);
forma's two are the only instances built.

The third boundary (v0.4.5, founder box evidence) is
**surface-critical**: a heal never acts on Preflight's
own plugin, or on the container hosting the panel. Both
acts replace the installed tree and rescan + re-enable
the plugin, and the shell's reload closes the pressing
surface mid-heal — the founder's 2026-12-03 report: "i
click heal and it closes." Those rows carry `healBlocked`
instead of an offer — `self-reload` for Preflight's own
rows, `host-reload` for the container's update route —
naming the gate and the alternative route (Preflight's
State-tab Update button; the container's own surface or
`somacomarchy update somacomarchy.container`), and
Heal-all, which attempts only rows carrying a
`healAction`, never attempts them. The container's
install and plain-enable routes, which cannot fire
while it hosts the panel, stay offered, as do every
other plugin's heals.

## The estate CLI kit (v0.4.6)

The operator toolchain grades as required kit. The
audit behind this build: git and jq already graded
required, the sqlite3 module required (its CLI stays
optional — human inspection only), node and flock
optional, blender optional by design, and every
distro-package remedy already on the sudo-class
terminal route the active log states (the one non-sudo
remedy in the set, the pinned Chrome's `npx`, runs
direct — no terminal anywhere a sudo prompt is not the
reason for it). Three gaps closed:

- **gh** had no presence check at all — the seed
  carried only `gh auth`, grading the auth state of a
  binary nothing proved exists. It gains a required
  row (PATH + `--version`), its remedy the terminal
  route (`sudo pacman -S github-cli`), naming what its
  absence blocks: repo work and releases.
- **ffmpeg** was optional. It is required now; its
  remedy names what it blocks: renders and motions.
- **vercel** was not checked. Its row is required and
  its probe (a dedicated kind) demands a `--version`
  answer: a same-named binary that does not answer —
  a shim, another tool's binary — grades partial,
  never PASS. The install is user-scope npm, so the
  row carries the third computed-heal exception on the
  toolchain's precedent: `bin/preflight-vercel` runs
  `npm install -g vercel`, receipted like every heal,
  flipping only on the re-probe. When node or npm does
  not stand, the heal is blocked and the row names the
  missing half (`healBlocked` node / npm) with the
  order stated — never a silent chain through the node
  row's remedy. Its absence names what it blocks:
  deploys.

On the panel's face the kit reads as one set — Core
CLI tools and the toolchain rows, each CLI with its
state, and a missing one naming what it blocks.

## Forma install states (v0.4.7)

The v0.4.4 requirement rows graded forma's internal
installs from forma's own probe — but only the
standing (installed, at which pin). Forma's probe
now states each install as data, and the rows grade
the whole state machine:

- **installed** at the pin → PASS, the version and
  pin stated, as before.
- **installing** → the row grades INSTALLING, its
  own word: neither PASS nor MISSING, and it offers
  no remedy of any kind — no prose, no action, no
  heal — while the build runs. The marker's age
  bounds the claim: past an hour, or with no readable
  start, the row grades UNKNOWN with the age stated
  instead of presenting a stale in-flight claim as
  current.
- **failed** → MISSING, with the failure record's
  error line quoted verbatim in the detail. The heal
  offers forma's own install verb again, like an
  absence — blocked by the toolchain row the same
  way, with the order stated.
- **absent** → MISSING, as before.

forma-mcp joins the probe grading: one cargo build
produces forma, forma-mcp and forma-server together,
so forma-mcp's standing is the engine install's
standing, read from the same install block — the row
no longer tests the binary's presence itself. The
forma-server row is unchanged: a service state, not
an install state, graded by its own live check. The
pattern stays the recorded one — a plugin declares
internal installs; Preflight grades them from the
plugin's probe — and forma's three rows are its only
instances.

## Pathing — cross-box, end to end (v0.5.0, SOM-DOC-11144)

The bring-up harness now tests the cross-box pathing
**all the way**, as a first-class check group (section
11, one generator item, eight graded lines):

1. **Tailnet legs** — the OS node online on the gmail
   tailnet, and the Rex device leg running, both read
   live (tailscale status, rex-probe).
2. **Rex server readiness** — server up, its Tailscale
   leg running with HTTPS available, the keepalive
   session present: the server side of the Windows
   attach.
3. **Windows attach** — CLIENT-ONLY, by construction:
   the attach originates on the Windows client, so the
   box grades it from the founder's receipt (`rex -S
   omen-02 ls` on OMEN-01, 2026-12-07), never as a pass
   it cannot earn.
4. **Portal doors** — loopback 200; the Tailscale Serve
   door 200 over HTTPS; the LAN door 403 without the
   key and 200 with it. The key is fetched at run time
   through `web-ctl lan-url` and never printed or
   stored — receipts carry status codes only.
5. **Model lane** — the tesserax serve answers
   /v1/models with the launched recipe and window, and
   a conversation-ask round trip returns.
6. **Through Rex to the model** — a probe Rex session
   runs the ask **inside its terminal block**; the
   reply is read back, the session destroyed, the
   session count verified restored.
7. **Standup + logging witness** — the latest standup
   records for rex and tessera stand in imbuuid-mem,
   and the rex receipts log parses: the restart witness
   is scaffolded before a reboot test leans on it.
8. **Panel summon path** — one panel summoned and
   hidden through the Rex terminal (the 11120 pattern),
   its window witnessed both ways, the window set
   restored as found.

`bin/preflight-pathing` runs the suite standalone: a
scorecard (one line per leg — name, grade, receipt) +
the JSON record. Every run stores its scorecard
(`pathing-last.json`, history in `pathing-runs.jsonl`)
and writes it to imbuuid-mem as kind **pathing**; the
record carries a compare block against the previous
scorecard — run it before a hard reboot and after,
and the changed legs are named. Overall standing:
GREEN only when every leg passes; BOX-GREEN when
every box-gradable leg passes and the only non-pass
line is the CLIENT-ONLY one, named beside it; NOT
GREEN otherwise, with the legs named.

`bin/preflight-boot` is the boot-time runner: the
systemd user unit `somacomarchy-preflight-boot.service`
(shipped in `systemd/`) runs it at graphical-session
start. It waits — bounded (240s budget, 5s polls;
`PREFLIGHT_BOOT_SETTLE` / `PREFLIGHT_BOOT_POLL`) — for
Rex, the tesserax serve and the web portal to settle
rather than grading a half-booted stack, runs the
**full** harness, and lands Preflight's standup
statement (SOM-DOC-11143) where Main reads standing:
`standup.json` in the state dir plus a kind `standup`
mem record. The runner observes and reports only; it
changes no serve's autostart policy.

## The checklist is data

`checks.json` in this tree is the **seed manifest**: every check
the runner executes is a row in it (section, label, probe kind
and target, grade class, remedy, and the fleet record it came
from — an item with no source does not belong). The runner
(`bin/preflightlib.py`) holds probe logic only; no item is
hardcoded in code.

The probe vocabulary is closed: `which`, `which-all`, `cmd`,
`json-file`, `python-module`, `file`, `dir`, `tcp`, `manual`,
plus the fleet composites (`capture-route`, `cuda`,
`tessera-serve`, `fleet-index`, `fleet-plugins`, `plugin-dir`,
`mem-db`, `ryd-engine`, `forma-install`, `aliases-block`,
`forma-mcp`, `mcp-scan`). Paths in a manifest may use the
tokens `$HOME`, `$XDG_STATE`, `$XDG_CONFIG`, `$STATE_ROOT`,
`$PLUGINS_DIR`, `$SHELL_JSON`, `$TESSERA_STATE`, `$RYD_STATE`,
`$MEM_STATE`, `$FORMA_STATE`, `$MANAGER_STATE`, `$PICTURES`.

## Tabs

- **Checks** — the selector. A checkbox per item, All/None per
  section, persisted by `bin/preflight-state`. **Run checks**
  executes exactly the ticked set; an unticked item does not
  run and cannot fail the run.
- **Results** — the last run, item by item, with counts, the
  verdict, and the run's memory-receipt state. A
  graded-not-PASS row whose entry declares a remedy action
  carries that action's button, with its before -> after
  result in place after a run. A platform row with a
  healable state carries a Heal button, and the header
  carries **Heal all platform items** with the boundary
  printed beside it (platform only; system/toolchain items
  never heal).
- **Manifest** — the manifest in force. Add a check (label,
  section, probe kind, target, grade class, remedy, source),
  remove one, or reset. Edits write the operator's override at
  `~/.local/state/omarchy/preflight/checks.override.json`
  through `bin/preflight-manifest`; the shipped seed is never
  rewritten, and Reset deletes the override so the seed serves
  again.
- **State** — identity, the update standing, health, footprint,
  records, and last verdicts, all from `bin/preflight-probe`.
  The Update button lives here: the fleet update contract
  (SOM-DOC-11016) against this plugin's own repo,
  `SoMaCoSF/omarchy-preflight` — graded from bytes, and a build
  ahead of the published one is never an update offer.
- **Docs** — README, BUILD, and the grading discipline,
  read in-panel as plain text.

## Records

Every run writes `last-run.json`, appends `runs.jsonl` and a
verdict line in the state dir, and — when the imbuuid-mem
plugin is present — receipts one record through its writer
(kind `panel`, `body.surface` = `preflight`, the run summary).
When mem is absent the run says so; the absence is never a
failure of the run. Every remedy execution appends one line
to `remedies.jsonl` and a verdict line, and receipts through
the same writer with the act under `body.remedy`. Every heal
execution receipts the same way with the act under
`body.heal`, appends to `remedies.jsonl`, and is recorded in
the run's own `heals` list in `last-run.json` beside the
re-graded row it healed.

## Install

```
omarchy plugin add https://github.com/SoMaCoSF/omarchy-preflight --enable
```

## Verbs

| Verb | What it does |
|---|---|
| `bin/preflight-probe` | One JSON status object for the panel |
| `bin/preflight-run [--json] [--all] [--items a,b]` | Run the selected checks; exit 1 when a run item is MISSING. On an interactive TTY (no `--json`) it opens the TUI instead: navigable graded rows, `h` heals the selected row through `bin/preflight-heal`, `r` re-checks in place, `u` shows the update/channel section, `q` quits. Piped output is byte-for-byte unchanged; `PREFLIGHT_NO_TUI=1` forces text |
| `bin/preflight-rustup` | The toolchain heal's act: the official rustup installer, non-interactive, user scope only; one JSON object with the exit and the manual command |
| `bin/preflight-vercel` | The vercel heal's act (v0.4.6): `npm install -g vercel`, user scope only; one JSON object with the exit and the manual command |
| `bin/preflight-remedy <check-id> [--force]` | Run the one remedy action a check declares; one JSON object with before -> after |
| `bin/preflight-heal <row-id>` / `--all-platform` | Run one computed platform heal (or one attempt per healable row); act -> re-probe -> the row re-grades in place in `last-run.json`, receipted |
| `bin/preflight-state get|set` | The panel's settings (tab, shape, selection) |
| `bin/preflight-manifest show|add|remove|reset` | The checklist editor's write path |
| `bin/preflight-update-check` | Typed update state (SOM-DOC-11016) |
| `bin/preflight-update` | Apply an available update, one verdict line |
| `bin/preflight-docs list|read` | The Docs seat's whitelist |
