"""Independent native text cells replace the old multiline supply stat paragraphs."""
from ui_v2_common import *
p=Page.__new__(Page);p.bp=SHOP;p.widgets=[];p.positions={};p.texts=[];p.cells={};p.buttons={};p.grid_rows=[]
rows=[('Health','HEALTH'),('Walk','WALK'),('Sprint','SPRINT'),('Regen','REGEN'),('KillHeal','KILL HEAL'),('Jump','JUMP'),('Damage','DAMAGE'),('FireRate','FIRE RATE'),('Reload','RELOAD'),('Recoil','RECOIL'),('Ricochet','RICOCHET'),('Pierce','PIERCE')]
for name,label in rows:
 for suffix,copy in [('Label',label),('Value','--')]:
  key='Supply.Stats.'+name+'.'+suffix;TYPE[key]={**TYPE['Dossier.Time.Kills.'+suffix],'id':key,'source_key':key,'size_1080':16,'size_compact_logical':16};COPY[key]=copy
for j,(x,w) in enumerate([(1000,260),(1280,270)]):p.grid('V2_SupplyStatsGrid'+str(j),[('Supply.Stats.'+name+'.Label','Supply.Stats.'+name+'.Value') for name,_ in rows[j*6:(j+1)*6]],(x,604,w,162),'Body',(.44,.56))
run('widget',SHOP,widgets=p.widgets)
for id in p.texts:v(SHOP,'Font_'+ident(id),'struct',font(id),'/Script/SlateCore.SlateFontInfo')
for fn in ['InitializeSupplyStatGrid','RefreshSupplyStatGrid']:signature(SHOP,fn)
g=Graph(SHOP,'InitializeSupplyStatGrid')
for n in ['Vitals','Combat']+['Stat'+name for name in ['Health','Walk','Sprint','Regen','KillHeal','DoubleJump','Damage','FireRate','Reload','Recoil','Ricochet','Pierce']]:visible(g,n,False)
for id in p.texts:g.do(TB,'SetFont',self=g.get(ident(id)),InFontInfo=g.get('Font_'+ident(id)))
g.build();hook(SHOP,'InitializeTerminal','InitializeSupplyStatGrid')
g=Graph(SHOP,'RefreshSupplyStatGrid');player=g.get('Player')
def refresh():
 def val(n):return g.get(n,player,cls(P))
 def text_(name,text):tx(g,'Supply.Stats.'+name+'.Value',text)
 text_('Health',cat(g,number(g,val('Current HP')),cat(g,' / ',cat(g,number(g,val('Max HP')),' HP'))))
 walk=g.get('MaxWalkSpeed',g.get('CharacterMovement',player,cls(P)),'/Script/Engine.CharacterMovementComponent');walk=g.pure(MATH,'SelectFloat',A=div(g,walk,val('AlphaSprintMultiplier')),B=walk,bPickA=val('AlphaSprinting'));walk=div(g,walk,100)
 text_('Walk',cat(g,number(g,walk,1),' m/s'));text_('Sprint',cat(g,number(g,mul(g,walk,val('AlphaSprintMultiplier')),1),' m/s'));text_('Regen',cat(g,number(g,val('AlphaRegenPerSecond'),1),' HP/s'))
 heal=mul(g,val('HealLevel'),.005);text_('KillHeal',cat(g,number(g,mul(g,heal,100),1),cat(g,'% / ',cat(g,number(g,mul(g,heal,val('Max HP'))),' HP'))));text_('Jump',g.pure(MATH,'SelectString',A='UNLOCKED',B='LOCKED',bPickA=val('DoubleJumpUnlocked')))
 weapon=g.cast(val('Active Weapon Component'),cls(W))
 for name,field in [('Damage','Damage Multiplier'),('FireRate','Fire Rate Multiplier'),('Reload','Reload Multiplier')]:
  # Weapon reload's authoritative stat is Reload Speed Multiplier.
  if name=='Reload':field='Reload Speed Multiplier'
  text_(name,cat(g,'+',cat(g,number(g,mul(g,sub(g,g.get(field,weapon,cls(W)),1),100)),'%')))
 text_('Recoil',cat(g,'-',cat(g,number(g,mul(g,sub(g,1,val('AlphaRecoilMultiplier')),100)),'%')))
 decay=g.pure(MATH,'SelectInt',A=50,B=g.pure(MATH,'SelectInt',A=55,B=60,bPickA=eq(g,val('BounceLevel'),2)),bPickA=g.op('LessEqual_IntInt',val('BounceLevel'),1));text_('Ricochet',cat(g,number(g,val('BounceLevel')),cat(g,' / ',cat(g,number(g,decay),'% retained'))))
 pierce=g.pure(SYS,'MakeLiteralDouble',Value=0)
 for level,pct in [(1,25),(2,40),(3,55)]:pierce=g.pure(MATH,'SelectFloat',A=pct,B=pierce,bPickA=eq(g,val('PierceLevel'),level))
 text_('Pierce',cat(g,number(g,pierce),'%'))
g.if_(g.valid(player),refresh);g.build();hook(SHOP,'RefreshTerminal','RefreshSupplyStatGrid');compile_save(SHOP)
( ROOT/'Saved/Campaign/UIV2/WBP_SupplyTerminal-layout.json').write_text(json.dumps(dict(texts=p.texts,positions=p.positions,cells=p.cells,grid_rows=p.grid_rows,buttons=p.buttons,parents={w['name']:w.get('parent','Body') for w in p.widgets},classes={w['name']:w['class'] for w in p.widgets}),indent=2))
print('SUPPLY_NATIVE_STAT_GRID_DONE')
