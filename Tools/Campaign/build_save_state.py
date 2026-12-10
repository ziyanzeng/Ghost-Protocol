from common import *
from record_schema import RECORD_FIELDS
SG='/Game/Alpha/Campaign/BP_TestArchiveSave'
run('create',SG,parent='/Script/Engine.SaveGame')
FIELDS=[('CheckpointStage','int',1),('Stage','int',1),('TravelPending','bool','false'),('HasSnapshot','bool','false'),('FreshRun','bool','true'),('TotalKills','int',0),('SavedBalance','int',0),('SavedHealth','float',500),('SavedDoubleJump','bool','false'),('SavedActiveSlot','int',1),('SavedSlot1','int',1),('SavedSlot2','int',-1),('Deaths','int',0),('Completed','bool','false'),('Version','int',1),('ActiveRecordId','int',0),('NextRecordId','int',1),('HasCheckpoint','bool','false'),('NeedLogout','bool','true'),('StatsEnabled','bool','false'),('Archived','bool','false'),('RunSeconds','float',0),('DamageTaken','float',0),('HeadHits','int',0),('ConfirmedHits','int',0),('ShotsFired','int',0),('BodyDamage','float',0),('ShieldDamage','float',0)]
FIELDS += [('RoundsCleared','int',0)] + [('WeatherRound'+str(i),'int',0) for i in range(1,13)]
FIELDS += [('Saved'+n,'int',0) for n in LEVELS]
for short,bp,kind in WEAPONS:FIELDS += [('Own'+short,'bool','false'),('Mag'+short,'int',0),('Reserve'+short,'int',0),('Mode'+short,'int',0),('Damage'+short,'float',0)]
for bp in [G,SG]:
 for n,t,value in FIELDS:v(bp,n,t,value)
 for n,t in [('SavedItems','name'),('RecordTitles','string'),('RecordDetails','string')]+[(n,t) for n,t,_ in RECORD_FIELDS]:v(bp,n,t,'','','array')
compile_save(SG)
v(G,'ArchiveLoaded');v(G,'SaveSucceeded');v(G,'SaveObject','object','None',cls(SG));v(G,'RecordText','string','');v(G,'RecordLabel','string','')
for fn in ['LoadArchive','PersistArchive','NewTestRecord']:signature(G,fn)
signature(G,'ArchiveTestRecord',[param('Result','string')])
fields=[f[0] for f in FIELDS]+['SavedItems','RecordTitles','RecordDetails']+[n for n,_,_ in RECORD_FIELDS]
g=Graph(G,'LoadArchive')
def load():
 g.set('ArchiveLoaded',True)
 def existing():
  obj=g.cast(g.do(GAME,'LoadGameFromSlot',SlotName='GhostProtocol_TestRecords_v1',UserIndex=0),cls(SG));g.set('SaveObject',obj)
  for n in fields:g.set(n,g.get(n,obj,cls(SG)))
  g.set('TravelPending',False);g.set('StatsEnabled',False)
 g.if_(g.pure(GAME,'DoesSaveGameExist',SlotName='GhostProtocol_TestRecords_v1',UserIndex=0),existing)
g.if_(no(g,g.get('ArchiveLoaded')),load);g.build()
g=Graph(G,'PersistArchive')
g.if_(no(g,g.valid(g.get('SaveObject'))),lambda:g.set('SaveObject',g.cast(g.do(GAME,'CreateSaveGameObject',SaveGameClass=cls(SG)),cls(SG))))
obj=g.get('SaveObject')
for n in fields:g.set(n,g.get(n),obj,cls(SG))
g.if_(g.get('HasCheckpoint'),lambda:g.set('Stage',g.get('CheckpointStage'),obj,cls(SG)))
g.set('SaveSucceeded',g.do(GAME,'SaveGameToSlot',SaveGameObject=obj,SlotName='GhostProtocol_TestRecords_v1',UserIndex=0));g.build()
g=Graph(G,'NewTestRecord')
# Retain unfinished prior records when the user explicitly starts another test.
g.if_(both(g,g.op('Greater_IntInt',g.get('ActiveRecordId'),0),no(g,g.get('Archived'))),lambda:g.call('ArchiveTestRecord',Result='SUPERSEDED'))
for n,t,value in FIELDS:
 if n not in ['NextRecordId','Version']:g.set(n,value)
for i in range(1,13,2):
 g.set('WeatherRound'+str(i),g.pure(MATH,'RandomIntegerInRange',Min=0,Max=5))
 g.set('WeatherRound'+str(i+1),g.op('Percent_IntInt',g.op('Add_IntInt',g.get('WeatherRound'+str(i)),g.pure(MATH,'RandomIntegerInRange',Min=1,Max=5)),6))
g.set('ActiveRecordId',g.get('NextRecordId'));g.set('NextRecordId',g.op('Add_IntInt',g.get('NextRecordId'),1));g.set('HasCheckpoint',True);g.call('PersistArchive');g.build()
g=Graph(G,'ArchiveTestRecord')
def archive():
 seconds=g.pure(MATH,'FTrunc',A=g.get('RunSeconds'));minutes=g.op('Divide_IntInt',seconds,60);remaining=g.op('Percent_IntInt',seconds,60)
 time=cat(g,cat(g,num(g,minutes),'m '),cat(g,num(g,remaining),'s'))
 label=cat(g,cat(g,'TEST #',num(g,g.get('ActiveRecordId'))),cat(g,'  /  ',g.inp('Result')));g.set('RecordLabel',label)
 details=cat(g,label,cat(g,'\nENVIRONMENTS  ',cat(g,num(g,g.pure(MATH,'Min',A=6,B=g.op('Divide_IntInt',g.op('Add_IntInt',g.get('Stage'),1),2))),' / 6')))
 details=cat(g,details,cat(g,'\nROUNDS CLEARED  ',cat(g,num(g,g.get('RoundsCleared')),' / 12')))
 details=cat(g,details,cat(g,'\nROUND REACHED  ',cat(g,num(g,g.get('Stage')),' / 12')))
 details=cat(g,details,cat(g,'\nACTIVE RUN TIME  ',time))
 for caption,field in [('CONFIRMED KILLS','TotalKills'),('ROUNDS FIRED','ShotsFired'),('CONFIRMED REGION HITS','ConfirmedHits'),('HEAD HITS','HeadHits')]:details=cat(g,details,cat(g,'\n'+caption+'  ',num(g,g.get(field))))
 rate=g.pure(MATH,'Round',A=mul(g,div(g,g.get('HeadHits'),g.pure(MATH,'Max',A=1,B=g.get('ConfirmedHits'))),100));details=cat(g,details,cat(g,'\nHEAD HIT RATE  ',cat(g,num(g,rate),'%')))
 for caption,field in [('DAMAGE RECEIVED','DamageTaken'),('TARGET HEALTH DAMAGE','BodyDamage'),('SHIELD DAMAGE','ShieldDamage'),('PST DAMAGE','DamagePST'),('AR DAMAGE','DamageAR'),('SG DAMAGE','DamageSG'),('MG DAMAGE','DamageMG')]:details=cat(g,details,cat(g,'\n'+caption+'  ',num(g,g.pure(MATH,'Round',A=g.get(field)))))
 details=cat(g,details,'\n\nHead hit rate: head hits / confirmed direct region hits.\nWeapon damage includes effective health and shield damage.\nTime excludes pause, loading and the initial link check.')
 g.set('RecordText',details);g.do(ARRAY,'Array_Add',TargetArray=g.get('RecordTitles'),NewItem=g.get('RecordLabel'));g.do(ARRAY,'Array_Add',TargetArray=g.get('RecordDetails'),NewItem=g.get('RecordText'))

 for column,typ,field in RECORD_FIELDS:
  item=g.get(field) if field else g.inp('Result') if column=='RecordResults' else g.pure(SYS,'MakeLiteralBool',Value=False)
  g.do(ARRAY,'Array_Add',TargetArray=g.get(column),NewItem=item)
 g.set('Archived',True);g.set('HasCheckpoint',False);g.set('StatsEnabled',False);g.call('PersistArchive')
g.if_(no(g,g.get('Archived')),archive);g.build();compile_save(G)
(ROOT/'Tools/Campaign/save_fields.json').write_text(json.dumps(fields,indent=2))
