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
  - fleet enablement rule (v0.2.5, superseded in v0.4.0):
    the fleet rows grade enablement by the shell's own
    record, the installed version from the plugin dir's
    manifest only (a stale version stamped in a shell.json
    entry never surfaces), and a shell.json that cannot
    answer grades UNKNOWN with the reason, never MISSING.
  - enablement truth (v0.4.0): the rule is now the one
    read in the shell's own source (PluginRegistry
    isEnabled/findEntryLocation + shell.qml's version:1
    gate), taken as a dual reading — the running shell's
    effective config over listShellConfig cross-checked
    against the gated user file. bar.layout entries grade
    (the 0.3.0 device mechanism: bar-widget plugins are
    enabled there, never in plugins[]); string entries in
    plugins[] are invisible to the shell and grade not
    enabled; a file failing the version gate abstains; a
    conflict between the readings grades UNKNOWN and
    carries no heal offer. The fake-box fixture's
    shell.json is written in the shell's real shape and
    its omarchy-shell stub serves it as the effective
    config.
  - aliases block (v0.4.0): the block is graded by the
    installer's own prefix rule (cli-install's begin/end
    markers), not by a stamp substring: the regression
    runs the REAL cli-install into a fake HOME twice (the
    second run prints "unchanged ~/.bashrc", the founder's
    device observation) and the block it wrote grades
    PASS; both stamp generations read as the same block;
    a begin marker without an end marker is the
    installer's error state (UNKNOWN).
  - healing (v0.4.0): a stale container (enabled via
    bar.layout, behind the index) carries a heal offer
    naming its own container-update verb, heals to
    current, and re-grades in the saved run with the heal
    receipted (heals list + remedies.jsonl); a verified
    not-enabled plugin enables through omarchy plugin
    enable and flips; a conflicted enablement grade
    produces NO heal offer and the heal verb refuses by
    name; heal-all attempts each offered row once, and
    a system row (the pinned Chrome) never gains
    a healAction — heal_plan returns None for every
    non-platform row shape by construction.
  - toolchain heal (v0.4.3): the ONE exception to the
    platform-only boundary, by founder order — rustup is
    user-scope (~/.cargo + ~/.rustup, no sudo), so the
    rust-toolchain row carries a computed heal
    (bin/preflight-rustup) keyed on the absent/partial
    state its own probe stamps; the probe states both
    versions on a pass (PATH, then the rustup home), a
    partial install grades absent with the reason, and
    the heal flips only on the re-probe's evidence. The
    item is fleet-wide machine readiness: its remedy and
    source name the dependents (forma engine build,
    geometry lane bridge, browser-host lane, CLI/engine
    builds). Parity with the skill checker is asserted
    modulo this row (the skill's probe is PATH-only).
  - terminal TUI (v0.4.3): preflight-run on an
    interactive TTY opens the TUI (navigable graded rows,
    the heal press routing to the same heal verb, re-check
    in place, the update/channel section); non-TTY output
    is byte-for-byte the pre-change contract.
  - install requirements (v0.4.4): a panel's internal
    installs are machine requirements — forma's engine
    and geometry bridge grade from forma's OWN probe
    (bin/forma-probe: present with version and pin
    stated, or MISSING absent / stale-pin; the
    file-derived grading of the engine row is
    superseded) and heal through forma's own install
    verbs on the operator's press, receipted like every
    heal and flipping only on the re-probe; a missing
    Rust toolchain blocks the heal with the block and
    the order stated on the row (healBlocked), never a
    silent chain. Parity with the skill checker is
    asserted modulo both forma rows (the skill has no
    probe to grade them from).
  - surface-critical heal gate (v0.4.5): a heal never
    acts on Preflight's own plugin or on the container
    hosting the panel — before the gate, heal_plan
    offered preflight-update itself for its own stale
    rows, and the verb's tree replacement + rescan
    closed the running panel mid-heal (founder box
    evidence, 2026-12-03 ~04:29 PT). Those rows carry
    healBlocked (self-reload / host-reload) naming the
    gate and the alternative route; heal-all, which
    snapshots only healAction rows, never attempts
    them; other plugins' update heals are unchanged.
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
  - pathing suite (v0.5.0, SOM-DOC-11144): the pathing
    generator item joins the seed as a plugin-only row set
    (V050_*); in the fixture its client leg grades
    CLIENT-ONLY by construction and the other seven legs
    UNKNOWN (their surfaces are absent), never failing the
    run. The suite's own grading — legs against fake
    surfaces, the probe-session exercise contract, the
    compare diff, the settle bounds, the boot standup —
    lives in tests/test_pathing.py.
"""

import datetime
import hashlib
import json
import os
import re
import select
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
BIN = os.path.join(TREE, "bin")
sys.path.insert(0, BIN)
import preflightlib as lib  # noqa: E402
import preflighttui  # noqa: E402

SKILL_CHECKER = os.path.expanduser(
    "~/workspace/custom-skills/omarchy-preflight/scripts/"
    "omarchy-preflight.py")
FLEET_FIXTURE = os.path.join(HERE, "fleet-fixture.json")

# The v0.1.1 toolchain entries (founder order 2026-12-02
# 21:35 PT): in the plugin seed, deliberately NOT in the skill
# checker, so parity is asserted modulo exactly these labels.
# v0.4.3 adds the Rust toolchain to the same modulo: the
# item IS in the skill checker, but the plugin's probe
# deliberately diverges — it also reads the rustup home,
# states both versions, and carries the user-scope heal —
# so its (section, label, grade) can legitimately differ
# from the skill's PATH-only reading (on this VM the skill
# grades it MISSING while a working toolchain sits in
# ~/.cargo/bin).
NEW_LABELS = {"node", "flock", "ffmpeg", "Blender",
              "Chrome for Testing (pinned 157.0.8103.78)",
              "cargo + rustc"}
NEW_IDS = {"node", "flock", "ffmpeg", "blender",
           "chrome-for-testing", "rust-toolchain"}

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

# The v0.4.4 forma requirement rows, same mechanism: the
# geometry bridge row is plugin-only (the skill checker
# carries no such row), and the engine row lives in both
# checkers but the plugin's probe deliberately diverges —
# it grades from forma's own probe (bin/forma-probe),
# where the skill grades from the install receipt file —
# so parity is asserted modulo both rows, the rust row's
# v0.4.3 treatment.
V044_LABELS = {"Forma engine install",
               "Forma geometry bridge (kernel lane)"}
V044_IDS = {"forma-install", "forma-geometry-bridge"}

# The v0.4.6 estate CLI kit rows, same mechanism: the gh
# presence row and the vercel row are plugin-only (the
# skill checker carries only the gh-auth state row and
# no vercel row at all), so parity is asserted modulo
# both — the v0.1.1 treatment. ffmpeg's promotion to
# required needs no set change: its label already sits
# in NEW_LABELS.
V046_LABELS = {"gh (GitHub CLI)", "vercel (Vercel CLI)"}
V046_IDS = {"gh", "vercel"}

# The v0.5.0 pathing rows (SOM-DOC-11144), same mechanism:
# the pathing generator item is plugin-only (the skill
# checker predates the suite), so parity is asserted
# modulo its eight leg rows. In the fixture the model-lane
# leg PASSes against the models listener and the client
# leg grades CLIENT-ONLY by construction; the other six
# legs grade UNKNOWN (their surfaces are not in the
# fixture), which never fails the run.
V050_LABELS = {
    "Tailnet legs (OS + Rex device)",
    "Rex server readiness (cross-box server side)",
    "Windows attach (OMEN-01 to OMEN-02)",
    "Portal doors (loopback, Serve, LAN)",
    "Model lane (serve + ask round trip)",
    "Through Rex to the model",
    "Standup + logging witness",
    "Panel summon path (via Rex terminal)",
}
V050_IDS = {
    "pathing:tailnet", "pathing:rex-server",
    "pathing:windows-attach", "pathing:doors",
    "pathing:model-lane", "pathing:rex-model",
    "pathing:witness", "pathing:summon",
}


def plugin_only(item):
    """A run row the skill checker does not emit: a named
    plugin-only seed row (v0.1.1 / v0.3.0) or a generated
    fleet aspect row (v0.3.0)."""
    return item["label"] in NEW_LABELS \
        or item["label"] in V030_LABELS \
        or item["label"] in V044_LABELS \
        or item["label"] in V046_LABELS \
        or item["label"] in V050_LABELS \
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
    the same process.

    It answers the way the services it stands in for answer:
    a request gets a minimal HTTP 200 response, never a
    silent close (v0.4.1). The pre-v0.4.1 answerer accepted
    and closed without sending a byte; that fixture was
    weaker than the Tessera serve's own probe contract
    (tessera-panel/bin/tessera-probe: GET /health must
    answer with a success status), and the serve row's
    grade against it depended on which side of the
    connect/close race a run landed — the parity flake.
    A peer that resets mid-exchange must not kill the
    thread either: an answerer dying silently mid-class
    leaves the port to the listen backlog and the grades
    to chance."""

    RESPONSE = (b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: application/json\r\n"
                b"Content-Length: 15\r\n"
                b"Connection: close\r\n\r\n"
                b'{"status":"ok"}')

    def __init__(self, port):
        super().__init__(daemon=True)
        self.port = port
        self.stopped = threading.Event()
        self.sock = socket.socket()
        self.sock.setsockopt(socket.SOL_SOCKET,
                             socket.SO_REUSEADDR, 1)
        self.sock = self._bind()

    def _bind(self):
        # A prior class's listener on the same port may
        # still be reaping: retry the bind over a short
        # window before falling back to not owning the
        # port, so this class's answerer is its own.
        deadline = time.time() + 2.5
        while True:
            try:
                self.sock.bind(("127.0.0.1", self.port))
                self.sock.listen(5)
                self.sock.settimeout(0.25)
                return self.sock
            except OSError:
                if time.time() >= deadline:
                    # Something already answers on this port
                    # (a prior class's listener not yet
                    # reaped): the checks only need an
                    # answerer, so proceed without owning it.
                    self.sock.close()
                    return None
                time.sleep(0.05)

    def run(self):
        if self.sock is None:
            return
        while not self.stopped.is_set():
            try:
                conn, _ = self.sock.accept()
            except socket.timeout:
                continue
            except ConnectionAbortedError:
                # A queued connection the peer abandoned
                # before accept: an everyday event when the
                # prober connects and closes at once, never
                # a reason to stop answering.
                continue
            except OSError:
                break
            try:
                conn.settimeout(1.0)
                try:
                    conn.recv(4096)
                except OSError:
                    pass
                conn.sendall(self.RESPONSE)
            except OSError:
                pass
            finally:
                conn.close()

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
         'if [ "$1 $2" = "shell ping" ]; then echo pong; fi\n'
         'if [ "$1 $2" = "shell listShellConfig" ]; then '
         'cat "$HOME/.config/omarchy/shell.json"; fi\nexit 0')
    stub("hyprctl", 'echo "hyprctl v0.45.0 (fixture)"; exit 0')
    stub("cargo", 'echo "cargo 1.88.0 (fixture)"; exit 0')
    stub("rustc", 'echo "rustc 1.88.0 (fixture)"; exit 0')
    stub("bun", 'echo "1.2.0"; exit 0')
    stub("grim", "exit 0")
    stub("slurp", "exit 0")
    stub("omasnap", "exit 0")
    stub("tesserax", 'echo "tesserax 0.4.20 (fixture build)"; exit 0')
    stub("nvidia-smi",
         'echo "NVIDIA GeForce RTX 3070 Laptop GPU (fixture)"; exit 0')
    stub("nvcc", 'echo "nvcc fixture release 12.8"; exit 0')
    stub("gh", 'if [ "$1" = "--version" ]; then '
         'echo "gh version 2.62.0 (fixture)"; else '
         'echo "Logged in to github.com (fixture)"; fi\nexit 0')
    stub("vercel",
         'echo "Vercel CLI 39.0.0 (fixture)"; exit 0')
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

    def mkplugin(pid, version, bins=(), registration=None,
                 kinds=("service", "panel")):
        d = os.path.join(home, ".config/omarchy/plugins", pid)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "manifest.json"), "w") as fh:
            fh.write('{"id": "%s", "version": "%s", "kinds": '
                     '[%s]}\n' % (pid, version, ", ".join(
                         '"%s"' % k for k in kinds)))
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
             kinds=("service", "bar-widget", "panel"),
             registration='{"surface": "tessera", '
                          '"displayName": "Tessera", '
                          '"container": {"content": '
                          '"Content.qml", "capabilities": '
                          '["detach"]}}')
    mkplugin("somacomarchy.removeyourdata", "0.5.0",
             bins=("ryd-update-check",),
             kinds=("service", "bar-widget", "panel"))
    mkplugin("somacomarchy.conversation", "0.1.0",
             bins=("conversation-update-check",),
             kinds=("service", "bar-widget", "panel"))
    mkplugin("somacomarchy.imbuuid-mem", "0.1.0",
             bins=("mem-update-check",))
    mkplugin("somacomarchy.forma", "0.2.0",
             bins=("forma-update-check",),
             registration='{"surface": "forma", '
                          '"displayName": "Forma"}')
    # v0.4.4: the forma requirement rows grade from the
    # panel's own probe, so the fixture forma tree carries
    # a forma-probe stub answering the standing the
    # fixture's state files describe: the engine installed
    # at its pin (matching install.json below) and the
    # geometry bridge installed at its pin.
    forma_probe = os.path.join(
        home, ".config/omarchy/plugins/somacomarchy.forma/"
        "bin/forma-probe")
    forma_answer = (
        '{"install": {"installed": true, "pin": '
        '"ead121e73d28bb0b7fd02a2b6e63fa5e076fb8", '
        '"pinTarget": '
        '"ead121e73d28bb0b7fd02a2b6e63fa5e076fb8", '
        '"pinCurrent": true, "version": "0.4.0", '
        '"builtAt": "2026-12-02T00:00:00Z", '
        '"binDir": "/fixture", '
        '"state": "installed", '
        '"since": "2026-12-02T00:00:00Z", "error": null}, '
        '"kernel": {"installed": true, "pin": '
        '"61c05b12790a534dbb3c7a8a94fd4f9d98ffac07", '
        '"pinTarget": '
        '"61c05b12790a534dbb3c7a8a94fd4f9d98ffac07", '
        '"pinCurrent": true, "crateVersion": "3.0.1", '
        '"builtAt": "2026-12-02T00:00:00Z", '
        '"state": "installed", '
        '"since": "2026-12-02T00:00:00Z", "error": null}}')
    with open(forma_probe, "w") as fh:
        fh.write("#!/bin/sh\nprintf '%s\\n' '" + forma_answer
                 + "'\n")
    os.chmod(forma_probe, 0o755)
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
    # shell.json in the shell's real shape (v0.4.0, read in
    # the shell's own source — PluginRegistry.qml +
    # shell.qml): the file carries "version": 1 (the gate
    # applyShellConfig applies before the file counts at
    # all); setEnabled records a bar-widget plugin in
    # bar.layout (tessera, removeyourdata, conversation —
    # the object AND the string entry forms barEntryId
    # accepts) and a plain panel/service plugin as an
    # OBJECT in plugins[]; string entries in plugins[] are
    # a shape the shell never writes and cannot see. The
    # pre-v0.2.5 fixture wrote ids as dict keys under
    # shell.panels and the v0.2.5–v0.3.0 fixture wrote
    # plugins[] strings — both fictions the suite proved
    # while the box graded running plugins MISSING. The
    # conversation bar entry carries a stale add-time
    # version on purpose: entry metadata is never the
    # version authority, the plugin dir's manifest is.
    # The omarchy-shell stub answers listShellConfig by
    # catting this file: the fixture's effective config IS
    # the file, so the dual reading agrees.
    with open(os.path.join(home, ".config/omarchy/shell.json"),
              "w") as fh:
        fh.write('{"version": 1, '
                 '"bar": {"id": "omarchy.bar", "layout": '
                 '{"right": ['
                 '{"id": "somacomarchy.tessera"}, '
                 '"somacomarchy.removeyourdata", '
                 '{"id": "somacomarchy.conversation", '
                 '"version": "0.0.9"}]}}, '
                 '"plugins": ['
                 '{"id": "somacomarchy.imbuuid-mem"}, '
                 '{"id": "somacomarchy.forma"}, '
                 '{"id": "somacomarchy.manager"}, '
                 '{"id": "somacomarchy.anime"}, '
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
        # The block in the CURRENT installer's generation
        # (cli-install / aliases.sh, SOM-DOC-11051) — the
        # v0.3.0 fixture wrote the retired 11035 generation,
        # whose stamp the old checker hard-coded, so the
        # fixture proved the checker's fiction while the
        # box's current block graded MISSING.
        fh.write("# fixture rc\nexport EDITOR=vim\n"
                 "# >>> somacomarchy aliases (SOM-DOC-11051) >>>\n"
                 "alias panel-chat='x'\n"
                 "# <<< somacomarchy aliases (SOM-DOC-11051) <<<\n")
    return home, bindir


class ModelsListener(Listener):
    """The tessera serve stand-in for the pathing suite
    (v0.5.0): the generic Listener's {"status":"ok"} answer
    satisfies the serve row's /health contract but is not a
    models payload, so the serve port's answerer speaks
    /v1/models — one model, the launched window. Its 200
    still satisfies /health, so the serve row is unmoved."""

    _BODY = json.dumps({
        "object": "list",
        "data": [{"id": "qwen3-0.6b", "max_model_len": 16384}],
    }).encode()
    RESPONSE = (b"HTTP/1.1 200 OK\r\n"
                b"Content-Type: application/json\r\n"
                b"Content-Length: "
                + str(len(_BODY)).encode()
                + b"\r\nConnection: close\r\n\r\n" + _BODY)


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
        cls.listeners = [Listener(8765), Listener(8791),
                         ModelsListener(18765)]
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


class TestTesseraServeProbe(unittest.TestCase):
    """v0.4.1 — the serve probe carries the serve's own
    contract (tessera-panel/bin/tessera-probe: the serve is
    up iff GET /health answers with a success status, the
    curl -sf reading). A bare connect no longer grades
    PASS: an accept-and-close listener is not a serving
    Tessera, and the pre-v0.4.1 probe's connect-only grade
    is what let the fixture's silent-close answerer set
    the two implementations' grades racing (the parity
    flake, recorded in BUILD.md)."""

    ITEM = {"id": "tessera-serve", "section": "serve",
            "label": "Tessera serve answering",
            "source": "tessera-serve port file (fixture)"}

    def free_port(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        return port

    def grade(self, port):
        home = tempfile.mkdtemp(prefix="preflight-serve-")
        self.addCleanup(shutil.rmtree, home, True)
        state = os.path.join(home, ".local", "state",
                             "omarchy", "tessera")
        os.makedirs(state)
        with open(os.path.join(state, "port"), "w") as fh:
            fh.write("%d\n" % port)
        old = dict(os.environ)
        os.environ["HOME"] = home
        os.environ.pop("XDG_STATE_HOME", None)
        try:
            rows = lib.probe_tessera_serve(dict(self.ITEM),
                                           lib.Ctx())
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(len(rows), 1)
        return rows[0]["grade"]

    def test_http_answer_passes(self):
        lst = Listener(self.free_port())
        lst.start()
        self.addCleanup(lst.stop)
        self.assertEqual(self.grade(lst.port), "PASS")

    def test_accept_and_close_is_missing(self):
        # The pre-v0.4.1 fixture answerer: accepts, sends
        # nothing, closes. tessera-probe reports such a
        # listener down (its /health curl gets no answer);
        # the serve probe must agree.
        class Closer(threading.Thread):
            def __init__(inner, port):
                super().__init__(daemon=True)
                inner.sock = socket.socket()
                inner.sock.setsockopt(
                    socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                inner.sock.bind(("127.0.0.1", port))
                inner.sock.listen(5)
                inner.sock.settimeout(0.25)
                inner.stopped = threading.Event()

            def run(inner):
                while not inner.stopped.is_set():
                    try:
                        conn, _ = inner.sock.accept()
                        conn.close()
                    except socket.timeout:
                        continue
                    except OSError:
                        break

            def stop(inner):
                inner.stopped.set()
                inner.sock.close()
                inner.join(timeout=2)

        closer = Closer(self.free_port())
        closer.start()
        self.addCleanup(closer.stop)
        port = closer.sock.getsockname()[1]
        self.assertEqual(self.grade(port), "MISSING")

    def test_http_error_is_missing(self):
        class ErrorListener(Listener):
            RESPONSE = (b"HTTP/1.1 500 Internal Server Error"
                        b"\r\nContent-Length: 0\r\n"
                        b"Connection: close\r\n\r\n")

        lst = ErrorListener(self.free_port())
        lst.start()
        self.addCleanup(lst.stop)
        self.assertEqual(self.grade(lst.port), "MISSING")

    def test_nothing_listening_is_missing(self):
        self.assertEqual(self.grade(self.free_port()),
                         "MISSING")


class TestManifestShape(unittest.TestCase):
    def test_seed_parses_and_validates(self):
        data = json.load(open(os.path.join(TREE, "checks.json")))
        self.assertEqual(lib.validate_manifest(data), [])
        self.assertEqual(len(data["sections"]), 11)
        self.assertEqual(len(data["items"]), 54)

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
    "forma-mcp", "state-root",
    "captures-folder", "ryd-dashboard", "forma-server",
    "cli-binaries", "gh",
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
# v0.4.0 changes three items' text only (shell-json and
# fleet-plugins source lines state the dual-reading
# enablement model; the aliases-block remedy/source name
# cli-install and its prefix rule) — no item added, no
# remedyAction touched — and the baseline is re-pinned
# here at the v0.4.0 bytes.
# v0.4.3 changes the rust-toolchain item only: its probe
# kind becomes the dedicated rust-toolchain probe, and its
# remedy/source name the fleet-wide dependents and the
# user-scope rustup heal; the manifest note's probe
# vocabulary gains the kind. No item added, no
# remedyAction touched — the baseline is re-pinned here
# at the v0.4.3 bytes.
# v0.4.4 changes the forma-install item (probe kind
# becomes forma-probe, gradeClass required, its declared
# remedyAction superseded by the computed heal — so it
# also leaves REMEDY_IDS — and remedy/source rewritten),
# adds the forma-geometry-bridge item, and extends the
# manifest note's probe vocabulary — the baseline is
# re-pinned here at the v0.4.4 bytes.
# v0.4.6 adds the gh presence item (with its terminal
# remedyAction — so it also joins REMEDY_IDS) and the
# vercel item (dedicated probe kind, no remedyAction —
# its install is the computed npm heal), promotes
# ffmpeg to required with its remedy rewritten, and
# extends the manifest note's probe vocabulary — the
# baseline is re-pinned here at the v0.4.6 bytes.
# v0.4.7 changes no item set and no remedyAction: the
# forma-mcp item's probe kind becomes forma-probe
# (surface engine, product forma-mcp — its standing
# is the engine install's, graded from forma's own
# probe), the forma rows' source texts state the
# install state machine the grading now reads, and
# the manifest note's forma-probe sentence grows the
# v0.4.7 clause — the baseline is re-pinned here at
# the v0.4.7 bytes.
# v0.5.0 adds the pathing section and its one generator
# item (probe kind pathing, no remedyAction — the legs
# carry their own remedies), and extends the manifest
# note's probe vocabulary — the baseline is re-pinned
# here at the v0.5.0 bytes.
SEED_V011_DIGEST = "f4037fd54590c18bc69f70f7f800cb9d20531d2e43ddf881c0db36be23ecf9df"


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
    def test_fixture_grades_clean_80(self):
        rc, data = self.plugin_run()
        self.assertEqual(rc, 0)
        self.assertEqual(len(data["items"]), 90)
        self.assertEqual(data["counts"], {
            "PASS": 68, "OPTIONAL": 8, "MANUAL": 6,
            "UNKNOWN": 7, "CLIENT-ONLY": 1})
        self.assertEqual(data["manifestSource"], "seed")
        grades = {i["id"]: i["grade"] for i in data["items"]}
        # v0.4.4: both forma requirement rows grade from
        # the fixture tree's forma-probe stub.
        self.assertEqual(grades["forma-install"], "PASS")
        self.assertEqual(grades["forma-geometry-bridge"],
                         "PASS")
        for nid in NEW_IDS:
            self.assertEqual(grades[nid], "PASS",
                             "new entry %s must PASS its stub"
                             % nid)
        # v0.4.6: the estate CLI kit rows PASS their
        # fixture stubs too (gh answers --version, the
        # vercel stub answers as the CLI).
        for nid in V046_IDS:
            self.assertEqual(grades[nid], "PASS",
                             "kit entry %s must PASS its stub"
                             % nid)
        for nid in V030_SEED_IDS:
            self.assertEqual(grades[nid], "PASS",
                             "tree item %s must PASS its "
                             "fixture records" % nid)
        # v0.5.0: the pathing rows against the fixture — the
        # client leg is CLIENT-ONLY by construction; the
        # other seven legs grade UNKNOWN (their surfaces are
        # absent from the fixture: no rex, no web, no mem,
        # no tailscale, and the fixture conversation plugin
        # carries no ask verb — the model lane reads the
        # models listener fine and still cannot complete) —
        # and UNKNOWN never fails the run (rc 0 above).
        self.assertEqual(grades["pathing:windows-attach"],
                         "CLIENT-ONLY")
        for lid in V050_IDS - {"pathing:windows-attach"}:
            self.assertEqual(grades[lid], "UNKNOWN",
                             "pathing leg %s" % lid)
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
                      or i["id"] in V030_SEED_IDS
                      or i["id"] in V044_IDS
                      or i["id"] in V046_IDS
                      or i["id"] in V050_IDS}
        self.assertEqual(seed_extra,
                         NEW_LABELS | V030_LABELS | V044_LABELS
                         | V046_LABELS | V050_LABELS)
        gen_extra = {i["id"] for i in extra
                     if GENERATED_ID.match(i["id"])}
        self.assertEqual(len(extra),
                         len(seed_extra) + len(gen_extra))
        kept = [(i["sectionTitle"], i["label"], i["grade"])
                for i in plugin["items"] if not plugin_only(i)]
        # The skill's copy of a plugin-only row drops too
        # (v0.4.3: the rust row lives in both checkers with
        # divergent probes — parity is modulo the row;
        # v0.4.4: the same for the forma engine row, whose
        # plugin probe reads bin/forma-probe where the
        # skill reads the receipt file; v0.4.6: the gh
        # presence and vercel rows are the plugin's alone).
        theirs = [t for t in theirs
                  if t[1] not in NEW_LABELS | V030_LABELS
                  | V044_LABELS | V046_LABELS]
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
    """v0.4.0 — enablement graded the way the shell itself
    decides it (PluginRegistry.isEnabled/findEntryLocation
    and shell.qml's applyShellConfig, read in the shell's
    own source), from a dual reading: the running shell's
    effective config over listShellConfig, cross-checked
    against the user shell.json under its version:1 gate.

    The regressions this class pins, in order:
    - v0.2.5 (device run 2026-12-02 23:39 PT): the pre-fix
      key-walk graded ten running plugins MISSING because
      the id never appears as a dict key in shell.json.
    - v0.4.0 (device run 2026-12-03 00:05 PT): the v0.2.5
      rule (plugins[] membership, string entries counted)
      graded tessera / removeyourdata / container MISSING
      while their panels ran — setEnabled records a
      bar-widget plugin's enablement in bar.layout, never
      in plugins[], and a string entry in plugins[] is
      invisible to the shell. The CLI, enabled the same
      evening through the same route but carrying no
      bar-widget kind, landed in plugins[] as an object
      and graded correctly — the datum that separates the
      two mechanisms."""

    PID = "somacomarchy.conversation"
    KINDS = ("service", "bar-widget", "panel")

    def box(self, shell_json_text, ipc_json_text=None,
            manifest_version="0.4.3", index_version="0.4.3"):
        root = tempfile.mkdtemp(prefix="preflight-fleet-")
        self.addCleanup(shutil.rmtree, root, True)
        home = os.path.join(root, "home")
        pdir = os.path.join(home, ".config", "omarchy",
                            "plugins", self.PID)
        os.makedirs(pdir)
        with open(os.path.join(pdir, "manifest.json"),
                  "w") as fh:
            json.dump({"id": self.PID,
                       "version": manifest_version,
                       "kinds": list(self.KINDS)}, fh)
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
        env = {"HOME": home,
               "XDG_CONFIG_HOME": os.path.join(home, ".config"),
               "XDG_STATE_HOME": os.path.join(home, ".local",
                                              "state"),
               "MANAGER_STATE_DIR": mgr}
        if ipc_json_text is not None:
            bindir = os.path.join(root, "bin")
            os.makedirs(bindir)
            ipc_path = os.path.join(root, "ipc.json")
            with open(ipc_path, "w") as fh:
                fh.write(ipc_json_text)
            stub = os.path.join(bindir, "omarchy-shell")
            with open(stub, "w") as fh:
                fh.write('#!/bin/sh\nif [ "$1 $2" = "shell '
                         'listShellConfig" ]; then cat "%s"; '
                         'exit 0; fi\nexit 1\n' % ipc_path)
            os.chmod(stub, 0o755)
            env["PATH"] = bindir + ":" + os.environ.get(
                "PATH", "/usr/bin:/bin")
        return env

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

    def test_enabled_object_entry_in_plugins(self):
        # Enabled in fact (an object entry in plugins[]),
        # absent as a dict key anywhere in shell.json. The
        # entry object also carries a stale add-time version:
        # it must not surface as the installed version.
        row = self.grade(self.box(
            '{"version": 1, "plugins": [{"id": "%s", '
            '"version": "0.0.9"}], "disabledPlugins": []}'
            % self.PID))
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("installed 0.4.3, enabled", row["detail"])
        self.assertNotIn("0.0.9", row["detail"])
        self.assertEqual(row["state"], "enabled-current")

    def test_enabled_in_bar_layout_object_entry(self):
        # THE 0.3.0 device mechanism: conversation carries
        # the bar-widget kind, so setEnabled recorded its
        # enablement in bar.layout and plugins[] is empty.
        # The panel runs; the row must grade PASS.
        row = self.grade(self.box(
            '{"version": 1, "bar": {"layout": {"right": '
            '[{"id": "%s"}]}}, "plugins": [], '
            '"disabledPlugins": []}' % self.PID))
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("enabled", row["detail"])

    def test_enabled_in_bar_layout_string_entry(self):
        # barEntryId accepts a bare string entry in
        # bar.layout (it falls back to the entry itself) —
        # the one place a string entry counts.
        row = self.grade(self.box(
            '{"version": 1, "bar": {"layout": {"right": '
            '["%s"]}}, "plugins": [], "disabledPlugins": []}'
            % self.PID))
        self.assertEqual(row["grade"], "PASS")

    def test_string_entry_in_plugins_is_invisible(self):
        # The correction at equal prominence: the v0.2.5
        # suite asserted this shape PASS ("test_enabled_
        # string_entry"). The shell cannot see a string
        # entry in plugins[] — findEntryLocation reads
        # entry.id, which a string does not carry — so the
        # honest grade is MISSING (not enabled), and the
        # heal the row carries is the shell's enable route.
        row = self.grade(self.box(
            '{"version": 1, "plugins": ["%s"], '
            '"disabledPlugins": []}' % self.PID))
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("not enabled", row["detail"])
        self.assertEqual(row["state"], "not-enabled")

    def test_file_without_version_gate_abstains(self):
        # A shell.json with no "version": 1 is a file the
        # shell itself discards (applyShellConfig falls
        # back to the bundled defaults): it cannot answer,
        # however suggestive its plugins[] looks.
        row = self.grade(self.box(
            '{"plugins": [{"id": "%s"}], '
            '"disabledPlugins": []}' % self.PID))
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn('"version": 1', row["detail"])
        self.assertEqual(row["state"], "enablement-unknown")

    def test_ipc_reading_grades_when_file_abstains(self):
        row = self.grade(self.box(
            '{"plugins": [{"id": "%s"}]}' % self.PID,
            ipc_json_text='{"plugins": [{"id": "%s"}], '
                          '"disabledPlugins": []}' % self.PID))
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("listShellConfig", row["detail"])

    def test_conflicting_readings_grade_unknown_no_heal(self):
        # The file says not enabled; the running shell's
        # effective config says enabled (bar.layout). The
        # row grades UNKNOWN with both readings named, its
        # state is "conflicted", and heal_plan offers
        # nothing: a heal never acts on a conflicted grade.
        row = self.grade(self.box(
            '{"version": 1, "plugins": [], '
            '"disabledPlugins": []}',
            ipc_json_text='{"bar": {"layout": {"right": '
                          '[{"id": "%s"}]}}, "plugins": [], '
                          '"disabledPlugins": []}' % self.PID))
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("conflict", row["detail"])
        self.assertIn("the running shell", row["detail"])
        self.assertEqual(row["state"], "conflicted")
        self.assertIsNone(lib.heal_plan(row))

    def test_shell_json_absent_grades_unknown(self):
        row = self.grade(self.box(None))
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("neither source could answer",
                      row["detail"])

    def test_shell_json_without_plugins_list_grades_unknown(self):
        # The fictional shape the pre-v0.2.5 fixture (and
        # probe) trusted: ids as dict keys, under a valid
        # version gate. It cannot answer under the shell's
        # rule, so UNKNOWN with the reason — never MISSING
        # on a guessed source.
        row = self.grade(self.box(
            '{"version": 1, "shell": {"panels": {"%s": {}}}}'
            % self.PID))
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("no plugins list", row["detail"])

    def test_genuinely_disabled_absent_from_plugins(self):
        row = self.grade(self.box(
            '{"version": 1, "plugins": [{"id": '
            '"somacomarchy.tessera"}], "disabledPlugins": []}'))
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("not enabled", row["detail"])

    def test_genuinely_disabled_in_disabled_plugins(self):
        row = self.grade(self.box(
            '{"version": 1, "plugins": [{"id": "%s"}], '
            '"disabledPlugins": ["%s"]}'
            % (self.PID, self.PID)))
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("not enabled", row["detail"])

    def test_disabled_veto_from_ipc(self):
        row = self.grade(self.box(
            None,
            ipc_json_text='{"plugins": [{"id": "%s"}], '
                          '"disabledPlugins": ["%s"]}'
                          % (self.PID, self.PID)))
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("not enabled", row["detail"])

    def test_stale_shell_version_manifest_wins(self):
        # shell.json's entry claims 0.1.0 (stamped at first
        # install); the manifest reads 0.4.3 and the index
        # 0.4.2. The drift line must speak in manifest and
        # index versions only.
        row = self.grade(self.box(
            '{"version": 1, "plugins": [{"id": "%s", '
            '"version": "0.1.0"}]}' % self.PID,
            index_version="0.4.2"))
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("installed 0.4.3", row["detail"])
        self.assertIn("index claims 0.4.2", row["detail"])
        self.assertNotIn("installed 0.1.0", row["detail"])
        self.assertIn("manager's fetched index", row["source"])
        self.assertEqual(row["state"], "enabled-drift")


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
            # The shell's real shape (v0.4.0): the version
            # gate plus OBJECT entries — a string entry in
            # plugins[] is invisible to the shell.
            json.dump({"version": 1,
                       "plugins": [{"id": s}
                                   for s in shell_ids],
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
        self.assertEqual(data["manifestItems"], 55)
        self.assertEqual(len(data["items"]), 91)
        grades = {i["id"]: i["grade"] for i in data["items"]}
        self.assertEqual(grades["frobnicator-cli"], "PASS")
        # Remove restores the count; reset restores the seed.
        rc, out = self.manifest("remove", "--id", "frobnicator-cli")
        self.assertEqual(rc, 0)
        rc, data = self.plugin_run()
        self.assertEqual(data["manifestItems"], 54)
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
            # The skill's copy of a plugin-only row drops
            # too (v0.4.3: the rust row lives in both
            # checkers with divergent probes — the skill is
            # PATH-only, the plugin also reads the rustup
            # home — so parity is modulo the row; v0.4.4:
            # the forma requirement rows join the modulo —
            # the plugin grades them from bin/forma-probe,
            # the skill from the receipt file, and the
            # geometry row is the plugin's alone; v0.4.6:
            # the gh presence and vercel rows join the
            # modulo — the skill carries neither).
            theirs = [t for t in theirs
                      if t[1] not in NEW_LABELS | V030_LABELS
                      | V044_LABELS | V046_LABELS]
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
        # The version fixtures are RELATIVE to the tree's
        # installed version, read from its manifest: the
        # v0.3.1 bump (2f1e427) broke the previously
        # hardcoded 0.3.x expectations on HEAD bytes —
        # repo "0.3.1" graded current, not available —
        # because the literals assumed installed == 0.3.0.
        # Relative fixtures cannot rot that way at the
        # next bump.
        self.installed = json.load(open(os.path.join(
            TREE, "manifest.json")))["version"]
        parts = self.installed.split(".")
        self.newer = ".".join(
            parts[:2] + [str(int(parts[2]) + 1)])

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
        self.set_repo_version(self.newer)
        self.assertEqual(self.check()["state"], "available")
        self.set_repo_version(self.installed)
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
        self.set_repo_version(self.newer)
        out = self.check(raw=self.raw_file(self.installed))
        self.assertEqual(out["state"], "available")
        self.assertTrue(out["plugin"]["updateAvailable"])
        self.assertEqual(out["plugin"]["latest"], self.newer)
        self.assertEqual(
            out["components"][0]["upstream"]["source"], "clone")
        reason = out["plugin"]["reason"]
        self.assertIn(self.installed, reason)
        self.assertIn(self.newer, reason)
        self.assertIn("never a veto", reason)

    def test_inflated_fetch_cannot_outgrade_clone(self):
        # The fetch cannot inflate the grade either: it
        # claims 9.9.9, the clone's newer build is what
        # grades.
        self.set_repo_version(self.newer)
        out = self.check(raw=self.raw_file("9.9.9"))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], self.newer)
        self.assertIn("9.9.9", out["plugin"]["reason"])

    def test_agreeing_fetch_leaves_reason_empty(self):
        self.set_repo_version(self.newer)
        out = self.check()
        self.assertEqual(out["state"], "available")
        self.assertFalse(out["plugin"]["reason"])

    def test_clone_failure_grades_from_fetch_failure_stated(self):
        out = self.check(repo=os.path.join(self.tmp, "nope"),
                         raw=self.raw_file(self.newer))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], self.newer)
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


class TestHeal(unittest.TestCase):
    """v0.4.0 — healing, against fake boxes whose stub verbs
    change the box the way the real fleet verbs do (an
    update verb rewrites the installed manifest; the enable
    route records the plugin the way setEnabled does; the
    install stub places the command and writes the block).
    The heal is proven by the re-grade, not by the stub's
    say-so: every case asserts the saved run's row, the
    heals list, and the state log after the act."""

    PID_C = "somacomarchy.container"
    PID_F = "somacomarchy.forma"

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-heal-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        self.bindir = os.path.join(self.tmp, "bin")
        self.plugins = os.path.join(self.home, ".config",
                                    "omarchy", "plugins")
        self.state = os.path.join(self.tmp, "pfstate")
        self.mgr = os.path.join(self.tmp, "manager")
        for d in (self.bindir, self.plugins, self.state,
                  os.path.join(self.mgr, "repo"),
                  os.path.join(self.home, ".local", "bin"),
                  os.path.join(self.home, ".local", "state",
                               "omarchy")):
            os.makedirs(d, exist_ok=True)
        self.env = base_env({
            "HOME": self.home,
            "PATH": self.bindir + ":/usr/bin:/bin",
            "PREFLIGHT_STATE_DIR": self.state,
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
            "MANAGER_STATE_DIR": self.mgr,
            "SOMACOMARCHY_BIN_DIR": os.path.join(
                self.home, ".local", "bin"),
        })
        self.write_stub("omarchy-shell",
                        'if [ "$1 $2" = "shell ping" ]; then '
                        'echo pong; fi\n'
                        'if [ "$1 $2" = "shell '
                        'listShellConfig" ]; then cat '
                        '"$HOME/.config/omarchy/shell.json"; '
                        'fi\nexit 0')

    def write_stub(self, name, body, bindir=None):
        path = os.path.join(bindir or self.bindir, name)
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\n%s\n" % body)
        os.chmod(path, 0o755)
        return path

    def write_py_stub(self, path, body):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write("#!/usr/bin/env python3\n%s\n" % body)
        os.chmod(path, 0o755)
        return path

    def write_index(self, entries):
        with open(os.path.join(self.mgr, "repo", "fleet.json"),
                  "w") as fh:
            json.dump(entries, fh)

    def write_shell_json(self, data):
        with open(os.path.join(self.home, ".config", "omarchy",
                               "shell.json"), "w") as fh:
            json.dump(data, fh)

    def install_plugin(self, pid, version, kinds, bins=None):
        d = os.path.join(self.plugins, pid)
        os.makedirs(os.path.join(d, "bin"), exist_ok=True)
        with open(os.path.join(d, "manifest.json"), "w") as fh:
            json.dump({"id": pid, "version": version,
                       "kinds": list(kinds)}, fh)
        for name, body in (bins or {}).items():
            self.write_py_stub(os.path.join(d, "bin", name),
                               body)
        return d

    def run_preflight(self):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-run"), "--json",
             "--all"], self.env)
        return json.loads(out)

    def heal(self, *args):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-heal"), *args],
            self.env)
        return rc, json.loads(out)

    def last_run(self):
        return json.load(open(os.path.join(
            self.state, "last-run.json")))

    def row(self, run, rid):
        return next(r for r in run["items"] if r["id"] == rid)

    def container_box(self):
        """The founder's named case: the container installed
        at 0.1.0, enabled through bar.layout (it carries the
        bar-widget kind), the index at 0.2.0, and its own
        container-update verb in its tree."""
        self.write_index([
            {"id": self.PID_C, "name": "Container",
             "version": "0.2.0",
             "repo": "https://example.invalid/container",
             "install": "omarchy plugin add "
                        "https://example.invalid/container "
                        "--enable"},
            {"id": self.PID_F, "name": "Forma",
             "version": "0.3.0",
             "repo": "https://example.invalid/forma",
             "install": "omarchy plugin add "
                        "https://example.invalid/forma "
                        "--enable"}])
        self.install_plugin(
            self.PID_C, "0.1.0",
            ("service", "bar-widget", "panel"),
            bins={
                "container-update":
                    "import json, os\n"
                    "p = os.path.join(os.path.dirname("
                    "os.path.dirname(os.path.abspath("
                    "__file__))), \"manifest.json\")\n"
                    "m = json.load(open(p))\n"
                    "m[\"version\"] = \"0.2.0\"\n"
                    "json.dump(m, open(p, \"w\"))",
                "container-update-check": "pass"})
        self.install_plugin(self.PID_F, "0.3.0",
                            ("service", "panel"))
        self.write_shell_json({
            "version": 1,
            "bar": {"layout": {"right": [{"id": self.PID_C}]}},
            "plugins": [{"id": self.PID_F}],
            "disabledPlugins": []})

    def test_stale_container_is_gated_not_healed(self):
        # v0.4.5: this fixture is the founder's named case
        # — and on the box the panel is hosted IN this
        # container, so its update (tree replacement +
        # rescan + re-enable) closes the pressing surface
        # mid-heal. The row now grades exactly as before
        # but carries the host-reload gate instead of an
        # offer, and the heal verb refuses it by name;
        # the container updates from its own surface or
        # the CLI. (Before the gate this test asserted
        # the heal-to-current — the behavior the founder's
        # 2026-12-03 "i click heal and it closes" report
        # retired.)
        self.container_box()
        data = self.run_preflight()
        row = self.row(data, "fleet-plugins:%s" % self.PID_C)
        # Enabled (bar.layout) but stale: PASS-with-drift,
        # state enabled-drift — the grading is unchanged.
        self.assertEqual(row["grade"], "PASS")
        self.assertEqual(row["state"], "enabled-drift")
        self.assertIn("0.1.0", row["detail"])
        self.assertNotIn("healAction", row)
        self.assertEqual(row["healBlocked"]["blockedBy"],
                         "host-reload")
        self.assertIn("hosts this panel",
                      row["healBlocked"]["reason"])
        rc, out = self.heal("fleet-plugins:%s" % self.PID_C)
        self.assertEqual(rc, 2, out)
        self.assertEqual(out["refusal"], "not-healable")
        self.assertIn("hosts this panel", out["error"])
        # No act ran: the installed container is still at
        # 0.1.0 and no heal was recorded anywhere.
        manifest = json.load(open(os.path.join(
            self.plugins, self.PID_C, "manifest.json")))
        self.assertEqual(manifest["version"], "0.1.0")
        saved = self.last_run()
        self.assertEqual(saved.get("heals", []), [])
        self.assertFalse(os.path.exists(os.path.join(
            self.state, "remedies.jsonl")))

    def test_not_enabled_plugin_enables_and_flips(self):
        self.write_index([
            {"id": self.PID_F, "name": "Forma",
             "version": "0.3.0",
             "repo": "https://example.invalid/forma",
             "install": "omarchy plugin add "
                        "https://example.invalid/forma "
                        "--enable"}])
        self.install_plugin(self.PID_F, "0.3.0",
                            ("service", "panel"))
        self.write_shell_json({"version": 1, "plugins": [],
                               "disabledPlugins": []})
        # The shell's enable route, stubbed the way the real
        # one behaves: the id lands in plugins[] as an object
        # (forma carries no bar-widget kind).
        self.write_py_stub(
            os.path.join(self.bindir, "omarchy"),
            "import json, os, sys\n"
            "if sys.argv[1:3] == [\"plugin\", \"enable\"]:\n"
            "    p = os.path.join(os.path.expanduser(\"~\"), "
            "\".config\", \"omarchy\", \"shell.json\")\n"
            "    data = json.load(open(p))\n"
            "    data.setdefault(\"plugins\", []).append("
            "{\"id\": sys.argv[3]})\n"
            "    json.dump(data, open(p, \"w\"))")
        data = self.run_preflight()
        row = self.row(data, "fleet-plugins:%s" % self.PID_F)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "not-enabled")
        self.assertEqual(row["healAction"]["verb"],
                         ["omarchy", "plugin", "enable",
                          self.PID_F])
        rc, out = self.heal("fleet-plugins:%s" % self.PID_F)
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["before"], "MISSING")
        self.assertEqual(out["after"], "PASS")
        self.assertTrue(out["healed"])
        saved = self.row(self.last_run(),
                         "fleet-plugins:%s" % self.PID_F)
        self.assertEqual(saved["grade"], "PASS")
        self.assertIn("healed", saved)

    def test_conflicted_enablement_no_heal_offer(self):
        pid = "somacomarchy.conversation"
        self.write_index([
            {"id": pid, "name": "Conversation",
             "version": "0.4.3",
             "repo": "https://example.invalid/conversation",
             "install": "omarchy plugin add "
                        "https://example.invalid/c --enable"}])
        self.install_plugin(pid, "0.4.3",
                            ("service", "bar-widget", "panel"))
        # File: not enabled. Running shell (the stub serves
        # its own config): enabled via bar.layout.
        self.write_shell_json({"version": 1, "plugins": [],
                               "disabledPlugins": []})
        ipc = os.path.join(self.tmp, "ipc.json")
        with open(ipc, "w") as fh:
            json.dump({"bar": {"layout": {"right":
                                          [{"id": pid}]}},
                       "plugins": [], "disabledPlugins": []},
                      fh)
        self.write_stub("omarchy-shell",
                        'if [ "$1 $2" = "shell ping" ]; then '
                        'echo pong; fi\n'
                        'if [ "$1 $2" = "shell '
                        'listShellConfig" ]; then cat "%s"; '
                        'fi\nexit 0' % ipc)
        data = self.run_preflight()
        row = self.row(data, "fleet-plugins:%s" % pid)
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertEqual(row["state"], "conflicted")
        self.assertNotIn("healAction", row)
        rc, out = self.heal("fleet-plugins:%s" % pid)
        self.assertEqual(rc, 2)
        self.assertEqual(out["refusal"], "not-healable")
        self.assertIn("conflict", out["error"])

    def test_heal_all_platform_only_one_attempt_each(self):
        self.container_box()
        # The v0.4.3 exception rides along: this box has no
        # Rust toolchain, so the rust-toolchain row carries
        # its computed heal too — with the installer stubbed
        # to land a fake toolchain in the rustup home.
        self.env["PREFLIGHT_RUSTUP_INSTALLER"] = \
            self.write_stub(
                "rustup-stub.sh",
                'mkdir -p "$HOME/.cargo/bin"\n'
                'cat > "$HOME/.cargo/bin/cargo" <<\'EOS\'\n'
                '#!/bin/sh\n'
                'echo "cargo 1.88.0 (fixture)"\n'
                'EOS\n'
                'cat > "$HOME/.cargo/bin/rustc" <<\'EOS\'\n'
                '#!/bin/sh\n'
                'echo "rustc 1.88.0 (fixture)"\n'
                'EOS\n'
                'chmod +x "$HOME/.cargo/bin/cargo" '
                '"$HOME/.cargo/bin/rustc"')
        # The CLI tree with a faithful-enough installer: it
        # places the command + TUI and writes the block.
        cli = self.install_plugin(
            "somacomarchy.cli", "0.2.0", ("service", "panel"))
        self.write_stub("somacomarchy",
                        'echo "somacomarchy 0.2.0"',
                        bindir=os.path.join(cli, "bin"))
        self.write_stub("somacomarchy-tui", "exit 0",
                        bindir=os.path.join(cli, "bin"))
        self.write_py_stub(
            os.path.join(cli, "bin", "cli-install"),
            "import os, shutil\n"
            "tree = os.path.dirname(os.path.dirname("
            "os.path.abspath(__file__)))\n"
            "bindir = os.environ[\"SOMACOMARCHY_BIN_DIR\"]\n"
            "os.makedirs(bindir, exist_ok=True)\n"
            "for name in (\"somacomarchy\", "
            "\"somacomarchy-tui\"):\n"
            "    dst = os.path.join(bindir, name)\n"
            "    shutil.copy2(os.path.join(tree, \"bin\", "
            "name), dst)\n"
            "    os.chmod(dst, 0o755)\n"
            "with open(os.path.join(os.path.expanduser("
            "\"~\"), \".bashrc\"), \"a\") as fh:\n"
            "    fh.write(\"# >>> somacomarchy aliases "
            "(SOM-DOC-11051) >>>\\n\"\n"
            "             \"alias panel-chat='x'\\n\"\n"
            "             \"# <<< somacomarchy aliases "
            "(SOM-DOC-11051) <<<\\n\")")
        with open(os.path.join(self.home, ".bashrc"),
                  "w") as fh:
            fh.write("# rc\nexport EDITOR=vim\n")
        data = self.run_preflight()
        by_id = {r["id"]: r for r in data["items"]}
        # The boundary witnesses: system rows carry no heal
        # offer even when they miss or carry a remedyAction —
        # chrome-for-testing is the standing witness. The
        # rust-toolchain row is the v0.4.3 exception: absent
        # on this box, it carries the rustup heal.
        self.assertNotIn("healAction",
                         by_id["chrome-for-testing"])
        self.assertEqual(
            by_id["rust-toolchain"]["state"], "absent")
        self.assertEqual(
            by_id["rust-toolchain"]["healAction"]["verb"],
            [os.path.join(BIN, "preflight-rustup")])
        offered = {rid for rid, r in by_id.items()
                   if r.get("healAction")}
        # v0.4.5: the container row is NOT offered — the
        # host-reload gate (the panel is hosted in the
        # container; its update would close the pressing
        # surface) — it carries healBlocked instead, and
        # heal-all never attempts it.
        self.assertEqual(offered, {
            "aliases-block:.bashrc", "cli-binaries",
            "rust-toolchain"})
        self.assertEqual(
            by_id["fleet-plugins:%s" % self.PID_C]
            ["healBlocked"]["blockedBy"], "host-reload")
        rc, out = self.heal("--all-platform")
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["attempted"], 3)
        # Two rows act and heal. The third (cli-binaries)
        # is fixed as a side effect of the aliases heal —
        # both rows share the one installer — so its own
        # attempt meets a fresh PASS and records
        # skipped-satisfied: one attempt, never re-acted on.
        self.assertEqual(set(out["healed"]), {
            "aliases-block:.bashrc", "rust-toolchain"})
        skipped = {r["id"] for r in out["results"]
                   if r.get("skipped")}
        self.assertEqual(skipped, {"cli-binaries"})
        cli_result = next(r for r in out["results"]
                          if r["id"] == "cli-binaries")
        self.assertEqual(cli_result["before"], "PASS")
        saved = self.last_run()
        self.assertEqual(len(saved["heals"]), 2)
        healed_rows = {r["id"]: r for r in saved["items"]}
        # The gated container row was never attempted: it
        # still names the installed 0.1.0 and keeps its
        # gate in the saved run.
        self.assertIn("0.1.0", healed_rows[
            "fleet-plugins:%s" % self.PID_C]["detail"])
        self.assertEqual(healed_rows[
            "fleet-plugins:%s" % self.PID_C]
            ["healBlocked"]["blockedBy"], "host-reload")
        self.assertEqual(healed_rows["aliases-block:.bashrc"]
                         ["grade"], "PASS")
        # The skipped row's fresh grade is patched into the
        # saved run by its attempt (no heals entry — no act
        # ran for it), so the saved run converges to the
        # probed truth and offers it nothing further.
        self.assertEqual(healed_rows["cli-binaries"]
                         ["grade"], "PASS")
        self.assertNotIn("healAction",
                         healed_rows["cli-binaries"])
        # Nothing left to heal: a second heal-all attempts
        # zero rows — one attempt per row per run, and a
        # healed row carries no further offer.
        rc, out = self.heal("--all-platform")
        self.assertEqual(rc, 0, out)
        self.assertEqual(out["attempted"], 0)

    def test_system_rows_never_gain_a_heal(self):
        # The boundary is structural: heal_plan matches
        # platform row shapes only, so no system/toolchain
        # row — with or without a remedyAction, in any
        # state — can acquire an offer. The rust-toolchain
        # row below carries NO probe-stamped state, so even
        # the v0.4.3 exception does not reach it: the
        # exception keys on the state its own probe stamps
        # (absent/partial), never on the id alone — see
        # TestRustToolchain for the positive case.
        for row in (
                {"id": "rust-toolchain", "grade": "MISSING"},
                {"id": "cargo", "grade": "MISSING",
                 "state": "absent"},
                {"id": "git", "grade": "MISSING",
                 "remedyAction": {"verb": ["/bin/true"],
                                  "label": "x",
                                  "risk": "sensitive"}},
                {"id": "chrome-for-testing",
                 "grade": "OPTIONAL"},
                {"id": "fleet-plugins:somacomarchy.x",
                 "pid": "somacomarchy.x", "grade": "UNKNOWN",
                 "state": "conflicted"},
                {"id": "fleet-plugins:somacomarchy.x",
                 "pid": "somacomarchy.x", "grade": "MISSING",
                 "state": "manifest-broken"}):
            self.assertIsNone(lib.heal_plan(row), row["id"])

    def test_panel_wires_heal(self):
        qml = open(os.path.join(TREE, "Panel.qml")).read()
        self.assertIn("bin/preflight-heal", qml)
        self.assertIn("healAction", qml)
        self.assertIn("Heal all platform items", qml)
        self.assertIn("runHeal", qml)
        self.assertIn("never auto-healed", qml)


class TestRustToolchain(unittest.TestCase):
    """v0.4.3 — the toolchain check + heal. The probe
    grades PATH first, then the rustup home, and states
    both versions on a pass; a partial install grades
    absent with the reason. The heal runs the stubbed
    installer through the real heal verb: the flip is
    proven by the re-grade (the fake cargo answering
    --version from ~/.cargo/bin), never by the stub's
    say-so, and the heal receipts land in the run's heals
    list and remedies.jsonl like every heal."""

    ITEM = {"id": "rust-toolchain", "section": "toolchains",
            "label": "cargo + rustc",
            "gradeClass": "required",
            "probe": {"kind": "rust-toolchain"},
            "remedy": "install rustup",
            "source": "fixture"}

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-rust-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        self.bindir = os.path.join(self.tmp, "bin")
        self.state = os.path.join(self.tmp, "pfstate")
        self.plugins = os.path.join(self.tmp, "plugins")
        for d in (self.home, self.bindir, self.state,
                  self.plugins):
            os.makedirs(d, exist_ok=True)
        self.env = base_env({
            "HOME": self.home,
            "PATH": self.bindir + ":/usr/bin:/bin",
            "PREFLIGHT_STATE_DIR": self.state,
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
        })

    # -- fixture helpers ------------------------------------

    def stub_bin(self, name, version_line, where=None):
        path = os.path.join(where or self.bindir, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\necho \"%s\"\n" % version_line)
        os.chmod(path, 0o755)
        return path

    def stub_installer(self, body):
        path = os.path.join(self.bindir, "rustup-stub.sh")
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\n%s\n" % body)
        os.chmod(path, 0o755)
        return path

    def good_installer(self):
        return self.stub_installer(
            'mkdir -p "$HOME/.cargo/bin"\n'
            'cat > "$HOME/.cargo/bin/cargo" <<\'EOS\'\n'
            '#!/bin/sh\n'
            'echo "cargo 1.88.0 (fixture)"\n'
            'EOS\n'
            'cat > "$HOME/.cargo/bin/rustc" <<\'EOS\'\n'
            '#!/bin/sh\n'
            'echo "rustc 1.88.0 (fixture)"\n'
            'EOS\n'
            'chmod +x "$HOME/.cargo/bin/cargo" '
            '"$HOME/.cargo/bin/rustc"')

    def probe(self):
        old = dict(os.environ)
        os.environ.update({
            "HOME": self.home,
            "PATH": self.env["PATH"],
        })
        os.environ.pop("CARGO_HOME", None)
        try:
            return lib.probe_rust_toolchain(self.ITEM,
                                            lib.Ctx())[0]
        finally:
            os.environ.clear()
            os.environ.update(old)

    def run_items(self):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-run"), "--json",
             "--items", "rust-toolchain"], self.env)
        return json.loads(out)

    def heal(self):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-heal"),
             "rust-toolchain"], self.env)
        return rc, json.loads(out)

    # -- the probe ------------------------------------------

    def test_absent_grades_missing_and_offers_heal(self):
        row = self.probe()
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "absent")
        self.assertIn("cargo ABSENT", row["detail"])
        self.assertIn("rustc ABSENT", row["detail"])
        plan = lib.heal_plan(row)
        self.assertIsNotNone(plan)
        self.assertEqual(plan["verb"],
                         [os.path.join(BIN, "preflight-rustup")])
        self.assertEqual(plan["risk"], "sensitive")

    def test_partial_install_grades_absent_with_reason(self):
        self.stub_bin("cargo", "cargo 1.88.0 (fixture)")
        row = self.probe()
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "partial")
        self.assertIn("cargo present (cargo 1.88.0",
                      row["detail"])
        self.assertIn("rustc ABSENT", row["detail"])
        self.assertIsNotNone(lib.heal_plan(row))

    def test_silent_binary_is_partial_not_present(self):
        # A cargo that exits 0 but answers nothing is not
        # a working toolchain.
        path = os.path.join(self.bindir, "cargo")
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\nexit 0\n")
        os.chmod(path, 0o755)
        self.stub_bin("rustc", "rustc 1.88.0 (fixture)")
        row = self.probe()
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "partial")
        self.assertIn("did not answer --version",
                      row["detail"])

    def test_pass_on_path_states_both_versions(self):
        self.stub_bin("cargo", "cargo 1.88.0 (fixture)")
        self.stub_bin("rustc", "rustc 1.88.0 (fixture)")
        row = self.probe()
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("cargo 1.88.0 (fixture)", row["detail"])
        self.assertIn("rustc 1.88.0 (fixture)", row["detail"])
        self.assertEqual(row["state"], "present")
        self.assertIsNone(lib.heal_plan(row))

    def test_pass_via_rustup_home_states_both_versions(self):
        cargo_bin = os.path.join(self.home, ".cargo", "bin")
        self.stub_bin("cargo", "cargo 1.88.0 (fixture)",
                      where=cargo_bin)
        self.stub_bin("rustc", "rustc 1.88.0 (fixture)",
                      where=cargo_bin)
        row = self.probe()
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("cargo 1.88.0 (fixture)", row["detail"])
        self.assertIn("rustc 1.88.0 (fixture)", row["detail"])
        self.assertIn("rustup home", row["detail"])

    # -- the heal -------------------------------------------

    def test_heal_installs_and_flips_on_regrade(self):
        self.env["PREFLIGHT_RUSTUP_INSTALLER"] = \
            self.good_installer()
        data = self.run_items()
        row = data["items"][0]
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("healAction", row)
        rc, out = self.heal()
        self.assertEqual(rc, 0, out)
        self.assertTrue(out["healed"])
        self.assertEqual(out["before"], "MISSING")
        self.assertEqual(out["after"], "PASS")
        self.assertIn("cargo 1.88.0", out["afterDetail"])
        self.assertIn("rustc 1.88.0", out["afterDetail"])
        saved = json.load(open(os.path.join(
            self.state, "last-run.json")))
        self.assertEqual(len(saved["heals"]), 1)
        self.assertEqual(saved["heals"][0]["id"],
                         "rust-toolchain")
        self.assertEqual(saved["items"][0]["grade"], "PASS")
        lines = open(os.path.join(
            self.state, "remedies.jsonl")).read().strip() \
            .splitlines()
        records = [json.loads(l) for l in lines]
        self.assertTrue(any(
            r.get("id") == "rust-toolchain" and "heal" in r
            for r in records))
        # One attempt: a second heal refuses satisfied.
        rc, out = self.heal()
        self.assertEqual(rc, 3)
        self.assertEqual(out["refusal"], "already-satisfied")

    def test_heal_failure_keeps_absent_and_states_reason(self):
        self.env["PREFLIGHT_RUSTUP_INSTALLER"] = \
            self.stub_installer(
                'echo "stub installer: network unreachable" '
                '>&2\nexit 1')
        data = self.run_items()
        self.assertEqual(data["items"][0]["grade"], "MISSING")
        rc, out = self.heal()
        self.assertEqual(rc, 1, out)
        self.assertFalse(out["healed"])
        self.assertEqual(out["after"], "MISSING")
        self.assertEqual(out["actionExit"], 1)
        # The installer's error line rides the verb's JSON
        # (its stderrTail), which the heal carries in the
        # action output tail — together with the manual
        # command the verb states on failure.
        self.assertIn("network unreachable",
                      out["actionOutputTail"])
        self.assertIn("sh.rustup.rs", out["actionOutputTail"])
        saved = json.load(open(os.path.join(
            self.state, "last-run.json")))
        self.assertEqual(saved["items"][0]["grade"],
                         "MISSING")
        self.assertIn("heal FAILED",
                      json.dumps(saved["items"][0]))


class TestToolchainKit(unittest.TestCase):
    """v0.4.6 — the estate CLI kit as required kit. gh
    gains the presence check it never had (the seed
    carried only gh-auth, the auth state of a binary
    nothing proved exists): a required row on stub PATHs,
    its remedy the sudo-class terminal route like git's.
    ffmpeg is promoted to required in the seed. vercel
    is checked for the first time: its probe demands a
    --version answer (a same-named binary that does not
    answer grades partial, never PASS), and its heal —
    the user-scope npm install, through the real heal
    verb with a stub npm — flips only on the re-probe,
    receipts like every heal, and is blocked by name
    (node / npm) when its precondition does not stand."""

    VERCEL_ITEM = {"id": "vercel", "section": "tools",
                   "label": "vercel (Vercel CLI)",
                   "gradeClass": "required",
                   "probe": {"kind": "vercel"},
                   "absentDetail": "not on PATH",
                   "remedy": "install vercel",
                   "source": "fixture"}
    GH_ITEM = {"id": "gh", "section": "tools",
               "label": "gh (GitHub CLI)",
               "gradeClass": "required",
               "probe": {"kind": "which", "target": "gh",
                         "versionArg": "--version"},
               "absentDetail": "not on PATH",
               "remedy": "install gh",
               "source": "fixture"}

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-kit-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        self.bindir = os.path.join(self.tmp, "bin")
        self.state = os.path.join(self.tmp, "pfstate")
        self.plugins = os.path.join(self.tmp, "plugins")
        for d in (self.home, self.bindir, self.state,
                  self.plugins):
            os.makedirs(d, exist_ok=True)
        self.env = base_env({
            "HOME": self.home,
            "PATH": self.bindir + ":/usr/bin:/bin",
            "PREFLIGHT_STATE_DIR": self.state,
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
        })

    # -- fixture helpers ------------------------------------

    def stub_bin(self, name, body):
        path = os.path.join(self.bindir, name)
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\n%s\n" % body)
        os.chmod(path, 0o755)
        return path

    def stub_node_npm(self, npm_installs=True):
        self.stub_bin("node", 'echo "v22.0.0 (fixture)"')
        if npm_installs:
            # The npm stub: answers --version, and its
            # `install -g vercel` drops a vercel stub
            # beside itself, the way the real install
            # lands the CLI on PATH.
            self.stub_bin("npm",
                'if [ "$1 $2" = "install -g" ]; then\n'
                'd=$(dirname "$0")\n'
                'printf \'#!/bin/sh\\necho "Vercel CLI '
                '39.0.0 (fixture)"\\nexit 0\\n\' '
                '> "$d/vercel"\n'
                'chmod +x "$d/vercel"\n'
                'echo "added 1 package (fixture)"\n'
                'exit 0\nfi\n'
                'echo "10.9.4 (fixture)"')
        else:
            self.stub_bin("npm", 'echo "10.9.4 (fixture)"')

    def with_path(self, fn):
        old = dict(os.environ)
        os.environ.update({"HOME": self.home,
                           "PATH": self.env["PATH"]})
        try:
            return fn()
        finally:
            os.environ.clear()
            os.environ.update(old)

    def probe(self, item, probe_fn):
        return self.with_path(lambda: probe_fn(item,
                                               lib.Ctx())[0])

    def run_items(self, *ids):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-run"), "--json",
             "--items", *ids], self.env)
        return json.loads(out)

    def heal(self, row_id):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-heal"), row_id],
            self.env)
        return rc, json.loads(out)

    # -- the seed's shape -----------------------------------

    def test_seed_kit_rows(self):
        data = json.load(open(os.path.join(TREE,
                                           "checks.json")))
        by_id = {it["id"]: it for it in data["items"]}
        # gh: present as a required presence check (the
        # seed's gh-auth grades auth state only), remedy
        # the sudo-class terminal route, github-cli.
        gh = by_id["gh"]
        self.assertEqual(gh["gradeClass"], "required")
        self.assertEqual(gh["probe"]["target"], "gh")
        self.assertEqual(gh["remedyAction"]["verb"],
                         ["xdg-terminal-exec", "--", "sudo",
                          "pacman", "-S", "github-cli"])
        self.assertIn("repo work and releases",
                      gh["remedy"])
        # vercel: required, dedicated probe, NO declared
        # remedyAction — its install is the computed heal.
        vercel = by_id["vercel"]
        self.assertEqual(vercel["gradeClass"], "required")
        self.assertEqual(vercel["probe"], {"kind": "vercel"})
        self.assertNotIn("remedyAction", vercel)
        self.assertIn("deploys", vercel["remedy"])
        # ffmpeg: promoted.
        self.assertEqual(by_id["ffmpeg"]["gradeClass"],
                         "required")
        self.assertIn("renders and motions",
                      by_id["ffmpeg"]["remedy"])

    # -- gh on stub PATHs -----------------------------------

    def test_gh_absent_grades_missing_required(self):
        # A bare PATH (this VM's /usr/bin carries a real
        # gh): nothing named gh resolves.
        old = dict(os.environ)
        os.environ.update({
            "HOME": self.home,
            "PATH": self.bindir + ":/nonexistent"})
        try:
            row = lib.probe_which(self.GH_ITEM,
                                  lib.Ctx())[0]
        finally:
            os.environ.clear()
            os.environ.update(old)
        self.assertEqual(row["grade"], "MISSING")

    def test_gh_present_passes_with_version(self):
        self.stub_bin("gh", 'echo "gh version 2.62.0 '
                            '(fixture)"')
        row = self.probe(self.GH_ITEM, lib.probe_which)
        self.assertEqual(row["grade"], "PASS")
        self.assertIn("gh version 2.62.0", row["detail"])

    # -- the vercel probe -----------------------------------

    def test_vercel_absent_stamps_absent(self):
        row = self.probe(self.VERCEL_ITEM, lib.probe_vercel)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "absent")

    def test_vercel_answering_passes_with_version(self):
        self.stub_bin("vercel", 'echo "Vercel CLI 39.0.0 '
                                '(fixture)"')
        row = self.probe(self.VERCEL_ITEM, lib.probe_vercel)
        self.assertEqual(row["grade"], "PASS")
        self.assertEqual(row["state"], "present")
        self.assertIn("Vercel CLI 39.0.0", row["detail"])
        self.assertIsNone(self.with_path(
            lambda: lib.heal_plan(row)))

    def test_vercel_silent_binary_is_partial_not_pass(self):
        # A vercel-named binary that does not answer
        # --version is not the CLI (this VM's connector
        # shim is the standing example).
        self.stub_bin("vercel", "exit 2")
        row = self.probe(self.VERCEL_ITEM, lib.probe_vercel)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "partial")
        self.assertIn("not the Vercel CLI", row["detail"])

    # -- the heal table: offers and blocks ------------------

    def absent_row(self):
        return self.probe(self.VERCEL_ITEM,
                          lib.probe_vercel)

    def test_heal_offered_when_node_and_npm_stand(self):
        self.stub_node_npm()
        row = self.absent_row()
        plan = self.with_path(lambda: lib.heal_plan(row))
        self.assertIsNotNone(plan)
        self.assertEqual(plan["verb"],
                         [os.path.join(BIN,
                                       "preflight-vercel")])
        self.assertEqual(plan["risk"], "sensitive")
        self.assertIsNone(self.with_path(
            lambda: lib.heal_block(row)))

    def test_heal_blocked_by_missing_node(self):
        # A node stub that never answers --version: the
        # binary's presence is not a standing node (and
        # it shadows any real node later on PATH).
        self.stub_bin("node", "exit 1")
        row = self.absent_row()
        self.assertIsNone(self.with_path(
            lambda: lib.heal_plan(row)))
        blocked = self.with_path(lambda: lib.heal_block(row))
        self.assertIn("node is not standing", blocked)
        self.assertIn("never chained", blocked)
        self.assertEqual(self.with_path(
            lambda: lib.heal_block_id(row)), "node")

    def test_heal_blocked_by_missing_npm(self):
        # node stands (this class's PATH carries the stub
        # bindir first, then /usr/bin — so shadow npm by
        # pointing the reading at a node-only PATH).
        self.stub_bin("node", 'echo "v22.0.0 (fixture)"')
        old = dict(os.environ)
        os.environ.update({
            "HOME": self.home,
            "PATH": self.bindir + ":/nonexistent"})
        try:
            row = lib.probe_vercel(self.VERCEL_ITEM,
                                   lib.Ctx())[0]
            self.assertIsNone(lib.heal_plan(row))
            blocked = lib.heal_block(row)
            self.assertIn("npm does not", blocked)
            self.assertEqual(lib.heal_block_id(row), "npm")
        finally:
            os.environ.clear()
            os.environ.update(old)

    # -- the heal flow through the real verbs ---------------

    def test_heal_flow_flips_on_reprobe_and_receipts(self):
        self.stub_node_npm()
        data = self.run_items("vercel")
        self.assertEqual(data["items"][0]["grade"],
                         "MISSING")
        self.assertEqual(
            data["items"][0]["healAction"]["verb"],
            [os.path.join(BIN, "preflight-vercel")])
        rc, out = self.heal("vercel")
        self.assertEqual(rc, 0, out)
        self.assertTrue(out["healed"])
        self.assertEqual(out["after"], "PASS")
        self.assertIn("added 1 package",
                      out["actionOutputTail"])
        saved = json.load(open(os.path.join(
            self.state, "last-run.json")))
        self.assertEqual(saved["items"][0]["grade"],
                         "PASS")
        self.assertEqual(len(saved["heals"]), 1)
        self.assertEqual(saved["heals"][0]["id"], "vercel")
        log = open(os.path.join(self.state,
                                "remedies.jsonl")).read()
        self.assertIn('"vercel"', log)

    def test_heal_verb_refuses_when_blocked_by_node(self):
        # A node stub that never answers shadows any real
        # node on PATH: the run stamps the block on the
        # row, and the heal verb refuses by name (rc 2)
        # with the block's words, before any act.
        self.stub_bin("node", "exit 1")
        data = self.run_items("vercel")
        self.assertEqual(data["items"][0]["grade"],
                         "MISSING")
        self.assertEqual(
            data["items"][0]["healBlocked"]["blockedBy"],
            "node")
        rc, out = self.heal("vercel")
        self.assertEqual(rc, 2, out)
        self.assertIn("node is not standing",
                      out["error"])


class TestFormaRequirements(unittest.TestCase):
    """v0.4.4 — a panel's internal installs as machine
    requirements. The rows grade from forma's OWN probe
    (a stub bin/forma-probe in a stub forma tree answers
    the canned standing; presence is never re-derived
    from files), and the heals run the stub install verbs
    through the real heal verb: the flip is proven by
    the re-probe, the receipts land like every heal's,
    and a missing Rust toolchain blocks the heal with
    the block and the order stated — never a chain."""

    ENGINE_PIN = "ead121e73d28bb0b7fd02a2b6e63fa5e076fb8"
    KERNEL_PIN = "61c05b12790a534dbb3c7a8a94fd4f9d98ffac07"
    ENGINE = {"id": "forma-install", "section": "state",
              "label": "Forma engine install",
              "gradeClass": "required",
              "probe": {"kind": "forma-probe",
                        "surface": "engine"},
              "remedy": "fixture remedy", "source": "fixture"}
    GEOMETRY = {"id": "forma-geometry-bridge",
                "section": "state",
                "label": "Forma geometry bridge (kernel "
                         "lane)",
                "gradeClass": "required",
                "probe": {"kind": "forma-probe",
                          "surface": "geometry"},
                "remedy": "fixture remedy", "source": "fixture"}
    # v0.4.7: forma-mcp grades from the same install
    # block (probe.product names the product of the
    # engine build the row speaks for); its declared
    # remedyAction is the seed item's own shape.
    MCP = {"id": "forma-mcp", "section": "mcp",
           "label": "forma-mcp", "gradeClass": "optional",
           "probe": {"kind": "forma-probe",
                     "surface": "engine",
                     "product": "forma-mcp"},
           "remedy": "",
           "remedyAction": {
               "label": "Install forma (builds forma-mcp)",
               "verb": ["$PLUGINS_DIR/somacomarchy.forma/"
                        "bin/forma-install"],
               "risk": "sensitive"},
           "source": "fixture"}

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-forma-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, "home")
        self.bindir = os.path.join(self.tmp, "bin")
        self.state = os.path.join(self.tmp, "pfstate")
        self.plugins = os.path.join(self.tmp, "plugins")
        self.forma_bin = os.path.join(
            self.plugins, "somacomarchy.forma", "bin")
        self.answer = os.path.join(self.tmp,
                                   "forma-answer.json")
        for d in (self.home, self.bindir, self.state,
                  self.plugins):
            os.makedirs(d, exist_ok=True)
        self.env = base_env({
            "HOME": self.home,
            "PATH": self.bindir + ":/usr/bin:/bin",
            "PREFLIGHT_STATE_DIR": self.state,
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
        })

    # -- fixture helpers ------------------------------------

    def standing(self, engine=None, kernel=None):
        """The probe's canned answer: both installs
        standing at their pins unless overridden. The
        v0.4.7 state fields ride the standing: an
        override that does not name a state derives it
        from the standing it models (installed, else
        absent), so the pre-state-machine tests keep
        speaking for the rows they always graded."""
        eng = {"installed": True, "pin": self.ENGINE_PIN,
               "pinTarget": self.ENGINE_PIN,
               "pinCurrent": True, "version": "0.4.0",
               "builtAt": "2026-12-03T00:00:00Z",
               "binDir": "/fixture"}
        ker = {"installed": True, "pin": self.KERNEL_PIN,
               "pinTarget": self.KERNEL_PIN,
               "pinCurrent": True, "crateVersion": "3.0.1",
               "builtAt": "2026-12-03T00:00:00Z"}
        if engine:
            eng.update(engine)
        if kernel:
            ker.update(kernel)
        for block in (eng, ker):
            if "state" not in block:
                block["state"] = "installed" \
                    if block.get("installed") else "absent"
            if "since" not in block:
                block["since"] = block.get("builtAt") \
                    if block["state"] == "installed" else None
            if "error" not in block:
                block["error"] = None
        return {"install": eng, "kernel": ker}

    def iso_ago(self, **delta):
        """An ISO-8601 UTC stamp `delta` before now —
        the installing fixtures' marker starts, computed
        at build time so the freshness arithmetic runs
        against the real clock the probe grades with."""
        stamp = datetime.datetime.now(
            datetime.timezone.utc) - datetime.timedelta(**delta)
        return stamp.strftime("%Y-%m-%dT%H:%M:%SZ")

    def write_answer(self, data):
        with open(self.answer, "w") as fh:
            json.dump(data, fh)

    def make_plugin(self, data=None):
        os.makedirs(self.forma_bin, exist_ok=True)
        probe = os.path.join(self.forma_bin, "forma-probe")
        with open(probe, "w") as fh:
            fh.write("#!/bin/sh\ncat \"%s\"\n" % self.answer)
        os.chmod(probe, 0o755)
        self.write_answer(data if data is not None
                          else self.standing())

    def stub_toolchain(self):
        for name in ("cargo", "rustc"):
            path = os.path.join(self.bindir, name)
            with open(path, "w") as fh:
                fh.write("#!/bin/sh\necho \"%s 1.88.0 "
                         "(fixture)\"\n" % name)
            os.chmod(path, 0o755)

    def stub_install(self, name, after, exit_code=0,
                     stderr=""):
        """A stub install verb: on success it rewrites
        the probe's answer to the post-install standing
        (the re-probe is what flips the row)."""
        path = os.path.join(self.forma_bin, name)
        with open(path, "w") as fh:
            fh.write("#!/bin/sh\n")
            if stderr:
                fh.write("echo \"%s\" >&2\n" % stderr)
            if after is not None:
                fh.write("cat > \"%s\" <<'EOF'\n%s\nEOF\n"
                         % (self.answer, json.dumps(after)))
            fh.write("exit %d\n" % exit_code)
        os.chmod(path, 0o755)

    def probe(self, item):
        old = dict(os.environ)
        os.environ.update({
            "HOME": self.home,
            "PATH": self.env["PATH"],
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
        })
        os.environ.pop("CARGO_HOME", None)
        try:
            return lib.probe_forma_probe(item, lib.Ctx())[0]
        finally:
            os.environ.clear()
            os.environ.update(old)

    def plan(self, row):
        """heal_plan / heal_block / attach_heal_offers
        under the fixture env: the offer's argv and the
        toolchain gate both read the box from the
        environment, so the in-process calls take the
        same env the subprocess verbs take."""
        old = dict(os.environ)
        os.environ.update({
            "HOME": self.home,
            "PATH": self.env["PATH"],
            "PREFLIGHT_PLUGINS_DIR": self.plugins,
        })
        os.environ.pop("CARGO_HOME", None)
        try:
            return {
                "plan": lib.heal_plan(row),
                "blocked": lib.heal_block(row),
                "rows": lib.attach_heal_offers([dict(row)]),
            }
        finally:
            os.environ.clear()
            os.environ.update(old)

    def run_items(self, *ids):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-run"), "--json",
             "--items", ",".join(ids)], self.env)
        return json.loads(out)

    def heal(self, rid):
        rc, out, _err = run(
            [os.path.join(BIN, "preflight-heal"), rid],
            self.env)
        return rc, json.loads(out)

    # -- the probe ------------------------------------------

    def test_engine_present_states_version_and_pin(self):
        self.make_plugin()
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "PASS")
        self.assertEqual(row["state"], "present")
        self.assertIn("0.4.0", row["detail"])
        self.assertIn("ead121e", row["detail"])
        self.assertIsNone(self.plan(row)["plan"])

    def test_engine_absent_grades_missing_with_dependent(self):
        self.make_plugin(self.standing(
            engine={"installed": False, "pin": None,
                    "pinCurrent": False, "version": None}))
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "absent")
        self.assertIn("no engine to run", row["detail"])
        self.assertIn("geometry", row["detail"])

    def test_engine_stale_pin_grades_missing(self):
        self.make_plugin(self.standing(engine={
            "pin": "aaaaaaa73d28bb0b7fd02a2b6e63fa5e076fb8",
            "pinCurrent": False}))
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "stale-pin")
        self.assertIn("aaaaaaa", row["detail"])
        self.assertIn("ead121e", row["detail"])

    def test_geometry_present_states_crate_and_pin(self):
        self.make_plugin()
        row = self.probe(self.GEOMETRY)
        self.assertEqual(row["grade"], "PASS")
        self.assertEqual(row["state"], "present")
        self.assertIn("3.0.1", row["detail"])
        self.assertIn("61c05b1", row["detail"])
        # The smoke's place is stated: the receipt is
        # written only after it.
        self.assertIn("unit-box smoke", row["detail"])

    def test_geometry_absent_names_the_lane(self):
        self.make_plugin(self.standing(
            kernel={"installed": False, "pin": None,
                    "pinCurrent": False,
                    "crateVersion": None}))
        row = self.probe(self.GEOMETRY)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "absent")
        self.assertIn("geometry lane", row["detail"])
        self.assertIn("no bridge to derive through",
                      row["detail"])

    def test_geometry_stale_pin_grades_missing(self):
        self.make_plugin(self.standing(kernel={
            "pin": "bbbbbbb2790a534dbb3c7a8a94fd4f9d98ffac07",
            "pinCurrent": False}))
        row = self.probe(self.GEOMETRY)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "stale-pin")
        self.assertIn("bbbbbbb", row["detail"])
        self.assertIn("61c05b1", row["detail"])

    def test_plugin_absent_grades_optional(self):
        # No forma tree at all: the fleet rows own the
        # plugin's installation; the requirement is not
        # graded against a panel that is not in the stack.
        for item in (self.ENGINE, self.GEOMETRY):
            row = self.probe(item)
            self.assertEqual(row["grade"], "OPTIONAL")
            self.assertIsNone(self.plan(row)["plan"])

    def test_unreadable_probe_grades_unknown(self):
        os.makedirs(self.forma_bin, exist_ok=True)
        probe = os.path.join(self.forma_bin, "forma-probe")
        with open(probe, "w") as fh:
            fh.write("#!/bin/sh\necho 'not json'\n")
        os.chmod(probe, 0o755)
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("forma-probe", row["detail"])

    # -- the heal offers and the block -----------------------

    def test_heal_offers_name_formas_own_verbs(self):
        self.make_plugin(self.standing(
            engine={"installed": False, "pin": None,
                    "pinCurrent": False, "version": None},
            kernel={"installed": False, "pin": None,
                    "pinCurrent": False,
                    "crateVersion": None}))
        self.stub_toolchain()
        # The offer's argv must be able to run: on a real
        # box the install verbs ship in the forma tree.
        self.stub_install("forma-install", None)
        self.stub_install("forma-kernel-install", None)
        eng = self.probe(self.ENGINE)
        plan = self.plan(eng)["plan"]
        self.assertIsNotNone(plan)
        self.assertEqual(plan["verb"], [os.path.join(
            self.forma_bin, "forma-install")])
        self.assertEqual(plan["risk"], "sensitive")
        geo = self.probe(self.GEOMETRY)
        plan = self.plan(geo)["plan"]
        self.assertIsNotNone(plan)
        self.assertEqual(plan["verb"], [os.path.join(
            self.forma_bin, "forma-kernel-install")])
        self.assertIsNone(self.plan(eng)["blocked"])

    def test_missing_toolchain_blocks_with_order(self):
        self.make_plugin(self.standing(
            engine={"installed": False, "pin": None,
                    "pinCurrent": False, "version": None}))
        # No cargo/rustc anywhere the probe reads.
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "MISSING")
        self.assertIsNone(self.plan(row)["plan"])
        blocked = self.plan(row)["blocked"]
        self.assertIsNotNone(blocked)
        self.assertIn("rust-toolchain", blocked)
        self.assertIn("first", blocked)
        rows = self.plan(row)["rows"]
        self.assertNotIn("healAction", rows[0])
        self.assertEqual(
            rows[0]["healBlocked"]["blockedBy"],
            "rust-toolchain")
        self.assertIn("rust-toolchain",
                      rows[0]["healBlocked"]["reason"])
        # And the heal verb refuses by name, running
        # nothing.
        rc, out = self.heal("forma-install")
        self.assertEqual(rc, 2, out)
        self.assertEqual(out["refusal"], "not-healable")
        self.assertIn("blocked", out["error"])
        self.assertIn("rust-toolchain", out["error"])

    # -- the heal flow ----------------------------------------

    def test_engine_heal_flips_on_reprobe_and_receipts(self):
        self.make_plugin(self.standing(
            engine={"installed": False, "pin": None,
                    "pinCurrent": False, "version": None}))
        self.stub_toolchain()
        self.stub_install("forma-install", self.standing())
        data = self.run_items("forma-install")
        row = data["items"][0]
        self.assertEqual(row["grade"], "MISSING")
        self.assertIn("healAction", row)
        rc, out = self.heal("forma-install")
        self.assertEqual(rc, 0, out)
        self.assertTrue(out["healed"])
        self.assertEqual(out["before"], "MISSING")
        self.assertEqual(out["after"], "PASS")
        self.assertIn("0.4.0", out["afterDetail"])
        saved = json.load(open(os.path.join(
            self.state, "last-run.json")))
        self.assertEqual(len(saved["heals"]), 1)
        self.assertEqual(saved["heals"][0]["id"],
                         "forma-install")
        self.assertEqual(saved["items"][0]["grade"],
                         "PASS")
        lines = open(os.path.join(
            self.state, "remedies.jsonl")).read().strip() \
            .splitlines()
        records = [json.loads(l) for l in lines]
        self.assertTrue(any(
            r.get("id") == "forma-install" and "heal" in r
            for r in records))
        rc, out = self.heal("forma-install")
        self.assertEqual(rc, 3)
        self.assertEqual(out["refusal"], "already-satisfied")

    def test_geometry_heal_flips_on_reprobe(self):
        self.make_plugin(self.standing(
            kernel={"installed": False, "pin": None,
                    "pinCurrent": False,
                    "crateVersion": None}))
        self.stub_toolchain()
        self.stub_install("forma-kernel-install",
                          self.standing())
        data = self.run_items("forma-geometry-bridge")
        self.assertEqual(data["items"][0]["grade"],
                         "MISSING")
        self.assertIn("healAction", data["items"][0])
        rc, out = self.heal("forma-geometry-bridge")
        self.assertEqual(rc, 0, out)
        self.assertTrue(out["healed"])
        self.assertEqual(out["after"], "PASS")
        self.assertIn("3.0.1", out["afterDetail"])

    def test_heal_failure_carries_the_verbs_error_line(self):
        self.make_plugin(self.standing(
            engine={"installed": False, "pin": None,
                    "pinCurrent": False, "version": None}))
        self.stub_toolchain()
        self.stub_install(
            "forma-install", None, exit_code=1,
            stderr="stub forma-install: cargo not found "
                   "on PATH")
        data = self.run_items("forma-install")
        self.assertEqual(data["items"][0]["grade"],
                         "MISSING")
        rc, out = self.heal("forma-install")
        self.assertEqual(rc, 1, out)
        self.assertFalse(out["healed"])
        self.assertEqual(out["after"], "MISSING")
        self.assertEqual(out["actionExit"], 1)
        self.assertIn("cargo not found",
                      out["actionStderrTail"])
        saved = json.load(open(os.path.join(
            self.state, "last-run.json")))
        self.assertEqual(saved["items"][0]["grade"],
                         "MISSING")
        self.assertIn("heal FAILED",
                      json.dumps(saved["items"][0]))


    # -- the v0.4.7 state machine -------------------------

    def test_engine_installing_grades_installing(self):
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "installing",
            "since": self.iso_ago(minutes=5)}))
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "INSTALLING")
        self.assertEqual(row["state"], "installing")
        self.assertIn("installing", row["detail"])
        self.assertIn("began", row["detail"])
        # No remedy of any kind while it runs: no prose,
        # no heal offer, no heal block.
        self.assertEqual(row["remedy"], "")
        plan = self.plan(row)
        self.assertIsNone(plan["plan"])
        self.assertIsNone(plan["blocked"])
        attached = plan["rows"][0]
        self.assertNotIn("healAction", attached)
        self.assertNotIn("healBlocked", attached)

    def test_geometry_installing_grades_installing(self):
        self.make_plugin(self.standing(kernel={
            "installed": False, "pin": None,
            "pinCurrent": False, "crateVersion": None,
            "state": "installing",
            "since": self.iso_ago(minutes=12)}))
        row = self.probe(self.GEOMETRY)
        self.assertEqual(row["grade"], "INSTALLING")
        self.assertEqual(row["state"], "installing")
        self.assertIn("geometry bridge is installing",
                      row["detail"])
        self.assertEqual(row["remedy"], "")
        self.assertIsNone(self.plan(row)["plan"])

    def test_mcp_installing_suppresses_declared_action(self):
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "installing",
            "since": self.iso_ago(minutes=2)}))
        row = self.probe(self.MCP)
        self.assertEqual(row["grade"], "INSTALLING")
        self.assertEqual(row["state"], "installing")
        # The item's declared remedyAction is suppressed
        # on the row: result() copies it by default, so
        # its absence here is the suppression itself.
        self.assertIsNone(row["remedyAction"])
        self.assertEqual(row["remedy"], "")

    def test_installing_counts_as_installing_not_missing(self):
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "installing",
            "since": self.iso_ago(minutes=5)}))
        data = self.run_items("forma-install")
        row = data["items"][0]
        self.assertEqual(row["grade"], "INSTALLING")
        self.assertEqual(data["counts"],
                         {"INSTALLING": 1})
        self.assertNotIn("healAction", row)
        self.assertNotIn("healBlocked", row)

    def test_stale_installing_marker_grades_unknown(self):
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "installing",
            "since": self.iso_ago(hours=3)}))
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertEqual(row["state"], "installing")
        # The age is stated, and the stale in-flight
        # claim is not presented as current.
        self.assertIn("3 h", row["detail"])
        self.assertIn("not graded as current",
                      row["detail"])
        self.assertEqual(row["remedy"], "")
        self.assertIsNone(self.plan(row)["plan"])

    def test_installing_marker_without_start_unknown(self):
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "installing", "since": None}))
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("no readable start time",
                      row["detail"])

    def test_engine_failed_quotes_the_records_error(self):
        # The founder box's own failure line (2026-12-03
        # ~05:05 PT), quoted verbatim or the row lies.
        error = ("cargo not found on PATH — forma is a "
                 "Rust workspace; install the Rust "
                 "toolchain (rustup) and retry. This "
                 "plugin does not install toolchains.")
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "failed",
            "since": "2026-12-03T05:05:00Z",
            "error": error}))
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "failed")
        self.assertIn(error, row["detail"])
        self.assertIn("install-failed.json",
                      row["detail"])

    def test_failed_heals_like_absent(self):
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "failed",
            "since": "2026-12-03T05:05:00Z",
            "error": "stub failure"}))
        self.stub_toolchain()
        self.stub_install("forma-install", None)
        row = self.probe(self.ENGINE)
        plan = self.plan(row)["plan"]
        self.assertIsNotNone(plan)
        self.assertEqual(plan["verb"], [os.path.join(
            self.forma_bin, "forma-install")])
        self.assertIsNone(self.plan(row)["blocked"])

    def test_failed_blocked_without_toolchain(self):
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "failed",
            "since": "2026-12-03T05:05:00Z",
            "error": "stub failure"}))
        row = self.probe(self.ENGINE)
        self.assertIsNone(self.plan(row)["plan"])
        blocked = self.plan(row)["blocked"]
        self.assertIsNotNone(blocked)
        self.assertIn("rust-toolchain", blocked)

    def test_geometry_failed_quotes_the_records_error(self):
        error = "kernel bridge build failed: cargo " \
                "exited 101"
        self.make_plugin(self.standing(kernel={
            "installed": False, "pin": None,
            "pinCurrent": False, "crateVersion": None,
            "state": "failed",
            "since": "2026-12-03T05:05:00Z",
            "error": error}))
        row = self.probe(self.GEOMETRY)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "failed")
        self.assertIn(error, row["detail"])
        self.assertIn("kernel-install-failed.json",
                      row["detail"])

    def test_mcp_grades_from_the_install_block(self):
        # Present: the engine standing carries the row.
        self.make_plugin()
        row = self.probe(self.MCP)
        self.assertEqual(row["grade"], "PASS")
        self.assertEqual(row["state"], "present")
        self.assertIn("ead121e", row["detail"])
        # Absent: MISSING from the probe's state, with
        # the panel route as the remedy and the item's
        # declared action standing.
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None}))
        row = self.probe(self.MCP)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "absent")
        self.assertIn("Open the forma panel and press "
                      "Install or Refresh", row["remedy"])
        self.assertIsNotNone(row["remedyAction"])
        # Stale pin: forma-mcp rides the engine build.
        self.make_plugin(self.standing(engine={
            "pin": "aaaaaaa73d28bb0b7fd02a2b6e63fa5e076fb8",
            "pinCurrent": False}))
        row = self.probe(self.MCP)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "stale-pin")
        self.assertIn("aaaaaaa", row["detail"])
        # Failed: the record's error, verbatim.
        error = "stub engine failure line"
        self.make_plugin(self.standing(engine={
            "installed": False, "pin": None,
            "pinCurrent": False, "version": None,
            "state": "failed",
            "since": "2026-12-03T05:05:00Z",
            "error": error}))
        row = self.probe(self.MCP)
        self.assertEqual(row["grade"], "MISSING")
        self.assertEqual(row["state"], "failed")
        self.assertIn(error, row["detail"])
        self.assertIsNotNone(row["remedyAction"])

    def test_unknown_state_word_grades_unknown(self):
        self.make_plugin(self.standing(engine={
            "state": "half-built"}))
        row = self.probe(self.ENGINE)
        self.assertEqual(row["grade"], "UNKNOWN")
        self.assertIn("half-built", row["detail"])
        self.assertEqual(row["remedy"], "")


class TestSurfaceCriticalHealGate(unittest.TestCase):
    """v0.4.5 — the surface-critical heal gate (founder
    box evidence, 2026-12-03 ~04:29 PT: "i click heal
    and it closes"). Before the gate, heal_plan offered
    preflight's OWN update verb as the heal for its own
    stale rows: the verb removes the installed tree,
    rescans and re-enables the plugin, and the shell's
    reload destroys the running panel mid-heal — the
    Heal press showed "Healing...", then the surface
    was gone. The gate lives in heal_plan /
    heal_block, the single computation every consumer
    (panel, TUI, heal verb, heal-all) reads: own-plugin
    rows and the container's update route carry a
    healBlocked naming the gate and the alternative
    route instead of an offer, and heal-all — which
    snapshots only healAction rows — never attempts
    them. Other plugins' updates heal as before."""

    SELF = "somacomarchy.preflight"
    HOST = "somacomarchy.container"

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-gate-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.plugins = os.path.join(self.tmp, "plugins")
        # A fake installed tree: each plugin's own update
        # verb present and executable, so _update_act
        # resolves it exactly as it would on the box.
        for pid, verb in (
                (self.SELF, "preflight-update"),
                (self.HOST, "container-update"),
                ("somacomarchy.manager", "manager-update")):
            bindir = os.path.join(self.plugins, pid, "bin")
            os.makedirs(bindir)
            path = os.path.join(bindir, verb)
            with open(path, "w") as fh:
                fh.write("#!/bin/sh\nexit 0\n")
            os.chmod(path, 0o755)
        self.old_env = dict(os.environ)
        self.addCleanup(self._restore_env)
        os.environ["PREFLIGHT_PLUGINS_DIR"] = self.plugins

    def _restore_env(self):
        os.environ.clear()
        os.environ.update(self.old_env)

    def row(self, pid, suffix="", state=None, **extra):
        r = {"id": "fleet-plugins:%s%s" % (pid, suffix),
             "pid": pid, "grade": "MISSING", "state": state}
        r.update(extra)
        return r

    def test_before_the_gate_the_self_offer_existed(self):
        # The mechanism, pinned as a regression shape:
        # the update route for the panel's own plugin IS
        # its own update verb — the verb whose bytes
        # rmtree the installed tree and rescan. The gate
        # exists because this resolution is correct and
        # the act is legitimate — from any surface but
        # the one running from that tree.
        argv, _note = lib._update_act(self.SELF)
        self.assertEqual(argv, [os.path.join(
            self.plugins, self.SELF, "bin",
            "preflight-update")])

    def test_own_plugin_rows_carry_no_offer(self):
        for suffix, state in (
                ("", "not-installed"), ("", "not-enabled"),
                ("", "enabled-drift"),
                (":registration", "stale-copy"),
                (":update", "available")):
            r = self.row(self.SELF, suffix, state)
            self.assertIsNone(lib.heal_plan(r), r["id"])
            blocked = lib.heal_block(r)
            self.assertIsNotNone(blocked, r["id"])
            self.assertIn("Preflight's own plugin", blocked)
            self.assertIn("close this panel mid-heal",
                          blocked)
            self.assertIn("State tab's Update button",
                          blocked)
            self.assertEqual(lib.heal_block_id(r),
                             "self-reload")
            stamped = lib.attach_heal_offers([dict(r)])[0]
            self.assertNotIn("healAction", stamped)
            self.assertEqual(
                stamped["healBlocked"]["blockedBy"],
                "self-reload")

    def test_container_update_route_is_gated(self):
        for suffix, state, extra in (
                ("", "enabled-drift", {}),
                (":registration", "stale-copy", {}),
                (":update", "available", {}),
                ("", "not-enabled",
                 {"installedVersion": "0.5.1",
                  "indexVersion": "0.5.2"})):
            r = self.row(self.HOST, suffix, state, **extra)
            self.assertIsNone(lib.heal_plan(r), r["id"])
            blocked = lib.heal_block(r)
            self.assertIsNotNone(blocked, r["id"])
            self.assertIn("hosts this panel", blocked)
            self.assertEqual(lib.heal_block_id(r),
                             "host-reload")
            stamped = lib.attach_heal_offers([dict(r)])[0]
            self.assertNotIn("healAction", stamped)
            self.assertEqual(
                stamped["healBlocked"]["blockedBy"],
                "host-reload")

    def test_container_non_update_routes_not_gated(self):
        # Install and plain enable cannot fire while the
        # container hosts this panel, and close nothing
        # when it does not — the gate covers the update
        # route only.
        for suffix, state, extra in (
                ("", "not-installed", {}),
                ("", "not-enabled",
                 {"installedVersion": "0.5.2",
                  "indexVersion": "0.5.2"})):
            r = self.row(self.HOST, suffix, state, **extra)
            self.assertIsNone(lib.heal_block(r), r["id"])
            self.assertIsNone(lib.heal_block_id(r), r["id"])

    def test_other_plugins_update_still_offered(self):
        # The gate is scoped to the two surface-critical
        # ids, not a blanket ban on update heals.
        r = self.row("somacomarchy.manager", ":update",
                     "available")
        plan = lib.heal_plan(r)
        self.assertIsNotNone(plan)
        self.assertEqual(plan["verb"], [os.path.join(
            self.plugins, "somacomarchy.manager", "bin",
            "manager-update")])
        self.assertIsNone(lib.heal_block(r))

    def test_satisfied_own_row_is_not_blocked(self):
        # A PASS own-plugin row has no offer to gate:
        # no block is stamped on a satisfied row.
        r = {"id": "fleet-plugins:%s" % self.SELF,
             "pid": self.SELF, "grade": "PASS"}
        self.assertIsNone(lib.heal_plan(r))
        self.assertIsNone(lib.heal_block(r))
        stamped = lib.attach_heal_offers([dict(r)])[0]
        self.assertNotIn("healAction", stamped)
        self.assertNotIn("healBlocked", stamped)

    def test_heal_all_snapshot_excludes_gated_rows(self):
        # heal-all attempts exactly the rows carrying a
        # healAction in the saved run; after the gate,
        # the surface-critical rows are never in that
        # set, so a Heal-all press cannot fire them.
        rows = [self.row(self.SELF, ":update", "available"),
                self.row(self.HOST, ":update", "available"),
                self.row("somacomarchy.manager", ":update",
                         "available")]
        stamped = lib.attach_heal_offers(
            [dict(r) for r in rows])
        attempted = [r["id"] for r in stamped
                     if r.get("healAction")]
        self.assertEqual(attempted, [
            "fleet-plugins:somacomarchy.manager:update"])


class TestTui(unittest.TestCase):
    """v0.4.3 — the interactive terminal face. The core is
    driven directly: rows render from a fixture check set,
    the heal key routes to the (stubbed) heal runner and
    the row re-grades in place, and preflight-run's branch
    predicate keeps every non-TTY invocation on the
    byte-for-byte stdout contract."""

    def row(self, rid, grade, label, detail="", heal=False):
        r = {"id": rid, "section": "toolchains",
             "sectionTitle": "3 · Toolchains and GPU lane",
             "label": label, "grade": grade,
             "detail": detail, "remedy": "",
             "remedyAction": None, "source": "fixture",
             "gradeClass": "required"}
        if heal:
            r["healAction"] = {
                "verb": ["/fixture/preflight-rustup"],
                "label": "Install the Rust toolchain "
                         "(rustup)",
                "risk": "sensitive", "note": ""}
        return r

    def make_app(self, rows, **kw):
        run = {"items": rows,
               "counts": {}, "verdict": "",
               "home": "/fixture", "checkedAt": "t",
               "manifestSource": "seed",
               "memReceipt": "absent"}
        app = preflighttui.Tui(
            run,
            kw.get("run_provider", lambda: run),
            kw.get("heal_runner",
                   lambda rid: {"error": "not stubbed"}),
            kw.get("regrade", lambda rid: None),
            kw.get("update_provider",
                   lambda: ["update: current — fixture"]))
        app._recount()
        return app

    def test_render_shows_graded_rows_and_heal_tag(self):
        app = self.make_app([
            self.row("rust-toolchain", "MISSING",
                     "cargo + rustc", "cargo ABSENT", heal=True),
            self.row("git", "PASS", "git", "git 2.51")])
        frame = "\n".join(app.render(100, 24))
        # The header states the premise (the setup machine)
        # and the machine's stack-readiness verdict.
        self.assertIn("the setup machine", frame)
        self.assertIn("NOT READY", frame)
        self.assertIn("[MISSING] cargo + rustc", frame)
        self.assertIn("[heal:", frame)
        self.assertIn("[PASS   ] git", frame)
        self.assertIn("q quit", frame)
        # The selection marker rides the first row.
        sel = [l for l in app.render(100, 24)
               if l.startswith(">")]
        self.assertIn("cargo + rustc", sel[0])

    def test_navigation_moves_selection(self):
        app = self.make_app([
            self.row("a", "PASS", "alpha"),
            self.row("b", "PASS", "beta")])
        app.press("j")
        self.assertEqual(app.sel, 1)
        app.press("UP")
        self.assertEqual(app.sel, 0)
        app.press("k")
        self.assertEqual(app.sel, 0)

    def test_heal_key_routes_and_regrades_in_place(self):
        calls = []
        healed_row = self.row("rust-toolchain", "PASS",
                              "cargo + rustc",
                              "cargo 1.88.0 · rustc 1.88.0")

        def heal_runner(rid):
            calls.append(rid)
            return {"healed": True, "before": "MISSING",
                    "after": "PASS"}

        app = self.make_app(
            [self.row("rust-toolchain", "MISSING",
                      "cargo + rustc", "cargo ABSENT",
                      heal=True)],
            heal_runner=heal_runner,
            regrade=lambda rid: healed_row)
        app.press("h")
        self.assertEqual(calls, ["rust-toolchain"])
        self.assertEqual(app.rows[0]["grade"], "PASS")
        self.assertIn("healed", app.status)
        self.assertEqual(app.exit_code(), 0)

    def test_heal_key_without_offer_runs_nothing(self):
        calls = []
        app = self.make_app(
            [self.row("git", "MISSING", "git")],
            heal_runner=lambda rid: calls.append(rid))
        app.press("h")
        self.assertEqual(calls, [])
        self.assertIn("no heal", app.status)

    def test_blocked_heal_row_shows_block_and_h_states_it(self):
        # v0.4.4: a forma requirement row whose heal is
        # blocked by the missing toolchain carries the
        # block on its line, and h states the block and
        # the order instead of running anything.
        calls = []
        row = self.row("forma-install", "MISSING",
                       "Forma engine install",
                       "the forma engine is not installed")
        row["healBlocked"] = {
            "reason": "the Rust toolchain is not "
                      "standing, and bin/forma-install is "
                      "a cargo build — heal the toolchain "
                      "row (rust-toolchain) first",
            "blockedBy": "rust-toolchain"}
        app = self.make_app(
            [row], heal_runner=lambda rid: calls.append(rid))
        frame = "\n".join(app.render(110, 24))
        self.assertIn("[heal blocked: rust-toolchain]",
                      frame)
        app.press("h")
        self.assertEqual(calls, [])
        self.assertIn("heal blocked", app.status)
        self.assertIn("rust-toolchain", app.status)

    def test_recheck_replaces_rows(self):
        first = self.make_app([self.row("a", "MISSING", "a")])
        second_run = {"items": [self.row("a", "PASS", "a")],
                      "counts": {"PASS": 1},
                      "verdict": "ok", "home": "/fixture",
                      "checkedAt": "t", "manifestSource": "seed",
                      "memReceipt": "absent"}
        app = self.make_app(
            [self.row("a", "MISSING", "a")],
            run_provider=lambda: second_run)
        del first
        app.press("r")
        self.assertEqual(app.rows[0]["grade"], "PASS")
        self.assertIn("re-checked", app.status)

    def test_update_section_and_quit(self):
        app = self.make_app([self.row("a", "PASS", "a")])
        app.press("u")
        frame = "\n".join(app.render(100, 24))
        self.assertIn("UPDATE / CHANNEL", frame)
        self.assertIn("update: current — fixture", frame)
        app.press("ESC")
        self.assertEqual(app.view, "checks")
        self.assertFalse(app.press("q"))

    def test_non_tty_keeps_stdout_contract(self):
        # The branch predicate: piped streams never open
        # the TUI, whatever TERM says.
        import importlib.machinery
        import importlib.util
        loader = importlib.machinery.SourceFileLoader(
            "preflight_run", os.path.join(BIN, "preflight-run"))
        spec = importlib.util.spec_from_loader(
            "preflight_run", loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)

        class FakeStream:
            def __init__(self, tty):
                self._tty = tty

            def isatty(self):
                return self._tty

        old_in, old_out = sys.stdin, sys.stdout
        old_term = os.environ.get("TERM")
        try:
            os.environ["TERM"] = "xterm-256color"
            os.environ.pop("PREFLIGHT_NO_TUI", None)
            sys.stdin, sys.stdout = FakeStream(False), \
                FakeStream(False)
            self.assertFalse(mod._interactive(None))
            sys.stdin, sys.stdout = FakeStream(True), \
                FakeStream(True)
            self.assertTrue(mod._interactive(None))
            os.environ["PREFLIGHT_NO_TUI"] = "1"
            self.assertFalse(mod._interactive(None))
        finally:
            sys.stdin, sys.stdout = old_in, old_out
            if old_term is None:
                os.environ.pop("TERM", None)
            else:
                os.environ["TERM"] = old_term
            os.environ.pop("PREFLIGHT_NO_TUI", None)


    def test_pty_opens_tui_and_q_quits(self):
        # End to end: preflight-run under a real pty opens
        # the TUI (premise header, the toolchain row, its
        # heal tag) instead of printing the text report,
        # and q quits with the run's exit code.
        import pty
        import select
        tmp = tempfile.mkdtemp(prefix="preflight-pty-")
        try:
            home = os.path.join(tmp, "home")
            state = os.path.join(tmp, "state")
            plugins = os.path.join(tmp, "plugins")
            for d in (home, state, plugins):
                os.makedirs(d)
            env = base_env({
                "HOME": home,
                "PATH": "/usr/bin:/bin",
                "TERM": "xterm-256color",
                "PREFLIGHT_STATE_DIR": state,
                "PREFLIGHT_PLUGINS_DIR": plugins,
            })
            env.pop("PREFLIGHT_NO_TUI", None)
            master, slave = pty.openpty()
            proc = subprocess.Popen(
                [os.path.join(BIN, "preflight-run"),
                 "--items", "rust-toolchain"],
                stdin=slave, stdout=slave, stderr=slave,
                env=env, close_fds=True)
            os.close(slave)
            buf = b""
            try:
                deadline = time.time() + 30
                while time.time() < deadline \
                        and b"cargo + rustc" not in buf:
                    ready, _, _ = select.select(
                        [master], [], [], 1.0)
                    if not ready:
                        if proc.poll() is not None:
                            break
                        continue
                    try:
                        chunk = os.read(master, 65536)
                    except OSError:
                        break
                    if not chunk:
                        break
                    buf += chunk
                self.assertIn(b"cargo + rustc", buf)
                self.assertIn(b"the setup machine", buf)
                self.assertIn(b"[heal:", buf)
                # The text contract's header never prints
                # on the interactive path.
                self.assertNotIn(b"fleet box check", buf)
                os.write(master, b"q")
                rc = proc.wait(timeout=15)
                # The toolchain is absent on this fixture
                # box: the run's exit code is 1.
                self.assertEqual(rc, 1)
            finally:
                if proc.poll() is None:
                    proc.kill()
                os.close(master)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestAliasesInstaller(unittest.TestCase):
    """Diagnosis (b) regression: the block is the
    installer's (cli-install, SOM-DOC-11051), so the
    regression runs the REAL installer into a fake HOME —
    twice, so the second run prints the founder's exact
    device observation ("unchanged ~/.bashrc") — and the
    checker must grade the block it wrote PASS."""

    def probe(self, home):
        old = dict(os.environ)
        os.environ.update({"HOME": home})
        try:
            rows = lib.probe_aliases_block(
                {"id": "aliases-block",
                 "label": "CLI aliases block",
                 "section": "state", "gradeClass": "required",
                 "probe": {"kind": "aliases-block"}},
                lib.Ctx())
        finally:
            os.environ.clear()
            os.environ.update(old)
        return rows

    def test_real_installer_block_grades_pass(self):
        tmp = tempfile.mkdtemp(prefix="preflight-alias-")
        self.addCleanup(shutil.rmtree, tmp, True)
        home = os.path.join(tmp, "home")
        os.makedirs(home)
        installer = os.path.expanduser(
            "~/workspace/omarchy-plugin/cli-panel/bin/"
            "cli-install")
        env = base_env({
            "HOME": home,
            "SOMACOMARCHY_BIN_DIR": os.path.join(
                home, ".local", "bin")})
        rc, out, err = run(["bash", installer], env)
        self.assertEqual(rc, 0, err)
        rc, out, err = run(["bash", installer], env)
        self.assertEqual(rc, 0, err)
        self.assertIn("unchanged ~/.bashrc", out)
        rows = self.probe(home)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["grade"], "PASS")
        self.assertEqual(rows[0]["state"], "present")

    def test_block_state_generations_and_breakage(self):
        # Both stamp generations are the same block to the
        # installer's prefix rule; a begin marker without
        # an end marker is its error state, not a block.
        for stamp in ("SOM-DOC-11035", "SOM-DOC-11051"):
            text = ("# >>> somacomarchy aliases (%s) >>>\n"
                    "alias x='y'\n"
                    "# <<< somacomarchy aliases (%s) <<<\n"
                    % (stamp, stamp))
            self.assertEqual(lib.alias_block_state(text),
                             "present")
        self.assertEqual(
            lib.alias_block_state(
                "# >>> somacomarchy aliases >>>\n"
                "alias x='y'\n"),
            "broken")
        self.assertEqual(lib.alias_block_state("export A=1\n"),
                         "absent")
        # An end marker before the begin marker does not
        # pair: the begin stands without an end after it,
        # which is the installer's error state too.
        self.assertEqual(
            lib.alias_block_state(
                "# <<< somacomarchy aliases <<<\n"
                "# >>> somacomarchy aliases >>>\n"),
            "broken")


class TestStreamedActs(unittest.TestCase):
    """v0.4.5 — streamed remedies and heals (founder order
    2026-12-03 ~04:28 PT). The verbs' --stream mode emits
    the act's own stdout/stderr as NDJSON events WHILE the
    act runs — the panel's Log tab consumes exactly this
    stream through SplitParser — and the graded result is
    computed when the act's process exits, never when a
    launcher spawns. The terminal (sudo) class states its
    route in the stream; the Chrome-class remedy runs its
    argv directly with no terminal anywhere on PATH."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-stream-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.bindir = os.path.join(self.tmp, "bin")
        self.state = os.path.join(self.tmp, "state")
        self.plugins = os.path.join(self.tmp, "plugins")
        for d in (self.bindir, self.state, self.plugins):
            os.makedirs(d)

        def stub(name, body, lang="sh"):
            path = os.path.join(self.bindir, name)
            with open(path, "w") as fh:
                if lang == "sh":
                    fh.write("#!/bin/sh\n%s\n" % body)
                else:
                    fh.write("#!/usr/bin/env python3\n%s\n"
                             % body)
            os.chmod(path, 0o755)
            return path

        flipbin = os.path.join(self.bindir, "flipbin")
        streamer = stub("streamer", "\n".join([
            "import sys, time",
            "print('line-one', flush=True)",
            "time.sleep(1.6)",
            "print('line-two', flush=True)",
            # The stream merge is arrival-ordered across
            # streams by design; two writes in the same
            # instant race, so the fixture separates this
            # last pair — the expected order below is the
            # written order, deterministically.
            "time.sleep(0.3)",
            "print('err-one', file=sys.stderr, flush=True)",
            "open(%r, 'w').write('#!/bin/sh\\nexit 0\\n')"
            % flipbin,
            "import os; os.chmod(%r, 0o755)" % flipbin,
        ]), lang="py")
        failer = stub("failer",
                      "echo boom-out\n"
                      "echo 'the install exploded' >&2\n"
                      "exit 3")
        xdg = stub("xdg-terminal-exec",
                   "for a in \"$@\"; do\n"
                   "  if [ \"$a\" = \"termbad\" ]; then\n"
                   "    echo 'no terminal available' >&2\n"
                   "    exit 1\n"
                   "  fi\n"
                   "done\n"
                   "echo 'fake terminal opened'\n"
                   "exit 0")
        npxbin = os.path.join(self.bindir, "npxbin")
        stub("npx",
             "echo 'npx: downloading the pinned build'\n"
             "printf '#!/bin/sh\\nexit 0\\n' > %s\n"
             "chmod +x %s\nexit 0" % (npxbin, npxbin))
        missing = {"kind": "cmd", "argv": ["false"],
                   "absentGrade": "MISSING",
                   "failGrade": "MISSING"}
        seed = {
            "manifestVersion": 1,
            "stamp": "TEST",
            "sections": [{"id": "tools", "title": "Tools"}],
            "items": [
                {"id": "flip", "section": "tools",
                 "label": "flipbin CLI",
                 "probe": {"kind": "which", "target": "flipbin"},
                 "gradeClass": "required",
                 "remedy": "Run the streamer.",
                 "source": "test record",
                 "remedyAction": {
                     "verb": [streamer], "label": "Make flipbin",
                     "risk": "act", "note": "test"}},
                {"id": "failer", "section": "tools",
                 "label": "failbin CLI",
                 "probe": dict(missing),
                 "gradeClass": "required",
                 "remedy": "Run the failer.",
                 "source": "test record",
                 "remedyAction": {
                     "verb": [failer], "label": "Fail loudly",
                     "risk": "act", "note": "test"}},
                {"id": "termok", "section": "tools",
                 "label": "termbin CLI",
                 "probe": {"kind": "which", "target": "termbin"},
                 "gradeClass": "required",
                 "remedy": "Install it.",
                 "source": "test record",
                 "remedyAction": {
                     "verb": [xdg, "--", "sudo", "pacman",
                              "-S", "termbin"],
                     "label": "Install termbin",
                     "risk": "sensitive", "note": "test"}},
                {"id": "termfail", "section": "tools",
                 "label": "termbad CLI",
                 "probe": {"kind": "which", "target": "termbad"},
                 "gradeClass": "required",
                 "remedy": "Install it.",
                 "source": "test record",
                 "remedyAction": {
                     "verb": [xdg, "--", "sudo", "pacman",
                              "-S", "termbad"],
                     "label": "Install termbad",
                     "risk": "sensitive", "note": "test"}},
                {"id": "npxer", "section": "tools",
                 "label": "npxbin CLI",
                 "probe": {"kind": "which", "target": "npxbin"},
                 "gradeClass": "required",
                 "remedy": "Run npx.",
                 "source": "test record",
                 "remedyAction": {
                     "verb": ["npx", "install", "thing"],
                     "label": "Install via npx",
                     "risk": "sensitive", "note": "test"}},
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

    # -- stream plumbing ------------------------------------
    def stream(self, argv, env=None):
        """Run a verb in --stream mode, reading its stdout
        line by line AS LINES ARRIVE. Returns (rc, events)
        where events is a list of (obj, still_running) —
        still_running records whether the process was
        alive when that line was read, which is what
        makes the mid-run assertions below assertions
        about DURING, not after."""
        proc = subprocess.Popen(
            argv, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
            env=env or self.env)
        events = []
        buf = ""
        fd = proc.stdout.fileno()
        while True:
            if proc.poll() is not None:
                rest = proc.stdout.read()
                if rest:
                    buf += rest
                break
            ready, _, _ = select.select([fd], [], [], 0.1)
            if not ready:
                continue
            chunk = os.read(fd, 65536).decode("utf-8", "replace")
            if not chunk:
                break
            buf += chunk
            while "\n" in buf:
                line, buf = buf.split("\n", 1)
                if line.strip():
                    events.append(
                        (json.loads(line),
                         proc.poll() is None))
        for line in buf.splitlines():
            if line.strip():
                events.append((json.loads(line), False))
        rc = proc.wait()
        proc.stderr.read()
        return rc, events

    def remedy_stream(self, check_id, env=None):
        return self.stream(
            [sys.executable,
             os.path.join(BIN, "preflight-remedy"),
             check_id, "--stream"], env=env)

    @staticmethod
    def line_events(events):
        return [o for o, _ in events
                if o.get("streamEvent") == "line"]

    @staticmethod
    def result_of(events):
        results = [o for o, _ in events
                   if "kind" in o and "streamEvent" not in o]
        assert len(results) == 1, events
        return results[0]

    # -- remedies --------------------------------------------
    def test_stream_events_arrive_during_the_run(self):
        rc, events = self.remedy_stream("flip")
        self.assertEqual(rc, 0, events)
        # The start event names the act and its route.
        start = events[0][0]
        self.assertEqual(start["streamEvent"], "start")
        self.assertEqual(start["id"], "flip")
        self.assertEqual(start["route"], "direct")
        # MID-RUN: line-one reached the reader while the
        # act was still running (it sleeps 1.6s before
        # line-two) — the log receives output DURING the
        # run, not only after the exit.
        mid = [(o, alive) for o, alive in events
               if o.get("streamEvent") == "line"
               and o.get("line") == "line-one"]
        self.assertEqual(len(mid), 1)
        self.assertTrue(
            mid[0][1],
            "line-one arrived only after the act exited — "
            "the stream is not live: %r" % (events,))
        lines = self.line_events(events)
        self.assertEqual([o["line"] for o in lines],
                         ["line-one", "line-two", "err-one"])
        self.assertEqual(lines[-1]["stream"], "stderr")
        # The result is the LAST line and grades on exit:
        # the flip the act performed is in its after grade.
        result = self.result_of(events)
        self.assertEqual(result["before"], "MISSING")
        self.assertEqual(result["after"], "PASS")
        self.assertEqual(result["actionExit"], 0)
        self.assertTrue(result["streamed"])
        self.assertIs(events[-1][0], result)

    def test_stream_failing_remedy_lands_error_and_miss(self):
        rc, events = self.remedy_stream("failer")
        self.assertEqual(rc, 1, events)
        lines = [o["line"] for o in self.line_events(events)]
        self.assertIn("the install exploded", lines)
        result = self.result_of(events)
        self.assertEqual(result["actionExit"], 3)
        self.assertEqual(result["after"], "MISSING")
        self.assertFalse(result["changed"])
        # The failure is receipted in the state log too.
        records = open(os.path.join(
            self.state, "remedies.jsonl")).read()
        self.assertIn('"failer"', records)
        self.assertIn('"actionExit": 3', records)

    def test_terminal_route_states_itself_in_stream(self):
        rc, events = self.remedy_stream("termok")
        self.assertEqual(rc, 0, events)
        start = events[0][0]
        self.assertEqual(start["route"], "terminal")
        notes = [o["line"] for o, _ in events
                 if o.get("streamEvent") == "note"]
        self.assertTrue(
            any("terminal-mediated" in n for n in notes),
            notes)
        self.assertTrue(
            any("verified by the re-grade" in n
                for n in notes), notes)
        self.assertTrue(
            any("that re-grade is the verdict" in n
                for n in notes), notes)
        # The spawn is in the stream, and the grade is the
        # honest one: the launcher returned, nothing is
        # installed yet, the row keeps its miss.
        self.assertIn("fake terminal opened",
                      [o["line"] for o in
                       self.line_events(events)])
        result = self.result_of(events)
        self.assertEqual(result["route"], "terminal")
        self.assertEqual(result["after"], "MISSING")

    def test_terminal_spawn_failure_is_named(self):
        rc, events = self.remedy_stream("termfail")
        self.assertEqual(rc, 1, events)
        notes = [o["line"] for o, _ in events
                 if o.get("streamEvent") == "note"]
        self.assertTrue(
            any("terminal spawn itself" in n
                and "failed" in n for n in notes), notes)
        self.assertIn("no terminal available",
                      [o["line"] for o in
                       self.line_events(events)])
        result = self.result_of(events)
        self.assertEqual(result["actionExit"], 1)
        self.assertEqual(result["after"], "MISSING")

    def test_direct_remedy_needs_no_terminal_on_path(self):
        # The Chrome class: the verb is a bare npx argv and
        # PATH carries no terminal binary at all — the act
        # still runs, streams, and flips its grade.
        nobin = os.path.join(self.tmp, "nobin")
        os.makedirs(nobin)
        target = os.path.join(nobin, "npxbin")
        with open(os.path.join(nobin, "npx"), "w") as fh:
            fh.write("#!/bin/sh\n"
                     "echo 'npx: downloading the pinned "
                     "build'\n"
                     "printf '#!/bin/sh\\nexit 0\\n' > %s\n"
                     "/bin/chmod +x %s\nexit 0\n"
                     % (target, target))
        os.chmod(os.path.join(nobin, "npx"), 0o755)
        self.assertNotIn("xdg-terminal-exec",
                         os.listdir(nobin))
        env = dict(self.env)
        env["PATH"] = nobin
        rc, events = self.remedy_stream("npxer", env=env)
        self.assertEqual(rc, 0, events)
        self.assertEqual(events[0][0]["route"], "direct")
        self.assertIn("npx: downloading the pinned build",
                      [o["line"] for o in
                       self.line_events(events)])
        self.assertEqual(self.result_of(events)["after"],
                         "PASS")

    # -- heals ------------------------------------------------
    def test_stream_heal_streams_and_flips(self):
        home = os.path.join(self.tmp, "hhome")
        plugins = os.path.join(home, ".config", "omarchy",
                               "plugins")
        state = os.path.join(self.tmp, "hstate")
        mgr = os.path.join(self.tmp, "hmgr")
        bindir = os.path.join(self.tmp, "hbin")
        for d in (plugins, state, os.path.join(mgr, "repo"),
                  bindir, os.path.join(home, ".local", "bin"),
                  os.path.join(home, ".local", "state",
                               "omarchy")):
            os.makedirs(d, exist_ok=True)
        pid = "somacomarchy.streambox"
        with open(os.path.join(bindir, "omarchy-shell"),
                  "w") as fh:
            fh.write("#!/bin/sh\n"
                     "if [ \"$1 $2\" = \"shell ping\" ]; then "
                     "echo pong; fi\n"
                     "if [ \"$1 $2\" = \"shell "
                     "listShellConfig\" ]; then cat "
                     "\"$HOME/.config/omarchy/shell.json\"; "
                     "fi\nexit 0\n")
        os.chmod(os.path.join(bindir, "omarchy-shell"),
                 0o755)
        with open(os.path.join(mgr, "repo", "fleet.json"),
                  "w") as fh:
            json.dump([{
                "id": pid, "name": "Streambox",
                "version": "0.2.0",
                "repo": "https://example.invalid/streambox",
                "install": "omarchy plugin add "
                           "https://example.invalid/streambox"
                           " --enable"}], fh)
        pdir = os.path.join(plugins, pid)
        os.makedirs(os.path.join(pdir, "bin"))
        with open(os.path.join(pdir, "manifest.json"),
                  "w") as fh:
            json.dump({"id": pid, "version": "0.1.0",
                       "kinds": ["service", "bar-widget",
                                 "panel"]}, fh)
        upd = os.path.join(pdir, "bin", "streambox-update")
        with open(upd, "w") as fh:
            fh.write("#!/usr/bin/env python3\n"
                     "import json, os, time\n"
                     "print('fetching streambox', flush=True)\n"
                     "time.sleep(0.8)\n"
                     "print('installing streambox', "
                     "flush=True)\n"
                     "p = os.path.join(os.path.dirname("
                     "os.path.dirname(os.path.abspath("
                     "__file__))), 'manifest.json')\n"
                     "m = json.load(open(p))\n"
                     "m['version'] = '0.2.0'\n"
                     "json.dump(m, open(p, 'w'))\n")
        os.chmod(upd, 0o755)
        chk = os.path.join(pdir, "bin",
                           "streambox-update-check")
        with open(chk, "w") as fh:
            fh.write("#!/bin/sh\nexit 0\n")
        os.chmod(chk, 0o755)
        with open(os.path.join(home, ".config", "omarchy",
                               "shell.json"), "w") as fh:
            json.dump({"version": 1,
                       "bar": {"layout": {
                           "right": [{"id": pid}]}},
                       "plugins": [],
                       "disabledPlugins": []}, fh)
        env = base_env({
            "HOME": home,
            "PATH": bindir + ":/usr/bin:/bin",
            "PREFLIGHT_STATE_DIR": state,
            "PREFLIGHT_PLUGINS_DIR": plugins,
            "MANAGER_STATE_DIR": mgr,
            "SOMACOMARCHY_BIN_DIR": os.path.join(
                home, ".local", "bin"),
        })
        # The run itself grades a bare fixture box NOT
        # READY (exit 1) — its rows are what matters here.
        _rc, out, _err = run(
            [os.path.join(BIN, "preflight-run"), "--json",
             "--all"], env)
        row_id = "fleet-plugins:%s" % pid
        rc, events = self.stream(
            [sys.executable,
             os.path.join(BIN, "preflight-heal"),
             row_id, "--stream"], env=env)
        self.assertEqual(rc, 0, events)
        start = events[0][0]
        self.assertEqual(start["streamEvent"], "start")
        self.assertEqual(start["kind"], "heal")
        mid = [(o, alive) for o, alive in events
               if o.get("streamEvent") == "line"
               and o.get("line") == "fetching streambox"]
        self.assertEqual(len(mid), 1)
        self.assertTrue(
            mid[0][1],
            "the heal's first line arrived only after its "
            "exit — the stream is not live: %r" % (events,))
        result = self.result_of(events)
        self.assertEqual(result["kind"], "heal")
        self.assertTrue(result["healed"])
        self.assertEqual(result["after"], "PASS")
        saved = json.load(open(os.path.join(
            state, "last-run.json")))
        healed = next(r for r in saved["items"]
                      if r["id"] == row_id)
        self.assertIn("healed", healed)
        self.assertEqual(len(saved["heals"]), 1)

    # -- the shipped seed's routing ---------------------------
    def test_seed_routing_is_what_the_panel_runs(self):
        data = json.load(open(os.path.join(
            TREE, "checks.json")))
        by_id = {it["id"]: it for it in data["items"]}
        chrome = by_id["chrome-for-testing"]["remedyAction"]
        self.assertEqual(
            chrome["verb"],
            ["npx", "-y", "@puppeteer/browsers",
             "install", "chrome@157.0.8103.78",
             "--path", "$HOME/workspace/tools/browsers"])
        terminal_ids = {
            "git", "sqlite3-module", "jq", "sqlite3-cli",
            "node", "flock", "ffmpeg", "blender",
            "capture-route", "gh"}
        for it in data["items"]:
            action = it.get("remedyAction")
            if not action:
                continue
            route = lib.action_route(
                lib.expand_argv(action["verb"]))
            if it["id"] in terminal_ids:
                self.assertEqual(route, "terminal", it["id"])
                self.assertIn("Terminal-mediated",
                              action["note"])
                self.assertIn("re-grade", action["note"])
                self.assertIn("Log tab", action["note"])
            else:
                self.assertEqual(route, "direct", it["id"])

    def test_panel_wires_the_streamed_log(self):
        qml = open(os.path.join(TREE, "Panel.qml")).read()
        self.assertIn("SplitParser", qml)
        self.assertIn('"--stream"', qml)
        self.assertIn("onActLine", qml)
        self.assertIn("finishRemedy", qml)
        self.assertIn("finishHeal", qml)
        self.assertIn('setTab("log")', qml)
        self.assertIn("not queued", qml)
        self.assertIn("liveActTitle", qml)
        # The three act processes stream; none of them
        # waits for the end to show anything.
        for proc in ("remedyProcess", "healProcess",
                     "healAllProcess"):
            start = qml.index("id: " + proc)
            end = qml.index("\n  Process {", start)
            block = qml[start:end]
            self.assertIn("SplitParser", block, proc)
            self.assertNotIn("waitForEnd", block, proc)


if __name__ == "__main__":
    unittest.main(verbosity=2)
