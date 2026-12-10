"""Audit native rendered text against foreground graphics and controls, not just its own box."""
import unreal as u,json
from pathlib import Path
ROOT=Path(u.Paths.project_dir()).resolve()
import re
def geometry(w):
 data=json.loads(u.GroupBEditorLibrary.run(json.dumps(dict(action='inspect_widget',asset='/Game/Alpha/Campaign/WBP_TestRecords',object=w.get_path_name()))))
 def vec(key):return u.Vector2D(*[float(x) for x in re.findall(r'[XY]=([-+0-9.]+)',data[key])])
 return vec('position'),vec('size')
FOREGROUND={'V2_Orbit','V2_LoadOrbit','V2_SignalBreak','V2_Subject','V2_Flatline','V2_DossierThumb','V2_Thumb'}
def shown(w):
 while w:
  if w.get_visibility() in [u.SlateVisibility.COLLAPSED,u.SlateVisibility.HIDDEN]:return False
  w=w.get_parent()
 return True
def overlaps(a,b):return min(a[0]+a[2],b[0]+b[2])-max(a[0],b[0])>2 and min(a[1]+a[3],b[1]+b[3])-max(a[1],b[1])>2
def audit(widget):
 widget.force_layout_prepass();vp=u.WidgetLayoutLibrary.get_viewport_size(u.EditorLevelLibrary.get_game_world());layout=1 if vp.y<900 else 2 if vp.x/max(1,vp.y)>2.3 else 0;design=[(1920,1080),(1600,900),(2580,1080)][layout];scale=min(vp.x/design[0],vp.y/design[1]);name=widget.get_class().get_name().removesuffix('_C');m=json.loads((ROOT/'Saved/Campaign/UIV2'/(name+'-layout.json')).read_text());texts={};issues=[]
 for id in m['texts']:
  n='V2_'+id.replace('.','_');w=widget.get_editor_property(n)
  if not shown(w) or not str(w.get_text()):continue
  pos,size=geometry(w);d=w.get_desired_size();align=w.get_editor_property('justification');offset=max(0,size.x-d.x)*(1 if align==u.TextJustify.RIGHT else .5 if align==u.TextJustify.CENTER else 0);texts[n]=[pos.x+offset*scale,pos.y,d.x*scale,d.y*scale]
 names=list(texts)
 for i,a in enumerate(names):
  for b in names[i+1:]:
   if overlaps(texts[a],texts[b]):issues.append(dict(kind='text/text',a=a,b=b,rects=[texts[a],texts[b]]))
 for n,cls in m.get('classes',{}).items():
  if n not in FOREGROUND and not n.endswith('Icon'):continue
  w=widget.get_editor_property(n)
  if not shown(w):continue
  pos,size=geometry(w);r=[pos.x,pos.y,size.x*scale,size.y*scale]
  for t,tr in texts.items():
   if overlaps(r,tr):issues.append(dict(kind='graphic/text',a=n,b=t,rects=[r,tr]))
 for n,label in m.get('buttons',{}).items():
  w=widget.get_editor_property(n)
  if not shown(w):continue
  pos,size=geometry(w);r=[pos.x,pos.y,size.x*scale,size.y*scale]
  for t,tr in texts.items():
   if t!=label and overlaps(r,tr):issues.append(dict(kind='button/other text',a=n,b=t,rects=[r,tr]))
  if label in texts:
   t=texts[label]
   if t[0]<r[0]+2 or t[1]<r[1]-1 or t[0]+t[2]>r[0]+r[2]-2 or t[1]+t[3]>r[1]+r[3]+1:issues.append(dict(kind='label outside button',a=n,b=label,rects=[r,t]))
 return dict(widget=name,texts=len(texts),issues=issues)
