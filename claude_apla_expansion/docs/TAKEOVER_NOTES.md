# TAKEOVER_NOTES — 国家接管（CLD）实现记录

> 维护者：接管 DP。仅静态检查；没有启动 HOI4，没有加载存档，没有实机证据。
> 当前唯一上游 TFR + Base；本模块只读 Base/TFR，没有 replace_path，没有覆盖上游文件。以下涉及旧 LRD 的说明均为历史，不再是当前依赖或验证来源。

## 0. 接管时明确不保留（重要）

- **APA 未使用的政治点数、储备人力不会保留。** 新 CLD 从自身默认基线开始；没有可信的读取/转移语法，也没有伪造 setter。
- 同样不保留：未完成的科研/生产线队列、当前国策进度、**APA 自定义师模板**、装备变体、顾问/政客、APA 国家精神、阵营/战争之外的外交关系。
- 接管时用上游 USA_civil_war_divisions 只为 CLD 重新创建四个通用基础师模板（Garrison / Volunteer Militia / Motorized Militia / National Guard）；这不是继承 APA 的自定义模板。
- 这些内容已写入最终听证决议 description/effect tooltip 和事件1选项 A 的 tooltip（中英双语），不只藏在本文件。

## 1. 负责文件与写入边界

| 文件 | 关键行 | 内容 |
|---|---:|---|
| common/country_tags/claude_apla_takeover_country_tags.txt | 3 | CLD 真实 TAG 条目 |
| common/countries/claude_apla_cld_country.txt | 1-8 | 国家颜色/文化（旗帜文件在 gfx/flags/，由美术 DP 提供） |
| history/countries/CLD - American Continuity Administration.txt | 7/9/14/24 | 首都、执政党、支持度、招募 Claude |
| common/characters/claude_apla_cld_characters.txt | 5/7-11（large 9） | Claude 角色；portrait 已绑定 GFX_claude_apla_leader_portrait（定义在 interface/claude_apla_art.gfx） |
| common/scripted_triggers/claude_apla_takeover_scripted_triggers.txt | 6/23/29 | eligible / ready / prepare_ready 触发器 |
| common/scripted_effects/claude_apla_takeover_scripted_effects.txt | 5/12-196/198-474（模板调用 315） | 拒绝、法律白名单复制、主迁移效果、CLD 建国时调用 USA_civil_war_divisions |
| common/decisions/categories/claude_apla_takeover_decision_categories.txt | 4 | 独立接管类别 |
| common/decisions/claude_apla_takeover_decisions.txt | 5/43 | 准备听证 / 最终听证 |
| events/claude_apla_takeover_events.txt | 8/54/57/66 | 事件1、事件2（picture 57 已绑定 GFX_claude_apla_event_unmanned_inauguration）、调用核心圈启动效果 |
| localisation/english/claude_apla_takeover_l_english.yml | — | 26 键 |
| localisation/simp_chinese/claude_apla_takeover_l_simp_chinese.yml | — | 26 键，与英文逐键一致，UTF-8 BOM |
| tools/validate_takeover.ps1 | — | 接管 DP 自有静态检查 |
| docs/TAKEOVER_NOTES.md | — | 本文件 |

没有修改 TASK_PLAN.md、descriptor.mod、阶段一文件、核心圈文件、北方文件或 Integration QA 的 validator/registry。
history 文件名采用 CLD - American Continuity Administration.txt 是 HOI4 以 TAG 前缀装载 history 的惯例（TFR 自身有 76 个定义文件名与 history 后缀不一致的条目，因此后缀不必等于 common/countries 文件名）。
美术资源与 interface/claude_apla_art.gfx 由美术 DP（6bdb）拥有；本模块的 portrait 字段与事件2 picture 由 6bdb 定点绑定，本模块不重复编辑这些字段。

## 2. 接口契约（与 docs/INTERFACES.json 一致）

- successor tag = CLD；actor = claude_apla_claude（本模块定义角色，核心圈用 originator_name）。
- focus tree = claude_apla_cld_tree；start effect = claude_apla_start_core_circle_effect（二者由核心圈模块拥有，本模块只调用）。
- claude_apla_takeover_complete_flag 只在 CLD 上 set_country_flag，不设 global；核心圈 start effect 读取它。
- 变量：claude_apla_influence_var；0..100；听证阈值 60。接管时复制进 CLD 并 clamp。
- 公开台账：claude_apla_ledger_published_flag。加州统一：APA_politics_unlocked_flag（TFR 外部旗标；registry 允许项目复制）。
- 最终听证新增的真实阶段一旗标：claude_apla_event3_fired_flag。该旗标由阶段一事件 claude_apla.3 的 immediate 设置（events/claude_apla_events.txt:180/198/199），也由 on_daily_APA 设置（common/on_actions/claude_apla_on_actions.txt:42-56）；不是本模块生造的旗标名。
- 事件 namespace：claude_apla_takeover；事件 ID：claude_apla_takeover.1 / .2。

## 3. 决议与事件链

1. 接管类别 claude_apla_takeover_category 在 APA 完成加州统一后立刻出现（visible = APA_politics_unlocked_flag），不因影响力 <60 隐藏整个类别；allowed = original_tag = APA，切到 CLD 后自然消失。
2. 补救决议 claude_apla_takeover_prepare_hearing_decision（decisions 文件第 5 行起）：仅人类 APA、统一旗标、台账公开、影响力 <60、CLD 不存在、无 started/complete 锁；花费 30 PP，14 天冷却，+10 影响力并 clamp 0..100。文本说明这是审计已接入职责与准备公开授权，不是继续紧急扩权。
3. 最终听证决议 claude_apla_takeover_authorization_hearing_decision（第 43 行起）：在补救门槛基础上再要求 claude_apla_event3_fired_flag（第 59 行）、影响力 >=60、APA 拥有且控制至少一州；complete_effect 设置 claude_apla_takeover_started_flag 并触发 claude_apla_takeover.1（第 77 行）。
4. 事件1（story event 4，第 8 行）：is_triggered_only，tag=APA，is_ai=no，started。选项 A 的 trigger 再次校验全部条件，effect 调用主迁移；选项 B 调拒绝效果并留在 APA。
5. 拒绝：clr started、set refused、影响力 -5（clamp），不切国家、不吞并（effects 第 5-10 行）。决议 days_re_enable=30。主代理裁决：保留拒绝后 30 天冷却再听证，真正迁移只成功一次，不把 fire_only_once 套在可重试的听证上。
6. 事件2（story event 5，第 54 行）：tag=CLD、complete 旗标；fire_only_once，is_triggered_only；immediate 调 claude_apla_start_core_circle_effect（第 66 行）。事件1的迁移在触发事件2之前已显式 load 新树并设置 complete 旗标。

## 4. 迁移顺序与真实继承范围

主迁移 claude_apla_takeover_execute_effect 在 APA 作用域执行（effects 第 198 行起）：

| 步骤 | 行 | 做了什么 |
|---|---:|---|
| 入口防重 | 199-200 | 用 eligible 触发器再次校验（含 NOT CLD、NOT complete、人类 APA、影响、身份事件旗标） |
| 0 首府捕获（必须先于任何 transfer_state） | 202-220 | 在任何 transfer_state 之前，用源旗标 claude_apla_takeover_src_capital_941/932/931_flag 记录 APA 当前首府；只支持已知 941/932/931，其他首府明确为边界（见第 9 节）。 |
| 1 建国落点（首府优先） | 222-242 | 先在 APA 拥有且控制的州中选 APA 实际首府；transfer_state 后核对 is_owned_by=CLD 且 CLD = { any_owned_state = { always = yes } } 才置 seeded（240），失败不置位并继续回退。 |
| 1b 已知州回退 | 244-287 | 941/932/931 逐个尝试（不再用 else_if 锁死失败分支）；每次成功后核对 owner=CLD + CLD 有州才置 seeded（257/271/285）；任一失败继续下一个。 |
| 1c 最后回退 | 289-304 | 任意 APA 拥有且控制州；成功后同样核对 owner=CLD + CLD 有州才置 seeded（301）。 |
| 入口守卫（seed 成功 + CLD 实际有州） | 306-310 | 只有 has_country_flag=seeded 且 CLD = { any_owned_state = { always = yes } } 才进入 new_country/预拷贝/阵营/战争/切玩家；否则走 462-467 失败分支，不再执行后续外交/单位/吞并。 |
| 2 新国初始化 | 311-316 | CLD = { new_country = yes; USA_civil_war_divisions = yes }（调用 315）。模板是用上游既有效果重新创建四个通用模板（Garrison / Volunteer Militia / Motorized Militia / National Guard），核实见第 6 节。 |
| 3 影响力/接口旗标 | 318-333 | 复制 claude_apla_influence_var（ROOT.claude_apla_influence_var + clamp 0..100）；复制 cooperation_open / ledger_published / identity_public / event3_fired / APA_politics_unlocked / northern_risk / military_oath / compute_budget / human_review 等既有旗标（有条件才复制） |
| 4 科技 | 336 | CLD = { inherit_technology = APA } |
| 5 法律 | TFR 1.0.9.1c | 从真实 TFR `common/ideas/*laws*.txt` 解析；当前白名单 156 条，全部在 TFR 定义且无 `allowed` 块；APA 持有才 add_ideas 给 CLD |
| 6 复制首府标记 | 341-344 | 新 CLD 存在后，把源旗标 claude_apla_takeover_src_capital_* 复制为 CLD 的 claude_apla_takeover_capital_*（941 优先，else_if 顺序）。 |
| 7 原核心 | 347-350 | every_state 中 is_core_of = APA → add_core_of = CLD（APA 消失前枚举） |
| 8 阵营 | 353-362 | 若 is_in_faction：faction_leader = { add_to_faction = CLD }；若 APA 是阵营领袖：CLD = { set_faction_leader = yes } |
| 9 战争 | 367-377 | every_enemy_country，limit = { NOT = { has_war_with = CLD } }（候选敌人作用域幂等守卫），CLD = { add_to_war = { targeted_alliance = APA enemy = PREV hostility_reason = asked_to_join single_target_only = yes } } |
| 10 控制州 | 380-383 | every_controlled_state，limit = NOT is_owned_by APA → set_state_controller_to = CLD |
| 11 切玩家 | 386 | CLD = { change_tag_from = APA }，先于吞并 |
| 12 防先杀玩家（再次核对） | 388-395 | 切玩家后再次核对 seed 成功 + CLD 实际有州 + CLD = { is_ai = no } 才继续军队/吞并 |
| 13 军队/库存/所有 unit leaders | 397-413 | transfer_units_fraction target=CLD、size=1、stockpile/army/navy/air_ratio=1、keep_unit_leaders_trigger = { always = no }（407）；every_unit_leader = { set_nationality = CLD }（411-413，不再按 is_country_leader 排除）。兼任政治角色的 unit leaders 随人物迁移；纯政治顾问不迁。 |
| 14 吞并 | 416 | CLD = { annex_country = { target = APA transfer_troops = yes } }（只作收尾） |
| 15 首府修正 | 420-428 | 仅当捕获的原首府是 941/932/931 且 CLD 拥有时设回；否则回退到 CLD 拥有的 932/941/931；其他首府为已知边界。 |
| 16 Claude 领袖 | 430-441 | 在所有 unit leaders 迁移和吞并之后，add_country_leader_role，character=claude_apla_claude，promote_leader=yes，ideology=neo_socialism；兼带的政治角色保留为次级角色，Claude 是实际领袖。 |
| 17 完成 | 444-453 | 只设 CLD 国家旗标 claude_apla_takeover_complete_flag；load_focus_tree（tree=claude_apla_cld_tree，keep_completed=no）；触发事件2 |
| 18 失败分支 | 456-473 | 切玩家失败（456-460）、seed/CLD 存在失败（462-467）、eligible 失效（469-472）都会清 started 并留在 APA；前两者设 claude_apla_takeover_switch_failed_flag（复用），seed 失败分支不执行 new_country/预拷贝/外交/单位/吞并。 |

选项 A 的 tooltip（claude_apla_takeover_confirm_tt）已同步说明：所有实际 unit leaders（含兼任政治角色者）迁移、纯政治顾问不迁移、随后由 Claude 出任国家领袖；中英双语一致。
CLD 存在检查：seed 置位、入口守卫与切玩家守卫都使用 CLD = { any_owned_state = { always = yes } }（实际有州），不依赖 country_exists 在 new_country 之前的语义。

### 真实保留（按脚本可验证范围）

- APA 拥有的州：change_tag_from 后在 CLD 作用域 annex_country 于 APA 仍存在时吞并。
- APA 控制但不拥有的占领州：吞并前 set_state_controller_to = CLD。
- 原 APA 核心：消失前枚举并 add_core_of = CLD。
- 科技：inherit_technology = APA。
- 四个通用基础师模板：接管时用上游 USA_civil_war_divisions 重新创建；不宣称继承 APA 自定义模板。
- 军队/海空军/库存（含文档所述 fuel）：transfer_units_fraction size/ratio=1。
- 所有 unit leaders（包括兼任政治角色者）：transfer_units_fraction keep=no（407）携带 + every_unit_leader set_nationality（411-413）；纯政治顾问不迁；Claude 在吞并后 promote（434）为实际国家领袖，兼带政治角色保留为次级角色。
- 影响力、既有接口旗标：见上。
- 可在 CLD 存在的法律：178 条无 allowed 的 law 中当前持有者。
- 既有战争：逐敌人 add_to_war；既有阵营：add_to_faction + 必要时 set_faction_leader。
- CLD 首府（仅当捕获的原 APA 首府为 941/932/931 时按原值恢复；否则回退；其他首府为边界，见第 9 节）、CLD 执政党（历史文件已设置 communist）+ Claude 领袖、CLD 国策树、核心圈启动、complete 旗标。
- APA 完成的旧国策：有意不保留（keep_completed=no；INTERFACES 的 load_focus_tree_allowlist 明确要求）。

### 明确没有迁移/没有保证

- APA 未使用的政治点数、储备人力：没有找到可信的读取/转移语法（没有 getter/transfer 证据）。CLD 从新国家自身基线开始；CLD history 没有设置或清零这两项，也没有在脚本中伪造 setter。这项损失已在最终听证 description/effect tooltip 与事件1选项 A tooltip 中显著写明。
- 科研队列、生产线队列、当前国策进度、APA 自定义师模板（通用四个除外，见上）、装备变体、陆军/空军/海军经验、指挥点数、核库存等：未复制。
- 科研槽数量：未单独复制；inherit_technology 是否包含槽位未验证；也未调用上游 USA_civil_war_faction（见第 6 节），所以 APA 民战时代的额外槽位/变量不保证。
- 纯政治顾问/政客不迁移；所有 unit leaders 迁移（包括兼任 country_leader 等政治角色者），其附带政治角色保留为次级角色。接管最后 add_country_leader_role promote_leader=yes（effects:430-441）确保 Claude 是实际国家领袖。every_character 没有使用。
- APA 国家精神、ZZZ_* 政府理念、阶段一临时理念（allowed = { tag = APA } 的配给/基建理念）、USA_battle_for_america_idea（allowed = { always = no }）不复制。
- 阵营/战争之外的外交关系（保障、军事通行、互不侵犯、附庸等）不迁移。
- 民用工厂/军用工厂等基础设施不是国家属性而是州属性，随州走；但散落的建设进度、建筑队列不单独复制。

## 5. 战争与阵营的源码依据

- add_to_war 参数与语义：vanilla documentation/effects_documentation.md:2360-2374（targeted_alliance = 加入哪一方，enemy = 对谁开战，single_target_only）。
- 动态参战循环先例：TFR_scripted_effects_USA.txt:6249-6261（every_enemy_country + add_to_war，targeted_alliance=ROOT、enemy=PREV）。
- add_to_faction 方向：本模块在 faction_leader 作用域调用 add_to_faction = CLD。依据：vanilla AAT_Denmark.txt:6980-6996（is_faction_leader 时 add_to_faction = FROM；否则 FROM 建阵营后 add_to_faction = ROOT），即作用域是阵营方、参数是被加入国；另有 docs/INTERFACES.json 及 TFR_decisions_APA.txt:6921 的日志佐证。主代理已复核并确认方向。
- set_faction_leader：vanilla effects_documentation.md:6941-6948；本模块在 APA 是阵营领袖时让 CLD 接管领袖。
- 候选敌人幂等守卫（every_enemy_country 的 limit）是主代理要求加入的；语义为敌人作用域 has_war_with = CLD。这样第一次 faction join 可能已带进同一场多国战争时，不会对同一敌人重复 add_to_war。没有强制和平、没有把原 APA 敌人吞没、没有改战争目标。
- 风险：加入阵营可能顺带把 CLD 拉进该阵营的其他战争（而不是仅 APA 的战争）；多国战争、白和平/投降结算、战争目标显示未实机验证。

## 6. 全美后期与上游识别边界（必须单列）

只读核对结论：

- USA_is_civil_war_faction 是硬编码 TAG 列表，不是 flag：真实 TFR `common/scripted_triggers/TFR_scripted_triggers_USA.txt:70-158`，里面含 APA（第 101 行），但不含 CLD。该文件不能改（禁止覆盖上游 trigger/事件、禁止 replace_path）。该 trigger 只查 tag，没有任何 flag 可绕过。
- 受影响的上游内容（举例，全部只读核对）：
  - USA_second_american_civil_war_category（TFR common/decisions/categories/TFR_decision_categories_USA.txt:185-195，allowed = USA_is_civil_war_faction）对 CLD 不可见；其下包括 APA_reunify_america_decision（TFR_decisions_APA.txt:2-29）等。
  - APA_reunify_america_decision 还要求 original_tag = APA 与 has_completed_focus = APA_proclaim_a_national_government；CLD 既不是 APA 也不继承旧国策完成状态。
  - 受该 trigger 门控的上游事件（如 TFR_events_USA.txt:6251-6366 的 usa.225 / usa.226）不会对 CLD 触发。
  - 用该 trigger 做循环/ targeting 的上游脚本（如 TFR_decisions_USA.txt:3117、TFR_decisions_ZZZ_generic_economic.txt、TFR_decisions_USA_shared.txt）不会把 CLD 当作美国民战阵营。
- 结果：CLD 接管后仍保留并继续打既有战争（add_to_war），但上游“全美后期”的脚本识别/统一决议路线不完整；这是已知缺口，不在本模块内通过覆盖上游修复。
- 已做的合法旗标处理：按 INTERFACES 的 allow_project_copy 复制 APA_politics_unlocked_flag（仅当存在时）以及阶段一界面旗标；不伪造 USA_american_civil_war_global / USA_shattered_union_global。
- 主代理裁决：不调用整套 USA_civil_war_faction 初始化。它会 add_ideas = USA_battle_for_america_idea（allowed = { always = no }，TFR_ideas_USA.txt:1226-1240）、重置 legit/recore/recruit 变量并给 15 列车，且无法修 TAG 列表识别；全美后期不兼容作为首版边界，不覆盖上游、不改名规避。
- 必要窄修（已执行）：在 CLD 建国块内调用上游既有效果 USA_civil_war_divisions = yes（effects 第 315 行），只重新创建四个通用基础师模板。核实依据：真实 TFR `TFR_scripted_effects_USA.txt:6014-6142`；直接子项只有 4 个 division_template，无 create_unit / add_equipment / add_equipment_to_stockpile / set_variable。当前验证器确认模板来源恰为 1 个真实 TFR 文件。 / add_* / tag 条件；不含 spawn、赠装备或重置变量。它不修 USA_is_civil_war_faction 识别，也不继承 APA 自定义模板。
- 正常战争的胜负/投降由引擎战争机制决定，不受该 TAG trigger 影响（但战争结束后的脚本化后续处理可能受影响）。

## 7. 美术、角色、意识形态

- CLD 国名为 American Continuity Administration / 美利坚连续性政府；颜色蓝 { 24 83 148 }。美术 DP 已准备并静态绑定 leader 肖像、事件图、焦点图标与三尺寸 CLD/CLD_communist 旗标（interface/claude_apla_art.gfx；docs/ART_MANIFEST.json 状态 offline_textures_prepared; static art binding applied; in_game_verified=false）。标准旗帜查找已具备文件，但游戏内显示未实机验证，不能声称已显示。
- Claude 角色 portrait 已由 6bdb 绑定：portraits.civilian.large = GFX_claude_apla_leader_portrait（characters 第 5-11 行，portrait 块 7-11，large 第 9 行；GFX 定义在 interface/claude_apla_art.gfx，texturefile gfx/leaders/CLD/portrait_claude_apla_claude.dds，文件存在）。非真人肖像、非 Anthropic 董事会；角色名通过本地化键 claude_apla_claude 提供（英/简中一致）。游戏内实际显示未验证。
- 事件2 picture 已由 6bdb 绑定：GFX_claude_apla_event_unmanned_inauguration（events 第 57 行；texturefile gfx/event_pictures/claude_apla/event_claude_apla_unmanned_inauguration.dds，文件存在）。事件1 picture 仍为通用占位 GFX_report_event_generic_parliament（不在 6bdb 本次绑定范围；validator 以 warning 记录，不当作成品美术）。
- 意识形态：执政党 communist；角色 sub-ideology 用 neo_socialism（真实 TFR `TFR_ideologies.txt:121` 定义）。没有新造 ideology；没有 Anthropic 董事会之类的代言设定。
- 角色通过 add_country_leader_role promote_leader=yes 成为实际执政者（先例 TFR_events_A24.txt:38-50）。

## 8. 静态验证（命令与结果）

在本项目根目录执行：

- & 'claude_apla_expansion/tools/validate_takeover.ps1'
  → PASS；owned text files 9, loc files 2, loc keys 26/26, event ids claude_apla_takeover.1/.2；输出 USA_civil_war_divisions template-helper sources verified: 2；art resources verified: GFX/path refs=2, CLD flag files=6；WARNINGS (1)：claude_apla_takeover.1 picture 仍是通用占位 GFX_report_event_generic_parliament。
  该 validator 同时检查：CLD tag 在 Base/TFR 与扩展内不重复（当前仅 TFR 上游，不含 LRD）；新增 effect/trigger/decision/character 定义在 expansion 中只出现 1 次；event id .1/.2 各 1 次；双语 loc 键一致/BOM/重复键；迁移关键顺序、战争循环守卫、complete 只作 country flag、load_focus_tree 参数；CLD 建国块中调用 USA_civil_war_divisions，并解析真实 TFR 上游定义确认仅 4 个 division_template、无 create_unit/add_equipment/set_variable/tag 等非模板键；解析 mod .gfx 精灵并验证 claude_apla_claude portrait 与 claude_apla_takeover.2 picture 的 GFX/texture 路径存在、CLD 六份旗标文件存在；第 16 节断言首府源旗标捕获先于第一次 transfer_state、首府标记复制在 new_country 之后、5 次 seed 尝试的 seeded 置位都带 owner=CLD+CLD有州、new_country 入口带 seed+CLD有州、keep_unit_leaders_trigger=always=no 且主效果无 is_country_leader、every_unit_leader 迁移全部剩余 unit leaders、Claude promote 在 transfer/every_unit_leader/annex 之后、seed/switch/eligibility 失败清 started 且 seed/switch 失败设失败旗标；并断言 seed 失败分支（effects 462-467）不含 new_country/annex_country/transfer_units_fraction/add_to_war/add_to_faction。
- node 'claude_apla_expansion/tools/validate_core_circle.mjs'
  → 本次复跑：PASS: 428, FAIL: 0, WARN: 0；external CLD/角色/takeover flag/start 调用仍在。
- & 'claude_apla_expansion/tools/validate_phase1.ps1'
  → 静态验证通过（Phase 1 only；脚本只扫描阶段一自有 7 个 txt，不改）。
- py 'claude_apla_expansion/tools/validate_integration.py' --require-complete
  → 本次复跑：errors=0, warnings=0, pending=0, status=PASS。Integration QA 的 validator 与 registry 未被本 DP 修改。

以上全部是静态检查，不是引擎/运行时验证。没有进游戏、没有读存档。

## 9. 未验证 / 已知风险 / 已裁决事项

- 未实机验证：new_country 是否按预期应用 CLD history；transfer_state = PREV 在“目标国尚不存在”时建国的行为；seed 成功后 owner=CLD/CLD 有州的运行时行为；CLD 是否真的作为人类国家承接；事件 1 选项 A/B；首府捕获与恢复；所有 unit leaders（含兼任政治角色者）迁移与 Claude 最终成为实际领袖；每项战争/阵营迁移；USA_civil_war_divisions 在 CLD 上生成的四个模板在引擎中的实际可招募性/是否与引擎自动提供的模板重复；core circle 在载入后的行为；save/load。
- 美术已静态绑定（6bdb）：Claude portrait、事件2 picture、CLD 三尺寸旗标；ART_MANIFEST 仍 in_game_verified=false。事件1 picture 仍为通用占位。游戏内肖像/事件图/旗标/焦点图标实际显示未实机验证。
- 失败路径（主代理裁决：单机测试原型已知风险，不做多国回滚）：(a) seed 全部失败/CLD 不存在时，不执行 new_country/预拷贝/阵营/战争/单位/吞并，只清 started、设 claude_apla_takeover_switch_failed_flag（复用）并留在 APA；(b) seed 成功但 change_tag_from 失败（CLD = { is_ai = no } 不成立）时，不吞并 APA、清 started、设同一失败旗标；此时 CLD 可能已建立并占一个州，决议会因 country_exists = CLD 锁定；(c) eligible 失效时仅清 started。未实机验证；单机正常路径预期不触发。这是为了满足“不能先消灭玩家 APA 再切换”。
- 首府恢复边界：任何 transfer_state 之前只捕获 941/932/931 的源 APA 首府标记；新 CLD 存在后复制到 CLD，最后按原值恢复（若 CLD 拥有）。若 APA 当前首府不是这三者，CLD 只按 932/941/931 中已拥有的州回退（或保留 new_country 默认），不宣称任意首府/全保留。
- 首版边界：仅支持在 APA 加州统一后的接管窗口内触发；战后才进入 APA 的后期入口不支持，不扩入口。
- 已裁决：拒绝后可于 30 天冷却后再次召开听证，真正迁移只成功一次；不把 fire_only_once 套在可重试的听证上（本模块保持现设计）。
- 已裁决：本模块 loc 中为 claude_apla_ledger_published_flag / claude_apla_event3_fired_flag 保留可读文本；阶段一不再加同名键，QA 全局查重。
- 已裁决：不调用整套 USA_civil_war_faction；全美后期不兼容明确作为首版边界，不覆盖上游 trigger；只调用 USA_civil_war_divisions 补四个通用模板（第 6 节、effects:315）。
- 未在接管时保留 PP/储备人力等已在最终听证 description/effect tooltip 与事件1选项 A tooltip 中显著声明（中英双语），并写在第 0 节与本文件。
- 阶段一 tooltip 中的 50 与 60 问题由阶段一作者处理；本模块没有全局替换该数字。本模块的听证阈值只写 60，身份事件门槛依赖阶段一事件（50）。
- 本模块没有新增任何 global flag（complete 仅 country）；没有做 AI APA 自动夺权（所有决议/事件选项要求 is_ai = no）。
