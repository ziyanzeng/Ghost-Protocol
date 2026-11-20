"""INT-003: preserve animated upper-arm transforms in the existing FP rig.

Two source Set Transform nodes execute with identity (zero-position) Value
inputs. Connect the already-present matching bone-transform getters instead.
No new rig, shoulder offsets, animation clips or skeleton edits are introduced.
"""
import json
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
ASSET='/Game/FirstPerson/Anims/CtrlRig_FPWarp'
bp=unreal.load_asset(ASSET)
model=bp.get_all_models()[0]
controller=bp.get_controller(model)
links=[('GetTransform.Transform','Set Transform_1.Value','upperarm_l'),
       ('GetTransform_1.Transform','Set Transform_2.Value','upperarm_r')]
nodes_before=[n.get_name() for n in model.get_nodes()]
for source,target,bone in links:
 src=model.find_pin(source);dst=model.find_pin(target)
 assert src and dst,(source,target)
 assert not dst.get_linked_source_pins(), 'Shoulder input already edited; inspect before applying.'
 assert bone in src.get_node().find_pin('Item').get_default_value()
 assert bone in dst.get_node().find_pin('Item').get_default_value()
 assert controller.add_link(source,target), (source,target)
bp.recompile_vm()
assert nodes_before==[n.get_name() for n in model.get_nodes()]
for source,target,bone in links:
 assert [p.get_pin_path() for p in model.find_pin(target).get_linked_source_pins()]==[source]
disk=ROOT/'Content/FirstPerson/Anims/CtrlRig_FPWarp.uasset'
disk.chmod(disk.stat().st_mode|0o200)
assert unreal.EditorAssetLibrary.save_asset(ASSET,only_if_is_dirty=False)
(ROOT/'Saved/Alpha/first-person-rig-repair.json').write_text(json.dumps(dict(
 repair='INT-003',source='13dd743c119368fd4333c3ada3640022de84e74d',
 original_nodes_retained=len(nodes_before),connections=links,
 reason='Executed Set Transform nodes had unconnected identity Value inputs; preserve animated bone transforms.',
 visual_acceptance='pending'),indent=2))
