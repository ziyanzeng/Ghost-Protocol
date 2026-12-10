"""Measure Slate extents of the HUD font against four actual layout scales."""
import unreal as u,json
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve()
world=u.EditorLevelLibrary.get_game_world();pc=u.GameplayStatics.get_player_controller(world,0);h=pc.get_hud();font=u.load_asset('/Game/Alpha/UI/F_HUD_RobotoRegular48')
# AHUD.GetTextSize is valid only inside DrawHUD; outside that event it returns
# zero. Measure the same runtime font through a live Slate text widget instead.
pc.call_method('OpenAlphaShop')
ui=pc.get_editor_property('AlphaShop').get_editor_property('SupplyV2')
probe=ui.get_editor_property('Message');old_font=probe.get_editor_property('font');old_text=probe.get_text()
info=u.SlateFontInfo();info.set_editor_property('font_object',font);info.set_editor_property('typeface_font_name','Regular');info.set_editor_property('size',48);probe.set_font(info)
def measure(label,scale):
 probe.set_text(label);probe.force_layout_prepass();v=probe.get_desired_size()
 assert v.x>0 and v.y>0, 'Reject zero-size measurements'
 return v.x*scale,v.y*scale
results=[]
for width,height in [(1280,720),(1600,900),(1920,1080),(2560,1440)]:
 s=max(.65,min(1.8,height/1080));cx=width/2;cy=height/2;r=h.get_editor_property('BaseRingRadius')*s;left=cx-r-188*s;right=cx+r+65*s
 groups={
 'health':[('VITALS / HP',left,cy-84*s,.78),('9999',left,cy-42*s,1.85),('/ 9999 MAX',left,cy+21*s,.85),('LIFE SUPPORT',left,cy+62*s,.68)],
 'ammo':[('MG',right,cy-84*s,.85),('75',right,cy-42*s,1.85),('/ 75',right+88*s,cy-19*s,.9),('9999 RESERVE',right,cy+26*s,.80),('2-RD BURST',right,cy+67*s,.68)],
 'comms':[('Mission Control: Soldier? Respond. Signal lost. Attempting to re-establish contact.',None,height-96*s,.92),('INTERFACE  /  [Enter] Re-establish link  |  Sector 999  |  Confirmed kills 9999  |  Tokens 99999',None,height-58*s,.72)],
 'status':[('STAGE 999  |  BATCH 99/99',None,cy-r-74*s,.86),('ENEMIES 40   /   99999 tokens',None,cy-r-36*s,.78)]}
 for group,items in groups.items():
  rects=[]
  for label,x,y,size in items:
   w,hh=measure(label,max(.25,s*size*.42));x=(width-w)/2 if x is None else x
   rects.append((x,y,x+w,y+hh,label));results.append(dict(check=f'{width}x{height} {group} fits: {label}',passed=x>=0 and y>=0 and x+w<=width and y+hh<=height,bounds=[x,y,w,hh]))
  for a,b in zip(rects,rects[1:]):
   overlap=min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
   results.append(dict(check=f'{width}x{height} {group}: {a[4]} / {b[4]} do not overlap',passed=not overlap))
probe.set_font(old_font);probe.set_text(old_text);pc.call_method('CloseAlphaShop')
out=dict(passed=all(x['passed'] for x in results),fixture='Live Slate measurement of the same 48pt HUD font, with nonzero-size guard, at four target layouts; native screenshots verify Canvas rendering separately.',results=results)
(ROOT/'Saved/Presentation/hud-spacing.json').write_text(json.dumps(out,indent=2))
