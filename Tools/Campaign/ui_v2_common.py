"""Native UMG builder for the audited campaign art; each text owns its font parameters."""
from common import *
import csv,re,math
SRC=ROOT/'SourceArt/CampaignUI_v2';BASE='/Game/Alpha/Campaign/UI'
LAYOUT=json.loads((SRC/'data/GP_UI_Layout.json').read_text())
TYPE={e['id']:e for e in json.loads((SRC/'data/GP_UI_Typography.json').read_text())['elements']}
COPY={e['Key']:e['SourceString'] for e in csv.DictReader((SRC/'data/GP_UI_Text_en.csv').open(encoding='utf-8-sig'))}
# Native adaptation copy absent from the design's text registry.
TYPE['Death.Footer.Dialogue']={**TYPE['Debrief.Footer.Dialogue'],'id':'Death.Footer.Dialogue','source_key':'Death.Footer.Dialogue'}
COPY['Death.Footer.Dialogue']='Mission Control: Combat link lost. Telemetry archived.'
for key,source,text in [('Archive.Prev','Archive.Action.Back.Label','PREVIOUS'),('Archive.Next','Archive.Action.Back.Label','NEXT'),('Dossier.LegacyBody','Dossier.StatusNote.Body','')]:
 TYPE[key]={**TYPE[source],'id':key,'source_key':key};COPY[key]=text
TYPE['Dossier.LegacyBody'].update(size_1080=18,size_compact_logical=18,wrap='word')
ART={e['name']:e['package'] for e in json.loads((SRC/'import-manifest.json').read_text())['assets']}
ELEM={e['id']:e for s in LAYOUT['screens'].values() for e in s['elements']}
IMG='/Script/UMG.Image';CAN='/Script/UMG.CanvasPanel';SLOT='/Script/UMG.CanvasPanelSlot';BORDER='/Script/UMG.Border';BTN='/Script/UMG.Button';IN='/Script/Engine.KismetInputLibrary'
A='/Game/Alpha/Campaign/WBP_TestRecords';MENU='/Game/GroupD/UI/WBP_GameMenu';CARD=BASE+'/WBP_ArchiveFolder';TABLE=BASE+'/ST_CampaignEnglish.ST_CampaignEnglish'
SIZE=[(1920,1080),(1600,900),(2580,1080)]
def ident(s):return 'V2_'+re.sub('[^A-Za-z0-9_]','_',s)
def col(hex_,alpha=1):
 h=hex_.lstrip('#');r,g,b=[int(h[i:i+2],16)/255 for i in (0,2,4)];linear=lambda x:x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
 return f'(R={linear(r)},G={linear(g)},B={linear(b)},A={alpha})'
def font(id,compact=False):
 t=TYPE[id];size=t['size_compact_logical' if compact else 'size_1080']*.75
 return f"(FontObject=/Engine/EngineFonts/Roboto.Roboto,TypefaceFontName={t['typeface']},Size={size},LetterSpacing={t['umg_letter_spacing']})"
def st(g,key):return g.pure(TXT,'TextFromStringTable',TableId=TABLE,Key=key)
def tx(g,id,value,is_text=False,target=None,owner=''):
 g.do(TB,'SetText',self=g.get(ident(id),target,owner),InText=value if is_text else g.pure(TXT,'Conv_StringToText',InString=value))
def visible(g,name,value=True):g.do(WT,'SetVisibility',self=g.get(name),InVisibility=('SelfHitTestInvisible' if value else 'Collapsed'))
def number(g,value,places=0):return g.pure(TXT,'Conv_TextToString',InText=g.pure(TXT,'Conv_DoubleToText',Value=value,bUseGrouping=True,MinimumFractionalDigits=places,MaximumFractionalDigits=places))
def pc(g):return g.cast(g.pure(WT,'GetOwningPlayer'),cls(C))
def state(g):return g.cast(g.pure(GAME,'GetGameInstance'),cls(G))
def on(g,name,event='OnClicked'):
 n=g.node('bound',component=name,delegate=event);g.tail=[n.out('then')]
def key(g,name):return g.pure(IN,'EqualEqual_KeyKey',A=g.pure(IN,'GetKey',Input=g.inp('InKeyEvent')),B=name)
def sound(g,name='Select'):g.do(GAME,'PlaySound2D',Sound='/Game/Alpha/ShopV2/Audio/UI/SW_UI_'+{'Select':'Select_01','Confirm':'Purchase_Success_01','Back':'Equip_Drop_01','Denied':'Purchase_Fail_01'}[name],VolumeMultiplier=.7,PitchMultiplier=1,StartTime=0,bIsUISound=True)
def image(g,name,path):
 if isinstance(path,str) and path.startswith('/Game/') and '.' not in path:path+='.'+path.rsplit('/',1)[-1]
 g.do(IMG,'SetBrushFromTexture',self=g.get(name),Texture=path,bMatchSize=False)
def tactical_image(g,name,path):
 g.do(IMG,'SetBrushFromMaterial',self=g.get(name),Material=BASE+'/M_TacticalThumbnail')
 mid=g.do(IMG,'GetDynamicMaterial',self=g.get(name))
 g.do('/Script/Engine.MaterialInstanceDynamic','SetTextureParameterValue',self=mid,ParameterName='TacticalMap',Value=path+'.'+path.rsplit('/',1)[-1])
def change_slot(g,name,r):
 slot=g.cast(g.pure(WT,'GetSlot',self=g.get(name)),SLOT) if False else g.cast(g.get('Slot',g.get(name),WT),SLOT)
 g.do(SLOT,'SetPosition',self=slot,InPosition=f'(X={r[0]},Y={r[1]})');g.do(SLOT,'SetSize',self=slot,InSize=f'(X={r[2]},Y={r[3]})')
def idrect(id,index=0):
 r=ELEM[id]['layout'][['1080','compact','ultra'][index]];return (r['x'],r['y'],r['w'],r['h'])
class Page:
 def __init__(self,bp,background=None,sizes=SIZE):
  self.bp=bp;self.sizes=sizes;self.widgets=[];self.positions={};self.texts=[];self.buttons={};self.cells={};self.grid_rows=[];self.background=background
  run('create',bp,parent=USER)
  # Preserve legacy variables/graphs, but retire their visible root children.
  old=u.load_asset(bp);tree=u.find_object(old,'WidgetTree')
  if tree:
   for rootname in ['RootCanvas','Root']:
    root=u.find_object(tree,rootname)
    if root:
     for i in range(root.get_children_count()):
      child=root.get_child_at(i)
      if not child.get_name().startswith('V2_'):child.set_visibility(u.SlateVisibility.COLLAPSED)
  self.widgets=[dict(name='V2_Backdrop',**{'class':IMG},props={'Visibility':'HitTestInvisible' if background else 'Collapsed'},slot_props={'LayoutData':'(Offsets=(Left=0,Top=0,Right=0,Bottom=0),Anchors=(Minimum=(X=0,Y=0),Maximum=(X=1,Y=1)))','ZOrder':'10'}),dict(name='V2_Fit',**{'class':'/Script/UMG.ScaleBox'},props={'Stretch':'ScaleToFit','Visibility':'SelfHitTestInvisible'},slot_props={'LayoutData':'(Offsets=(Left=0,Top=0,Right=0,Bottom=0),Anchors=(Minimum=(X=0,Y=0),Maximum=(X=1,Y=1)))','ZOrder':'11'}),dict(name='V2_Size',**{'class':'/Script/UMG.SizeBox'},parent='V2_Fit',props={'WidthOverride':'1920','HeightOverride':'1080','bOverride_WidthOverride':'True','bOverride_HeightOverride':'True'}),dict(name='V2_Canvas',**{'class':CAN},parent='V2_Size',props={'Visibility':'SelfHitTestInvisible'})]
 def add(self,name,typ,rects,props=None,parent='V2_Canvas',**extra):
  rs=rects if isinstance(rects[0],(tuple,list)) else [rects]*3;r=rs[0]
  self.positions[name]=rs
  d=dict(name=name,**{'class':typ},parent=parent,x=r[0],y=r[1],w=r[2],h=r[3],props=props or {},**extra);self.widgets.append(d);return name
 def group(self,name):return self.add(name,CAN,[(0,0,*s) for s in self.sizes],{'Visibility':'SelfHitTestInvisible'})
 def art(self,name,asset,rects,tint='#74D9FF',alpha=1,parent='V2_Canvas',slice=None):
  path=ART[asset];props={'Visibility':'HitTestInvisible','ColorAndOpacity':col(tint,alpha),'Brush':f"(ResourceObject=Texture2D'{path}.{path.rsplit('/',1)[-1]}',DrawAs=Image)"}
  if slice:
   sz=next(e['size'] for e in json.loads((SRC/'data/GP_UI_Manifest.json').read_text())['assets'] if e['name'].replace('@2x','_2x')==asset);l,t,r,b=slice;props['Brush']=f"(ResourceObject=Texture2D'{path}.{path.rsplit('/',1)[-1]}',DrawAs=Box,Margin=(Left={l/sz[0]},Top={t/sz[1]},Right={r/sz[0]},Bottom={b/sz[1]}))"
  return self.add(name,IMG,rects,props,parent)
 def panel(self,name,rects,parent='V2_Canvas',alpha=.85):
  self.art(name+'Fill','T_UI_GP_Frame_Panel_Fill',rects,'#102B3B',alpha,parent,(24,24,24,24));self.art(name+'Frame','T_UI_GP_Frame_Panel_Border',rects,'#2D8FE8',.6,parent,(24,24,24,24))
 def text(self,id,rects=None,parent='V2_Canvas',text=None,align=None):
  t=TYPE[id];rs=rects or [idrect(id,i) for i in range(3)]
  if not isinstance(rs[0],(tuple,list)):rs=[rs]*3
  # Browser text bounds are content-sized, so allocate explicit breathing room.
  rs=[(x,y,w+8,h+5) for x,y,w,h in rs]
  self.texts.append(id);props={'Font':font(id),'ColorAndOpacity':'(SpecifiedColor='+col(t['color_hex'],t.get('opacity',1))+',ColorUseRule=UseColor_Specified)','ShadowOffset':'(X=0,Y=0)','Visibility':'HitTestInvisible','AutoWrapText':str(t['wrap']!='none'),'Justification':(align or t['align']).capitalize(),'LineHeightPercentage':str(t.get('line_height',1.2)/1.15)}
  return self.add(ident(id),TB,rs,props,parent,text=text if text is not None else COPY.get(t.get('source_key'),''),font=t['size_1080']*.75)
 def grid(self,name,rows,rects,parent='V2_Canvas',fractions=(.56,.44)):
  """Real UMG GridPanel. Every cell owns a SizeBox and an independent TextBlock."""
  rs=rects if isinstance(rects[0],(tuple,list)) else [rects]*3
  self.add(name,'/Script/UMG.GridPanel',rs,{'Visibility':'SelfHitTestInvisible'},parent)
  for row,ids in enumerate(rows):
   self.grid_rows.append(dict(grid=name,row=row,text_ids=list(ids)))
   for col_,id in enumerate(ids):
    cell=name+'_R'+str(row)+'C'+str(col_);sizes=[(rect[2]*fractions[col_],rect[3]/len(rows)) for rect in rs];self.cells[cell]=sizes
    self.widgets.append(dict(name=cell,**{'class':'/Script/UMG.SizeBox'},parent=name,props={'WidthOverride':str(sizes[0][0]),'HeightOverride':str(sizes[0][1]),'bOverride_WidthOverride':'True','bOverride_HeightOverride':'True'},slot_props={'Row':str(row),'Column':str(col_),'HorizontalAlignment':'HAlign_Fill','VerticalAlignment':'VAlign_Fill'}))
    self.text(id,[(0,0,w,h) for w,h in sizes],cell,align='left' if col_==0 else 'right');self.positions.pop(ident(id));self.widgets[-1]['slot_props']={'HorizontalAlignment':'HAlign_Fill','VerticalAlignment':'VAlign_Center','Padding':f'(Left={8 if col_ else 0},Top=0,Right={18 if col_==0 and len(ids)>1 else 0},Bottom=0)'}
    self.widgets[-1]['props']['AutoWrapText']='True' if col_==0 else 'False'
  return name
 def stack(self,name,ids,rects,parent='V2_Canvas'):
  return self.grid(name,[(id,) for id in ids],rects,parent,(1,))
 def button(self,name,id,rects,parent='V2_Canvas'):
  self.buttons[name]=ident(id)
  # Native Button owns hover/focus and hit target; the imported frame is its brush.
  path=ART['T_UI_GP_Frame_Button_Fill'];base=f"(ResourceObject=Texture2D'{path}.{path.rsplit('/',1)[-1]}',DrawAs=Box,Margin=(Left=.04,Top=.20,Right=.04,Bottom=.20),TintColor=(SpecifiedColor={{}},ColorUseRule=UseColor_Specified))"
  style='(Normal='+base.format(col('#193F53',.8))+',Hovered='+base.format(col('#28678C',1))+',Pressed='+base.format(col('#2D8FE8',1))+',Disabled='+base.format(col('#10212B',.6))+',NormalPadding=(Left=0,Top=0,Right=0,Bottom=0),PressedPadding=(Left=0,Top=0,Right=0,Bottom=0))'
  self.add(name,BTN,rects,{'WidgetStyle':style,'IsFocusable':'True'},parent)
  rs=rects if isinstance(rects[0],(tuple,list)) else [rects]*3
  self.text(id,[(x+24,y+(h-TYPE[id]['size_1080']*1.2)/2,w-48,TYPE[id]['size_1080']*1.3) for x,y,w,h in rs],parent)
  return name
 def build(self,reset_text_styles=False):
  run('widget',self.bp,widgets=self.widgets)
  # Preserve independently tuned parameters when only rebuilding layout.
  for id in self.texts:
   for compact,prefix_ in [(False,'Font_'),(True,'CompactFont_')]:
    name=prefix_+ident(id);exists=False
    try:u.get_default_object(u.load_class(None,cls(self.bp))).get_editor_property(name);exists=True
    except Exception:pass
    if reset_text_styles or not exists:v(self.bp,name,'struct',font(id,compact),'/Script/SlateCore.SlateFontInfo')
  v(self.bp,'V2Layout','int',-1);v(self.bp,'V2LayoutWanted','int',0);signature(self.bp,'LayoutV2')
  g=Graph(self.bp,'LayoutV2');xy=g.pure(MATH,'BreakVector2D',InVec=g.pure('/Script/UMG.WidgetLayoutLibrary','GetViewportSize'));aspect=div(g,xy.out('X'),g.pure(MATH,'FMax',A=xy.out('Y'),B=1));g.set('V2LayoutWanted',0)
  g.if_(g.op('Less_DoubleDouble',xy.out('Y'),900),lambda:g.set('V2LayoutWanted',1));g.if_(g.op('Greater_DoubleDouble',aspect,2.3),lambda:g.set('V2LayoutWanted',2))
  def layout():
   g.set('V2Layout',g.get('V2LayoutWanted'))
   for i,size in enumerate(self.sizes):
    def apply(i=i,size=size):
     g.do('/Script/UMG.SizeBox','SetWidthOverride',self=g.get('V2_Size'),InWidthOverride=size[0]);g.do('/Script/UMG.SizeBox','SetHeightOverride',self=g.get('V2_Size'),InHeightOverride=size[1])
     if self.background:image(g,'V2_Backdrop',ART[self.background+('_Ultrawide' if i==2 else '')])
     for name,rs in self.positions.items():change_slot(g,name,rs[i])
     for name,sizes in self.cells.items():
      g.do('/Script/UMG.SizeBox','SetWidthOverride',self=g.get(name),InWidthOverride=sizes[i][0]);g.do('/Script/UMG.SizeBox','SetHeightOverride',self=g.get(name),InHeightOverride=sizes[i][1])
     for id in self.texts:g.do(TB,'SetFont',self=g.get(ident(id)),InFontInfo=g.get(('CompactFont_' if i==1 else 'Font_')+ident(id)))
    g.if_(eq(g,g.get('V2Layout'),i),apply)
  g.if_(g.op('NotEqual_IntInt',g.get('V2Layout'),g.get('V2LayoutWanted')),layout);g.build()
  cdo=u.get_default_object(u.load_class(None,cls(self.bp)));cdo.set_editor_property('is_focusable',True)
  # Keep a machine-readable native layout manifest for runtime bounds checks.
  out=ROOT/'Saved/Campaign/UIV2';out.mkdir(exist_ok=True)
  (out/(self.bp.rsplit('/',1)[-1]+'-layout.json')).write_text(json.dumps(dict(texts=self.texts,positions=self.positions,cells=self.cells,grid_rows=self.grid_rows,buttons=self.buttons,parents={w['name']:w.get('parent','RootCanvas') for w in self.widgets},classes={w['name']:w['class'] for w in self.widgets}),indent=2))

def record(g,field):return g.get('UI'+field,state(g),cls(G))
def label_record(g):return cat(g,'TEST FILE ',g.pure(TXT,'Conv_TextToString',InText=g.pure(TXT,'Conv_IntToText',Value=record(g,'Ids'),bUseGrouping=False,MinimumIntegralDigits=4,MaximumIntegralDigits=10)))
def instance_label(g):return cat(g,'Instance-020',g.pure(TXT,'Conv_TextToString',InText=g.pure(TXT,'Conv_IntToText',Value=record(g,'Ids'),bUseGrouping=False,MinimumIntegralDigits=7,MaximumIntegralDigits=10)))
def numeric_record(g,field):return g.pure(MATH,'SelectString',A=number(g,record(g,field)),B='--',bPickA=g.op('GreaterEqual_DoubleDouble',record(g,field),0))
def hit_rate(g):return g.pure(MATH,'SelectString',A=cat(g,number(g,mul(g,div(g,record(g,'Heads'),g.pure(MATH,'Max',A=1,B=record(g,'Hits'))),100),1),'%'),B='--',bPickA=g.op('Greater_IntInt',record(g,'Hits'),0))
def time_record(g):
 seconds=g.pure(MATH,'FTrunc',A=record(g,'Seconds'));minutes=g.op('Divide_IntInt',seconds,60);sec=g.op('Percent_IntInt',seconds,60)
 pad=lambda v:g.pure(TXT,'Conv_TextToString',InText=g.pure(TXT,'Conv_IntToText',Value=v,bUseGrouping=False,MinimumIntegralDigits=2,MaximumIntegralDigits=9))
 clock=cat(g,cat(g,pad(minutes),':'),pad(sec));hours=cat(g,cat(g,pad(g.op('Divide_IntInt',minutes,60)),':'),cat(g,cat(g,pad(g.op('Percent_IntInt',minutes,60)),':'),pad(sec)))
 return g.pure(MATH,'SelectString',A=g.pure(MATH,'SelectString',A=hours,B=clock,bPickA=g.op('GreaterEqual_IntInt',seconds,3600)),B='--',bPickA=g.op('GreaterEqual_DoubleDouble',record(g,'Seconds'),0))
def environment_record(g):
 value=g.pure(SYS,'MakeLiteralString',Value='LEGACY ENVIRONMENT')
 for i,spec in enumerate(MAPS):value=g.pure(MATH,'SelectString',A=spec['title'],B=value,bPickA=both(g,g.op('GreaterEqual_IntInt',record(g,'Stages'),i*2+1),g.op('LessEqual_IntInt',record(g,'Stages'),i*2+2)))
 return value
