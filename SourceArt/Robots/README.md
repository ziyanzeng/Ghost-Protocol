# Robot source assets

Humanoid Robot Pack by **Sotudios**: https://sotudios.com/Assets/Humanoid-RobotPack/.
The selected robot meshes/textures are CC BY 4.0; retain the supplied license and attribution.

The four FBX meshes here are modified versions: normalized to 180 cm, locally bound in Blender to independently fitted Manny-compatible skeletons, with geodesic-constrained weight transfer and at most four influences per vertex. `manifest.json` records the original download and SHA-256 hashes of these outputs. The original archive and textures can be restored with `Tools/GroupB/fetch_robot_source.py`.

`Poses/` contains locally authored poses derived from the Epic mannequin animations already included in this project. Those source animations, the mannequin weight donor/hierarchy and existing weapon assets retain their original Epic licensing; the Sotudios license does not relicense them. No Mixamo download or account is used.

All FBX files are stored through Git LFS. See `Docs/GroupB/RobotEnemies.md` for the reproducible pipeline and current limitations.
