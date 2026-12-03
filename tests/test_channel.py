#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11064 | somacomarchy.preflight | SoMaCoSF
"""Tests for the Witness channel, preflight side
(SOM-DOC-11064): the channel.md parser and state, the status
verb's local standing, and bin/preflight-channel sync against
a scratch bare remote — the push leg (a TESSERA turn rides
home), the pull leg (a new WITNESS turn lands), and the
PUSH-BLOCKED grade (a push the box cannot make is named, the
response stays in the local file, nothing claims it sent).

Run: python3 tests/test_channel.py
(or python3 -m unittest discover -s tests)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
BIN = os.path.join(TREE, "bin")
sys.path.insert(0, BIN)
import channellib as chan  # noqa: E402

HEADER = "# The Witness channel\n\nheader text\n\n---\n\n"
W1 = "## WITNESS W-001 2026-12-03T00:00:00+00:00\n\nDo the thing.\n\n"
T1 = "## TESSERA W-001 2026-12-03T01:00:00+00:00\n\nDone, mostly.\n"
W2 = "## WITNESS W-002 2026-12-03T02:00:00+00:00\n\nNext thing.\n"


def run(argv, env):
    p = subprocess.run(argv, capture_output=True, text=True,
                       env=env)
    return p.returncode, p.stdout, p.stderr


def base_env(extra):
    env = dict(os.environ)
    env.update(extra)
    return env


def git(args, cwd, env):
    rc, out, err = run(["git"] + args, env)
    assert rc == 0, (args, out, err)
    return out


class TestParse(unittest.TestCase):
    def test_turns_and_bodies(self):
        turns = chan.parse_turns(HEADER + W1 + T1)
        self.assertEqual(
            [(t["who"], t["id"]) for t in turns],
            [("WITNESS", "W-001"), ("TESSERA", "W-001")])
        self.assertEqual(turns[0]["body"], "Do the thing.")
        self.assertEqual(turns[1]["ts"],
                         "2026-12-03T01:00:00+00:00")

    def test_state_words(self):
        self.assertEqual(chan.channel_state([])["state"], "empty")
        self.assertEqual(
            chan.channel_state(chan.parse_turns(HEADER + W1))["state"],
            "awaiting-agent")
        st = chan.channel_state(chan.parse_turns(HEADER + W1 + T1))
        self.assertEqual(st["state"], "awaiting-witness")
        self.assertEqual(st["unanswered"], [])
        st = chan.channel_state(
            chan.parse_turns(HEADER + W1 + T1 + W2))
        self.assertEqual(st["state"], "awaiting-agent")
        self.assertEqual(st["unanswered"], ["W-002"])
        self.assertEqual(st["lastWitnessId"], "W-002")

    def test_header_is_not_a_turn(self):
        self.assertEqual(chan.parse_turns(HEADER), [])
        self.assertEqual(chan.parse_turns(""), [])
        self.assertEqual(chan.parse_turns(None), [])


class SyncCase(unittest.TestCase):
    """A scratch world: a working repo (Witness's side), a
    bare remote both sides push/pull, a local channel.md (the
    box's tree copy), and a preflight state dir."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="preflight-channel-")
        self.env0 = base_env({})
        self.work = os.path.join(self.tmp, "work")
        self.bare = os.path.join(self.tmp, "remote.git")
        self.local = os.path.join(self.tmp, "tree", "channel.md")
        self.state = os.path.join(self.tmp, "state")
        os.makedirs(os.path.dirname(self.local))
        os.makedirs(self.work)
        git(["init", "--quiet", self.work], self.tmp, self.env0)
        git(["-C", self.work, "config", "user.email", "w@t"],
            self.tmp, self.env0)
        git(["-C", self.work, "config", "user.name", "witness"],
            self.tmp, self.env0)
        with open(os.path.join(self.work, "manifest.json"),
                  "w") as fh:
            json.dump({"id": "somacomarchy.preflight",
                       "version": "0.0.0"}, fh)
        self.write_remote(HEADER + W1)
        git(["clone", "--quiet", "--bare", self.work, self.bare],
            self.tmp, self.env0)
        with open(self.local, "w") as fh:
            fh.write(HEADER + W1)

    def tearDown(self):
        for root, dirs, _files in os.walk(self.tmp):
            for d in dirs:
                try:
                    os.chmod(os.path.join(root, d), 0o755)
                except OSError:
                    pass
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write_remote(self, text):
        with open(os.path.join(self.work, "channel.md"),
                  "w") as fh:
            fh.write(text)
        git(["-C", self.work, "add", "-A"], self.tmp, self.env0)
        git(["-C", self.work, "commit", "--quiet", "-m", "turn"],
            self.tmp, self.env0)

    def push_remote(self):
        git(["-C", self.work, "push", "--quiet", self.bare, "HEAD"],
            self.tmp, self.env0)

    def env(self):
        return base_env({
            "PREFLIGHT_STATE_DIR": self.state,
            "PREFLIGHT_REPO_URL": self.bare,
            "PREFLIGHT_CHANNEL_FILE": self.local,
            # Set-but-invalid: the injection hand-off grades
            # absent in these tests, stated, never fatal.
            "PREFLIGHT_CHANNEL_CONVERSATION_VERB":
                os.path.join(self.tmp, "no-such-verb"),
        })

    def sync(self):
        rc, out, err = run([os.path.join(BIN, "preflight-channel"),
                            "sync"], self.env())
        self.assertEqual(rc, 0, err)
        return json.loads(out)

    def remote_channel(self):
        probe = os.path.join(self.tmp, "probe-clone")
        if os.path.exists(probe):
            shutil.rmtree(probe)
        git(["clone", "--quiet", self.bare, probe], self.tmp,
            self.env0)
        with open(os.path.join(probe, "channel.md")) as fh:
            return fh.read()


class TestSyncLegs(SyncCase):
    def test_pull_lands_new_instruction(self):
        self.write_remote(HEADER + W1 + W2)
        self.push_remote()
        out = self.sync()
        self.assertEqual(out["pull"]["landed"], ["W-002"])
        self.assertEqual(out["state"], "awaiting-agent")
        self.assertEqual(out["lastWitnessId"], "W-002")
        with open(self.local) as fh:
            self.assertIn("W-002", fh.read())
        # The injection hand-off was attempted and its
        # absence stated (the override names no real verb).
        self.assertFalse(out["inject"]["ran"])
        self.assertIn("not found", out["inject"]["reason"])
        # The report persisted for the Update section.
        saved = json.load(open(os.path.join(
            self.state, "channel-state.json")))
        self.assertEqual(saved["lastWitnessId"], "W-002")

    def test_push_carries_the_answer_home(self):
        with open(self.local, "a") as fh:
            fh.write(T1)
        out = self.sync()
        self.assertEqual(out["push"]["grade"], "pushed")
        self.assertEqual(out["state"], "awaiting-witness")
        remote = self.remote_channel()
        self.assertIn("## TESSERA W-001", remote)
        self.assertIn("Done, mostly.", remote)

    def test_push_blocked_grades_and_keeps_the_reply(self):
        # A first sync creates the sync clone; then the
        # clone's push target is broken (the local shape of
        # a push the box cannot make — no credentials, a
        # refused remote) while pulls still work.
        self.sync()
        clone = os.path.join(self.state, "channel-clone")
        git(["-C", clone, "config", "remote.origin.pushurl",
             os.path.join(self.tmp, "no-such-remote.git")],
            self.tmp, self.env0)
        with open(self.local, "a") as fh:
            fh.write(T1)
        out = self.sync()
        self.assertEqual(out["push"]["grade"], "PUSH-BLOCKED")
        self.assertTrue(out["push"]["reason"])
        # Nothing claimed sent: the remote does not carry it,
        # and the reply is still in the local file.
        with open(self.local) as fh:
            self.assertIn("## TESSERA W-001", fh.read())
        status = json.loads(run(
            [os.path.join(BIN, "preflight-channel"), "status"],
            self.env())[1])
        self.assertTrue(status["unpushedResponse"])
        self.assertEqual(status["state"], "awaiting-witness")

    def test_union_never_drops_a_turn(self):
        # The box answered W-001 locally; Witness meanwhile
        # pushed W-002. One sync must carry the answer home
        # AND land W-002 — neither turn is lost.
        with open(self.local, "a") as fh:
            fh.write(T1)
        self.write_remote(HEADER + W1 + W2)
        self.push_remote()
        out = self.sync()
        self.assertEqual(out["push"]["grade"], "pushed")
        self.assertEqual(out["pull"]["landed"], ["W-002"])
        remote = self.remote_channel()
        for marker in ("## WITNESS W-001", "## TESSERA W-001",
                       "## WITNESS W-002"):
            self.assertIn(marker, remote)
        with open(self.local) as fh:
            local = fh.read()
        for marker in ("## TESSERA W-001", "## WITNESS W-002"):
            self.assertIn(marker, local)


class TestStatus(SyncCase):
    def test_status_local_standing(self):
        rc, out, _ = run([os.path.join(BIN, "preflight-channel"),
                          "status"], self.env())
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertTrue(data["present"])
        self.assertEqual(data["state"], "awaiting-agent")
        self.assertEqual(data["lastWitnessId"], "W-001")
        self.assertFalse(data["unpushedResponse"])

    def test_status_absent_file(self):
        os.remove(self.local)
        rc, out, _ = run([os.path.join(BIN, "preflight-channel"),
                          "status"], self.env())
        data = json.loads(out)
        self.assertFalse(data["present"])
        self.assertEqual(data["state"], "absent")


if __name__ == "__main__":
    unittest.main()
