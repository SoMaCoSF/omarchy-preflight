#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11064 | somacomarchy.preflight | SoMaCoSF
"""The Witness channel (SOM-DOC-11064): a human-cranked mailbox
between Witness and the on-box Tessera host agent, carried by
ONE file — channel.md at the root of this plugin's repo.

The design (founder, 2026-12-03): the .md is the channel; the
preflight Update press is the transport AND the consent gate.
No daemons, no polling. Witness writes an instruction turn
into channel.md and pushes this repo; the operator's Update
press runs bin/preflight-channel sync, which (a) pushes any
local TESSERA turn the repo does not yet carry (the message
back to Witness), (b) pulls the repo (the new instruction
arrives), and (c) reports the channel state into the update
section's data. The conversation panel's own channel verb
(bin/conversation-channel) injects a landed instruction into
the conversation box and writes the agent's reply back into
the local channel.md as the answering TESSERA turn; the next
Update press carries it home. The loop turns only when the
operator cranks it.

Format (self-describing in the file's own header): turns are
level-2 headings — `## WITNESS W-001 <iso-time>` answered
under `## TESSERA W-001 <iso-time>`. One LIVE instruction at
a time. History stays in the file; a turn is never edited
after the other side has read it — corrections are new turns.

Authentication is repo write access: an instruction is
Witness-authored because only Witness can push a WITNESS turn
to this repo. The loop carries instructions and reports; it
does not widen any gate — a box-changing act an instruction
asks for still rides the operator's own buttons and taps.

This module is the preflight side: parse, state, and the sync
legs. The legs grade honestly: a push the box cannot make
(no credentials, unreachable remote) grades PUSH-BLOCKED with
the git reason, the response stays visible in the local file,
and nothing ever claims a message was sent that was not.

Environment overrides (tests, and the fleet's standing seams):
  PREFLIGHT_CHANNEL_FILE            the local channel.md copy
  PREFLIGHT_CHANNEL_CONVERSATION_VERB
                                    the conversation panel's
                                    channel verb, for the
                                    injection hand-off
"""

import datetime
import json
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import updatelib as ulib  # noqa: E402

TURN_RE = re.compile(
    r"^## (WITNESS|TESSERA) (W-\d{3,}) (\S+)\s*$", re.M)


# ---------------------------------------------------------------- paths

def plugin_dir():
    return ulib.plugin_dir()


def channel_file():
    """The local channel.md: the copy in this plugin's tree —
    the copy the conversation side reads and writes, and the
    copy this verb syncs against the repo."""
    return os.environ.get(
        "PREFLIGHT_CHANNEL_FILE",
        os.path.join(plugin_dir(), "channel.md"))


def channel_clone_dir():
    return os.path.join(ulib.state_dir(), "channel-clone")


def channel_state_path():
    return os.path.join(ulib.state_dir(), "channel-state.json")


# ---------------------------------------------------------------- parsing

def parse_turns(text):
    """The turns of a channel.md, in file order: a list of
    {who, id, ts, body}. Text before the first turn heading
    (the header) is not a turn. A file that does not parse
    yields the turns that did — per-heading tolerant, like
    the fleet's log readers."""
    turns = []
    matches = list(TURN_RE.finditer(text or ""))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) \
            else len(text)
        turns.append({
            "who": m.group(1),
            "id": m.group(2),
            "ts": m.group(3),
            "body": text[m.end():end].strip(),
        })
    return turns


def read_turns(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return parse_turns(fh.read())
    except OSError:
        return None


def turn_keys(turns):
    return {(t["who"], t["id"]) for t in (turns or [])}


def turn_spans(text):
    """[(key, span)] — each turn's raw text (heading through
    the line before the next heading), in file order. Turns
    are only ever carried whole: the sync unions files by
    appending missing spans, never by editing a turn."""
    spans = []
    matches = list(TURN_RE.finditer(text or ""))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) \
            else len(text)
        spans.append(((m.group(1), m.group(2)),
                      text[m.start():end]))
    return spans


def union_append(src_path, dst_path):
    """Append the turns src carries that dst lacks, whole, in
    src's order. Returns the appended keys. Both files keep
    every turn they already had — this is the only way two
    copies of channel.md are ever merged."""
    with open(src_path, encoding="utf-8") as fh:
        src_text = fh.read()
    try:
        with open(dst_path, encoding="utf-8") as fh:
            dst_text = fh.read()
    except OSError:
        dst_text = ""
    have = turn_keys(parse_turns(dst_text))
    appended = []
    with open(dst_path, "a", encoding="utf-8") as fh:
        if dst_text and not dst_text.endswith("\n"):
            fh.write("\n")
        for key, span in turn_spans(src_text):
            if key not in have:
                if not span.endswith("\n"):
                    span += "\n"
                fh.write(span)
                appended.append(key)
    return appended


def channel_state(turns):
    """The channel's standing from its turns alone:
    lastWitnessId / lastTesseraId, the state word
    (awaiting-agent: the newest witness turn is unanswered;
    awaiting-witness: every witness turn is answered;
    empty: no turns yet), and the unanswered witness ids."""
    turns = turns or []
    witness = [t for t in turns if t["who"] == "WITNESS"]
    answered = {t["id"] for t in turns if t["who"] == "TESSERA"}
    unanswered = [t["id"] for t in witness
                  if t["id"] not in answered]
    if not turns:
        state = "empty"
    elif unanswered:
        state = "awaiting-agent"
    else:
        state = "awaiting-witness"
    return {
        "state": state,
        "lastWitnessId": witness[-1]["id"] if witness else None,
        "lastTesseraId": ([t["id"] for t in turns
                           if t["who"] == "TESSERA"] or [None])[-1],
        "unanswered": unanswered,
        "turns": len(turns),
    }


# ---------------------------------------------------------------- git

def _git(args, cwd, timeout=120):
    try:
        out = subprocess.run(["git"] + args, cwd=cwd,
                             capture_output=True, text=True,
                             timeout=timeout)
        return out.returncode, (out.stdout or "") + (out.stderr or "")
    except Exception as exc:
        return 1, str(exc)


def _tail(text, limit=200):
    text = (text or "").strip()
    return text[-limit:] if text else ""


def _commit_if_dirty(clone, message):
    """Commit the clone's channel.md when it differs from HEAD.
    Identity: the repo's own configured user when it has one;
    otherwise a stated local fallback (a box agent's commits
    must name themselves, never impersonate the operator)."""
    rc, out = _git(["status", "--porcelain", "--", "channel.md"],
                   clone)
    if rc != 0:
        return False, "git status failed: %s" % _tail(out)
    if not out.strip():
        return False, ""
    _git(["add", "--", "channel.md"], clone)
    args = ["commit", "--quiet", "-m", message, "--", "channel.md"]
    rc, cfg = _git(["config", "user.name"], clone)
    if rc != 0 or not cfg.strip():
        args = ["-c", "user.name=somacomarchy box agent",
                "-c", "user.email=box-agent@somacomarchy.local"] + args
    rc, out = _git(args, clone)
    if rc != 0:
        return False, "git commit failed: %s" % _tail(out)
    return True, ""


def _ahead_behind(clone):
    """(ahead, behind) of the clone's HEAD vs its upstream,
    after a fetch; (None, None) when either cannot be read."""
    rc, out = _git(["rev-list", "--left-right", "--count",
                    "HEAD...@{upstream}"], clone)
    if rc != 0:
        return None, None
    parts = out.split()
    if len(parts) != 2:
        return None, None
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return None, None


# ---------------------------------------------------------------- status

def status():
    """The local channel standing, no network: the tree copy's
    turns, whether a TESSERA turn exists that the sync clone
    has not committed (unpushed, locally), and the last sync's
    persisted record. The Update section renders this."""
    path = channel_file()
    turns = read_turns(path)
    out = {
        "file": path,
        "present": turns is not None,
    }
    if turns is None:
        out.update({"state": "absent", "lastWitnessId": None,
                    "lastTesseraId": None, "unanswered": [],
                    "turns": 0, "unpushedResponse": False,
                    "reason": "no channel.md at %s" % path})
    else:
        out.update(channel_state(turns))
        # Unpushed: a TESSERA turn the remote does not carry.
        # The local witness of the remote is the sync clone's
        # origin ref (what the last fetch saw); without a
        # clone, any TESSERA turn is unpushed by definition —
        # it has never been synced anywhere.
        tessera_keys = {k for k in turn_keys(turns)
                        if k[0] == "TESSERA"}
        clone = channel_clone_dir()
        remote_keys = None
        if os.path.isdir(os.path.join(clone, ".git")):
            rc, text = _git(["show", "origin/HEAD:channel.md"],
                            clone)
            if rc == 0:
                remote_keys = turn_keys(parse_turns(text))
        if remote_keys is None:
            clone_turns = read_turns(os.path.join(clone,
                                                  "channel.md"))
            remote_keys = turn_keys(clone_turns) \
                if clone_turns is not None else set()
        out["unpushedResponse"] = bool(tessera_keys - remote_keys)
        out["reason"] = None
    out["lastSync"] = ulib.read_json_file(channel_state_path())
    return out


# ---------------------------------------------------------------- sync

def _find_conversation_verb():
    """The conversation panel's channel verb, for the
    injection hand-off after a pull lands a new instruction:
    an explicit override wins outright (set-but-invalid means
    absent, the fleet's discipline); else the sibling plugin
    dir beside this one; else PATH."""
    override = os.environ.get("PREFLIGHT_CHANNEL_CONVERSATION_VERB")
    if override:
        if os.path.isfile(override) and os.access(override, os.X_OK):
            return override
        return None
    sibling = os.path.normpath(os.path.join(
        plugin_dir(), "..", "somacomarchy.conversation", "bin",
        "conversation-channel"))
    if os.path.isfile(sibling) and os.access(sibling, os.X_OK):
        return sibling
    return shutil.which("conversation-channel")


def sync():
    """One crank of the loop. Legs, in the founder's order:
    (a) PUSH — a TESSERA turn the repo does not carry yet is
        committed in the sync clone and pushed (the message
        to Witness). A push the box cannot make grades
        PUSH-BLOCKED with the git reason; the response stays
        in the local file and is never claimed sent.
    (b) PULL — the clone is refreshed from the repo; new
        WITNESS turns land in the local channel.md (when the
        push was blocked, remote turns are union-appended so
        the unpushed response is never overwritten).
    (c) REPORT — the standing is persisted to the state dir's
        channel-state.json and returned.
    Then, when an unanswered witness instruction stands in
    the local file, the conversation side's channel verb is
    invoked best-effort to inject it (its absence is stated,
    never fatal). Returns the typed result dict."""
    result = {"at": datetime.datetime.now(
        datetime.timezone.utc).astimezone().isoformat()}
    local_path = channel_file()
    clone = channel_clone_dir()
    url = ulib.repo_url()

    ok, action, err = ulib.clone_or_pull(url, clone)
    result["clone"] = {"ok": ok, "action": action,
                       "error": err or None}
    if not ok:
        result["push"] = {"grade": "PUSH-BLOCKED",
                          "reason": "the sync clone could not be "
                                    "made (%s)" % err}
        result["pull"] = {"ok": False,
                          "reason": "no clone to pull"}
        return _finish(result, local_path)

    clone_file = os.path.join(clone, "channel.md")
    local_turns = read_turns(local_path)
    clone_turns = read_turns(clone_file)

    # (a) PUSH: the local copy carries turns the clone lacks
    # — on the box those are the agent's TESSERA answers (the
    # conversation side writes only there). Carry them into
    # the clone and commit.
    push = {"grade": "none-needed", "reason": None}
    missing = turn_keys(local_turns) - turn_keys(clone_turns)
    if missing:
        try:
            union_append(local_path, clone_file)
        except OSError as exc:
            push = {"grade": "PUSH-BLOCKED",
                    "reason": "could not stage the local "
                              "channel.md into the sync clone "
                              "(%s)" % exc}
        else:
            committed, cerr = _commit_if_dirty(
                clone, "channel: TESSERA turn(s) from the box "
                       "agent (SOM-DOC-11064 update loop)")
            if cerr:
                push = {"grade": "PUSH-BLOCKED", "reason": cerr}
            elif committed:
                push = {"grade": "pending", "reason": None}
    # Push whenever the clone is ahead of its upstream —
    # this attempt, or a commit an earlier blocked push left.
    _git(["fetch", "--quiet", "origin"], clone)
    ahead, behind = _ahead_behind(clone)
    if push["grade"] != "PUSH-BLOCKED" and ahead:
        rc, out = _git(["push", "--quiet", "origin", "HEAD"], clone,
                       timeout=180)
        if rc == 0:
            push = {"grade": "pushed", "reason": None}
        else:
            push = {"grade": "PUSH-BLOCKED",
                    "reason": "git push failed: %s" % _tail(out)}
    elif push["grade"] == "pending" and ahead == 0:
        # Committed and the upstream already carries it (an
        # earlier push landed; only the local record lagged).
        push = {"grade": "pushed", "reason": None}
    elif push["grade"] == "pending":
        push = {"grade": "PUSH-BLOCKED",
                "reason": "the turn was committed locally but "
                          "the clone's standing against its "
                          "upstream could not be read — not "
                          "claimed sent"}
    result["push"] = push

    # (b) PULL: refresh the clone, then land its turns in the
    # local file.
    pull = {"ok": True, "reason": None, "landed": []}
    ok, action, err = ulib.clone_or_pull(url, clone)
    if not ok:
        pull = {"ok": False,
                "reason": "could not %s the sync clone: %s"
                          % (action, err),
                "landed": []}
    else:
        clone_turns = read_turns(clone_file) or []
        local_turns = read_turns(local_path)
        if local_turns is None:
            try:
                shutil.copyfile(clone_file, local_path)
                pull["landed"] = [t["id"] for t in clone_turns
                                  if t["who"] == "WITNESS"]
            except OSError as exc:
                pull = {"ok": False,
                        "reason": "could not land channel.md "
                                  "locally (%s)" % exc,
                        "landed": []}
        else:
            new_remote = [t for t in clone_turns
                          if (t["who"], t["id"])
                          not in turn_keys(local_turns)]
            if new_remote:
                if push["grade"] in ("pushed", "none-needed"):
                    # The local file holds nothing the clone
                    # lacks: the clone's bytes are the file.
                    try:
                        shutil.copyfile(clone_file, local_path)
                    except OSError as exc:
                        pull = {"ok": False,
                                "reason": "could not land "
                                          "channel.md locally "
                                          "(%s)" % exc,
                                "landed": []}
                else:
                    # Push blocked: union-append the remote
                    # turns after the local ones — no turn is
                    # edited, the unpushed response stays.
                    try:
                        union_append(clone_file, local_path)
                    except OSError as exc:
                        pull = {"ok": False,
                                "reason": "could not append the "
                                          "pulled turns locally "
                                          "(%s)" % exc,
                                "landed": []}
                pull["landed"] = [t["id"] for t in new_remote
                                  if t["who"] == "WITNESS"]
    result["pull"] = pull
    return _finish(result, local_path)


def _finish(result, local_path):
    turns = read_turns(local_path)
    result.update(channel_state(turns))
    result["file"] = local_path
    # The injection hand-off: an unanswered instruction
    # standing in the local file is the conversation side's
    # to inject. Best-effort, stated either way.
    inject = {"ran": False, "reason": None}
    if result["unanswered"]:
        verb = _find_conversation_verb()
        if not verb:
            inject = {"ran": False,
                      "reason": "the conversation panel's "
                                "channel verb was not found — "
                                "the instruction waits in "
                                "channel.md"}
        else:
            try:
                out = subprocess.run([verb, "sync"],
                                     capture_output=True, text=True,
                                     timeout=900)
                text = (out.stdout or "").strip()
                try:
                    data = json.loads(text)
                except ValueError:
                    data = json.loads(text.splitlines()[-1])
                inject = {"ran": True, "result": data}
            except Exception as exc:
                inject = {"ran": False,
                          "reason": "the conversation channel "
                                    "verb failed — %s" % exc}
    result["inject"] = inject
    if inject.get("ran"):
        # The hand-off may have written the answer back into
        # the local file while it ran — re-read before the
        # standing is stated, so the report never lags a
        # crank behind the file it describes.
        result.update(channel_state(read_turns(local_path)))
    try:
        os.makedirs(ulib.state_dir(), exist_ok=True)
        with open(channel_state_path(), "w",
                  encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
            fh.write("\n")
    except OSError:
        pass  # the printed result stands; persistence is best-effort
    return result
