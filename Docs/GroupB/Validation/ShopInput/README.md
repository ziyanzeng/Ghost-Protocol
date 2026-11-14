# Shop input integration — 2026-11-13

PR #3 at 2975925 adds the shop test map, HUD and shop widgets. Fixed two reproducible blockers before merge: opening the shop now aborts held fire and blocks fresh weapon triggers (including newly purchased weapons); Esc closes the shop before opening Settings, with cursor/look input restored on return. Shop range/death closure cannot steal Settings focus. Reloads retain their existing lifecycle.

13/13 editor PIE assertions passed in checks.json using the real E input and shop purchase button. Includes 149/150 boundary, ownership, new-gun input blocking, held automatic fire, Settings transition, death and Enter restart. Changed Blueprints compiled during incremental generation. This automated input test does not establish mouse feel or visual polish.

Rebuild: Tools/GroupB/fix_shop_input.py; applied after weapon/settings generation.
