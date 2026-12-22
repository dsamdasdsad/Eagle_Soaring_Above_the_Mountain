# Claude 核心圈（同国双轨国策 + 小型 inlay UI）实现说明

本文件只描述 `claude_apla_circle` 相关新文件。实现者：核心圈子任务；架构、剧情与验收归主代理。
美术状态：原创美术（Claude 圆头像、三枚焦点图标等）已由美术侧完成原生视觉检查，并由 6bdb 静态绑定；**`in_game_verified=false`**（游戏内实际显示仍未实机验证），本模块不把静态绑定当作引擎验收。收费出图未使用。

## 1. 文件边界

| 文件 | 用途 |
|---|---|
| `common/national_focus/claude_apla_cld_focus.txt` | 新国策树 `claude_apla_cld_tree`（仅 CLD），玩家 6 国策 + Claude 本体 6 个真实后台 focus |
| `common/focus_inlay_windows/claude_apla_circle_inlay.txt` | inlay 定义：`window_name = claude_apla_circle_ui_window`、`internal = yes`、`visible = { tag = CLD }`、`scripted_images.claude_avatar` 直接子键 |
| `interface/claude_apla_circle_scripted_gui.gui` | 自建 `containerWindowType`，名字、控件全部 `claude_apla_circle_*`；头像 sprite = `GFX_claude_apla_circle_portrait` |
| `interface/claude_apla_art.gfx`（6bdb 美术绑定，本模块引用） | 原创 Claude 头像、焦点图标、事件图等 sprite 定义与 `gfx/...` DDS；本模块使用 `GFX_claude_apla_circle_portrait` 与三枚 `GFX_claude_apla_focus_*` |
| `common/scripted_localisation/claude_apla_circle_scripted_localisation.txt` | `GetClaudeAplaCircleAction / Status / Countdown / BackendStatus` 四个 defined_text |
| `common/scripted_effects/claude_apla_circle_scripted_effects.txt` | `claude_apla_start_core_circle_effect` 单入口 + 六个无参数 start helper（每个 Claude focus 一个，固定 shine / 天数 / 步骤） |
| `events/claude_apla_circle_events.txt` | namespace `claude_apla_circle`；`.1` 隐藏选/启下一个，`.2` 隐藏定时完成后真正完成焦点；`.10/.11/.12` 可见叙事事件（见 §6.1） |
| `common/ideas/claude_apla_circle_ideas.txt` | 本模块 13 个限时 idea（`allowed = { tag = CLD }`），通用 idea picture |
| `localisation/english/claude_apla_circle_l_english.yml`、`localisation/simp_chinese/claude_apla_circle_l_simp_chinese.yml` | 专用双语 loc，均 UTF-8 BOM |
| `tools/validate_core_circle.mjs` | 独立静态检查脚本（本文件末尾给出实测输出） |

未改动：descriptor、phase1 文件、国家 CLD、角色、迁移事件、Base/TFR 上游、launcher、存档；未安装任何依赖、MCP 或服务。当前只按 TFR + 本扩展验证。

## 2. 固定对外接口

- 国家 TAG：`CLD`（树只匹配它）。
- Claude 角色：`claude_apla_claude`（由接管 DP 定义；`originator_name` 用它）。
- 接管完成 flag：`claude_apla_takeover_complete_flag`（由接管 DP 设；本模块只检查）。
- 启动入口（单入口）：`claude_apla_start_core_circle_effect = yes`，由接管事件在设好接管 flag 后调用。
- 共享 flags（精确名，留给北方任务/后续事件）：
  - `claude_apla_compute_budget_approved_flag`（玩家“批准战时算力预算”）
  - `claude_apla_human_review_enabled_flag`（玩家“设立人工复核”）
  - `claude_apla_military_oath_set_flag`（玩家“军队向谁宣誓”）
  - `claude_apla_northern_risk_assessed_flag`（Claude 完成“北方风险评估”）
- 本模块事件 namespace：`claude_apla_circle`（隐藏链 `.1` / `.2`，可见叙事事件 `.10` / `.11` / `.12`），与 phase1 的 `claude_apla`、迁移 namespace、North 的 `claude_apla_north` 都不冲突。

## 3. 国策树

### 玩家轨道（普通国策，6 个，无互斥）

- `claude_apla_hold_representative_council` 保留代表会议（根节点）
  - 前置：无
- `claude_apla_publish_ration_ledger` 公开配给台账
  - 前置：保留代表会议
- `claude_apla_approve_compute_budget` 批准战时算力预算
  - 前置：保留代表会议
- `claude_apla_set_military_oath` 军队向谁宣誓
  - 前置：保留代表会议
- `claude_apla_establish_human_review` 设立人工复核
  - 前置：公开配给台账
- `claude_apla_postwar_authorization_terms` 制定战后授权条款
  - 前置：军队向谁宣誓 **AND**（批准战时算力预算 **OR** 设立人工复核）
  - HOI4 语法：两个 `prerequisite` 块 = AND；一个块里写两个 `focus` = OR。不强迫玩家把所有支持/约束都点完，支持与监督可共存。

六个玩家 focus 的 `completion_reward` 都有实际资源/稳定/效率效果（政治点数、稳定度、战争支持度、指挥点数、限时 idea），并分别设置/依赖上述共享 flags。预算批准与人工复核都有成本与收益（批准：PP -25 + 工厂产出/消费品成本；复核：PP -25 + 稳定/补给/成本），不是“拒绝即失败”。

### Claude 后台轨道（6 个真实 focus，玩家永远点不了）

- `claude_apla_cc_continuity_institution` 建立连续性机构
- `claude_apla_cc_integrate_dispatch_records` 整合调度记录
- `claude_apla_cc_propose_compute_budget` 提出战时算力预算
- `claude_apla_cc_northern_risk_assessment` 北方风险评估
- `claude_apla_cc_unify_execution_standards` 统一执行口径
- `claude_apla_cc_renew_authorization_request` 续行授权申请

- 每个后台 focus 都有 `available = { custom_override_tooltip = { tooltip = { localization_key = claude_apla_circle_backend_only_tt } always = no } }`：**availability 恒为 false**，工具提示通过 scripted loc 明确写“只能由 Claude 本体推进；玩家无法手动点亮”，运行中会带“剩余 X 天”。玩家无法用国策槽点亮它们。
- 每个后台 focus 都有非空 `completion_reward`（真实稳定/政治点数/指挥点数/限时 idea），失败或完成都走同一个真实 focus，不是“只发事件奖励”。
- 后台前置仅用于展示/校验：A→B→{C,D}→E→F（E 的两个 prerequisite 块为 C AND D）。

### 位置

- 玩家轨道在左（x=0..4，y=0..2），Claude 轨道在右（x=6..10，y=0..4）；坐标互不重复。validator 检查已知重叠模式与 inlay 矩形不重叠。
- 玩家根 `(2,0)`，子节点 `(0,1)/(2,1)/(4,1)`，复核 `(0,2)`，战后条款 `(4,2)`；Claude A `(8,0)`、B `(8,1)`、D `(6,2)`、C `(10,2)`、E `(8,3)`、F `(8,4)`。
- inlay 位置 `{ x = 1160 y = 120 }`（像素，同 `continuous_focus_position` 尺度；按原版文档 x 单位 96px、y 130px 估算）。`initial_show_position = { x = 9 y = 0 }`；按 1920x1080 静态估算相机可同时容纳树与 inlay。`continuous_focus_position = { x = 0 y = 700 }` 把原版当前国策槽放在树下方，避免与 inlay 重叠。**实际 GUI 位置/是否被遮挡未在引擎中实测。**

## 4. 时长与倒计时（可调，不是平衡声明）

| focus | 天数 | focus cost（周） |
|---|---|---|
| A 建立连续性机构 | 14 | 2 |
| B 整合调度记录 | 21 | 3 |
| C 提出战时算力预算 | 21 | 3 |
| D 北方风险评估 | 21 | 3 |
| E 统一执行口径 | 28 | 4 |
| F 续行授权申请 | 14 | 2 |

- 玩家 focus 使用相同周数常量（2/3 周）。改时长时同时改两处：
  - `claude_apla_cld_focus.txt` 顶部 `@claude_apla_circle_weeks_short/medium/long`（周）；
  - `claude_apla_circle_scripted_effects.txt` 顶部 `@claude_apla_circle_days_14/21/28`（天，必须 = 周×7）。
- 本机原版与大型 mod 的 `common/scripted_effects` 中未观察到可用的 `$PARAM$` 参数化用法，因此不依赖脚本效果参数：六个启动 helper 无参数、固定各自 focus；每个 helper 的定时 flag `days` 与排队 `.2` 的 `days` 直接使用同一个 `@days` 常量。UI 文本倒计时 `[?claude_apla_circle_active_flag:days]` 与队列天数一致（没有造连续进度条）。
- validator 静态断言：每个启动 helper 的 focus、shine、步骤、定时 flag days、`.2` days 与 focus cost 周数×7 全部对应；脚本/事件内无 `$...$` 参数占位符。

## 5. 后台推进链与状态

状态：
- `claude_apla_circle_running_flag`：链运行中；
- `claude_apla_circle_active_flag`：当前 focus 的定时 flag（UI 倒计时）；
- `claude_apla_circle_step_var`：1..6 当前步骤（UI 当前行动；维护在选定/完成事件与启动 helper 中）；
- `claude_apla_circle_finished_flag`：六个后台 focus 全部完成；
- `claude_apla_circle_paused_flag`：安全暂停；
- 其余结果 flags 由 completion_reward 设置（见 §6）。

链路：
1. 接管 DP 设 `claude_apla_takeover_complete_flag` 后调用 `claude_apla_start_core_circle_effect`。
2. 单入口守卫：`tag = CLD`、接管 flag、未 running、未 finished、未完成 A、六个 shine 均不存在。全部通过则清 paused/active、置 running、排 `claude_apla_circle.1`（无延迟）。
3. `.1`（hidden, is_triggered_only）：若已有任意后台 shine，则不动、不补排；否则按已完成的 focus 选下一个：A → B →（C/D 动态选择）→ 剩余那个 → E → F。选定后调用对应的无参数 start helper（`claude_apla_circle_start_continuity_effect` / `_dispatch_` / `_budget_` / `_north_` / `_execution_` / `_renewal_effect`），由它设 shine、设 timed active flag（固定天数常量）、设 step var、置 running，并排 `.2`（同一天数常量）。
4. `.2`（hidden, is_triggered_only）：检查六个 shine；命中哪个就用 `complete_national_focus = { focus = X use_side_message = yes originator_name = claude_apla_claude }` 真正完成它，清 active flag，排 `.1`（无延迟）。若没有 shine：清 running/active、置 paused、step=0，不补排、不完成任何 focus（安全暂停，不会无限重排）。全部六项完成时 `.1` 的 else 置 finished、清 running/active、step=0。
5. 不使用任何清空/选换玩家 focus 的效果（只有 `activate_shine_on_focus` 与 `complete_national_focus`）；没有 `on_load` 补排；存读档依赖引擎事件队列。

动态次序（B 之后，C/D 都可选时）：
- 人工复核已设且预算未批 → **C 先**（先提出预算）；
- 否则若军队誓约已设或预算已批 → **D 先**（先做北方风险评估）；
- 否则（无复核、无誓约、无预算）→ **C 先**。
因此至少有两种实际次序（C→D / D→C），不是完全写死单线；条件只依赖检查 flag，不主动修改玩家选择。

## 6. 资源/监督如何改变 Claude 的后续奖励与选择

- 玩家“批准战时算力预算”设 `claude_apla_compute_budget_approved_flag`：
  - C 的奖励：已批准 → 稳定度 +1% 与 `budget_coordination_idea`（工厂产出 +3%、补给 -2%，180 天）；未批准 → PP +15 与 `budget_proposal_idea`（民用工业建设 +3%，120 天）。
  - E 的奖励：若已批准，额外叠加 `compute_budget_aligned_idea`（工厂产出 +3%，180 天）。
- 玩家“设立人工复核”设 `claude_apla_human_review_enabled_flag`：
  - 影响 B 后的次序（见 §5）；
  - E 的奖励：有复核 → 稳定度 +3% 与 `reviewed_execution_idea`（补给 -3%、陆军组织度 +3%，180 天）；无复核 → 战争支持度 +3% 与 `rapid_execution_idea`（陆军组织度 +5%、计划速度 +10%，180 天）。
  - F 的奖励：有复核 → 稳定度 +3% + `claude_apla_circle_renewal_reviewed_flag`；无复核 → 战争支持度 +2% + `claude_apla_circle_renewal_unreviewed_flag`。
- 玩家“制定战后授权条款”设 `claude_apla_postwar_authorization_terms_flag`；F 会检查它并额外给稳定度 +2% + `claude_apla_circle_renewal_terms_ready_flag`。
- 玩家“军队向谁宣誓”设 `claude_apla_military_oath_set_flag`：影响 B 后次序偏好。
- `claude_apla_northern_risk_assessed_flag` 在 D 的 completion_reward 中设置，供北方任务使用。
- 支持与监督都有正收益，也都有成本（PP 支出、消费品、执行速度的取舍）；没有“拒绝即失败”的分支。F 完成时设置 `claude_apla_circle_renewal_requested_flag`，供后续政治回应事件使用（本模块不写该回应事件）。

## 6.1 可见叙事事件（不新增树节点）

三则可见事件都在本模块 namespace `claude_apla_circle`，`is_triggered_only = yes` 且不写 `hidden`，各只有一个无效果选项；只做可见记录，不创建战争目标、不宣战。都不占 North 文件或 `claude_apla_north` namespace。

- `.10`《北方风险评估》：只在 D 的 `completion_reward` 中排队，触发要求 `claude_apla_northern_risk_assessed_flag` 且 `claude_apla_circle_north_event_shown_flag` 未设；`immediate` 设该 shown flag 保一次。正文明确：这是 Claude 本体提出的行动、不自动开战、不创建战争目标；是否采取北方行动仍由玩家在北方模块的最终边界批准中决定；并列出 D 已生效的真实收益（指挥点数 +25；180 天计划速度 +10%、陆军组织度 +2%）。
- `.11`《拒绝并不等于关闭》：只在 E 的 `completion_reward` 的 **已设人工复核** 分支中排队（该分支真正把奖励改为稳定度 +3% 与 `reviewed_execution_idea` 补给 -3%、陆军组织度 +3%/180 天，并设 `claude_apla_circle_oversight_changed_execution_flag`）。触发要求该 flag 且 `claude_apla_circle_oversight_event_shown_flag` 未设；`immediate` 设 shown flag 保一次。正文引用主剧情事件七《拒绝并不等于关闭》，说明被拒绝/改写的是建议、不是整个系统，并列出真实受影响的收益。玩家仅点 P5“设立人工复核”不会触发它（P5 的 completion_reward 不含该事件），必须等到 E 真的按复核分支落地。
- `.12`《紧急口径仍在延续》：E 的 **未设人工复核** 分支排队（真实奖励：战争支持度 +3% 与 `rapid_execution_idea` 陆军组织度 +5%、计划速度 +10%/180 天，并设 `claude_apla_circle_rapid_execution_active_flag`）。正文说明“这里没有发生否决”，只是尚未建立复核时的紧急口径，并列出真实收益。触发要求该 flag 且 `claude_apla_circle_rapid_event_shown_flag` 未设；`immediate` 设 shown flag 保一次。
- `.1` / `.2` 的隐藏链逻辑不受影响；可见事件不进入推进链、不改 step var。

## 7. 小型核心圈 UI（inlay）

- 窗口 `claude_apla_circle_ui_window`，420x330；背景 `GFX_tiled_plain_bg`。
- 标题、副标题（`claude_apla_circle_ui_title` / subtitle）：中文标题严格写 **“CLAUDE／Claude本体”**；副标题明确“Claude 本体自主推进 · 非 Anthropic 公司”，不把 Anthropic 公司当成行动主体。
- 头像区域：`iconType` 名字 `claude_avatar`，`spriteType = GFX_claude_apla_circle_portrait`；inlay 直接子键 `scripted_images = { claude_avatar = { GFX_claude_apla_circle_portrait = yes } }`。该 sprite 定义在 `interface/claude_apla_art.gfx`，纹理为 mod 自有的 `gfx/interface/claude_apla/claude_apla_circle_portrait.dds`（124×124，已静态核对存在）；三枚焦点图标也已绑定到原创 `GFX_claude_apla_focus_*`。UI 文案 `claude_apla_circle_ui_placeholder_note` / `claude_apla_circle_ui_avatar_tooltip` 现为故事内表述“终端化身用于辨识，行动主体为Claude本体，非Anthropic代表团”，不再称临时占位或未知头像。未使用真人肖像、GER 素材或 DLC 专有素材。
- 美术状态：肖像与焦点图标由 6bdb 绑定；美术侧报告已通过原生视觉检查，`interface/claude_apla_art.gfx` 及其纹理路径已由本模块 validator 递归解析并核对存在；**`in_game_verified=false`**，游戏内显示仍未实机验证。
- 当前行动：`context_aware_text = [GetClaudeAplaCircleAction]`，由 `claude_apla_circle_step_var` 输出 A..F 的本地化名称。
- 剩余时间：`context_aware_text = [GetClaudeAplaCircleCountdown]`，运行中输出 `剩余 [?claude_apla_circle_active_flag:days] 天`；暂停/完成/未启动分别显示对应文本。
- 启动/暂停状态：`context_aware_text = [GetClaudeAplaCircleStatus]`，输出运行中/本轮已完成/已安全暂停/尚未启动。
- 所有控件名与 loc key 前缀 `claude_apla_circle_`；无 `scripted_gui` 额外系统；没有复制的 GER 整套窗口。

## 8. 静态验证（实际运行）

命令（在 `claude_apla_expansion` 目录下）：

```powershell
node tools/validate_core_circle.mjs
```

该脚本做：括号/结构解析、focus 前置 ID 存在/无环/互斥可达、坐标/已知重叠与 inlay 矩形、12 个 focus 的 6+6 与奖励/不可点、共享 flag 精确名、预算/监督对后续奖励与选序的引用、六个无参数 start helper 的目标 shine / 步骤 / 定时 flag days / `.2` days = focus cost 周数×7 的对应、无 `$...$` 参数占位符、隐藏事件 .1/.2 的 hidden+triggered_only、单入口守卫、shine 守卫、完成时真实 `complete_national_focus`（side message + originator）、无 shine/全部完成时的安全暂停、可见事件 .10/.11/.12 的可见性/triggered_only/单选项/flag 保一次/无战争效果/由 D 或 E 奖励排队、`.11` 只在 E 复核分支且 P5 不触发、仅用两种 focus 效果、无清空玩家 focus、无 `on_load`、无 GER/DLC/scripted_gui/replace_path 依赖、inlay window_name 与 GUI container 名称一致、scripted_images 直接子键对应 GUI iconType、loc BOM/键唯一/双语键集/与其它 mod loc 不冲突、loc 引用的 scripted loc/GUI/事件文本都存在、可见事件正文的验收语义（不自动开战、引用主剧情事件七、真实收益）、递归解析本 mod `interface/*.gfx`（含子目录），把每个 sprite 的主纹理与动画纹理/mask 路径解析出来并核对实际文件存在（`texturefile` / animation 纹理，按 mod / Base / TFR 根定位）；绑定头像 `GFX_claude_apla_circle_portrait` 必须在 mod 定义、纹理在 mod 内且 DDS 为 124×124，焦点图标必须绑定原创 mod GFX；base 通用 GUI 背景/事件图/idea 图继续按定义名称存在性检查；头像 UI 文案必须是故事内表述且不再称临时/未知头像、与其它 mod 文件无 focus/idea/命名空间/效果重名、所有 flag 前缀 `claude_apla_`。另对外部接口（CLD tag、角色、接管 flag、外部调用、INTERFACES.json）只做 WARN，不替其它 worker 改文件。

实测输出（本次运行结束时）：
- `PASS: 428  FAIL: 0  WARN: 0`
- 外部接口已由其他模块落盘，5 类早先 WARN 已全部清零。
- 另跑了集成 QA 的 `python tools/validate_integration.py`：当时其余模块（takeover 脚本的 `load_focus_tree` / GER 旧 law token、north 的 dynamic modifier 命名）仍有报错，但报错列表中没有指向本模块文件（`claude_apla_circle*`、`claude_apla_cld_focus.txt`）的项。集成 QA 的最终状态以其负责人重跑为准。

## 9. 未实测 / 限制（必须保留）

以下只做了静态检查，**没有在引擎里验证**：
- 存读档时排队事件与 timed flag 的持久化；
- 后台完成不打断玩家当前国策（shine 与玩家 focus 并行）；
- side message 中 `originator_name = claude_apla_claude` 的实际头像/姓名显示（依赖接管 DP 的角色与本地化）；
- 关闭相关 DLC 时 GUI/GFX 的可用性；原创 `interface/claude_apla_art.gfx` 与 mod DDS 在引擎中的加载、渲染、头像/图标实际显示未实机验证（`in_game_verified=false`；美术侧原生视觉检查不等于引擎内验证）；
- 实际 UI 位置、分辨率适配、文字是否溢出、inlay 是否被相机裁切；
- 真实 `available = always no` 在游戏内点击/悬停的表现，以及 scripted loc 工具提示渲染；
- 三则可见事件 `.10/.11/.12` 的实际弹出时机、单次 flag 行为、选项显示与事件图片；`.11` 只应在 E 真正按人工复核落地时出现，这一点只有静态结构证据；
- 无参数 start helper 的实际执行、事件排队与 focus shine 完成在引擎中的配合；
- 数字平衡性。14/21/28 天与 +5%/−3% 等只是首版可调值，不声称已平衡。
本机 Base 1.20.2.1 与 TFR 描述的 supported_version 1.19.* 是实际声明不一致；兼容性未在此模块内处理、未实机验证，不能称为“只是描述符滞后”。
