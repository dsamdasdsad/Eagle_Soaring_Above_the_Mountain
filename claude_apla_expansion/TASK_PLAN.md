# Claude: Temporary Authority — TASK_PLAN

> [0.3.0 Alpha 更新、统一验收和安装说明](docs/ALPHA_030.md) · 下方保留早期开发记录。

> **当前状态（2026-12-22，北京时间 UTC+8；Integration QA 维护本文件）**
> 用户自行实机测试，未在引擎验证；已存在静态结果仅记录快照。
> - **当前唯一上游：The Fire Rises（TFR，Workshop 3350890356）**。Base `1.20.2.1`（真实 launcher-settings）+ TFR `1.0.9.1c`（真实 descriptor，supported_version `1.19.*`）+ 本扩展；两个 descriptor 均只依赖 TFR。TFR 的自声明 `1.19.*` 与 Base `1.20.2.1` 是**实际声明不一致**，未做兼容性实机验证，不写成“只是描述符滞后”。
> - **TFR-only 数据源改造完成**：所有验证器的 GFX/脚本/纹理/法律白名单只解析 Base + TFR + 本扩展；LRD 根与回退已删除。`ART_MANIFEST` 的 14 条复用记录（13 条有效 GFX）逐条声明 TFR/BASE 的 definition_root 与 texture_root，并按真实 .gfx→texture 交叉；不再信任旧 source 文本。
> - **DEBUG 夹具已落盘（另一 Flash 实现）**：`claude_apla_debug` 新类别/3 个决议/确认-取消事件/受控回调；人类、USA 2020 新开局开局即可见可点、成本 0、AI 权重 0；确认前只写 pending，确认后经 TFR 真实 usa.5/usa.6/usa.104/apla.22 走受控链。不直接设接管完成旗标、不完成国策、不启动核心圈。详见 `docs/DEBUG_TESTING.md` 与本文件下方验证记录。
> - **本轮 scoped 静态检查（非最终打包门）**：Phase1 exit 0 / 16 PASS / 46 keys；Takeover exit 0 / PASS（模板来源恰为 1 个真实 TFR source）；Core exit 0 / 428 PASS / 0 FAIL / 0 WARN；North exit 0 / 16 PASS；`validate_integration.py --require-complete --json` exit 0 / PASS / errors=0 / warnings=0 / pending=0；fixtures exit 0 / **24** cases（原 22 保留 + fake-LRD negative + TFR positive）/ 0 failures + `--lrd` CLI 拒绝；fixture 仅证明静态检查能抓错。
> - **`in_game_verified = false`**：没有任何 engine PASS 记录。事件/作用域、确认时序、usa.6 约 4 天队列、apla.22 旗标时序、实际存档、GUI、继承与 North 结算全部待实机；不得声称可玩、兼容已过、继承完整。
> - **时间戳**：本文件/QA 报告统一北京时间（UTC+8）。
> - 接口注册表：`docs/INTERFACES.json`；测试与人工验收表：`docs/INTEGRATION_TESTS.md`；用户说明：`README.md`；DEBUG 流程：`docs/DEBUG_TESTING.md`。

## 0. 当前有效架构与边界

- **目标组合**：The Fire Rises（TFR）+ 本扩展；加载顺序 TFR → Claude: Temporary Authority。本机 Base 1.20.2.1；TFR 自声明 supported_version 1.19.*，版本差异未测，不宣称兼容。
- **真实 TAG**：`CLD` 是真实后继国家；玩家在接管时切换到 CLD 并保留正常国策槽，之后才移除 APA。不是化妆改名或外观标签。
- **首版支持范围**：正常战役只支持从美国内战爆发起由人类控制 APA 的流程；`war_over` 后才进入或中途切入的旧流程不在首版支持范围，未测、不保证。另提供只限新测试档的 DEBUG 入口，可从 2020 美国新开局一键受控测试；它不是自然路线证据。
- **两阶段门槛（脚本实现，运行未验）**：第一阶段 APA 开场事件/4 条决议/影响力；身份事件 `claude_apla.3` 需影响力 ≥ 50；第二阶段需加州统一门槛 `APA_politics_unlocked_flag` + 台账公开 + 身份事件记录 + 影响力 ≥ 60，由人类 APA 通过接管决议召开听证；低于 60 时听证准备决议（+10，14 天冷却）；人工复核门槛影响力 ≥ 6；拒绝 −5。CLD 不要求继续 APA 第一阶段决议；influence 变量由接管显式复制。
- **6+6 双轨**：CLD 树中 6 个玩家可点国策 + 6 个 Claude 核心圈真实国策；后者对玩家永久不可点，由隐藏事件链以 `activate_shine_on_focus` + `complete_national_focus` 排程完成；设计为与玩家国策并行，不得清空/改选玩家当前国策的运行时结论仍待实机验证。调度单入口、按 shine/flag 幂等、读档不重排。完整列表见 `docs/INTERFACES.json`。
- **重要继承边界（原型限制）**：接管**不保留** APA 的政治点数（PP）、预备人力、未完成科研/生产线队列、自定义模板/变体；接管后**重建 4 个通用模板**；3 个原上游 locked 模板的行为**未测/待测**。不写成“完整继承”。
- **全美后期**：TFR 后期脚本对既有 TAG 硬编码，不识别 `CLD`；相关后期路径可能失效，属于**原型边界**，需后续兼容处理。
- **北方入口**：风险评估 `claude_apla_northern_risk_assessed_flag` + 军队誓约 `claude_apla_military_oath_set_flag` → 确认启动 → 14 天准备（期间可取消）；地方战役收束不要求全国和平；运行结果待实机。
- **美术**：`docs/ART_MANIFEST.json` 绑定已交付（`binding_pending = false`）。自有 GFX→texture 已交叉；14 条 `approved_reuse` 逐条有 `definition_root` 与 `texture_root`，由验证器只在声明的 TFR/BASE 根内解析 .gfx 与纹理；合法 Base/TFR 复用不等于占位。不能为了 0 warning 放松检查。原版 `effectFile = gfx/FX/buttonstate.lua` 是 Base 同型 shader/effect 别名，不是纹理；3 组 shine 渲染与绑定图仍待实机。未付费出图、未上传、未安装图像 MCP。在实机证据前 `in_game_verified` 始终为 false。
- **当前事件命名空间**：`claude_apla`、`claude_apla_takeover`、`claude_apla_circle`、`claude_apla_north`、`claude_apla_debug`。
- **本轮 scoped 静态检查已做**（详细命令/输出见 `docs/INTEGRATION_TESTS.md` 当前记录；非最终打包门）：phase1/ takeover/ core/ North 全部 exit 0；`validate_integration.py --require-complete --json` exit 0 / PASS / 0 errors / 0 warnings / 0 pending；24 fixture + fake-LRD CLI 拒绝通过。全项目 final gate 与新包由主代理 GO 后执行；此结果仅为静态检查，不是 engine PASS。

## 已被取代的旧记录（仅历史）

- “44 keys / 44 条 key”已被多模块落盘后的当前 key 数取代（最终数以最终验证为准）。
- “阶段一 14 PASS”已被后续 Phase-1 自测（16 PASS / 46 keys）与最终整合检查取代。
- “阶段二不在本文件 / 未实现”已被 Takeover / Core / North 落盘取代。
- 旧阶段一 AI 行为说明（如“AI APA 仍会收到事件一效果”“AI 不会刷影响”）只保留历史语境；当前 human-only once 与 AI 边界以当前脚本和最终验收为准。
- 旧“玩家进入 APA 是前置 / 不实现切换”说明已被接管切换流程取代。

---

# 以下为阶段一历史记录（主代理移交前；已被后续修订取代）

> **历史文档**：下方为 2026-12-21 阶段一初始化时的记录，仅保留审计痕迹，不代表当前状态；当前以顶部“当前状态”“docs/INTERFACES.json”“docs/INTEGRATION_TESTS.md”为准。

## 1. 项目与版本边界

- 项目目录：`E:\documents\Paradox Interactive\Hearts of Iron IV\mod\claude_apla_expansion`
- 顶层 mod 文件：`E:\documents\Paradox Interactive\Hearts of Iron IV\mod\claude_apla_expansion.mod`
- Mod 名称：**Claude: Temporary Authority**
- 首个支持组合：本机 The Fire Rises + 潜龙腾渊（中国扩展与完善） + 本扩展。旧 `LRD_usa_sub` / USB 工程**不是依赖**，未修改。
- 本机版本证据（读取所得）：
  - 原版：`F:\steam\steamapps\common\Hearts of Iron IV\launcher-settings.json`，`rawVersion = 1.20.2.1`，`displayName = Operation Postern v1.20.2.1.0f3f`。
  - The Fire Rises：Workshop 3350890356，`descriptor.mod` 的 `version = 1.0.9.1c`、`supported_version = "1.19.*"`。
  - 潜龙腾渊（中国扩展与完善）：Workshop 3504418504，`version = 国庆适配性更新`、`supported_version = "1.19.*"`。
- **版本差异已记录**：本扩展 `supported_version = "1.20.*"`（对本机原版版本诚实），但两个上游只声明 1.19.*；这是未验证的版本差，**不声称兼容**，也不声称运行时一定通过。
- TFR 与 LRD 的上游目录均大量使用 `replace_path`（包括 `events`、`common/on_actions`、`common/decisions`、`common/decisions/categories`、`common/ideas`、`common/scripted_effects`、`common/scripted_localisation` 等）。本扩展：
  - **不写任何 replace_path**；
  - 只新增文件；
  - 在 descriptor 中声明依赖 `"The Fire Rises"` 与 `"潜龙腾渊（中国扩展与完善）"`，要求加载顺序为 TFR → LRD → 本扩展，使本扩展的新文件在上游 replace_path 之后加载。
- 命名冲突检查：在 TFR 与 LRD 的全部文件中检索 `claude_apla`，结果均为 0；`on_daily_APA` 在 vanilla/TFR/LRD 现有 on_actions 中无同名定义（此前还核实 `on_monthly_APA` 亦无同名定义）。本扩展的所有新标识符（脚本 ID、变量、标志、决议、国策前的决议、事件命名空间、本地化键）统一 `claude_apla_` / `claude_apla` 前缀；仅引用上游既有 `USA_american_civil_war_global` 与 `APA_politics_unlocked_flag`。
- 本地化：English + Simplified Chinese 双文件、UTF-8 **BOM**、键完全一致。

## 2. 阶段一范围

已实现：
1. 一次性介绍事件，开放「战时技术合作协议」决议类别。
2. 一条 **Claude 影响力** 国家变量（`claude_apla_influence_var`，范围 0..100，钳制）。
3. 四条决议：接入配给调度、开放基础设施调度、保留人工复核、公布运行台账。
4. 三个剧情事件（事件一、二、三），文字仅从 `E:\harness\Dare to act\deliverables\hoi4-claude-2026-12-23\临时授权-剧情初稿.md` 精简为双语正文；高阶剧情未改写。
5. 决议类别说明给出真实门槛指引：加州统一已确认、运行台账已公开且 Claude 影响力 >= 60 时，可召开连续性授权听证会；实际接管由其他 DP 处理，阶段一**没有**假接管事件，**没有**给玩家的未实装占位弹出事件。
6. 泛用 GFX 临时占位（见第 6 节），不假称原创美术已入游戏。

明确不在阶段一：国家接管、CLD 新 TAG、真实核心圈、国策树、完整战争迁移、事件四及以后、美术转换。相关文件未创建、未占用。

## 3. Hook 选择与上游时序（已核实源码行）

- `TFR_scripted_effects_USA.txt:2377` 定义 `USA_civil_war_outbreak_effect`；该效果内 `3922` 起 `APA = { ... }` 创建 APA（含 `USA_civil_war_faction = yes`、`load_oob = "APA_2020"` 等）。该效果由 `usa.6`（`TFR_events_USA.txt:320-334`，隐藏即时效果）调用。
- 全局标志 `USA_american_civil_war_global` 由 `USA_civil_war_begins` 设置：`TFR_scripted_effects_USA.txt:4836-4837`；该效果由 `usa.104` 的 immediate 调用（`TFR_events_USA.txt:2416-2433`）。因此全局标志出现时 APA 创建已执行；脚本仍额外检查 `country_exists = APA` 与 `tag = APA`。
- `USA_american_civil_war_over_global` 在阶段一**未作为门槛使用**（见风险）。
- 统一信号：`APA_politics_unlocked_flag` 由 LRD 的 `apla.22` 在 immediate 中 `set_country_flag = APA_politics_unlocked_flag` 设置（`F:\steam\steamapps\workshop\content\394360\3504418504\events\TFR_events_APA.txt:673-696`，设置行 689）。它是 **country flag**，不是 global flag。
- 采用的 hook：新增 `common/on_actions/claude_apla_on_actions.txt`，写 `on_daily_APA = { effect = { ... } }`（每日粒度；原月度方案经主代理同意后，因找到本体 `on_daily_<TAG>` 证据而缩短）。
  - 依据：vanilla `common/on_actions/00_on_actions.txt` 已有 `on_daily_SWE`（243 行）、`on_daily_GER`（5908 行）等 `on_daily_<TAG>` 先例；其 `effect` 作用域为该国家（例如 `on_daily_GER` 直接使用 `surrender_progress`、`has_country_flag`）。TFR 自身也有 `on_weekly_APA`，说明 tag 专属 on_action 对 APA 也可用。`on_daily_APA` 在 vanilla/TFR/LRD 现有 on_actions 中无同名定义。
  - 延迟声明：每日检查也可能在条件满足后的下一次每日触发才出现；**最多约延迟 1 天，不保证在内战开始当日/旗标设置当日出现**。不得把它写成“精确在内战首日出现”。（本轮实际采用的 `on_daily_APA`；此前“最多约一个月”仅适用于被替换的月度方案。）
  - 没有复制旧 USB 的测试 on_actions；没有自行发明引擎语法。
  - 触发条件：`tag = APA`、`has_global_flag = USA_american_civil_war_global`、`country_exists = APA`、未设 `claude_apla_intro_fired_global` / `claude_apla_intro_fired_flag`。通过 global + country 双锁保证一次性；通过 `fire_only_once = yes` 事件再兜底。
  - 事件三由同一 hook 检查：`has_country_flag = claude_apla_cooperation_open_flag`、`has_country_flag = claude_apla_ledger_published_flag`、`check_variable = { var = claude_apla_influence_var value = 50 compare = greater_than_or_equals }`、global/country 双锁后触发 `claude_apla.3`。
- **玩家进入 APA 是前置（主代理 2026-12-21 确认）**：所有叙事事件与决议栏都只绑定 APA，**不会发到 USA 等错误国家**；不控制 APA 的玩家按设计看不到（AI APA 仍会收到事件一效果）。四条决议都写了 `ai_will_do = { base = 0 }`，所以 AI 不会继续刷影响。阶段一先完成 APA 体验；玩家切换/进入 APA 的流程是后续阶段工作。

## 4. 阶段一触发顺序（真实脚本 ID）

1. **每日 hook** `on_daily_APA`（`claude_apla_on_actions.txt`）在 TFR 内战 global flag 已设且 APA 存在、未触发过时，设置 `claude_apla_intro_fired_global` / `claude_apla_intro_fired_flag`，触发国家事件 **`claude_apla.1`**。
2. **`claude_apla.1`**（事件一）：
   - 立即：设置 intro 双锁；若变量不存在则初始化为 0。
   - 选项 `claude_apla.1.a`（给予有限授权）：设置 `claude_apla_cooperation_open_flag`、`claude_apla_limited_authorization_flag`，影响力设为 20，给予 90 天 `claude_apla_limited_authority_idea`。
   - 选项 `claude_apla.1.b`（先试一条救援线）：设置 `claude_apla_cooperation_open_flag`、`claude_apla_pilot_rescue_flag`，影响力设为 10，给予 60 天 `claude_apla_pilot_rescue_idea`。
   - 两选项都开放类别；没有因谨慎而锁死主线。
3. **第一条扩展决议**（`claude_apla_ration_dispatch_decision` 或 `claude_apla_infrastructure_dispatch_decision`）完成时调用脚本效果 **`claude_apla_queue_event2`**，设置 `claude_apla_event2_queued_flag`，排程（+7 天）国家事件 **`claude_apla.2`**。这对应剧情稿的“第一次扩展授权后”；事件二只排一次。
4. **`claude_apla.2`**（事件二）：
   - 选项 `claude_apla.2.a`（扩大自动调度）：`claude_apla_automation_route_flag`，影响力 +10，180 天 `claude_apla_automation_efficiency_idea`（补给消耗 -5%）。
   - 选项 `claude_apla.2.b`（规定人工复核）：`claude_apla_human_review_route_flag`，影响力 +4，稳定度 +3%，180 天 `claude_apla_limited_automation_idea`（补给消耗 -2%），并记录人工复核监督。
   - 两个选项的数值实际不同（影响、补给效率、稳定度），不是“聪明/愚蠢”或空选项。
5. **`claude_apla_publish_ledger_decision`**（公布运行台账）：一次性（`fire_only_once = yes`），设置 `claude_apla_ledger_published_flag` 与 `claude_apla_identity_public_flag`；不影响国家标签/政治结构。
6. **事件三 `claude_apla.3`**：由每日 hook 在台账已公开且影响力 >= 50 时触发（一次性，双锁）。文本明确 Claude 本体 vs Anthropic 代表团/公司；选项只记录发言，不改 TAG、不夺权。
7. **连续性授权听证会门槛指引**：`common/scripted_localisation/claude_apla_scripted_localisation.txt` 的 `claude_apla_continuity_hearing_status` 在 `original_tag = APA`、`has_country_flag = APA_politics_unlocked_flag`、`has_country_flag = claude_apla_ledger_published_flag`、影响力 >= 60 时，于决议类别说明追加「可召开连续性授权听证会」。类别说明还始终列出三条门槛。它不是事件、不是可点击决议，也不会执行接管；实际接管脚本由其他 DP 负责。
8. **阶段一结束**。没有事件四+、没有 TAG 切换、没有国策/核心圈写入。

每日 hook 的检查粒度是每日一次；事件一/事件三在条件满足后的下一次每日触发，最多约延迟 1 天，**不保证在内战开始当日出现**；这是已知延迟，不是漏触发。

## 5. 决议与可调数值（调试可见，不是已测平衡）

| ID / 变量 | 效果 | 成本 / 冷却 |
|---|---|---|
| `claude_apla_influence_var` | 影响力，0..100（`clamp_variable` 钳制） | 事件一初始 20 或 10 |
| `claude_apla_ration_dispatch_decision` | 120 天 `claude_apla_ration_schedule_idea`（补给消耗 -5%）；影响力 +8 | 0 PP；冷却 30 天 |
| `claude_apla_infrastructure_dispatch_decision` | 180 天 `claude_apla_infrastructure_cost_idea`（基础设施建设速度 +10%；消费品系数 +5%，生产机会成本）；影响力 +10 | 0 PP；冷却 45 天 |
| `claude_apla_human_review_decision` | 稳定度 +4%；影响力 -6（下限 0） | 25 PP；冷却 30 天 |
| `claude_apla_publish_ledger_decision` | 一次性公开台账与身份（`claude_apla_ledger_published_flag`、`claude_apla_identity_public_flag`） | 0 PP；`fire_only_once` |
| 事件一 | A：影响力=20，90 天补给 -4%；B：影响力=10，60 天补给 -2% | 剧情选择 |
| 事件二 | A：影响力 +10，180 天补给 -5%；B：影响力 +4，稳定度 +3%，180 天补给 -2% | 剧情选择 |
| 事件三 | 公开身份；不改 TAG / 不夺权 | 无 |
| 连续性授权听证会门槛指引 | `APA_politics_unlocked_flag` + 台账公开 + 影响力 >= 60 时显示可召开 | 仅显示，无效果 |

决策都设置 `days_remove = 0` + `days_re_enable` 冷却（或 `fire_only_once`），不允许同日无限刷；`ai_will_do = { base = 0 }` 防止 AI 自动刷决议。数值、阈值（事件三 50、接管/连续性授权听证会门槛统一 60）都是可调值，调整时需同步改脚本与双语本地化 tooltip。influence 变量最终共享名保留为 `claude_apla_influence_var`。

## 6. 新增文件清单与美术占位

新增（均在 `claude_apla_expansion` 内，除非注明）：
- `descriptor.mod`
- 顶层（项目文件夹外、mod 根目录下）：`claude_apla_expansion.mod`
- `TASK_PLAN.md`（本文件）
- `common/on_actions/claude_apla_on_actions.txt`
- `common/scripted_effects/claude_apla_scripted_effects.txt`
- `common/scripted_localisation/claude_apla_scripted_localisation.txt`
- `common/decisions/categories/claude_apla_decision_categories.txt`
- `common/decisions/claude_apla_decisions.txt`
- `common/ideas/claude_apla_ideas.txt`
- `events/claude_apla_events.txt`
- `localisation/english/claude_apla_l_english.yml`
- `localisation/simp_chinese/claude_apla_l_simp_chinese.yml`
- `tools/validate_phase1.ps1`（只读静态校验脚本，不启动游戏）

**美术 = 临时占位，原创美术尚未转换、未入游戏**：
- 决议图标：`generic_decision` → `GFX_decision_generic_decision`（vanilla `interface/decisions.gfx`）。
- 类别图标：`generic_political_discourse` → `GFX_decision_generic_political_discourse`（TFR 的 decision GFX；vanilla/TFR interface 中已证实存在）。
- 事件图：`GFX_report_event_generic_read_write`、`GFX_report_event_generic_parliament`（vanilla `interface/eventpictures.gfx`）。
- 理念图：`generic_supply_lines`、`generic_logistics`、`generic_production_bonus`、`generic_supply_depot` → 对应 `GFX_idea_*`（vanilla `interface/ideas.gfx`）。
- 未新增任何图片文件；未修改或引用 art-draft 路径；原创美术转换属于后续工作。

未修改：旧 `LRD_usa_sub`、TFR/LRD 安装与 Workshop 目录、现有描述符、launcher、`dlc_load.json`、备份、参考、剧情文档、art-draft。未自动启用本 mod（未写 playset / dlc_load）；需用户在启动器手动启用并确保 TFR → LRD → 本扩展的顺序。

## 7. 静态验证

命令（在工作目录或任意目录均可）：

```powershell
pwsh -NoProfile -File "E:\documents\Paradox Interactive\Hearts of Iron IV\mod\claude_apla_expansion\tools\validate_phase1.ps1"
```

校验内容：必需文件、descriptor/.mod 名称/依赖/真实路径/无 replace_path、Phase-1 自有脚本花括号与字符串、事件 namespace 与定义/调用引用、`on_daily_APA` 与门槛触发条件、连续性授权听证会门槛（统一 + 台账公开 + 60）与旧内部调试文案是否已移除、决议类别块一致性、全前缀与变量 ID、`add_to_variable`/`set_variable` 与 `clamp_variable` 覆盖、钳制 0..100、双语 loc BOM/头/键一致/重复键/脚本引用缺键、GFX 引用存在性、基础设施调度理念同时包含两个 modifier、Phase-1 自有脚本无阶段二共享接口。脚本只扫描阶段一自有 7 个 txt 文件，避免与并行 DP 文件互相污染。  
静态校验不启动 HOI4，也不验证引擎解析、mod 加载顺序、事件触发或数值平衡。

**实际运行结果（历史）**：14 项 PASS、`VALIDATOR_EXIT=0`；已被后续 Phase-1（16 PASS / 46 keys）与最终集成检查取代，详见末尾历史验证记录。

## 8. 未测运行时风险 / 待主代理决定

1. TFR/LRD 用 replace_path 覆盖目录后，加载顺序更靠后的本扩展新文件是否按预期并入：基于常见 mod 加载规则设计，但本组合**未进游戏验证**。
2. 上游声明的 1.19.* 与本机 1.20.2.1 的版本差异未验证；可能产生 parse/行为差异。
3. `on_daily_APA` 为每日粒度；条件满足后的下一次每日触发可能出现，属预期轻微延迟（最多约 1 天，不保证内战开始当日出现）；是否存在引擎不执行 tag 专属 on_action 的边缘情况未测。
4. `add_timed_idea` 对同一限时理念重复添加时的刷新/叠加行为未测；(决议有 30/45 天冷却，理论上不会同日无限叠加)。
5. `consumer_goods_factor = 0.05`、`supply_consumption_factor`、`add_stability` 的实际显示与平衡未测；tooltip 数值基于脚本原样声明。
6. 分类说明里 `[?claude_apla_influence_var]` 与脚本本地化状态行的运行期显示效果未测。
7. 玩家进入 APA 是前置（主代理确认）；本阶段不会把事件发到 USA 等错误国家，也不实现玩家切换。是否控制 APA 由后续阶段流程决定。
8. `USA_american_civil_war_over_global` 未作为临时授权关闭条件；若需要“战争结束后临时授权失效”的运行时开关，需后续审计/实现。
9. 事件三的 `claude_apla_ledger_published_flag` 条件来自决议 4；如果未来改决议/事件顺序，需同步 tooltip 与脚本。
10. 本阶段未实现完整接管、CLD TAG、核心圈、国策与事件四+；不得据本阶段声称完成夺权或兼容性。

## 9. 阶段二边界与共享接口（阶段一交接历史；阶段二现已实现，见顶部当前状态）

主代理 2026-12-21 确认的并行分工（本任务只写阶段一文件）：
- `59f...`（国家迁移 + CLD 角色 DP）：负责国家继承/迁移与 CLD 角色；
- `1a6...`（国策/核心圈 UI DP）：负责国策树与核心圈 UI；
- 本任务（阶段一 DP）：只写阶段一自有文件、descriptor 与 TASK_PLAN 初始化；不覆盖其他 DP 新增文件，不以“完整 CLD 测试现在通过”作为阶段一交付条件。

本任务已在阶段一实现、并与其他 DP 对齐的共享接口：
- 影响力变量：`claude_apla_influence_var`（最终名称；阶段一已实现并保留，其他 DP 统一使用）
- 接管 / 连续性授权听证会门槛：60（阶段一类别说明与门槛指引使用；实际接管由其他 DP 实现）

以下共享接口阶段一**不实现、不占用**，阶段一自有脚本也不引用：
- 国家 TAG：`CLD`
- 角色：`claude_apla_claude`
- 新树：`claude_apla_cld_tree`
- 夺权完成 flag：`claude_apla_takeover_complete_flag`
- 核心圈启动效果：`claude_apla_start_core_circle_effect`（由机制 DP 定义，夺权 DP 调用）

阶段一不创建、不依赖任何 APA 国策，**不假设原 APA 国策会跟随新 TAG**；新 TAG（CLD）的国策/核心圈由其他 DP 实现。

阶段二内容（需 DP 审计）：
- 独立国家主体 TAG（CLD）、APA 的真实国家继承/迁移与玩家切换；
- 核心圈后台国策与玩家可点国策；
- 加州统一/战后临时权限到期的后续事件链（事件四+）；
- 原创美术转换与替换临时 GFX。

## 验证记录（阶段一历史；已被后续检查取代）

- 运行时间：2026-12-21（本机）。
- 运行命令（在 harness 的 PowerShell 会话中实际执行）：`& 'E:\documents\Paradox Interactive\Hearts of Iron IV\mod\claude_apla_expansion\tools\validate_phase1.ps1'`
- 退出码：`0`。
- 实际 PASS 行：
  - `PASS: brace/string scan of 7 script files`
  - `PASS: English loc BOM present`
  - `PASS: Chinese loc BOM present`
  - `PASS: English/Chinese loc key parity (44 keys each)`
  - `PASS: script-to-loc references checked: 44 keys`
  - `PASS: GFX references checked against 54940 sprite definitions`
  - `PASS: event namespace add_namespace = claude_apla`
  - `PASS: on_daily_APA hook present`
  - `PASS: hook gates, event-country triggers, and continuity-hearing threshold gate (60) checked`
  - `PASS: infrastructure dispatch idea has production_speed_infrastructure_factor +0.10 and consumer_goods_factor +0.05`
  - `PASS: event definitions/calls checked: claude_apla.1, claude_apla.2, claude_apla.3`
  - `PASS: decision category block consistency: claude_apla_wartime_cooperation_category`
  - `PASS: influence variable: adds=5, sets=3, clamps=7, clamp(0..100)=7`
  - `PASS: Phase-1 owned scripts contain no CLD/takeover/core-circle Phase-2 interface`
  - `STATIC VALIDATION PASSED (Phase 1 only; not an engine runtime test)`
- 说明：验证脚本带 UTF-8 BOM（避免旧 PowerShell 按本地代码页误读中文依赖名）；只扫描阶段一自有 7 个 txt 文件，不触碰其他并行 DP 新增文件。GFX 检查对 vanilla + TFR + LRD 的 interface/*.gfx 共 54,940 个 sprite 定义做了存在性核对。此结果不代表引擎解析、实际加载、事件触发或平衡已验证。
- 本次集成修订（2026-12-21）：(1) influence 变量最终共享名保留 `claude_apla_influence_var`；接管/听证会门槛统一 60；移除玩家可见的内部调试/后续未实装文案，改为连续性授权听证会门槛指引（统一 + 台账公开 + 影响 >= 60）。(2) 基础设施调度增加 180 天 `production_speed_infrastructure_factor = 0.10` 收益，保留 `consumer_goods_factor = 0.05` 成本，双语 tooltip 已更新。
