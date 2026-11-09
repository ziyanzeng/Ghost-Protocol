# A+B 环形战斗联调

演示地图：`/Game/GroupB/Testing/L_GroupB_CombatRing`。用 UE 5.8 打开项目，在此地图 Play，或运行根目录 `Play-Enemy-Lab.command`。

| 输入 | 行为 |
|---|---|
| WASD / 鼠标 / Space | 移动、转向、跳跃 |
| LMB | Shooter 模板真实弹丸开火 |
| Q | 在已拥有的手枪、步枪之间切换 |
| E | 距终端 3 米内、无遮挡时花费 150 tokens 购买步枪 |
| Left Shift | 水平冲刺，1800 cm/s；两次使用后 2 秒恢复 |
| I | 测试无敌，默认关闭 |
| Enter | 清场并重新加载当前演示地图，死亡后也可使用 |

当前 main 开局只提供手枪和 0 tokens；击杀赚币后在终端购买步枪。详见 [经济联调](ECONOMY_INTEGRATION.md)。沿用 Michael 的 500 HP、枪械参数和弹匣耗尽自动补满行为；未增加手动换弹系统。环形地图不提供旧实验场的调试射线枪和 gate 操作。

## 地图与波次

可行走范围外径约 100 米、中央障碍直径约 20 米，环道径向宽 40 米。外围墙和中央障碍高 5 米，四组固定掩体保留宽阔绕行路线。地板延伸到外围墙下方，避免圆柱网格边缘留缝；有效场地边界由围墙限定。

16 个生成点均匀分布在半径 44 米处，使用现有距离、碰撞和完整 NavMesh 路径检查。地图只有一个 Director，AutoStart 关闭，由已初始化并被控制的玩家启动一次。

保留首波 5 个、每波 +3、同时存活上限 20、0.75 秒生成间隔、10 秒休息和原有混合规则。敌人属性未随正式枪械重新平衡。界面保留 Shooter 的血量／弹药，并补充波次、存活、待生成、休息和测试状态。

## 集成边界

- `BP_CombatPlayer` 继承 Shooter 玩家。无敌过滤发生在父类 AnyDamage 前，普通受伤仍交由父类处理；死亡先停止武器和 Director，再执行父类死亡表现。
- `BP_CombatController` 保留 Shooter 的 BeginPlay、UI 和射击输入，但不订阅其“销毁玩家后自动生成原始 Shooter 玩家”的回调。Enter 在控制器处理，不依赖玩家仍存在。
- Shooter 原始切枪键为 Left Shift，与 Dash 冲突。独立 `IMC_CombatWeapons` 仅将键盘切枪改到 Q；移除原武器 context 后添加此 context，不修改团队模板输入资产。
- `BP_CombatGameMode` 继承 GameModeBase；不生成模板 NPC、不创建队伍计分、不创建额外本地玩家。
- `StartRun / StopRun / ResetRun` 和唯一 `OnEnemyDied` 契约保持不变；双方伤害使用标准 Apply Damage / AnyDamage。
- 共享 First Person 基类的 Dash 单独修复，保留输入和两次使用后 2 秒恢复规则。速度由水平运动方向归一化后乘 DashSpeed，XY 覆盖、Z 保留，静止时用朝向。

重开先 ResetRun，再重新加载本地图；销毁旧世界中的玩家、敌人、武器、弹丸和 UI。RunId 是世界内运行编号，地图重载后从 1 开始；此演示没有跨世界持久经济状态。

## 验证入口

以下 `Validation/CombatRing/` 是 A+B 双枪版本的历史证据；当前 A+B+C 单手枪和购买版本的结果见 `Validation/Economy/`。

`Tools/GroupB/run_combat_checks.py` 在真实 PIE 中验证枪械弹丸、输入、敌人攻击、绕行、波次和重开。需要启用 Python、EditorScriptingUtilities 和可选 GroupBEditor 测试工具；游戏运行不依赖这些工具。检查不会改动内容资产，不运行 gate 检查。

```sh
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" \
  -PLUGIN="$PWD/Saved/GroupB/CombatEditorPlugin/GroupBEditor.uplugin" \
  -EnablePlugins=GroupBEditor,PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/run_combat_checks.py" -unattended
```

先按 README 的 BuildPlugin 命令构建工具，将 Package 指向 `Saved/GroupB/CombatEditorPlugin`。报告写到 `Saved/GroupB/combat-checks.json`；异常写入 `combat-checks-error.txt`。十波检查缩短计时并自动施加伤害，只证明计数与状态；真实枪械检查另外执行，正常节奏试玩另外记录。

`Tools/GroupB/run_combat_playthrough.py` 是额外的默认节奏三波检查，只需要引擎自带 Python/editor scripting。它自动瞄准并使用真实步枪，不开启无敌、不直接施加伤害、不改计时或血量。已完成三波、24 次击杀；这仍是自动检查，人工三波和平衡反馈未勾选。完整证据和边界见 [Validation/CombatRing](Validation/CombatRing/README.md)。

## 增量编辑

`build_dash.py` 只替换基类的 Dash 图分支；`build_combat_ring.py` 只生成联调子类、独立输入配置及环形地图。两者通过编辑器工具生成普通 Blueprint，不增加运行时 C++ 依赖。重建会覆盖这些目标资产的手工修改，先提交再运行；不要用 `build_all.py` 全量覆盖现有敌人和旧实验场。

LFS 标记的已有资产可能只读；编辑前确保目标资产可写并与负责同一资产的队友协调。正常试玩不需要重建资产。
