# GhostProtocol_ShopAudio_v1 — 集成说明

交付日期：2026-12-09　·　面向：负责 UMG / Blueprint / 音频接入的开发者
游戏内文字为英文；本说明为中文。

本包是独立交付目录，**没有修改游戏仓库、Blueprint、地图或 Git 分支，没有运行任何迁移脚本，也没有发布任何内容**。所有资源均为代码生成的原创内容（SVG 矢量 + 程序化音频合成），无外部素材、无 PUBG 图标/截图/声音/商标。

> 预览图、原型和本文档中的所有数值（余额、价格、伤害、等级、属性）均为 **SAMPLE ONLY 示例数据**。其中部分取自仓库文档（2026-12，如 `Docs/Alpha/PURSUIT_RECOIL_VITALITY.md`、`COMPONENT_WEAPONS.md`）只为看起来合理，**不是已验证的平衡数值**，接入时必须改为 Blueprint 绑定。

---

## 1. 完成情况

### 已完成（ready）
| 类别 | 内容 |
| --- | --- |
| 预览 `01_Previews/` | 1920×1080：Weapons_Default、Upgrades_Default、Weapons_DragValid、Weapons_DragInvalid、Weapons_InsufficientFunds、Upgrades_PurchasedAndMax，另加 **Weapons_PurchaseStates**（处理中 + 交付失败 + 霰弹枪衰减 tooltip）。1440×900：两个默认页（独立适配布局，非缩放裁切）。 |
| 武器图 `02_UI/Weapons/` | 4 张 512×256 RGBA PNG，朝右、居中、占画布约 85%。**v3（2026-12-09）：改用网上的 CC0 素材**——Kay Lousberg 的 “2D Guns” 素材包（OpenGameArt，CC0 公共领域，可商用，无需署名；仍在 `04_Source/third_party/KayLousberg_2DGuns_CC0/LICENSE.txt` 注明来源）。对应：Pistol←pistol2，Rifle←smg2，Shotgun←shotgun（泵动式，枪管下有弹仓管），MachineGun 为 **原创绘制的 M249 风格轻机枪**（评审要求像 M249；素材包里没有机枪，网上也没找到许可合适的 M249 图标），沿用该素材包的扁平画风与配色，含弹箱、枪管提把、折叠两脚架、长枪管与消焰器；源文件 `04_Source/svg/Weapons/T_UI_Weapon_MachineGun_M249style.svg`。由 `import_weapons.py` 转为纯白可着色图：外形不透明，原图较暗的明暗部分变为半透明，保留内部细节。 |
| 升级图标 `02_UI/Upgrades/` | 10 张 256×256 白色 RGBA 图标，统一 18 px 描边、24 px 内边距，32–48 px 下可辨认。 |
| 通用图标 `02_UI/Common/` | 14 张 128×128：Close、Token、Drag、Lock、Unlock、Check、Swap、Head、Chest、Legs、Warning、Info、Backpack、FrameCorner（可选科幻角框）。 |
| 源文件 `04_Source/svg/` | 所有 PNG 对应的可编辑 SVG；`04_Source/tools/` 可一键重新生成整包（`sh 04_Source/tools/build_all.sh`，需 python3 + Google Chrome）。 |
| 规格 `03_Specs/` | `design_tokens.json`、`layout_spec.json`（两种分辨率坐标、锚点、内边距、滚动区、适配规则）、`interaction_spec.md`、`ui_copy_en.csv`（118 个稳定文本键）、`asset_manifest.csv`、`audio_event_map.csv`、`audio_validation.csv`。 |
| 原型 `04_Source/prototype/index.html` | 离线 HTML/CSS/JS 交互原型（双击即可，无 CDN / 服务器 / 账号）。**不是 UMG 实现，未接入游戏。** |
| 评审 `REVIEW.html`、`03_Specs/review_signoff.csv` | 离线评审页（预览/贴图/音效，OK/FIX/REJECT + 备注）与最终签核记录：88/88 OK（2026-12-09）。 |
| 试听 `03_Audio/audition_index.html` | 每个 WAV 单独播放，按事件名和变体编号分组，附波形与测量值。 |

### 占位（placeholder）
| 内容 | 原因 |
| --- | --- |
| `04_Source/prototype/assets/preview_bg_placeholder.svg` | 仅为预览背景，不是游戏资源，不要导入。 |

### 缺失（missing）
无。可选扩展（金属脚步、护盾破碎、攀爬、4 个 UI 音效、Common 额外图标）均已交付。
**未打包字体文件**（有意为之，见第 5 节）。九宫格面板贴图不需要（面板全部用 UMG 原生 Border/圆角/颜色绘制），因此未提供。

---

## 2. 需要开发者确认的问题（重要）

1. ~~装备模型~~ **已决定：采用双槽 + 背包方案（2026-12-09）。** 原问题如下，保留作为实现说明： 需求要求“拥有 ≠ 携带，最多装备 2 把（SLOT 1 / SLOT 2），1/2 为装备槽，Q 在两把之间切换”。而当前 `main`（`Docs/Alpha/COMPONENT_WEAPONS.md`“Four-weapon inventory”）是：`1/2/3/4` 直接选择手枪/步枪/霰弹枪/机枪，`Q` 在**所有已拥有**武器间循环，没有“携带 2 把”的概念。要实现本 UI，需要在 `BP_ShooterCharacter` 中增加 2 槽装备数据（以及 1/2/Q 的输入映射改动、移除 3/4 直选）。这是玩法改动，超出 UI 范围。**需要在游戏侧实现**：
   - `BP_ShooterCharacter` 增加两个携带槽（例如 `CarriedSlots[2]`，元素为武器类别 ID），与现有拥有集合 / `_Weapons` 分开；新局为 `[Pistol, None]`。
   - 商店通过一个函数修改槽位（如 `SetCarriedSlot(Slot, WeaponId)`，内部处理替换与交换，保证同一武器不会出现在两个槽），只在休息阶段允许调用。
   - 战斗输入：`1` → SLOT 1，`2` → SLOT 2，鼠标滚轮在两槽间切换；移除 `3`/`4` 直选和 `Q` 循环全部已拥有武器（`Q` 是否保留为“切到另一槽”由团队定）。
   - HUD 弹药显示与切枪只考虑两个携带槽；背包中的武器保留弹药状态但不能在战斗中切出。
   - 购买武器后放入背包；若 SLOT 2 为空，可选择自动放入（见第 3 条）。
2. **Esc 冲突。** 现有 Esc 打开暂停菜单。商店打开时需要由商店消费 Esc（关闭商店 / 取消拖拽），否则会同时触发暂停。
3. **购买武器后是否自动装备。** 现有流程“购买成功即装备”。本规范默认**不自动替换**当前装备，只提示拖入；若有空槽，可以考虑自动放入空槽。请确认。
4. **部位伤害倍率。** 示例使用 HEAD 2.0× / CHEST 1.0× / LEGS 0.6×，来自 `Docs/GroupB/COMBAT_REVISION.md`；Alpha 当前 `ApplyAlphaHit` 的实际倍率请以 Blueprint 为准并绑定。
5. **示例中的手枪/步枪基础伤害（25 / 20）是编造的示例值**；霰弹枪 14×8、机枪 18、弹匣/备弹、价格取自仓库文档但可能已过期。
6. **重脚步 vs 枪声。** 重脚步相对轻脚步更重（短时 RMS 高约 6 dB），但我无法得知最终枪声电平。请在引擎里用 Sound Class / Submix 把敌人脚步整体压在玩家枪声之下，而不是重新渲染文件。
7. **武器图来自第三方 CC0 素材包**，不是 `Content/Alpha/Weapons/Armory/SK_Wisp / SK_Relay / SK_Breach / SK_Bastion` 的渲染。若希望与游戏模型完全一致，可在 UE 中对这四个模型做正交截图（透明背景、朝右）替换同名 PNG，尺寸保持 512×256。
8. **布局微调**（已记录在 `layout_spec.json → meta.adjustments_vs_brief`）：新增 40 px 页脚按键提示栏，主内容底边改为 y=960；为放置 `EQUIPPED WEAPONS` 标题，SLOT 1 / SLOT 2 改为 y=176 / 352、高 168；Stats 改为 y=528、高 432。上下堆叠顺序不变。

---

## 3. 文件清单（摘要）

完整清单见 `asset_manifest.csv`（由脚本扫描磁盘生成，与实际文件一一对应，含尺寸、采样率、位深、声道、时长、来源、许可、状态）。

```
GhostProtocol_ShopAudio_v1/
├─ 01_Previews/        9 张 PNG（7×1920×1080 + 2×1440×900）
├─ 02_UI/
│  ├─ Weapons/         T_UI_Weapon_{Pistol,Rifle,Shotgun,MachineGun}.png          512×256
│  ├─ Upgrades/        T_UI_Upgrade_{Damage,…,DoubleJump}.png (10)                256×256
│  └─ Common/          T_UI_Icon_{Close,Token,Drag,Lock,Unlock,Check,Swap,
│                      Head,Chest,Legs,Warning,Info,Backpack,FrameCorner}.png (14)          128×128
├─ 03_Audio/
│  ├─ Enemies/         47 个 WAV（33 必需 + 14 可选）
│  ├─ UI/              4 个 WAV（可选）
│  └─ audition_index.html
├─ 03_Specs/           README_Integration_zh.md, interaction_spec.md, design_tokens.json,
│                      layout_spec.json, ui_copy_en.csv, asset_manifest.csv,
│                      audio_event_map.csv, audio_validation.csv
└─ 04_Source/
   ├─ svg/             全部 PNG 的可编辑 SVG 源
   ├─ prototype/       离线交互原型（index.html, app.js, styles.css, sample_data.js …）
   └─ tools/           生成与验证脚本（build_all.sh 一键重建）
```

来源与许可：全部为本项目原创、代码生成（`source` 列注明生成方式），许可写为“团队课程项目可自由使用与修改”。没有任何外部来源资源。

---

## 4. UI 导入建议（UE 5.8）

**导入路径**：`/Game/Alpha/UI/ShopV2/`（可再分 `Weapons/`、`Upgrades/`、`Common/`）。文件名已符合 ASCII + 下划线规范，导入后资源名与文件名一致。

**贴图设置**（导入后在 Texture 编辑器中设置，或批量 Property Matrix）：

| 设置 | 值 |
| --- | --- |
| Compression Settings | `UserInterface2D (RGBA)` |
| Texture Group | `UI` |
| sRGB | 开 |
| Mip Gen Settings | `NoMipmaps`（UI 组默认）。若武器图在 200×100 槽位中缩小后出现锯齿，可改用 `FromTextureGroup` 并开启 mip。 |
| Never Stream | 开 |

**防白边/黑边**：PNG 为直通 alpha（非预乘），并且已做边缘填充（`bleed_png.py`）：图标和武器图的全透明像素 RGB 均为白色。双线性过滤或 mip 都不会在边缘混入黑色/白色。alpha 未被改动。

**着色**：升级图标和通用图标为纯白，使用 UMG Image 的 `Color and Opacity` 按 `design_tokens.json` 着色（Token→price_orange，错误→error_red，等）。武器图现在也是纯白，同样用 `Color and Opacity` 着色（建议 text_primary，未拥有时降低不透明度）。

**面板**：用 Border / Image（Draw As = Rounded Box）+ 颜色参数绘制，不需要背景大图。可选的科幻角框：`T_UI_Icon_FrameCorner` 放在面板四角（Render Transform 旋转 0/90/180/270），颜色 accent_cyan、alpha 0.55，约 14–20 px。

**文本**：所有文字、价格、数值、槽位编号都是独立 Text 控件，文本来自 `ui_copy_en.csv`（建议导入为 String Table，key 与 CSV 一致；`{Name}` 为 `FText::Format` 命名参数）。

**数据绑定**：动态内容（余额、价格、等级、上限、属性、伤害、弹药）全部从现有系统读取：`BP_PlayerState`（钱包、购买结果事件）、`DT_AlphaShopItems`（价格/描述）、`BP_ShooterCharacter` 的属性与升级等级函数、武器组件（伤害、弹丸数、弹药）。UI 不得复制公式；NEXT 预览值也应由游戏侧函数提供（例如以“等级+1”调用现有重算函数的纯函数版本）。

**分辨率适配**：以 1920×1080 搭建 Canvas，DPI Scale Rule 使用默认 Shortest Side；当视口比 16:9 窄或正文缩放后小于 16 px 时，切换到 `layout_spec.json` 中的 1440×900 方案（侧边距 32、右栏 520、字号 17/16/15）。

---

## 5. 字体

未打包任何字体文件（避免授权问题）。
- 主字体：**Roboto**（Apache-2.0），UE 自带（Engine/Content/Slate/Fonts），是 UMG 默认字体，无需导入。
- 可选标题/数字字体：**Rajdhani**（SIL OFL 1.1）。如采用，请从 Google Fonts 官方仓库获取并一并放入 OFL.txt。
- 备选：Roboto Condensed、Segoe UI、Helvetica Neue、Arial。
- 原型与预览图使用系统字体栈，在 macOS 上实际渲染为 Helvetica Neue，与游戏内字体略有差异。

---

## 6. 音频导入建议

**格式**：全部为 WAV、PCM 24-bit、48 000 Hz、单声道、干声、无混响、无立体声距离效果、非循环。UE5 可直接导入为 SoundWave（导入时转为引擎内部格式）。

**导入路径**：敌人 `/Game/Alpha/Audio/Enemies/`，UI `/Game/Alpha/Audio/UI/`。

**建议接法**：
- 每个事件组做一个 MetaSound 或 Sound Cue：Random（不立即重复）+ 轻微 Pitch 随机（0.95–1.05）。
- Sound Attenuation：脚步约 2 500 cm、受击约 4 000 cm 衰减距离；开启遮挡（Occlusion）。不要在文件里做远近版本。
- Sound Concurrency：见 `audio_event_map.csv`；霰弹枪多颗弹丸同帧命中同一敌人时合并为一次（或每敌人 ~40 ms 限速），不要叠 8 次。
- Sound Class：Enemy Footsteps / Enemy Combat / UI 分开，便于整体平衡（尤其第 2 节第 6 条）。
- 事件触发时机、位置、并发说明全部在 `audio_event_map.csv`。

**声音风格（v2，2026-12-09 评审后重做）**：评审结论为原版音调过高、过亮。脚步、近战命中、受击、护盾、攀爬全部重做为**低沉、发闷**：脚步模拟人穿靴走在真实混凝土上（脚跟闷响 + 脚尖滚落 + 低通后的鞋底摩擦，无机械“咔哒”）；重型脚步更重更低；金属地面为短促发闷的钢板声，不振铃；装甲受击模拟厚板（陶瓷/钢板 + 衬垫）被击中的低沉“咚”，几十毫秒内衰减，无“叮当”；身体受击为闷击，无电火花；**v3 更正：游戏里的护盾是实体防弹盾，护甲是现代军用 Kevlar 防弹衣。** 因此受击音全部改为步枪弹击中实物的声音：身体（软质 Kevlar 防弹衣）为最闷的“噗”；护甲（Kevlar 背心内插陶瓷/UHMWPE 板）为更硬的“啪”+ 极短陶瓷碎裂 + 厚重闷击，不振铃；护盾（实体复合防弹盾）为更重的“咚”+ 盾板低频弯曲 + 轻微握把磕碰；护盾破碎为复合材料开裂、碎片掉落，没有任何能量/电子成分。2 kHz 以上能量占比由原来最高 57% 降到 ≤0.2%，频谱质心约 90–310 Hz（见 `audio_validation.csv` 新列 `spectral_centroid_hz`、`energy_above_2khz_pct`）。挥击与 UI 音效评审通过，未改动。

**验证**：`03_Specs/audio_validation.csv` 为工具实测：格式头、时长是否在需求范围、样本峰值（全部 ≤ −3 dBFS，实际 −4.8 ~ −16.6）、50 ms 短时 RMS（组内一致）、起始静音（≤ 0.65 ms，无可感知前导静音）、首尾样本（< −60 dBFS，无爆音风险）、DC 偏移、削波数（0）、MD5 唯一性、组内波形相关性（< 0.9 即非拷贝；这个指标只能排除复制，**不能证明听感上的差异**）、亮度与到峰时间（描述变体差异）。
**人工评审已完成（2026-12-09）**：项目负责人在 `REVIEW.html` 中逐一查看全部 9 张预览、28 张 UI 贴图，并逐个试听全部 51 个 WAV，经过 3 轮修改后 88 项全部 OK。记录见 `03_Specs/review_signoff.csv`；`audio_validation.csv` 的 `listening_check` 与 `asset_manifest.csv` 中 WAV 的 status（`ready`）均据此生成。

---

## 7. 重新生成

```sh
sh 04_Source/tools/build_all.sh
```

脚本只写入本目录，不会触碰游戏仓库。音频使用固定随机种子，重复运行结果一致；修改 `synth_audio.py` 中的配方参数即可调整声音。
