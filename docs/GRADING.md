<!--
  Ghost Catalog
  SOM-DOC-11044-v1.0.0
  Grading discipline for somacomarchy.preflight, excerpted from
  the omarchy-preflight skill (SOM-DOC-11036) — the design
  source. Excerpt, not a copy of the skill: the skill's MCP
  section and connector notes stay in the skill.
-->

# Grading discipline (excerpt, SOM-DOC-11036)

## Read the report

- Read PASS as verified present by the check named in the item.
  Read the detail line, because version drift and branch notes
  ride there.
- Read MISSING as a required thing absent. Follow its remedy
  line, which names the exact command or panel route that
  fixes it.
- Read OPTIONAL as a state report, not a defect. Stopped
  loopback services and absent optional surfaces land here,
  because the fleet starts them only on an explicit action.
- Read UNKNOWN as ungraded. The check could not run and says
  why, and an UNKNOWN never counts as a pass.
- Read MANUAL as a human check the script lists but never
  grades, such as connector account health or whether RYD
  intake has run. Do not report a MANUAL item as checked.
- Trust the exit code. Zero means no required item in the run
  is missing. One means at least one is, and each one prints
  its remedy.
- Never fix anything from inside the checker. It is read-only
  by design and writes nothing outside the preflight plugin's
  own state dir, installs nothing and starts nothing.
- Close version drift through the plugin's own Update button
  or the manager, per the update contract (SOM-DOC-11016).
  Never copy plugin folders by hand to close it.

## Admit an item

- Admit a new item only with a source in a fleet record, and
  name that record in the item's source field. An item with no
  source does not belong.
- Mirror the fleet's own tests where one exists, the way the
  CUDA and bun items mirror `bin/tessera-deps` and the
  Infomarchy item mirrors the manifest-validated install
  check.
- Keep new checks read-only and degrade them to UNKNOWN with a
  reason when they cannot run.
- In the plugin, admission is the Manifest tab: an added item
  lands in the operator's override, validated before it is
  written, and Reset always restores the shipped seed.

## Plugin note (v0.2.0 — not part of the excerpt above)

The excerpt's rule stands for the checker: a **run** never
fixes anything and stays read-only. What v0.2.0 adds lives
outside the run: an entry may declare a `remedyAction`, and a
human tapping its button in the panel is a separate, explicit
act — executed by `bin/preflight-remedy` from the manifest
declaration alone, re-graded before and after, and receipted.
The distinction is the discipline: the checker reports; only
a declared action, deliberately tapped, acts.
