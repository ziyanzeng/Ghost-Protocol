# Group B：Enemy / Wave Lab

已通过 PR #1/#2 合入 `main`；来源分支 `featur/enemies` 保留。UE 5.8，已在 macOS UE 5.8.2 验证。

当前演示入口是 **`GroupB/Testing/L_GroupB_CombatRing`**：外径 100 米、中央障碍直径 20 米，使用合入 main 的 Shooter 玩家、手枪和步枪。双击 `Play-Enemy-Lab.command` 进入该地图。**Shift 冲刺、Q 切枪、I 测试无敌、Enter 重开**。现为单手枪开局、击杀赚币、E 购买步枪；详见 [经济联调](ECONOMY_INTEGRATION.md) 和 [环形战斗联调](COMBAT_RING.md)。下文保留旧实验场说明；旧地图及 gate 检查不属于本轮验收。

这是可直接运行的 Blueprint 灰模实验场：基础、快速、坦克、射手敌人，Behavior Tree 追击/攻击，波次生成、休息、增长和唯一死亡通知。所有游戏逻辑在 `Content/GroupB` 的 Blueprint 中。原 First Person 地图、玩家资产和默认启动地图保留。

## 打开实验场

1. 首次拉取分支后运行 `git lfs pull`，确认 `.uasset` 和 `.umap` 已下载。
2. 打开 `Ghost_Protocol_Game.uproject`，在 Content Browser 打开 `GroupB/Testing/L_GroupB_AITest`。
3. 点击 Play，点击游戏视口获得输入。根目录的 `Play-Enemy-Lab.command` 现在启动新环形地图；引擎不在 `/Applications/UE_5.8` 时可设置 `UE_ENGINE`。

| 输入 | 操作 |
|---|---|
| WASD / 鼠标 / Space | 移动、转向、跳跃，沿用团队模板 |
| 鼠标左键 | 临时 hitscan 枪，每次 25 伤害 |
| 1 / 2 / 3 / 4 | 在前方 NavMesh 上添加 Basic / Fast / Tank / Shooter；仍受存活上限约束 |
| I | 测试无敌开关，默认关闭 |
| G | 交换南北门开闭状态；必须保留一条通路 |
| R | 重新加载实验场，开始新局 |
| F5 | 运行死亡通知/重开契约测试，通过后按 R 开始新局 |
| P（编辑状态） | 显示 NavMesh；PIE 内可用控制台 `show Navigation` |

第一次建议按 I，观察敌人从墙的另一侧绕行；随后关闭无敌测试攻击。HUD 显示 HP、波次、存活、待生成、死亡通知数、休息时间、生成失败次数和卡住诊断。敌人头顶显示状态与 HP；红线是射手瞄准前摇。敌人没有复杂模型、动画或音效。

## 资产入口与默认参数

| 资产 | 职责 |
|---|---|
| `Enemies/BP_EnemyBase` | Character 胶囊、移动、追踪目标、伤害、死亡、表现通知 |
| `Enemies/BP_EnemyBasic/Fast/Tank/Shooter` | 子类参数；方块只作外观 |
| `AI/BP_EnemyController`、`BB_Enemy`、`BT_Enemy` | 控制器与唯一行为树：停止 → 攻击 → 完整路径追击 |
| `AI/BTS_UpdateIntent`、`BTT_Attack` | Blueprint Service / Task，检查目标、距离、视线、攻击冷却 |
| `Waves/BP_WaveDirector` | 本局和波次状态、生成预算、去重注册表、奖励通知源 |
| `Waves/BP_EnemySpawnPoint` | 可摆放、可关闭的合法生成点 |
| `Testing/BP_TestPlayer`、`BP_TestGameMode`、`BP_DebugHUD` | 仅实验场使用的枪、血量和调试画面 |
| `Testing/BP_TestGate` | 碰撞门 + NavModifier；测试关门换路 |
| `Testing/FT_DeathAndReset` | 引擎原生 Blueprint Functional Test |

在子类 Class Defaults 调整敌人属性；选中地图里的 `GroupB_WaveDirector` 调整波次属性，均在 **Group B** 分类中。

| 类型 / Kind | HP | 伤害 | 速度 cm/s | 攻击距离 cm | 冷却 s |
|---|---:|---:|---:|---:|---:|
| Basic / 0 | 100 | 10 | 300 | 160 | 1.0 |
| Fast / 1 | 70 | 7 | 450 | 160 | 0.8 |
| Tank / 2 | 300 | 20 | 180 | 180 | 1.4 |
| Shooter / 3 | 80 | 8 | 280 | 1400 | 1.5，另有 0.5 秒瞄准前摇 |

- 首波 5，随后每波 +3；同时存活上限 20；生成间隔 0.75 秒；休息 10 秒。
- 生成点距玩家至少 1000 cm，必须落在 NavMesh、有胶囊净空且存在通向玩家的完整路径。
- 每波 HP +10%、伤害 +8%、速度 +2%，速度倍率最多 1.25。公式按首波属性线性增长。
- 第 1 波只有 Basic；第 2–3 波 Fast 概率由 `EarlyFastPercent` 控制，默认 25%。第 4 波起 `BasicWeight/FastWeight/TankWeight/ShooterWeight` 默认 55/25/12/8；负权重按 0，全部为 0 时回退 Basic。
- `MixedWaves=false` 可只生成 Basic；`RandomSeed=415` 便于复现。调试生成会增加当前注册表，不消耗正常波次预算。
- `Phase`：0 停止，1 战斗/生成，2 休息。仅 `PendingSpawns==0` 且注册表为空时清波。

`ActiveEnemies` 是使用 AddUnique / RemoveItem 维护的 Actor 数组，按集合语义使用。生成失败保留预算；意外销毁的敌人补回预算并打印诊断，不发击杀奖励。死亡后立即移出注册表，尸体 1.5 秒后清理。卡住超过约 5 秒会重试寻路并显示诊断，不自动击杀。

## 对接其他组

**A：伤害和表现。** 对敌人调用标准 `Apply Damage`，`Event AnyDamage` 处理扣血与死亡；敌人攻击同样使用 `Apply Damage`。正式玩家胶囊必须阻挡 Visibility trace。敌人的 `OnAttackFeedback`、`OnHurtFeedback`、`OnDeathFeedback` dispatcher 是动画和声音接入点。临时枪、0.2 秒受击保护和测试玩家血量仅存在于实验场。正式玩家死亡时由流程调用 `StopRun`。

**C：货币和 HUD。** 只绑定 WaveDirector 的 `OnEnemyDied(RunNumber:int, Number:int, EnemyKind:int, Killer:Controller)` 发奖励；不要绑定 Actor Destroyed 或敌人表现通知发钱。`(RunNumber, Number)` 是一局内唯一标识，Killer 可以为空。Director 校验本局、存活注册表和真实死亡状态，先移除再广播；重复伤害/报告、过期通知、重开清场均不额外广播。订阅方在自己的 EndPlay 解绑，替换 Director 后重新绑定。金额由 C 计算。

HUD 可读取 `WaveIndex`、`ActiveEnemies.Length`、`PendingSpawns`、`BreakRemaining`、`Phase`，或监听 `OnWaveStarted(WaveNumber)`、`OnWaveCleared(WaveNumber)`。

**D：关卡和流程。** 摆放 Director、若干 SpawnPoint 和覆盖场地的 NavMeshBoundsVolume。需要外部控制时关闭 `AutoStart`。调用 `StartRun(TargetPlayer)` 自动清旧局并增加 RunId；`StopRun()` 停止生成和所有敌人攻击；`ResetRun()` 清场并留在停止状态。正式地图仅放一个 Director。`SpawnKind`、`TrySpawn` 和 `ReportEnemyDeath` 为内部/调试入口，关卡流程应使用前三个入口。

门用 NavModifier 的 Null / Default 区域切换，网格碰撞不直接参与烘焙；修改器完整覆盖门洞并留出胶囊宽度。项目 `Config/DefaultEngine.ini` 增加 `RuntimeGeneration=DynamicModifiersOnly`，这是本分支唯一的公共配置改动；新地图需要提前构建导航。若正式关卡移动几何体而不仅切换导航区域，需要 D 决定是否改为完整 Dynamic 模式。完全封路属于失败场景，必须由关卡恢复通路。

这些接口和测试替身已实现；本轮环形场地已接入 A 添加的 Shooter 玩家／枪械基础。敌人音画、C 的真实货币/HUD、D 的正式地图/lockdown 仍需各组接入，不能将实验场结果算作全团队 Final 回归完成。

## 验证与协作

见 [验收与 TDD 对照](TESTING.md) 和 `Validation/` 下的实测结果。Group B 维护清单与平衡记录；各组执行自己负责的检查并修复各自缺陷。

改数值优先修改子类或 Director Defaults；改行为在 Blueprint 图中编辑。多人不要同时编辑同一 `.uasset` / `.umap`，保留仓库原有 Git LFS 规则。

## 可选开发工具与来源

`Tools/GroupBEditor` 是本地编辑器资产生成工具，使用 C++ 调用 Unreal 的 Blueprint 编辑 API。它只生成普通 Blueprint/Behavior Tree 资产；不包含运行时游戏逻辑，也没有启用到 `.uproject`。玩游戏、编辑现有 Blueprint 不需要编译它。

`Tools/GroupB/build_all.py` 可重建本目录资产；**会覆盖 Group B 图和测试地图中的手工修改**，运行前先提交修改。`editor_session.py` 是开发时使用的本地 Python 命令队列，正常启动不运行。

```sh
# 可选：只为重新生成资产编译编辑器工具。先关闭这个工程的编辑器。
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Build/BatchFiles/RunUAT.sh" BuildPlugin \
  -Plugin="$PWD/Tools/GroupBEditor/GroupBEditor.uplugin" \
  -Package="$PWD/Saved/GroupB/EditorPlugin" -TargetPlatforms=Mac -Rocket
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" \
  -PLUGIN="$PWD/Saved/GroupB/EditorPlugin/GroupBEditor.uplugin" \
  -EnablePlugins=GroupBEditor,PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/build_all.py" -unattended
```

- [Epic Behavior Tree Quick Start](https://dev.epicgames.com/documentation/en-us/unreal-engine/behavior-tree-in-unreal-engine---quick-start-guide)：参考 Controller / Blackboard / BT / NavMesh 结构；本项目自己实现 Service、攻击任务和生成计数。
- [Matt Aspland：Enemy Horde Wave System](https://www.youtube.com/watch?v=gP2ozW0dLZ0)：作为波次循环参考；未导入教程资产，另行实现失败重试、去重、上限和重开。
- [Epic First Person 模板](https://dev.epicgames.com/documentation/en-us/unreal-engine/first-person-template-in-unreal-engine)：初版实验场继承仓库已有模板。本轮合入 Michael 添加的 Arena Shooter，使用其玩家与枪械；波次敌人仍使用 Group B Behavior Tree，不启用模板 StateTree/EQS NPC 生成器。
- [Epic Functional Testing](https://dev.epicgames.com/documentation/en-us/unreal-engine/functional-testing-in-unreal-engine)：使用原生 Blueprint FunctionalTest。
- [团队 TDD](https://docs.google.com/spreadsheets/d/1jspS4jMX-dfv03hyrFvjCi13FWNVDR6P/edit)、[分工文档](https://docs.google.com/document/d/1b2jffKBwP_tv8FVHfJ04r-YDaNc05RkH/edit)。
