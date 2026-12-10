from common import *
run('create',G,parent='/Script/Engine.GameInstance')
for n,t,val in [('Stage','int',1),('TravelPending','bool','false'),('HasSnapshot','bool','false'),('FreshRun','bool','true'),('TotalKills','int',0),('SavedBalance','int',0),('SavedHealth','float',500),('SavedDoubleJump','bool','false'),('SavedActiveSlot','int',1),('SavedSlot1','int',1),('SavedSlot2','int',-1),('Deaths','int',0),('Completed','bool','false')]:v(G,n,t,val)
for n in LEVELS:v(G,'Saved'+n,'int',0)
v(G,'SavedItems','name','','','array')
for short,bp,kind in WEAPONS:
 v(G,'Own'+short);v(G,'Mag'+short,'int',0);v(G,'Reserve'+short,'int',0);v(G,'Mode'+short,'int',0)
compile_save(G)
# Exact per-round roster, no extra hidden batches after stage 8.
for i,kind in enumerate(['Basic','Fast','Tank','Sniper']):
 values='('+','.join(str(r[i]) for r in ROSTERS)+')'
 for bp in [D,AD]:run('defaults',bp,props={'Roster'+kind:values})
g=Graph(D,'BuildAlphaRoster');g.set('RosterBatchCount',1);g.set('RosterStageTheme',0);g.set('RosterBatchTheme',0)
g.set('RosterRow',g.pure(MATH,'Clamp',Value=g.op('Subtract_IntInt',g.inp('Stage'),1),Min=0,Max=11))
values={n:at(g,g.get('Roster'+n),g.get('RosterRow')) for n in ['Basic','Fast','Tank','Sniper']}
total=g.op('Add_IntInt',g.op('Add_IntInt',values['Basic'],values['Fast']),g.op('Add_IntInt',values['Tank'],values['Sniper']))
g.set('RosterSize',total);g.ret(**values,Count=g.get('RosterSize'),Theme=g.pure(SYS,'MakeLiteralInt',Value=0),Batches=g.pure(SYS,'MakeLiteralInt',Value=1));g.build()
for bp in [D,AD]:compile_save(bp)
# The teammate menu is retained, but its old opt-out must not disable campaign maps.
g=Graph(GUI,'DisableMinimap');tactical=g.cast(g.pure(CTRL,'GetHUD',self=g.inp('Controller')),cls(H));g.set('MinimapEnabled',True,tactical,cls(H));g.build();compile_save(GUI)
(ROOT/'Saved/Campaign/foundation.json').write_text(json.dumps(dict(maps=MAPS,rosters=ROSTERS)))
