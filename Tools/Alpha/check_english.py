"""Check authored Alpha text and tracked project paths for CJK characters.

Run with standard Python. Unreal-generated/localized node titles and historical
raw validation captures are not authored documentation. In-editor asset text
is checked separately by check_english_assets.py.
"""
import json
from pathlib import Path
import re
import subprocess
ROOT=Path(__file__).resolve().parents[2]
CJK=re.compile(r'[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]')
files=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard'],cwd=ROOT,text=True).splitlines()
violations=[];checked=0
for name in sorted(set(files)):
 if CJK.search(name):violations.append(dict(path=name,kind='filename'))
 path=ROOT/name
 if not path.is_file():continue
 text_source=(path.suffix in {'.md','.py','.cpp','.h','.ini','.command'} or name.startswith('Docs/Alpha/') and path.suffix=='.json')
 if not text_source:continue
 checked+=1
 for number,line in enumerate(path.read_text(errors='replace').splitlines(),1):
  if CJK.search(line):violations.append(dict(path=name,line=number,kind='authored text',text=line))
report=dict(checked_text_files=checked,tracked_and_untracked_paths=len(set(files)),violations=violations,passed=not violations,
            limitation='No CJK found is a targeted language guard, not proof that every possible localization is English.')
out=ROOT/'Saved/Alpha/english-source-check.json';out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
raise SystemExit(0 if report['passed'] else 1)
