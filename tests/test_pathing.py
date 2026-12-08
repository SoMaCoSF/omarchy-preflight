#!/usr/bin/env python3
"""Pathing suite tests (SOM-DOC-11144): the legs graded against
fake surfaces — every surface read in bin/pathinglib.py goes
through the Surfaces class, so a fake subclass grades the legs
without a box. Covered: the all-pass scorecard (BOX-GREEN with
the client leg CLIENT-ONLY), each leg's FAIL and UNAVAILABLE
shapes, the probe-session exercise contract (destroy +
count-restored + keepalive), the LAN key never entering a
record, the compare diff, the settle bounds, and the boot
standup composition (§4 verdict mapping).
Run: python3 -m unittest discover -s tests
"""

import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BIN = os.path.join(HERE, "..", "bin")
sys.path.insert(0, os.path.abspath(BIN))

import pathinglib  # noqa: E402

# bin/preflight-boot has a dash in its name; load it by path.
import importlib.util  # noqa: E402
from importlib.machinery import SourceFileLoader  # noqa: E402
_spec = importlib.util.spec_from_loader(
    "preflight_boot",
    SourceFileLoader("preflight_boot",
                     os.path.join(BIN, "preflight-boot")))
boot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(boot)


KEEPALIVE = {"session_id": "session:keepalive",
             "label": "witness-keepalive", "windows": []}


class FakeSurfaces(pathinglib.Surfaces):
    """A box where everything stands: every leg PASS except
    the client leg, which is CLIENT-ONLY by construction."""

    def __init__(self):
        super().__init__()
        self.sessions = [dict(KEEPALIVE)]
        self.destroyed = []
        self.ask_calls = 0
        self.clients = []
        self.mem_writes = []
        self.kinds = ["standup", "panel"]
        self.models_ok = True
        self.rex_ts_state = "running"
        self.os_online = True
        self.serve_code = 200
        self.lan_key_code = 200
        self.standups = [
            {"id": "mem:1", "source": "somacomarchy.rex",
             "created_at": "2026-12-07T20:00:00-07:00"},
            {"id": "mem:2", "source": "somacomarchy.tessera",
             "created_at": "2026-12-07T20:01:00-07:00"},
        ]
        self._nonce = 0

    # -- paths: everything "installed" -------------------------
    def rex_probe_path(self):
        return "/fake/rex-probe"

    def rex_act_path(self):
        return "/fake/rex-act"

    def web_ctl_path(self):
        return "/fake/web-ctl"

    def ask_path(self):
        return "/fake/conversation-ask"

    def mem_tail_path(self):
        return "/fake/mem-tail"

    def mem_kind_path(self):
        return "/fake/mem-kind"

    def mem_add_path(self):
        return "/fake/mem-add"

    # -- rex -----------------------------------------------------
    def rex_probe(self):
        return ({
            "server": {"state": "up", "version": "0.4.1"},
            "sessions": [dict(s) for s in self.sessions],
            "counts": {"sessions": len(self.sessions)},
            "config": {"tailscale": {
                "state": self.rex_ts_state,
                "dns_name": "rex.fake.ts.net",
                "https_state": "available"}},
        }, "")

    def rex_sessions(self):
        return [dict(s) for s in self.sessions]

    def rex_act(self, args, timeout=60):
        verb = args[0]
        if verb == "create-session":
            self._nonce += 1
            sid = "session:probe-%d" % self._nonce
            self.sessions.append(
                {"session_id": sid, "label": "pathing-probe",
                 "windows": []})
            return 0, {"session_id": sid,
                       "initial_windows": [{
                           "window_id": "w1",
                           "block_ids": ["b1"]}]}, ""
        if verb == "write":
            # The write is the act: its effects (the ask's output
            # file, the panel window) land here, as they would on
            # the box; screen only reports the terminal.
            data = args[3]
            self._written = data
            if "conversation-ask" in data:
                nonce = data.split("preflight-pathing-")[1] \
                    .split(".jsonl")[0]
                with open("/tmp/preflight-pathing-%s.jsonl" % nonce,
                          "w") as fh:
                    fh.write(json.dumps(
                        {"event": "done", "reply": "ping",
                         "finish": "stop"}) + "\n")
            elif "summon" in data or " hide " in data:
                pid = data.split()[-1]
                title = dict(pathinglib.SUMMON_CANDIDATES)[pid]
                if "summon" in data:
                    if not any(c.get("title") == title
                               for c in self.clients):
                        self.clients.append(
                            {"class": "org.quickshell",
                             "title": title})
                else:
                    self.clients = [
                        c for c in self.clients
                        if c.get("title") != title]
            return 0, {"ok": True}, ""
        if verb == "screen":
            content = "boot\n"
            written = getattr(self, "_written", "")
            if "conversation-ask" in written:
                nonce = written.split("preflight-pathing-")[1] \
                    .split(".jsonl")[0]
                content += "PATHING_END_%s\n" % nonce
            elif "summon" in written or " hide " in written:
                content += "ok\n"
            return 0, {"content": content}, ""
        if verb == "destroy-session":
            sid = args[1]
            self.destroyed.append(sid)
            self.sessions = [s for s in self.sessions
                             if s["session_id"] != sid]
            return 0, {"ok": True}, ""
        if verb == "sessions":
            return 0, {"sessions": [dict(s)
                                    for s in self.sessions]}, ""
        return 0, {}, ""

    # -- tailscale / web / http ----------------------------------
    def tailscale_status(self):
        return ({"BackendState": "Running",
                 "Self": {"Online": self.os_online,
                          "DNSName": "box.fake.ts.net"}}, "")

    def tailscale_serve(self):
        return ({"https://box.fake.ts.net": {}}, "")

    def web_status(self):
        return ({"running": True, "port": 8797,
                 "lanAddress": "192.0.2.10",
                 "lanLocked": True}, "")

    def web_lan_url(self):
        return "http://192.0.2.10:8797/?key=TESTKEY-never-stored"

    def http_status(self, url, timeout=15):
        if url.startswith("https://"):
            return self.serve_code
        if "192.0.2.10" in url and "key=" in url:
            return self.lan_key_code
        if "192.0.2.10" in url:
            return 403
        return 200

    def http_json(self, url, timeout=15):
        if self.models_ok:
            return {"data": [{"id": "qwen3-0.6b",
                              "max_model_len": 16384}]}
        return {"status": "ok"}

    # -- tessera / conversation ----------------------------------
    def tessera_port(self):
        return 38401

    def serve_launch(self):
        return {"recipe": "qwen3-0.6b",
                "settings": {"serveCtx": 16384}}

    def ask(self, prompt, timeout=pathinglib.ASK_TIMEOUT):
        self.ask_calls += 1
        return {"event": "done", "reply": "ping",
                "finish": "stop"}, ""

    # -- mem -------------------------------------------------------
    def mem_tail(self, kind, count=50):
        if kind == "standup":
            return [dict(r) for r in self.standups], ""
        return [], ""

    def mem_kinds(self):
        return list(self.kinds)

    def mem_kind_add(self, name, description):
        self.kinds.append(name)
        return True

    def mem_add(self, kind, source, summary, body):
        self.mem_writes.append({"kind": kind, "source": source,
                                "summary": summary, "body": body})
        return True, "mem record mem:new"

    # -- files / compositor ----------------------------------------
    def read_file(self, path):
        if path.endswith("receipts.jsonl"):
            return '{"kind":"act"}\n{"kind":"standup"}\n'
        try:
            with open(path) as fh:
                return fh.read()
        except OSError:
            return None

    def hypr_clients(self):
        return [dict(c) for c in self.clients], ""


class PathingCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self._env = dict(os.environ)
        os.environ["PREFLIGHT_STATE_DIR"] = self.tmp
        self.surf = FakeSurfaces()

    def tearDown(self):
        os.environ.clear()
        os.environ.update(self._env)

    def grades(self, record):
        return {row["leg"]: row["grade"] for row in record["legs"]}


class TestScorecard(PathingCase):
    def test_all_legs_present_box_green(self):
        record = pathinglib.run_suite(self.surf, write=True)
        self.assertEqual([row["leg"] for row in record["legs"]],
                         [leg for leg, _ in pathinglib.LEGS])
        grades = self.grades(record)
        for leg, grade in grades.items():
            if leg == "windows-attach":
                self.assertEqual(grade, "CLIENT-ONLY")
            else:
                self.assertEqual(grade, "PASS", "%s: %s"
                                 % (leg, grades))
        self.assertEqual(record["overall"], "BOX-GREEN")
        self.assertEqual(record["counts"],
                         {"PASS": 7, "CLIENT-ONLY": 1})

    def test_probe_sessions_destroyed_keepalive_untouched(self):
        pathinglib.run_suite(self.surf, write=False)
        self.assertEqual(len(self.surf.destroyed), 2)
        self.assertEqual([s["label"] for s in self.surf.sessions],
                         ["witness-keepalive"])

    def test_lan_key_never_in_record(self):
        record = pathinglib.run_suite(self.surf, write=True)
        self.assertNotIn("TESTKEY", json.dumps(record))
        self.assertNotIn("TESTKEY",
                         pathinglib.format_scorecard(record))

    def test_mem_written_as_pathing_kind(self):
        record = pathinglib.run_suite(self.surf, write=True)
        self.assertIn("pathing", self.surf.kinds)
        writes = [w for w in self.surf.mem_writes
                  if w["kind"] == "pathing"]
        self.assertEqual(len(writes), 1)
        self.assertEqual(record["memReceipt"], "mem record mem:new")
        body = json.loads(writes[0]["body"])
        self.assertEqual(body["stamp"], "SOM-DOC-11144")

    def test_scorecard_persisted(self):
        pathinglib.run_suite(self.surf, write=True)
        saved = pathinglib.load_previous()
        self.assertIsNotNone(saved)
        self.assertEqual(saved["overall"], "BOX-GREEN")
        with open(pathinglib.runs_log_path()) as fh:
            self.assertEqual(len(fh.read().strip().splitlines()), 1)

    def test_compare_names_changed_legs(self):
        pathinglib.run_suite(self.surf, write=True)
        self.surf.serve_code = 500
        record = pathinglib.run_suite(self.surf, write=True)
        self.assertEqual(record["overall"], "NOT GREEN")
        compare = record["compare"]
        self.assertEqual(compare["unchanged"], 7)
        self.assertEqual(len(compare["changed"]), 1)
        self.assertEqual(compare["changed"][0]["leg"], "doors")
        self.assertEqual(compare["changed"][0]["from"], "PASS")
        self.assertEqual(compare["changed"][0]["to"], "FAIL")
        text = pathinglib.format_scorecard(record)
        self.assertIn("doors PASS → FAIL", text)
        self.assertIn("NOT GREEN", text)


class TestLegGrades(PathingCase):
    def test_tailnet_rex_leg_down(self):
        self.surf.rex_ts_state = "needs_login"
        record = pathinglib.run_suite(self.surf, write=False)
        self.assertEqual(self.grades(record)["tailnet"], "FAIL")

    def test_os_offline(self):
        self.surf.os_online = False
        record = pathinglib.run_suite(self.surf, write=False)
        self.assertEqual(self.grades(record)["tailnet"], "FAIL")

    def test_tailnet_unavailable_when_one_surface_absent(self):
        # The OS CLI answering while rex-probe is absent (the
        # test-fixture-on-a-real-box shape) must not grade the
        # leg FAIL: a surface that cannot run makes the leg
        # ungradable, not failed.
        class NoRex(FakeSurfaces):
            def rex_probe(self):
                return None, "rex-probe absent"

        record = pathinglib.run_suite(NoRex(), write=False)
        self.assertEqual(self.grades(record)["tailnet"],
                         "UNAVAILABLE")

    def test_models_wrong_shape_fails(self):
        self.surf.models_ok = False
        record = pathinglib.run_suite(self.surf, write=False)
        self.assertEqual(self.grades(record)["model-lane"], "FAIL")

    def test_missing_standup_fails_witness(self):
        self.surf.standups = [
            {"id": "mem:1", "source": "somacomarchy.rex",
             "created_at": "t"}]
        record = pathinglib.run_suite(self.surf, write=False)
        self.assertEqual(self.grades(record)["witness"], "FAIL")

    def test_unavailable_when_surfaces_absent(self):
        class Bare(FakeSurfaces):
            def rex_probe_path(self):
                return None

            def rex_act_path(self):
                return None

            def web_ctl_path(self):
                return None

            def ask_path(self):
                return None

            def rex_probe(self):
                return None, "rex-probe absent"

            def web_status(self):
                return None, "web-ctl absent"

            def mem_tail(self, kind, count=50):
                return None, "mem-tail absent"

        surf = Bare()
        record = pathinglib.run_suite(surf, write=False)
        grades = self.grades(record)
        self.assertEqual(grades["rex-server"], "UNAVAILABLE")
        self.assertEqual(grades["doors"], "UNAVAILABLE")
        self.assertEqual(grades["witness"], "UNAVAILABLE")
        self.assertEqual(grades["windows-attach"], "CLIENT-ONLY")
        self.assertEqual(record["overall"], "NOT GREEN")
        # no leg silently dropped
        self.assertEqual(len(record["legs"]), 8)

    def test_rex_model_waits_for_the_file_not_the_echo(self):
        # The terminal echoes the written command — sentinel
        # included — the moment it is typed. The leg must poll
        # the ask's output file for the done event, not trust
        # the screen: here the file completes only on the
        # third read, after the sentinel is already visible.
        class SlowAsk(FakeSurfaces):
            def __init__(self):
                super().__init__()
                self.reads = 0

            def read_file(self, path):
                if "preflight-pathing-" in path:
                    self.reads += 1
                    if self.reads < 3:
                        return '{"event": "meta"}\n'
                return super().read_file(path)

        record = pathinglib.run_suite(SlowAsk(), write=False)
        self.assertEqual(self.grades(record)["rex-model"],
                         "PASS")

    def test_undestroyed_session_fails_the_leg(self):
        class Leaky(FakeSurfaces):
            def rex_act(self, args, timeout=60):
                if args[0] == "destroy-session":
                    return 1, {}, ""
                return super().rex_act(args, timeout)

        record = pathinglib.run_suite(Leaky(), write=False)
        grades = self.grades(record)
        self.assertEqual(grades["rex-model"], "FAIL")
        self.assertEqual(grades["summon"], "FAIL")

    def test_summon_restores_open_panel(self):
        self.surf.clients = [{"class": "org.quickshell",
                              "title": "Preflight"},
                             {"class": "org.quickshell",
                              "title": "Widgets"}]
        record = pathinglib.run_suite(self.surf, write=False)
        self.assertEqual(self.grades(record)["summon"], "PASS")
        titles = sorted(c["title"] for c in self.surf.clients)
        self.assertEqual(titles, ["Preflight", "Widgets"])


class TestBootStandup(PathingCase):
    def _record(self, overall="BOX-GREEN"):
        return pathinglib.run_suite(self.surf, write=False)

    def test_first_boot_is_baseline_with_unknowns(self):
        record = self._record()
        run = {"verdict": "READY on every required item",
               "counts": {"PASS": 90}}
        stmt = boot.compose_standup(run, record, None,
                                    (True, 3.0, {"rex": "up"}))
        self.assertEqual(stmt["schema"], "somacomarchy.standup/1")
        self.assertEqual(stmt["trigger"], "launch")
        self.assertIsNone(stmt["prior_state"])
        self.assertTrue(any("baseline" in u
                            for u in stmt["unknowns"]))
        self.assertTrue(all(c["verdict"] == "unknown"
                            for c in stmt["checks"]
                            if c["element"].startswith("pathing:")))
        self.assertLessEqual(len(stmt["summary"]), 160)

    def test_second_boot_restored_and_changed(self):
        record = self._record()
        run = {"verdict": "READY on every required item",
               "counts": {"PASS": 90}}
        first = boot.compose_standup(run, record, None,
                                     (True, 3.0, {}))
        second = boot.compose_standup(run, record, first,
                                      (True, 2.0, {}))
        verdicts = {c["element"]: c["verdict"]
                    for c in second["checks"]}
        self.assertEqual(verdicts["pathing:tailnet"], "restored")
        self.surf.serve_code = 500
        degraded = self._record()
        third = boot.compose_standup(run, degraded, second,
                                     (True, 2.0, {}))
        verdicts = {c["element"]: c["verdict"]
                    for c in third["checks"]}
        self.assertEqual(verdicts["pathing:doors"], "changed")

    def test_settle_waits_then_ready(self):
        class Slow(FakeSurfaces):
            def __init__(self):
                super().__init__()
                self.polls = 0

            def rex_probe(self):
                self.polls += 1
                if self.polls < 3:
                    return ({"server": {"state": "down"},
                             "sessions": [], "config": {}}, "")
                return super().rex_probe()

        surf = Slow()
        ready, waited, states = boot.settle(surf, budget=30,
                                            poll=0)
        self.assertTrue(ready)
        self.assertEqual(states["rex"], "up")

    def test_boot_main_publishes_a_standup(self):
        # The runner end to end against fakes: settle ready,
        # the full run, the standup landed in the state dir
        # with its mem record id backfilled. (The first live
        # unit exercise caught main() misreading
        # load_manifest's (manifest, source) tuple — this
        # test is the fence.)
        record = pathinglib.run_suite(self.surf, write=True)
        run = {"tool": "omarchy-preflight", "home": "/fake",
               "checkedAt": record["checkedAt"],
               "manifestSource": "seed", "items": [],
               "counts": {"PASS": 90},
               "verdict": "READY on every required item",
               "memReceipt": "mem record x"}
        orig = (boot.settle, boot.lib.load_manifest,
                boot.lib.run_checks, pathinglib.Surfaces)
        try:
            boot.settle = lambda surf: (True, 0.1,
                                        {"rex": "up"})
            boot.lib.load_manifest = lambda: (
                {"items": [{"id": "pathing-suite"}]}, "seed")
            boot.lib.run_checks = lambda selected_ids=None: (run, 0)
            pathinglib.Surfaces = lambda: self.surf
            rc = boot.main([])
        finally:
            (boot.settle, boot.lib.load_manifest,
             boot.lib.run_checks, pathinglib.Surfaces) = orig
        self.assertEqual(rc, 0)
        stmt = boot.load_prior_standup()
        self.assertIsNotNone(stmt)
        self.assertEqual(stmt["plugin"], "somacomarchy.preflight")
        self.assertEqual(stmt["post_state"]["overall"],
                         "BOX-GREEN")
        self.assertEqual(stmt["mem_record"], "mem:new")
        with open(boot.standup_log_path()) as fh:
            self.assertEqual(
                len(fh.read().strip().splitlines()), 1)

    def test_settle_expires_and_grades_as_it_stands(self):
        class Down(FakeSurfaces):
            def rex_probe(self):
                return ({"server": {"state": "down"},
                         "sessions": [], "config": {}}, "")

        ready, waited, states = boot.settle(Down(), budget=0,
                                            poll=0)
        self.assertFalse(ready)
        self.assertEqual(states["rex"], "waiting")


if __name__ == "__main__":
    unittest.main()
