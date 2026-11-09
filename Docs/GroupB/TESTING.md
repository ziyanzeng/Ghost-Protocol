# 验收与平衡记录

## 当前 main：战斗 + 经济闭环

操作和接口见 [ECONOMY_INTEGRATION.md](ECONOMY_INTEGRATION.md)，当前证据见 `Validation/Economy/`。原有波次、枪械、Dash 与环形导航保留；经济新增击杀奖励、150-token 步枪终端、余额/购买提示和重开清零。

- 经济专项：27/27，包括 149/150 边界、重复购买、实际装备、退款、距离/遮挡、四类奖励、重复/旧局/无效击杀者，以及死亡和重开。
- 战斗回归：40/40，新增初始单手枪、经 E 购买后的双枪回归，以及十波奖励总账。
- 十波：185 次死亡，奖励合计 2735，余额与去重记录一致；该测试加速波次并直接施加测试伤害。
- 冷启动编译：63 个 Blueprint，0 错误、0 警告。
- 默认三波、界面操作和独立启动结果见本轮验证目录；自动结果不替代人工平衡验收。

首轮战斗回归发现终端外观阻挡弹丸；修正 BodyInstance 碰撞、运行时禁用终端碰撞，并把终端放到出生点侧边后，战斗回归通过。

## 历史基线：Shooter + 100 米环形场地

入口与控制见 [COMBAT_RING.md](COMBAT_RING.md)。本轮独立检查使用真实 Shooter 玩家、手枪／步枪弹丸和静态环形地图，不运行 gate 用例。结果见 `Validation/CombatRing/`；旧实验场的报告保留为历史基线。

- 自动回归 38/38：真实键盘输入、两种枪械分别击杀四类敌人、遮挡、攻击冷却／前摇、双向绕行、16 个生成点、十波 185 个敌人、死亡与三种阶段重开。
- 原生 `FT_DeathAndReset` 在环形场地临时实例上通过，实际 dispatcher 收到 1 次事件，载荷有效；临时实例不保存到演示地图。
- 相关 36 个 Blueprint 编译：0 错误、0 警告。
- 十波测试缩短生成／休息时间并自动施加致命伤害；两种枪械的真实弹丸击杀另行测试。这些结果不等同于人类玩家的平衡反馈。

本轮修复了 Shift 同时触发切枪和冲刺、父控制器延迟添加输入配置、生成脚本重复摆放实例，以及地图异步加载锁导致导航构建未执行／未持久化的问题。输入配置在父类初始化后替换；导航等待解锁再构建、完成后保存，并通过重载验证。

## TDD 覆盖

以下按团队计划的编号分组，共 14 个子功能；“实现”不代表其他组正式工程的联调已验收。

| TDD | 本分支实现 | 验收证据 |
|---|---|---|
| F003a、b、c、d、h（5 项） | 共享敌人属性、玩家追踪、NavMesh 追击、近战、伤害/死亡/清理、表现入口 | 绕墙追击、冷却、墙体阻挡、死亡去重、停止攻击 |
| F003e、f、g（3 项） | Fast、Tank、Shooter 子类配置与射手前摇/hitscan | 变体混合波次、射手命中与遮挡 |
| F004a、b、c、e（4 项） | 合法生成、预算/注册表、开始/清波、增长/休息、并发上限 | 无效生成、待生成不提前清波、10 波计数、上限饱和、重开 |
| F004d（1 项） | 可配置混合权重与固定随机种子 | 四种敌人均出现、指定权重、两次种子序列一致 |
| F010f（1 项） | 本清单、真实 PIE 回归脚本、Blueprint Functional Test、接口说明 | Group B 检查已执行；团队全流程和人工三波验收仍待各组参与 |

## 可重复运行

自动测试在真实 UE PIE 中调用 Blueprint，使用实际 NavMesh、碰撞、射线和计时器，不是外部算法模拟。10 波测试将生成间隔缩短为 0.06 秒、休息缩短为 0.2 秒，并自动施加致命伤害；因此证明的是计数/状态循环，不代替正常节奏的人工战斗平衡。

在一个新编辑器会话中运行（macOS，先关闭这个工程原有编辑器）：

```sh
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" /Game/GroupB/Testing/L_GroupB_AITest \
  -EnablePlugins=PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/run_checks.py" -unattended
```

该入口只启用引擎自带工具，不加载 GroupBEditor。结果写到忽略的 `Saved/GroupB/runtime-checks.json` 和 `functional-result.json`；异常会写 `runtime-checks-error.txt` / `checks-launch-error.txt`。测试约需 1–2 分钟，结束后留下开启无敌的可玩新局。

正常 PIE 内按 **F5** 可独立执行地图中 `FT_DeathAndReset`，通过后停止本局，按 **R** 恢复。该 Blueprint 真正绑定 `OnEnemyDied`，检查接收次数和 Run/Enemy/Kind 载荷，不只检查 Director 内部计数。

## 人工游玩清单（旧 AI 实验场）

以下项目需要人实际操作确认；自动检查结果不能替代这些勾选。

- [ ] 默认参数下连续打完三波，检查压力、伤害反馈和 10 秒休息节奏。
- [ ] 用 G 交替切换门，跟着敌人走过两条通道；按 P/导航调试查看门洞区域。
- [ ] 在窄处和墙角停留，确认 20 个敌人时没有长期拥堵或穿墙攻击。
- [ ] 在射手瞄准期间躲入掩体、离开射程，确认没有隔墙命中。
- [ ] 分别在出怪中、战斗中、休息中按 R，确认初始波次、血量和计数恢复。
- [ ] 关闭无敌后死亡，敌人停止；重开后恢复行为。
- [ ] 另一台机器拉取 LFS 后打开实验场，复核输入、渲染与导航。

## 正式跨组集成清单

- [x] A：Shooter 枪械能用 Apply Damage 伤害四类敌人；玩家能接受近战/hitscan，Visibility 碰撞正确（自动回归）。
- [ ] A：攻击、受伤、死亡反馈各触发正确动画/声音；不重复结算伤害。
- [x] C：一次致命伤害只奖励一次；重复致命伤害、尸体销毁和 ResetRun 不重复奖励（自动回归）。
- [x] C：HUD 提供 Pending、Alive、BreakRemaining 和余额；停止/重开清理事件和经济状态（自动回归）。
- [ ] D：正式场地所有生成点通过距离、净空和完整路径检查。
- [ ] D：lockdown 关门后仍有通路；恢复后能重新寻路；完全封路明确报告失败。
- [ ] D：正式玩家死亡/结束关卡调用 StopRun，重试调用 StartRun 或 ResetRun 后 StartRun。
- [ ] 全员：武器升级、奖励、关门、混合波次组成的完整游戏循环回归。各组修复自己的缺陷。

## 首轮平衡基线

初始数值是行为验证基线，不是最终难度。Basic 需 4 发测试枪；Fast 3 发；Tank 12 发；Shooter 4 发，后续随波次 HP 增长。首波 5 个，2–3 波加入 Fast，4 波起加入 Tank/Shooter。正式枪械伤害确定后重新校准击杀时间。

调参时记录：波次、玩家武器伤害/升级、敌人权重、平均清波时间、最低 HP、死亡原因、卡住位置。优先保证路径和计数正确，再改节奏；不能用自动清除卡住敌人的方式让验收通过。

## 已修复的实际问题

- 门网格进入静态导航烘焙后，开门仍无路：将网格设为不影响导航，改用完整覆盖门洞的 NavModifier。
- 地图导航在运行时仍为 Static：在公共配置显式设置 DynamicModifiersOnly，重新载入验证。
- 纯随机节点重复求值导致选择不稳定：每次选择缓存一次随机数，固定种子复测。
- 重开留下延迟销毁尸体：ResetRun 清理所有 EnemyBase（包含已死亡且未销毁的实例），不发奖励。
- 截图脚本错误使用 Rotator 的位置参数，导致相机朝向天空：改用明确的 pitch/yaw/roll 关键字；同时修正出生朝向和灯光角度。实验场灯光改为 Movable，不依赖烘焙。
- 冷却回归原来只等待 1.1 秒，可能早于 Behavior Tree 的下一次刷新：改为等待 1.5 秒，仍检查同一冷却窗口内不能重复扣血。
- 从 Python 直接调用 FunctionalTestingManager 的 CDO 会触发 UE 5.8 世界上下文断言：自动检查使用原生 `ftest start`，手动使用 Blueprint F5 入口。
