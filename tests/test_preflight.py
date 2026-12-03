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
  - fleet-derived coverage (v0.3.0): the fleet rows are
    GENERATED from the index on the box — per installed
    plugin, aspect rows for registration (installed vs
    the manager's clone of the published tree, stale copy
    distinguished from registered-nowhere), state dirs,
    the update contract's persisted check and snapshots —
    plus the tree seed items (plugins dir, CLI binaries
    and invocations, container records and fleet view).
    A NEW index entry produces its rows with no code
    change; an entry that cannot be derived emits one
    UNKNOWN row naming why. The generated coverage is the
    plugin's own record: parity with the skill checker is
    asserted modulo exactly the plugin-only rows (the
    v0.1.1 mechanism, extended to generated ids), and the
    fixture asserts the generated id set exactly.
"""

import hashlib
import json
import os
import re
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

# The v0.3.0 plugin-only coverage, same mechanism: five seed
# items the skill checker does not carry, plus the fleet
# aspect rows the generator derives per installed plugin
# (their ids are structured, so the filter matches the id
# shape — a shared row can never hide behind it, since seed
# rows carry none of these suffixes).
V030_LABELS = {"Plugins directory",
               "Container fleet view (host probe)",
               "CLI command (somacomarchy + somacomarchy-tui)",
               "CLI invocations log",
               "Container session records"}
V030_SEED_IDS = {"plugins-dir", "container-fleet",
                 "cli-binaries", "cli-invocations",
                 "container-records"}
GENERATED_ID = re.compile(
    r"^fleet-plugins:.+:(registration|state|update|backups)$"
    r"|^fleet-plugins:entry-\d+$")


def plugin_only(item):
    """A run row the skill checker does not emit: a named
    plugin-only seed row (v0.1.1 / v0.3.0) or a generated
    fleet aspect row (v0.3.0)."""
    return item["label"] in NEW_LABELS \
        or item["label"] in V030_LABELS \
        or bool(GENERATED_ID.match(item["id"]))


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

    def mkplugin(pid, version, bins=(), registration=None):
        d = os.path.join(home, ".config/omarchy/plugins", pid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "manifest.json"), "w") as fh:
            fh.write('{"id": "%s", "version": "%s", "kinds": '
                     '["service", "panel"]}\n' % (pid, version))
        for name in bins:
            bdir = os.path.join(d, "bin")
            os.makedirs(bdir, exist_ok=True)
            path = os.path.join(bdir, name)
            with open(path, "w") as fh:
                fh.write("#!/bin/sh\nexit 0\n")
            os.chmod(path, 0o755)
        if registration is not None:
            with open(os.path.join(d, "chat-surface.json"),
                      "w") as fh:
                fh.write(registration)

    # The v0.3.0 generated coverage reads the installed trees'
    # own records: a *-update-check bin is the 11016
    # signature (the manager tree carries none, by design —
    # its derived absence is a fixture case), and a
    # chat-surface.json is the registration. Tessera's
    # installed copy is container-ready; forma's is a surface
    # without a container section; conversation's installed
    # copy predates its registration entirely (the stale-copy
    # case — its published clone below carries one).
    mkplugin("somacomarchy.tessera", "0.11.0",
             bins=("tessera-update-check",),
             registration='{"surface": "tessera", '
                          '"displayName": "Tessera", '
                          '"container": {"content": '
                          '"Content.qml", "capabilities": '
                          '["detach"]}}')
    mkplugin("somacomarchy.removeyourdata", "0.5.0",
             bins=("ryd-update-check",))
    mkplugin("somacomarchy.conversation", "0.1.0",
             bins=("conversation-update-check",))
    mkplugin("somacomarchy.imbuuid-mem", "0.1.0",
             bins=("mem-update-check",))
    mkplugin("somacomarchy.forma", "0.2.0",
             bins=("forma-update-check",),
             registration='{"surface": "forma", '
                          '"displayName": "Forma"}')
    mkplugin("somacomarchy.manager", "0.1.0")
    mkplugin("somacomarchy.anime", "0.1.0")
    mkplugin("nixfred.infomarchy", "1.5.2")

    # The manager's clones of the published trees (its fetch
    # clones every fleet repo into clones/<id>/): the
    # registration aspect reads the published side here.
    # Conversation's clone carries the registration its
    # installed copy predates; the rest carry none.
    clones = os.path.join(home, ".local/state/omarchy/"
                          "somacomarchy-manager/clones")
    for pid, version in (("somacomarchy.tessera", "0.12.0"),
                         ("somacomarchy.removeyourdata", "0.5.0"),
                         ("somacomarchy.conversation", "0.4.3"),
                         ("somacomarchy.imbuuid-mem", "0.2.0"),
                         ("somacomarchy.forma", "0.3.0"),
                         ("somacomarchy.manager", "0.1.1")):
        d = os.path.join(clones, pid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "manifest.json"), "w") as fh:
            fh.write('{"id": "%s", "version": "%s"}\n'
                     % (pid, version))
    with open(os.path.join(clones, "somacomarchy.conversation",
                           "chat-surface.json"), "w") as fh:
        fh.write('{"surface": "conversation", '
                 '"displayName": "Conversation", '
                 '"container": {"content": "Content.qml", '
                 '"capabilities": ["detach", "duplicate"]}}')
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

    # v0.3.0 state records the generated aspects grade:
    # persisted update checks (the 11016 shape: top-level
    # state + checkedAt, plugin.current/latest), one applied
    # update's snapshot dir, and the CLI + container records.
    def write(path, text):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write(text)

    state = os.path.join(home, ".local/state/omarchy")
    write(os.path.join(state, "tessera/update-check.json"),
          '{"state": "available", "checkedAt": '
          '"2026-12-02T20:00:00-07:00", "plugin": {"current": '
          '"0.11.0", "latest": "0.12.0", "state": '
          '"available"}}\n')
    write(os.path.join(state,
                       "remove-your-data/update-check.json"),
          '{"state": "current", "checkedAt": '
          '"2026-12-02T20:00:00-07:00", "plugin": {"current": '
          '"0.5.0", "latest": "0.5.0", "state": "current"}}\n')
    write(os.path.join(state, "conversation/update-check.json"),
          '{"state": "available", "checkedAt": '
          '"2026-12-02T20:00:00-07:00", "plugin": {"current": '
          '"0.1.0", "latest": "0.4.3", "state": '
          '"available"}}\n')
    write(os.path.join(state, "conversation/backups/"
                       "20261202-200000/manifest.json"),
          '{"id": "somacomarchy.conversation", '
          '"version": "0.1.0"}\n')
    # The CLI, placed and current: the plugin tree in the
    # plugins dir, the command + TUI in ~/.local/bin answering
    # the same version, and the command's invocations log.
    cli = os.path.join(home, ".config/omarchy/plugins",
                       "somacomarchy.cli")
    write(os.path.join(cli, "manifest.json"),
          '{"id": "somacomarchy.cli", "version": "0.2.0"}\n')
    for name in ("somacomarchy", "somacomarchy-tui"):
        path = os.path.join(cli, "bin", name)
        write(path, '#!/bin/sh\necho "somacomarchy 0.2.0"\n'
              if name == "somacomarchy" else
              "#!/bin/sh\nexit 0\n")
        os.chmod(path, 0o755)
        path = os.path.join(home, ".local/bin", name)
        write(path, '#!/bin/sh\necho "somacomarchy 0.2.0"\n'
              if name == "somacomarchy" else
              "#!/bin/sh\nexit 0\n")
        os.chmod(path, 0o755)
    write(os.path.join(state, "somacomarchy-cli/"
                       "invocations.jsonl"),
          '{"ts": "2026-12-02T20:00:00-07:00", "verb": '
          '"list"}\n{"ts": "2026-12-02T20:05:00-07:00", '
          '"verb": "check"}\n')
    # The container: its fleet verb answers, its record log
    # carries sessions.
    fleet_stub = os.path.join(home, ".config/omarchy/plugins",
                              "somacomarchy.container/bin/"
                              "container-fleet")
    write(fleet_stub,
          "#!/bin/sh\nprintf '%s\\n' '{\"fleet\": "
          "[{\"panelId\": \"somacomarchy.conversation\", "
          "\"state\": \"registered\"}, {\"panelId\": "
          "\"somacomarchy.preflight\", \"state\": "
          "\"admitted\"}]}'\n")
    os.chmod(fleet_stub, 0o755)
    write(os.path.join(state, "container/records.jsonl"),
          '{"seq": 1, "act": "admit"}\n{"seq": 2, "act": '
          '"ask"}\n{"seq": 3, "act": "close"}\n')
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
        self.assertEqual(len(data["items"]), 50)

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


# The remedy actions: exactly these entries declare one
# (v0.3.0 adds cli-binaries — the CLI plugin's own
# installer is the fleet verb its remedy names).
REMEDY_IDS = {
    "git", "jq", "sqlite3-cli", "sqlite3-module", "node",
    "flock", "ffmpeg", "blender", "chrome-for-testing",
    "capture-route", "cuda-toolkit", "bun", "tesserax",
    "tessera-serve", "fleet-index", "ryd-engine",
    "forma-install", "forma-mcp", "state-root",
    "captures-folder", "ryd-dashboard", "forma-server",
    "cli-binaries",
}
# sha256 of the seed in the seed's own canonical form
# (sorted keys, compact separators, ensure_ascii off) with
# remedyAction stripped — the stripped seed must reproduce
# it, proving the remedyAction field is additive only. The
# baseline was the v0.1.1 seed (3b3b879f…) through v0.2.4;
# v0.2.5 changed two items' source text (the fleet
# enablement rule) and re-pinned it there; v0.3.0 adds the
# five tree items and extends the manifest note's probe
# vocabulary, so the baseline is re-pinned here at the
# v0.3.0 bytes and the additive claim runs from them.
SEED_V011_DIGEST = "52768c81c8afc0be7a3f7a248b5b2c9e3f31e58" \
                   "d0abf91758abee346a6fa90ce"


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
    def test_fixture_grades_clean_79(self):
        rc, data = self.plugin_run()
        self.assertEqual(rc, 0)
        self.assertEqual(len(data["items"]), 79)
        self.assertEqual(data["counts"], {
            "PASS": 65, "OPTIONAL": 8, "MANUAL": 6})
        self.assertEqual(data["manifestSource"], "seed")
        grades = {i["id"]: i["grade"] for i in data["items"]}
        for nid in NEW_IDS:
            self.assertEqual(grades[nid], "PASS",
                             "new entry %s must PASS its stub"
                             % nid)
        for nid in V030_SEED_IDS:
            self.assertEqual(grades[nid], "PASS",
                             "tree item %s must PASS its "
                             "fixture records" % nid)
        # The generated aspect rows, per installed plugin:
        # four each for the verb-carrying five, two for the
        # manager (its tree carries no update verb, so the
        # update and snapshot aspects derive no row).
        aspect = {i["id"]: i["grade"] for i in data["items"]
                  if GENERATED_ID.match(i["id"])}
        expected = {}
        for pid in ("somacomarchy.tessera",
                    "somacomarchy.removeyourdata",
                    "somacomarchy.conversation",
                    "somacomarchy.imbuuid-mem",
                    "somacomarchy.forma"):
            for suffix in ("registration", "state", "update",
                           "backups"):
                expected["fleet-plugins:%s:%s" % (pid, suffix)] \
                    = None
        for suffix in ("registration", "state"):
            expected["fleet-plugins:somacomarchy.manager:%s"
                     % suffix] = None
        self.assertEqual(set(aspect), set(expected))
        # The registration branches the fixture models:
        # tessera container-ready, forma surface-only,
        # conversation the stale copy (OPTIONAL), the rest
        # registered-nowhere (PASS).
        reg = "fleet-plugins:%s:registration"
        self.assertEqual(aspect[reg % "somacomarchy.tessera"],
                         "PASS")
        self.assertEqual(aspect[reg % "somacomarchy.forma"],
                         "PASS")
        self.assertEqual(
            aspect[reg % "somacomarchy.conversation"],
            "OPTIONAL")
        stale = [i for i in data["items"]
                 if i["id"] == reg % "somacomarchy.conversation"]
        self.assertIn("stale copy", stale[0]["detail"])
        # Conversation's applied update left its snapshot.
        self.assertEqual(
            aspect["fleet-plugins:somacomarchy.conversation"
                   ":backups"], "PASS")

    def test_parity_with_skill_checker(self):
        prc, plugin = self.plugin_run()
        src, skill = self.skill_run()
        self.assertEqual(prc, src)
        mine = [(i["sectionTitle"], i["label"], i["grade"])
                for i in plugin["items"]]
        theirs = [(i["section"], i["label"], i["grade"])
                  for i in skill["items"]]
        extra = [i for i in plugin["items"] if plugin_only(i)]
        seed_extra = {i["label"] for i in extra
                      if i["id"] in NEW_IDS
                      or i["id"] in V030_SEED_IDS}
        self.assertEqual(seed_extra, NEW_LABELS | V030_LABELS)
        gen_extra = {i["id"] for i in extra
                     if GENERATED_ID.match(i["id"])}
        self.assertEqual(len(extra),
                         len(seed_extra) + len(gen_extra))
        kept = [(i["sectionTitle"], i["label"], i["grade"])
                for i in plugin["items"] if not plugin_only(i)]
        self.assertEqual(kept, theirs)
        self.assertEqual(len(mine) - len(theirs), len(extra))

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


class TestFleetGeneration(unittest.TestCase):
    """v0.3.0 — the generation property: the fleet rows are
    derived from the index on the box, so a plugin joins
    coverage the day it joins the index, and an entry the
    generator cannot derive from is named in an UNKNOWN row
    instead of skipped. These boxes are built per test (the
    TestFleetEnablementRule pattern), in the shell's real
    shapes."""

    def box(self, entries, plugins=None, shell_ids=(),
            clones=None):
        root = tempfile.mkdtemp(prefix="preflight-gen-")
        self.addCleanup(shutil.rmtree, root, True)
        home = os.path.join(root, "home")
        pdir_root = os.path.join(home, ".config", "omarchy",
                                 "plugins")
        os.makedirs(pdir_root)
        for pid, spec in (plugins or {}).items():
            d = os.path.join(pdir_root, pid)
            os.makedirs(d)
            with open(os.path.join(d, "manifest.json"),
                      "w") as fh:
                json.dump({"id": pid,
                           "version": spec.get("version",
                                               "1.0.0")}, fh)
            for name in spec.get("bins", ()):
                bdir = os.path.join(d, "bin")
                os.makedirs(bdir, exist_ok=True)
                path = os.path.join(bdir, name)
                with open(path, "w") as fh:
                    fh.write("#!/bin/sh\nexit 0\n")
                os.chmod(path, 0o755)
            if spec.get("registration") is not None:
                with open(os.path.join(d, "chat-surface.json"),
                          "w") as fh:
                    fh.write(spec["registration"])
            for rel, text in spec.get("state_files",
                                      {}).items():
                path = os.path.join(
                    home, ".local", "state", "omarchy", rel)
                os.makedirs(os.path.dirname(path),
                            exist_ok=True)
                with open(path, "w") as fh:
                    fh.write(text)
        with open(os.path.join(home, ".config", "omarchy",
                               "shell.json"), "w") as fh:
            json.dump({"plugins": list(shell_ids),
                       "disabledPlugins": []}, fh)
        mgr = os.path.join(root, "manager")
        os.makedirs(os.path.join(mgr, "repo"))
        with open(os.path.join(mgr, "repo", "fleet.json"),
                  "w") as fh:
            json.dump(entries, fh)
        for pid, spec in (clones or {}).items():
            d = os.path.join(mgr, "clones", pid)
            os.makedirs(d)
            with open(os.path.join(d, "manifest.json"),
                      "w") as fh:
                json.dump({"id": pid, "version": "9.9.9"}, fh)
            if spec.get("registration") is not None:
                with open(os.path.join(d, "chat-surface.json"),
                          "w") as fh:
                    fh.write(spec["registration"])
        return {"HOME": home,
                "XDG_CONFIG_HOME": os.path.join(home, ".config"),
                "XDG_STATE_HOME": os.path.join(home, ".local",
                                               "state"),
                "MANAGER_STATE_DIR": mgr}

    def rows(self, env):
        old = dict(os.environ)
        os.environ.update(env)
        try:
            return lib.probe_fleet_plugins(
                {"id": "fleet-plugins"}, lib.Ctx())
        finally:
            os.environ.clear()
            os.environ.update(old)

    def by_id(self, rows):
        return {r["id"]: r for r in rows}

    def test_new_entry_produces_its_items(self):
        # The headline property: somacomarchy.newpanel is in
        # no table and no seed — it joined the index, so the
        # run derives its rows from the records alone. Its
        # state aspect grades UNKNOWN naming the missing
        # state-dir record (derived, never skipped), and no
        # update rows derive (its tree carries no verb).
        pid = "somacomarchy.newpanel"
        env = self.box(
            [{"id": pid, "name": "New Panel",
              "version": "1.0.0",
              "repo": "https://example.invalid/newpanel",
              "install": "omarchy plugin add "
                         "https://example.invalid/newpanel"}],
            plugins={pid: {"version": "1.0.0"}},
            shell_ids=(pid,))
        rows = self.by_id(self.rows(env))
        self.assertEqual(set(rows), {
            "fleet-plugins:%s" % pid,
            "fleet-plugins:%s:registration" % pid,
            "fleet-plugins:%s:state" % pid})
        self.assertEqual(rows["fleet-plugins:%s" % pid]
                         ["grade"], "PASS")
        state = rows["fleet-plugins:%s:state" % pid]
        self.assertEqual(state["grade"], "UNKNOWN")
        self.assertIn("no state-dir record", state["detail"])
        reg = rows["fleet-plugins:%s:registration" % pid]
        self.assertEqual(reg["grade"], "UNKNOWN")
        self.assertIn("clone", reg["detail"])

    def test_malformed_entries_named_not_skipped(self):
        env = self.box(
            [{"name": "NoId"}, "a-string-entry",
             {"id": "somacomarchy.ghost", "name": "Ghost",
              "version": "1.0.0",
              "repo": "https://example.invalid/ghost"}])
        rows = self.by_id(self.rows(env))
        for pos in (0, 1):
            row = rows["fleet-plugins:entry-%d" % pos]
            self.assertEqual(row["grade"], "UNKNOWN")
            self.assertIn("never skipped", row["detail"])
        ghost = rows["fleet-plugins:somacomarchy.ghost"]
        self.assertEqual(ghost["grade"], "MISSING")
        # A not-installed plugin derives no aspect rows; its
        # install row is the whole statement.
        self.assertEqual(
            [i for i in rows if ":registration" in i
             or i.endswith(":state")], [])

    def test_registration_unreadable_grades_unknown(self):
        pid = "somacomarchy.conversation"
        env = self.box(
            [{"id": pid, "name": "Conversation",
              "version": "0.4.3",
              "repo": "https://example.invalid/c"}],
            plugins={pid: {"version": "0.4.3",
                           "registration": "{not json"}},
            shell_ids=(pid,), clones={pid: {}})
        rows = self.by_id(self.rows(env))
        row = rows["fleet-plugins:%s:registration" % pid]
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("unreadable", row["detail"])

    def test_update_row_unparseable_and_state_absent(self):
        pid = "somacomarchy.conversation"
        env = self.box(
            [{"id": pid, "name": "Conversation",
              "version": "0.4.3",
              "repo": "https://example.invalid/c"}],
            plugins={pid: {
                "version": "0.4.3",
                "bins": ("conversation-update-check",),
                "state_files": {
                    "conversation/update-check.json":
                        "garbage{"}}},
            shell_ids=(pid,), clones={pid: {}})
        rows = self.by_id(self.rows(env))
        upd = rows["fleet-plugins:%s:update" % pid]
        self.assertEqual(upd["grade"], "UNKNOWN")
        self.assertIn("unreadable", upd["detail"])
        bak = rows["fleet-plugins:%s:backups" % pid]
        self.assertEqual(bak["grade"], "OPTIONAL")

    def test_state_row_absent_grades_optional(self):
        pid = "somacomarchy.conversation"
        env = self.box(
            [{"id": pid, "name": "Conversation",
              "version": "0.4.3",
              "repo": "https://example.invalid/c"}],
            plugins={pid: {"version": "0.4.3"}},
            shell_ids=(pid,), clones={pid: {}})
        rows = self.by_id(self.rows(env))
        row = rows["fleet-plugins:%s:state" % pid]
        self.assertEqual(row["grade"], "OPTIONAL")
        self.assertIn("no state dir yet", row["detail"])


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
        self.assertEqual(data["manifestItems"], 51)
        self.assertEqual(len(data["items"]), 80)
        grades = {i["id"]: i["grade"] for i in data["items"]}
        self.assertEqual(grades["frobnicator-cli"], "PASS")
        # Remove restores the count; reset restores the seed.
        rc, out = self.manifest("remove", "--id", "frobnicator-cli")
        self.assertEqual(rc, 0)
        rc, data = self.plugin_run()
        self.assertEqual(data["manifestItems"], 50)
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
            extra = [i for i in plugin["items"]
                     if plugin_only(i)]
            self.assertEqual(len(mine) - len(theirs),
                             len(extra))
            self.assertEqual(
                [(i["sectionTitle"], i["label"], i["grade"])
                 for i in plugin["items"]
                 if not plugin_only(i)],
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
        self.set_repo_version("0.3.1")
        self.assertEqual(self.check()["state"], "available")
        self.set_repo_version("0.3.0")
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
        self.set_repo_version("0.3.1")
        out = self.check(raw=self.raw_file("0.2.1"))
        self.assertEqual(out["state"], "available")
        self.assertTrue(out["plugin"]["updateAvailable"])
        self.assertEqual(out["plugin"]["latest"], "0.3.1")
        self.assertEqual(
            out["components"][0]["upstream"]["source"], "clone")
        reason = out["plugin"]["reason"]
        self.assertIn("0.2.1", reason)
        self.assertIn("0.3.1", reason)
        self.assertIn("never a veto", reason)

    def test_inflated_fetch_cannot_outgrade_clone(self):
        # The fetch cannot inflate the grade either: it
        # claims 9.9.9, the clone's 0.3.1 is what grades.
        self.set_repo_version("0.3.1")
        out = self.check(raw=self.raw_file("9.9.9"))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], "0.3.1")
        self.assertIn("9.9.9", out["plugin"]["reason"])

    def test_agreeing_fetch_leaves_reason_empty(self):
        self.set_repo_version("0.3.1")
        out = self.check()
        self.assertEqual(out["state"], "available")
        self.assertFalse(out["plugin"]["reason"])

    def test_clone_failure_grades_from_fetch_failure_stated(self):
        out = self.check(repo=os.path.join(self.tmp, "nope"),
                         raw=self.raw_file("0.3.1"))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], "0.3.1")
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
