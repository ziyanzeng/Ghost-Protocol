#!/bin/zsh
set -eu
PROJECT_ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
EDITOR="$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app"
if [[ ! -d "$EDITOR" ]]; then
  print -u2 "UE 5.8 was not found at $ENGINE_ROOT. Set UE_ENGINE to your engine folder."
  exit 1
fi
open -n -a "$EDITOR" --args "$PROJECT_ROOT/Ghost_Protocol_Game.uproject" \
  /Game/GroupB/Testing/L_GroupB_CombatRing -game -windowed -ResX=1280 -ResY=800
