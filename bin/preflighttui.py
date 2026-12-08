#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11044 | somacomarchy.preflight | SoMaCoSF
"""somacomarchy.preflight interactive TUI (v0.4.3): the
terminal face of the checklist.

The premise (founder charter, 2026-12-03): "ours is to
set up Omarchy to the Somacomarchy stack." Preflight is
the SETUP machine — against the repo-static checkers in
the field, it takes a stock Omarchy install and brings
the whole machine to the Somacomarchy stack (fleet
installed and current, toolchain standing, services
seated), for all panels. The TUI's header line states
that premise with the machine's stack-readiness verdict.

bin/preflight-run branches here ONLY when both stdin and
stdout are TTYs and no --json was passed (PREFLIGHT_NO_TUI=1
is the operator's escape hatch, and a missing TERM or termios
falls back). Every non-TTY path — piped, scripted, the
channel machinery — keeps the stdout contract byte for byte;
nothing in this module is imported on those paths.

The shape follows the fleet CLI's TUI grammar: check items
as navigable rows with their grades, one key family —

  j / k or ↓ / ↑   move
  h                heal the selected row (rows carrying a
                   computed healAction only; the act is the
                   same bin/preflight-heal verb the panel
                   runs, with the same receipts, and the row
                   re-grades in place from a fresh probe).
                   A row whose heal is blocked (v0.4.4: a
                   forma install heal with no Rust toolchain
                   standing) carries the block on its line,
                   and h states the block and the order
                   instead of running anything
  r                re-check in place (the whole run again)
  u                the update / channel section (this
                   plugin's update standing per SOM-DOC-11016
                   and the Witness channel's state word,
                   read-only)
  q                quit (Esc leaves the section view)

The core (Tui.render / Tui.press) is pure text and driven
directly by the tests; the curses-free raw-terminal shell
below it only moves bytes.
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflightlib as lib  # noqa: E402

KEYS_LINE = "j/k move · h heal · r re-check · " \
            "u update/channel · q quit"


def _source_item_id(row_id):
    """Mirror of bin/preflight-heal's mapping: the manifest
    item whose probe produces this row."""
    if row_id.startswith("fleet-plugins:"):
        return "fleet-plugins"
    if row_id.startswith("aliases-block"):
        return "aliases-block"
    return row_id


def _fit(text, width):
    text = str(text)
    if len(text) <= width:
        return text
    return text[:max(0, width - 1)] + "…"


class Tui:
    """The testable core: rows in, text lines out; keys in,
    state changes out. All side effects ride the injected
    callables (run_provider, heal_runner, regrade,
    update_provider)."""

    def __init__(self, run, run_provider, heal_runner,
                 regrade, update_provider):
        self.run = run
        self.rows = list(run.get("items", []))
        self.run_provider = run_provider
        self.heal_runner = heal_runner
        self.regrade = regrade
        self.update_provider = update_provider
        self.sel = 0
        self.view = "checks"
        self.status = ""
        self._update_lines = None

    # -------------------------------------------------- state

    def _recount(self):
        counts = {}
        for row in self.rows:
            counts[row["grade"]] = counts.get(row["grade"], 0) + 1
        self.run["counts"] = counts
        self.run["verdict"] = lib.verdict_for(counts)

    def exit_code(self):
        return 1 if any(r["grade"] in ("MISSING", "FAIL")
                        for r in self.rows) else 0

    # -------------------------------------------------- render

    def render(self, width=80, height=24):
        if self.view == "update":
            return self._render_update(width, height)
        lines = []
        counts = self.run.get("counts", {})
        # The premise rides the header (meaning-layer law:
        # gloss first) — Preflight is the setup machine
        # (founder charter, 2026-12-03): it takes a stock
        # Omarchy install and brings the whole machine to
        # the Somacomarchy stack, and the header states
        # that premise plus the machine's stack-readiness
        # verdict (the compact form of the run's verdict),
        # not decoration.
        missing = counts.get("MISSING", 0)
        verdict = "READY" if not missing else \
            "NOT READY — %d MISSING" % missing
        lines.append(_fit(
            "SOMACOMARCHY PREFLIGHT — the setup machine: "
            "stock Omarchy -> the Somacomarchy stack · "
            "%s · %s"
            % (verdict,
               " · ".join("%s %d" % (g, counts.get(g, 0))
                          for g in lib.GRADES
                          if counts.get(g))), width))
        body = []
        cur = None
        for idx, row in enumerate(self.rows):
            if row.get("sectionTitle") != cur:
                cur = row.get("sectionTitle")
                body.append("== %s ==" % cur)
            mark = ">" if idx == self.sel else " "
            line = "%s [%-7s] %s" % (mark, row["grade"],
                                     row["label"])
            if row.get("healAction"):
                line += " [heal: %s]" % row["healAction"].get(
                    "label", "heal")
            if row.get("healBlocked"):
                line += " [heal blocked: %s]" \
                    % row["healBlocked"].get("blockedBy",
                                             "blocked")
            if row.get("detail"):
                line += " — %s" % row["detail"]
            body.append(line)
            if idx == self.sel and row.get("remedy"):
                body.append("    remedy: %s" % row["remedy"])
        room = max(1, height - 4)
        # Keep the selected row visible: find its line.
        sel_line = 0
        seen = -1
        cur = None
        for idx, row in enumerate(self.rows):
            if row.get("sectionTitle") != cur:
                cur = row.get("sectionTitle")
                seen += 1
            seen += 1
            if idx == self.sel:
                sel_line = seen
            if idx == self.sel and row.get("remedy"):
                seen += 1
        top = min(max(0, sel_line - room + 1),
                  max(0, len(body) - room))
        lines.extend(_fit(l, width) for l in body[top:top + room])
        while len(lines) < height - 2:
            lines.append("")
        lines.append(_fit(self.status, width))
        lines.append(_fit(KEYS_LINE, width))
        return lines[:height]

    def _render_update(self, width, height):
        if self._update_lines is None:
            try:
                self._update_lines = self.update_provider()
            except Exception as exc:
                self._update_lines = [
                    "update/channel standing could not be "
                    "read: %s" % exc]
        lines = [_fit("UPDATE / CHANNEL — somacomarchy."
                      "preflight (Esc or q to return)",
                      width)]
        lines.extend(_fit(l, width)
                     for l in self._update_lines[:height - 3])
        while len(lines) < height - 2:
            lines.append("")
        lines.append(_fit(self.status, width))
        lines.append(_fit("r refresh · Esc/q back", width))
        return lines[:height]

    # -------------------------------------------------- keys

    def press(self, key):
        """One key. Returns False when the TUI should exit."""
        if self.view == "update":
            if key in ("q", "ESC"):
                self.view = "checks"
                self.status = ""
                return True
            if key == "r":
                self._update_lines = None
                self.status = "update standing re-read"
            return True
        if key == "q":
            return False
        if key in ("j", "DOWN"):
            self.sel = min(self.sel + 1, len(self.rows) - 1) \
                if self.rows else 0
            self.status = ""
        elif key in ("k", "UP"):
            self.sel = max(self.sel - 1, 0)
            self.status = ""
        elif key == "u":
            self.view = "update"
            self.status = ""
        elif key == "r":
            self.run = self.run_provider()
            self.rows = list(self.run.get("items", []))
            self.sel = min(self.sel, len(self.rows) - 1) \
                if self.rows else 0
            self.status = "re-checked — %s" \
                % self.run.get("verdict", "")
        elif key == "h":
            self._heal_selected()
        return True

    def _heal_selected(self):
        if not self.rows:
            return
        row = self.rows[self.sel]
        if not row.get("healAction"):
            if row.get("healBlocked"):
                self.status = "heal blocked for %s — %s" \
                    % (row["label"],
                       row["healBlocked"].get("reason", ""))
                return
            self.status = "no heal for %s — its remedy is " \
                          "prose or another verb's" \
                          % row["label"]
            return
        res = self.heal_runner(row["id"])
        if res.get("error"):
            self.status = "heal refused: %s" % res["error"]
            return
        fresh = self.regrade(row["id"])
        if fresh is not None:
            self.rows[self.sel] = fresh
            self._recount()
        if res.get("healed"):
            self.status = "healed: %s — %s -> %s (receipted)" \
                % (row["id"], res.get("before"),
                   res.get("after"))
        else:
            self.status = "heal ran: %s — %s -> %s" \
                % (row["id"], res.get("before"),
                   res.get("after"))


# ------------------------------------------------------ front-end


def _update_lines():
    """The update/channel section's content, read-only: this
    plugin's update standing (updatelib, SOM-DOC-11016) and
    the Witness channel's state (channellib)."""
    lines = []
    try:
        import updatelib
        check = updatelib.compute_check()
        lines.append("update: %s — installed %s, published %s"
                     % (check.get("state"),
                        check.get("installedVersion"),
                        check.get("publishedVersion")))
        if check.get("reason"):
            lines.append("  %s" % check["reason"])
    except Exception as exc:
        lines.append("update: standing unreadable — %s" % exc)
    try:
        import channellib
        st = channellib.status()
        lines.append("channel: %s" % json.dumps(
            st, indent=1, sort_keys=True).replace("\n",
                                                  "\n  "))
    except Exception as exc:
        lines.append("channel: state unreadable — %s" % exc)
    return lines


def build_app(selected):
    """Wire the core to the real verbs. `selected` is
    bin/preflight-run's selection value: ... for the panel's
    persisted selection, None for --all, a list for --items."""

    def run_provider():
        if selected is ...:
            run, _code = lib.run_checks()
        else:
            run, _code = lib.run_checks(selected_ids=selected)
        return run

    def heal_runner(row_id):
        verb = os.path.join(lib.plugin_dir(), "bin",
                            "preflight-heal")
        p = subprocess.run([verb, row_id], capture_output=True,
                           text=True)
        try:
            return json.loads(p.stdout)
        except Exception:
            return {"error": "the heal verb returned no JSON "
                             "object (exit %s)" % p.returncode}

    def regrade(row_id):
        try:
            manifest, _src = lib.load_manifest()
        except lib.ManifestError:
            return None
        item = lib.find_item(manifest, _source_item_id(row_id))
        if item is None:
            return None
        rows = lib.attach_heal_offers(lib.run_one(item))
        for row in rows:
            if row["id"] == row_id:
                return row
        return None

    return Tui(run_provider(), run_provider, heal_runner,
               regrade, _update_lines)


def _read_key():
    import select
    ch = sys.stdin.read(1)
    if ch != "\x1b":
        return ch
    ready, _, _ = select.select([sys.stdin], [], [], 0.05)
    if not ready:
        return "ESC"
    seq = sys.stdin.read(2)
    return {"[A": "UP", "[B": "DOWN"}.get(seq, "ESC")


def main(selected=...):
    """The raw-terminal shell: alternate screen, redraw per
    key, termios restored on every exit path."""
    import shutil
    import termios
    import tty
    app = build_app(selected)
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    out = sys.stdout
    try:
        tty.setraw(fd)
        out.write("\x1b[?1049h\x1b[?25l")
        out.flush()
        while True:
            cols, rows_n = shutil.get_terminal_size()
            frame = app.render(cols, rows_n)
            out.write("\x1b[H" + "\r\n".join(frame) + "\x1b[J")
            out.flush()
            if not app.press(_read_key()):
                break
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
        out.write("\x1b[?25h\x1b[?1049l\n")
        out.flush()
    return app.exit_code()


if __name__ == "__main__":
    sys.exit(main(...))
