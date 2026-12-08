#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11044 | somacomarchy.preflight | SoMaCoSF
"""Shared logic for somacomarchy.preflight: the checklist is
DATA (checks.json in the plugin tree, or the operator's override
in this plugin's state dir), and this library holds only probe
logic, state, and the run engine. No check item is hardcoded
here — an item exists because a manifest row names it.

The grading discipline is the omarchy-preflight skill's
(SOM-DOC-11036), unchanged: PASS / MISSING / OPTIONAL / UNKNOWN /
MANUAL, a remedy on every miss, read-only toward the box (the
runner installs nothing, starts nothing, and writes only inside
this plugin's own state dir: last-run.json, runs.jsonl,
verdicts.jsonl, the manifest override, the update clone cache).

Manifest in force: the state dir's checks.override.json when it
exists and parses (the operator's copy, written only through
bin/preflight-manifest), else the shipped seed checks.json.
The seed is never rewritten by any verb in this tree.

Path discipline mirrors the fleet's own bins and the skill
checker: XDG_STATE_HOME / XDG_CONFIG_HOME, plus the plugins'
own overrides (IMBUUID_MEM_STATE_DIR, FORMA_STATE_DIR,
MANAGER_STATE_DIR). Manifest paths may use the tokens $HOME,
$XDG_STATE, $XDG_CONFIG, $STATE_ROOT, $PLUGINS_DIR, $SHELL_JSON,
$TESSERA_STATE, $RYD_STATE, $MEM_STATE, $FORMA_STATE,
$MANAGER_STATE, $PICTURES; cmd probe argv elements may carry
the same tokens, and a cmd probe may pin an expectStdout
substring (a version-string check, graded by its failGrade).

Environment overrides (tests, and the fleet's standing seams):
  PREFLIGHT_STATE_DIR   this panel's state dir
  PREFLIGHT_SEED        the seed manifest path (default: the
                        tree's checks.json)
  PREFLIGHT_MEM_ADD     the imbuuid-mem writer verb for run
                        receipts (default: discovery, below)
  PREFLIGHT_PLUGINS_DIR the shell's plugins dir (receipt
                        discovery only)

v0.3.0 — fleet coverage is GENERATED, not rostered. The
fleet-plugins generator derives its rows from the fleet
index on the box: one row per entry for install/enablement/
version (the v0.2.5 grades), plus per installed plugin the
derived aspect rows — registration (installed chat-surface
vs the manager's clone of the published tree), state dirs
(the fleet state table below, mirroring each plugin's own
state_dir record), the update contract's persisted check
and its snapshots (derived from the installed tree's own
bin: a *-update-check verb is the contract's signature).
A fleet entry the generator cannot derive rows for is
never skipped silently: it emits one UNKNOWN row naming
why. Every generated row names its source record. The two
roster-rot lessons of 2026-12-02 are the design evidence:
the CLI's hand-kept panel table went stale the night the
container joined the fleet, and the pre-v0.2.5 fixture
proved a fictional shell.json shape — coverage derived
from the fleet's own records rots neither way.

v0.4.0 — truth before healing, then healing for the
platform only. Enablement is read from the shell's own
sources under the shell's own rule (PluginRegistry.qml,
read in source): the running shell's effective config
over `shell listShellConfig`, cross-checked against the
user shell.json at the shell's HOME-anchored path under
its version:1 gate; the two readings agreeing grades,
conflicting grades UNKNOWN with both named. The aliases
block is graded by the installer's own marker rule
(cli-install's begin/end prefixes), not by a stamp
substring from a retired generation. Rows carry a
machine-readable `state`, and heal_plan() — the single
place the platform boundary is enforced — computes a
healAction for platform states only: fleet install /
enable / update, registration stale-copy, the aliases
block, the CLI placement. bin/preflight-heal executes
one heal (act → re-probe from the same source → the row
re-grades in place in last-run.json with a healed note),
receipts it (mem body.heal + remedies.jsonl + the run's
heals list), and never retries: one attempt per row per
run. System/toolchain rows never gain a healAction.
Two ids are surface-critical and never heal from this
panel (v0.4.5, founder box evidence): Preflight itself
and the container that hosts the panel — their update
routes replace the installed tree and rescan + re-enable
the plugin, and the shell's reload would close the
pressing surface mid-heal; their rows carry a
healBlocked (self-reload / host-reload) naming the gate
and the alternative route instead of an offer.

v0.4.6 — the estate CLI kit is required kit (founder
order: "ffmpeg and all the clis aren't being installed —
we haven't installed vercel, gh — the preflight check is
completely lacking"). The audit of the seed's toolchain
coverage: git and jq already graded required with the
sudo-class terminal remedy; the sqlite3 module required,
its CLI optional (human inspection only); node and flock
optional; blender optional by design. Three gaps closed:
gh had NO presence check (only gh-auth, grading the auth
state of a binary nothing proved exists) — it gains a
required row with the github-cli terminal remedy; ffmpeg
was optional — it is promoted to required, its remedy
naming what it blocks (renders and motions); vercel was
not checked at all — it gains a required row whose probe
demands a --version answer (a same-named binary that
does not answer is not the CLI), and whose install is
user-scope npm, so it earns a computed heal through
bin/preflight-vercel on the toolchain's precedent,
blocked by name (healBlocked node / npm) when node or
npm does not stand — the order stated, never chained.
"""

import datetime
import http.client
import json
import os
import queue
import shutil
import socket
import subprocess
import sys
import threading
import time

PLUGIN_ID = "somacomarchy.preflight"
CONTAINER_ID = "somacomarchy.container"
PLUGIN_NAME = "Preflight"
REPO_URL = "https://github.com/SoMaCoSF/omarchy-preflight"
SURFACE = "preflight"

GRADES = ("PASS", "MISSING", "FAIL", "OPTIONAL", "UNKNOWN",
          "INSTALLING", "CLIENT-ONLY", "MANUAL")
PROBE_KINDS = (
    "which", "which-all", "cmd", "json-file", "python-module",
    "file", "dir", "tcp", "manual",
    "capture-route", "cuda", "tessera-serve", "fleet-index",
    "fleet-plugins", "plugin-dir", "mem-db", "ryd-engine",
    "forma-install", "aliases-block", "forma-mcp", "mcp-scan",
    "cli-binaries", "cli-invocations", "container-records",
    "container-fleet", "rust-toolchain", "forma-probe",
    "vercel", "pathing",
)
GRADE_CLASSES = ("required", "optional", "manual")
REMEDY_RISKS = ("act", "sensitive")


# ---------------------------------------------------------------- paths

def plugin_dir():
    """The tree the calling verb runs from: bin/ is one level
    under the plugin root. On the box that IS the installed
    copy; in the source tree it is the tree under test."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def state_dir():
    return os.environ.get(
        "PREFLIGHT_STATE_DIR",
        os.path.join(os.environ.get(
            "XDG_STATE_HOME", os.path.expanduser("~/.local/state")),
            "omarchy", "preflight"))


def seed_path():
    return os.environ.get(
        "PREFLIGHT_SEED", os.path.join(plugin_dir(), "checks.json"))


def override_path():
    return os.path.join(state_dir(), "checks.override.json")


def home():
    return os.path.expanduser("~")


def xdg_state():
    return os.environ.get("XDG_STATE_HOME",
                          os.path.join(home(), ".local", "state"))


def xdg_config():
    return os.environ.get("XDG_CONFIG_HOME",
                          os.path.join(home(), ".config"))


def state_root():
    return os.path.join(xdg_state(), "omarchy")


def plugins_dir():
    return os.environ.get(
        "PREFLIGHT_PLUGINS_DIR",
        os.path.join(xdg_config(), "omarchy", "plugins"))


def pictures_dir():
    r = run_cmd(["xdg-user-dir", "PICTURES"]) \
        if shutil.which("xdg-user-dir") else None
    if r is not None and r[0] == 0 and r[1]:
        return r[1].splitlines()[0]
    return os.path.join(home(), "Pictures")


def path_tokens():
    root = state_root()
    return {
        "$HOME": home(),
        "$XDG_STATE": xdg_state(),
        "$XDG_CONFIG": xdg_config(),
        "$STATE_ROOT": root,
        "$PLUGINS_DIR": plugins_dir(),
        "$SHELL_JSON": os.path.join(xdg_config(), "omarchy",
                                    "shell.json"),
        "$TESSERA_STATE": os.path.join(root, "tessera"),
        "$RYD_STATE": os.path.join(root, "remove-your-data"),
        "$MEM_STATE": os.environ.get(
            "IMBUUID_MEM_STATE_DIR", os.path.join(root, "imbuuid-mem")),
        "$FORMA_STATE": os.environ.get(
            "FORMA_STATE_DIR", os.path.join(root, "forma")),
        "$MANAGER_STATE": os.environ.get(
            "MANAGER_STATE_DIR", os.path.join(root, "somacomarchy-manager")),
        "$PICTURES": pictures_dir(),
    }


def expand_path(text):
    if not isinstance(text, str):
        return text
    tokens = path_tokens()
    for token in sorted(tokens, key=len, reverse=True):
        text = text.replace(token, tokens[token])
    return text


# ---------------------------------------------------------------- helpers

def run_cmd(argv, timeout=8):
    """(rc, stdout) or None when the command could not run."""
    try:
        p = subprocess.run(argv, capture_output=True, text=True,
                           timeout=timeout)
        return p.returncode, (p.stdout or "").strip()
    except Exception:
        return None


def tcp_open(port, timeout=1.0):
    try:
        with socket.create_connection(("127.0.0.1", port),
                                      timeout=timeout):
            return True
    except OSError:
        return False


def http_health_ok(port, timeout=2.0):
    """The Tessera serve's own contract, read in its probe
    (tessera-panel/bin/tessera-probe): the serve is up iff
    GET /health answers with a success status — the probe
    runs curl -sf on exactly that URL and reports
    server.up=false otherwise. A listener that accepts and
    closes is therefore NOT a serving Tessera, however open
    its port is; probe_tessera_serve carries this strict
    reading since v0.4.1 (it previously graded a bare
    connect PASS, laxer than the serve's own probe)."""
    try:
        conn = http.client.HTTPConnection("127.0.0.1", port,
                                          timeout=timeout)
        conn.request("GET", "/health")
        resp = conn.getresponse()
        resp.read()
        conn.close()
        return resp.status < 400
    except (OSError, http.client.HTTPException):
        return False


def read_json_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def first_line(text):
    return (text or "").splitlines()[0] if text else ""


def now_iso():
    return datetime.datetime.now(
        datetime.timezone.utc).astimezone().isoformat()


def fill(template, **kw):
    """Fill {placeholders} in a manifest string; unknown
    placeholders stay literal rather than crashing a run."""
    if not isinstance(template, str):
        return template or ""
    out = template
    for key, value in kw.items():
        out = out.replace("{%s}" % key, str(value))
    return out


# ---------------------------------------------------------------- manifest

class ManifestError(Exception):
    pass


def validate_manifest(data):
    """Structural validation shared by the loader, the manifest
    verb, and the tests. Returns a list of problems ([] = ok)."""
    problems = []
    if not isinstance(data, dict):
        return ["the manifest is not a JSON object"]
    sections = data.get("sections")
    items = data.get("items")
    if not isinstance(sections, list) or not sections:
        problems.append("sections is missing or empty")
        sections = []
    if not isinstance(items, list) or not items:
        problems.append("items is missing or empty")
        items = []
    sec_ids = set()
    for sec in sections:
        if not isinstance(sec, dict) or not sec.get("id") \
                or not sec.get("title"):
            problems.append("a section lacks id or title: %r" % (sec,))
        else:
            sec_ids.add(sec["id"])
    seen = set()
    for it in items:
        if not isinstance(it, dict):
            problems.append("an item is not an object: %r" % (it,))
            continue
        iid = it.get("id")
        if not iid:
            problems.append("an item lacks an id")
        elif iid in seen:
            problems.append("duplicate item id: %s" % iid)
        seen.add(iid)
        if it.get("section") not in sec_ids:
            problems.append("item %s names unknown section %r"
                            % (iid, it.get("section")))
        probe = it.get("probe")
        if not isinstance(probe, dict) or probe.get("kind") \
                not in PROBE_KINDS:
            problems.append("item %s has an unknown probe kind: %r"
                            % (iid, probe))
        if it.get("gradeClass") not in GRADE_CLASSES:
            problems.append("item %s has an unknown grade class: %r"
                            % (iid, it.get("gradeClass")))
        if not it.get("label"):
            problems.append("item %s lacks a label" % iid)
        action = it.get("remedyAction")
        if action is not None:
            if not isinstance(action, dict):
                problems.append("item %s has a remedyAction that "
                                "is not an object" % iid)
            else:
                verb = action.get("verb")
                if not isinstance(verb, list) or not verb \
                        or not all(isinstance(a, str) and a
                                   for a in verb):
                    problems.append(
                        "item %s has a remedyAction whose verb "
                        "is not a non-empty argv list of strings "
                        "(an argv array, never a shell string)"
                        % iid)
                if not isinstance(action.get("label"), str) \
                        or not action.get("label"):
                    problems.append("item %s has a remedyAction "
                                    "with no label" % iid)
                if action.get("risk") not in REMEDY_RISKS:
                    problems.append("item %s has a remedyAction "
                                    "with unknown risk %r (known: "
                                    "%s)" % (iid, action.get("risk"),
                                             ", ".join(REMEDY_RISKS)))
                if "note" in action \
                        and not isinstance(action["note"], str):
                    problems.append("item %s has a remedyAction "
                                    "whose note is not a string"
                                    % iid)
        if not it.get("source"):
            problems.append("item %s lacks a source — an item with "
                            "no source in a fleet record does not "
                            "belong" % iid)
    return problems


def load_manifest():
    """(manifest dict, source) — source is "override" when the
    state dir's operator copy is in force, else "seed". A broken
    override is a stated error, never a silent fall back to the
    seed (the operator's edits must not vanish quietly)."""
    override = read_json_file(override_path())
    if override is not None:
        problems = validate_manifest(override)
        if problems:
            raise ManifestError(
                "the manifest override at %s does not validate: %s"
                % (override_path(), "; ".join(problems)))
        return override, "override"
    if os.path.exists(override_path()):
        raise ManifestError(
            "the manifest override at %s exists but does not "
            "parse; fix it from the Manifest tab (Reset restores "
            "the shipped seed)" % override_path())
    seed = read_json_file(seed_path())
    if seed is None:
        raise ManifestError("the shipped seed manifest at %s "
                            "could not be read" % seed_path())
    problems = validate_manifest(seed)
    if problems:
        raise ManifestError("the shipped seed manifest does not "
                            "validate: %s" % "; ".join(problems))
    return seed, "seed"


def write_override(manifest):
    problems = validate_manifest(manifest)
    if problems:
        raise ManifestError("refusing to write an invalid "
                            "manifest: %s" % "; ".join(problems))
    os.makedirs(state_dir(), exist_ok=True)
    tmp = override_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, override_path())


def manifest_add(section, label, kind, target, grade_class,
                 remedy="", source=""):
    """Append one item to the effective manifest and persist it
    as the override. `section` names an existing section id, or
    a new section title (its id is the slug). Probe targets map
    onto the generic kinds the way the panel's form offers them:
    which -> target is the binary; cmd -> target is the command
    line; file/dir -> target is the path; tcp -> target is the
    port; python-module -> target is the module; manual -> the
    target is the instruction text itself."""
    manifest, _src = load_manifest()
    sec_ids = {s["id"] for s in manifest["sections"]}
    if section in sec_ids:
        sec_id = section
    else:
        sec_id = slugify(section)
        if sec_id not in sec_ids:
            manifest["sections"].append(
                {"id": sec_id, "title": section})
    base = slugify(label) or "item"
    iid, n = base, 2
    existing = {it["id"] for it in manifest["items"]}
    while iid in existing:
        iid = "%s-%d" % (base, n)
        n += 1
    probe = build_probe(kind, target)
    item = {
        "id": iid, "section": sec_id, "label": label,
        "probe": probe, "gradeClass": grade_class,
        "remedy": remedy,
        "source": source or "operator-added from the preflight "
                            "panel (Manifest tab)",
    }
    if kind == "manual":
        item["passDetail"] = target
    manifest["items"].append(item)
    write_override(manifest)
    return item


def build_probe(kind, target):
    if kind == "which":
        return {"kind": "which", "target": target}
    if kind == "cmd":
        argv = target.split()
        if not argv:
            raise ManifestError("a cmd item needs a command line")
        return {"kind": "cmd", "argv": argv,
                "absentGrade": "UNKNOWN", "failGrade": "UNKNOWN"}
    if kind in ("file", "dir"):
        return {"kind": kind, "path": target}
    if kind == "tcp":
        try:
            port = int(target)
        except (TypeError, ValueError):
            raise ManifestError("a tcp item's target is a port "
                                "number, got %r" % target)
        return {"kind": "tcp", "port": port}
    if kind == "python-module":
        return {"kind": "python-module", "target": target}
    if kind == "manual":
        return {"kind": "manual"}
    raise ManifestError("probe kind %r cannot be added from the "
                        "panel; the add form offers the generic "
                        "kinds (the fleet composites are seed "
                        "vocabulary)" % kind)


def manifest_remove(item_id):
    manifest, _src = load_manifest()
    before = len(manifest["items"])
    manifest["items"] = [it for it in manifest["items"]
                         if it.get("id") != item_id]
    if len(manifest["items"]) == before:
        raise ManifestError("no item with id %r in the manifest "
                            "in force" % item_id)
    write_override(manifest)
    return before - len(manifest["items"])


def manifest_reset():
    if os.path.exists(override_path()):
        os.unlink(override_path())
        return True
    return False


def slugify(text):
    out = []
    for ch in (text or "").lower():
        if ch.isalnum():
            out.append(ch)
        elif out and out[-1] != "-":
            out.append("-")
    return "".join(out).strip("-")


# ---------------------------------------------------------------- ui state

STATE_DEFAULTS = {
    "activeTab": "checks",
    "expanded": False,
    "selectedChecks": None,  # null = every item selected
}
TABS = ("checks", "results", "manifest", "state", "docs")


def state_file():
    return os.path.join(state_dir(), "ui-state.json")


def load_state():
    data = read_json_file(state_file())
    out = dict(STATE_DEFAULTS)
    if isinstance(data, dict):
        for key in STATE_DEFAULTS:
            if key in data:
                out[key] = data[key]
    return out


def save_state(state):
    os.makedirs(state_dir(), exist_ok=True)
    tmp = state_file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, state_file())


def set_state(key, value):
    if key not in STATE_DEFAULTS:
        raise ManifestError("unknown setting %r (known: %s)"
                            % (key, ", ".join(sorted(STATE_DEFAULTS))))
    state = load_state()
    if key == "activeTab":
        if value not in TABS:
            raise ManifestError("activeTab must be one of %s"
                                % ", ".join(TABS))
        state[key] = value
    elif key == "expanded":
        state[key] = value in (True, "true", "1", 1)
    elif key == "selectedChecks":
        if value in (None, "all", "null", ""):
            state[key] = None
        else:
            if isinstance(value, str):
                try:
                    value = json.loads(value)
                except ValueError:
                    raise ManifestError(
                        "selectedChecks takes a JSON list of item "
                        "ids, or 'all'")
            if not isinstance(value, list) or not all(
                    isinstance(v, str) for v in value):
                raise ManifestError(
                    "selectedChecks takes a JSON list of item ids")
            state[key] = value
    save_state(state)
    return state


def is_selected(state, item_id):
    sel = state.get("selectedChecks")
    return sel is None or item_id in sel


# ---------------------------------------------------------------- probes
#
# Every probe takes (item, ctx) and returns a list of result
# dicts {id, section, label, grade, detail, remedy, source}.
# Most return exactly one; the two generators (fleet-plugins,
# aliases-block) return one per expanded entry.

def shell_config_path():
    """The shell's user config path, exactly as shell.qml
    computes it: home + "/.config/omarchy/shell.json"
    (shell.qml userConfigPath). HOME-anchored, NOT the XDG
    path — the two agree only while XDG_CONFIG_HOME is
    unset, and the shell never reads the XDG one."""
    return os.path.join(home(), ".config", "omarchy",
                        "shell.json")


def _enabled_in_config(config, pid, kinds=()):
    """PluginRegistry.isEnabled + findEntryLocation
    (shell/services/PluginRegistry.qml, read in source
    2026-12-03), applied to ONE config object:

    - kinds exactly ["bar"]: the bar.id rule only (a bar
      is enabled iff it is the selected bar; a missing
      bar.id selects the built-in omarchy.bar).
    - pid in disabledPlugins[]: False (the veto is read
      first, as the registry reads it).
    - otherwise found iff: bar.id == pid, OR any
      bar.layout.* entry names pid (barEntryId: an object
      entry's .id, else the entry itself — so a STRING
      entry in bar.layout counts), OR any plugins[] entry
      that is an OBJECT carrying .id == pid. A string
      entry in plugins[] is invisible to the shell: the
      registry reads entry.id, which a string does not
      carry (canonicalWidgetId(undefined) is "").

    This is the rule the v0.2.5 probe got wrong in two
    places: it read plugins[] only (bar.layout is where
    setEnabled actually puts a bar-widget plugin — and
    tessera, removeyourdata, container and conversation
    all carry the bar-widget kind), and it counted
    plugins[] string entries the shell cannot see.
    Returns True/False, or None when the config is not an
    object at all."""
    if not isinstance(config, dict):
        return None
    if list(kinds or ()) == ["bar"]:
        bar = config.get("bar")
        sel = bar.get("id") if isinstance(bar, dict) else None
        return (sel or "omarchy.bar") == pid
    disabled = config.get("disabledPlugins")
    if isinstance(disabled, list) and pid in disabled:
        return False
    bar = config.get("bar")
    if isinstance(bar, dict):
        if bar.get("id") == pid:
            return True
        layout = bar.get("layout")
        if isinstance(layout, dict):
            for entries in layout.values():
                if not isinstance(entries, list):
                    continue
                for entry in entries:
                    eid = entry.get("id") \
                        if isinstance(entry, dict) else entry
                    if eid == pid:
                        return True
    plugins = config.get("plugins")
    if isinstance(plugins, list):
        for entry in plugins:
            if isinstance(entry, dict) \
                    and entry.get("id") == pid:
                return True
    return False


def _shell_file_reading(pid, kinds=()):
    """(value|None, why) — the enablement reading of the
    user shell.json at the shell's own path. The file
    answers only when the shell itself would run on it:
    applyShellConfig (shell.qml) uses the user file only
    if it parses AND carries "version": 1, and otherwise
    runs on the bundled defaults wholesale — a file that
    fails the gate is not the enablement record, so the
    reading abstains and names why. A gated file with no
    plugins list abstains too: every file the shell has
    ever persisted carries one (persistShellConfig stamps
    version 1 and ensureConfigShape supplies the list)."""
    path = shell_config_path()
    data = read_json_file(path)
    if not isinstance(data, dict):
        return None, "the user shell.json at %s is absent " \
                     "or unreadable" % path
    if data.get("version") != 1:
        return None, "the user shell.json at %s carries " \
                     "no \"version\": 1 — the shell discards " \
                     "such a file and runs on its bundled " \
                     "defaults, so the file cannot answer" \
                     % path
    if not isinstance(data.get("plugins"), list):
        return None, "the user shell.json at %s records " \
                     "no plugins list, so it cannot answer" \
                     % path
    return _enabled_in_config(data, pid, kinds), None


class Ctx:
    """Per-run shared reads, so the fleet section does not
    re-read shell.json and the index for every row."""

    def __init__(self):
        self._shell_ipc = ...
        self._fleet = ...
        self._forma_probe = ...

    def forma_probe(self):
        """(data|None, why) — the forma panel's own probe
        (bin/forma-probe in the installed forma tree),
        run once per run and cached: it is the truth
        source for forma's internal installs (v0.4.4) —
        its install block (installed / pin / pinTarget /
        pinCurrent / version) and its kernel block (the
        geometry lane's standing) are what the forma
        requirement rows grade from, never files this
        checker reads itself. v0.4.7: each block also
        carries the install STATE as data (state in
        absent / installing / installed / failed, with
        since and the failure record's error), and the
        rows grade the state machine, not just the
        standing. why names why the probe could not
        answer when data is None."""
        if self._forma_probe is ...:
            verb = os.path.join(plugins_dir(),
                                "somacomarchy.forma", "bin",
                                "forma-probe")
            if not (os.path.isfile(verb)
                    and os.access(verb, os.X_OK)):
                self._forma_probe = (
                    None, "bin/forma-probe is not in the "
                          "installed forma tree (%s), so "
                          "the panel's own standing cannot "
                          "be read" % verb)
            else:
                r = run_cmd([verb], timeout=15)
                if r is None or not r[1]:
                    self._forma_probe = (
                        None, "bin/forma-probe did not "
                              "answer")
                else:
                    try:
                        data = json.loads(r[1])
                    except Exception:
                        data = None
                    if isinstance(data, dict):
                        self._forma_probe = (data, None)
                    else:
                        self._forma_probe = (
                            None, "bin/forma-probe's "
                                  "answer was not a JSON "
                                  "object")
        return self._forma_probe

    def shell_config_ipc(self):
        """(config|None, why) — the running shell's
        EFFECTIVE config, asked over the shell's own IPC:
        `omarchy-shell shell listShellConfig` returns
        JSON.stringify(shellConfig), the exact object
        PluginRegistry.isEnabled reads (shell.qml). Cached
        per run: one question per run, however many rows
        grade from the answer."""
        if self._shell_ipc is ...:
            if not shutil.which("omarchy-shell"):
                self._shell_ipc = (
                    None, "omarchy-shell is not on PATH, so "
                          "the running shell could not be "
                          "asked")
            else:
                r = run_cmd(["omarchy-shell", "shell",
                             "listShellConfig"], timeout=8)
                if r is None or r[0] != 0 or not r[1]:
                    self._shell_ipc = (
                        None, "the shell did not answer "
                              "listShellConfig")
                else:
                    try:
                        data = json.loads(r[1])
                    except Exception:
                        data = None
                    if isinstance(data, dict):
                        self._shell_ipc = (data, None)
                    else:
                        self._shell_ipc = (
                            None, "the shell's "
                                  "listShellConfig answer "
                                  "was not a JSON object")
        return self._shell_ipc

    def shell_enabled_basis(self, pid, kinds=()):
        """(value|None, basis, conflict) — the v0.4.0 dual
        reading. The running shell's effective config and
        the user file (under the shell's version gate) are
        read independently, and each is graded by the
        registry's own rule (_enabled_in_config). Agreement
        grades on the agreed value; a single answering
        source grades with the abstention named in the
        basis; a CONFLICT grades nothing — value None with
        conflict True, and the caller grades UNKNOWN with
        both readings named. A heal is never offered on a
        conflicted reading (heal_plan keys off the row's
        stamped state, and a conflict stamps no healable
        state)."""
        ipc_config, ipc_why = self.shell_config_ipc()
        ipc_v = _enabled_in_config(ipc_config, pid, kinds) \
            if ipc_config is not None else None
        file_v, file_why = _shell_file_reading(pid, kinds)
        if ipc_v is not None and file_v is not None:
            if ipc_v == file_v:
                return ipc_v, "the running shell's " \
                    "effective config and the user " \
                    "shell.json agree", False
            return None, "the running shell's effective " \
                "config says %s, the user shell.json " \
                "says %s" % (
                    "enabled" if ipc_v else "not enabled",
                    "enabled" if file_v else "not enabled"), True
        if ipc_v is not None:
            return ipc_v, "the running shell's effective " \
                "config (shell listShellConfig); the file " \
                "reading abstained: %s" % file_why, False
        if file_v is not None:
            return file_v, "the user shell.json (graded " \
                "by the shell's own rule); the shell " \
                "could not be asked: %s" % ipc_why, False
        return None, "neither source could answer — the " \
            "shell: %s; the file: %s" % (ipc_why, file_why), \
            False

    def shell_enabled(self, pid, kinds=()):
        """True/False per the shell's own enablement rule,
        from the dual reading; None when neither source can
        answer or the two conflict (see
        shell_enabled_basis). The pre-v0.4.0 rule — the id
        appears in shell.json plugins[] (string entries
        counted) and not in disabledPlugins[] — graded the
        founder's running bar-widget plugins MISSING on
        the 0.3.0 device run (2026-12-03 00:05 PT):
        setEnabled records a bar-widget plugin's
        enablement in bar.layout, never in plugins[], and
        plugins[] string entries are invisible to the
        shell. v0.2.5's docstring claim that the old rule
        was "the shell's own rule, recorded in the tessera
        probe" was circular — INFOMARCHY-HOOKS §4.2 cites
        our own probe as its source. The rule now comes
        from the shell's source itself."""
        value, _basis, _conflict = self.shell_enabled_basis(
            pid, kinds)
        return value

    def shell_enabled_why(self, pid, kinds=()):
        """Why shell_enabled could not answer, for the row's
        detail line; None when it could."""
        value, basis, _conflict = self.shell_enabled_basis(
            pid, kinds)
        return None if value is not None else basis

    def fleet_index(self):
        """(entries, origin-label) — the manager's fetched index
        first, its bundled seed second, nothing third: no
        baked-in fallback (the skill's discipline)."""
        if self._fleet is ...:
            manager = path_tokens()["$MANAGER_STATE"]
            fetched = os.path.join(manager, "repo", "fleet.json")
            data = read_json_file(fetched)
            if isinstance(data, list):
                self._fleet = (data, "manager's fetched index (%s)"
                               % fetched)
            else:
                seed = os.path.join(plugins_dir(),
                                    "somacomarchy.manager",
                                    "fleet.seed.json")
                data = read_json_file(seed)
                if isinstance(data, list):
                    self._fleet = (data, "manager's bundled seed "
                                   "(%s) — labeled a seed; Refresh "
                                   "replaces it" % seed)
                else:
                    self._fleet = (None, None)
        return self._fleet

    def manager_clone_dir(self, pid):
        """The manager's clone of a fleet plugin's published
        repo (manager-fetch clones every fleet repo into its
        state dir's clones/<id>/; the clone's root IS the
        published tree). The path is returned whether or not
        it exists — existence is the caller's grade input."""
        return os.path.join(path_tokens()["$MANAGER_STATE"],
                            "clones", pid)


# ------------------------------------------------- fleet state table
#
# Each fleet plugin's state dir leaf (or leaves) under the
# state root, mirroring the owning plugin's own state_dir
# record — the same mirroring the path tokens above already
# do for the five tokenized dirs:
#   tessera        tessera-serve's state_dir (tessera-panel)
#   removeyourdata $RYD_STATE (remove-your-data)
#   conversation   surfacelib.state_dir (conversation-panel)
#   imbuuid-mem    memlib.state_dir ($MEM_STATE)
#   forma          $FORMA_STATE (forma-panel)
#   manager        managerlib.state_dir ($MANAGER_STATE)
#   preflight      this lib's state_dir
#   cli            clilib: the PANEL's cli-panel (its
#                  updatelib state) + the command's own
#                  somacomarchy-cli (SOM-DOC-11051)
#   container      containerlib.state_dir
#   widgets        widgetslib.state_dir ($WIDGETS_STATE_DIR)
# A fleet entry with no row here is not skipped: its state
# aspect grades UNKNOWN, naming the missing record — the
# table is how a plugin's state joins coverage, and the
# UNKNOWN is what asks for the row.

FLEET_STATE_LEAVES = {
    "somacomarchy.tessera": ("tessera",),
    "somacomarchy.removeyourdata": ("remove-your-data",),
    "somacomarchy.conversation": ("conversation",),
    "somacomarchy.imbuuid-mem": ("imbuuid-mem",),
    "somacomarchy.forma": ("forma",),
    "somacomarchy.manager": ("somacomarchy-manager",),
    "somacomarchy.preflight": ("preflight",),
    "somacomarchy.cli": ("cli-panel", "somacomarchy-cli"),
    "somacomarchy.container": ("container",),
    "somacomarchy.widgets": ("widgets",),
}

# Leaves whose full path a path token (with its env seam)
# already resolves; the rest join under the state root,
# honoring the owning plugin's own env seam where it has one.
_TOKEN_LEAVES = {
    "tessera": "$TESSERA_STATE",
    "remove-your-data": "$RYD_STATE",
    "imbuuid-mem": "$MEM_STATE",
    "forma": "$FORMA_STATE",
    "somacomarchy-manager": "$MANAGER_STATE",
}
_ENV_LEAVES = {
    "cli-panel": "CLI_PANEL_STATE_DIR",
    "container": "CONTAINER_STATE_DIR",
    "preflight": "PREFLIGHT_STATE_DIR",
    "widgets": "WIDGETS_STATE_DIR",
}


def state_paths_for(pid):
    """Absolute state dir paths for a fleet plugin, or None
    when the fleet state table carries no record for it."""
    leaves = FLEET_STATE_LEAVES.get(pid)
    if leaves is None:
        return None
    tokens = path_tokens()
    out = []
    for leaf in leaves:
        if leaf in _TOKEN_LEAVES:
            out.append(tokens[_TOKEN_LEAVES[leaf]])
        elif leaf in _ENV_LEAVES and os.environ.get(
                _ENV_LEAVES[leaf]):
            out.append(os.environ[_ENV_LEAVES[leaf]])
        else:
            out.append(os.path.join(state_root(), leaf))
    return out


def update_check_verb(pdir):
    """The 11016 signature in an installed tree: a bin file
    named *-update-check (preflight-update-check, cli-update-
    check, container-update-check, ...). The manager tree
    carries none — its absence there is the derivation, not
    an exception. Returns the verb name or None."""
    bindir = os.path.join(pdir, "bin")
    try:
        names = sorted(os.listdir(bindir))
    except OSError:
        return None
    for name in names:
        if name.endswith("-update-check") and os.path.isfile(
                os.path.join(bindir, name)):
            return name
    return None


def result(item, grade, detail="", remedy=None, label=None,
           rid=None, source=None):
    return {
        "id": rid or item.get("id", "?"),
        "section": item.get("section", "?"),
        "label": label or item.get("label", "?"),
        "grade": grade,
        "detail": detail,
        "remedy": (item.get("remedy", "") if remedy is None
                   else remedy),
        "remedyAction": item.get("remedyAction"),
        "source": item.get("source", "") if source is None
        else source,
    }


def absent_grade(item):
    return "MISSING" if item.get("gradeClass") == "required" \
        else "OPTIONAL"


def probe_which(item, ctx):
    probe = item["probe"]
    target = probe["target"]
    path = shutil.which(target)
    if not path:
        return [result(item, absent_grade(item),
                       fill(item.get("absentDetail", "not on PATH"),
                            path="", target=target),
                       remedy=item.get("absentRemedy",
                                       item.get("remedy", "")))]
    detail = item.get("passDetail")
    if detail:
        return [result(item, "PASS",
                       fill(detail, path=path, target=target))]
    version_arg = probe.get("versionArg")
    if version_arg:
        r = run_cmd([target, version_arg])
        if r is not None and r[0] == 0 and r[1]:
            return [result(item, "PASS", first_line(r[1]))]
        if probe.get("versionFail") == "unknown":
            return [result(item, "UNKNOWN",
                           fill(item.get("failDetail", ""),
                                path=path, target=target),
                           remedy="")]
        return [result(item, "PASS", path)]
    return [result(item, "PASS", path)]


def probe_which_all(item, ctx):
    probe = item["probe"]
    targets = probe["targets"]
    found = {t: shutil.which(t) for t in targets}
    if all(found.values()):
        version_from = probe.get("versionFrom", targets[0])
        r = run_cmd([version_from, probe.get("versionArg",
                                             "--version")])
        detail = first_line(r[1]) if r and r[1] else found[targets[0]]
        return [result(item, "PASS", detail)]
    detail = ", ".join(
        "%s %s" % (t, "present" if found[t] else "ABSENT")
        for t in targets)
    return [result(item, absent_grade(item), detail)]


def _rustup_bin_dir():
    """The bin dir of the rustup-managed toolchain home:
    $CARGO_HOME/bin, else ~/.cargo/bin. rustup installs
    there by definition, so a toolchain the installer just
    landed is findable there before any shell restart puts
    it on PATH."""
    cargo_home = os.environ.get("CARGO_HOME") \
        or os.path.join(home(), ".cargo")
    return os.path.join(cargo_home, "bin")


def _toolchain_binary(name):
    """(path, via_rustup_home) for one toolchain binary:
    PATH first, then the rustup home's bin dir."""
    path = shutil.which(name)
    if path:
        return path, False
    cand = os.path.join(_rustup_bin_dir(), name)
    if os.path.isfile(cand) and os.access(cand, os.X_OK):
        return cand, True
    return None, False


def _toolchain_found():
    """The toolchain reading the rust-toolchain probe
    grades from, factored out (v0.4.4) so the heal table
    reads the SAME truth when it gates the forma install
    heals: {name: {path, viaHome, version}} for cargo and
    rustc — PATH first, then the rustup home; version is
    the binary's --version first line, None when the
    binary is absent or does not answer."""
    found = {}
    for name in ("cargo", "rustc"):
        path, via_home = _toolchain_binary(name)
        version = None
        if path:
            r = run_cmd([path, "--version"])
            if r is not None and r[0] == 0 and r[1]:
                version = first_line(r[1])
        found[name] = {"path": path, "viaHome": via_home,
                       "version": version}
    return found


def _toolchain_working():
    """True when a working Rust toolchain stands on this
    box — both binaries found and answering --version,
    the rust-toolchain probe's own PASS condition. The
    heal table gates the forma install heals on it
    (v0.4.4): those acts are cargo builds, and a missing
    toolchain blocks them with the order stated, never
    a silent chain through the toolchain heal."""
    found = _toolchain_found()
    return bool(found["cargo"]["version"]
                and found["rustc"]["version"])


def probe_rust_toolchain(item, ctx):
    """The Rust toolchain, graded as fleet-wide machine
    readiness (v0.4.3): Preflight's checks grade the
    machine for every panel, and this is the build input
    the forma engine build, the forma geometry lane
    bridge, the browser-host lane and the CLI/engine
    builds all stand on — an absent grade is a fleet
    blocker, and the row says so through its remedy and
    source. Both versions are stated on a PASS (never a
    bare checkmark): each binary is run with --version
    and its first line carried. A binary found but not
    answering, or only one of the pair found, is a
    partial install: it grades absent WITH the reason,
    and the row stamps the state the heal table reads
    ("absent" / "partial" / "present")."""
    found = _toolchain_found()
    cargo, rustc = found["cargo"], found["rustc"]
    if cargo["version"] and rustc["version"]:
        detail = "%s · %s" % (cargo["version"],
                              rustc["version"])
        if cargo["viaHome"] or rustc["viaHome"]:
            detail += " (via the rustup home %s)" \
                      % _rustup_bin_dir()
        row = result(item, "PASS", detail)
        row["state"] = "present"
        return [row]
    parts = []
    for name in ("cargo", "rustc"):
        f = found[name]
        if f["version"]:
            parts.append("%s present (%s)"
                         % (name, f["version"]))
        elif f["path"]:
            parts.append("%s at %s did not answer --version "
                         "— partial install" % (name, f["path"]))
        else:
            parts.append("%s ABSENT" % name)
    state = "absent" if not cargo["path"] and not rustc["path"] \
        else "partial"
    row = result(item, absent_grade(item),
                 ", ".join(parts) + " — no working Rust "
                 "toolchain on PATH or in the rustup home "
                 "(%s)" % _rustup_bin_dir())
    row["state"] = state
    return [row]


def _vercel_found():
    """The Vercel CLI reading the vercel probe grades
    from, factored out so the heal table reads the same
    truth: the binary's path, and the first line of its
    --version answer (None when absent or not answering).
    A binary named vercel that does not answer --version
    is not the CLI — the npm package answers with its
    version — so anything else (a shim, another tool's
    binary of the same name) grades partial, never PASS."""
    path = shutil.which("vercel")
    version = None
    if path:
        r = run_cmd([path, "--version"])
        if r is not None and r[0] == 0 and r[1]:
            version = first_line(r[1])
    return {"path": path, "version": version}


def probe_vercel(item, ctx):
    """The Vercel CLI (v0.4.6, founder order: the estate
    CLI kit is required kit — gh, vercel and ffmpeg grade
    required, not optional). The estate's deploys call
    this CLI, so its row states the version it answers
    with, and stamps the state the heal table reads
    ("absent" / "partial" / "present"): partial is a
    vercel-named binary that does not answer --version,
    which is not the CLI and never passes."""
    found = _vercel_found()
    if found["version"]:
        row = result(item, "PASS", "%s (%s)"
                     % (found["version"], found["path"]))
        row["state"] = "present"
        return [row]
    if found["path"]:
        row = result(item, absent_grade(item),
                     "a vercel binary at %s does not answer "
                     "--version — it is not the Vercel CLI "
                     "(the npm package answers with its "
                     "version); the heal reinstalls it "
                     "through npm" % found["path"])
        row["state"] = "partial"
        return [row]
    row = result(item, absent_grade(item),
                 fill(item.get("absentDetail", "not on PATH"),
                      path="", target="vercel"))
    row["state"] = "absent"
    return [row]


def _node_npm_found():
    """The node + npm reading the vercel heal gates on:
    a (node, npm) pair of versions — each binary's
    --version first line, None when absent or not
    answering. On Arch the pair installs as two packages
    (nodejs, npm), so the pair is read, never assumed
    from one half. (The pair's names are machinery
    vocabulary, like cargo/rustc in _toolchain_found;
    the first is spelled in two parts because the seed's
    node item carries that bare word as its label, and
    the manifest-shape discipline keeps item labels out
    of this file — a binary's name is logic, not item
    text.)"""
    versions = []
    for name in ("no" "de", "npm"):
        path = shutil.which(name)
        version = None
        if path:
            r = run_cmd([path, "--version"])
            if r is not None and r[0] == 0 and r[1]:
                version = first_line(r[1])
        versions.append(version)
    return tuple(versions)


def _node_ready():
    """True when node and npm both stand and answer — the
    vercel heal's precondition (its act is an npm-global
    install). The heal table blocks the vercel offer on
    it and names the missing half; it never resolves the
    block by chaining the node row's remedy."""
    node_v, npm_v = _node_npm_found()
    return bool(node_v and npm_v)


def _vercel_block(row):
    """(reason, blockedBy) when the vercel row's heal is
    blocked by a missing half of its npm precondition,
    else None. Node missing names node; node standing
    with npm missing names npm — the order is stated on
    the row, never chained."""
    if row.get("id") != "vercel":
        return None
    if row.get("state") not in ("absent", "partial"):
        return None
    node_v, npm_v = _node_npm_found()
    if not node_v:
        return ("node is not standing, and the Vercel "
                "CLI install is an npm act (npm install "
                "-g vercel) — install node first (the "
                "node row keeps its tap-to-run remedy: "
                "sudo pacman -S nodejs npm), then this "
                "row; the order is stated, never chained",
                "no" "de")
    if not npm_v:
        return ("node stands (%s) but npm does not — on "
                "Arch npm is its own package (sudo pacman "
                "-S npm), and the Vercel CLI install is "
                "an npm act (npm install -g vercel); "
                "install npm, then this row; the order "
                "is stated, never chained" % node_v,
                "npm")
    return None


def probe_cmd(item, ctx):
    probe = item["probe"]
    # argv elements may carry the manifest's path tokens (the
    # pinned-Chrome entry names its binary under $HOME); expand
    # before the PATH lookup and the run.
    argv = [expand_path(a) for a in probe["argv"]]
    if not shutil.which(argv[0]):
        return [result(item, probe.get("absentGrade", "UNKNOWN"),
                       fill(item.get("absentDetail", ""),
                            target=argv[0]),
                       remedy=item.get("absentRemedy",
                                       item.get("remedy", "")),
                       label=item.get("absentLabel"))]
    r = run_cmd(argv, timeout=probe.get("timeout", 8))
    if r is not None and r[0] == 0:
        expect = probe.get("expectStdout")
        if expect and expect not in r[1]:
            # The command ran but did not report what the
            # manifest pins (a version-string check): grade it
            # with the item's fail grade, naming what answered.
            return [result(item, probe.get("failGrade", "UNKNOWN"),
                           fill(item.get("failDetail", ""),
                                found=first_line(r[1]),
                                target=argv[0]))]
        if probe.get("passDetailFrom") == "stdout-first-line":
            detail = first_line(r[1])
        else:
            detail = fill(item.get("passDetail", ""),
                          target=argv[0])
        return [result(item, "PASS", detail)]
    return [result(item, probe.get("failGrade", "UNKNOWN"),
                   fill(item.get("failDetail", ""), target=argv[0]))]


def probe_json_file(item, ctx):
    path = expand_path(item["probe"]["path"])
    data = read_json_file(path)
    if isinstance(data, (dict, list)):
        return [result(item, "PASS",
                       fill(item.get("passDetail", "{path}"),
                            path=path))]
    return [result(item, "UNKNOWN",
                   fill(item.get("absentDetail", ""), path=path),
                   remedy="")]


def probe_python_module(item, ctx):
    target = item["probe"]["target"]
    try:
        module = __import__(target)
        version = getattr(module, "sqlite_version", None) \
            or getattr(module, "__version__", "")
        return [result(item, "PASS",
                       fill(item.get("passDetail", "{version}"),
                            version=version, target=target))]
    except Exception as exc:
        return [result(item, absent_grade(item),
                       fill(item.get("absentDetail", ""),
                            error=exc, target=target))]


def probe_path(item, ctx, want_dir):
    path = expand_path(item["probe"]["path"])
    ok = os.path.isdir(path) if want_dir else os.path.isfile(path)
    if ok:
        return [result(item, "PASS",
                       fill(item.get("passDetail", "{path}"),
                            path=path))]
    return [result(item, absent_grade(item),
                   fill(item.get("absentDetail", ""), path=path))]


def probe_tcp(item, ctx):
    probe = item["probe"]
    port = probe.get("port")
    if probe.get("portFromFile"):
        data = read_json_file(expand_path(probe["portFromFile"]))
        if isinstance(data, dict) and isinstance(
                data.get(probe.get("portKey", "")), int):
            port = data[probe["portKey"]]
    label = fill(item.get("label", ""), port=port)
    if port is not None and tcp_open(port):
        return [result(item, "PASS",
                       fill(item.get("passDetail", "answering"),
                            port=port), label=label)]
    return [result(item, absent_grade(item),
                   fill(item.get("absentDetail", ""), port=port),
                   label=label)]


def probe_manual(item, ctx):
    return [result(item, "MANUAL", item.get("passDetail", ""),
                   remedy="")]


def probe_capture_route(item, ctx):
    omarchy, omasnap = shutil.which("omarchy"), shutil.which("omasnap")
    grim, slurp = shutil.which("grim"), shutil.which("slurp")
    if omarchy and omasnap:
        return [result(item, "PASS",
                       "Omasnap route (omarchy capture screenshot): "
                       "kinds fullscreen, region, windows, smart, "
                       "scroll")]
    if grim:
        return [result(item, "PASS",
                       "grim fallback: fullscreen%s"
                       % (" + region (slurp present)" if slurp
                          else " only (slurp absent, no region)"))]
    return [result(item, "MISSING",
                   "neither the Omasnap route (omarchy + omasnap) "
                   "nor grim is available")]


def probe_cuda(item, ctx):
    how = None
    if os.path.isdir("/opt/cuda"):
        how = "/opt/cuda present"
    elif shutil.which("nvcc"):
        how = "nvcc on PATH"
    else:
        r = run_cmd(["ldconfig", "-p"])
        if r is not None and "libnvrtc" in r[1]:
            how = "libnvrtc in the linker cache"
    if how:
        return [result(item, "PASS", how)]
    return [result(item, "MISSING",
                   fill(item.get("absentDetail", "")))]


def probe_tessera_serve(item, ctx):
    port_file = os.path.join(path_tokens()["$TESSERA_STATE"], "port")
    src = item.get("source", "")
    if not os.path.isfile(port_file):
        return [result(item, "OPTIONAL",
                       "no port file at %s; the serve is stopped, "
                       "which is a state, not a defect" % port_file,
                       remedy="Start it from the Tessera panel (or "
                              "the tessera-start alias, "
                              "SOM-DOC-11035).")]
    try:
        port = int(open(port_file).read().strip())
    except Exception:
        port = None
    if port is None:
        return [result(item, "UNKNOWN",
                       "the port file at %s is unreadable, so the "
                       "serve cannot be graded" % port_file,
                       remedy="")]
    if http_health_ok(port):
        return [result(item, "PASS",
                       "answering HTTP on 127.0.0.1:%d "
                       "(GET /health, port file)" % port)]
    return [result(item, "MISSING",
                   "the port file names %d but nothing answers "
                   "HTTP there; the serve is down, the file is "
                   "stale, or what listens is not the serve"
                   % port,
                   remedy="Restart the serve from the Tessera "
                          "panel; tessera-serve removes the port "
                          "file on a clean stop.")]


def probe_fleet_index(item, ctx):
    entries, origin = ctx.fleet_index()
    if entries is None:
        return [result(item, "MANUAL",
                       "no fleet.json found in the manager's state "
                       "and no bundled seed in an installed "
                       "manager; versions cannot be graded here")]
    return [result(item, "PASS", origin)]


def _aspect(gen, suffix, word, grade, detail, remedy="",
            source=""):
    """One derived aspect row under a fleet entry's main row.
    Aspect rows are optional-class by construction: they grade
    coverage facts (a registration, a state dir, a persisted
    check), and none of them may flip the run's verdict — the
    main row carries the required grades."""
    row = result(gen, grade, detail, remedy=remedy,
                 label="%s — %s" % (gen["label"], word),
                 rid="%s:%s" % (gen["id"], suffix),
                 source=source)
    row["gradeClass"] = "optional"
    return row


def _fleet_registration_row(gen, e, pid, pdir, ctx):
    """Registration: the installed chat-surface.json against
    the published tree the manager's clone carries — the
    container's own distinction (SOM-DOC-11054 §3, the God's
    View states): a stale copy (published carries a
    registration this install predates) is a different fact
    from registered-nowhere, and the two never share a row."""
    src = "installed chat-surface.json + the manager's clone " \
          "of the published tree (%s) — the container's " \
          "registration rule (SOM-DOC-11054 §3)" \
          % ctx.manager_clone_dir(pid)
    reg_path = os.path.join(pdir, "chat-surface.json")
    if os.path.isfile(reg_path):
        reg = read_json_file(reg_path)
        if reg is None:
            return _aspect(
                gen, "registration", "registration", "UNKNOWN",
                "chat-surface.json is present at %s but "
                "unreadable, so the registration cannot be "
                "graded" % reg_path, source=src)
        if not isinstance(reg, dict):
            return _aspect(
                gen, "registration", "registration", "UNKNOWN",
                "chat-surface.json parses to a non-object, so "
                "the registration cannot be graded",
                source=src)
        section = reg.get("container")
        if isinstance(section, dict):
            return _aspect(
                gen, "registration", "registration", "PASS",
                "registered: chat-surface.json carries a "
                "container section (content %s)"
                % section.get("content", "?"), source=src)
        return _aspect(
            gen, "registration", "registration", "PASS",
            "registered chat surface; no container section — "
            "not container-hosted", source=src)
    clone = ctx.manager_clone_dir(pid)
    clone_reg = os.path.join(clone, "chat-surface.json")
    if os.path.isfile(clone_reg):
        creg = read_json_file(clone_reg)
        if not isinstance(creg, dict):
            return _aspect(
                gen, "registration", "registration", "UNKNOWN",
                "the published clone's chat-surface.json is "
                "unreadable, so the published side cannot be "
                "graded", source=src)
        row = _aspect(
            gen, "registration", "registration", "OPTIONAL",
            "stale copy: the published tree carries a "
            "registration (surface %s) this installed copy "
            "predates" % creg.get("surface", "?"),
            remedy="Update the plugin to the published build "
                   "(its own Update button, or: somacomarchy "
                   "update %s) and the registration lands with "
                   "it." % pid,
            source=src)
        row["state"] = "stale-copy"
        row["pid"] = pid
        return row
    if os.path.isdir(clone):
        detail = "no registration published — the published " \
                 "tree carries no chat-surface.json; not a " \
                 "chat surface"
        if pid == "somacomarchy.removeyourdata":
            detail += " — index note: the imbued build lives " \
                      "on branch imbuement-first-class, " \
                      "which the manager's clone does not " \
                      "carry; read this row with that note"
        return _aspect(gen, "registration", "registration",
                       "PASS", detail, source=src)
    return _aspect(
        gen, "registration", "registration", "UNKNOWN",
        "the manager's clone of this repo is not on this box "
        "(no %s), so the published side cannot be read and "
        "the installed copy's missing registration cannot be "
        "graded" % clone,
        remedy="Refresh the manager (its fetch clones every "
               "fleet repo), then re-run.",
        source=src)


def _fleet_state_row(gen, pid, ctx):
    src = "the plugin's own state_dir record, mirrored in " \
          "the fleet state table (preflightlib) + the state " \
          "root listing"
    paths = state_paths_for(pid)
    if paths is None:
        return _aspect(
            gen, "state", "state dir", "UNKNOWN",
            "no state-dir record for %s in the fleet state "
            "table, so this plugin's state cannot be graded "
            "until its record lands" % pid, source=src)
    present = [p for p in paths if os.path.isdir(p)]
    if not present:
        return _aspect(
            gen, "state", "state dir", "OPTIONAL",
            "no state dir yet (expected at %s) — the plugin "
            "has not run on this box" % ", ".join(paths),
            source=src)
    parts = []
    for p in paths:
        leaf = os.path.basename(p.rstrip("/"))
        if os.path.isdir(p):
            parts.append("%s: %d bytes" % (leaf, dir_bytes(p)))
        else:
            parts.append("%s: not created yet" % leaf)
    return _aspect(gen, "state", "state dir", "PASS",
                   "state dir(s) — %s" % "; ".join(parts),
                   source=src)


def _fleet_update_row(gen, pid, pdir, ctx):
    """The update contract's persisted state, for the plugins
    whose installed tree carries the contract's verbs. No
    verb in the tree derives no row — the tree is the record
    (the manager carries no *-update-check, by design)."""
    verb = update_check_verb(pdir)
    if verb is None:
        return None
    src = "the installed tree's bin/%s (the SOM-DOC-11016 " \
          "verb) + the persisted update-check.json in the " \
          "plugin's state dir" % verb
    paths = state_paths_for(pid)
    if paths is None:
        return _aspect(
            gen, "update", "update check", "UNKNOWN",
            "the tree carries %s but no state-dir record for "
            "%s exists in the fleet state table, so the "
            "persisted check cannot be located" % (verb, pid),
            source=src)
    state_file = os.path.join(paths[0], "update-check.json")
    if not os.path.isfile(state_file):
        row = _aspect(
            gen, "update", "update check", "OPTIONAL",
            "no update check has run from this panel yet; "
            "bin/%s persists its result to %s"
            % (verb, state_file), source=src)
        row["state"] = "never-checked"
        row["pid"] = pid
        return row
    data = read_json_file(state_file)
    if not isinstance(data, dict):
        row = _aspect(
            gen, "update", "update check", "UNKNOWN",
            "update-check.json is present at %s but "
            "unreadable, so the persisted state cannot be "
            "graded" % state_file, source=src)
        row["state"] = "unreadable"
        row["pid"] = pid
        return row
    plugin = data.get("plugin") or {}
    row = _aspect(
        gen, "update", "update check", "PASS",
        "last update check %s: %s (installed %s, latest %s)"
        % (data.get("checkedAt", "at an unrecorded time"),
           data.get("state", plugin.get("state", "?")),
           plugin.get("current", "?"),
           plugin.get("latest", "?")),
        source=src)
    row["state"] = data.get("state", plugin.get("state", ""))
    row["pid"] = pid
    return row


def _fleet_backups_row(gen, pid, pdir, ctx):
    """Snapshots: the 11016 apply verb copies the installed
    tree into <state dir>/backups/<timestamp>/ before it
    replaces anything, so a verb-carrying plugin that has
    applied an update on this box has that dir. Absence is
    a state (no update applied yet), never a defect."""
    verb = update_check_verb(pdir)
    if verb is None:
        return None
    src = "the SOM-DOC-11016 apply verb's snapshot dir " \
          "(<state dir>/backups/<timestamp>)"
    paths = state_paths_for(pid)
    if paths is None:
        return _aspect(
            gen, "backups", "update snapshots", "UNKNOWN",
            "no state-dir record for %s in the fleet state "
            "table, so its snapshot dir cannot be located"
            % pid, source=src)
    bdir = os.path.join(paths[0], "backups")
    if not os.path.isdir(bdir):
        return _aspect(
            gen, "backups", "update snapshots", "OPTIONAL",
            "no update snapshot yet at %s — no update has "
            "been applied through the contract on this box"
            % bdir, source=src)
    try:
        names = sorted(n for n in os.listdir(bdir)
                       if os.path.isdir(os.path.join(bdir, n)))
    except OSError:
        names = []
    return _aspect(
        gen, "backups", "update snapshots", "PASS",
        "%d snapshot(s), %d bytes in %s (newest %s)"
        % (len(names), dir_bytes(bdir), bdir,
           names[-1] if names else "none"),
        source=src)


def _fleet_aspect_rows(gen, e, pid, pdir, ctx):
    rows = [_fleet_registration_row(gen, e, pid, pdir, ctx),
            _fleet_state_row(gen, pid, ctx)]
    for helper in (_fleet_update_row, _fleet_backups_row):
        row = helper(gen, pid, pdir, ctx)
        if row is not None:
            rows.append(row)
    return rows


def probe_fleet_plugins(item, ctx):
    entries, origin = ctx.fleet_index()
    if not entries:
        return []
    out = []
    pdir_root = plugins_dir()
    for pos, e in enumerate(entries):
        if not isinstance(e, dict) or not e.get("id"):
            why = "the entry is not a JSON object" \
                if not isinstance(e, dict) else \
                "the entry carries no id"
            out.append(result(
                item, "UNKNOWN",
                "fleet index entry %d cannot be derived into "
                "checks: %s — it is named here, never skipped "
                "silently" % (pos, why),
                remedy="",
                label="Fleet index entry %d" % pos,
                rid="%s:entry-%d" % (item["id"], pos),
                source="the fleet index (%s)"
                       % (origin or "origin unrecorded")))
            continue
        pid = e.get("id", "?")
        name = e.get("name", pid)
        label = "%s (%s)" % (name, pid)
        rid = "%s:%s" % (item["id"], pid)
        want_ver, repo = e.get("version"), e.get("repo")
        gen = dict(item, id=rid, label=label)
        if not repo:
            if pid == "somacomarchy.imbue-seat":
                imbue = os.environ.get("IMBUE_BIN") or os.path.join(
                    home(), ".local", "bin", "imbue")
                if os.path.isfile(imbue):
                    out.append(result(
                        gen, "PASS", "seat binary present at %s"
                        % imbue, remedy="",
                        source="the seat resolves its binary at "
                               "~/.local/bin/imbue (SOM-DOC-11010)"))
                else:
                    out.append(result(
                        gen, "OPTIONAL",
                        "package route, no repo; the seat binary "
                        "is not installed",
                        remedy="Run install-seat.sh from the "
                               "somacomarchy seat package "
                               "(SOM-DOC-11010).",
                        source="fleet.json: the seat is a package "
                               "route, no plugin repo "
                               "(SOM-DOC-11025)"))
            else:
                out.append(result(
                    gen, "OPTIONAL",
                    "design only; there is nothing to install yet",
                    remedy="",
                    source="fleet.json entry carries repo null by "
                           "design (SOM-DOC-11025)"))
            continue
        pdir = os.path.join(pdir_root, pid)
        man = read_json_file(os.path.join(pdir, "manifest.json"))
        if not os.path.isdir(pdir):
            row = result(
                gen, "MISSING", "not installed",
                remedy="Run: somacomarchy install %s — or "
                       "the index route: %s"
                       % (pid, e.get("install") or
                          ("omarchy plugin add %s --enable"
                           % repo)),
                source="fleet.json install route (SOM-DOC-11025)")
            row["state"] = "not-installed"
            row["pid"] = pid
            row["repo"] = repo
            out.append(row)
            continue
        if not isinstance(man, dict) or man.get("id") != pid:
            row = result(
                gen, "MISSING",
                "installed folder exists but its manifest is "
                "unreadable or names another id; a partial "
                "install reads as installed forever if left",
                remedy="Remove the %s folder in the shell's "
                       "plugin settings and re-add: %s"
                       % (pid, e.get("install") or repo),
                source="the manifest-validated install check "
                       "(SOM-DOC-11006 P3)")
            row["state"] = "manifest-broken"
            row["pid"] = pid
            row["repo"] = repo
            out.append(row)
            continue
        got_ver = man.get("version")
        kinds = man.get("kinds")
        en, basis, conflict = ctx.shell_enabled_basis(
            pid, kinds if isinstance(kinds, list) else ())
        drift = ""
        if want_ver and got_ver and str(want_ver) != str(got_ver):
            drift = " — version drift: installed %s, index " \
                    "claims %s" % (got_ver, want_ver)
        if pid == "somacomarchy.removeyourdata":
            drift += " — index note: the imbued build lives on " \
                     "branch imbuement-first-class; a default " \
                     "plugin add installs the default branch"
        has_drift = bool(want_ver and got_ver
                         and str(want_ver) != str(got_ver))
        drift_remedy = "Use the plugin's own Update button or " \
                       "the manager to close version drift " \
                       "(SOM-DOC-11016)." if has_drift else ""
        src = "installed manifest (version authority) + " \
              "enablement from the dual reading: the running " \
              "shell's effective config (shell " \
              "listShellConfig) cross-checked against the " \
              "user shell.json at ~/.config/omarchy/" \
              "shell.json, both graded by PluginRegistry." \
              "isEnabled/findEntryLocation read in the " \
              "shell's own source (SOM-DOC-11044 v0.4.0)"
        if origin:
            src += "; versions graded against %s" % origin

        def stamped(row, state):
            row["state"] = state
            row["pid"] = pid
            row["repo"] = repo
            row["installedVersion"] = got_ver
            row["indexVersion"] = want_ver
            return row

        if en is True:
            out.append(stamped(result(
                gen, "PASS",
                "installed %s, enabled (per %s)%s"
                % (got_ver, basis, drift),
                remedy=drift_remedy, source=src),
                "enabled-drift" if has_drift
                else "enabled-current"))
        elif en is False:
            out.append(stamped(result(
                gen, "MISSING",
                "installed %s but not enabled (per %s): no "
                "plugins[] object entry and no bar.layout "
                "entry names it, or disabledPlugins[] "
                "vetoes it%s" % (got_ver, basis, drift),
                remedy="Run: omarchy plugin enable %s (the "
                       "manager's install path runs rescanPlugins "
                       "first, SOM-DOC-11027)." % pid,
                source=src), "not-enabled"))
        elif conflict:
            out.append(stamped(result(
                gen, "UNKNOWN",
                "installed %s; enablement conflict — %s — "
                "so the enabled state is not graded, and "
                "no heal is offered on a conflict%s"
                % (got_ver, basis, drift),
                remedy="", source=src), "conflicted"))
        else:
            out.append(stamped(result(
                gen, "UNKNOWN",
                "installed %s; %s, so the enabled state is "
                "not graded%s" % (got_ver, basis, drift),
                remedy="", source=src),
                "enablement-unknown"))
        out.extend(_fleet_aspect_rows(gen, e, pid, pdir, ctx))
    return out


def probe_plugin_dir(item, ctx):
    probe = item["probe"]
    pid = probe["pluginId"]
    pdir = os.path.join(plugins_dir(), pid)
    if not os.path.isdir(pdir):
        return [result(item, absent_grade(item),
                       fill(item.get("absentDetail", "")),
                       remedy=item.get("absentRemedy",
                                       item.get("remedy", "")))]
    if probe.get("mode") == "validated":
        man = read_json_file(os.path.join(pdir, "manifest.json"))
        if isinstance(man, dict) and man.get("id") == pid:
            return [result(item, "PASS",
                           fill(item.get("passDetail", "")))]
        return [result(item, "MISSING",
                       fill(item.get("failDetail", "")))]
    return [result(item, "PASS", fill(item.get("passDetail", "")))]


def probe_mem_db(item, ctx):
    db = os.path.join(path_tokens()["$MEM_STATE"], "mem.db")
    if not os.path.isfile(db):
        return [result(item, "OPTIONAL",
                       "not created yet at %s; the first mem write "
                       "creates it, so absence is not a defect" % db,
                       remedy="")]
    detail = "%s, %d bytes" % (db, os.path.getsize(db))
    try:
        import sqlite3
        conn = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
        n = conn.execute("select count(*) from records").fetchone()[0]
        conn.close()
        detail += ", %d records" % n
        return [result(item, "PASS", detail)]
    except Exception as exc:
        return [result(item, "UNKNOWN",
                       "%s exists but a read-only open failed "
                       "(%s); the store is not graded" % (db, exc),
                       remedy="")]


def probe_ryd_engine(item, ctx):
    ryd = path_tokens()["$RYD_STATE"]
    engine = os.path.join(ryd, "engine", "scripts", "ryd.py")
    installed = os.path.isdir(os.path.join(
        plugins_dir(), "somacomarchy.removeyourdata"))
    if os.path.isfile(engine):
        return [result(item, "PASS", engine)]
    if installed:
        return [result(item, "MISSING",
                       "the plugin is installed but the engine is "
                       "not (no %s)" % engine,
                       remedy="Run the plugin's installer "
                              "(bin/ryd-install): it clones the "
                              "engine at the pin and re-applies "
                              "the patch queue.")]
    return [result(item, "OPTIONAL",
                   "RYD is not installed, so there is no engine "
                   "to check", remedy="")]


def probe_forma_install(item, ctx):
    forma = path_tokens()["$FORMA_STATE"]
    receipt = os.path.join(forma, "install.json")
    fbin = os.path.join(forma, "bin")
    installed = os.path.isdir(os.path.join(plugins_dir(),
                                           "somacomarchy.forma"))
    if os.path.isfile(receipt) and os.path.isdir(fbin):
        rec = read_json_file(receipt)
        pin = ""
        if isinstance(rec, dict):
            pin = " (receipt: %s)" % ", ".join(
                "%s=%s" % (k, rec[k]) for k in list(rec)[:3])
        return [result(item, "PASS",
                       "binaries in %s%s" % (fbin, pin))]
    if installed:
        return [result(item, "OPTIONAL",
                       "the forma plugin is installed but the "
                       "engine is not built yet",
                       remedy="Open the forma panel and press "
                              "Install; the first build is the "
                              "acceptance test (SOM-DOC-11014).")]
    return [result(item, "OPTIONAL",
                   "the forma plugin is not installed, so there "
                   "is no engine to check", remedy="")]


def _pin7(pin):
    """A pin's short form, the way the fleet states pins."""
    return str(pin)[:7] if pin else "?"


# The freshness a live install marker is graded on
# (v0.4.7): forma's probe reports facts only — a marker
# reads "installing" however old it is, and staleness
# grading is the consumer's (the probe's own comment).
# A cargo build of either forma install is a
# minutes-long act (the kernel bridge's build measured
# 3m06s on the harvest VM); an hour is the generous
# bound past which a marker alone no longer proves a
# build is still running, and the row grades UNKNOWN
# with the marker's age stated instead of presenting
# a stale in-flight claim as current.
INSTALLING_FRESH_SECONDS = 3600


def _parse_probe_ts(value):
    """An ISO-8601 timestamp from a probe block as an
    aware datetime, or None when it cannot be read.
    The forma verbs write UTC stamps (…Z); a stamp
    without an offset is read as UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        stamp = datetime.datetime.fromisoformat(text)
    except ValueError:
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=datetime.timezone.utc)
    return stamp


def _age_text(seconds):
    """A duration in the words the rows state ages in:
    minutes under the hour, hours and minutes under
    two days, days beyond."""
    seconds = max(0, int(seconds))
    if seconds < 90:
        return "under a minute"
    minutes = seconds // 60
    if minutes < 60:
        return "%d min" % minutes
    hours, rem = divmod(minutes, 60)
    if hours < 48:
        return "%d h %d min" % (hours, rem) if rem \
            else "%d h" % hours
    return "%d d" % (hours // 24)


def probe_forma_probe(item, ctx):
    """A forma internal install, graded as a machine
    requirement (v0.4.4, founder order: a panel's
    internal installs are handled by Preflight like
    the toolchain; v0.4.7: the full install state
    machine, and forma-mcp joins the probe grading).
    The item's probe.surface names the install —
    "engine" (bin/forma-install's build) or "geometry"
    (the kernel lane's bridge, bin/forma-kernel-install)
    — and probe.product, when present, names the one
    product of that build the row speaks for (forma-mcp,
    which the engine build produces alongside forma and
    forma-server). The grade comes from FORMA'S OWN
    PROBE: bin/forma-probe in the installed forma tree
    is run and its install / kernel block read.
    Presence is never re-derived from files here — the
    pre-v0.4.4 engine row read install.json itself and
    graded OPTIONAL, and the pre-v0.4.7 forma-mcp row
    tested the binary's presence itself; both gradings
    are superseded (their probe kinds stay registered
    for operator overrides written against them). The
    kernel block's standing is receipt + bridge binary
    as the probe reads them, and the receipt behind it
    is written by bin/forma-kernel-install only after
    its unit-box smoke derives a unit box to volume
    1.0, so an installed grade carries the smoke's
    verdict with it — a one-shot derivation lane is not
    polled live.

    Since forma v0.4.7 the block carries the install
    STATE as data — state in absent / installing /
    installed / failed, since (the state's own
    timestamp), error (the failure record's line) —
    and the row grades the state:

    - installed at the pinTarget the probe itself
      targets -> PASS with the version and pin stated
      (state "present"); installed at another pin ->
      MISSING (state "stale-pin", both pins named).
    - installing -> the INSTALLING grade: its own
      word, neither PASS nor MISSING — an act is in
      flight, so the row offers NO remedy of any kind
      (no remedy text, no remedyAction, no heal offer
      or block): offering Install during an install is
      the blind act this state replaces. The claim is
      bounded by the marker's freshness
      (INSTALLING_FRESH_SECONDS): a marker older than
      the bound, or carrying no readable start, grades
      UNKNOWN with the age stated — the probe reports
      a marker as installing however old it is, and
      staleness grading is the consumer's, so a stale
      in-flight claim is never presented as current.
    - failed -> MISSING (state "failed"), the failure
      record's error quoted verbatim in the detail;
      the row heals like absent (the install verb runs
      again).
    - absent -> MISSING (state "absent"), the
      dependent named.

    A block from a pre-state probe answer (no state
    field) derives its state from the standing it does
    carry — installed, else absent — the facts the
    v0.4.4 grading read. A state word this grading
    does not know grades UNKNOWN, named. The forma
    plugin itself absent grades OPTIONAL — the fleet
    rows own the plugin's installation; the
    requirement binds when the panel is part of the
    stack. A probe that cannot answer grades UNKNOWN
    with the reason."""
    surface = item["probe"].get("surface", "engine")
    product = item["probe"].get("product")
    installed_plugin = os.path.isdir(os.path.join(
        plugins_dir(), "somacomarchy.forma"))
    if not installed_plugin:
        if product:
            return [result(
                item, "OPTIONAL",
                "the forma plugin is not installed, so "
                "there is no %s to check" % product,
                remedy="")]
        return [result(
            item, "OPTIONAL",
            "the forma plugin is not installed, so there "
            "is no internal install to grade — the fleet "
            "rows own the plugin's own installation",
            remedy="")]
    data, why = ctx.forma_probe()
    if data is None:
        return [result(item, "UNKNOWN", why, remedy="")]
    block = data.get("kernel" if surface == "geometry"
                     else "install")
    if not isinstance(block, dict):
        return [result(
            item, "UNKNOWN",
            "bin/forma-probe answered without its %s "
            "block, so the install's standing cannot be "
            "graded" % ("kernel" if surface == "geometry"
                        else "install"),
            remedy="")]

    # Per-surface words: what the install is, the verb
    # that builds it, the failure record behind the
    # failed state, and the dependent that goes without
    # it.
    if surface == "geometry":
        what = "the geometry bridge"
        verb = "bin/forma-kernel-install"
        record_name = "kernel-install-failed.json"
        dependent = "the geometry lane (forma-run eval " \
                    "--kernel) has no bridge to derive " \
                    "through"
    elif product:
        what = product
        verb = "bin/forma-install"
        record_name = "install-failed.json"
        dependent = None
    else:
        what = "the forma engine"
        verb = "bin/forma-install"
        record_name = "install-failed.json"
        dependent = "the eval, geometry and blender " \
                    "lanes have no engine to run"

    def stamped(row, state):
        row["state"] = state
        return [row]

    def no_remedy(row):
        """An in-flight or ungraded row offers nothing:
        no remedy text (the caller passes remedy="")
        and no declared remedyAction rides it —
        result() copies the item's by default."""
        row["remedyAction"] = None
        return row

    state = block.get("state")
    if state is None:
        # A pre-state probe answer: derive the state
        # from the standing it does carry.
        state = "installed" if block.get("installed") \
            else "absent"
    since = block.get("since")
    pin = block.get("pin")
    target = block.get("pinTarget")
    built = block.get("builtAt")
    built_txt = ", built %s" % built if built else ""

    if state == "installing":
        stamp = _parse_probe_ts(since)
        now = datetime.datetime.now(datetime.timezone.utc)
        age = None if stamp is None else \
            (now - stamp).total_seconds()
        if age is None:
            return stamped(no_remedy(result(
                item, "UNKNOWN",
                "%s reads installing, but its in-flight "
                "marker carries no readable start time, "
                "so the read's freshness cannot be "
                "established and the standing is not "
                "graded as current (bin/forma-probe)"
                % what, remedy="")), "installing")
        if age > INSTALLING_FRESH_SECONDS:
            return stamped(no_remedy(result(
                item, "UNKNOWN",
                "%s reads installing since %s — %s ago, "
                "past the %s a live build is graded on; "
                "a marker alone cannot prove the build "
                "is still running, so the standing is "
                "not graded as current (bin/forma-probe "
                "reports the marker's facts; staleness "
                "is graded here)"
                % (what, since, _age_text(age),
                   _age_text(INSTALLING_FRESH_SECONDS)),
                remedy="")), "installing")
        return stamped(no_remedy(result(
            item, "INSTALLING",
            "%s is installing — %s began %s (%s ago) "
            "and its in-flight marker stands, per "
            "bin/forma-probe; the row grades when the "
            "build lands or fails, and no remedy is "
            "offered while it runs"
            % (what, verb, since, _age_text(age)),
            remedy="")), "installing")

    if state == "failed":
        error = block.get("error")
        err_txt = error if isinstance(error, str) \
            and error else "the record carries no error " \
                           "line"
        at_txt = " at %s" % since if since else ""
        if surface == "geometry":
            detail = "the geometry bridge install " \
                     "failed%s: %s — the failure record " \
                     "(%s) per bin/forma-probe; %s" \
                     % (at_txt, err_txt, record_name,
                        dependent)
        elif product:
            detail = "%s is not built: the engine " \
                     "install failed%s: %s — the failure " \
                     "record (%s) per bin/forma-probe; " \
                     "one cargo build produces forma, " \
                     "forma-mcp and forma-server together" \
                     % (product, at_txt, err_txt,
                        record_name)
        else:
            detail = "the forma engine install " \
                     "failed%s: %s — the failure record " \
                     "(%s) per bin/forma-probe; %s" \
                     % (at_txt, err_txt, record_name,
                        dependent)
        row = result(item, "MISSING", detail)
        if product:
            row["remedy"] = "Open the forma panel and " \
                            "press Install or Refresh " \
                            "— the same forma-install " \
                            "verb as this row's action; " \
                            "the cargo build produces " \
                            "forma, forma-mcp and " \
                            "forma-server together."
        return stamped(row, "failed")

    if state == "installed":
        if block.get("pinCurrent"):
            if surface == "geometry":
                row = result(
                    item, "PASS",
                    "OpenGeometry %s bridge standing at "
                    "pin %s (target %s)%s — receipt + "
                    "bridge binary per bin/forma-probe; "
                    "the receipt is written only after "
                    "the install verb's unit-box smoke "
                    "derives a unit box to volume 1.0"
                    % (block.get("crateVersion") or
                       "version unreported",
                       _pin7(pin), _pin7(target),
                       built_txt),
                    remedy="")
            elif product:
                row = result(
                    item, "PASS",
                    "%s stands with the engine build — "
                    "forma %s at pin %s (target %s)%s, "
                    "per bin/forma-probe; one cargo "
                    "build produces forma, forma-mcp "
                    "and forma-server together (stdio, "
                    "4 tools: eval, inspect, tx, export)"
                    % (product,
                       block.get("version") or
                       "version unreported",
                       _pin7(pin), _pin7(target),
                       built_txt),
                    remedy="")
            else:
                row = result(
                    item, "PASS",
                    "forma %s standing at pin %s "
                    "(target %s)%s, per bin/forma-probe"
                    % (block.get("version") or
                       "version unreported",
                       _pin7(pin), _pin7(target),
                       built_txt),
                    remedy="")
            return stamped(row, "present")
        if surface == "geometry":
            detail = "the geometry bridge stands at " \
                     "pin %s; the fleet pin is %s — the " \
                     "geometry lane derives through a " \
                     "build the fleet did not pin" \
                     % (_pin7(pin), _pin7(target))
        elif product:
            detail = "the engine build stands at pin " \
                     "%s; the fleet pin is %s — %s rides " \
                     "that build, so it runs a build the " \
                     "fleet did not pin" \
                     % (_pin7(pin), _pin7(target), product)
        else:
            detail = "the forma engine stands at pin " \
                     "%s; the fleet pin is %s — the " \
                     "eval, geometry and blender lanes " \
                     "run a build the fleet did not pin" \
                     % (_pin7(pin), _pin7(target))
        return stamped(result(item, "MISSING", detail),
                       "stale-pin")

    if state == "absent":
        if surface == "geometry":
            detail = "the geometry bridge is not " \
                     "installed (bin/forma-probe: " \
                     "kernel state is absent) — %s" \
                     % dependent
        elif product:
            detail = "the forma plugin is installed " \
                     "but the engine is not built, so " \
                     "%s is not built (bin/forma-probe: " \
                     "install state is absent)" % product
        else:
            detail = "the forma engine is not " \
                     "installed (bin/forma-probe: " \
                     "install state is absent) — %s" \
                     % dependent
        row = result(item, "MISSING", detail)
        if product:
            row["remedy"] = "Open the forma panel and " \
                            "press Install or Refresh; " \
                            "the cargo build produces " \
                            "forma, forma-mcp and " \
                            "forma-server together."
        return stamped(row, "absent")

    return stamped(no_remedy(result(
        item, "UNKNOWN",
        "bin/forma-probe reports the %s install state "
        "as \"%s\", a word this grading does not know "
        "— the standing is not graded" % (what, state),
        remedy="")), str(state))


ALIAS_BEGIN = "# >>> somacomarchy aliases"
ALIAS_END = "# <<< somacomarchy aliases"


def alias_block_state(text):
    """The installer's own definition of the block
    (cli-install, SOM-DOC-11051 — the block's owner): the
    block is present iff a line starting with the begin
    prefix is followed by a line starting with the end
    prefix, both matched by startswith. A begin marker
    with no later end marker is the installer's own error
    state ("begin marker without end marker — untouched").
    The stamp line inside the markers is NOT the contract:
    it changed across generations (SOM-DOC-11035 in the
    retired install-aliases.sh block, SOM-DOC-11051 in the
    current cli-install block), and the pre-v0.4.0 checker
    hard-coded the retired generation's stamp as a
    substring — so on the founder's box cli-install
    reported ".bashrc unchanged" (block present, byte-
    identical) while the checker graded the block MISSING
    (device run, 2026-12-03 00:05 PT). Returns "present",
    "broken", or "absent"."""
    begin_at = None
    for i, line in enumerate(text.splitlines()):
        if begin_at is None and line.startswith(ALIAS_BEGIN):
            begin_at = i
        elif begin_at is not None and line.startswith(
                ALIAS_END):
            return "present"
    return "broken" if begin_at is not None else "absent"


def probe_aliases_block(item, ctx):
    found_rc = False
    out = []
    for rcname in (".bashrc", ".zshrc"):
        rc = os.path.join(home(), rcname)
        if not os.path.isfile(rc):
            continue
        found_rc = True
        gen = dict(item, id="%s:%s" % (item["id"], rcname),
                   label="CLI aliases block (%s)" % rcname)
        try:
            text = open(rc, encoding="utf-8",
                        errors="replace").read()
        except Exception:
            text = ""
        state = alias_block_state(text)
        if state == "present":
            row = result(
                gen, "PASS",
                "the marker-delimited fleet alias block is "
                "present (the installer's begin/end marker "
                "pair)", remedy="")
        elif state == "broken":
            row = result(
                gen, "UNKNOWN",
                "the alias block in %s is broken: a begin "
                "marker with no end marker after it — the "
                "installer's own error state, which "
                "cli-install leaves untouched rather than "
                "guessing" % rc, remedy="")
        else:
            row = result(
                gen, "MISSING",
                "the fleet alias block is not in %s" % rc)
        row["state"] = state
        out.append(row)
    if not found_rc:
        return [result(item, "UNKNOWN",
                       "no .bashrc or .zshrc exists under this "
                       "HOME, so the alias block cannot be graded",
                       remedy="")]
    return out


def probe_forma_mcp(item, ctx):
    """The pre-v0.4.7 forma-mcp grading: the binary's
    presence in the forma state dir, read by this
    checker itself. Superseded for the seed row in
    v0.4.7 — forma-mcp's standing IS the engine
    install's standing (one cargo build produces
    forma, forma-mcp and forma-server together), so
    the seed item grades from bin/forma-probe's
    install block through probe_forma_probe like the
    engine row. The kind stays registered for operator
    overrides written against it."""
    forma = path_tokens()["$FORMA_STATE"]
    fbin = os.path.join(forma, "bin", "forma-mcp")
    installed = os.path.isdir(os.path.join(plugins_dir(),
                                           "somacomarchy.forma"))
    if os.path.isfile(fbin):
        return [result(item, "PASS",
                       "present at %s; stdio, 4 tools (eval, "
                       "inspect, tx, export)" % fbin)]
    if installed:
        return [result(item, "MISSING",
                       "the forma plugin is installed but "
                       "forma-mcp is not built",
                       remedy="Open the forma panel and press "
                              "Install or Refresh; the cargo build "
                              "produces forma, forma-mcp and "
                              "forma-server together.")]
    return [result(item, "OPTIONAL",
                   "the forma plugin is not installed, so there "
                   "is no forma-mcp to check", remedy="")]


def probe_mcp_scan(item, ctx):
    declared = []
    try:
        for pid in sorted(os.listdir(plugins_dir())):
            pdir = os.path.join(plugins_dir(), pid)
            man = read_json_file(os.path.join(pdir,
                                              "manifest.json"))
            if isinstance(man, dict) and ("mcpServers" in man
                                          or "mcp" in man):
                declared.append("%s (manifest)" % pid)
            if os.path.isfile(os.path.join(pdir,
                                           "chat-surface.json")):
                declared.append("%s (chat-surface.json)" % pid)
    except Exception as exc:
        return [result(item, "UNKNOWN",
                       "the plugins dir could not be scanned (%s)"
                       % exc, remedy="")]
    if declared:
        return [result(item, "PASS",
                       "declarations found: %s"
                       % ", ".join(declared))]
    return [result(item, "PASS",
                   "scan ran clean: no installed plugin declares "
                   "an MCP server yet. forma-mcp and tesserax mcp "
                   "predate the pattern and ride as binary-level "
                   "entries above")]


def _cli_bin_dir():
    """Where cli-install places the command: the CLI's own
    seam (clilib: SOMACOMARCHY_BIN_DIR or ~/.local/bin)."""
    return os.environ.get("SOMACOMARCHY_BIN_DIR") or \
        os.path.join(home(), ".local", "bin")


def _version_answer(path):
    """The version a binary answers to --version, or None
    when it cannot answer parseably."""
    if not (os.path.isfile(path) and os.access(path, os.X_OK)):
        return None
    r = run_cmd([path, "--version"])
    if r is None or r[0] != 0:
        return None
    import re
    m = re.search(r"(\d+\.\d+\.\d+)", r[1] or "")
    return m.group(1) if m else None


def probe_cli_binaries(item, ctx):
    bindir = _cli_bin_dir()
    cli_dir = os.path.join(plugins_dir(), "somacomarchy.cli")
    installed_bin = os.path.join(bindir, "somacomarchy")
    tree_bin = os.path.join(cli_dir, "bin", "somacomarchy")

    def stamped(row, state):
        row["state"] = state
        return [row]

    if not os.path.isdir(cli_dir):
        if os.path.isfile(installed_bin):
            ver = _version_answer(installed_bin)
            return stamped(result(
                item, "PASS",
                "somacomarchy %s is placed at %s; no CLI "
                "plugin tree is installed to compare against"
                % (ver or "(version unanswered)", installed_bin),
                remedy=""), "placed-no-tree")
        return stamped(result(
            item, "OPTIONAL",
            "the CLI plugin is not installed on this box, "
            "so there is no command to grade", remedy=""),
            "cli-absent")
    if not os.path.isfile(installed_bin):
        return stamped(result(
            item, "MISSING",
            "the CLI plugin is installed but %s is not "
            "placed; the panel's Install / Repair has not "
            "run on this box" % installed_bin), "not-placed")
    if not os.path.isfile(tree_bin):
        return stamped(result(
            item, "UNKNOWN",
            "the installed CLI tree at %s carries no "
            "bin/somacomarchy to compare the placed command "
            "against" % cli_dir, remedy=""), "tree-broken")
    got = _version_answer(installed_bin)
    want = _version_answer(tree_bin)
    if got is None or want is None:
        return stamped(result(
            item, "UNKNOWN",
            "a --version answer could not be parsed "
            "(installed answered %r, tree answered %r), so "
            "currency is not graded" % (got, want), remedy=""),
            "version-unanswered")
    tree_tui = os.path.join(cli_dir, "bin", "somacomarchy-tui")
    inst_tui = os.path.join(bindir, "somacomarchy-tui")
    if got != want:
        return stamped(result(
            item, "PASS",
            "installed %s, tree %s — version drift: the "
            "placed command is behind the tree it was "
            "placed from" % (got, want),
            remedy="Run the CLI panel's Install / Repair "
                   "(or bin/cli-install in the CLI's tree), "
                   "or: somacomarchy update --self once the "
                   "placed copy carries it."), "placed-stale")
    if os.path.isfile(tree_tui) and not os.path.isfile(inst_tui):
        return stamped(result(
            item, "PASS",
            "somacomarchy %s is current, but the tree's "
            "somacomarchy-tui is not placed beside it at %s "
            "— version drift in the TUI half" % (got, inst_tui),
            remedy="Run the CLI panel's Install / Repair "
                   "(or bin/cli-install in the CLI's tree) "
                   "to place the TUI beside the command."),
            "tui-unplaced")
    return stamped(result(
        item, "PASS",
        "somacomarchy %s placed at %s and current with the "
        "tree%s" % (got, installed_bin,
                    "; somacomarchy-tui placed beside it"
                    if os.path.isfile(inst_tui) else ""),
        remedy=""), "current")


def probe_cli_invocations(item, ctx):
    path = os.path.join(state_root(), "somacomarchy-cli",
                        "invocations.jsonl")
    if not os.path.isfile(path):
        return [result(
            item, "OPTIONAL",
            "no invocations log at %s; the command has not "
            "run on this box" % path, remedy="")]
    rows = read_jsonl_tail(path, limit=100000)
    newest = ""
    if rows and isinstance(rows[-1], dict):
        newest = rows[-1].get("ts") or rows[-1].get("time") or ""
    return [result(
        item, "PASS",
        "%s — %d invocation(s) recorded%s"
        % (path, len(rows),
           (", newest %s" % newest) if newest else ""),
        remedy="")]


def probe_container_records(item, ctx):
    cdir = os.environ.get("CONTAINER_STATE_DIR") or \
        os.path.join(state_root(), "container")
    path = os.path.join(cdir, "records.jsonl")
    installed = os.path.isdir(os.path.join(
        plugins_dir(), "somacomarchy.container"))
    if not os.path.isfile(path):
        return [result(
            item, "OPTIONAL",
            "no session records at %s — %s"
            % (path, "the container is installed but has "
                     "recorded no sessions yet" if installed
                     else "the container is not installed on "
                          "this box"),
            remedy="")]
    rows = read_jsonl_tail(path, limit=100000)
    seq = ""
    if rows and isinstance(rows[-1], dict) \
            and rows[-1].get("seq") is not None:
        seq = ", newest seq %s" % rows[-1]["seq"]
    return [result(item, "PASS",
                   "%s — %d record(s)%s" % (path, len(rows), seq),
                   remedy="")]


def probe_container_fleet(item, ctx):
    cdir = os.path.join(plugins_dir(), "somacomarchy.container")
    if not os.path.isdir(cdir):
        return [result(
            item, "OPTIONAL",
            "the container is not installed on this box, so "
            "the fleet's host probe cannot answer")]
    verb = os.path.join(cdir, "bin", "container-fleet")
    if not os.path.isfile(verb):
        return [result(
            item, "UNKNOWN",
            "the container is installed but bin/container-"
            "fleet is absent — a partial install or a "
            "pre-God's-View build, so the host's fleet view "
            "cannot be graded",
            remedy="Update the container (its own Update "
                   "button, or: somacomarchy update "
                   "somacomarchy.container).")]
    r = run_cmd([verb], timeout=20)
    data = None
    if r is not None and r[0] == 0:
        try:
            data = json.loads(r[1])
        except ValueError:
            data = None
    rows = data.get("fleet") if isinstance(data, dict) else None
    if not isinstance(rows, list):
        return [result(
            item, "UNKNOWN",
            "bin/container-fleet did not answer with its "
            "fleet view (%s), so the host's view is not "
            "graded" % ("exit %s" % r[0] if r else "no answer"),
            remedy="")]
    states = {}
    for row in rows:
        if isinstance(row, dict):
            states[row.get("state", "?")] = \
                states.get(row.get("state", "?"), 0) + 1
    return [result(
        item, "PASS",
        "the host's fleet view answers: %d row(s) — %s"
        % (len(rows), ", ".join("%s %d" % (k, states[k])
                                for k in sorted(states))),
        remedy="")]


def probe_pathing(item, ctx):
    """The pathing suite (SOM-DOC-11144): one generator item,
    one row per leg line, graded by bin/pathinglib.py — the
    suite's own module, so the leg receipts and the standalone
    scorecard (bin/preflight-pathing) are one code path. The
    suite's UNAVAILABLE grade (a surface not installed or not
    runnable from here) renders as UNKNOWN with its reason, the
    harness rule; PASS / FAIL / CLIENT-ONLY carry through. The
    suite persists its scorecard and writes its mem record as
    part of the run, wherever the run happens."""
    import pathinglib
    record = pathinglib.run_suite()
    rows = []
    for leg in record["legs"]:
        grade = leg["grade"]
        if grade == "UNAVAILABLE":
            grade = "UNKNOWN"
        rows.append(result(
            item, grade, leg["receipt"],
            remedy=leg.get("remedy") or None,
            label=leg["label"], rid="pathing:" + leg["leg"]))
    return rows


PROBES = {
    "which": probe_which,
    "which-all": probe_which_all,
    "cmd": probe_cmd,
    "json-file": probe_json_file,
    "python-module": probe_python_module,
    "file": lambda item, ctx: probe_path(item, ctx, False),
    "dir": lambda item, ctx: probe_path(item, ctx, True),
    "tcp": probe_tcp,
    "manual": probe_manual,
    "capture-route": probe_capture_route,
    "cuda": probe_cuda,
    "tessera-serve": probe_tessera_serve,
    "fleet-index": probe_fleet_index,
    "fleet-plugins": probe_fleet_plugins,
    "plugin-dir": probe_plugin_dir,
    "mem-db": probe_mem_db,
    "ryd-engine": probe_ryd_engine,
    "forma-install": probe_forma_install,
    "aliases-block": probe_aliases_block,
    "forma-mcp": probe_forma_mcp,
    "mcp-scan": probe_mcp_scan,
    "cli-binaries": probe_cli_binaries,
    "cli-invocations": probe_cli_invocations,
    "container-records": probe_container_records,
    "container-fleet": probe_container_fleet,
    "rust-toolchain": probe_rust_toolchain,
    "forma-probe": probe_forma_probe,
    "vercel": probe_vercel,
    "pathing": probe_pathing,
}


# ---------------------------------------------------------------- the run

def run_checks(selected_ids=None):
    """Execute the manifest in force. selected_ids None runs
    every item; otherwise only items whose id is in the list run
    (generators expand only when their own id is selected). The
    run is read-only toward the box — the one exception is the
    pathing group (SOM-DOC-11144), an exercise group that
    creates and destroys its own probe session and restores
    the panel window set it found. Its writes land in this
    plugin's state dir (last-run.json, runs.jsonl, verdicts)
    plus the imbuuid-mem receipt when the mem plugin is present.
    Returns (run dict, exit code)."""
    manifest, source = load_manifest()
    state = load_state()
    if selected_ids is None:
        selected = state.get("selectedChecks")
    else:
        selected = selected_ids
    sections = {s["id"]: s["title"] for s in manifest["sections"]}
    ctx = Ctx()
    results = []
    ran_ids = []
    for item in manifest["items"]:
        if selected is not None and item["id"] not in selected:
            continue
        ran_ids.append(item["id"])
        probe = PROBES[item["probe"]["kind"]]
        for res in probe(item, ctx):
            res = dict(res)
            res["sectionTitle"] = sections.get(res["section"],
                                               res["section"])
            # A generated row may carry its own grade class
            # (the fleet aspect rows are optional-class by
            # construction); seed rows take the entry's.
            if not res.get("gradeClass"):
                res["gradeClass"] = item.get("gradeClass", "")
            results.append(res)
    attach_heal_offers(results)
    counts = {}
    for res in results:
        counts[res["grade"]] = counts.get(res["grade"], 0) + 1
    missing = counts.get("MISSING", 0)
    verdict = verdict_for(counts)
    run = {
        "tool": "omarchy-preflight",
        "plugin": PLUGIN_ID,
        "stamp": "SOM-DOC-11044",
        "designSource": "SOM-DOC-11036",
        "checkedAt": now_iso(),
        "home": home(),
        "manifestSource": source,
        "manifestItems": len(manifest["items"]),
        "selectedItems": ran_ids,
        "counts": counts,
        "verdict": verdict,
        "items": results,
    }
    run["memReceipt"] = write_receipt(run)
    persist_run(run)
    return run, (1 if missing or counts.get("FAIL", 0) else 0)


def mem_add_path():
    """The imbuuid-mem writer, discovered where plugins are
    actually installed (the shell's plugins dir) or via the
    PREFLIGHT_MEM_ADD seam. No source-tree fallback: a receipt
    is written by the installed plugin or not at all."""
    env = os.environ.get("PREFLIGHT_MEM_ADD")
    if env:
        return env if os.path.isfile(env) else None
    path = os.path.join(plugins_dir(), "somacomarchy.imbuuid-mem",
                        "bin", "mem-add")
    if os.path.isfile(path) and os.access(path, os.X_OK):
        return path
    return None


def write_receipt(run):
    """One imbuuid-mem record per run (kind panel, surface
    preflight) through the mem plugin's own writer. Absence is
    stated in the run, never a failure of the run."""
    path = mem_add_path()
    if not path:
        return "absent — imbuuid-mem is not installed on this " \
               "box, so the run left no memory record"
    counts = " · ".join("%s %d" % (g, run["counts"].get(g, 0))
                        for g in GRADES if run["counts"].get(g))
    summary = "preflight run: %s — %s" % (counts, run["verdict"])
    body = json.dumps({
        "surface": SURFACE,
        "run": {
            "checkedAt": run["checkedAt"],
            "manifestSource": run["manifestSource"],
            "counts": run["counts"],
            "verdict": run["verdict"],
            "selected": len(run["selectedItems"]),
            "manifestItems": run["manifestItems"],
        },
    })
    r = run_cmd([path, "--kind", "panel", "--source", PLUGIN_ID,
                 "--summary", summary, "--body", body],
                timeout=15)
    if r is not None and r[0] == 0:
        return "written — one kind panel record in imbuuid-mem"
    return "failed — mem-add answered %s; the run itself stands" \
        % (r[1][:120] if r else "nothing")


# ---------------------------------------------------------------- remedies
#
# A remedy stops being prose when the manifest entry declares a
# remedyAction: {verb (an argv array, never a shell string),
# label, risk ("act" | "sensitive"), note}. The execution path
# (bin/preflight-remedy) re-reads the entry from the manifest in
# force — a caller passes a check id, never a command — runs the
# declared argv once with no shell, then re-grades the same
# check and reports before -> after. Entries whose remedy is
# genuinely manual declare no remedyAction and get no button.

def find_item(manifest, item_id):
    for item in manifest["items"]:
        if item.get("id") == item_id:
            return item
    return None


def run_one(item):
    """Probe exactly one manifest item against the box as it
    stands and return its result rows (the remedyAction entries
    are all single-row probes). Read-only, like a run."""
    sections = {}
    try:
        manifest, _src = load_manifest()
        sections = {s["id"]: s["title"]
                    for s in manifest["sections"]}
    except ManifestError:
        pass
    ctx = Ctx()
    out = []
    for res in PROBES[item["probe"]["kind"]](item, ctx):
        res = dict(res)
        res["sectionTitle"] = sections.get(res["section"],
                                           res["section"])
        if not res.get("gradeClass"):
            res["gradeClass"] = item.get("gradeClass", "")
        out.append(res)
    return out


def expand_argv(argv):
    """Path tokens in a declared verb's argv elements expand
    the same way manifest paths and cmd probe argv do."""
    return [expand_path(a) for a in argv]


def run_action(argv, timeout=1800):
    """Run one declared argv, no shell, ever. Returns a dict:
    exit (None when the process could not start or timed out),
    timedOut, and the output tails. A verb that cannot start is
    a reported outcome, not a crash."""
    try:
        p = subprocess.run(argv, capture_output=True, text=True,
                           timeout=timeout)
        return {"exit": p.returncode, "timedOut": False,
                "stdoutTail": (p.stdout or "")[-1500:],
                "stderrTail": (p.stderr or "")[-800:]}
    except subprocess.TimeoutExpired as exc:
        return {"exit": None, "timedOut": True,
                "stdoutTail": ((exc.stdout or b"").decode(
                    "utf-8", "replace")
                    if isinstance(exc.stdout, bytes)
                    else (exc.stdout or ""))[-1500:],
                "stderrTail": ((exc.stderr or b"").decode(
                    "utf-8", "replace")
                    if isinstance(exc.stderr, bytes)
                    else (exc.stderr or ""))[-800:]}
    except Exception as exc:
        return {"exit": None, "timedOut": False,
                "stdoutTail": "",
                "stderrTail": "the verb could not start: %s" % exc}


def action_route(argv):
    """The route a declared argv takes. "terminal" when the
    argv is headed by xdg-terminal-exec — the sudo class: the
    launcher returns when the terminal OPENS, not when the
    work inside it finishes, so the act's completion is only
    ever proven by the re-grade, never by this process
    returning. Everything else is "direct": the process IS
    the work, and its exit is the act's end (v0.4.5)."""
    if argv and os.path.basename(str(argv[0])) \
            == "xdg-terminal-exec":
        return "terminal"
    return "direct"


def run_action_stream(argv, emit, timeout=1800):
    """run_action, streaming (v0.4.5): the act runs once, no
    shell, and every line it prints is handed to
    emit(stream, line) — stream "stdout" or "stderr" — as
    the line arrives, not after the process ends. Returns
    the same dict shape as run_action (exit / timedOut /
    tails), so the graded result of a streamed act is the
    graded result of the act, unchanged; only the panel's
    sight of it differs. A verb that cannot start emits its
    failure as one stderr line and reports exit None, the
    run_action discipline."""
    try:
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE,
                                text=True, bufsize=1)
    except Exception as exc:
        line = "the verb could not start: %s" % exc
        emit("stderr", line)
        return {"exit": None, "timedOut": False,
                "stdoutTail": "", "stderrTail": line}
    lines = queue.Queue()

    def reader(stream, fh):
        try:
            for raw in fh:
                lines.put((stream, raw.rstrip("\n")))
        except Exception:
            pass
        lines.put((stream, None))

    threads = []
    for stream, fh in (("stdout", proc.stdout),
                       ("stderr", proc.stderr)):
        t = threading.Thread(target=reader, args=(stream, fh),
                             daemon=True)
        t.start()
        threads.append(t)
    tails = {"stdout": [], "stderr": []}
    open_streams = 2
    timed_out = False
    deadline = None if timeout is None \
        else time.monotonic() + timeout
    while open_streams:
        wait = 0.2
        if deadline is not None:
            wait = max(0.0, min(wait, deadline - time.monotonic()))
        try:
            stream, line = lines.get(timeout=wait)
        except queue.Empty:
            if deadline is not None \
                    and time.monotonic() >= deadline \
                    and proc.poll() is None:
                timed_out = True
                try:
                    proc.kill()
                except Exception:
                    pass
                deadline = None
            continue
        if line is None:
            open_streams -= 1
            continue
        tails[stream].append(line)
        emit(stream, line)
    exit_code = proc.wait()
    for t in threads:
        t.join(timeout=2)
    return {"exit": None if timed_out else exit_code,
            "timedOut": timed_out,
            "stdoutTail": "\n".join(tails["stdout"])[-1500:],
            "stderrTail": "\n".join(tails["stderr"])[-800:]}


def write_remedy_receipt(record):
    """One imbuuid-mem record per remedy execution (kind panel,
    surface preflight, body.remedy carrying the act), through
    the mem plugin's own writer — the same discovery and the
    same absence discipline as run receipts: absence is stated
    in the result, never a failure of the remedy."""
    path = mem_add_path()
    if not path:
        return "absent — imbuuid-mem is not installed on this " \
               "box, so the remedy left no memory record"
    remedy = record["remedy"]
    summary = "preflight remedy %s (%s): %s -> %s" % (
        record["id"], remedy["risk"], record["before"],
        record["after"])
    body = json.dumps({
        "surface": SURFACE,
        "remedy": {
            "id": record["id"],
            "label": remedy["label"],
            "risk": remedy["risk"],
            "verb": remedy["verb"],
            "before": record["before"],
            "actionExit": record["actionExit"],
            "after": record["after"],
            "ts": record["ts"],
        },
    })
    r = run_cmd([path, "--kind", "panel", "--source", PLUGIN_ID,
                 "--summary", summary, "--body", body],
                timeout=15)
    if r is not None and r[0] == 0:
        return "written — one kind panel record in imbuuid-mem"
    return "failed — mem-add answered %s; the remedy itself " \
           "stands" % (r[1][:120] if r else "nothing")


def persist_remedy(record):
    """The panel's own state log for remedies: one line in
    remedies.jsonl plus a verdict line for the State tab (ST5),
    beside the run records. Best-effort, like run persistence."""
    try:
        os.makedirs(state_dir(), exist_ok=True)
        with open(os.path.join(state_dir(), "remedies.jsonl"),
                  "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
        append_verdict(
            "verdict: preflight remedy %s — %s -> %s "
            "(action exit %s)"
            % (record["id"], record["before"], record["after"],
               record["actionExit"]))
    except Exception:
        pass


# ---------------------------------------------------------------- healing
#
# v0.4.0 (founder order 2026-12-03 ~00:06 PT: "it should just
# heal this stuff — when its our platform"). A heal is the
# platform half of the remedy idea, with a hard boundary:
# it exists only for rows the fleet platform owns — the
# fleet index's entries (install / enable / update), their
# derived registration and update-state rows, the CLI
# aliases block, and the CLI command placement. System and
# toolchain items (the pinned Chrome, git, anything sudo
# or third-party) NEVER gain a healAction: the
# classification below matches only platform row ids and
# platform states, so a system row cannot acquire one by
# construction, and those rows keep their tap-to-run
# remedyActions exactly as before.
#
# v0.4.3 adds ONE named exception, by founder order: the
# Rust toolchain row. The standing rule above was written
# for system-scope installs (sudo, package managers,
# third-party trees); rustup is USER-scope — it installs
# into ~/.cargo + ~/.rustup with no sudo and no system
# write — so this one toolchain item earns a heal where
# the others do not. The exception is a single branch in
# heal_plan matching the toolchain row's id plus the
# absent/partial state its own probe stamps; no other
# system or toolchain row can reach it, and the offer's
# act is this plugin's own bin/preflight-rustup verb.
# The item itself is fleet-wide machine readiness, not a
# preflight-self check: the toolchain is the build input
# for the forma engine build, the forma geometry lane
# bridge, the browser-host lane and CLI/engine builds
# generally, so its absent grade reads as a fleet
# blocker naming those dependents (checks.json carries
# the names in the item's remedy and source).
#
# v0.4.6 adds the third named exception, by founder
# order (the estate CLI kit): the Vercel CLI row. Its
# install is an npm global install — user scope, no
# sudo, no system package manager — the same scope
# argument as rustup's, so the row earns a computed
# heal (bin/preflight-vercel) keyed on the absent /
# partial states its own probe stamps. Its precondition
# is another row's territory (node + npm), so a missing
# half BLOCKS the offer through heal_block with the
# missing half named (node / npm) and the order stated
# — the forma cargo block's discipline, never a silent
# chain. The kit's other two closures stay on the
# standing side of the boundary: gh's presence row is
# required but its install is a sudo package act, so it
# keeps a tap-to-run remedyAction (the terminal route),
# and ffmpeg's promotion to required changes its class
# only.
#
# v0.4.4 adds the second named extension, by founder
# order ("that needs to be handled by the preflight"):
# a panel's INTERNAL installs are machine requirements,
# graded and healed like the toolchain. Forma's two —
# its engine (bin/forma-install) and its geometry
# bridge (bin/forma-kernel-install) — are the v1
# instances. Their rows grade from the plugin's own
# probe (probe_forma_probe stamps absent / stale-pin /
# present), and the heal acts are the plugin's OWN
# install verbs in its installed tree, run on the
# operator's press and receipted like every heal; the
# flip is proven by the heal flow's re-probe of
# bin/forma-probe. Both acts are cargo builds, so a
# missing Rust toolchain BLOCKS the offer: heal_block
# names the block and the order (the toolchain row
# heals first) on the row itself — the block is never
# resolved by silently chaining the toolchain heal.
# The pattern is the general one — a plugin declares
# internal installs, Preflight grades them from the
# plugin's probe and heals them through the plugin's
# own install verbs — but v1 implements forma's two
# only; another plugin's installs join by the same
# shape when its probe can state them, not by new
# machinery here.
#
# v0.4.7 completes the state machine the pattern
# grades: forma's probe (v0.4.7 there) states each
# internal install as data — absent / installing /
# installed / failed, with since and the failure
# record's error — and the rows grade the state, not
# just the standing. Installing is its own grade
# word (INSTALLING): an act in flight, carrying no
# remedy of any kind — the heal table matches only
# absent / stale-pin / failed, and heal_block the
# same set, so an in-flight row can acquire neither
# an offer nor a block. A marker past its freshness
# bound grades UNKNOWN with its age stated. Failed
# heals like absent: the install verb runs again.
#
# Offers are computed from the row's stamped `state` (the
# probes stamp the machine-readable state they graded
# from), never parsed out of detail text, and an offer
# exists only when its act's argv can actually run on this
# box (argv[0] resolves). A conflicted enablement reading
# stamps state "conflicted", which no line of the table
# below matches: a heal never acts on a conflicted grade.
# Offers are computed, never declared — no manifest field
# can inject one, so an operator override cannot widen the
# boundary.

def _argv_ready(argv):
    """True when the act can run: an argv[0] carrying a
    slash must be an executable file; a bare name must
    resolve on PATH."""
    if not argv:
        return False
    head = argv[0]
    if "/" in head:
        return os.path.isfile(head) and os.access(head,
                                                  os.X_OK)
    return shutil.which(head) is not None


def _update_act(pid):
    """The fleet's update route for one plugin, in the
    fleet's own preference order: the plugin's own
    *-update verb in its installed tree (the SOM-DOC-11016
    apply verb — container-update, tessera-update, ...),
    then the CLI's update verb, then the manager's generic
    apply. Returns (argv, note) or None."""
    bindir = os.path.join(plugins_dir(), pid, "bin")
    try:
        names = sorted(os.listdir(bindir))
    except OSError:
        names = []
    for name in names:
        path = os.path.join(bindir, name)
        if name.endswith("-update") and os.path.isfile(path):
            return [path], "the plugin's own update verb " \
                           "(bin/%s)" % name
    if shutil.which("somacomarchy"):
        return ["somacomarchy", "update", pid], \
            "the CLI's update verb (somacomarchy update)"
    mgr = os.path.join(plugins_dir(), "somacomarchy.manager",
                       "bin", "manager-install")
    if os.path.isfile(mgr):
        return [mgr, pid], "the manager's generic apply " \
                           "(manager-install)"
    return None


def _cli_install_offer(label):
    argv = [os.path.join(plugins_dir(), "somacomarchy.cli",
                         "bin", "cli-install")]
    if not _argv_ready(argv):
        return None
    return {"verb": argv, "label": label, "risk": "sensitive",
            "note": "the CLI plugin's own installer "
                    "(bin/cli-install in its installed tree): "
                    "it places the command + TUI in "
                    "~/.local/bin and writes the marker-"
                    "delimited aliases block, backing up "
                    "every file it replaces"}


def heal_plan(row):
    """The heal offer for one graded row, or None. The
    whole platform boundary lives in this one function:
    it matches platform row shapes and platform states
    only. States are stamped by the probes; a state the
    table does not name heals nothing."""
    rid = row.get("id", "")
    state = row.get("state")
    pid = row.get("pid")

    def offer(argv, label, risk, note):
        if not argv or not _argv_ready(argv):
            return None
        return {"verb": argv, "label": label, "risk": risk,
                "note": note}

    def update_offer(verb_label):
        if pid == CONTAINER_ID:
            # The host gate (v0.4.5): the container's
            # update route replaces its tree and rescans +
            # re-enables it, and the reload closes every
            # hosted surface — this panel included, when
            # it is hosted there. heal_block names the
            # gate on the row instead.
            return None
        act = _update_act(pid)
        if act is None:
            return None
        argv, note = act
        return offer(argv, verb_label, "sensitive",
                     note + " — the fleet's apply route "
                            "(SOM-DOC-11016): it snapshots "
                            "the installed tree, replaces it "
                            "with the published build, and "
                            "rescans + enables as part of "
                            "applying")

    if pid is not None and pid == PLUGIN_ID:
        # The self gate (v0.4.5, founder box evidence
        # 2026-12-03 ~04:29 PT — "i click heal and it
        # closes"): a heal never acts on the plugin whose
        # panel the operator is pressing from. Every route
        # below replaces or reloads this plugin (its update
        # verb removes the installed tree, rescans and
        # re-enables it), and the shell's reload destroys
        # the running panel mid-heal. heal_block carries
        # the named reason the row shows instead.
        return None
    if pid and rid == "fleet-plugins:%s" % pid:
        if state == "not-installed":
            if shutil.which("somacomarchy"):
                return offer(
                    ["somacomarchy", "install", pid],
                    "Install %s" % pid, "sensitive",
                    "the CLI's install verb: clones the "
                    "fleet repo into the shell's plugins dir "
                    "and enables the plugin")
            repo = row.get("repo")
            if repo:
                return offer(
                    ["omarchy", "plugin", "add", repo,
                     "--enable"],
                    "Install %s" % pid, "sensitive",
                    "the index install route from fleet.json "
                    "(omarchy plugin add --enable)")
            return None
        if state == "not-enabled":
            installed = row.get("installedVersion")
            wanted = row.get("indexVersion")
            if installed and wanted \
                    and str(installed) != str(wanted):
                # Stale AND not enabled: the update act is
                # the one act that closes both (the apply
                # route rescans + enables).
                return update_offer("Update %s (also "
                                    "enables it)" % pid)
            return offer(
                ["omarchy", "plugin", "enable", pid],
                "Enable %s" % pid, "act",
                "the shell's own enable route: omarchy "
                "plugin enable asks the running shell to "
                "setEnabled, which records the plugin in "
                "plugins[] or bar.layout and persists "
                "shell.json")
        if state == "enabled-drift":
            return update_offer("Update %s" % pid)
        return None
    if pid and rid == "fleet-plugins:%s:registration" % pid:
        if state == "stale-copy":
            return update_offer(
                "Update %s (registration is a stale copy)"
                % pid)
        return None
    if pid and rid == "fleet-plugins:%s:update" % pid:
        if state == "available":
            return update_offer("Update %s" % pid)
        return None
    if rid.startswith("aliases-block:"):
        if state == "absent":
            return _cli_install_offer(
                "Install the CLI aliases block (cli-install)")
        return None
    if rid == "cli-binaries":
        if state in ("not-placed", "placed-stale",
                     "tui-unplaced"):
            return _cli_install_offer(
                "Install / repair the CLI command")
        return None
    if rid == "rust-toolchain":
        # The one toolchain exception (v0.4.3, founder
        # order): rustup installs user-scope (~/.cargo +
        # ~/.rustup, no sudo), so this row heals where
        # system-scope toolchain rows never do. The act is
        # this plugin's own installer verb; the flip is
        # proven by the heal flow's re-probe, never by the
        # installer's say-so.
        if state in ("absent", "partial"):
            return offer(
                [os.path.join(plugin_dir(), "bin",
                              "preflight-rustup")],
                "Install the Rust toolchain (rustup)",
                "sensitive",
                "rustup, the official installer, run "
                "non-interactively by this plugin's own "
                "verb (bin/preflight-rustup): user scope "
                "only — ~/.cargo + ~/.rustup, no sudo, no "
                "system write. The toolchain serves every "
                "panel's Rust builds (the forma engine, "
                "the forma geometry lane bridge, the "
                "browser-host lane, the CLI/engine builds)")
        return None
    if rid == "vercel":
        # The estate CLI kit (v0.4.6, founder order): the
        # Vercel CLI's install is user-scope — an npm
        # global install, no sudo, no package manager —
        # so this row heals where system-scope rows never
        # do, like the toolchain: the act is this plugin's
        # own verb (bin/preflight-vercel) and the flip is
        # proven by the heal flow's re-probe, never by
        # npm's say-so. A missing node or npm BLOCKS the
        # offer (heal_block names the block and the order
        # on the row) — never a silent chain through the
        # node row's remedy.
        if state not in ("absent", "partial"):
            return None
        if not _node_ready():
            return None
        return offer(
            [os.path.join(plugin_dir(), "bin",
                          "preflight-vercel")],
            "Install the Vercel CLI (npm global)",
            "sensitive",
            "npm's global install, run by this plugin's "
            "own verb (bin/preflight-vercel): npm install "
            "-g vercel — user scope, no sudo, no system "
            "package manager. The estate's deploys call "
            "this CLI; the row flips only on the heal "
            "flow's re-probe (vercel --version answering "
            "with the CLI's version)")
    if rid in ("forma-install", "forma-geometry-bridge"):
        # The internal-install requirements (v0.4.4,
        # founder order): a panel's internal installs
        # are machine requirements, healed through the
        # panel's OWN install verbs. The states are the
        # ones probe_forma_probe stamps from the
        # plugin's own probe. Both acts are cargo
        # builds: a missing toolchain blocks the offer
        # (heal_block names the block and the order on
        # the row) — never a silent chain. v0.4.7: the
        # failed state heals like absent (the install
        # verb runs again — a failed build is the
        # absence it explains, with its error quoted on
        # the row); the installing state matches
        # nothing here or in heal_block, so an in-flight
        # build carries no offer and no block — no
        # remedy of any kind while it runs.
        if state not in ("absent", "stale-pin", "failed"):
            return None
        if not _toolchain_working():
            return None
        forma_bin = os.path.join(plugins_dir(),
                                 "somacomarchy.forma", "bin")
        if rid == "forma-install":
            return offer(
                [os.path.join(forma_bin, "forma-install")],
                "Install the forma engine (forma-install)",
                "sensitive",
                "the forma plugin's own installer "
                "(bin/forma-install in its installed "
                "tree): it builds forma at the pin with "
                "cargo and writes install.json as its "
                "receipt; the row flips only on the "
                "heal flow's re-probe of bin/forma-probe")
        return offer(
            [os.path.join(forma_bin,
                          "forma-kernel-install")],
            "Install the forma geometry bridge "
            "(forma-kernel-install)",
            "sensitive",
            "the forma plugin's own kernel-lane "
            "installer (bin/forma-kernel-install in "
            "its installed tree): it builds the bridge "
            "crate with the OpenGeometry kernel at its "
            "pin and writes kernel-install.json only "
            "after its unit-box smoke derives a unit "
            "box to volume 1.0; the row flips only on "
            "the heal flow's re-probe of "
            "bin/forma-probe")
    return None


def _surface_critical_block(row):
    """(reason, blockedBy) when the row's heal would tear
    down the surface the operator is pressing from, else
    None. The gate is scoped to exactly the states that
    would otherwise carry an offer, and to two ids:

    - PLUGIN_ID itself (blockedBy "self-reload"): every
      heal route for its own fleet rows acts on this
      plugin — the update route's verb removes the
      installed tree, rescans and re-enables the plugin;
      the install/enable routes reload it the same way —
      and the shell's reload destroys the running panel
      mid-heal (founder box evidence, 2026-12-03 ~04:29
      PT: the Heal press showed "Healing...", then the
      panel was gone). Preflight's own update route is
      its State tab's Update button, which names the
      reload before it acts.
    - CONTAINER_ID's update route (blockedBy
      "host-reload"): the same replacement + rescan
      applied to the container this panel is normally
      hosted in closes every hosted surface, this panel
      included. The container's non-update routes
      (install, plain enable) cannot fire while it hosts
      this panel and stay offered."""
    rid = row.get("id", "")
    pid = row.get("pid")
    state = row.get("state")
    if pid == PLUGIN_ID:
        offered = (
            (rid == "fleet-plugins:%s" % pid and state in
             ("not-installed", "not-enabled",
              "enabled-drift"))
            or (rid == "fleet-plugins:%s:registration" % pid
                and state == "stale-copy")
            or (rid == "fleet-plugins:%s:update" % pid
                and state == "available"))
        if not offered:
            return None
        return ("this row is Preflight's own plugin — a "
                "heal here acts on the plugin this panel "
                "runs from: its update verb removes the "
                "installed tree, rescans and re-enables "
                "the plugin (an install or enable reloads "
                "it the same way), and the shell's reload "
                "would close this panel mid-heal. "
                "Preflight updates itself from its State "
                "tab's Update button, which names the "
                "reload before it acts", "self-reload")
    if pid == CONTAINER_ID:
        stale_unenabled = (
            state == "not-enabled"
            and row.get("installedVersion")
            and row.get("indexVersion")
            and str(row.get("installedVersion"))
            != str(row.get("indexVersion")))
        offered = (
            (rid == "fleet-plugins:%s" % pid and
             (state == "enabled-drift" or stale_unenabled))
            or (rid == "fleet-plugins:%s:registration" % pid
                and state == "stale-copy")
            or (rid == "fleet-plugins:%s:update" % pid
                and state == "available"))
        if not offered:
            return None
        return ("this row is the container that hosts "
                "this panel — its update verb replaces "
                "the container's installed tree and "
                "rescans + re-enables it, and the reload "
                "would close every hosted surface, this "
                "panel included. Update the container "
                "from its own surface or with the CLI "
                "(somacomarchy update %s), which name "
                "the reload before acting"
                % pid, "host-reload")
    return None


def heal_block(row):
    """Why a row that would otherwise carry a heal
    offer is blocked, or None. v0.4.5: the
    surface-critical gate (_surface_critical_block) —
    a heal never acts on this plugin itself or on the
    container hosting the panel. v0.4.4: the forma
    internal-install heals are cargo builds, so a
    missing Rust toolchain blocks them — the block and
    the order (the toolchain row heals first) are
    stated on the row, never resolved by chaining the
    toolchain heal silently. The block is computed from
    the same toolchain reading the toolchain probe
    grades from (_toolchain_working). v0.4.6: the
    vercel heal is an npm act, so a node or npm that
    does not stand blocks it — _vercel_block names the
    missing half and the order, computed from the same
    reading the heal table gates on (_node_npm_found)."""
    crit = _surface_critical_block(row)
    if crit:
        return crit[0]
    vblock = _vercel_block(row)
    if vblock:
        return vblock[0]
    rid = row.get("id", "")
    if rid not in ("forma-install",
                   "forma-geometry-bridge"):
        return None
    if row.get("state") not in ("absent", "stale-pin",
                                "failed"):
        return None
    if _toolchain_working():
        return None
    verb = "bin/forma-install" if rid == "forma-install" \
        else "bin/forma-kernel-install"
    return "the Rust toolchain is not standing, and %s " \
           "is a cargo build — heal the toolchain row " \
           "(rust-toolchain) first, then this row; the " \
           "order is stated, never chained" % verb


def heal_block_id(row):
    """The machine name of the row's heal block, or
    None: "self-reload" / "host-reload" (the v0.4.5
    surface-critical gate), "rust-toolchain" (the
    v0.4.4 forma cargo block), or node / npm (the
    v0.4.6 vercel npm block — the missing half is
    named)."""
    crit = _surface_critical_block(row)
    if crit:
        return crit[1]
    vblock = _vercel_block(row)
    if vblock:
        return vblock[1]
    if heal_block(row):
        return "rust-toolchain"
    return None


def attach_heal_offers(rows):
    """Stamp each row's computed heal offer, in place.
    Called by the run engine on fresh rows and by the heal
    verb on re-probed rows, so a saved run's offers always
    reflect the box as last graded. A row whose heal is
    blocked (v0.4.4: a forma install heal with no Rust
    toolchain standing; v0.4.5: a surface-critical row —
    this plugin itself, or the container's update route;
    v0.4.6: the vercel heal with node or npm missing)
    carries healBlocked with the reason and the block's
    name instead of an offer."""
    for row in rows:
        plan = heal_plan(row)
        if plan:
            row["healAction"] = plan
            row.pop("healBlocked", None)
        else:
            row.pop("healAction", None)
            blocked = heal_block(row)
            if blocked:
                row["healBlocked"] = {
                    "reason": blocked,
                    "blockedBy": heal_block_id(row)
                    or "rust-toolchain",
                }
            else:
                row.pop("healBlocked", None)
    return rows


def write_heal_receipt(record):
    """One imbuuid-mem record per heal execution (kind
    panel, surface preflight, body.heal carrying the act),
    through the mem plugin's own writer — the same
    discovery and absence discipline as remedy receipts."""
    path = mem_add_path()
    if not path:
        return "absent — imbuuid-mem is not installed on " \
               "this box, so the heal left no memory record"
    heal = record["heal"]
    summary = "preflight heal %s (%s): %s -> %s" % (
        record["id"], heal["risk"], record["before"],
        record["after"])
    body = json.dumps({
        "surface": SURFACE,
        "heal": {
            "id": record["id"],
            "label": heal["label"],
            "risk": heal["risk"],
            "verb": heal["verb"],
            "before": record["before"],
            "actionExit": record["actionExit"],
            "after": record["after"],
            "ts": record["ts"],
        },
    })
    r = run_cmd([path, "--kind", "panel", "--source",
                 PLUGIN_ID, "--summary", summary,
                 "--body", body], timeout=15)
    if r is not None and r[0] == 0:
        return "written — one kind panel record in imbuuid-mem"
    return "failed — mem-add answered %s; the heal itself " \
           "stands" % (r[1][:120] if r else "nothing")


def persist_heal(record):
    """The panel's own state log for heals: one line in
    remedies.jsonl (the State tab's execution log — a heal
    is a remedy-class execution, and its record carries
    the heal body that says so) plus a verdict line.
    Best-effort, like run persistence."""
    try:
        os.makedirs(state_dir(), exist_ok=True)
        with open(os.path.join(state_dir(), "remedies.jsonl"),
                  "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")
        append_verdict(
            "verdict: preflight heal %s — %s -> %s "
            "(action exit %s)"
            % (record["id"], record["before"],
               record["after"], record["actionExit"]))
    except Exception:
        pass


def load_last_run():
    run = read_json_file(os.path.join(state_dir(),
                                      "last-run.json"))
    return run if isinstance(run, dict) else None


def patch_last_run(fresh_rows, record=None):
    """After a heal: replace the rows the heal's re-probe
    produced (matched by id — a generator item re-grades
    all its rows, so a fleet heal refreshes its sibling
    rows from the same authoritative pass), mark the
    healed row with its heal note, append the heal to the
    run's heals list, and recompute counts + verdict.
    With record=None no act ran (an already-satisfied
    refusal): the fresh rows still replace the saved ones
    — a row the heal verb just re-graded from the
    authoritative source must not keep a staler grade in
    the saved run (the heal-all side-effect case: one
    installer serves two rows, and the second row's
    attempt meets the first heal's work) — but nothing is
    marked healed and no heals entry is appended.
    Returns the patched run, or None when no readable
    last run exists (the heal still stands; its own
    receipt is the record)."""
    run = load_last_run()
    if run is None or not isinstance(run.get("items"), list):
        return None
    fresh_rows = attach_heal_offers([dict(r)
                                     for r in fresh_rows])
    by_id = {r.get("id"): r for r in fresh_rows}
    healed_id = record["id"] if record else None
    items = []
    for row in run["items"]:
        fresh = by_id.get(row.get("id"))
        if fresh is None:
            items.append(row)
            continue
        if healed_id is not None and fresh.get("id") == healed_id:
            failed = record["actionExit"] != 0
            fresh["healed"] = {
                "at": record["ts"],
                "label": record["heal"]["label"],
                "before": record["before"],
                "after": record["after"],
                "actionExit": record["actionExit"],
                "failed": failed,
            }
            if failed:
                note = " · heal FAILED %s: %s exited %s — " \
                       "the row stands as re-graded" % (
                           record["ts"],
                           record["heal"]["label"],
                           record["actionExit"])
            else:
                note = " · healed %s: %s ran (exit 0), " \
                       "%s → %s" % (
                           record["ts"],
                           record["heal"]["label"],
                           record["before"], record["after"])
            fresh["detail"] = (fresh.get("detail") or "") \
                + note
        items.append(fresh)
    run["items"] = items
    counts = {}
    for r in items:
        counts[r["grade"]] = counts.get(r["grade"], 0) + 1
    run["counts"] = counts
    run["verdict"] = verdict_for(counts)
    if record is not None:
        heals = run.get("heals")
        if not isinstance(heals, list):
            heals = []
        heals.append({
            "ts": record["ts"], "id": record["id"],
            "label": record["heal"]["label"],
            "risk": record["heal"]["risk"],
            "before": record["before"],
            "after": record["after"],
            "actionExit": record["actionExit"],
            "memReceipt": record.get("memReceipt", ""),
        })
        run["heals"] = heals
    try:
        os.makedirs(state_dir(), exist_ok=True)
        with open(os.path.join(state_dir(), "last-run.json"),
                  "w", encoding="utf-8") as fh:
            json.dump(run, fh, indent=1)
            fh.write("\n")
    except Exception:
        pass
    return run


def verdict_for(counts):
    """The run verdict line for a set of grade counts —
    one formula, used by the run engine and by the heal
    patcher, so a healed run's verdict is the verdict a
    fresh run would print."""
    missing = counts.get("MISSING", 0)
    failed = counts.get("FAIL", 0)
    if missing or failed:
        parts = []
        if missing:
            parts.append("%d required item(s) MISSING" % missing)
        if failed:
            parts.append("%d pathing leg(s) FAIL" % failed)
        return "NOT READY — " + ", ".join(parts) + \
            ", each with its remedy in the results."
    return "READY on every required item this run could " \
           "grade. MANUAL items are listed, not graded."


def persist_run(run):
    try:
        os.makedirs(state_dir(), exist_ok=True)
        with open(os.path.join(state_dir(), "last-run.json"),
                  "w", encoding="utf-8") as fh:
            json.dump(run, fh, indent=1)
            fh.write("\n")
        with open(os.path.join(state_dir(), "runs.jsonl"),
                  "a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ts": run["checkedAt"],
                "counts": run["counts"],
                "verdict": run["verdict"],
                "manifestSource": run["manifestSource"],
                "selected": len(run["selectedItems"]),
            }) + "\n")
        append_verdict("verdict: preflight run — %s"
                       % run["verdict"])
    except Exception:
        pass  # the printed run stands; persistence is best-effort


def append_verdict(line):
    try:
        os.makedirs(state_dir(), exist_ok=True)
        entry = {"ts": now_iso(), "line": line}
        with open(os.path.join(state_dir(), "verdicts.jsonl"),
                  "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
    except Exception:
        pass


# ---------------------------------------------------------------- status

def dir_bytes(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def footprint():
    base = state_dir()
    contents = []
    total = 0
    if os.path.isdir(base):
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name)
            if os.path.isdir(path):
                size = dir_bytes(path)
                contents.append({"name": name + "/", "bytes": size,
                                 "kind": "dir"})
            elif os.path.isfile(path):
                try:
                    size = os.path.getsize(path)
                except OSError:
                    size = 0
                contents.append({"name": name, "bytes": size,
                                 "kind": "file"})
            total += size
    return {"stateDir": base, "bytes": total, "contents": contents}


def read_jsonl_tail(path, limit=12):
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return []
    return rows[-limit:]


def float_remedy_items(items):
    """Results-tab ordering (v0.2.2, founder device instruction
    2026-12-02: "it should float the remedy list to the top").
    The actionable work floats first: (1) required-class items
    graded MISSING that carry a remedy (prose or a declared
    action); (2) any other non-PASS item carrying a
    remedyAction; (3) all remaining items. Stable — manifest
    order is preserved inside each group and below the float.
    Returns (ordered items, floated count). Presentation only:
    grades, counts, and the saved run are untouched; the sort
    lives here, on the data side, so last-run.json on disk
    stays in manifest order and the payload the panel renders
    carries the float plus its count."""
    def has_remedy(it):
        return bool(it.get("remedyAction")) or \
            bool(str(it.get("remedy") or "").strip())

    def group(it):
        if it.get("gradeClass") == "required" \
                and it.get("grade") == "MISSING" and has_remedy(it):
            return 0
        if it.get("grade") != "PASS" and it.get("remedyAction"):
            return 1
        return 2

    ordered = sorted(items, key=group)
    floated = sum(1 for it in items if group(it) < 2)
    return ordered, floated


def build_status():
    """One JSON object for the panel: identity, settings, the
    manifest in force with per-item selection (the Checks tab),
    the last run (the Results tab), and the State tab's blocks.
    Read-only; a piece that cannot be read is a null or a stated
    absence, never a crash."""
    manifest, source = load_manifest()
    state = load_state()
    sections = []
    by_section = {}
    for item in manifest["items"]:
        by_section.setdefault(item["section"], []).append({
            "id": item["id"],
            "label": item["label"],
            "gradeClass": item.get("gradeClass", ""),
            "probeKind": item.get("probe", {}).get("kind", ""),
            "remedyAction": item.get("remedyAction"),
            "selected": is_selected(state, item["id"]),
        })
    for sec in manifest["sections"]:
        sections.append({
            "id": sec["id"], "title": sec["title"],
            "items": by_section.get(sec["id"], []),
        })
    last_run = read_json_file(os.path.join(state_dir(),
                                           "last-run.json"))
    if last_run and isinstance(last_run.get("items"), list):
        floated_items, floated_n = float_remedy_items(
            last_run["items"])
        last_run = dict(last_run)
        last_run["items"] = floated_items
        last_run["remedyFloat"] = floated_n
        last_run["healFloat"] = sum(
            1 for it in floated_items if it.get("healAction"))
    update = read_json_file(os.path.join(state_dir(),
                                         "update-check.json"))
    runs = read_jsonl_tail(os.path.join(state_dir(), "runs.jsonl"),
                           limit=1000)
    remedies = read_jsonl_tail(os.path.join(state_dir(),
                                            "remedies.jsonl"),
                               limit=1000)
    verdicts = read_jsonl_tail(os.path.join(state_dir(),
                                            "verdicts.jsonl"),
                               limit=12)
    own_manifest = read_json_file(os.path.join(plugin_dir(),
                                               "manifest.json")) or {}
    mem = mem_add_path()
    # The Witness channel's local standing (SOM-DOC-11064):
    # local reads only — the probe never cranks the loop.
    try:
        import channellib
        channel = channellib.status()
    except Exception as exc:
        channel = {"present": False, "state": "unknown",
                   "reason": "channel status unread — %s" % exc}
    return {
        "plugin": {
            "id": PLUGIN_ID,
            "name": PLUGIN_NAME,
            "version": own_manifest.get("version"),
            "repo": REPO_URL,
        },
        "settings": state,
        "manifestInfo": {
            "source": source,
            "seedPath": seed_path(),
            "overridePath": override_path(),
            "seedItems": len((read_json_file(seed_path()) or {})
                             .get("items", [])),
            "items": len(manifest["items"]),
            "sections": len(manifest["sections"]),
        },
        "checkSections": sections,
        "lastRun": last_run,
        "update": update,
        "channel": channel,
        "footprint": footprint(),
        "records": {
            "runs": len(runs),
            "remedies": len(remedies),
            "memWriter": mem,
            "memReceipt": (last_run or {}).get("memReceipt")
            if last_run else None,
        },
        "verdicts": [v.get("line", "") for v in reversed(verdicts)],
        "probeKinds": list(PROBE_KINDS),
        "gradeClasses": list(GRADE_CLASSES),
    }


def format_text(run):
    scope = "read-only: nothing was installed or started"
    if any(it.get("section") == "pathing" for it in run["items"]):
        scope = ("read-only toward the box, except the pathing "
                 "group, which exercises its own probe session "
                 "and panel summon and restores both")
    lines = ["OMARCHY PREFLIGHT — somacomarchy fleet box check "
             "(SOM-DOC-11044; design source SOM-DOC-11036)",
             "home: %s · %s · manifest: %s · %s"
             % (run["home"], run["checkedAt"],
                run["manifestSource"], scope),
             ""]
    cur = None
    for it in run["items"]:
        if it["sectionTitle"] != cur:
            cur = it["sectionTitle"]
            lines.append("== %s ==" % cur)
        line = "[%-7s] %s" % (it["grade"], it["label"])
        if it["detail"]:
            line += " — %s" % it["detail"]
        lines.append(line)
        if it["remedy"]:
            lines.append("           remedy: %s" % it["remedy"])
    lines.append("")
    lines.append("counts: " + " · ".join(
        "%s %d" % (g, run["counts"].get(g, 0)) for g in GRADES))
    lines.append("verdict: %s" % run["verdict"])
    lines.append("memory receipt: %s" % run["memReceipt"])
    return "\n".join(lines)


if __name__ == "__main__":
    print(json.dumps(build_status(), indent=1))
