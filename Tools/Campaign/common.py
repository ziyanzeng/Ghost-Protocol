from pathlib import Path
import sys,json,unreal as u
ROOT=Path(u.Paths.project_dir()).resolve();sys.path[:0]=[str(ROOT/'Tools/GroupB'),str(ROOT/'Tools/Alpha'),str(ROOT/'Tools/Campaign')]
from graph import *
from blueprint_patches import prefix,append,inspect_graph,save
from campaign_data import *
G='/Game/Alpha/Campaign/BP_CampaignState';M='/Game/Alpha/Campaign/BP_CampaignDirector';SCREEN='/Game/Alpha/Campaign/WBP_CampaignScreen'
C='/Game/Variant_Shooter/Blueprints/Alpha/BP_AlphaPlayerController';P='/Game/Variant_Shooter/Blueprints/BP_ShooterCharacter';D='/Game/GroupB/Waves/BP_WaveDirector';AD='/Game/GroupB/Waves/BP_AlphaWaveDirector'
W='/Game/_Project/Props/Weapons/BP_WeaponMaster';WALLET='/Game/GroupC/Core/BP_PlayerState';H='/Game/Alpha/UI/BP_TacticalAwarenessHUD';SHOP='/Game/Alpha/ShopV2/WBP_SupplyTerminal';HOST='/Game/GroupC/UI/WBP_ShopMenu'
GUI='/Game/GroupD/UI/BP_GameUI';LORE='/Game/GroupD/Lore/BP_LoreDirector';WT='/Script/UMG.Widget';USER='/Script/UMG.UserWidget';UI='/Script/UMG.WidgetBlueprintLibrary';TB='/Script/UMG.TextBlock';TXT='/Script/Engine.KismetTextLibrary';CTRL='/Script/Engine.PlayerController';SET='/Script/Engine.BlueprintSetLibrary'
def v(bp,n,t='bool',value='false',sub='',container=''):run('var',bp,name=n,type=t,default=str(value),subtype=sub,container=container,category='Campaign')
def eq(g,a,b):return g.op('EqualEqual_IntInt',a,b)
def both(g,a,b):return g.op('BooleanAND',a,b)
def either(g,a,b):return g.op('BooleanOR',a,b)
def no(g,a):return g.pure(MATH,'Not_PreBool',A=a)
def add(g,a,b):return g.op('Add_DoubleDouble',a,b)
def sub(g,a,b):return g.op('Subtract_DoubleDouble',a,b)
def mul(g,a,b):return g.op('Multiply_DoubleDouble',a,b)
def div(g,a,b):return g.op('Divide_DoubleDouble',a,b)
def cat(g,a,b):return g.pure(STR,'Concat_StrStr',A=a,B=b)
def num(g,n):return g.pure(STR,'Conv_IntToString',InInt=n)
def at(g,a,i):return g.pure(ARRAY,'Array_Get',TargetArray=a,Index=i).out('Item')
def spawn(g,path):return g.exec(g.bind(g.node('spawn'),{'Class':cls(path),'SpawnTransform':g.pure(MATH,'MakeTransform',Location='(X=0,Y=0,Z=-1000)',Rotation='(Pitch=0,Yaw=0,Roll=0)',Scale='(X=1,Y=1,Z=1)'),'CollisionHandlingOverride':'AlwaysSpawn'}))
def hook(bp,fn,method):
 if not any(n.get('function')==method for n in inspect_graph(bp,fn)['nodes']):append(bp,fn,lambda g:g.call(method))
def compile_save(bp):
 r=run('compile',bp);file=ROOT/'Content'/(bp.removeprefix('/Game/')+'.uasset')
 if file.exists():file.chmod(file.stat().st_mode|0o200)
 assert u.EditorAssetLibrary.save_asset(bp,False),bp
 return r
