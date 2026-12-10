#!/bin/sh
# Run one Tools/Maps script in a fresh, unattended editor session of this checkout.
# Usage: sh Tools/Maps/run_editor.sh <script.py> [map]   (map default /Game/map/NewMap)
# The MCP server and AI toolsets are disabled so this can run beside another open editor.
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
UE="${UE_ENGINE:-/Applications/UE_5.8}/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
SCRIPT="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
MAP="${2:-/Game/map/NewMap}"
mkdir -p "$ROOT/Saved/Maps"
exec "$UE" "$ROOT/Ghost_Protocol_Game.uproject" "$MAP" -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities \
  -DisablePlugins=AllToolsets,ModelContextProtocol,EditorToolset,AutomationTestToolset,AIModuleToolset,UMGToolSet,StateTreeToolset,ToolsetRegistry \
  "-ini:Engine:[/Script/NavigationSystem.NavigationSystemV1]:bWaitForAsyncLoadingBeforeBuildingNavigationAutomatically=False" \
  -dpcvars=Editor.AsyncStaticMeshCompilation=0 \
  -ExecutePythonScript="$SCRIPT" -unattended -nosplash -culture=en -abslog="$ROOT/Saved/Maps/$(basename "$1" .py).log"
