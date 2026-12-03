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
"""

import datetime
import json
import os
import shutil
import socket
import subprocess
import sys

PLUGIN_ID = "somacomarchy.preflight"
PLUGIN_NAME = "Preflight"
REPO_URL = "https://github.com/SoMaCoSF/omarchy-preflight"
SURFACE = "preflight"

GRADES = ("PASS", "MISSING", "OPTIONAL", "UNKNOWN", "MANUAL")
PROBE_KINDS = (
    "which", "which-all", "cmd", "json-file", "python-module",
    "file", "dir", "tcp", "manual",
    "capture-route", "cuda", "tessera-serve", "fleet-index",
    "fleet-plugins", "plugin-dir", "mem-db", "ryd-engine",
    "forma-install", "aliases-block", "forma-mcp", "mcp-scan",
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

class Ctx:
    """Per-run shared reads, so the fleet section does not
    re-read shell.json and the index for every row."""

    def __init__(self):
        self._shell_json = ...
        self._fleet = ...

    def shell_json(self):
        if self._shell_json is ...:
            self._shell_json = read_json_file(
                os.path.join(xdg_config(), "omarchy", "shell.json"))
        return self._shell_json

    def shell_enabled(self, pid):
        """True/False per the shell's own enablement record;
        None when shell.json cannot answer (see
        shell_enabled_why). The shell's rule, recorded
        READ-IN-SOURCE in the tessera probe (INFOMARCHY-HOOKS
        §4.2): the id appears in shell.json plugins[] and not
        in disabledPlugins[]. plugins[] entries are id strings
        or objects carrying an id; the id never appears as a
        dict key, so the pre-v0.2.5 key-walk graded every
        enabled plugin disabled — including this panel grading
        itself while it ran (device run, 2026-12-02 23:39 PT).
        A shell.json with no plugins list cannot answer, so
        that absence is None: the state is never guessed from
        the file's other keys, and never graded MISSING on a
        guessed source."""
        value, _why = self._shell_enabled(pid)
        return value

    def shell_enabled_why(self, pid):
        """Why shell_enabled could not answer, for the row's
        detail line; None when it could."""
        value, why = self._shell_enabled(pid)
        return None if value is not None else why

    def _shell_enabled(self, pid):
        data = self.shell_json()
        if not isinstance(data, dict):
            return None, "shell.json is absent or unreadable"
        plugins = data.get("plugins")
        if not isinstance(plugins, list):
            return None, "shell.json records no plugins list"

        def entry_id(entry):
            if isinstance(entry, str):
                return entry
            if isinstance(entry, dict):
                return entry.get("id")
            return None

        if not any(entry_id(e) == pid for e in plugins):
            return False, None
        disabled = data.get("disabledPlugins")
        if isinstance(disabled, list) and any(
                entry_id(e) == pid for e in disabled):
            return False, None
        return True, None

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
    if tcp_open(port):
        return [result(item, "PASS",
                       "answering on 127.0.0.1:%d (port file)" % port)]
    return [result(item, "MISSING",
                   "the port file names %d but nothing answers "
                   "there; the serve is down or the file is stale"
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


def probe_fleet_plugins(item, ctx):
    entries, origin = ctx.fleet_index()
    if not entries:
        return []
    out = []
    pdir_root = plugins_dir()
    for e in entries:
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
            out.append(result(
                gen, "MISSING", "not installed",
                remedy=e.get("install") or
                ("omarchy plugin add %s --enable" % repo),
                source="fleet.json install route (SOM-DOC-11025)"))
            continue
        if not isinstance(man, dict) or man.get("id") != pid:
            out.append(result(
                gen, "MISSING",
                "installed folder exists but its manifest is "
                "unreadable or names another id; a partial "
                "install reads as installed forever if left",
                remedy="Remove the %s folder in the shell's "
                       "plugin settings and re-add: %s"
                       % (pid, e.get("install") or repo),
                source="the manifest-validated install check "
                       "(SOM-DOC-11006 P3)"))
            continue
        got_ver = man.get("version")
        en = ctx.shell_enabled(pid)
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
              "shell.json plugins[] minus disabledPlugins[] " \
              "(the shell's enablement rule, recorded in the " \
              "tessera probe; SOM-DOC-11027)"
        if origin:
            src += "; versions graded against %s" % origin
        if en is True:
            out.append(result(gen, "PASS",
                              "installed %s, enabled%s"
                              % (got_ver, drift),
                              remedy=drift_remedy, source=src))
        elif en is False:
            out.append(result(
                gen, "MISSING",
                "installed %s but not enabled: the id is not "
                "in shell.json plugins[], or it is in "
                "disabledPlugins[]%s" % (got_ver, drift),
                remedy="Run: omarchy plugin enable %s (the "
                       "manager's install path runs rescanPlugins "
                       "first, SOM-DOC-11027)." % pid,
                source=src))
        else:
            out.append(result(
                gen, "UNKNOWN",
                "installed %s; %s, so the enabled state is "
                "not graded%s"
                % (got_ver, ctx.shell_enabled_why(pid), drift),
                remedy="", source=src))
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


def probe_aliases_block(item, ctx):
    found_rc = False
    out = []
    marker = "somacomarchy aliases (SOM-DOC-11035)"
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
        if marker in text:
            out.append(result(
                gen, "PASS",
                "the marker-delimited fleet alias block is "
                "present", remedy=""))
        else:
            out.append(result(
                gen, "MISSING",
                "the fleet alias block is not in %s" % rc))
    if not found_rc:
        return [result(item, "UNKNOWN",
                       "no .bashrc or .zshrc exists under this "
                       "HOME, so the alias block cannot be graded",
                       remedy="")]
    return out


def probe_forma_mcp(item, ctx):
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
}


# ---------------------------------------------------------------- the run

def run_checks(selected_ids=None):
    """Execute the manifest in force. selected_ids None runs
    every item; otherwise only items whose id is in the list run
    (generators expand only when their own id is selected). The
    run is read-only toward the box; its writes land in this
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
            res["gradeClass"] = item.get("gradeClass", "")
            results.append(res)
    counts = {}
    for res in results:
        counts[res["grade"]] = counts.get(res["grade"], 0) + 1
    missing = counts.get("MISSING", 0)
    if missing:
        verdict = "NOT READY — %d required item(s) MISSING, " \
                  "each with its remedy in the results." % missing
    else:
        verdict = "READY on every required item this run could " \
                  "grade. MANUAL items are listed, not graded."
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
    return run, (1 if missing else 0)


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
    lines = ["OMARCHY PREFLIGHT — somacomarchy fleet box check "
             "(SOM-DOC-11044; design source SOM-DOC-11036)",
             "home: %s · %s · manifest: %s · read-only: nothing "
             "was installed or started"
             % (run["home"], run["checkedAt"],
                run["manifestSource"]),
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
