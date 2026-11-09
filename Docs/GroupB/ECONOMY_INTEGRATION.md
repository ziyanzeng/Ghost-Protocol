# A+B+C 战斗与经济联调

在 main 的 `/Game/GroupB/Testing/L_GroupB_CombatRing` Play，或运行根目录 `Play-Enemy-Lab.command`。默认项目地图仍是原 First Person 模板。

开局 500 HP、0 tokens、仅手枪。击杀 Basic/Fast/Tank/Shooter 分别获得 10/15/30/20 tokens。出生点右前方的灰模终端出售 150 tokens 的步枪；存活且本局运行时，距离不超过 300 cm、视线无遮挡，按 **E** 购买。购买不暂停波次，成功后立即装备；**Q** 切枪、**Shift** 冲刺、**I** 测试无敌（默认关闭）、**Enter** 重开。F7/F8 调试经济输入不启用。

## 接入和职责

- `BP_CombatGameMode.PlayerStateClass` 指向 Group C 的 `BP_PlayerState`。钱包、商品表、扣款、拥有记录、退款和购买事件仍由 Group C 实现。
- `BP_CombatController` 等待钱包、Director、终端就绪，绑定一次死亡和波次开始事件；玩家等待 `EconomyReady` 后发手枪并启动一次波次。
- `OnEnemyDied(RunNumber, Number, EnemyKind, Killer)` 是唯一奖励来源。只接受当前控制器的有效击杀、本局编号、有效敌人类型和未处理的敌人编号；空击杀者、其他控制器、旧局事件、重复通知及清场均不奖励。
- 奖励值集中在控制器 `KillRewards` 数组；`TokensEarned` 和 `RewardedEnemyIds` 支持诊断与账目核对。开始第一波时调用 `ResetWallet`，清空去重记录并记录新的世界内 RunId。HUD 每帧读取钱包真实余额，不根据事件 Delta 自行累加。
- 使用 Group C 的 `IMC_ShopTerminal` / `IA_Interact`，只响应 **Started**，避免长按重复触发。终端外观不参与碰撞；地图原有墙体、中央障碍和掩体仍阻挡角色、弹丸与交互视线。
- `TryBuyItem("Rifle")` 保留原交易流程。对 `GiveWeaponToPlayer` 增量添加后置检查：当前装备是请求的武器类、Actor 有效且确实存在于库存。失败返回原退款分支，不写入拥有记录。
- 死亡调用 StopRun 并拒绝购买/奖励，结果余额保留供查看。Enter 清钱包、ResetRun 后重载世界，销毁旧玩家、武器、弹丸、HUD 和事件绑定；恢复第一波、满血、零余额、单手枪。

`ResetWallet` 只重置经济数据，不负责删除武器；正式新局使用 Enter 的世界重载流程。跨世界不保留奖励去重记录。多人经济、升级系统、正式商店界面、gate/lockdown 和最终平衡不在本增量中。

## 增量编辑与验证入口

`Tools/GroupB/build_economy_integration.py` 只更新联调玩家/控制器/HUD/GameMode、钱包后置检查和一个终端；不重建敌人、波次、地图几何或导航。`build_combat_ring.py` 同步包含这些连接，防止后续重建恢复免费步枪。不要运行 `build_all.py` 全量覆盖其他资产。

可选编辑器工具新增 Enhanced Input 事件节点支持；游戏没有运行时 C++ 或 GroupBEditor 依赖。先按 README 的 BuildPlugin 命令构建到 `Saved/GroupB/EconomyEditorPlugin`，再启动：

```sh
ENGINE_ROOT="${UE_ENGINE:-/Applications/UE_5.8}"
"$ENGINE_ROOT/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" \
  "$PWD/Ghost_Protocol_Game.uproject" \
  -PLUGIN="$PWD/Saved/GroupB/EconomyEditorPlugin/GroupBEditor.uplugin" \
  -EnablePlugins=GroupBEditor,PythonScriptPlugin,EditorScriptingUtilities \
  -ExecutePythonScript="$PWD/Tools/GroupB/run_economy_checks.py" -unattended
```

用 `run_combat_checks.py` 替换最后的脚本路径运行战斗回归；两套测试使用独立的新 PIE 会话。`run_combat_playthrough.py` 只需要引擎自带 Python/editor scripting，自动瞄准并使用真实弹丸从手枪开始赚币，经控制器的终端距离/视线检查购买步枪，不直接加币、施加伤害、传送或开启无敌。

结果写入忽略的 `Saved/GroupB/`；本次归档见 `Validation/Economy/`。自动回归、自动三波、界面操作检查及人工平衡验收分别记录。
