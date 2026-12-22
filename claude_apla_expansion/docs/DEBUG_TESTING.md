# DEBUG 测试夹具（仅 TFR / 仅新测试档）

本模块（`claude_apla_debug_*`）只用于 **The Fire Rises（TFR）本体 + 本扩展** 的测试档，不依赖 LRD / 潜龙。它不修改既有 runtime、tools、README、registry、manifest；只新增本模块自己的文件。没有自动测试：所有事件都是 `is_triggered_only`，只有点击 `claude_apla_debug_category` 里的按钮并在确认事件里点“确认”之后才会改变世界。新增的每日回调也只在确认后设置的 debug continuation 旗标存在时才动作。

> **静态校验不等于引擎验证。本文件末尾列出尚未实机验证的项。测试档之外不要点这些按钮。**

## 1. 入口与按钮

- 决议类别：`claude_apla_debug_category`。`allowed` 用 `original_tag` 列出 **USA / APA / CLD**，`visible` 只有 `is_ai = no`。没有 USA 内战、APA、控制台或预置 debug 旗标的前置；2020 美国新开局即可见、可点。
- 三个按钮都 `cost = 0`、`ai_will_do = { base = 0 }`，AI 永不使用。
- 每个按钮先弹确认事件；**取消只清 pending 旗标，不改任何国家/地图/旗标/变量/事件**。
- 重复点击由 `claude_apla_debug_pending_flag`、完成/失败旗标和 TFR 自己的 `fire_only_once` 挡住。

| 按钮 | 决议 | 作用 |
|---|---|---|
| A | `claude_apla_debug_start_phase1_decision` | 一键进入 APA 第一阶段合作测试：真实 TFR 崩溃链（现在 `usa.5`，约 4 天后它自己排的 `usa.6`）→ 切 APA → debug 回调接真实战争开始旗标与真实开场事件 `claude_apla.1` |
| B | `claude_apla_debug_prepare_takeover_decision` | 一键准备“加州统一→听证→接管→核心圈”测试：真实 TFR 崩溃链（如需）→ 加州各州移交 → 真实 `apla.22` → 受控前置 → 停在真实听证前 |
| North | `claude_apla_debug_prepare_north_decision` | 仅 CLD：只补 North 的两个前置旗标；不启动 North、不宣战、不完成国策 |

用途：从 **2020 美国新开局** 使用 A；A 成功后再用 B 测听证/接管/核心圈；CLD 建立后可选用 North 补前置。B 也能独立从 USA 新开局开始（它会先执行 A 的真实启动链）。A/B 在新鲜 USA 上会保留 TFR 原生 ~4 天队列；确认后推进时间约 4 天即可，无需打到内战，也无需额外点击。

## 2. 已核实的 TFR 真实链（本地 TFR 1.0.9.1c）

路径以 TFR 安装根为准：

- `events/TFR_events_USA.txt`
  - `usa.5`：243 行起；immediate 252–274 行设置 `USA_civil_war_mission_flag` / `USA_civil_war_flag`、清计数旗标、设 `USA_shattered_union_global`（268 行）、`focus_unlock`，并在 271–274 行**由 TFR 自己**安排 `usa.6` 4 天后。`fire_only_once = yes`。
  - `usa.6`：321 行起；`fire_only_once = yes`，331 行调用 `USA_civil_war_outbreak_effect`。
  - `usa.104`：2418 行起（仅 USC，且尚无 `USA_american_civil_war_global` 时可触发；`fire_only_once = yes` 在 2422 行，trigger 的 `NOT = { has_global_flag = USA_american_civil_war_global }` 在 2424–2429 行）；2433 行调用 `USA_civil_war_begins`。
  - 全 TFR 中 `USA_civil_war_begins = yes` 只有这 1 处调用（TFR_events_USA.txt:2433）。
- `common/national_focus/TFR_national_focus_APA.txt`
  - `APA_form_cabinet`（焦点 id 在 35 行）在 140–151 行先检查 `NOT = { has_global_flag = USA_american_civil_war_global }`，才 `USC = { country_event = { id = usa.104 } }`（146–150 行）。
  - 因此 A/B 先触发真实 `usa.104` 后，`fire_only_once` + 全局旗标 trigger + APA 建阁焦点的前置检查形成三层保护，后续国策不能第二次运行 `USA_civil_war_begins`；本模块**没有完成任何国策**。
- `common/scripted_effects/TFR_scripted_effects_USA.txt`
  - `USA_civil_war_outbreak_effect`：2377 行起；`play_APA_global` 分支在 3996 行检查，3999 行 `change_tag_from = USA`（在 APA 作用域内切换玩家，不吞并玩家旧国）。
  - `USA_civil_war_begins`：4836 行起；4837 行设置真实全局旗标 `USA_american_civil_war_global`。
  - 941 州在 outbreak 中被 `transfer_state = 941` 处理：3552 行（CAL 块）与 4075 行（CLM 块）；B 的加州转移名单包含 CLM，并用真实触发器只转加州州。
- `events/TFR_events_APA.txt`
  - `apla.22`：673 行起；685 行 `set_capital = { state = 941 }`；689 行 `set_country_flag = APA_politics_unlocked_flag`。
  - `apla.87`：692 行被 `apla.22` 延后安排。
- `common/decisions/TFR_decisions_APA.txt`
  - TFR 自己的加州 debug 决议 `APA_annex_cali_decision`：6976 行起；complete_effect 7011–7040 行；7037–7039 行触发真实 `apla.22`。
- `common/scripted_triggers/TFR_scripted_triggers_USA.txt`
  - `USA_is_southern_california_state`（540 行）与 `USA_is_northern_california_state`（573 行）。

### A 的真实顺序

点击 A → 确认事件 `claude_apla_debug.1` → 确认后：

1. 若 USA 尚无 APA：设置 `claude_apla_debug_bootstrap_attempted_global`、`claude_apla_debug_continue_a_pending_global`、选边旗标 `play_APA_global`；**在 USA 自己的事件作用域里只触发真实 `usa.5`**（不包 `USA = { }` 假定 ROOT，**不手动调 `usa.6`**）。`usa.5` 保留它自己 4 天后的 `usa.6` 队列。随后弹出提醒事件 `claude_apla_debug.4`。
2. 约 4 个游戏日后，TFR 自己的 `usa.6` 运行 `USA_civil_war_outbreak_effect`，其 APA 分支把玩家 `change_tag_from = USA` 到 APA。本模块不重建任何国家。
3. 本模块新增的、**只在 continuation 旗标存在时才动作**的 `on_daily_APA` 调试回调（`common/on_actions/claude_apla_debug_on_actions.txt`）在人类 APA 上触发隐藏事件 `claude_apla_debug.10`。
4. `.10` 清除 continuation 旗标；若真实 `USA_american_civil_war_global` 尚未设置且 USC 存在，对 **USC 自己**触发真实 `usa.104`，由 `USA_civil_war_begins` 自然产生该全局旗标。
5. 写 `claude_apla_intro_fired_global` / `claude_apla_intro_fired_flag`（与既有正常钩子相同），再触发真实 `claude_apla.1` 开场事件。

若点击 A 时 USA 已有 APA：只 `APA = { change_tag_from = USA }` 后立即走 `.10`，**不重建 APA**；不经过 4 天队列。若人类已是 APA：直接走 `.10`（只确保真实战争开始链并触发开场事件）。已有 CLD 或美国内战已结束时 A 不可用。

说明：A 不直接设置任何 TFR 世界全局旗标；`play_APA_global` 是确认后才设的选边旗标，语义与 `usa.105` 的 APA 选项相同。`usa.5` 和 `usa.6` 都是 TFR 自己的 `fire_only_once` 事件，本模块不会重复排程 `usa.6`。

### B 的真实顺序与受控前置

点击 B → 确认事件 `claude_apla_debug.2` → 确认后（USA 需要崩溃链时先走 A 的 `usa.5` + 约 4 天 `usa.6` + continuation 回调）：

1. 以 APA 为 ROOT 的隐藏事件 `claude_apla_debug.11`（人类已是 APA 时立即；新鲜 USA 时由 `continue_b` 回调在 `usa.6` 后触发）。
2. 若全局内战旗标未设且 USC 存在，对 USC 触发真实 `usa.104`。
3. 若 `APA_politics_unlocked_flag` 尚未设置：照 TFR 的 `APA_annex_cali_decision`，把 CAL / CLM / AYB / APA / WLF / HLA / BGF / NRT / SRN / RGA / RPP 控制的**加州州**（用 TFR 的 `USA_is_southern_california_state` / `USA_is_northern_california_state` 过滤）移交 APA。与 TFR 原决议不同处：只转加州州，不转这些势力在加州以外可能控制的州。
4. **只有 APA 真的同时 `owns_state = 941` 与 `controls_state = 941`** 时才触发真实 `apla.22`（由它去 `set_capital 941`）；否则 B 安全中止（`claude_apla_debug.21`），不触发 `apla.22`、不给予接管前置，并锁定本存档的 B。
5. 受控 debug 前置：Claude 影响至少 60（只升不降）、`claude_apla_ledger_published_flag`、`claude_apla_event3_fired_flag`（并记 `claude_apla_event3_fired_global`）。
6. 把阶段一开场记为已处理，防止开场选项覆盖上面设置的 60 影响。此步是受控夹具的一部分，不是自然路线。
7. 停止。**不设置 `claude_apla_takeover_complete_flag`、不设 `claude_apla_takeover_started_flag`、不完成任何国策、不调用 `claude_apla_start_core_circle_effect`。**

之后请自己点击真实决议 `claude_apla_takeover_authorization_hearing_decision`（`common/decisions/claude_apla_takeover_decisions.txt:43`，门槛在 55–68 行：公开台账、event3、影响 ≥ 60、`APA_politics_unlocked_flag`、人类 APA 拥有并控制至少一州、无 CLD、未开始/完成）。该决议触发真实事件 `claude_apla_takeover.1`；其确认执行真实 `claude_apla_takeover_execute_effect`（`common/scripted_effects/claude_apla_takeover_scripted_effects.txt:176`）并建立 CLD；事件 `claude_apla_takeover.2`（`events/claude_apla_takeover_events.txt:54`）在 66 行调用真实核心圈启动。

边界警告（确认事件与真实听证文本中都会出现，别忽略）：CLD 不继承 APA 未花掉的政治点、储备人力、未完成科研/生产队列、自建师模板或装备改型；真实接管不靠本模块完成。

### North 按钮

仅 CLD 且 `claude_apla_takeover_complete_flag` 存在时显示。只设置：

- `claude_apla_northern_risk_assessed_flag`
- `claude_apla_military_oath_set_flag`

这两个旗标正常由核心圈国策设置（`common/national_focus/claude_apla_cld_focus.txt:122, 275`），是既有 North 启动决议的可见门槛（`common/decisions/claude_apla_north_decisions.txt:5`、13–16 行）。本按钮不触发 North 的启动/确认链、不宣战、不设置 North pending/started/completed。

## 3. 调试回调与防重入

`common/on_actions/claude_apla_debug_on_actions.txt` 是**新文件**，在它自己的 `on_daily_APA` 块里最多触发 `.10` 或 `.11`，并且只有当人类是 APA、CLD 不存在、且 `claude_apla_debug_continue_a_pending_global` 或 `claude_apla_debug_continue_b_pending_global` 存在时才动作。这两个旗标只在**确认事件被接受**后的新鲜启动分支中设置；没有点击按钮时它们不存在，回调不做任何事。

- 判定事件 `.10` / `.11` 一进入就清除各自的 continuation 旗标，然后才处理；不会每天重复触发。
- 已准备/已失败/已建 CLD 时不会重做；本地存档里的按钮状态由 `claude_apla_debug_prepared_flag` / `_prepare_failed_flag` 等挡住。
- `claude_apla_debug.4` 只作 4 天等待提示。
- 该回调使用独立 `on_daily_APA` 块（与既有正常 Phase-1 块并存）；本模块不改既有 on_action 文件。原版存在多个文件重复定义同一 tag-period on_action 的先例（例如原版 `00_on_actions.txt:5921` 与 `12_wuw_on_actions.txt:2836` 都定义 `on_weekly_GER`），说明 HOI4 合并多个 on_action 定义；但本扩展下的实际加载仍属未实机项。

## 4. 静态校验

新增独立校验器，只读、不启动游戏、不引用 LRD：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/claude_apla_debug_validate.ps1
```

它检查：新文件存在与花括号/字符串；双语 loc 的 UTF-8 BOM、键一致与所有引用键存在；GFX（Base/TFR/本扩展已存在）；外部 TFR 事件/效果/触发器/旗标实际存在，`usa.104` 的 `fire_only_once` 与 APA 建阁焦点的全局旗标前置确实存在；决策 `cost = 0` 与 `ai_will_do base = 0`；类别 allowed 含 USA/APA/CLD 且 visible 无战争/APA 门槛；确认/取消/幂等（取消只清 pending）；没有手动调用 `usa.6`；无直接设 `takeover_complete`/`takeover_started`、无 `complete_national_focus`、无 `claude_apla_start_core_circle_effect`、无 `annex_country`/`declare_war_on`/`set_capital`；不设 TFR 世界全局旗标（`USA_american_civil_war_global` / `USA_american_civil_war_over_global` / `USA_shattered_union_global`）；B 只转加州州且触发 `apla.22` 前检查 941 所有权/控制；回调只在 continuation 旗标存在时动作；未点 debug 时正常路线不被本模块文件改动（只新增文件）。

## 5. 尚未验证（静态无法证明）

- **未启动 HOI4**。以下均为引擎实机项，当前只做了源码级检查。
- 在 2020 开局提前触发 `usa.5` 后，TFR 自己的 4 天 `usa.6` 队列是否按预期在选前剧情变量可能缺失的情况下完整运行；`USA_civil_war_outbreak_effect` 原本面向稍晚时间点，引擎下是否完全稳健未验证。
- `usa.5` 的可见弹出事件在玩家已切到 APA 后如何排队/由 AI 处理未验证；后续 TFR `usa.113/97/98/100/101` 等事件的行为未验证。
- `transfer_state_to` 是否同时给 APA 所有权与控制权（B 以此检查 941）未实机验证。
- 既有 `on_daily_APA` 与新增 `on_daily_APA` 块在引擎中是否按预期合并未实机验证（原版有重复定义的先例）。
- 确认事件期间存读档、多人类/联机、AI 国家等行为未测。
- 真实听证/接管/核心圈的效果在本夹具之外另行测试；本模块只负责到达其前置。

## 6. English summary

This debug-only module (new test saves, TFR only) adds a human-visible decision category (USA/APA/CLD, no war/APA/console prerequisite) with three 0-cost, zero-AI-weight fixtures:

- **A** fires TFR's real `usa.5` in the USA's own event scope and leaves TFR's own four-day `usa.6` queue intact. A new debug-only `on_daily_APA` callback, running only while its confirmed continuation flag is set, then fires the real USC `usa.104` war-begins chain (so TFR itself sets `USA_american_civil_war_global`) and shows the real `claude_apla.1` opening event. An existing APA is only switched to/reused, never rebuilt.
- **B** prepares the real hearing: same native bootstrap if needed, then TFR's California faction list transferring only California states, firing the real `apla.22` only after APA owns and controls state 941, granting influence ≥ 60 / public ledger / event3 record, and stopping before the real hearing decision. It never sets takeover-complete flags, completes focuses, or starts the core circle.
- **North** (CLD only) grants only the two North prerequisite flags; it does not start North, declare war, or complete focuses.

Cancelling changes nothing. TFR world flags are never set by this module. `usa.104` re-entry protection: `fire_only_once = yes`, trigger requires no global civil-war flag, the APA cabinet focus checks the same flag before firing it, and `USA_civil_war_begins = yes` has only that one caller in TFR. No engine test has been run; see the untested list above. Static validation: `powershell -NoProfile -ExecutionPolicy Bypass -File tools/claude_apla_debug_validate.ps1`.
