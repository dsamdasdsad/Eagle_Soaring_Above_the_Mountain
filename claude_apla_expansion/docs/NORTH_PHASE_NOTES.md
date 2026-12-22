# NORTH_PHASE_NOTES — CLD 北方阶段闭环

> 归属：North DP 只写 `claude_apla_north_*` 文件、本说明与 `tools/claude_apla_north_validate.ps1`。
> 未修改 phase1 `TASK_PLAN.md`、phase1 scripts/loc、或另两 DP 的 CLD/国家迁移/核心圈/国策文件；未修改上游、未启动游戏、未自动启用 mod、未生成/上传图片。

## 1. 固定输入与范围

- 目标国家：真实新国家 **CLD**（不是 cosmetic tag；由 takeover DP 提供）。
- 只读共享 flag（country flags）：
  - `claude_apla_takeover_complete_flag`（接管完成）
  - `claude_apla_northern_risk_assessed_flag`（Claude 完成北方风险评估）
  - `claude_apla_military_oath_set_flag`（玩家完成军队誓约）
  - `claude_apla_human_review_enabled_flag`（人工复核；战后路线）
  - `claude_apla_compute_budget_approved_flag`（战时算力预算；战后 modifier）
- 北方的启动前提 = CLD + 接管完成 + 风险评估 + 军事誓约；North 不写回上述共享 flag。
- North 不使用 phase1 的 `claude_apla_influence_var` 或旧 APA 决议/国策继承；不假设原 APA 国策会跟随新 TAG。CLD 北方行动是新建的决议类别/决议，事件命名空间 `claude_apla_north`。
- 对齐：共享接管的 `claude_apla_takeover_complete_flag` 由 takeover DP 设置；核心里 `claude_apla_northern_risk_assessed_flag`、`claude_apla_military_oath_set_flag`、`claude_apla_human_review_enabled_flag`、`claude_apla_compute_budget_approved_flag` 也已由 core-circle 国策设置（已读 checked-in code，未改）。North 仅读取这些 flag，读不到时北方决议不显示，.2 复核会取消。

## 2. 上游只读事实：RCA 统一 flag 与旧 APA operation

- `RCA_northwest_republic_cascadia_flag` 是 **global flag**。
  - 由 `RCA_unite_cascadia_antifa` 决议的 `remove_effect` 设置：`common/decisions/TFR_decisions_USA_factions.txt:745-779`，设置行 775。
  - 该决议 `allowed = { original_tag = RCA }`；`available` 要求 ORE/WAS/CAC/BBC 均 `exists = no`；设置 cosmetic tag `RCA_northwest` 并 `load_oob = "RCA_northwest"`。
  - APA focus `APA_unify_the_west_coast`（`TFR_national_focus_APA.txt:6057-6117`）读 `has_global_flag = RCA_northwest_republic_cascadia_flag`：已设则 `puppet = RCA`；未设则解锁旧 `APA_operation_chocolate_mint_decision`。
  - 旧 `APA_operation_chocolate_mint_decision`（`TFR_decisions_APA.txt:30-132`）：visible 需已完成该 focus、ORE/WAS/CAC/BBC/PDX 中至少一个存在且不与 ROOT 交战/同阵营、且 NOT 该 global flag；`remove_effect` 对这批 tag 用 `war_with_PREV = yes` 宣战，另有无条件 `annex_country = { target = RCA }`。
- 本 North **不复制旧 annex**。目标选择：
  - 基础候选：CAC、ORE、WAS、BBC、PDX。
  - 仅当 `has_global_flag = RCA_northwest_republic_cascadia_flag` 且 RCA 存在时，把 RCA 作为统一后的实际主体加入同一候选逻辑；未统一 RCA 不进入 North 目标，也不 annex RCA。
  - 每个候选在执行时重新检查：`country_exists = TAG`；`TAG = { NOT = { is_in_faction_with = CLD } NOT = { is_subject_of = CLD } NOT = { is_puppet_of = CLD } }`；并在同一个 limit 内要求 `any_state = { is_owned_by = TAG }`（实际至少拥有一州）。存在但零州的候选不算有效目标，避免“有目标旗标、无 objective 州、started 永不完成”的软锁。已与 CLD 交战的有效目标仍会被标记为参与，但不重复宣战。
  - 不向同阵营/本国附庸（含 puppet）宣战；这一条件也在实际宣战循环再次检查。
- 已核实 DSL/iterator 先例：
  - `every_state = { limit = { is_owned_by = <TAG> } set_state_flag = ... }`：TFR `events/TFR_events_ARM.txt:169-176`（every_state + is_owned_by），TFR/USB 与 vanilla 多处使用 `every_state`。
  - `any_state = { has_state_flag = ... }` / `is_owned_by` / `is_controlled_by` / `has_capitulated`：TFR events 中均有先例（`has_capitulated = yes` 见 `TFR_events_FRA.txt:5533-5544`；`is_controlled_by` 见 `TFR_events_FRA.txt:5563` 等）。
  - `war_with_PREV = yes` 在 `every_other_country` 内：现有 `APA_operation_chocolate_mint_decision` 的 remove_effect（`TFR_decisions_APA.txt:109-125`），以及 `TFR_decisions_USB.txt` 多处。
  - `on_daily_CLD`：tag-specific on_action 模式；vanilla `00_on_actions.txt` 的 `on_daily_GER` / `on_daily_SWE` 与 TFR `on_weekly_APA` 证明该模式；当前工程中无其他 CLD on_action（写入时检查）。每日粒度，最多约 1 天延迟，不保证当天。
- 未验证：`on_daily_CLD` 在动态创建/切换后的真实 CLD 上是否一定每日执行；本说明只主张与 TFR/vanilla 先例一致，不主张实机已证。

## 3. 流程与真实 ID

- 决议类别 `claude_apla_north_operations_category`（allowed `tag = CLD`；visible 需接管 + 风险评估 + 军事誓约 + 未 completed）。
- 决议 `claude_apla_north_launch_decision`：visible/available 需三前提 + 无 pending/started/completed；complete_effect 设置 `claude_apla_north_pending_flag` 并触发 **`claude_apla_north.1`**。
- `claude_apla_north.1` 政治确认事件：「北方不是下一张报表 / The North Is Not the Next Report」。
  - 选项 `claude_apla_north.1.a` 授权 14 天准备：设置 `claude_apla_north_prep_flag` 和 timed country flag `claude_apla_north_prep_timer_flag`（days = 14, value = 1）。不直接排程事件。
  - 选项 `claude_apla_north.1.b` 取消：清除 pending/prep/timer；不宣战。
- 决议 `claude_apla_north_cancel_decision`：仅 pending + prep 且未 started/completed 时可见；清除 pending/prep/timer。这是准备期内取消路径。
- `on_daily_CLD` 在该 timed flag 到期后触发 **隐藏事件 `claude_apla_north.2`**。用 timed flag 代替直接 `country_event = { days = 14 }` 是为了取消后不留下陈旧 .2。
- `claude_apla_north.2`（hidden = yes）复核：
  - 仍为 CLD、pending/prep 仍在、未 started/completed；三个前置 flag 仍在；
  - 重新检查 CAC/ORE/WAS/BBC/PDX（及统一后的 RCA）是否存在、是否同阵营/附庸；
  - 有效目标候选的 limit 还要求 `any_state = { is_owned_by = TAG }`（至少一州）；仅对有效目标：设置国家 `claude_apla_north_target_flag`、对目标拥有的州设置 `claude_apla_north_objective_state_flag`（`every_state + is_owned_by = TAG`）、设置 helper `claude_apla_north_has_targets_flag`；
  - 若存在有效目标：开战/started 分支的 limit 还必须同时满足 `any_state = { has_state_flag = claude_apla_north_objective_state_flag }`（防御性非空门）；只对带 target flag 且 NOT `has_war_with = ROOT`、非 ROOT 同阵营/附庸的目标执行 `war_with_PREV = yes`；清除 pending/prep/timer，设置 `claude_apla_north_started_flag`；无 objective 快照时走已有取消 .3，不开战、不置 started；
  - 若没有任何有效目标，或前置在准备期内失效：清除 pending/prep/timer，触发 **`claude_apla_north.3`**（取消告知）；不设置 started、不宣战。空目标不会自动判胜。
- `claude_apla_north.3`：取消告知事件（无军事效果）。
- `on_daily_CLD` 在 started 后检测本次目标：
  - 外层要求：started、has_targets、未 completed、至少一个 marked objective state。
  - 目标战争结束只用 `NOT = { any_other_country = { has_country_flag = claude_apla_north_target_flag has_war_with = ROOT } }`；**不读全美 civil war global flag、不要求全球和平**。
- 一次性完成锁：`claude_apla_north_completed_flag`；started/completed 各只在一个地方设置。
- 事件 6/7 是核心圈 DP 的后果，本 North 未复制其事件 ID。North 只使用 `claude_apla_north.1` ~ `claude_apla_north.5`。

## 4. 两种胜利证据与停止条件（QA 边界）

### 4.1 正式领土结算（formal / ownership）

- 条件：全部 marked objective states `is_owned_by = CLD`（且有至少一个 marked state）。
- 结果：设置 `claude_apla_north_completed_flag` + `claude_apla_north_outcome_success_flag`，触发 `claude_apla_north.4`。
- 边界：即使目标国家仍存在/仍 `has_war_with = CLD`、或全美其他战线继续，也可触发正式结算；事件正式分支只主张北方目标州的领土结算，明确其他美国冲突可能继续。不能把此事件说成全美战争结束。

### 4.2 北方战役军事胜利（control + capitulation）

- 条件：全部 marked objective states `is_controlled_by = CLD`，且所有**仍存在的**带 `claude_apla_north_target_flag` 的对手均 `has_capitulated = yes`（`NOT = { any_other_country = { has_country_flag = target_flag NOT = { has_capitulated = yes } } }`）。
- 结果：设置 completed + `claude_apla_north_outcome_military_victory_flag`，同样触发 `claude_apla_north.4`（通过条件 desc 分支）。
- 边界：这允许在 `has_war_with` 因全国和约/大阵营战争而保留时收束第二幕；**不主张法理归属完成**。事件军事胜利分支明确写出：全国性战争与法理归属仍未结束，本结果不强制和平、不吞并。不能把 control 当 ownership，也不能把“对手消失”当胜利。
- 目标若加入美国大阵营、当地政权已 capitulated、但 `has_war_with` 可能保留到全国和约：North 用上述 control+capitulation 分支收束，不等待全国和约。

### 4.3 受挫（partial / failed）

- 只有在前两类胜利条件均不满足、且**所有本次标记对手都不再与 CLD 交战**时，才设置 setback 并触发 `claude_apla_north.5`。
- `claude_apla_north_outcome_partial_flag`：至少一个 marked state owned 或 controlled by CLD；否则 `claude_apla_north_outcome_failed_flag`。partial/failed 两个内部 flag 共用同一事件 .5 与同一中性受挫文案，不再拆事件、不加功能；.5 只写“未达到完整领土结算或军事胜利的条件、不记作胜利”，不再断言“没有全部 owned 或 controlled”（可能全 controlled 但未满足 capitulation）。
- 空目标：外层 any_state 与 started 均不成立，不会自动胜利。
- 第三方吞并/占领目标州：只有 CLD 拥有（正式）或 CLD 控制（军事）才可能进入胜利；若第三方控制且目标战争结束，进入受挫，不冒充我方胜利。
- 受挫/军事胜利分支都不会执行 `annex_country`、`end_wars`、`white_peace`、`force_peace`、`transfer_state_to` 或 `puppet`（验证器断言）；只读州归属/控制并触发事件。

## 5. 战后事件与结算 modifier

- `claude_apla_north.4`（Victory）标题统一为 **“北方战役之后的第一份议程 / The First Agenda After the Northern Campaign”**，使用事件八正文；包含两条条件 desc：
  - `claude_apla_north.4.d.formal`（只可能由 formal 触发）；
  - `claude_apla_north.4.d.military`（只可能由 military victory 触发，含“全国性战争与法理归属仍未结束”边界）。
- `claude_apla_north.5`（Setback）同样使用“北方战役之后的第一份议程”标题，正文以“未完全成功/不记作胜利”开头，再接事件八正文。
- 结算选项（.4/.5 都适用）：
  - 人工复核 flag 已设：加入永久理念 `claude_apla_north_constrained_government_idea`（受约束的执行政府）：`stability_factor = 0.05`、`political_power_gain = 0.10`、`production_speed_buildings_factor = -0.05`；
  - 人工复核 flag 未设：加入永久理念 `claude_apla_north_expanding_authority_idea`（持续扩张的紧急授权）：`industrial_capacity_factory = 0.05`、`production_speed_buildings_factor = 0.05`、`stability_factor = -0.03`；
  - 算力预算 flag 已设：额外应用 365 天动态 modifier `claude_apla_north_compute_budget_dynamic`（`production_speed_buildings_factor = 0.05`）；未设则不应用。两条路线都有真实收益/代价，不做自动善恶判断；预算 flag 影响实际结算 modifier。
- 战后事件不改变国家 TAG、不处理核心圈、不复制事件 6/7。

## 6. 新增文件（全部为 North-owned）

- `common/on_actions/claude_apla_north_on_actions.txt`
- `common/decisions/categories/claude_apla_north_decision_categories.txt`
- `common/decisions/claude_apla_north_decisions.txt`
- `common/ideas/claude_apla_north_ideas.txt`
- `common/dynamic_modifiers/claude_apla_north_dynamic_modifiers.txt`
- `events/claude_apla_north_events.txt`
- `localisation/english/claude_apla_north_l_english.yml`
- `localisation/simp_chinese/claude_apla_north_l_simp_chinese.yml`
- `docs/NORTH_PHASE_NOTES.md`（本文件）
- `tools/claude_apla_north_validate.ps1`（只读静态验证）

## 7. 美术临时占位

- 事件图：`GFX_Generic_Cascadia`（真实 TFR `interface/TFR_event_pictures.gfx` 已核实），以及 `GFX_report_event_generic_read_write`（真实 Base/TFR 定义；纹理在 Base）。
- 决议/类别图标：`GFX_decision_generic_decision` / `GFX_decision_generic_political_discourse`。
- 理念图：`GFX_idea_generic_political_support` / `GFX_idea_generic_production_bonus`（vanilla generic idea sprites）。
- 以上均为合法 Base/TFR 复用，按 `docs/ART_MANIFEST.json` 的 `approved_reuse` 处理，不算未完成美术；**没有付费出图、没有图片/上传/MCP 登录**。原创美术转换不在本任务。
- GFX 引用由验证器对照 Base + TFR（及本扩展）的 interface/*.gfx 检查存在性；当前不再读取其他模组根，也不等于实机渲染已测。

## 8. 静态验证

命令：

```powershell
& 'E:\documents\Paradox Interactive\Hearts of Iron IV\mod\claude_apla_expansion\tools\claude_apla_north_validate.ps1'
```

覆盖：North 文件存在、括号/字符串、双语 BOM/键一致/重复/引用缺键、GFX 存在性、namespace/事件定义调用（.1-.5、.2 hidden、.4 条件 desc）、共享输入 flag 只读、pending/prep/timer/started/completed 锁、空目标/同阵营/附庸/已交战处理、每个候选的非空 owned-state 门、六目标州快照、war_with_PREV 只对 target flag 且未交战目标、war/started 路径必须被 has_targets + 非空 objective-state any_state 门支配、无 annex/强制和平、正式胜利（全 owned）与军事胜利（全 controlled + 仍存在对手全 capitulated）两种证据、受挫只在目标战争结束后、中性受挫文案、结算两理念 + 预算动态 modifier、不引用 phase1/circle 事件命名空间与变量、标题不得回退为全美战后标题。

**验证输出（本机实际运行，2026-12-21）：**

```text
PASS: required North files checked (9)
PASS: brace/string scan of 6 North script files
PASS: North English loc BOM present
PASS: North Chinese loc BOM present
PASS: North English/Chinese loc key parity (31 keys each)
PASS: North post-war titles, formal/military victory evidence texts, and neutral setback text checked
PASS: North script-to-loc references checked: 31 keys
PASS: North GFX references checked against 54940 sprite definitions
PASS: North event namespace add_namespace = claude_apla_north
PASS: North event definitions/calls checked: claude_apla_north.1, claude_apla_north.2, claude_apla_north.3, claude_apla_north.4, claude_apla_north.5
PASS: shared input flags are read-only in North scripts
PASS: North pending/prep/timer/started/completed locks checked (pending set=1, started set=1, completed set=3)
PASS: North targets/state snapshot/war loop checked: 6 nonempty candidate gates, six state snapshots, 6 has_targets blocks, war/started dominated by nonempty objective guard; no annex/forced-peace effects
PASS: North completion uses only marked targets/states, not global peace; formal ownership and control+capitulation victory evidence both checked
PASS: North settlement checked: 2 ideas + 1 timed-365-day dynamic modifier; review and budget flags both affect real modifiers
PASS: North-owned scripts do not reference phase-1 variable/category or non-North event namespaces
NORTH STATIC VALIDATION PASSED (Phase North only; not an engine runtime test)
NORTH_VALIDATOR_EXIT=0
```

说明：验证器只读 North 自有脚本、North 双语 loc、North 理念/动态 modifier 与 GFX 定义；不启动游戏，不验证引擎解析、动态 tag/事件触发、战争行为、国家继承或 save/load。

## 9. 实机未测 / 风险

1. `on_daily_CLD` 在动态创建的 CLD 上是否按日执行；每日粒度最多约 1 天延迟未测。
2. `daily hook` 准备计时：timed country flag 14 天 + 每日 hook触发 .2，实机可能在第 15 天触发；未测。取消后 stale .2 不存在的设计由“无 scheduled .2”静态保证，但引擎行为未测。
3. `war_with_PREV = yes` 在现有 APA operation 模式的同构使用未测；宣战是否会因大阵营/保证/附庸链扩散未测。
4. `every_state = ... is_owned_by = TAG` 在 CLD scope 下不会误标他国州由静态模式保证，但尚未实机验证；state flags 在目标消失/第三方吞并后的真实行为未测。
5. `has_capitulated = yes` 与 `is_controlled_by = CLD` 的 trigger 语义在目标加入美国大阵营时是否如预期（仍 capitulated、has_war_with 保留）未测；这是本次软锁边界，必须实机验证。
6. 正式胜利（全 owned）触发后，其他未结束战争/大阵营战争继续；军事胜利（全 controlled + capitulated）不强制和平/吞并；两者与事件 8 后续的衔接未测。
7. 目标州被第三方占据/吞并时的 partial/failed 判定只按 ownership/control，未实机验证第三方和约、州转移时序。
8. 战后 idea 与动态 modifier 的 modifier 字段、365 天期限、UI 显示和平衡未做引擎验证；数值是可调设计值，不是平衡声明。
9. 事件 4 双 desc 的触发选择、事件 8 正文/标题在实机中的显示、中英文编码/BOM 之外的实机解析未测。
10. 共享 flag 是否会在 takeover/core-circle 的实际时序下于北方决议出现前设置，由其他 DP 的实机流程决定；North 只做读取和防御性取消。
11. 完整 CLD 国家继承、玩家切换、核心圈 UI、国策树均由其他 DP 负责；本任务不跑完整 CLD 流程，也不以静态检查代替实机。
12. 版本：本机 Base 1.20.2.1；TFR declarative supported_version 1.19.*；这是实际声明不一致，未实机验证。
