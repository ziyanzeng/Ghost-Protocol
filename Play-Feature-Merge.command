#!/bin/zsh
set -euo pipefail
project_dir="$(cd -- "$(dirname -- "$0")" && pwd)"
engine_root="${UE_ENGINE:-/Applications/UE_5.8}"
exec "$engine_root/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$project_dir/Ghost_Protocol_Game.uproject" -game -windowed -ResX=1440 -ResY=900 -culture=en \
  -DisablePlugins=ModelContextProtocol,EditorToolset,AutomationTestToolset,AIModuleToolset,UMGToolSet,StateTreeToolset,ToolsetRegistry "$@"
