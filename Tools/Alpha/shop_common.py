"""Editor helpers for native, data-driven UMG supply widgets."""
import sys,json
from pathlib import Path
import unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha')]
from graph import *
from blueprint_patches import inspect_graph,prefix,append,save
F='/Game/Alpha/ShopV2';SHOP=F+'/WBP_SupplyTerminal';CARD=F+'/WBP_ArmoryCard';UP=F+'/WBP_UpgradeCard';SLOT=F+'/WBP_LoadoutSlot';GHOST=F+'/WBP_WeaponDrag'
HOST='/Game/GroupC/UI/WBP_ShopMenu';P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';W='/Game/_Project/Props/Weapons/BP_WeaponMaster';C='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController';WALLET='/Game/GroupC/Core/BP_PlayerState';D='/Game/GroupB/Waves/BP_WaveDirector';WE='/Game/_Project/Props/Weapons/Enum_WeaponClass'
WT='/Script/UMG.Widget';USER='/Script/UMG.UserWidget';LIB='/Script/UMG.WidgetBlueprintLibrary';TXT='/Script/Engine.KismetTextLibrary';TB='/Script/UMG.TextBlock';IMG='/Script/UMG.Image';BORDER='/Script/UMG.Border';DRAG='/Script/UMG.DragDropOperation';DT='/Script/Engine.DataTableFunctionLibrary';TABLE='/Game/GroupC/Data/DT_AlphaShopItems'
BLUE='(R=0.24,G=0.72,B=1,A=1)';WHITE='(R=0.79,G=0.91,B=1,A=1)';MUTED='(R=0.33,G=0.5,B=0.64,A=1)';ORANGE='(R=1,G=0.56,B=0.22,A=1)';DARK='(R=0.008,G=0.02,B=0.032,A=0.54)';RAISED='(R=0.018,G=0.034,B=0.047,A=0.50)'
WEAPON_IDS=['Pistol','Rifle','Shotgun','MachineGun'];UPGRADE_IDS=['Damage','MaxHealth','MoveSpeed','FireRate','ReloadSpeed','HealOnKill','Ricochet','ShieldPierce','Vitality','DoubleJump']
def var(bp,n,t='bool',v='false',sub='',container=''):run('var',bp,name=n,type=t,default=str(v),subtype=sub,container=container,category='Supply Terminal')
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def both(g,a,b):return g.op('BooleanAND',a,b)
def cat(g,*args):
 s=args[0]
 for b in args[1:]:s=g.pure(STR,'Concat_StrStr',A=s,B=b)
 return s
def number(g,value,digits=1):return g.pure(TXT,'Conv_TextToString',InText=g.pure(TXT,'Conv_DoubleToText',Value=value,bUseGrouping=False,MinimumFractionalDigits=0,MaximumFractionalDigits=digits))
def string(g,s):return g.pure(TXT,'Conv_StringToText',InString=s)
def st(g,key):return g.pure(TXT,'TextFromStringTable',TableId=F+'/ST_ShopEnglish.ST_ShopEnglish',Key=key)
def text(g,name,value,is_text=False,target=None,owner=''):
 obj=g.get(name,target,owner);new=value if is_text else string(g,value)
 g.if_(g.pure(TXT,'NotEqual_TextText',A=g.pure(TB,'GetText',self=obj),B=new),lambda:g.do(TB,'SetText',self=obj,InText=new))
def show(g,name,condition,target=None,owner=''):
 g.if_(condition,lambda:g.do(WT,'SetVisibility',self=g.get(name,target,owner),InVisibility='Visible'),lambda:g.do(WT,'SetVisibility',self=g.get(name,target,owner),InVisibility='Collapsed'))
def at(g,array,index):return g.pure(ARRAY,'Array_Get',TargetArray=array,Index=index).out('Item')
def castplayer(g):return g.cast(g.pure(GAME,'GetPlayerPawn',PlayerIndex=0),cls(P))
def on_click(g,widget):
 n=g.node('bound',component=widget,delegate='OnClicked');g.tail=[n.out('then')]
def construct(g):return g.event('Construct',USER)
def tick(g):return g.event('Tick',USER)
def image_texture(g,name,path):g.do(IMG,'SetBrushFromTexture',self=g.get(name),Texture=path,bMatchSize=False)
def play_ui(g,filename):g.do(GAME,'PlaySound2D',Sound=F+'/Audio/UI/'+filename,VolumeMultiplier=1,PitchMultiplier=1,StartTime=0,ConcurrencySettings=F+'/Audio/CON_UI',bIsUISound=True)
def rootref(g):return g.get('Terminal')
def player(g):return g.get('Player',rootref(g),cls(SHOP))
def wallet(g):return g.get('Wallet',rootref(g),cls(SHOP))
def ui_create(g,bp):return g.cast(g.do(LIB,'Create',WidgetType=cls(bp),OwningPlayer=g.pure(WT,'GetOwningPlayer')),cls(bp))
def update_image_for_weapon(g,widget,weapon):
 for i,n in enumerate(WEAPON_IDS,1):
  g.if_(g.op('EqualEqual_ByteByte',g.get('Weapon Class',weapon,cls(W)),i),lambda n=n:image_texture(g,widget,F+'/UI/Weapons/T_UI_Weapon_'+n))
def weapon_name(g,weapon):
 value=g.pure(SYS,"MakeLiteralString",Value="WEAPON")
 for i,n in enumerate(WEAPON_IDS,1):
  value=g.pure(MATH,"SelectString",A=g.pure(TXT,"Conv_TextToString",InText=st(g,"Weapon."+n+".Name")),B=value,bPickA=g.op("EqualEqual_ByteByte",g.get("Weapon Class",weapon,cls(W)),i))
 return value
def signature_all(bp,items):
 for name,ins,outs in items:signature(bp,name,ins,outs)
def box(name,x,y,w,h,c=DARK,parent='Body'):
 return dict(name=name,**{'class':BORDER},x=x,y=y,w=w,h=h,parent=parent,props={'BrushColor':c,'Padding':'(Left=0,Top=0,Right=0,Bottom=0)'})
def label(name,x,y,w,h,txt='',font=18,c=WHITE,parent='Body'):
 return dict(name=name,**{'class':TB},x=x,y=y,w=w,h=h,parent=parent,text=txt,font=font,props={'ColorAndOpacity':'(SpecifiedColor='+c+',ColorUseRule=UseColor_Specified)','ShadowColorAndOpacity':'(R=0.02,G=0.2,B=.5,A=.12)','ShadowOffset':'(X=0,Y=1)','Font':"(FontObject=/Engine/EngineFonts/Roboto.Roboto,TypefaceFontName=Regular,Size=18)",'Visibility':'HitTestInvisible'})
def img(name,x,y,w,h,path='',parent='Body',c=BLUE):
 props={'ColorAndOpacity':c,'Visibility':'HitTestInvisible'}
 if path:props['Brush']='(ResourceObject=Texture2D\''+path+'.'+path.rsplit('/',1)[-1]+'\',ImageSize=(X='+str(w)+',Y='+str(h)+'),DrawAs=Image)'
 return dict(name=name,**{'class':IMG},x=x,y=y,w=w,h=h,parent=parent,props=props)
def button(name,x,y,w,h,title,parent='Body'):
 return [dict(name=name,**{'class':'/Script/UMG.Button'},x=x,y=y,w=w,h=h,parent=parent,props={'BackgroundColor':'(R=.035,G=.1,B=.14,A=.32)'}),label(name+'Text',0,0,w,h,title,17,BLUE,parent=name)]
def body(width,height,scale=False):
 if not scale:return [dict(name='Body',**{'class':'/Script/UMG.CanvasPanel'},x=0,y=0,w=width,h=height)]
 return [dict(name='Fit',**{'class':'/Script/UMG.ScaleBox'},x=0,y=0,w=0,h=0,props={'Stretch':'ScaleToFit'},slot_props={'LayoutData':'(Offsets=(Left=0,Top=0,Right=0,Bottom=0),Anchors=(Minimum=(X=0,Y=0),Maximum=(X=1,Y=1)))'}),dict(name='DesignSize',**{'class':'/Script/UMG.SizeBox'},parent='Fit',props={'WidthOverride':str(width),'HeightOverride':str(height),'bOverride_WidthOverride':'True','bOverride_HeightOverride':'True'}),dict(name='Body',**{'class':'/Script/UMG.CanvasPanel'},parent='DesignSize')]
def safe_save(bp):
 path=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset')
 if path.exists():path.chmod(path.stat().st_mode|0o200)
 assert u.EditorAssetLibrary.save_asset(bp,False)
