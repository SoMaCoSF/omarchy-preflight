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

It changes nothing on the box: no installs, no writes outside
its own state dir, no service starts. A check that could not
run reports UNKNOWN and says why.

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
  verdict, and the run's memory-receipt state.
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
failure of the run.

## Install

```
omarchy plugin add https://github.com/SoMaCoSF/omarchy-preflight --enable
```

## Verbs

| Verb | What it does |
|---|---|
| `bin/preflight-probe` | One JSON status object for the panel |
| `bin/preflight-run [--json] [--all] [--items a,b]` | Run the selected checks; exit 1 when a run item is MISSING |
| `bin/preflight-state get|set` | The panel's settings (tab, shape, selection) |
| `bin/preflight-manifest show|add|remove|reset` | The checklist editor's write path |
| `bin/preflight-update-check` | Typed update state (SOM-DOC-11016) |
| `bin/preflight-update` | Apply an available update, one verdict line |
| `bin/preflight-docs list|read` | The Docs seat's whitelist |
