"""Gate the existing sniper tracking-to-lock transition; retain its warning timer."""
import json,sys
from pathlib import Path
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve();sys.path.insert(0,str(ROOT/'Tools/GroupB'))
from graph import Graph,run,cls,param,signature,GAME,MATH
ENEMY='/Game/GroupB/Enemies/BP_EnemyBase'
def both(g,a,b):return g.op('BooleanAND',a,b)
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def main():
 before=run('inspect',ENEMY)
 assert 'CanEnterAlphaSniperLock' not in [g['name'] for g in before['graphs']], 'Sniper gate already exists.'
 for name,typ,value in [('AlphaActiveSniperLocks','int','0'),('AlphaSniperLockAllowed','bool','true')]:
  run('var',ENEMY,name=name,type=typ,default=value,category='Alpha | Sniper Telegraph')
 signature(ENEMY,'CanEnterAlphaSniperLock',outputs=[param('Allowed','bool')]);signature(ENEMY,'DeferAlphaSniperLock')
 g=Graph(ENEMY,'CanEnterAlphaSniperLock');g.set('AlphaSniperLockAllowed',True)
 def count_locks():
  g.set('AlphaActiveSniperLocks',0)
  enemies=g.do(GAME,'GetAllActorsOfClass',ActorClass=cls(ENEMY)).out('OutActors')
  def count(actor,index):
   other=g.cast(actor,cls(ENEMY))
   active=both(g,g.get('LyraPresentation',other,cls(ENEMY)),both(g,eq(g,g.get('Kind',other,cls(ENEMY)),3),eq(g,g.get('AttackState',other,cls(ENEMY)),3)))
   living=both(g,g.get('CombatActive',other,cls(ENEMY)),g.pure(MATH,'Not_PreBool',A=g.op('BooleanOR',g.get('Dead',other,cls(ENEMY)),g.get('Stopped',other,cls(ENEMY)))))
   g.if_(both(g,active,living),lambda:g.set('AlphaActiveSniperLocks',g.op('Add_IntInt',g.get('AlphaActiveSniperLocks'),1)))
  g.each(enemies,count);g.set('AlphaSniperLockAllowed',g.op('Less_IntInt',g.get('AlphaActiveSniperLocks'),4))
 g.if_(both(g,g.get('LyraPresentation'),eq(g,g.get('Kind'),3)),count_locks)
 g.ret(Allowed=g.get('AlphaSniperLockAllowed'))
 g.node('comment',text='At most four living Alpha snipers may enter source AttackState 3 (direction locked). Count actual current states instead of maintaining a separate reservation list. Recovery, death and stop therefore release the slot automatically.',x=-400,y=-440,w=2400,h=150);g.build()
 g=Graph(ENEMY,'DeferAlphaSniperLock');g.set('StateEndsAt',g.op('Add_DoubleDouble',g.now(),.15));g.set('DebugState','WAITING FOR SHOT WINDOW')
 g.node('comment',text='Keep tracking while all four lock slots are occupied. Retry after 0.15 seconds. The original lock duration and saved direction remain unchanged after a slot becomes available.',x=-400,y=-440,w=2400,h=150);g.build()
 original=next(g for g in before['graphs'] if g['name']=='TacticalUpdateAttack')
 lock=next(n for n in original['nodes'] if n['title']=='Set AttackState' and any(p['name']=='AttackState' and p['default']=='3' for p in n['pins']))
 previous=next(e for e in lock['edges'] if e['direction']=='in' and e['pin']=='execute')
 run('graph',ENEMY,graph='TacticalUpdateAttack',clear=False,nodes=[
  dict(id='Alpha four-sniper lock gate',kind='call',function='CanEnterAlphaSniperLock',x=1800,y=-850),
  dict(id='Lock slot available',kind='branch',x=2200,y=-850),
  dict(id='Continue tracking while waiting',kind='call',function='DeferAlphaSniperLock',x=2600,y=-550),
 ],links=[[previous['node'],previous['other_pin'],'Alpha four-sniper lock gate','execute'],['Alpha four-sniper lock gate','then','Lock slot available','execute'],['Alpha four-sniper lock gate','Allowed','Lock slot available','Condition'],['Lock slot available','then',lock['id'],'execute'],['Lock slot available','else','Continue tracking while waiting','execute']])
 after=run('inspect',ENEMY)
 for old in before['graphs']:
  updated=next(g for g in after['graphs'] if g['name']==old['name'])
  assert {n['id'] for n in old['nodes']}.issubset({n['id'] for n in updated['nodes']})
 file=ROOT/'Content'/(ENEMY.removeprefix('/Game/')+'.uasset');file.chmod(file.stat().st_mode|0o200)
 assert unreal.EditorAssetLibrary.save_asset(ENEMY,only_if_is_dirty=False)
 (ROOT/'Saved/Alpha/sniper-lock-authoring.json').write_text(json.dumps(dict(original_nodes_retained=True,maximum_locked_snipers=4,retry_seconds=.15,source_warning_and_shot_direction_preserved=True,runtime_acceptance='pending'),indent=2))
main()
