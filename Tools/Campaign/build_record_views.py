from common import *
from record_schema import RECORD_FIELDS
# Align older archives without inventing missing precision; retain original text verbatim.
signature(G,'EnsureStructuredRecords')
g=Graph(G,'EnsureStructuredRecords');count=g.pure(ARRAY,'Array_Length',TargetArray=g.get('RecordTitles'))
def align(title,index):
 for col,typ,field in RECORD_FIELDS:
  def missing(col=col,typ=typ):
   if col=='RecordResults':item=g.pure(MATH,'SelectString',A='COMPLETED',B=g.pure(MATH,'SelectString',A='TERMINATED',B='ARCHIVED',bPickA=g.pure(STR,'Contains',SearchIn=title,Substring='TERMINATED',bUseCase=False,bSearchFromEnd=False)),bPickA=g.pure(STR,'Contains',SearchIn=title,Substring='COMPLETED',bUseCase=False,bSearchFromEnd=False))
   elif col=='RecordIds':item=g.pure(STR,'Conv_StringToInt',InString=g.pure(STR,'RightChop',SourceString=title,Count=6))
   elif typ=='bool':item=g.pure(SYS,'MakeLiteralBool',Value=True)
   else:item=g.pure(SYS,'MakeLiteralDouble' if typ=='float' else 'MakeLiteralInt',Value=-1)
   g.do(ARRAY,'Array_Add',TargetArray=g.get(col),NewItem=item)
  g.if_(g.op('LessEqual_IntInt',g.pure(ARRAY,'Array_Length',TargetArray=g.get(col)),index),missing)
g.each(g.get('RecordTitles'),align);g.set('Version',2);g.build();hook(G,'LoadArchive','EnsureStructuredRecords')
# Ensure old arrays are aligned before the next record is appended, too.
old=inspect_graph(G,'ArchiveTestRecord')
if not any(n.get('function')=='EnsureStructuredRecords' for n in old['nodes']):prefix(G,'ArchiveTestRecord',lambda g:g.call('EnsureStructuredRecords'))
signature(G,'SelectUIRecord',[param('Index','int')])
for col,typ,field in RECORD_FIELDS:v(G,'UI'+col.removeprefix('Record'),typ,False if typ=='bool' else '' if typ=='string' else -1)
v(G,'UICanContinue');v(G,'UILegacyText','string','');v(G,'UIRecordIndex','int',-1)
g=Graph(G,'SelectUIRecord');g.set('UIRecordIndex',g.inp('Index'));g.set('UICanContinue',False);g.set('UILegacyText','')
def current():
 for col,typ,field in RECORD_FIELDS:
  value=g.get(field) if field else False if col=='RecordLegacy' else g.pure(MATH,'SelectString',A='ACTIVE',B=g.pure(MATH,'SelectString',A='COMPLETED',B='TERMINATED',bPickA=g.get('Completed')),bPickA=g.get('HasCheckpoint'))
  g.set('UI'+col.removeprefix('Record'),value)
 g.set('UICanContinue',g.get('HasCheckpoint'))
def historical():
 for col,typ,field in RECORD_FIELDS:g.set('UI'+col.removeprefix('Record'),at(g,g.get(col),g.inp('Index')))
 g.set('UILegacyText',at(g,g.get('RecordDetails'),g.inp('Index')))
g.if_(g.op('Less_IntInt',g.inp('Index'),0),current,lambda:g.if_(g.op('Less_IntInt',g.inp('Index'),g.pure(ARRAY,'Array_Length',TargetArray=g.get('RecordTitles'))),historical));g.build();compile_save(G)
print('CAMPAIGN_RECORD_VIEWS_DONE')
