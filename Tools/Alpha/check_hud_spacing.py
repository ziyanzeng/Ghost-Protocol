"""Measure actual Canvas glyph extents against HUD layout at common resolutions."""
import unreal as u,json
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve()
world=u.EditorLevelLibrary.get_game_world();pc=u.GameplayStatics.get_player_controller(world,0);h=pc.get_hud();font=u.load_asset('/Game/Alpha/UI/F_HUD_RobotoRegular48')
results=[]
for width,height in [(1280,720),(1600,900),(1920,1080),(2560,1440)]:
 s=max(.65,min(1.8,height/1080));cx=width/2;cy=height/2;r=336*s;left=cx-r-174*s;right=cx+r+53*s
 groups={
 'health':[('VITALS / HP',left,cy-65*s,.78),('9999',left,cy-36*s,1.85),('/ 9999 MAX',left,cy+12*s,.85),('LIFE SUPPORT',left,cy+42*s,.68)],
 'ammo':[('MG',right,cy-65*s,.85),('75',right,cy-36*s,1.85),('/ 75',right+74*s,cy-13*s,.9),('9999 RESERVE',right,cy+17*s,.80),('2-RD BURST',right,cy+47*s,.68)],
 'comms':[('Mission Control: Soldier? Respond. Signal lost. Attempting to re-establish contact.',None,height-82*s,.92),('INTERFACE  /  [Enter] Re-establish link  |  Sector 999  |  Confirmed kills 9999  |  Tokens 99999',None,height-55*s,.72)],
 'status':[('STAGE 999  |  BATCH 99/99',None,cy-r-57*s,.86),('ENEMIES 40   /   99999 tokens',None,cy-r-30*s,.78)]}
 for group,items in groups.items():
  rects=[]
  for label,x,y,size in items:
   w,hh=h.get_text_size(label,font,max(.25,s*size*.42));x=(width-w)/2 if x is None else x
   rects.append((x,y,x+w,y+hh,label));results.append(dict(check=f'{width}x{height} {group} fits: {label}',passed=x>=0 and y>=0 and x+w<=width and y+hh<=height,bounds=[x,y,w,hh]))
  for a,b in zip(rects,rects[1:]):
   overlap=min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1])
   results.append(dict(check=f'{width}x{height} {group}: {a[4]} / {b[4]} do not overlap',passed=not overlap))
out=dict(passed=all(x['passed'] for x in results),fixture='Actual Canvas font measurement at four target layouts; visual screenshots verify native rendering separately.',results=results)
(ROOT/'Saved/Presentation/hud-spacing.json').write_text(json.dumps(out,indent=2))
