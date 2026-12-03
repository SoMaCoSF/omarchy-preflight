#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11044 | somacomarchy.preflight | SoMaCoSF
"""Test suite for somacomarchy.preflight, on the tree's final
bytes. Run: python3 tests/test_preflight.py

Coverage:
  - the shipped seed manifest parses, validates, and carries
    the skill checker's full checklist plus the v0.1.1
    toolchain entries: expanded against the pinned fleet
    fixture it emits exactly 52 items.
  - PARITY with the design source: the plugin runner and the
    skill checker (SOM-DOC-11036, custom-skills/omarchy-
    preflight) emit identical (section, label, grade) sequences
    in the fake-box fixture AND on this machine's real env,
    modulo exactly the v0.1.1 entries (NEW_LABELS below), which
    the plugin seed carries and the skill checker does not.
  - the fake-box fixture run grades clean (45 PASS / 0 MISSING
    / 1 OPTIONAL / 0 UNKNOWN / 6 MANUAL, exit 0): the skill's
    own fixture numbers plus the five new entries, all PASS
    against their stubs.
  - selector persistence: the state verb round-trips the
    selection, and the probe's per-item flags follow it.
  - the runner honors the selection: an unchecked required item
    does not run and does not fail the run.
  - manifest editing: add lands in the state-dir override and
    the runner obeys it; remove and reset behave; the shipped
    seed's bytes never change.
  - run receipts: with a mem writer present, one mem-add call
    carries kind panel + body.surface preflight; absent, the
    run states the absence and still stands.
  - update-check states against local git fixtures: available,
    current, ahead (never an offer), unknown.
  - update-check authority (v0.2.1): the clone fetched in the
    run grades; a stale (or inflated) manifest fetch is noted
    in the reason, never a veto; a clone failure falls back
    to the fetch with the failure stated; both sources down
    is unknown.
  - remedy actions (v0.2.0): the seed's remedyAction fields
    are additive only (every prior field parse-identical,
    proven by a canonical digest of the stripped seed);
    malformed actions fail validation; the remedy verb runs
    exactly the declared argv, refuses unknown ids, no-action
    entries, and already-PASS checks, carries the sensitive
    class into its mem receipt, and states mem absence.
  - results float (v0.2.2): the probe payload orders
    remedy-carrying rows to the top (required MISSING with
    a remedy, then other non-PASS rows with a remedyAction,
    then manifest order) and carries the floated count;
    the saved run keeps manifest order; at zero floated
    rows the order is untouched and the count is 0.
  - fleet enablement rule (v0.2.5): the fleet rows grade
    enablement by the shell's own record (shell.json
    plugins[] minus disabledPlugins[], the rule recorded
    in the tessera probe), the installed version from the
    plugin dir's manifest only (a stale version stamped
    in a shell.json entry never surfaces), and a shell.json
    that cannot answer grades UNKNOWN with the reason,
    never MISSING. The fake-box fixture's shell.json is
    written in the shell's real shape.
"""

import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
BIN = os.path.join(TREE, "bin")
sys.path.insert(0, BIN)
import preflightlib as lib  # noqa: E402

SKILL_CHECKER = os.path.expanduser(
    "~/workspace/custom-skills/omarchy-preflight/scripts/"
    "omarchy-preflight.py")
FLEET_FIXTURE = os.path.join(HERE, "fleet-fixture.json")

# The v0.1.1 toolchain entries (founder order 2026-12-02
# 21:35 PT): in the plugin seed, deliberately NOT in the skill
# checker, so parity is asserted modulo exactly these labels.
NEW_LABELS = {"node", "flock", "ffmpeg", "Blender",
              "Chrome for Testing (pinned 157.0.8103.78)"}
NEW_IDS = {"node", "flock", "ffmpeg", "blender",
           "chrome-for-testing"}


def run(argv, env, timeout=60):
    p = subprocess.run(argv, capture_output=True, text=True,
                       env=env, timeout=timeout)
    return p.returncode, p.stdout, p.stderr


def base_env(extra=None):
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": os.path.expanduser("~"),
        "LANG": "C.UTF-8",
    }
    if extra:
        env.update(extra)
    return env


class Listener(threading.Thread):
    """A loopback answerer with a clean lifecycle: accept with
    a timeout, stop on request, join on teardown — a leaked
    listener would poison the VM-parity test that runs later in
    the same process."""

    def __init__(self, port):
        super().__init__(daemon=True)
        self.port = port
        self.stopped = threading.Event()
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET,
                             socket.SO_REUSEADDR, 1)
        try:
            self.sock.bind(("127.0.0.1", port))
            self.sock.listen(5)
            self.sock.settimeout(0.25)
        except OSError:
            # Something already answers on this port (a prior
            # class's listener not yet reaped): the checks only
            # need an answerer, so proceed without owning it.
            self.sock.close()
            self.sock = None

    def run(self):
        if self.sock is None:
            return
        while not self.stopped.is_set():
            try:
                conn, _ = self.sock.accept()
                conn.close()
            except socket.timeout:
                continue
            except OSError:
                break

    def stop(self):
        self.stopped.set()
        if self.sock is not None:
            self.sock.close()
        self.join(timeout=2)


def build_fixture(root):
    """The skill fixture's fake box (SOM-DOC-11036), rebuilt in
    Python: stub binaries, the pinned 8-entry fleet index as the
    manager's fetched copy, eight installed plugins enabled in
    shell.json, real state files. Returns (home, bindir)."""
    home = os.path.join(root, "home")
    bindir = os.path.join(root, "bin")
    for d in (bindir,
              os.path.join(home, ".config/omarchy/plugins"),
              os.path.join(home, ".local/state/omarchy/tessera"),
              os.path.join(home, ".local/state/omarchy/"
                           "somacomarchy-manager/repo"),
              os.path.join(home, ".local/state/omarchy/imbuuid-mem"),
              os.path.join(home, ".local/state/omarchy/"
                           "remove-your-data/engine/scripts"),
              os.path.join(home, ".local/state/omarchy/"
                           "remove-your-data/workspace"),
              os.path.join(home, ".local/state/omarchy/forma/bin"),
              os.path.join(home, ".local/bin"),
              os.path.join(home, "Pictures/Captures")):
        os.makedirs(d, exist_ok=True)

    def stub(name, body):
        path = os.path.join(bindir, name)
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\n%s\n" % body)
        os.chmod(path, 0o755)

    stub("omarchy", "exit 0")
    stub("omarchy-shell",
         'if [ "$1 $2" = "shell ping" ]; then echo pong; fi; exit 0')
    stub("hyprctl", 'echo "hyprctl v0.45.0 (fixture)"; exit 0')
    stub("cargo", "exit 0")
    stub("rustc", 'echo "rustc 1.88.0 (fixture)"; exit 0')
    stub("bun", 'echo "1.2.0"; exit 0')
    stub("grim", "exit 0")
    stub("slurp", "exit 0")
    stub("omasnap", "exit 0")
    stub("tesserax", 'echo "tesserax 0.4.20 (fixture build)"; exit 0')
    stub("nvidia-smi",
         'echo "NVIDIA GeForce RTX 3070 Laptop GPU (fixture)"; exit 0')
    stub("nvcc", 'echo "nvcc fixture release 12.8"; exit 0')
    stub("gh", 'echo "Logged in to github.com (fixture)"; exit 0')
    stub("xdg-user-dir", 'echo "%s"; exit 0'
         % os.path.join(home, "Pictures"))
    stub("node", 'echo "v22.0.0 (fixture)"; exit 0')
    stub("flock", "exit 0")
    stub("ffmpeg", 'echo "ffmpeg version 7.1 (fixture)"; exit 0')
    stub("blender", 'echo "Blender 4.5.0 (fixture)"; exit 0')
    chrome = os.path.join(
        home, "workspace/tools/browsers/chrome/"
        "linux-157.0.8103.78/chrome-linux64/chrome")
    os.makedirs(os.path.dirname(chrome), exist_ok=True)
    with open(chrome, "w") as fh:
        fh.write('#!/bin/sh\necho "Google Chrome for Testing '
                 '157.0.8103.78 (fixture)"\nexit 0\n')
    os.chmod(chrome, 0o755)

    shutil.copy(FLEET_FIXTURE, os.path.join(
        home, ".local/state/omarchy/somacomarchy-manager/repo/"
        "fleet.json"))

    def mkplugin(pid, version):
        d = os.path.join(home, ".config/omarchy/plugins", pid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "manifest.json"), "w") as fh:
            fh.write('{"id": "%s", "version": "%s", "kinds": '
                     '["service", "panel"]}\n' % (pid, version))

    mkplugin("somacomarchy.tessera", "0.11.0")
    mkplugin("somacomarchy.removeyourdata", "0.5.0")
    mkplugin("somacomarchy.conversation", "0.1.0")
    mkplugin("somacomarchy.imbuuid-mem", "0.1.0")
    mkplugin("somacomarchy.forma", "0.2.0")
    mkplugin("somacomarchy.manager", "0.1.0")
    mkplugin("somacomarchy.anime", "0.1.0")
    mkplugin("nixfred.infomarchy", "1.5.2")
    # shell.json in the shell's real shape (the tessera probe's
    # rule, INFOMARCHY-HOOKS §4.2): enablement is membership in
    # plugins[] minus disabledPlugins[]; entries are id strings
    # or objects carrying an id. The pre-v0.2.5 fixture wrote
    # the ids as dict keys under shell.panels — a shape the
    # shell never writes, which is why the suite stayed green
    # while the box graded every enabled plugin MISSING. The
    # conversation entry object carries a stale add-time
    # version on purpose: entry metadata is never the version
    # authority, the plugin dir's manifest is.
    with open(os.path.join(home, ".config/omarchy/shell.json"),
              "w") as fh:
        fh.write('{"plugins": ['
                 '"somacomarchy.tessera", '
                 '{"id": "somacomarchy.removeyourdata"}, '
                 '{"id": "somacomarchy.conversation", '
                 '"version": "0.0.9"}, '
                 '"somacomarchy.imbuuid-mem", '
                 '{"id": "somacomarchy.forma"}, '
                 '"somacomarchy.manager", '
                 '"somacomarchy.anime", '
                 '{"id": "nixfred.infomarchy"}], '
                 '"disabledPlugins": []}')

    with open(os.path.join(home, ".local/state/omarchy/tessera/"
                           "port"), "w") as fh:
        fh.write("18765\n")
    import sqlite3
    db = os.path.join(home, ".local/state/omarchy/imbuuid-mem/"
                      "mem.db")
    conn = sqlite3.connect(db)
    conn.execute("create table records (id text, kind text, "
                 "ts text, source text, summary text, body text, "
                 "supersedes text)")
    conn.executemany(
        "insert into records values (?,?,?,?,?,?,?)",
        [("a", "note", "t", "fixture", "one", "{}", None),
         ("b", "note", "t", "fixture", "two", "{}", None),
         ("c", "note", "t", "fixture", "three", "{}", None)])
    conn.commit()
    conn.close()
    open(os.path.join(home, ".local/state/omarchy/remove-your-data/"
                      "engine/scripts/ryd.py"), "w").close()
    open(os.path.join(home, ".local/state/omarchy/remove-your-data/"
                      "workspace/takedown.db"), "w").close()
    with open(os.path.join(home, ".local/state/omarchy/forma/"
                           "install.json"), "w") as fh:
        fh.write('{"pin": "ead121e73d28bb0b7fd02a2b6e63fa5e076fb8", '
                 '"version": "0.4.0"}\n')
    for name in ("forma", "forma-mcp", "forma-server"):
        path = os.path.join(home, ".local/state/omarchy/forma/bin",
                            name)
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\nexit 0\n")
        os.chmod(path, 0o755)
    imbue = os.path.join(home, ".local/bin/imbue")
    with open(imbue, "w") as fh:
        fh.write("#!/bin/sh\nexit 0\n")
    os.chmod(imbue, 0o755)
    with open(os.path.join(home, ".bashrc"), "w") as fh:
        fh.write("# fixture rc\nexport EDITOR=vim\n"
                 "# >>> somacomarchy aliases (SOM-DOC-11035) >>>\n"
                 "alias panel-chat='x'\n"
                 "# <<< somacomarchy aliases (SOM-DOC-11035) <<<\n")
    return home, bindir


class FixtureCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="preflight-test-")
        cls.home, cls.bindir = build_fixture(cls.tmp)
        cls.state = os.path.join(cls.tmp, "pfstate")
        cls.env = base_env({
            "HOME": cls.home,
            "PATH": cls.bindir + ":/usr/bin:/bin",
            "PREFLIGHT_STATE_DIR": cls.state,
        })
        cls.listeners = [Listener(p) for p in (8765, 8791, 18765)]
        for lst in cls.listeners:
            lst.start()

    @classmethod
    def tearDownClass(cls):
        for lst in cls.listeners:
            lst.stop()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def plugin_run(self, extra_env=None, args=("--json",)):
        env = dict(self.env)
        if extra_env:
            env.update(extra_env)
        rc, out, _err = run([os.path.join(BIN, "preflight-run"),
                             *args], env)
        return rc, json.loads(out)

    def skill_run(self):
        rc, out, _err = run([sys.executable, SKILL_CHECKER,
                             "--json"], self.env)
        return rc, json.loads(out)


class TestManifestShape(unittest.TestCase):
    def test_seed_parses_and_validates(self):
        data = json.load(open(os.path.join(TREE, "checks.json")))
        self.assertEqual(lib.validate_manifest(data), [])
        self.assertEqual(len(data["sections"]), 10)
        self.assertEqual(len(data["items"]), 45)

    def test_no_item_hardcoded_in_runner(self):
        # The runner holds probe logic only: no seed item label
        # appears in preflightlib.py.
        src = open(os.path.join(BIN, "preflightlib.py")).read()
        data = json.load(open(os.path.join(TREE, "checks.json")))
        for item in data["items"]:
            if item["probe"]["kind"] in ("fleet-plugins",
                                         "aliases-block",
                                         "fleet-index"):
                continue  # generators name their rows at run time
            if item["label"] in lib.PROBE_KINDS:
                continue  # a probe kind may share the thing's name
            self.assertNotIn('"%s"' % item["label"], src,
                             "label hardcoded in runner: %s"
                             % item["label"])


# The v0.2.0 remedy actions: exactly these entries declare one.
REMEDY_IDS = {
    "git", "jq", "sqlite3-cli", "sqlite3-module", "node",
    "flock", "ffmpeg", "blender", "chrome-for-testing",
    "capture-route", "cuda-toolkit", "bun", "tesserax",
    "tessera-serve", "fleet-index", "ryd-engine",
    "forma-install", "forma-mcp", "state-root",
    "captures-folder", "ryd-dashboard", "forma-server",
}
# sha256 of the seed in the seed's own canonical form
# (sorted keys, compact separators, ensure_ascii off) with
# remedyAction stripped — the stripped seed must reproduce
# it, proving the remedyAction field is additive only. The
# baseline was the v0.1.1 seed (3b3b879f…) through v0.2.4;
# v0.2.5 changed two items' source text (the fleet
# enablement rule), so the baseline is re-pinned here at
# the v0.2.5 bytes and the additive claim runs from them.
SEED_V011_DIGEST = "0e615c0030c42af28889d11c4d4c41533f924ba3" \
                   "7b16751335b7c2e2be41d1ff"


class TestRemedyShape(unittest.TestCase):
    def test_remedy_actions_additive_only(self):
        data = json.load(open(os.path.join(TREE, "checks.json")))
        declared = {it["id"] for it in data["items"]
                    if it.get("remedyAction")}
        self.assertEqual(declared, REMEDY_IDS)
        for it in data["items"]:
            if it.get("remedyAction"):
                self.assertIn(it["remedyAction"]["risk"],
                              ("act", "sensitive"))
        stripped = json.loads(json.dumps(data))
        for it in stripped["items"]:
            it.pop("remedyAction", None)
        canon = json.dumps(stripped, sort_keys=True,
                           separators=(",", ":"),
                           ensure_ascii=False)
        self.assertEqual(
            hashlib.sha256(canon.encode()).hexdigest(),
            SEED_V011_DIGEST)

    def test_validate_rejects_bad_remedy_action(self):
        data = json.load(open(os.path.join(TREE, "checks.json")))

        def problems_with(action):
            mutated = json.loads(json.dumps(data))
            for it in mutated["items"]:
                if it["id"] == "git":
                    it["remedyAction"] = action
            return lib.validate_manifest(mutated)

        bad = problems_with("sudo pacman -S git")  # a shell string
        self.assertTrue(any("remedyAction" in p for p in bad))
        bad = problems_with({"verb": [], "label": "x",
                             "risk": "act"})
        self.assertTrue(any("remedyAction" in p for p in bad))
        bad = problems_with({"verb": ["true"], "label": "x",
                             "risk": "destructive"})
        self.assertTrue(any("remedyAction" in p for p in bad))
        bad = problems_with({"verb": ["true"], "risk": "act"})
        self.assertTrue(any("remedyAction" in p for p in bad))
        good = problems_with({"verb": ["true"], "label": "x",
                              "risk": "act", "note": "n"})
        self.assertEqual(good, [])

    def test_panel_wires_remedy(self):
        qml = open(os.path.join(TREE, "Panel.qml")).read()
        self.assertIn("bin/preflight-remedy", qml)
        self.assertIn("remedyAction", qml)
        self.assertIn("runRemedy", qml)


class TestFixtureRun(FixtureCase):
    def test_fixture_grades_clean_52(self):
        rc, data = self.plugin_run()
        self.assertEqual(rc, 0)
        self.assertEqual(len(data["items"]), 52)
        self.assertEqual(data["counts"], {
            "PASS": 45, "OPTIONAL": 1, "MANUAL": 6})
        self.assertEqual(data["manifestSource"], "seed")
        grades = {i["id"]: i["grade"] for i in data["items"]}
        for nid in NEW_IDS:
            self.assertEqual(grades[nid], "PASS",
                             "new entry %s must PASS its stub"
                             % nid)

    def test_parity_with_skill_checker(self):
        prc, plugin = self.plugin_run()
        src, skill = self.skill_run()
        self.assertEqual(prc, src)
        mine = [(i["sectionTitle"], i["label"], i["grade"])
                for i in plugin["items"]]
        theirs = [(i["section"], i["label"], i["grade"])
                  for i in skill["items"]]
        extra = [t for t in mine if t[1] in NEW_LABELS]
        self.assertEqual({t[1] for t in extra}, NEW_LABELS)
        self.assertEqual(len(mine) - len(theirs), len(NEW_LABELS))
        self.assertEqual([t for t in mine if t[1] not in NEW_LABELS],
                         theirs)

    def test_receipt_absent_stated(self):
        _rc, data = self.plugin_run()
        self.assertIn("absent", data["memReceipt"])

    def test_receipt_written_with_stub_writer(self):
        log = os.path.join(self.tmp, "mem-add.log")
        stub = os.path.join(self.tmp, "mem-add-stub")
        with open(stub, "w") as fh:
            fh.write("#!/bin/sh\nprintf '%%s\\n' \"$*\" >> %s\n"
                     "echo '{\"id\": \"x\"}'\n" % log)
        os.chmod(stub, 0o755)
        _rc, data = self.plugin_run(
            extra_env={"PREFLIGHT_MEM_ADD": stub})
        self.assertIn("written", data["memReceipt"])
        text = open(log).read()
        self.assertIn("--kind panel", text)
        self.assertIn("--source somacomarchy.preflight", text)
        self.assertIn('"surface": "preflight"', text
                      .replace('\\"', '"'))


class TestFleetEnablementRule(unittest.TestCase):
    """v0.2.5 regression (device run 2026-12-02 23:39 PT): the
    fleet rows grade enablement by the shell's own rule —
    shell.json plugins[] minus disabledPlugins[] — the
    installed version from the plugin dir's manifest only,
    and a shell.json that cannot answer grades UNKNOWN, never
    MISSING. The pre-fix key-walk graded ten running plugins
    MISSING, this panel among them, because the id never
    appears as a dict key in the shell's real shape."""

    PID = "somacomarchy.conversation"

    def box(self, shell_json_text, manifest_version="0.4.3",
            index_version="0.4.3"):
        root = tempfile.mkdtemp(prefix="preflight-fleet-")
        self.addCleanup(shutil.rmtree, root, True)
        home = os.path.join(root, "home")
        pdir = os.path.join(home, ".config", "omarchy",
                            "plugins", self.PID)
        os.makedirs(pdir)
        with open(os.path.join(pdir, "manifest.json"),
                  "w") as fh:
            json.dump({"id": self.PID,
                       "version": manifest_version}, fh)
        if shell_json_text is not None:
            with open(os.path.join(home, ".config", "omarchy",
                                   "shell.json"), "w") as fh:
                fh.write(shell_json_text)
        mgr = os.path.join(root, "manager")
        os.makedirs(os.path.join(mgr, "repo"))
        with open(os.path.join(mgr, "repo", "fleet.json"),
                  "w") as fh:
            json.dump([{"id": self.PID, "name": "Conversation",
                        "version": index_version,
                        "repo": "https://example.invalid/x"}], fh)
        return {"HOME": home,
                "XDG_CONFIG_HOME": os.path.join(home, ".config"),
                "XDG_STATE_HOME": os.path.join(home, ".local",
                                               "state"),
                "MANAGER_STATE_DIR": mgr}

    def grade(self, env):
        old = dict(os.environ)
        os.environ.update(env)
        try:
            rows = lib.probe_fleet_plugins(
                {"id": "fleet-plugins"}, lib.Ctx())
        finally:
            os.environ.clear()
            os.environ.update(old)
        mine = [r for r in rows
                if r["id"] == "fleet-plugins:%s" % self.PID]
        self.assertEqual(len(mine), 1)
        return mine[0]

    def test_enabled_in_fact_object_entry(self):
        # The device case: enabled in fact (in plugins[]),
        # absent as a dict key anywhere in shell.json. The
        # entry object also carries a stale add-time version:
        # it must not surface as the installed version.
        row = self.grade(self.box(
            '{"plugins": [{"id": "%s", "version": "0.0.9"}], '
            '"disabledPlugins": []}' % self.PID))
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("installed 0.4.3, enabled", row["detail"])
        self.assertNotIn("0.0.9", row["detail"])

    def test_enabled_string_entry(self):
        row = self.grade(self.box(
            '{"plugins": ["%s"]}' % self.PID))
        self.assertEqual(row["grade"], "PASS")

    def test_shell_json_absent_grades_unknown(self):
        row = self.grade(self.box(None))
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("absent or unreadable", row["detail"])

    def test_shell_json_without_plugins_list_grades_unknown(self):
        # The fictional shape the old fixture (and the old
        # probe) trusted: ids as dict keys. It cannot answer
        # under the shell's rule, so UNKNOWN with the reason —
        # never MISSING on a guessed source.
        row = self.grade(self.box(
            '{"shell": {"panels": {"%s": {}}}}' % self.PID))
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("no plugins list", row["detail"])

    def test_genuinely_disabled_absent_from_plugins(self):
        row = self.grade(self.box(
            '{"plugins": ["somacomarchy.tessera"], '
            '"disabledPlugins": []}'))
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("not enabled", row["detail"])

    def test_genuinely_disabled_in_disabled_plugins(self):
        row = self.grade(self.box(
            '{"plugins": ["%s"], "disabledPlugins": ["%s"]}'
            % (self.PID, self.PID)))
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("not enabled", row["detail"])

    def test_stale_shell_version_manifest_wins(self):
        # shell.json's entry claims 0.1.0 (stamped at first
        # install); the manifest reads 0.4.3 and the index
        # 0.4.2. The drift line must speak in manifest and
        # index versions only.
        row = self.grade(self.box(
            '{"plugins": [{"id": "%s", "version": "0.1.0"}]}'
            % self.PID, index_version="0.4.2"))
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("installed 0.4.3", row["detail"])
        self.assertIn("index claims 0.4.2", row["detail"])
        self.assertNotIn("installed 0.1.0", row["detail"])
        self.assertIn("manager's fetched index", row["source"])


class TestSelection(FixtureCase):
    def set_state(self, key, value):
        rc, out, _ = run([os.path.join(BIN, "preflight-state"),
                          "set", key, value], self.env)
        self.assertEqual(rc, 0, out)
        return json.loads(out)

    def test_selection_persists_and_probe_follows(self):
        state = self.set_state("selectedChecks",
                               '["git", "jq"]')
        self.assertEqual(state["selectedChecks"], ["git", "jq"])
        rc, out, _ = run([os.path.join(BIN, "preflight-probe")],
                         self.env)
        self.assertEqual(rc, 0)
        status = json.loads(out)
        flags = {}
        for sec in status["checkSections"]:
            for item in sec["items"]:
                flags[item["id"]] = item["selected"]
        self.assertTrue(flags["git"])
        self.assertTrue(flags["jq"])
        self.assertFalse(flags["omarchy-cli"])
        self.set_state("selectedChecks", "all")
        rc, out, _ = run([os.path.join(BIN, "preflight-probe")],
                         self.env)
        flags = {}
        for sec in json.loads(out)["checkSections"]:
            for item in sec["items"]:
                flags[item["id"]] = item["selected"]
        self.assertTrue(all(flags.values()))

    def test_unchecked_required_does_not_fail_run(self):
        # Break the box: remove the omarchy stub so omarchy-cli
        # grades MISSING in a full run.
        os.unlink(os.path.join(self.bindir, "omarchy"))
        try:
            rc, data = self.plugin_run(args=("--json", "--all"))
            self.assertEqual(rc, 1)
            grades = {i["id"]: i["grade"] for i in data["items"]}
            self.assertEqual(grades["omarchy-cli"], "MISSING")
            # Now persist a selection without it: it must not
            # run, and the run must pass.
            manifest, _ = lib.load_manifest()
            keep = [it["id"] for it in manifest["items"]
                    if it["id"] != "omarchy-cli"]
            self.set_state("selectedChecks", json.dumps(keep))
            rc, data = self.plugin_run()
            self.assertEqual(rc, 0)
            self.assertNotIn("omarchy-cli",
                             data["selectedItems"])
            self.assertNotIn("omarchy CLI",
                             [i["label"] for i in data["items"]])
        finally:
            stub = os.path.join(self.bindir, "omarchy")
            with open(stub, "w") as fh:
                fh.write("#!/bin/sh\nexit 0\n")
            os.chmod(stub, 0o755)
            self.set_state("selectedChecks", "all")


class TestManifestEditing(FixtureCase):
    def seed_hash(self):
        return hashlib.sha256(open(
            os.path.join(TREE, "checks.json"), "rb").read()
        ).hexdigest()

    def manifest(self, *args):
        rc, out, _ = run([os.path.join(BIN, "preflight-manifest"),
                          *args], self.env)
        return rc, json.loads(out)

    def test_add_remove_reset_override(self):
        before = self.seed_hash()
        stub = os.path.join(self.bindir, "frobnicator")
        with open(stub, "w") as fh:
            fh.write("#!/bin/sh\nexit 0\n")
        os.chmod(stub, 0o755)
        rc, out = self.manifest(
            "add", "--label", "frobnicator CLI", "--section",
            "tools", "--kind", "which", "--target", "frobnicator",
            "--grade-class", "required", "--remedy",
            "Install the frobnicator.", "--source", "test record")
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["added"]["id"], "frobnicator-cli")
        # The override is in force and the runner obeys it.
        rc, data = self.plugin_run()
        self.assertEqual(data["manifestSource"], "override")
        self.assertEqual(data["manifestItems"], 46)
        self.assertEqual(len(data["items"]), 53)
        grades = {i["id"]: i["grade"] for i in data["items"]}
        self.assertEqual(grades["frobnicator-cli"], "PASS")
        # Remove restores the count; reset restores the seed.
        rc, out = self.manifest("remove", "--id", "frobnicator-cli")
        self.assertEqual(rc, 0)
        rc, data = self.plugin_run()
        self.assertEqual(data["manifestItems"], 45)
        rc, out = self.manifest("reset")
        self.assertEqual(rc, 0)
        rc, data = self.plugin_run()
        self.assertEqual(data["manifestSource"], "seed")
        self.assertEqual(self.seed_hash(), before)

    def test_add_refuses_bad_input(self):
        rc, out = self.manifest(
            "add", "--label", "bad port", "--section", "tools",
            "--kind", "tcp", "--target", "notaport",
            "--grade-class", "required")
        self.assertEqual(rc, 2)
        self.assertIn("error", out)
        rc, out = self.manifest("remove", "--id", "no-such-item")
        self.assertEqual(rc, 2)
        self.manifest("reset")


class TestVmParity(unittest.TestCase):
    def test_parity_on_this_machine(self):
        tmp = tempfile.mkdtemp(prefix="preflight-vm-")
        try:
            env = base_env({"PREFLIGHT_STATE_DIR": tmp})
            prc, pout, _ = run([os.path.join(BIN, "preflight-run"),
                                "--json"], env)
            src, sout, _ = run([sys.executable, SKILL_CHECKER,
                                "--json"], env)
            self.assertEqual(prc, src)
            plugin = json.loads(pout)
            skill = json.loads(sout)
            mine = [(i["sectionTitle"], i["label"], i["grade"])
                    for i in plugin["items"]]
            theirs = [(i["section"], i["label"], i["grade"])
                      for i in skill["items"]]
            self.assertEqual(
                len(mine) - len(theirs), len(NEW_LABELS))
            self.assertEqual(
                [t for t in mine if t[1] not in NEW_LABELS],
                theirs)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestUpdateCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-update-")
        self.repo = os.path.join(self.tmp, "repo")
        self.state = os.path.join(self.tmp, "state")
        self.plugins = os.path.join(self.tmp, "plugins")
        os.makedirs(self.repo)
        os.makedirs(self.plugins)
        run(["git", "init", "--quiet", self.repo], base_env())
        run(["git", "-C", self.repo, "config", "user.email",
             "t@t"], base_env())
        run(["git", "-C", self.repo, "config", "user.name", "t"],
            base_env())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def set_repo_version(self, version):
        with open(os.path.join(self.repo, "manifest.json"),
                  "w") as fh:
            json.dump({"id": "somacomarchy.preflight",
                       "version": version}, fh)
        run(["git", "-C", self.repo, "add", "-A"], base_env())
        run(["git", "-C", self.repo, "commit", "--quiet", "-m",
             "v%s" % version], base_env())

    def check(self, repo=None, raw=None):
        env = base_env({
            "PREFLIGHT_STATE_DIR": self.state,
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
            "PREFLIGHT_REPO_URL": repo or self.repo,
            "PREFLIGHT_UPDATE_RAW_URL":
                raw or ("file://" + os.path.join(
                    self.repo, "manifest.json")),
        })
        rc, out, _ = run([os.path.join(
            BIN, "preflight-update-check")], env)
        self.assertEqual(rc, 0, out)
        return json.loads(out)

    def test_available_current_ahead_unknown(self):
        self.set_repo_version("0.3.0")
        self.assertEqual(self.check()["state"], "available")
        self.set_repo_version("0.2.5")
        self.assertEqual(self.check()["state"], "current")
        self.set_repo_version("0.1.1")
        out = self.check()
        self.assertEqual(out["state"], "ahead")
        self.assertFalse(out["plugin"]["updateAvailable"])
        out = self.check(repo=os.path.join(self.tmp, "nope"),
                         raw="file:///nonexistent/manifest.json")
        self.assertEqual(out["state"], "unknown")
        self.assertTrue(out["plugin"]["reason"])


class TestUpdateCheckAuthority(TestUpdateCheck):
    """The v0.2.1 authority rule, with the founder's device
    case as the lead fixture: on the box (2026-12-02, minutes
    after the v0.2.0 push) the raw manifest fetch still
    claimed the old version while the clone fetched in the
    same run read the new one, and the old disagreement veto
    graded `unknown` and greyed the Update button. The clone
    is content-addressed and fresh; it grades. The fetch is
    advisory: a disagreement is noted, never a veto."""

    def raw_file(self, version):
        path = os.path.join(self.tmp, "raw-%s.json" % version)
        with open(path, "w") as fh:
            json.dump({"id": "somacomarchy.preflight",
                       "version": version}, fh)
        return "file://" + path

    def test_stale_fetch_fresh_clone_grades_available(self):
        # The device case: the fetch lags behind (CDN cache),
        # the clone reads the new release.
        self.set_repo_version("0.3.0")
        out = self.check(raw=self.raw_file("0.2.1"))
        self.assertEqual(out["state"], "available")
        self.assertTrue(out["plugin"]["updateAvailable"])
        self.assertEqual(out["plugin"]["latest"], "0.3.0")
        self.assertEqual(
            out["components"][0]["upstream"]["source"], "clone")
        reason = out["plugin"]["reason"]
        self.assertIn("0.2.1", reason)
        self.assertIn("0.3.0", reason)
        self.assertIn("never a veto", reason)

    def test_inflated_fetch_cannot_outgrade_clone(self):
        # The fetch cannot inflate the grade either: it
        # claims 9.9.9, the clone's 0.3.0 is what grades.
        self.set_repo_version("0.3.0")
        out = self.check(raw=self.raw_file("9.9.9"))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], "0.3.0")
        self.assertIn("9.9.9", out["plugin"]["reason"])

    def test_agreeing_fetch_leaves_reason_empty(self):
        self.set_repo_version("0.3.0")
        out = self.check()
        self.assertEqual(out["state"], "available")
        self.assertFalse(out["plugin"]["reason"])

    def test_clone_failure_grades_from_fetch_failure_stated(self):
        out = self.check(repo=os.path.join(self.tmp, "nope"),
                         raw=self.raw_file("0.3.0"))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], "0.3.0")
        upstream = out["components"][0]["upstream"]
        self.assertEqual(upstream["source"], "manifest")
        self.assertEqual(upstream["graded"], "fallback")
        self.assertIn("clone", out["plugin"]["reason"])


class TestRemedy(unittest.TestCase):
    """bin/preflight-remedy against a custom seed (PREFLIGHT_SEED)
    and stub verbs: the flip stub's remedy creates the binary
    its check probes, so before -> after is a real state flip,
    not a scripted grade."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-remedy-")
        self.bindir = os.path.join(self.tmp, "bin")
        self.state = os.path.join(self.tmp, "state")
        self.plugins = os.path.join(self.tmp, "plugins")
        for d in (self.bindir, self.state, self.plugins):
            os.makedirs(d)
        self.argv_log = os.path.join(self.tmp, "argv.log")

        def stub(name, body):
            path = os.path.join(self.bindir, name)
            with open(path, "w") as fh:
                fh.write("#!/bin/sh\n%s\n" % body)
            os.chmod(path, 0o755)
            return path

        stub("passbin", "exit 0")
        maker = stub("make-flipbin",
                     "cat > %s <<'EOS'\n#!/bin/sh\nexit 0\nEOS\n"
                     "chmod +x %s"
                     % (os.path.join(self.bindir, "flipbin"),
                        os.path.join(self.bindir, "flipbin")))
        logger = stub("argv-logger",
                      "printf '%%s\\n' \"$@\" >> %s\nexit 0"
                      % self.argv_log)
        seed = {
            "manifestVersion": 1,
            "stamp": "TEST",
            "sections": [{"id": "tools", "title": "Tools"}],
            "items": [
                {"id": "flip", "section": "tools",
                 "label": "flipbin CLI",
                 "probe": {"kind": "which", "target": "flipbin"},
                 "gradeClass": "required",
                 "remedy": "Run the maker.",
                 "source": "test record",
                 "remedyAction": {
                     "verb": [maker], "label": "Make flipbin",
                     "risk": "act", "note": "test"}},
                {"id": "senscheck", "section": "tools",
                 "label": "senscheck",
                 "probe": {"kind": "cmd", "argv": ["false"],
                           "absentGrade": "MISSING",
                           "failGrade": "MISSING"},
                 "gradeClass": "required",
                 "remedy": "Log the argv.",
                 "source": "test record",
                 "remedyAction": {
                     "verb": [logger, "a b", "c"],
                     "label": "Log the argv",
                     "risk": "sensitive"}},
                {"id": "prose", "section": "tools",
                 "label": "prosebin CLI",
                 "probe": {"kind": "which", "target": "prosebin"},
                 "gradeClass": "required",
                 "remedy": "Do it by hand.",
                 "source": "test record"},
                {"id": "passer", "section": "tools",
                 "label": "passbin CLI",
                 "probe": {"kind": "which", "target": "passbin"},
                 "gradeClass": "required",
                 "remedy": "",
                 "source": "test record",
                 "remedyAction": {
                     "verb": [logger, "forced"],
                     "label": "Log anyway", "risk": "act"}},
            ],
        }
        self.seed = os.path.join(self.tmp, "checks.json")
        with open(self.seed, "w") as fh:
            json.dump(seed, fh)
        self.env = base_env({
            "HOME": self.tmp,
            "PATH": self.bindir + ":/usr/bin:/bin",
            "PREFLIGHT_STATE_DIR": self.state,
            "PREFLIGHT_SEED": self.seed,
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
        })

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def remedy(self, *args, extra_env=None):
        env = dict(self.env)
        if extra_env:
            env.update(extra_env)
        rc, out, _err = run([os.path.join(BIN, "preflight-remedy"),
                             *args], env)
        return rc, json.loads(out)

    def test_remedy_runs_declared_argv_and_flips_grade(self):
        rc, out = self.remedy("flip")
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["before"], "MISSING")
        self.assertEqual(out["actionExit"], 0)
        self.assertEqual(out["after"], "PASS")
        self.assertTrue(out["changed"])
        self.assertTrue(os.path.isfile(
            os.path.join(self.bindir, "flipbin")))
        # The state log carries the execution.
        lines = open(os.path.join(
            self.state, "remedies.jsonl")).read().strip().splitlines()
        self.assertEqual(len(lines), 1)
        record = json.loads(lines[0])
        self.assertEqual(record["id"], "flip")
        self.assertEqual(record["before"], "MISSING")
        self.assertEqual(record["after"], "PASS")
        verdicts = open(os.path.join(
            self.state, "verdicts.jsonl")).read()
        self.assertIn("preflight remedy flip", verdicts)

    def test_remedy_argv_exact_no_shell(self):
        rc, out = self.remedy("senscheck")
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["action"]["risk"], "sensitive")
        # The declared argv reached the stub untouched: the
        # element containing a space arrived as ONE argument.
        self.assertEqual(open(self.argv_log).read().splitlines(),
                         ["a b", "c"])
        self.assertEqual(out["before"], "MISSING")
        self.assertEqual(out["after"], "MISSING")
        self.assertFalse(out["changed"])

    def test_unknown_id_refused_by_name(self):
        rc, out = self.remedy("no-such-check")
        self.assertEqual(rc, 2)
        self.assertEqual(out["refusal"], "unknown-id")
        self.assertIn("no-such-check", out["error"])

    def test_no_action_entry_refused_by_name(self):
        rc, out = self.remedy("prose")
        self.assertEqual(rc, 2)
        self.assertEqual(out["refusal"], "no-action")
        self.assertIn("prose", out["error"])
        self.assertIn("Do it by hand.", out["error"])

    def test_pass_refuses_then_force_runs(self):
        rc, out = self.remedy("passer")
        self.assertEqual(rc, 3)
        self.assertEqual(out["refusal"], "already-satisfied")
        self.assertFalse(os.path.exists(self.argv_log))
        rc, out = self.remedy("passer", "--force")
        self.assertEqual(rc, 0, out)
        self.assertTrue(out["forced"])
        self.assertEqual(out["before"], "PASS")
        self.assertEqual(out["after"], "PASS")
        self.assertEqual(open(self.argv_log).read().splitlines(),
                         ["forced"])

    def test_sensitive_receipt_carries_risk(self):
        log = os.path.join(self.tmp, "mem-add.log")
        stub = os.path.join(self.tmp, "mem-add-stub")
        with open(stub, "w") as fh:
            fh.write("#!/bin/sh\nprintf '%%s\\n' \"$*\" >> %s\n"
                     "echo '{\"id\": \"x\"}'\n" % log)
        os.chmod(stub, 0o755)
        rc, out = self.remedy(
            "senscheck", extra_env={"PREFLIGHT_MEM_ADD": stub})
        self.assertEqual(rc, 0, out)
        self.assertIn("written", out["memReceipt"])
        text = open(log).read().replace('\\"', '"')
        self.assertIn("--kind panel", text)
        self.assertIn('"surface": "preflight"', text)
        self.assertIn('"remedy"', text)
        self.assertIn('"risk": "sensitive"', text)
        self.assertIn('"id": "senscheck"', text)

    def test_mem_absent_stated_not_failed(self):
        rc, out = self.remedy("flip")
        self.assertEqual(rc, 0, out)
        self.assertIn("absent", out["memReceipt"])


class TestRemedyFloat(unittest.TestCase):
    """v0.2.2 (founder device instruction 2026-12-02: "it
    should float the remedy list to the top"): the probe's
    Results payload orders remedy-carrying rows first —
    required MISSING with a remedy, then any other non-PASS
    row with a remedyAction, then the rest in manifest
    order — and carries the floated count the panel's
    "Needs a remedy" caption renders. Presentation only:
    the saved last-run.json keeps manifest order."""

    ACTION = {"verb": ["/bin/true"], "label": "Fix it",
              "risk": "act", "note": ""}

    def item(self, iid, grade, gclass, remedy="", action=None):
        return {"id": iid, "section": "s", "sectionTitle": "S",
                "label": iid, "grade": grade,
                "gradeClass": gclass, "detail": "",
                "remedy": remedy, "remedyAction": action,
                "source": "test"}

    def probe_with_run(self, items):
        tmp = tempfile.mkdtemp(prefix="preflight-float-")
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "last-run.json")
        with open(path, "w") as fh:
            json.dump({"verdict": "fixture", "counts": {},
                       "items": items}, fh)
        env = base_env({"PREFLIGHT_STATE_DIR": tmp,
                        "HOME": tmp})
        rc, out, err = run([os.path.join(BIN, "preflight-probe")],
                           env)
        self.assertEqual(rc, 0, err)
        with open(path) as fh:
            saved = json.load(fh)
        return json.loads(out)["lastRun"], saved

    def test_float_order_and_count(self):
        items = [
            self.item("a-pass", "PASS", "required"),
            self.item("b-opt-action", "OPTIONAL", "optional",
                      action=self.ACTION),
            self.item("c-req-missing", "MISSING", "required",
                      remedy="install the thing"),
            self.item("d-pass", "PASS", "optional"),
            self.item("e-req-missing-action", "MISSING",
                      "required", action=self.ACTION),
            self.item("f-manual", "MANUAL", "manual"),
            self.item("g-unknown-action", "UNKNOWN", "optional",
                      action=self.ACTION),
            self.item("h-req-missing-noremedy", "MISSING",
                      "required"),
        ]
        last, saved = self.probe_with_run(items)
        self.assertEqual(
            [i["id"] for i in last["items"]],
            ["c-req-missing", "e-req-missing-action",
             "b-opt-action", "g-unknown-action",
             "a-pass", "d-pass", "f-manual",
             "h-req-missing-noremedy"])
        self.assertEqual(last["remedyFloat"], 4)
        # The saved run keeps manifest order; only the
        # payload floats.
        self.assertEqual([i["id"] for i in saved["items"]],
                         [i["id"] for i in items])
        self.assertNotIn("remedyFloat", saved)

    def test_no_float_when_nothing_carries_a_remedy(self):
        items = [
            self.item("a-pass", "PASS", "required"),
            self.item("h-req-missing-noremedy", "MISSING",
                      "required"),
            self.item("f-manual", "MANUAL", "manual"),
        ]
        last, _ = self.probe_with_run(items)
        self.assertEqual(last["remedyFloat"], 0)
        self.assertEqual([i["id"] for i in last["items"]],
                         [i["id"] for i in items])

    def test_panel_wires_caption(self):
        qml = open(os.path.join(TREE, "Panel.qml")).read()
        self.assertIn("Needs a remedy", qml)
        self.assertIn("remedyFloat", qml)


if __name__ == "__main__":
    unittest.main(verbosity=2)
