#!/usr/bin/env python3
# Harness-kit adoption (SOM-DOC-11070): preflight gains
# the kit's three helpers where the suite lacked them.
#
#   H2 ACTUATION — the heal press reaches its verb. A
#     fixture fleet row (another plugin's stale update)
#     resolves through heal_plan — the computation every
#     surface reads — to a stub verb; the lib's own
#     runners execute that argv, plain and streamed, and
#     the stub's side effect is asserted on disk. Before
#     this file the suite graded the PLAN (the argv was
#     computed) and the STREAM (events arrived), but the
#     press-to-verb chain was asserted only in pieces.
#   H7 CONTRADICTION PAIR — the self-reload pair, checked
#     mechanically over every row shape the gate knows: a
#     row carries a heal offer XOR a healBlocked, never
#     both. (Receipt: the heal that updated the panel's
#     own plugin from inside the panel and destroyed the
#     surface mid-act, 2026-12-03 ~04:29 PT.)
#   H4 CONTENT PROOF — the Docs tab: the real Panel.qml
#     driven in the rig, readDoc invoked, docText compared
#     byte-for-byte against bin/preflight-docs' own
#     output. (Receipt: the fleet Docs audit method,
#     codified as H4.)
#
# Rig discipline as the fleet's: PREFLIGHT_QML_RIG, else
# the ../qml-rig sibling; no rig reachable = stated skip
# for the H4 test only — H2/H7 need no rig.

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(HERE)
BIN = os.path.join(PLUGIN, "bin")
sys.path.insert(0, BIN)
import preflightlib as lib  # noqa: E402


def _kit():
    candidates = []
    env = os.environ.get("PREFLIGHT_QML_RIG")
    if env:
        candidates.append(env)
    candidates.append(os.path.join(os.path.dirname(PLUGIN), "qml-rig"))
    for path in candidates:
        if os.path.isfile(os.path.join(path, "harness_kit.py")):
            if path not in sys.path:
                sys.path.insert(0, path)
            import harness_kit
            return harness_kit, path
    return None, None


kit, RIG = _kit()

SELF = "somacomarchy.preflight"
HOST = "somacomarchy.container"
OTHER = "somacomarchy.manager"


class _FixturePlugins(unittest.TestCase):
    """A fake installed tree: each plugin's own update
    verb present, executable, and — for the manager — a
    stub that leaves a side effect when it truly runs."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-h2-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.plugins = os.path.join(self.tmp, "plugins")
        self.marker = os.path.join(self.tmp, "healed.txt")
        for pid, verb in ((SELF, "preflight-update"),
                          (HOST, "container-update"),
                          (OTHER, "manager-update")):
            bindir = os.path.join(self.plugins, pid, "bin")
            os.makedirs(bindir)
            path = os.path.join(bindir, verb)
            if pid == OTHER:
                body = ("#!/bin/sh\n"
                        "printf 'manager update ran\\n' >> '%s'\n"
                        "echo stub-update-line\n" % self.marker)
            else:
                body = "#!/bin/sh\nexit 0\n"
            with open(path, "w") as fh:
                fh.write(body)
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


@unittest.skipIf(kit is None, "harness_kit not importable")
class TestHealActuation(_FixturePlugins):
    """H2: the computed heal, executed, moves the world."""

    def test_heal_press_reaches_the_verb(self):
        plan = lib.heal_plan(self.row(OTHER, ":update", "available"))
        self.assertIsNotNone(plan)
        result = lib.run_action(plan["verb"])
        self.assertEqual(result.get("exit"), 0, result)
        kit.assert_side_effect(self, self.marker,
                               "manager update ran")

    def test_streamed_heal_reaches_the_verb(self):
        plan = lib.heal_plan(self.row(OTHER, ":update", "available"))
        self.assertIsNotNone(plan)
        events = []
        result = lib.run_action_stream(
            plan["verb"], lambda stream, line: events.append(
                (stream, line)))
        self.assertEqual(result.get("exit"), 0, result)
        kit.assert_side_effect(self, self.marker,
                               "manager update ran")
        self.assertTrue(
            any(stream == "stdout" and "stub-update-line" in line
                for stream, line in events),
            "H5: the stub's line never streamed: %r" % (events,))


@unittest.skipIf(kit is None, "harness_kit not importable")
class TestSelfReloadContradictionPair(_FixturePlugins):
    """H7: offer XOR blocked, over every shape the gate
    knows — checked with the kit's pair machinery, not by
    reading renders."""

    SHAPES = (
        (SELF, "", "not-installed"), (SELF, "", "not-enabled"),
        (SELF, "", "enabled-drift"),
        (SELF, ":registration", "stale-copy"),
        (SELF, ":update", "available"),
        (HOST, "", "not-installed"), (HOST, "", "enabled-drift"),
        (HOST, ":update", "available"),
        (OTHER, "", "not-installed"),
        (OTHER, ":update", "available"),
    )

    def test_offer_xor_blocked_never_both(self):
        records = []
        for pid, suffix, state in self.SHAPES:
            r = self.row(pid, suffix, state)
            records.append({
                "id": r["id"],
                "offer": lib.heal_plan(r) is not None,
                "blocked": lib.heal_block(r) is not None,
            })
        kit.assert_no_contradictions(
            self, records, [("offer-xor-blocked", "offer", "blocked")])
        # And the pair is not vacuous: both sides occur.
        self.assertTrue(any(r["offer"] for r in records))
        self.assertTrue(any(r["blocked"] for r in records))


@unittest.skipIf(kit is None, "harness_kit not importable")
class TestDocsContentProof(unittest.TestCase):
    """H4: a known body reaches the Docs tab's property,
    byte-for-byte."""

    def test_readme_reaches_doc_text(self):
        rig = kit.find_rig(PLUGIN, "PREFLIGHT_QML_RIG")
        if rig is None:
            self.skipTest("no qml-rig reachable "
                          "(PREFLIGHT_QML_RIG unset and no "
                          "../qml-rig sibling)")
        expected = subprocess.run(
            [os.path.join(BIN, "preflight-docs"), "read", "README.md"],
            capture_output=True, text=True, check=True).stdout
        self.assertGreater(len(expected), 1000)
        home = tempfile.mkdtemp(prefix="preflight-h4-home-")
        self.addCleanup(shutil.rmtree, home, True)
        result = kit.drive(rig, {
            "qml": os.path.join(PLUGIN, "Panel.qml"),
            "home": home,
            "calls": ["readDoc('README.md')"],
            "wait_expr": "docText.length > 100",
            "wait_ms": 30000,
            "reads": ["docText"],
        })
        self.assertTrue(result.get("wait_held"),
                        "docText never filled: %r" % (result,))
        kit.assert_body_reaches(self, result["reads"]["docText"],
                                expected, "preflight README docText")


if __name__ == "__main__":
    unittest.main()
