from ui_v2_common import *
p=Page(A,'T_UI_GP_Archive_Backdrop')
for name in ['Gallery','Dossier','Debrief','Death','Reveal','Help']:p.group('V2_'+name)
p.text('Archive.Title',parent='V2_Gallery');p.text('Archive.Subtitle',parent='V2_Gallery');p.text('Archive.Footer.Dialogue',parent='V2_Gallery')
p.button('V2_New','Archive.Action.NewFile.Label',[(1342,64,250,55),(1050,50,230,55),(2002,64,250,55)],'V2_Gallery');p.button('V2_Back','Archive.Action.Back.Label',[(1608,64,216,55),(1296,50,240,55),(2268,64,216,55)],'V2_Gallery')
p.text('Archive.Range',[(905,69,375,32),(660,54,340,32),(1520,69,425,32)],'V2_Gallery',align='right')
p.text('Archive.Page',[(985,107,290,26),(715,94,285,26),(1645,107,300,26)],'V2_Gallery',align='right')
p.panel('V2_CurrentBand',[(96,164,1728,76),(64,145,1472,75),(96,164,2388,76)],'V2_Gallery',.8)
p.text('Archive.Current.Label',[(120,188,195,30),(88,165,170,30),(120,188,195,30)],'V2_Gallery')
p.text('Archive.Current.RecordId',[(330,188,780,32),(285,165,700,32),(330,188,1200,32)],'V2_Gallery')
p.button('V2_Resume','Archive.Current.Action.Label',[(1430,175,380,52),(1150,156,370,52),(2090,175,380,52)],'V2_Gallery')
for i in range(8):
 rs=[]
 for k,(bw,bh) in enumerate(SIZE):
  cols=[3,2,4][k];cw=[552,718,579][k];ch=[320,272,320][k];left=[96,64,96][k];top=[264,244,264][k];gap=[36,36,24][k]
  rs.append((left+(i%cols)*(cw+gap),top+(i//cols)*(ch+28),cw,ch))
 p.add('V2_Card'+str(i),cls(CARD),rs,{'Visibility':'Collapsed'},'V2_Gallery')
p.text('Archive.Empty.Title',[(650,340,700,48),(440,305,720,48),(980,340,700,48)],'V2_Gallery')
p.text('Archive.Empty.Body1',[(560,420,800,80),(400,385,800,80),(890,420,800,80)],'V2_Gallery',align='center')
p.text('Archive.Prompt.Prefix',[(1180,996,650,34),(850,831,680,34),(1840,996,650,34)],'V2_Gallery',text='INTERFACE / [ARROWS] SELECT  [ENTER] OPEN  [Q / E] PAGE  [ESC] BACK',align='right')
p.button('V2_Prev','Archive.Prev',[(96,952,180,40),(1050,108,175,32),(96,952,180,40)],'V2_Gallery');p.button('V2_Next','Archive.Next',[(290,952,180,40),(1240,108,175,32),(290,952,180,40)],'V2_Gallery')
# Dossier, completion and death use the same four-column telemetry grid, with distinct text IDs.
stat_rows={}
for group,prefix_ in [('Debrief','Debrief'),('Death','Death')]:
 parent='V2_'+group
 p.text(prefix_+'.Title',[(96,64,1200,55),(64,48,1060,55),(96,64,1650,55)],parent)
 p.text(prefix_+'.Subtitle',[(96,122,1200,36),(64,110,1100,36),(96,122,1600,36)],parent)
 p.text(prefix_+'.FileId',[(1370,72,450,34),(1110,58,420,34),(2030,72,450,34)],parent,align='right')
 grids=[]
 for k,(bw,bh) in enumerate(SIZE):
  margin=64 if k==1 else 96;gap=26;cw=(bw-2*margin-3*gap)/4;grids.append((margin,180 if k==1 else 192,cw,560 if k==1 else 640,gap))
 def rect(column,y,h=35,offset=22,width=None):return [(m+column*(cw+gap)+offset,top+y,cw-2*offset if width is None else width,h) for m,top,cw,height,gap in grids]
 for c in [0,1]:p.panel('V2_'+group+'Panel'+str(c),[(m+c*(cw+gap),top,cw,height) for m,top,cw,height,gap in grids],parent)
 if group=='Debrief':
  p.text('Debrief.Identity.Label',rect(0,24),parent);p.art('V2_Subject','T_UI_GP_Debrief_SubjectGlyph',[(x+60,y+75,w-120,180) for x,y,w,h in [(m,top,cw,height) for m,top,cw,height,gap in grids]],'#B7E6FF',.9,parent)
  p.text('Debrief.Identity.Designation',rect(0,280,60),parent);p.text('Debrief.Identity.Greeting',rect(0,355,115),parent);p.button('V2_Replay','Debrief.Identity.Action',rect(0,485,55),parent)
 else:
  p.art('V2_Flatline','T_UI_GP_Death_FlatlineTrace',rect(0,40,100), '#74D9FF',1,parent)
  p.text('Death.State.Explanation',rect(0,170,140),parent);p.grid('V2_DeathProgress',[('Death.RoundReached.Label','Death.RoundReached.Value'),('Death.RoundsCleared.Label','Death.RoundsCleared.Value')],rect(0,340,168),parent)
 timekey='CompletionTime' if group=='Debrief' else 'ElapsedTime';envkey='FinalEnv' if group=='Debrief' else 'LastEnv'
 p.stack('V2_'+group+'Time',[prefix_+'.'+timekey+'.Label',prefix_+'.'+timekey+'.Value'],rect(1,16,150),parent)
 p.stack('V2_'+group+'Environment',[prefix_+'.'+envkey+'.Label',prefix_+'.'+envkey+'.Value'],rect(1,180,132),parent)
 p.text(prefix_+'.Group.Combat.Label',rect(1,350),parent)
 p.grid('V2_'+group+'Combat',[(prefix_+'.Kills.Label',prefix_+'.Kills.Value'),(prefix_+'.DamageReceived.Label',prefix_+'.DamageReceived.Value')],rect(1,400,136),parent,(.48,.52))
 p.text(prefix_+'.Group.Hits.Label',rect(2,0),parent)
 p.grid('V2_'+group+'Hits',[(prefix_+'.'+key_+'.Label',prefix_+'.'+key_+'.Value') for key_ in ['HeadHitRate','ShotsFired','RegionHits','HeadHits']],rect(2,64,432),parent,(.48,.52))
 p.text(prefix_+'.Group.Weapons.Label',rect(3,0),parent)
 for j,(short,weapon) in enumerate([('PST','Pistol'),('AR','Rifle'),('SG','Shotgun'),('MG','MachineGun')]):
  rr=rect(3,58+84*j,40)
  p.add('V2_'+group+short+'Icon',IMG,[(x,y,85,40) for x,y,w,h in rr],{'Visibility':'HitTestInvisible','Brush':f"(ResourceObject=Texture2D'/Game/Alpha/ShopV2/UI/Weapons/T_UI_Weapon_{weapon}.T_UI_Weapon_{weapon}',DrawAs=Image)"},parent)
  p.grid('V2_'+group+short+'Metric',[(prefix_+'.'+short+'Damage.Abbr',prefix_+'.'+short+'Damage.Value')],[(x+94,y,w-94,40) for x,y,w,h in rr],parent,(.28,.72))
 p.text(prefix_+'.Group.Damage.Label',[(x,y if i!=1 else y-50,w,h) for i,(x,y,w,h) in enumerate(rect(3,415))],parent)
 p.grid('V2_'+group+'Damage',[(prefix_+'.HealthDamage.Label',prefix_+'.HealthDamage.Value'),(prefix_+'.ShieldDamage.Label',prefix_+'.ShieldDamage.Value')],[(x,y if i!=1 else y-50,w,140 if i!=1 else 120) for i,(x,y,w,h) in enumerate(rect(3,460))],parent,(.48,.52))
 for j,(n,label_,width) in enumerate([('NewTest','NewTest',335),('Archive','Archive',310),('Menu','MainMenu',185),('Exit','Exit',210)]):
  x=[96,457,793,1004][j];p.button('V2_'+group+n,prefix_+'.Action.'+label_+'.Label',[(x,856,width,58),(x-32,762,width,56),(x,856,width,58)],parent)
 p.text(prefix_+'.Footer.Dialogue',[(136,996,1180,55),(104,828,1060,55),(136,996,1750,55)],parent)
 p.text(prefix_+'.Help.Key',[(1700,995,130,32),(1390,830,140,32),(2360,995,130,32)],parent,text='[H] STATS HELP',align='right')
# Revealed identity is shown only after completion.
p.art('V2_RevealIdentity','T_UI_GP_Debrief_IdentityFrame',[(560,225,800,540),(430,175,740,500),(890,225,800,540)],'#FFFFFF',1,'V2_Reveal', (64,64,64,64))
for id,rs in [('Reveal.Title',[(480,90,960,70),(320,70,960,70),(810,90,960,70)]),('Reveal.Status',[(580,172,760,40),(420,145,760,40),(910,172,760,40)]),('Reveal.Card.Seal',[(620,260,680,35),(470,210,660,35),(950,260,680,35)]),('Reveal.Card.Designation',[(620,360,680,55),(470,300,660,55),(950,360,680,55)]),('Reveal.Card.Greeting',[(620,450,680,100),(470,385,660,100),(950,450,680,100)]),('Reveal.Card.Archived',[(620,590,680,80),(470,515,660,80),(950,590,680,80)])]:p.text(id,rs,'V2_Reveal',align='center')
p.button('V2_RevealContinue','Reveal.Prompt.Continue.Label',[(760,820,400,64),(600,720,400,60),(1090,820,400,64)],'V2_Reveal')
# Detailed read-only folder sheet. All figures get wide value containers.
p.art('V2_DossierSheet','T_UI_GP_Archive_DossierSheet',[(96,142,1728,790),(64,130,1472,675),(96,142,2388,790)],'#FFFFFF',1,'V2_Dossier',(240,56,24,24))
p.text('Dossier.Breadcrumb',[(96,60,1250,40),(64,45,1100,40),(96,60,1900,40)],'V2_Dossier')
p.text('Dossier.RecordId',[(130,214,700,55),(98,210,600,50),(130,214,950,55)],'V2_Dossier')
p.text('Dossier.StatusBadge',[(1410,220,370,38),(1150,218,340,38),(2070,220,370,38)],'V2_Dossier',align='right')
p.add('V2_DossierThumb',IMG,[(235,300,270,270),(185,285,225,225),(261,300,338,338)],{'Visibility':'HitTestInvisible'},'V2_Dossier')
p.text('Dossier.StatusNote.Body',[(130,620,480,155),(98,540,400,155),(130,680,600,125)],'V2_Dossier')
p.add('V2_LegacyScroll','/Script/UMG.ScrollBox',[(130,620,480,190),(98,540,400,155),(130,680,600,125)],{'Visibility':'Collapsed'},'V2_Dossier')
p.text('Dossier.LegacyBody',[(0,0,460,210),(0,0,380,190),(0,0,580,165)],'V2_LegacyScroll');p.positions.pop(ident('Dossier.LegacyBody'))
dossier_metrics=[('Time.Active','Seconds'),('Time.Kills','Kills'),('Time.DamageReceived','Taken'),('Progress.Cleared','Cleared'),('Hits.HeadHitRate','Rate'),('Hits.ShotsFired','Shots'),('Hits.RegionHits','Hits'),('Hits.HeadHits','Heads'),('Enemy.Health','Body'),('Enemy.Shield','Shield'),('Weapons.PST','PST'),('Weapons.AR','AR'),('Weapons.SG','SG'),('Weapons.MG','MG')]
for c in range(2):
 rows=[]
 for key_,field in dossier_metrics[c*7:(c+1)*7]:
  rows.append(('Dossier.'+key_+('.Abbr' if key_.startswith('Weapons.') else '.Label'),'Dossier.'+key_+'.Value'))
 rects=[]
 for k,(bw,bh) in enumerate(SIZE):
  start=[665,545,810][k];cw=[545,455,790][k];rects.append((start+c*(cw+40),300 if k!=1 else 282,cw,490 if k!=1 else 406))
 p.grid('V2_DossierMetrics'+str(c),rows,rects,'V2_Dossier')
p.button('V2_DossierBack','Dossier.Action.Back.Label',[(130,845,310,58),(98,729,310,55),(130,845,310,58)],'V2_Dossier');p.button('V2_DossierContinue','Dossier.Action.Continue.Label',[(465,845,420,58),(433,729,420,55),(465,845,420,58)],'V2_Dossier')
p.text('Dossier.Footer.Dialogue',[(136,996,1500,50),(104,828,1200,50),(136,996,2000,50)],'V2_Dossier')
# Definition overlay never masks gameplay; it is only opened from telemetry pages.
p.panel('V2_HelpPanel',[(620,330,1100,450),(420,245,1100,450),(950,330,1100,450)],'V2_Help',1)
for i,id in enumerate(['Debrief.Help.Title','Debrief.Help.Def1','Debrief.Help.Def2','Debrief.Help.Def3','Debrief.Help.Def4']):p.text(id,[(660,365+76*i,1020,70),(460,280+76*i,1020,70),(990,365+76*i,1020,70)],'V2_Help',text='TELEMETRY DEFINITIONS / [H / ESC] CLOSE' if i==0 else None)
p.build()
# Remaining logic is kept in a separate file so layout can be revised without save-game changes.
exec((ROOT/'Tools/Campaign/archive_v2_logic.py').read_text())
print('CAMPAIGN_ARCHIVE_V2_DONE')
