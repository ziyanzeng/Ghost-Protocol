#!/bin/sh
# Full rebuild of levels 2-6: geometry for all maps in one session, then navigation/gameplay/capture
# per map (each opened as the startup map), then the tactical-map post-process, texture import and checks.
# SKIP_GEOMETRY=1 reuses the placed geometry; SKIP_CHECKS=1 skips check_levels.py.
# Usage: sh Tools/Maps/build_all.sh [L2_Factory ...]
set -e
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
BLENDER="${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}"
MAPS="${*:-L2_Factory L3_SkyscraperStreet L4_Shipyard L5_Field L6_MilitaryBase}"
rm -f Saved/Maps/build_levels.json
[ -z "$SKIP_GEOMETRY" ] && MAPS_ONLY="$(echo $MAPS | tr ' ' ',')" MAPS_STAGE=geometry sh Tools/Maps/run_editor.sh Tools/Maps/build_levels.py >/dev/null 2>&1 || true
for m in $MAPS; do
  MAPS_STAGE=gameplay sh Tools/Maps/run_editor.sh Tools/Maps/build_levels.py "/Game/map/Levels/$m" >/dev/null 2>&1 || true
done
"$BLENDER" --background --factory-startup --python Tools/Maps/minimap_post.py 2>&1 | grep -E "MINIMAP|SKIP|Error" || true
sh Tools/Maps/run_editor.sh Tools/Maps/import_overviews.py >/dev/null 2>&1 || true
if [ -z "$SKIP_CHECKS" ]; then
  rm -f Saved/Maps/check_levels.json
  for m in $MAPS; do sh Tools/Maps/run_editor.sh Tools/Maps/check_levels.py "/Game/map/Levels/$m" >/dev/null 2>&1 || true; done
fi
python3 -c "
import json, os; d = json.load(open('Saved/Maps/build_levels.json'))
c = json.load(open('Saved/Maps/check_levels.json')) if os.path.exists('Saved/Maps/check_levels.json') else {}
for n, r in d['levels'].items():
    k = c.get(n, {})
    print(n, 'ERROR' if 'error' in r else 'built', (r.get('error') or '').strip().splitlines()[-1:],
          '| check:', 'PASS' if k.get('ok') else ('FAIL' if k else 'not run'))"
