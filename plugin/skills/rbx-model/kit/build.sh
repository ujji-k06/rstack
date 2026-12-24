#!/bin/sh
# Builds GateValve.glb from its scripts. Needs Blender 5.3, resvg, and Python 3 with numpy and Pillow.
# BLENDER is the command that starts Blender and FONT the name of an installed font, if they aren't the ones below.
set -e
cd "$(dirname "$0")"
BLENDER=${BLENDER:-nice blender}
FONT=${FONT:-$(fc-match -f '%{family[0]}' sans)}
$BLENDER -b --factory-startup --python-exit-code 1 -P parts.py -P uv.py -P bake.py
resvg -z 40 --sans-serif-family "$FONT" plate.svg build/plate.png
python3 -I -B paint.py
$BLENDER -b --factory-startup --python-exit-code 1 -P export.py
