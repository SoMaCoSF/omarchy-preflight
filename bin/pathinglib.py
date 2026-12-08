#!/usr/bin/env python3
"""The pathing suite (SOM-DOC-11144): Preflight's cross-box
end-to-end check group. Seven legs, eight graded lines — the
tailnet legs, the Rex server side of the cross-box attach, the
Windows-originated attach itself (CLIENT-ONLY by construction:
the box cannot run it, and the grade never pretends otherwise),
the portal doors, the model lane, the through-Rex-to-the-model
path, the standup/logging witness, and the panel summon path.

Grades: PASS / FAIL / CLIENT-ONLY / UNAVAILABLE. UNAVAILABLE
means the surface a leg grades is not installed or cannot be
run from here; Preflight renders it UNKNOWN with the reason,
and the standalone scorecard prints it as itself. No leg is
ever silently dropped, and no leg the box cannot run is faked
as a pass.

The suite is an exercise group, the one deliberate exception
to Preflight's read-only rule: leg 5 and leg 7 create their
own probe Rex session, exercise it, destroy it, and verify
the session count returns to the pre-leg baseline. The
keepalive session is never written to. The LAN door's key is
fetched at run time through web-ctl and never printed, stored
or carried in any receipt — receipts carry status codes only.

Every run persists its scorecard to the preflight state dir
(pathing-last.json + pathing-runs.jsonl), carries a compare
block against the previous stored scorecard (the reboot
scorecard: changed legs named, unchanged legs counted), and
writes the record to imbuuid-mem as kind "pathing" (registered
through mem-kind, per the 11142 precedent).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflightlib as lib  # noqa: E402

STAMP = "SOM-DOC-11144"
PLUGIN_ID = "somacomarchy.preflight"
PATHING_KIND = "pathing"
PATHING_KIND_DESC = ("Pathing scorecards: cross-box end-to-end "
                     "leg grades from Preflight (SOM-DOC-11144)")
GRADES = ("PASS", "FAIL", "CLIENT-ONLY", "UNAVAILABLE")

ASK_PROMPT = "Say the word ping."
ASK_TIMEOUT = 180
SCREEN_POLL = 2.0
KEEPALIVE_LABEL = "witness-keepalive"
PROBE_LABEL = "pathing-probe"
WINDOWS_ATTACH_RECEIPT = (
    "founder-reported 2026-12-07: rex -S omen-02 ls on OMEN-01 "
    "listed witness-keepalive (the Windows Rex attach, seen "
    "from the client side)")
SUMMON_CANDIDATES = (
    ("somacomarchy.preflight", "Preflight"),
    ("somacomarchy.widgets", "Widgets"),
)

# Leg inventory, in run order: (leg id, row label).
LEGS = (
    ("tailnet", "Tailnet legs (OS + Rex device)"),
    ("rex-server", "Rex server readiness (cross-box server side)"),
    ("windows-attach", "Windows attach (OMEN-01 to OMEN-02)"),
    ("doors", "Portal doors (loopback, Serve, LAN)"),
    ("model-lane", "Model lane (serve + ask round trip)"),
    ("rex-model", "Through Rex to the model"),
    ("witness", "Standup + logging witness"),
    ("summon", "Panel summon path (via Rex terminal)"),
)


def now_iso():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def _short(text, limit=300):
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit - 1] + "…"


# ----------------------------------------------------------------
# Surfaces: every outside read goes through here, so tests can
# substitute fakes and the legs stay pure grading logic. Verb
# paths resolve from the installed plugins dir, with PATHING_*
# env seams for tests — the same discovery rule preflightlib
# uses for mem_add_path, never a source-tree fallback.
# ----------------------------------------------------------------

def _plugin_bin(plugin, name, env_key):
    override = os.environ.get(env_key)
    if override:
        return override
    path = os.path.join(lib.plugins_dir(), plugin, "bin", name)
    return path if os.path.isfile(path) else None


class Surfaces:
    def __init__(self):
        self._rex_probe_cache = None
        self._tailscale_cache = None

    # -- process plumbing --------------------------------------
    def run_json(self, argv, timeout=30):
        """Run argv; return (rc, parsed-json-or-None, raw-out)."""
        if not argv or not argv[0]:
            return None, None, ""
        try:
            proc = subprocess.run(
                argv, capture_output=True, text=True,
                timeout=timeout)
        except (OSError, subprocess.SubprocessError):
            return None, None, ""
        raw = proc.stdout or ""
        try:
            return proc.returncode, json.loads(raw), raw
        except ValueError:
            return proc.returncode, None, raw

    def run_text(self, argv, timeout=30, env=None):
        if not argv or not argv[0]:
            return None, ""
        try:
            proc = subprocess.run(
                argv, capture_output=True, text=True,
                timeout=timeout, env=env)
        except (OSError, subprocess.SubprocessError):
            return None, ""
        return proc.returncode, proc.stdout or ""

    # -- verb paths ---------------------------------------------
    def rex_probe_path(self):
        return _plugin_bin("somacomarchy.rex", "rex-probe",
                           "PATHING_REX_PROBE")

    def rex_act_path(self):
        return _plugin_bin("somacomarchy.rex", "rex-act",
                           "PATHING_REX_ACT")

    def web_ctl_path(self):
        return _plugin_bin("somacomarchy.web", "web-ctl",
                           "PATHING_WEB_CTL")

    def ask_path(self):
        return _plugin_bin("somacomarchy.conversation",
                           "conversation-ask",
                           "PATHING_CONVERSATION_ASK")

    def mem_tail_path(self):
        return _plugin_bin("somacomarchy.imbuuid-mem", "mem-tail",
                           "PATHING_MEM_TAIL")

    def mem_kind_path(self):
        return _plugin_bin("somacomarchy.imbuuid-mem", "mem-kind",
                           "PATHING_MEM_KIND")

    def mem_add_path(self):
        override = os.environ.get("PATHING_MEM_ADD")
        if override:
            return override
        return lib.mem_add_path()

    # -- rex ------------------------------------------------------
    def rex_probe(self):
        if self._rex_probe_cache is None:
            path = self.rex_probe_path()
            if not path:
                self._rex_probe_cache = (None, "rex-probe absent")
            else:
                rc, data, _ = self.run_json([path], timeout=30)
                if isinstance(data, dict):
                    self._rex_probe_cache = (data, "")
                else:
                    self._rex_probe_cache = (
                        None, "rex-probe did not answer (rc %s)" % rc)
        return self._rex_probe_cache

    def rex_act(self, args, timeout=60):
        path = self.rex_act_path()
        if not path:
            return None, None, "rex-act absent"
        rc, data, raw = self.run_json([path] + list(args),
                                      timeout=timeout)
        return rc, data, raw

    def rex_sessions(self):
        """Live session list through rex-act (post-exercise
        verification reads this, not the probe cache)."""
        rc, data, _ = self.rex_act(["sessions"], timeout=30)
        if isinstance(data, dict):
            return data.get("sessions") or []
        return None

    # -- tailscale -------------------------------------------------
    def tailscale_status(self):
        if self._tailscale_cache is None:
            exe = shutil.which("tailscale")
            if not exe:
                self._tailscale_cache = (None, "tailscale CLI absent")
            else:
                rc, data, _ = self.run_json(
                    [exe, "status", "--json"], timeout=20)
                if isinstance(data, dict):
                    self._tailscale_cache = (data, "")
                else:
                    self._tailscale_cache = (
                        None, "tailscale status did not answer")
        return self._tailscale_cache

    def tailscale_serve(self):
        exe = shutil.which("tailscale")
        if not exe:
            return None, "tailscale CLI absent"
        rc, data, _ = self.run_json(
            [exe, "serve", "status", "--json"], timeout=20)
        if isinstance(data, dict):
            return data, ""
        return None, "tailscale serve status did not answer"

    # -- web -------------------------------------------------------
    def web_status(self):
        path = self.web_ctl_path()
        if not path:
            return None, "web-ctl absent"
        rc, data, _ = self.run_json([path, "status"], timeout=20)
        if isinstance(data, dict):
            return data, ""
        return None, "web-ctl status did not answer (rc %s)" % rc

    def web_lan_url(self):
        path = self.web_ctl_path()
        if not path:
            return None
        rc, out = self.run_text([path, "lan-url"], timeout=20)
        url = (out or "").strip()
        return url if url.startswith("http") else None

    # -- http ------------------------------------------------------
    def http_status(self, url, timeout=15):
        """Status code only; body discarded, redirects not
        followed (a door's own answer is the grade)."""
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, hdrs,
                                 newurl):
                return None
        opener = urllib.request.build_opener(NoRedirect)
        req = urllib.request.Request(
            url, headers={"User-Agent": "preflight-pathing"})
        try:
            with opener.open(req, timeout=timeout) as resp:
                resp.read(64)
                return resp.status
        except urllib.error.HTTPError as exc:
            return exc.code
        except Exception:
            return None

    def http_json(self, url, timeout=15):
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "preflight-pathing"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8",
                                                     "replace"))
        except Exception:
            return None

    # -- tessera serve ---------------------------------------------
    def tessera_port(self):
        port_file = os.path.join(
            lib.path_tokens()["$TESSERA_STATE"], "port")
        try:
            with open(port_file) as fh:
                return int(fh.read().strip())
        except (OSError, ValueError):
            return None

    def serve_launch(self):
        path = os.path.join(
            lib.path_tokens()["$TESSERA_STATE"], "serve-launch.json")
        try:
            with open(path) as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None

    # -- conversation ------------------------------------------------
    def ask(self, prompt, timeout=ASK_TIMEOUT):
        """One conversation-ask round trip. Returns
        (done-event-dict, why) — done is None when the lane did
        not complete."""
        path = self.ask_path()
        if not path:
            return None, "conversation-ask absent"
        try:
            proc = subprocess.run(
                [path, prompt], capture_output=True, text=True,
                timeout=timeout)
        except subprocess.TimeoutExpired:
            return None, "conversation-ask timed out after %ds" % timeout
        except OSError:
            return None, "conversation-ask did not run"
        done = None
        error = None
        for line in (proc.stdout or "").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("event") == "done":
                done = event
            elif event.get("event") == "error":
                error = event
        if done is not None:
            return done, ""
        if error is not None:
            return None, "ask error: %s" % _short(
                error.get("message") or error.get("error") or error)
        return None, "ask produced no done event (rc %s)" % proc.returncode

    # -- mem ---------------------------------------------------------
    def mem_tail(self, kind, count=50):
        path = self.mem_tail_path()
        if not path:
            return None, "mem-tail absent"
        rc, data, _ = self.run_json(
            [path, str(count), "--kind", kind], timeout=30)
        if isinstance(data, dict):
            return data.get("records") or [], ""
        return None, "mem-tail did not answer (rc %s)" % rc

    def mem_kinds(self):
        path = self.mem_kind_path()
        if not path:
            return None
        rc, data, _ = self.run_json([path, "list"], timeout=30)
        if isinstance(data, dict):
            return [k.get("name") for k in data.get("kinds") or []]
        return None

    def mem_kind_add(self, name, description):
        path = self.mem_kind_path()
        if not path:
            return False
        rc, _, _ = self.run_text([path, "add", name, description],
                                 timeout=30)
        return rc == 0

    def mem_add(self, kind, source, summary, body):
        """(ok, receipt-line). Mirrors preflightlib's mem rule:
        an absent mem is a stated absence, never a failure of
        the suite itself."""
        path = self.mem_add_path()
        if not path:
            return False, "mem-add absent — record not written"
        argv = [path, "--kind", kind, "--source", source,
                "--summary", summary]
        if body is not None:
            argv += ["--body", body]
        try:
            proc = subprocess.run(argv, capture_output=True,
                                  text=True, timeout=60)
        except (OSError, subprocess.SubprocessError) as exc:
            return False, "mem-add did not run: %s" % exc
        out = (proc.stdout or "").strip()
        if proc.returncode != 0:
            return False, "mem-add rc %s: %s" % (
                proc.returncode, _short(proc.stderr or out))
        record_id = ""
        try:
            record_id = json.loads(out).get("id") or ""
        except ValueError:
            pass
        return True, ("mem record %s" % record_id) if record_id \
            else "mem record written"

    # -- files / compositor ------------------------------------------
    def read_file(self, path):
        try:
            with open(path) as fh:
                return fh.read()
        except OSError:
            return None

    def rex_receipts_path(self):
        return os.path.join(lib.state_root(), "rex",
                            "receipts.jsonl")

    def hypr_env(self):
        env = dict(os.environ)
        xdg = env.get("XDG_RUNTIME_DIR") or "/run/user/%d" % os.getuid()
        env["XDG_RUNTIME_DIR"] = xdg
        if not env.get("HYPRLAND_INSTANCE_SIGNATURE"):
            hypr_dir = os.path.join(xdg, "hypr")
            try:
                entries = sorted(os.listdir(hypr_dir))
            except OSError:
                entries = []
            if entries:
                env["HYPRLAND_INSTANCE_SIGNATURE"] = entries[0]
        return env

    def hypr_clients(self):
        exe = shutil.which("hyprctl")
        if not exe:
            return None, "hyprctl absent"
        rc, out = self.run_text([exe, "-j", "clients"], timeout=20,
                                env=self.hypr_env())
        try:
            data = json.loads(out)
        except ValueError:
            return None, "hyprctl clients did not answer (rc %s)" % rc
        if not isinstance(data, list):
            return None, "hyprctl clients answered a non-list"
        return data, ""


# ----------------------------------------------------------------
# Leg helpers
# ----------------------------------------------------------------

def _leg(leg_id, grade, receipt, remedy=""):
    label = dict(LEGS)[leg_id]
    return {"leg": leg_id, "label": label, "grade": grade,
            "receipt": receipt, "remedy": remedy}


def _sessions_named(sessions, label):
    return [s for s in sessions or []
            if (s.get("label") or "") == label]


def _probe_sessions(probe):
    return (probe or {}).get("sessions") or []


# ----------------------------------------------------------------
# The legs
# ----------------------------------------------------------------

def leg_tailnet(surf):
    ts, ts_why = surf.tailscale_status()
    probe, probe_why = surf.rex_probe()
    if ts is None or probe is None:
        # A surface that is not installed or cannot run makes
        # the leg ungradable from here — UNAVAILABLE, not a
        # failure of a path that was never read.
        missing = []
        if ts is None:
            missing.append("OS tailnet unread: %s" % ts_why)
        if probe is None:
            missing.append("rex leg unread: %s" % probe_why)
        return _leg("tailnet", "UNAVAILABLE", "; ".join(missing))
    parts = []
    bad = []
    self_node = ts.get("Self") or {}
    state = ts.get("BackendState")
    online = self_node.get("Online")
    dns = (self_node.get("DNSName") or "?").rstrip(".")
    if state == "Running" and online:
        parts.append("OS node %s online (BackendState %s)"
                     % (dns, state))
    else:
        bad.append("OS node %s BackendState %s, Online %s"
                   % (dns, state, online))
    rex_ts = (probe.get("config") or {}).get("tailscale") or {}
    state = rex_ts.get("state")
    dns = rex_ts.get("dns_name") or "?"
    if state == "running":
        parts.append("rex device %s running" % dns)
    else:
        bad.append("rex device %s state %s" % (dns, state))
    if bad:
        return _leg("tailnet", "FAIL", "; ".join(parts + bad),
                    "Bring the named tailnet leg up (OS: tailscale "
                    "up; Rex device: the Rex plugin's Tailscale "
                    "restore, rex-act ts-enable).")
    return _leg("tailnet", "PASS", "; ".join(parts))


def leg_rex_server(surf):
    probe, why = surf.rex_probe()
    if probe is None:
        return _leg("rex-server", "UNAVAILABLE", why)
    server = probe.get("server") or {}
    rex_ts = (probe.get("config") or {}).get("tailscale") or {}
    keepalive = _sessions_named(_probe_sessions(probe),
                                KEEPALIVE_LABEL)
    parts = []
    bad = []
    if server.get("state") == "up":
        version = server.get("version")
        if isinstance(version, dict):
            version = version.get("rex_version") or "?"
        parts.append("server up (rex %s)" % (version or "?"))
    else:
        bad.append("server state %s" % server.get("state"))
    if rex_ts.get("state") == "running" and \
            rex_ts.get("https_state") == "available":
        parts.append("tailscale leg running, HTTPS available")
    else:
        bad.append("tailscale leg %s, HTTPS %s"
                   % (rex_ts.get("state"), rex_ts.get("https_state")))
    if keepalive:
        parts.append("keepalive session present (%s)"
                     % keepalive[0].get("session_id"))
    else:
        bad.append("keepalive session %s not present"
                   % KEEPALIVE_LABEL)
    if bad:
        return _leg("rex-server", "FAIL", "; ".join(parts + bad),
                    "The cross-box server side is not standing: "
                    "see the Rex plugin's own probe and standup.")
    return _leg("rex-server", "PASS", "; ".join(parts))


def leg_windows_attach(surf):
    # By construction: the attach originates on the Windows
    # client. The box grades the server side in leg rex-server;
    # this leg is the client side, graded CLIENT-ONLY with the
    # founder's receipt — never faked as a pass.
    return _leg("windows-attach", "CLIENT-ONLY",
                WINDOWS_ATTACH_RECEIPT)


def leg_doors(surf):
    status, why = surf.web_status()
    if status is None:
        return _leg("doors", "UNAVAILABLE", why)
    if not status.get("running"):
        return _leg("doors", "FAIL",
                    "web portal not running (web-ctl status)",
                    "Start the portal through the web plugin's "
                    "own verb (web-ctl start).")
    port = status.get("port") or 8797
    codes = {}
    codes["loopback"] = surf.http_status(
        "http://127.0.0.1:%d/" % port)
    ts, _ = surf.tailscale_status()
    dns = (((ts or {}).get("Self") or {}).get("DNSName")
           or "").rstrip(".")
    serve, serve_why = surf.tailscale_serve()
    if dns and serve:
        codes["serve-door"] = surf.http_status("https://%s/" % dns)
    lan_ip = status.get("lanAddress")
    if lan_ip:
        codes["lan-no-key"] = surf.http_status(
            "http://%s:%d/" % (lan_ip, port))
        key_url = surf.web_lan_url()
        if key_url:
            codes["lan-with-key"] = surf.http_status(key_url)
    expect = {"loopback": 200, "serve-door": 200,
              "lan-no-key": 403, "lan-with-key": 200}
    parts = []
    bad = []
    for name in ("loopback", "serve-door", "lan-no-key",
                 "lan-with-key"):
        if name not in codes:
            if name == "serve-door":
                bad.append("serve door unread (%s)"
                           % (serve_why or "no OS DNS name"))
            elif name == "lan-with-key":
                bad.append("lan-url did not answer")
            continue
        parts.append("%s %s" % (name, codes[name]))
        if codes[name] != expect[name]:
            bad.append("%s answered %s, expected %s"
                       % (name, codes[name], expect[name]))
    receipt = "doors: " + " · ".join(parts)
    if bad:
        return _leg("doors", "FAIL",
                    receipt + " — " + "; ".join(bad),
                    "A portal door is not answering as graded: "
                    "see the web plugin's status and the "
                    "Tailscale Serve mapping.")
    return _leg("doors", "PASS", receipt)


def _models_grade(surf):
    """Shared by legs 4 and 5's expectations. Returns
    (ok, receipt-fragment, why-unavailable)."""
    port = surf.tessera_port()
    if not port:
        return None, "", "tessera serve port file absent"
    data = surf.http_json("http://127.0.0.1:%d/v1/models" % port)
    if not isinstance(data, dict) or not data.get("data"):
        return False, "", ("serve on port %d did not answer "
                           "/v1/models with a model list" % port)
    model = data["data"][0]
    launch = surf.serve_launch() or {}
    settings = launch.get("settings") or {}
    bits = ["serve port %d" % port,
            "model %s" % (model.get("id") or "?")]
    window = model.get("max_model_len")
    if window is not None:
        bits.append("window %s" % window)
    recipe = launch.get("recipe")
    if recipe:
        bits.append("recipe %s" % recipe)
    if settings.get("serveCtx") and window and \
            int(settings["serveCtx"]) != int(window):
        return False, "", ("window mismatch: serve reports %s, "
                           "serve-launch records %s"
                           % (window, settings["serveCtx"]))
    return True, "; ".join(bits), ""


def leg_model_lane(surf):
    if not surf.ask_path():
        ok, frag, why = _models_grade(surf)
        if ok is None:
            return _leg("model-lane", "UNAVAILABLE", why)
        return _leg("model-lane", "UNAVAILABLE",
                    "conversation-ask absent (models: %s)"
                    % (frag or why))
    ok, frag, why = _models_grade(surf)
    if ok is None:
        return _leg("model-lane", "UNAVAILABLE", why)
    if not ok:
        return _leg("model-lane", "FAIL", why,
                    "The tesserax serve is not answering as "
                    "launched: see the tessera plugin's probe.")
    done, ask_why = surf.ask(ASK_PROMPT)
    if done is None:
        return _leg("model-lane", "FAIL",
                    "%s; ask round trip failed: %s" % (frag, ask_why),
                    "The model lane did not complete an ask: see "
                    "the conversation plugin's probe.")
    reply = (done.get("reply") or "").strip()
    if not reply:
        return _leg("model-lane", "FAIL",
                    "%s; ask returned an empty reply" % frag,
                    "The model lane answered empty: see the "
                    "conversation plugin's probe.")
    return _leg("model-lane", "PASS",
                "%s; ask round trip returned (%d chars, finish %s)"
                % (frag, len(reply), done.get("finish") or "?"))


def _rex_session_exercise(surf, work):
    """Create a probe session, run work(sid, block_id), destroy
    the session in all paths, verify the count is restored.
    Returns (work_result, problem-or-"")."""
    before = surf.rex_sessions()
    if before is None:
        return None, "rex-act sessions did not answer"
    rc, created, raw = surf.rex_act(["create-session", PROBE_LABEL],
                                    timeout=30)
    sid = (created or {}).get("session_id")
    if not sid:
        return None, "probe session was not created (rc %s)" % rc
    block_id = None
    windows = (created or {}).get("initial_windows") or []
    if windows:
        blocks = windows[0].get("block_ids") or []
        block_id = blocks[0] if blocks else None
    problem = ""
    outcome = None
    try:
        if not block_id:
            problem = "probe session has no terminal block"
        else:
            outcome = work(sid, block_id)
    finally:
        drc, _, _ = surf.rex_act(["destroy-session", sid],
                                 timeout=30)
        if drc != 0:
            problem = (problem + "; " if problem else "") + \
                "probe session %s was NOT destroyed (rc %s)" % (sid, drc)
    after = surf.rex_sessions()
    if after is not None and len(after) != len(before):
        problem = (problem + "; " if problem else "") + \
            "session count %d after the exercise, baseline %d" \
            % (len(after), len(before))
    keepalive = _sessions_named(after, KEEPALIVE_LABEL)
    if after is not None and before and \
            _sessions_named(before, KEEPALIVE_LABEL) and \
            not keepalive:
        problem = (problem + "; " if problem else "") + \
            "keepalive session missing after the exercise"
    return (outcome, sid), problem


def _screen_until(surf, sid, block_id, needle, deadline_s):
    deadline = time.time() + deadline_s
    content = ""
    while time.time() < deadline:
        rc, data, _ = surf.rex_act(["screen", sid, block_id],
                                   timeout=30)
        content = (data or {}).get("content") or ""
        if needle in content:
            return content, True
        time.sleep(SCREEN_POLL)
    return content, False


def leg_rex_model(surf):
    if not surf.rex_act_path():
        return _leg("rex-model", "UNAVAILABLE", "rex-act absent")
    ask = surf.ask_path()
    if not ask:
        return _leg("rex-model", "UNAVAILABLE",
                    "conversation-ask absent")
    nonce = uuid.uuid4().hex[:10]
    out_path = "/tmp/preflight-pathing-%s.jsonl" % nonce
    sentinel = "PATHING_END_%s" % nonce
    command = ("%s '%s' > %s 2>&1; echo %s\n"
               % (ask, ASK_PROMPT, out_path, sentinel))
    # The output file is the ground truth, polled directly: the
    # terminal echoes the written command line, sentinel and
    # all, the moment it is typed — a screen match for the
    # sentinel can fire before the ask has even started (the
    # first live run read the file mid-ask and found no done
    # event). The screen is consulted only to distinguish
    # "finished without a done event" from "never finished".
    sentinel_line = re.compile(r"(?m)^%s\s*$" % sentinel)

    def ask_events():
        done = None
        error = None
        text = surf.read_file(out_path)
        for line in (text or "").splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("event") == "done":
                done = event
            elif event.get("event") == "error":
                error = event
        return done, error

    def work(sid, block_id):
        rc, _, _ = surf.rex_act(["write", sid, block_id, command],
                                timeout=30)
        if rc != 0:
            return {"problem": "write to the probe terminal "
                               "failed (rc %s)" % rc}
        deadline = time.time() + ASK_TIMEOUT + 60
        done = None
        error = None
        while time.time() < deadline:
            done, error = ask_events()
            if done is not None or error is not None:
                break
            time.sleep(SCREEN_POLL)
        if error is not None and done is None:
            return {"problem": "the ask inside the Rex terminal "
                               "errored: %s" % _short(
                                   error.get("message")
                                   or error.get("error") or error)}
        if done is None:
            rc2, data, _ = surf.rex_act(["screen", sid, block_id],
                                        timeout=30)
            content = (data or {}).get("content") or ""
            if sentinel_line.search(content):
                return {"problem": "the ask inside the Rex "
                                   "terminal finished (sentinel "
                                   "seen) but its output holds "
                                   "no done event"}
            return {"problem": "the ask inside the Rex terminal "
                               "did not finish within %ds"
                               % (ASK_TIMEOUT + 60)}
        reply = (done.get("reply") or "").strip()
        if not reply:
            return {"problem": "the ask inside the Rex terminal "
                               "returned an empty reply"}
        return {"reply_len": len(reply),
                "finish": done.get("finish") or "?"}

    outcome, problem = _rex_session_exercise(surf, work)
    try:
        os.unlink(out_path)
    except OSError:
        pass
    if outcome is None:
        return _leg("rex-model", "FAIL" if "NOT destroyed" in problem
                    or "count" in problem else "UNAVAILABLE",
                    problem or "the exercise did not run")
    result, sid = outcome
    if problem:
        return _leg("rex-model", "FAIL",
                    "exercise ran in session %s but: %s"
                    % (sid, problem),
                    "A probe session was left behind or the "
                    "session set changed: destroy it through "
                    "rex-act and re-run.")
    if result.get("problem"):
        return _leg("rex-model", "FAIL",
                    "session %s: %s" % (sid, result["problem"]),
                    "The Rex terminal path to the model lane "
                    "broke: see the named step.")
    return _leg("rex-model", "PASS",
                "probe session %s: ask ran inside its terminal "
                "block, reply read back (%d chars, finish %s), "
                "session destroyed, count restored"
                % (sid, result["reply_len"], result["finish"]))


def leg_witness(surf):
    records, why = surf.mem_tail("standup", 50)
    if records is None:
        return _leg("witness", "UNAVAILABLE", why)
    by_plugin = {}
    for record in records:
        source = record.get("source") or ""
        if source and source not in by_plugin:
            by_plugin[source] = record
    parts = []
    bad = []
    for plugin in ("somacomarchy.rex", "somacomarchy.tessera"):
        record = by_plugin.get(plugin)
        if record:
            parts.append("%s standup %s (%s)"
                         % (plugin, record.get("id") or "?",
                            record.get("ts") or "?"))
        else:
            bad.append("no standup record for %s" % plugin)
    receipts = surf.rex_receipts_path()
    text = surf.read_file(receipts)
    if text is None:
        bad.append("rex receipts log absent (%s)" % receipts)
    else:
        lines = [ln for ln in text.splitlines() if ln.strip()]
        tail = lines[-50:]
        parsed = 0
        for line in tail:
            try:
                json.loads(line)
                parsed += 1
            except ValueError:
                pass
        if parsed == len(tail):
            parts.append("rex receipts parse (%d/%d tail lines)"
                         % (parsed, len(tail)))
        else:
            bad.append("rex receipts tail parses %d/%d lines"
                       % (parsed, len(tail)))
    if bad:
        return _leg("witness", "FAIL", "; ".join(parts + bad),
                    "The restart witness is not fully scaffolded: "
                    "a reboot test would lean on the named gap.")
    return _leg("witness", "PASS", "; ".join(parts))


def _panel_open(clients, title):
    for client in clients or []:
        if (client.get("class") or "").startswith("org.quickshell") \
                and (client.get("title") or "") == title:
            return True
    return False


def leg_summon(surf):
    if not surf.rex_act_path():
        return _leg("summon", "UNAVAILABLE", "rex-act absent")
    clients, why = surf.hypr_clients()
    if clients is None:
        return _leg("summon", "UNAVAILABLE", why)
    target = None
    restore = False
    for pid, title in SUMMON_CANDIDATES:
        if not _panel_open(clients, title):
            target = (pid, title)
            break
    if target is None:
        target = SUMMON_CANDIDATES[0]
        restore = True
    pid, title = target
    shell = ("OMARCHY_PATH=/usr/share/omarchy "
             "WAYLAND_DISPLAY=wayland-1 omarchy-shell shell ")

    def witnessed(want_open, deadline_s=30):
        deadline = time.time() + deadline_s
        while time.time() < deadline:
            now, _ = surf.hypr_clients()
            if now is not None and _panel_open(now, title) == want_open:
                return True
            time.sleep(1.0)
        return False

    def work(sid, block_id):
        rc, _, _ = surf.rex_act(
            ["write", sid, block_id,
             shell + "summon %s\n" % pid], timeout=30)
        if rc != 0:
            return {"problem": "summon write failed (rc %s)" % rc}
        content, found = _screen_until(surf, sid, block_id, "ok",
                                       30)
        if not found:
            return {"problem": "the shell did not reply ok to "
                               "the summon"}
        if not witnessed(True):
            return {"problem": "panel %s was summoned but its "
                               "window never appeared" % pid}
        rc, _, _ = surf.rex_act(
            ["write", sid, block_id, shell + "hide %s\n" % pid],
            timeout=30)
        if rc != 0:
            return {"problem": "hide write failed (rc %s)" % rc}
        if not witnessed(False):
            return {"problem": "panel %s was hidden but its "
                               "window never left" % pid}
        if restore:
            rc, _, _ = surf.rex_act(
                ["write", sid, block_id,
                 shell + "summon %s\n" % pid], timeout=30)
            if rc != 0 or not witnessed(True):
                return {"problem": "panel %s was open at baseline "
                                   "and could not be re-summoned "
                                   "to restore it" % pid}
            return {"restored": True}
        return {"restored": False}

    outcome, problem = _rex_session_exercise(surf, work)
    if outcome is None:
        return _leg("summon", "FAIL" if problem and
                    ("NOT destroyed" in problem or "count" in problem)
                    else "UNAVAILABLE",
                    problem or "the exercise did not run")
    result, sid = outcome
    if problem:
        return _leg("summon", "FAIL",
                    "exercise ran in session %s but: %s"
                    % (sid, problem),
                    "A probe session was left behind or the "
                    "session set changed: destroy it through "
                    "rex-act and re-run.")
    if result.get("problem"):
        return _leg("summon", "FAIL",
                    "session %s: %s" % (sid, result["problem"]),
                    "The summon path broke at the named step.")
    tail = ("; the panel was open at baseline and was re-summoned "
            "to restore the window set as found"
            if result.get("restored") else
            "; window set restored as found")
    return _leg("summon", "PASS",
                "via the Rex terminal path (the 11120 pattern): "
                "session %s summoned %s, window witnessed, hidden, "
                "absence witnessed%s" % (sid, pid, tail))


LEG_FUNCS = {
    "tailnet": leg_tailnet,
    "rex-server": leg_rex_server,
    "windows-attach": leg_windows_attach,
    "doors": leg_doors,
    "model-lane": leg_model_lane,
    "rex-model": leg_rex_model,
    "witness": leg_witness,
    "summon": leg_summon,
}


# ----------------------------------------------------------------
# Scorecard: run, persist, compare, mem, format
# ----------------------------------------------------------------

def plugin_version():
    try:
        with open(os.path.join(lib.plugin_dir(),
                               "manifest.json")) as fh:
            return json.load(fh).get("version") or "?"
    except (OSError, ValueError):
        return "?"


def scorecard_path():
    return os.path.join(lib.state_dir(), "pathing-last.json")


def runs_log_path():
    return os.path.join(lib.state_dir(), "pathing-runs.jsonl")


def load_previous():
    try:
        with open(scorecard_path()) as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def compare_block(previous, legs):
    if not previous:
        return None
    before = {row.get("leg"): row.get("grade")
              for row in previous.get("legs") or []}
    changed = []
    unchanged = 0
    for row in legs:
        old = before.get(row["leg"])
        if old is None:
            changed.append({"leg": row["leg"], "from": None,
                            "to": row["grade"]})
        elif old != row["grade"]:
            changed.append({"leg": row["leg"], "from": old,
                            "to": row["grade"]})
        else:
            unchanged += 1
    return {"previousAt": previous.get("checkedAt"),
            "changed": changed, "unchanged": unchanged}


def overall_for(legs):
    """GREEN only when every leg truly passes. BOX-GREEN when
    every box-gradable leg passes and the only non-pass lines
    are CLIENT-ONLY — a distinct standing that names the client
    leg beside it, never a laundered green. Otherwise NOT
    GREEN with the non-passing legs named."""
    non_pass = [row for row in legs if row["grade"] != "PASS"]
    if not non_pass:
        return "GREEN", []
    if all(row["grade"] == "CLIENT-ONLY" for row in non_pass):
        return "BOX-GREEN", non_pass
    return "NOT GREEN", non_pass


def _persist(record):
    os.makedirs(lib.state_dir(), exist_ok=True)
    tmp = scorecard_path() + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(record, fh, indent=1, sort_keys=True)
        fh.write("\n")
    os.replace(tmp, scorecard_path())
    with open(runs_log_path(), "a") as fh:
        fh.write(json.dumps({
            "checkedAt": record["checkedAt"],
            "overall": record["overall"],
            "counts": record["counts"],
            "grades": {row["leg"]: row["grade"]
                       for row in record["legs"]}},
            sort_keys=True) + "\n")


def ensure_pathing_kind(surf):
    kinds = surf.mem_kinds()
    if kinds is None:
        return False
    if PATHING_KIND in kinds:
        return True
    return surf.mem_kind_add(PATHING_KIND, PATHING_KIND_DESC)


def run_suite(surf=None, write=True):
    surf = surf or Surfaces()
    previous = load_previous() if write else None
    legs = []
    for leg_id, _label in LEGS:
        try:
            legs.append(LEG_FUNCS[leg_id](surf))
        except Exception as exc:  # a leg that crashes grades
            legs.append(_leg(leg_id, "UNAVAILABLE",
                             "the leg itself errored: %s"
                             % _short(exc)))
    counts = {}
    for row in legs:
        counts[row["grade"]] = counts.get(row["grade"], 0) + 1
    overall, non_pass = overall_for(legs)
    record = {
        "tool": "preflight-pathing",
        "plugin": PLUGIN_ID,
        "version": plugin_version(),
        "stamp": STAMP,
        "checkedAt": now_iso(),
        "legs": legs,
        "counts": counts,
        "overall": overall,
        "notGreen": [{"leg": row["leg"], "grade": row["grade"]}
                     for row in non_pass],
        "compare": compare_block(previous, legs),
        "memReceipt": None,
    }
    if write:
        passed = counts.get("PASS", 0)
        summary = ("pathing %s — %d/%d legs pass (%s)"
                   % (overall, passed, len(legs),
                      ", ".join("%s %s" % (row["leg"], row["grade"])
                                for row in non_pass) or "all pass"))
        ensure_pathing_kind(surf)
        ok, receipt = surf.mem_add(
            PATHING_KIND, PLUGIN_ID, summary[:160],
            json.dumps(record, sort_keys=True))
        record["memReceipt"] = receipt if ok else \
            "not written: %s" % receipt
        _persist(record)
    return record


def format_scorecard(record):
    lines = ["PATHING — cross-box, end to end (%s) · %s · %s %s"
             % (STAMP, record.get("plugin"), "v" +
                str(record.get("version")), record["checkedAt"])]
    for row in record["legs"]:
        lines.append("[%-11s] %-14s %s"
                     % (row["grade"], row["leg"], row["receipt"]))
    compare = record.get("compare")
    if compare:
        if compare["changed"]:
            named = ", ".join(
                "%s %s → %s" % (c["leg"], c["from"] or "new",
                                c["to"])
                for c in compare["changed"])
            lines.append("compare vs %s: %d changed (%s), "
                         "%d unchanged"
                         % (compare["previousAt"],
                            len(compare["changed"]), named,
                            compare["unchanged"]))
        else:
            lines.append("compare vs %s: no leg changed "
                         "(%d unchanged)"
                         % (compare["previousAt"],
                            compare["unchanged"]))
    overall = record["overall"]
    if overall == "GREEN":
        lines.append("overall: GREEN — every leg passes")
    elif overall == "BOX-GREEN":
        named = ", ".join("%s is %s" % (row["leg"], row["grade"])
                          for row in record["notGreen"])
        lines.append("overall: BOX-GREEN — every box-gradable leg "
                     "passes; %s (graded from its own receipt, "
                     "never from the box)" % named)
    else:
        named = ", ".join("%s %s" % (row["leg"], row["grade"])
                          for row in record["notGreen"])
        lines.append("overall: NOT GREEN — %s" % named)
    if record.get("memReceipt"):
        lines.append("memory: %s" % record["memReceipt"])
    return "\n".join(lines)
