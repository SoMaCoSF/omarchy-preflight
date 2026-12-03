#!/bin/bash
# SOM-DOC-11044 | somacomarchy.preflight fixture run | SoMaCoSF
#
# Builds a fake Omarchy box (fake HOME + fake PATH stubs + real
# loopback listeners) and runs bin/preflight-run against it,
# proving the PASS paths the build VM cannot prove (this VM is
# not an Omarchy box). The fleet index staged is the pinned
# fixture copy (tests/fleet-fixture.json, the 8-entry index of
# the SOM-DOC-11036 runs), so the run expands to exactly 52
# items (47 through v0.1.0, plus the five v0.1.1 toolchain
# entries). Everything lives in a mktemp dir and is removed on
# exit. The one deliberate imperfection: the installed Tessera
# manifest reads 0.11.0 while the index claims 0.12.0, proving
# the version drift detail line. Its grade stays PASS by design.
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
stub omarchy-shell 'if [ "$1 $2" = "shell ping" ]; then echo pong; fi; exit 0'
stub hyprctl 'echo "hyprctl v0.45.0 (fixture)"; exit 0'
stub cargo 'exit 0'
stub rustc 'echo "rustc 1.88.0 (fixture)"; exit 0'
stub bun 'echo "1.2.0"; exit 0'
stub grim 'exit 0'
stub slurp 'exit 0'
stub omasnap 'exit 0'
stub tesserax 'echo "tesserax 0.4.20 (fixture build)"; exit 0'
stub nvidia-smi 'echo "NVIDIA GeForce RTX 3070 Laptop GPU (fixture)"; exit 0'
stub nvcc 'echo "nvcc fixture release 12.8"; exit 0'
stub gh 'echo "Logged in to github.com (fixture)"; exit 0'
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
mkplugin somacomarchy.tessera 0.11.0
mkplugin somacomarchy.removeyourdata 0.5.0
mkplugin somacomarchy.conversation 0.1.0
mkplugin somacomarchy.imbuuid-mem 0.1.0
mkplugin somacomarchy.forma 0.2.0
mkplugin somacomarchy.manager 0.1.0
mkplugin somacomarchy.anime 0.1.0
mkplugin nixfred.infomarchy 1.5.2
cat > "$H/.config/omarchy/shell.json" << 'JSON'
{"plugins": [
  "somacomarchy.tessera", {"id": "somacomarchy.removeyourdata"},
  {"id": "somacomarchy.conversation", "version": "0.0.9"},
  "somacomarchy.imbuuid-mem", {"id": "somacomarchy.forma"},
  "somacomarchy.manager", "somacomarchy.anime",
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
cat > "$H/.bashrc" << 'RC'
# fixture rc
export EDITOR=vim
# >>> somacomarchy aliases (SOM-DOC-11035) >>>
alias panel-chat='x'
# <<< somacomarchy aliases (SOM-DOC-11035) <<<
RC

for port in 8765 8791 18765; do
  python3 - "$port" << 'PY' &
import socket, sys, time
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("127.0.0.1", int(sys.argv[1])))
s.listen(1)
time.sleep(30)
PY
  PIDS="$PIDS $!"
done
sleep 1

env -i HOME="$H" PATH="$B:/usr/bin:/bin" \
  PREFLIGHT_STATE_DIR="$FIX/pfstate" \
  "$HERE/../bin/preflight-run"
echo "EXIT=$?"
