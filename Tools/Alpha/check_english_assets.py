"""Read-only English-content audit of project Blueprint and widget authoring.

Run in the editor with the widget-aware GroupBEditor inspector. Built-in node
UI titles are locale-generated and intentionally excluded. Custom names,
comments, literal pin defaults, widget text/tooltips and shop rows are checked.
"""
import json
from pathlib import Path
import re
import unreal
ROOT=Path(unreal.Paths.project_dir()).resolve()
CJK=re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]')
violations=[];checked=[];widgets=[];failures=[]
def check(asset,field,value):
 if isinstance(value,str) and CJK.search(value):violations.append(dict(asset=asset,field=field,text=value))
registry=unreal.AssetRegistryHelpers.get_asset_registry()
for data in registry.get_assets_by_path('/Game',recursive=True):
 kind=str(data.asset_class_path.asset_name)
 path=str(data.package_name)
 check(path,'asset path',path)
 if kind not in ['Blueprint','WidgetBlueprint','AnimBlueprint','DataTable']:continue
 if kind=='DataTable':
  try:
   exported=unreal.DataTableFunctionLibrary.export_data_table_to_json_string(unreal.load_asset(path))
   if exported is None:raise RuntimeError('Data table export failed')
   check(path,'data table',json.dumps(exported,ensure_ascii=False))
  except Exception as e:failures.append(dict(asset=path,error=str(e)))
  checked.append(path);continue
 try:
  result=json.loads(unreal.GroupBEditorLibrary.run(json.dumps(dict(action='inspect',asset=path))))
  if result.get('error'):raise RuntimeError(result['error'])
  checked.append(path)
  for variable in result['variables']:
   check(path,'variable name',variable['name']);check(path,'variable default',variable.get('default',''))
  for graph in result['graphs']:
   check(path,'graph name',graph['name'])
   for node in graph['nodes']:
    check(path,graph['name']+' comment',node.get('comment',''))
    for pin in node['pins']:check(path,graph['name']+' literal',pin.get('default',''))
  if kind=='WidgetBlueprint':
   if 'widgets' not in result:raise RuntimeError('Widget inspector unavailable; do not silently skip designer text')
   for widget in result['widgets']:
    for field in ['name','text','tooltip']:check(path,field,widget.get(field,''))
   widgets.append(dict(asset=path,widgets=result['widgets']))
 except Exception as e:failures.append(dict(asset=path,error=str(e)))
report=dict(checked_assets=checked,widget_count=sum(len(w['widgets']) for w in widgets),violations=violations,inspection_failures=failures,passed=not violations and not failures,
 limitation='Static authored-text audit; final visible gameplay text still requires runtime review.')
(ROOT/'Saved/Alpha/english-asset-check.json').write_text(json.dumps(report,indent=2))
(ROOT/'Saved/Alpha/team-widget-inventory.json').write_text(json.dumps(widgets,indent=2))
assert report['passed'],json.dumps(dict(violations=violations,failures=failures))
