#!/bin/bash
# Setup script for a Claude Code cloud environment that builds rstack games and models. README.md beside it says where it goes.
# Anthropic keeps the machine this leaves for later sessions only if it ends within about five minutes, and it has to exit 0.
# Rokit can't run there, because GitHub's API refuses repositories the session doesn't hold. Release downloads work.
ROJO=7.7.1 LUNE=0.11.1 ZAP=0.6.29 RESVG=0.51.0 BLENDER=5.3.1
cd "$(mktemp -d)" || exit 0
bin=/usr/local/bin gh=https://github.com
get() { curl -fsSL --retry 3 --connect-timeout 20 --max-time 240 "$@"; }
tool() { get -o "$1.zip" "$gh/$2/releases/download/v$3/$1-$3-linux-x86_64.zip" && unzip -qo "$1.zip" -d $bin && chmod 755 "$bin/$1"; }

tool rojo rojo-rbx/rojo $ROJO &
tool lune lune-org/lune $LUNE &
tool zap red-blox/zap $ZAP &
get $gh/linebender/resvg/releases/download/v$RESVG/resvg-linux-x86_64.tar.gz | tar -xz -C $bin &
cargo install -q --locked --root /usr/local --git $gh/ujji-k06/rojo-doctor --rev 22b1541aaf93 &
# rbx-model's pack.py needs Python 3.14.
{ uv python install -q 3.14 && py=$(uv python find 3.14) && uv pip install -q --python "$py" --break-system-packages numpy pillow && ln -sf "$py" $bin/python3; } &
{ get https://download.blender.org/release/Blender${BLENDER%.*}/blender-$BLENDER-linux-x64.tar.xz | tar -xJ -C /opt && ln -sf /opt/blender-$BLENDER-linux-x64/blender $bin/blender; } &
{ apt-get update && apt-get install -y --no-install-recommends libgl1 libegl1 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 fonts-dejavu-core; } >/dev/null 2>&1 &
wait

# Keeps AI attribution and session links out of commits and pull requests.
mkdir -p ~/.claude && echo '{"attribution": {"commit": "", "pr": "", "sessionUrl": false}}' >~/.claude/settings.json
for t in rojo lune zap resvg rojo-doctor blender; do $t --version >/dev/null 2>&1 || echo "rstack setup: $t is missing or won't start"; done
python3 -c 'import sys, numpy, PIL; assert sys.version_info >= (3, 14)' || echo "rstack setup: Python 3.14 with numpy and Pillow is missing"
exit 0
