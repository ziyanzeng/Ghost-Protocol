"""Run pursuit, recoil, Vitality and affected regressions sequentially. All checks are explicit fixtures, separate from normal gameplay."""
import unreal,json,time,traceback
from pathlib import Path
class FeatureMergeSequence:
 def __init__(self):
  self.root=Path(unreal.Paths.project_dir()).resolve();self.items=[('feature:check_team_merge.py','team-merge-checks.json'),('check_kill_settlement.py','kill-settlement-checks.json'),('check_reload_presentation.py','reload-presentation-checks.json'),('check_pursuit_stagger.py','pursuit-stagger-checks.json'), ('check_recoil_and_vitality.py','recoil-vitality-checks.json'), ('check_stages.py','stage-checks.json'), ('check_automatic_reload.py', 'automatic-reload-checks.json'), ('check_combat_input_feedback.py', 'combat-input-feedback-checks.json'), ('check_shop_transactions.py', 'shop-transaction-checks.json'), ('check_shop_widgets.py', 'shop-widget-checks.json'), ('check_sniper_locks.py', 'sniper-lock-checks.json'), ('check_damage_chain.py', 'damage-chain-checks.json'), ('check_alpha_flow.py', 'alpha-flow-checks.json'), ('check_team_navigation.py', 'team-navigation-checks.json'), ('check_blueprint_compilation.py', 'blueprint-compilation.json'), ('check_english_assets.py', 'english-asset-check.json')];self.results=[];self.current=None;self.quiet=0;self.started=time.monotonic();self.handle=unreal.register_slate_post_tick_callback(self.tick)
 def finish(self,error=''):
  (self.root/'Saved/Alpha/feature-merge-sequence.json').write_text(json.dumps(dict(passed=not error,error=error,results=self.results),indent=2));unreal.unregister_slate_post_tick_callback(self.handle)
 def tick(self,dt):
  try:
   if time.monotonic()-self.started>720:raise TimeoutError('Correction regression sequence exceeded 720 seconds')
   if self.current:
    p=self.root/'Saved/Alpha'/self.current[1]
    if not p.exists():return
    result=json.loads(p.read_text())
    if not result.get('passed'):raise RuntimeError(str(result))
    if unreal.EditorLevelLibrary.get_game_world():return
    self.quiet+=1
    if self.quiet<3:return
    self.results.append(dict(script=self.current[0],report=self.current[1],passed=True,assertions=len(result.get('results',[]))))
    self.current=None
   if not self.items:self.finish();return
   self.current=self.items.pop(0);self.quiet=0
   (self.root/'Saved/Alpha'/self.current[1]).unlink(missing_ok=True)
   path=self.root/('Tools/FeatureMerge' if self.current[0].startswith('feature:') else 'Tools/Alpha')/self.current[0].removeprefix('feature:')
   self.scope={'__name__':'alpha_focused_regression','__file__':str(path)}
   exec(compile(path.read_text(),str(path),'exec'),self.scope)
  except Exception:self.finish(traceback.format_exc())
feature_merge_sequence=FeatureMergeSequence()
