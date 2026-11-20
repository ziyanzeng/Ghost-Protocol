"""Read-only node/provenance audit, after the merge and all migrations."""
import json
from pathlib import Path
import unreal as u
root=Path(u.Paths.project_dir()).resolve()
alpha=json.loads((root/'Saved/FeatureMerge/alpha-before.json').read_text())
team=json.loads((root/'Saved/FeatureMerge/team-before.json').read_text())
P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';W='/Game/_Project/Props/Weapons/BP_WeaponMaster';FP='/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter'
def inspect(p):return json.loads(u.GroupBEditorLibrary.run(json.dumps({'action':'inspect','asset':p})))
current={p:inspect(p) for p in [P,W,FP]}
results=[]
for p in [P,W]:
 for old in alpha[p]['graphs']:
  new=next(g for g in current[p]['graphs'] if g['name']==old['name'])
  ids={n['id'] for n in old['nodes']};retained=ids&{n['id'] for n in new['nodes']}
  results.append({'asset':p,'graph':old['name'],'source':'alpha','nodes':len(ids),'retained':len(retained),'passed':ids==retained})
for old in team[P]['graphs']:
 if old['name'] not in ['Get Current Weapon','Set Weapon Visibility','Ammo Manager','Ammo Reload']:continue
 new=next(g for g in current[P]['graphs'] if g['name']==old['name']);ids={n['id'] for n in old['nodes']};retained=ids&{n['id'] for n in new['nodes']}
 results.append({'asset':P,'graph':old['name'],'source':'team33fd007','nodes':len(ids),'retained':len(retained),'passed':ids==retained})
removed={'B31105B44251FE7B5438DE84E213AE82':'duplicate IA_Jump binding','6DF610F44A45CE372362AF8D9A155602':'legacy Shift Dash replaced with Alt'}
for old in team[FP]['graphs']:
 new=next(g for g in current[FP]['graphs'] if g['name']==old['name']);ids={n['id'] for n in old['nodes']};retained=ids&{n['id'] for n in new['nodes']};missing=ids-retained
 results.append({'asset':FP,'graph':old['name'],'source':'team33fd007','nodes':len(ids),'retained':len(retained),'documented_removals':{i:removed[i] for i in missing if i in removed},'passed':missing<=removed.keys()})
report={'passed':all(r['passed'] for r in results),'results':results,'limitation':'Node preservation audit; documented execution edges and defaults differ. Not byte-identical graph behavior.'}
(root/'Saved/FeatureMerge/preservation.json').write_text(json.dumps(report,indent=2));assert report['passed'],report
