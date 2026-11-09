# main 战斗／经济验证记录 — 2026-11-09

UE 5.8.2 / macOS。PR #1 与 #2 已按 merge commit 合入 main，来源分支保留。审阅范围和 merge SHA 见 [PR_REVIEW.md](PR_REVIEW.md)。

| 证据 | 结果与边界 |
|---|---|
| `economy-checks.json` | 27/27：钱包、149/150、购买/退款/库存、实际 E/Q、距离/遮挡、四类奖励、去重、归属和重开；边界测试使用显式测试资金与伤害 |
| `combat-checks.json` | 40/40，约 87 秒：双枪真实弹丸分别击杀四类敌人、输入/Dash、攻击、遮挡、双向导航、生成及重开 |
| 十波（包含在 combat 报告） | 固定种子 415，185 次死亡，奖励 2735，余额和去重记录一致，上限有效；加速计时、直接测试伤害，不代表战斗平衡 |
| `blueprint-compile.json` | 最终资产冷启动编译 63 个 Blueprint：0 错误、0 警告 |
| `three-wave-playthrough.json` | 约 77.6 秒、24 次真实击杀、186 个观测到的弹丸；初始单手枪，第 3 波用赚得的 155 tokens 购买 150-token 步枪；累计赚取 270，结余 120，无导航失败 |
| `ui-checks.json` / `ui-purchased.png` | CUA 实际键盘与截图：E 购买、正确已拥有提示、Q 切枪、死亡视图、Enter 清零重开；使用资金/死亡测试夹具，不称为人工完整游玩 |
| 启动脚本 | `Play-Enemy-Lab.command` 打开独立游戏；零余额单手枪、敌人追击/伤害、E 余额不足提示及死亡后 Enter 重开均通过界面观察 |
| 工程检查 | Git LFS fsck、diff whitespace、Python 语法、可选编辑器插件构建通过 |

默认三波不加载 GroupBEditor，使用引擎自带 Python 自动瞄准/按枪械节奏开火；购买走控制器终端交互检查，无调试加币、直接伤害、无敌、传送或计时缩短。它证明闭环可运行，**不证明人工三波或主观平衡已验收**。模板 500 HP 及弹匣自动补满仍保留，自动瞄准本次最低 HP 为 500。

初轮回归修复了终端阻挡弹丸。三波报告完成后，界面观察发现已拥有文案读取商品名的错误；用显式 Name 常量修正 HUD 后，冷启动重新编译并通过真实 E 购买截图复核。HUD 修复不改变交易、波次或伤害逻辑。当前截图只归档修复后的 UI。

## 已知环境问题

- 测试、冷启动游玩和 UI 检查没有 `Accessed None` 或 Blueprint Runtime Error。
- 编辑器退出时出现原生 Slate/ICU teardown 崩溃；独立游戏直接关闭窗口出现 `FSceneViewport::Destroy` 断言。发生在退出阶段，原因尚未确定，未将其宣称为已修复。
- 独立游戏可按反引号打开控制台，输入 **`quit`** 回车正常退出，已确认 `LogExit: Exiting` 和日志正常关闭，见 `standalone-exit.txt`。
- 本机 `/Engine/BasicShapes/Cube` 引用了其他项目缺失的 `/Game/InfiniteMatrix/Materials/M_EnemyRed`，载入时有材质引用警告；未修改共享引擎安装。当前灰模使用组件材质/回退显示。
- 可选编辑器工具构建仍有既有 UE API deprecation 提示；Blueprint 编译的 0 警告不等于所有引擎日志没有提示。

详见 `environment-observations.json`。还需队友在各自机器进行人工三波、压力/手感和平衡检查，以及完整升级/正式关卡回归。
