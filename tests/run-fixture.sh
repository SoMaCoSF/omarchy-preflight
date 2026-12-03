#!/bin/bash
# SOM-DOC-11044 | somacomarchy.preflight fixture run | SoMaCoSF
#
# Builds a fake Omarchy box (fake HOME + fake PATH stubs + real
# loopback listeners) and runs bin/preflight-run against it,
# proving the PASS paths the build VM cannot prove (this VM is
# not an Omarchy box). The fleet index staged is the pinned
# fixture copy (tests/fleet-fixture.json, the 8-entry index of
# the SOM-DOC-11036 runs), so the run expands to exactly 82
# items (47 through v0.1.0, plus the five v0.1.1 toolchain
# entries, the five v0.3.0 tree items, the 22 v0.3.0
# generated aspect rows the fleet generator derives for the
# six installed plugins, and the one v0.4.4 forma geometry
# bridge requirement row, and the two v0.4.6 estate-kit
# rows). Grades clean: PASS 68 · MISSING 0 ·
# OPTIONAL 8 · UNKNOWN 0 · MANUAL 6, exit 0. Everything lives
# in a mktemp dir and is removed on exit. The one deliberate
# imperfection: the installed Tessera manifest reads 0.11.0
# while the index claims 0.12.0, proving the version drift
# detail line. Its grade stays PASS by design.
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
FIX="$(mktemp -d)"
PIDS=""
cleanup() {
  for p in $PIDS; do kill "$p" 2>/dev/null; done
  rm -rf "$FIX"
}
trap cleanup EXIT

H="$FIX/home"
B="$FIX/bin"
mkdir -p "$B" \
  "$H/.config/omarchy/plugins" \
  "$H/.local/state/omarchy/tessera" \
  "$H/.local/state/omarchy/somacomarchy-manager/repo" \
  "$H/.local/state/omarchy/imbuuid-mem" \
  "$H/.local/state/omarchy/remove-your-data/engine/scripts" \
  "$H/.local/state/omarchy/remove-your-data/workspace" \
  "$H/.local/state/omarchy/forma/bin" \
  "$H/.local/bin" \
  "$H/Pictures/Captures"

stub() { printf '#!/bin/sh\n%s\n' "$2" > "$B/$1"; chmod +x "$B/$1"; }
stub omarchy 'exit 0'
stub omarchy-shell 'if [ "$1 $2" = "shell ping" ]; then echo pong; fi
if [ "$1 $2" = "shell listShellConfig" ]; then cat "$HOME/.config/omarchy/shell.json"; fi
exit 0'
stub hyprctl 'echo "hyprctl v0.45.0 (fixture)"; exit 0'
stub cargo 'echo "cargo 1.88.0 (fixture)"; exit 0'
stub rustc 'echo "rustc 1.88.0 (fixture)"; exit 0'
stub bun 'echo "1.2.0"; exit 0'
stub grim 'exit 0'
stub slurp 'exit 0'
stub omasnap 'exit 0'
stub tesserax 'echo "tesserax 0.4.20 (fixture build)"; exit 0'
stub nvidia-smi 'echo "NVIDIA GeForce RTX 3070 Laptop GPU (fixture)"; exit 0'
stub nvcc 'echo "nvcc fixture release 12.8"; exit 0'
stub gh 'if [ "$1" = "--version" ]; then echo "gh version 2.62.0 (fixture)"; else echo "Logged in to github.com (fixture)"; fi
exit 0'
stub vercel 'echo "Vercel CLI 39.0.0 (fixture)"; exit 0'
stub xdg-user-dir "echo \"$H/Pictures\"; exit 0"
stub node 'echo "v22.0.0 (fixture)"; exit 0'
stub flock 'exit 0'
stub ffmpeg 'echo "ffmpeg version 7.1 (fixture)"; exit 0'
stub blender 'echo "Blender 4.5.0 (fixture)"; exit 0'
CHROME_DIR="$H/workspace/tools/browsers/chrome/linux-157.0.8103.78/chrome-linux64"
mkdir -p "$CHROME_DIR"
printf '#!/bin/sh\necho "Google Chrome for Testing 157.0.8103.78 (fixture)"\nexit 0\n' \
  > "$CHROME_DIR/chrome"
chmod +x "$CHROME_DIR/chrome"

cp "$HERE/fleet-fixture.json" \
   "$H/.local/state/omarchy/somacomarchy-manager/repo/fleet.json"

mkplugin() {
  mkdir -p "$H/.config/omarchy/plugins/$1"
  printf '{"id": "%s", "version": "%s", "kinds": ["service", "panel"]}\n' \
    "$1" "$2" > "$H/.config/omarchy/plugins/$1/manifest.json"
}
mkbin() {
  mkdir -p "$H/.config/omarchy/plugins/$1/bin"
  printf '#!/bin/sh\nexit 0\n' > "$H/.config/omarchy/plugins/$1/bin/$2"
  chmod +x "$H/.config/omarchy/plugins/$1/bin/$2"
}
# v0.3.0: the generated coverage reads the installed trees'
# own records — a *-update-check bin is the 11016 signature
# (the manager carries none, by design) and a
# chat-surface.json is the registration. Conversation's
# installed copy predates its registration; its published
# clone (below) carries one — the stale-copy case.
mkplugin somacomarchy.tessera 0.11.0
mkbin somacomarchy.tessera tessera-update-check
printf '%s' '{"surface": "tessera", "displayName": "Tessera", "container": {"content": "Content.qml", "capabilities": ["detach"]}}' \
  > "$H/.config/omarchy/plugins/somacomarchy.tessera/chat-surface.json"
mkplugin somacomarchy.removeyourdata 0.5.0
mkbin somacomarchy.removeyourdata ryd-update-check
mkplugin somacomarchy.conversation 0.1.0
mkbin somacomarchy.conversation conversation-update-check
mkplugin somacomarchy.imbuuid-mem 0.1.0
mkbin somacomarchy.imbuuid-mem mem-update-check
mkplugin somacomarchy.forma 0.2.0
mkbin somacomarchy.forma forma-update-check
# v0.4.4: the forma requirement rows grade from the panel's
# own probe — a stub forma-probe answering the standing the
# fixture's state files describe (engine at its pin, the
# geometry bridge at its pin).
cat > "$H/.config/omarchy/plugins/somacomarchy.forma/bin/forma-probe" << 'PROBE'
#!/bin/sh
printf '%s\n' '{"install": {"installed": true, "pin": "ead121e73d28bb0b7fd02a2b6e63fa5e076fb8", "pinTarget": "ead121e73d28bb0b7fd02a2b6e63fa5e076fb8", "pinCurrent": true, "version": "0.4.0", "builtAt": "2026-12-02T00:00:00Z", "binDir": "/fixture"}, "kernel": {"installed": true, "pin": "61c05b12790a534dbb3c7a8a94fd4f9d98ffac07", "pinTarget": "61c05b12790a534dbb3c7a8a94fd4f9d98ffac07", "pinCurrent": true, "crateVersion": "3.0.1", "builtAt": "2026-12-02T00:00:00Z"}}'
PROBE
chmod +x "$H/.config/omarchy/plugins/somacomarchy.forma/bin/forma-probe"
printf '%s' '{"surface": "forma", "displayName": "Forma"}' \
  > "$H/.config/omarchy/plugins/somacomarchy.forma/chat-surface.json"
mkplugin somacomarchy.manager 0.1.0
mkplugin somacomarchy.anime 0.1.0
mkplugin nixfred.infomarchy 1.5.2
# The manager's clones of the published trees.
CL="$H/.local/state/omarchy/somacomarchy-manager/clones"
for spec in "somacomarchy.tessera 0.12.0" "somacomarchy.removeyourdata 0.5.0" \
    "somacomarchy.conversation 0.4.3" "somacomarchy.imbuuid-mem 0.2.0" \
    "somacomarchy.forma 0.3.0" "somacomarchy.manager 0.1.1"; do
  set -- $spec
  mkdir -p "$CL/$1"
  printf '{"id": "%s", "version": "%s"}\n' "$1" "$2" > "$CL/$1/manifest.json"
done
printf '%s' '{"surface": "conversation", "displayName": "Conversation", "container": {"content": "Content.qml", "capabilities": ["detach", "duplicate"]}}' \
  > "$CL/somacomarchy.conversation/chat-surface.json"
cat > "$H/.config/omarchy/shell.json" << 'JSON'
{"version": 1,
 "bar": {"id": "omarchy.bar", "layout": {"right": [
   {"id": "somacomarchy.tessera"},
   "somacomarchy.removeyourdata",
   {"id": "somacomarchy.conversation", "version": "0.0.9"}
 ]}},
 "plugins": [
   {"id": "somacomarchy.imbuuid-mem"},
   {"id": "somacomarchy.forma"},
   {"id": "somacomarchy.manager"},
   {"id": "somacomarchy.anime"},
   {"id": "nixfred.infomarchy"}
 ], "disabledPlugins": []}
JSON

echo 18765 > "$H/.local/state/omarchy/tessera/port"
python3 - "$H/.local/state/omarchy/imbuuid-mem/mem.db" << 'PY'
import sqlite3, sys
c = sqlite3.connect(sys.argv[1])
c.execute("create table records (id text, kind text, ts text, "
          "source text, summary text, body text, supersedes text)")
c.executemany("insert into records values (?,?,?,?,?,?,?)",
              [("a", "note", "t", "fixture", "one", "{}", None),
               ("b", "note", "t", "fixture", "two", "{}", None),
               ("c", "note", "t", "fixture", "three", "{}", None)])
c.commit()
PY
touch "$H/.local/state/omarchy/remove-your-data/engine/scripts/ryd.py"
touch "$H/.local/state/omarchy/remove-your-data/workspace/takedown.db"
printf '{"pin": "ead121e73d28bb0b7fd02a2b6e63fa5e076fb8", "version": "0.4.0"}\n' \
  > "$H/.local/state/omarchy/forma/install.json"
for f in forma forma-mcp forma-server; do
  printf '#!/bin/sh\nexit 0\n' > "$H/.local/state/omarchy/forma/bin/$f"
  chmod +x "$H/.local/state/omarchy/forma/bin/$f"
done
printf '#!/bin/sh\nexit 0\n' > "$H/.local/bin/imbue"; chmod +x "$H/.local/bin/imbue"
# v0.3.0 state records: persisted update checks (11016 shape),
# one applied update's snapshot, the placed CLI + its log,
# the container's fleet verb and record log.
ST="$H/.local/state/omarchy"
printf '%s\n' '{"state": "available", "checkedAt": "2026-12-02T20:00:00-07:00", "plugin": {"current": "0.11.0", "latest": "0.12.0", "state": "available"}}' \
  > "$ST/tessera/update-check.json"
printf '%s\n' '{"state": "current", "checkedAt": "2026-12-02T20:00:00-07:00", "plugin": {"current": "0.5.0", "latest": "0.5.0", "state": "current"}}' \
  > "$ST/remove-your-data/update-check.json"
mkdir -p "$ST/conversation/backups/20261202-200000"
printf '%s\n' '{"state": "available", "checkedAt": "2026-12-02T20:00:00-07:00", "plugin": {"current": "0.1.0", "latest": "0.4.3", "state": "available"}}' \
  > "$ST/conversation/update-check.json"
printf '%s\n' '{"id": "somacomarchy.conversation", "version": "0.1.0"}' \
  > "$ST/conversation/backups/20261202-200000/manifest.json"
CLI="$H/.config/omarchy/plugins/somacomarchy.cli"
mkdir -p "$CLI/bin"
printf '%s\n' '{"id": "somacomarchy.cli", "version": "0.2.0"}' > "$CLI/manifest.json"
for name in somacomarchy somacomarchy-tui; do
  printf '#!/bin/sh\necho "somacomarchy 0.2.0"\n' > "$CLI/bin/$name"
  printf '#!/bin/sh\necho "somacomarchy 0.2.0"\n' > "$H/.local/bin/$name"
  chmod +x "$CLI/bin/$name" "$H/.local/bin/$name"
done
mkdir -p "$ST/somacomarchy-cli" "$ST/container" \
  "$H/.config/omarchy/plugins/somacomarchy.container/bin"
printf '%s\n%s\n' '{"ts": "2026-12-02T20:00:00-07:00", "verb": "list"}' \
  '{"ts": "2026-12-02T20:05:00-07:00", "verb": "check"}' \
  > "$ST/somacomarchy-cli/invocations.jsonl"
printf '%s\n%s\n%s\n' '{"seq": 1, "act": "admit"}' '{"seq": 2, "act": "ask"}' \
  '{"seq": 3, "act": "close"}' > "$ST/container/records.jsonl"
printf '%s\n' '#!/bin/sh' > "$H/.config/omarchy/plugins/somacomarchy.container/bin/container-fleet"
printf '%s\n' "printf '%s\\n' '{\"fleet\": [{\"panelId\": \"somacomarchy.conversation\", \"state\": \"registered\"}, {\"panelId\": \"somacomarchy.preflight\", \"state\": \"admitted\"}]}'" \
  >> "$H/.config/omarchy/plugins/somacomarchy.container/bin/container-fleet"
chmod +x "$H/.config/omarchy/plugins/somacomarchy.container/bin/container-fleet"
cat > "$H/.bashrc" << 'RC'
# fixture rc
export EDITOR=vim
# >>> somacomarchy aliases (SOM-DOC-11051) >>>
alias panel-chat='x'
# <<< somacomarchy aliases (SOM-DOC-11051) <<<
RC

for port in 8765 8791 18765; do
  python3 - "$port" << 'PY' &
import socket, sys, time
# Answer like the services themselves: an HTTP request
# gets a minimal 200 response. A bind-and-sleep listener
# (the pre-v0.4.1 shape) satisfies a bare connect but not
# the serve probe's HTTP reading (GET /health, the
# tessera-probe contract), so it no longer fixtures PASS.
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", int(sys.argv[1])))
s.listen(5)
s.settimeout(0.5)
resp = (b"HTTP/1.1 200 OK\r\nContent-Length: 15\r\n"
        b"Connection: close\r\n\r\n{\"status\":\"ok\"}")
end = time.time() + 30
while time.time() < end:
    try:
        conn, _ = s.accept()
    except socket.timeout:
        continue
    except OSError:
        break
    try:
        conn.settimeout(1.0)
        try:
            conn.recv(4096)
        except OSError:
            pass
        conn.sendall(resp)
    except OSError:
        pass
    finally:
        conn.close()
PY
  PIDS="$PIDS $!"
done
sleep 1

env -i HOME="$H" PATH="$B:/usr/bin:/bin" \
  PREFLIGHT_STATE_DIR="$FIX/pfstate" \
  "$HERE/../bin/preflight-run"
echo "EXIT=$?"
