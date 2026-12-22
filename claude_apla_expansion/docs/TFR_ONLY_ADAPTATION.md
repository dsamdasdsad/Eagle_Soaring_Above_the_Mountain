# TFR_ONLY_ADAPTATION — The Fire Rises 唯一依赖适配事实报告

> 范围：本文件记录本轮运行文件/两个 descriptor 的适配（b1bc）、QA 对 tools/docs/README/TASK_PLAN 的 TFR-only 后续修订，以及 debug 模块（3c9）的受控测试入口事实；也列出实际本机 TFR 版本与仍未验证的事项。
> 运行与 descriptor 由 b1bc 负责；debug 新模块由 3c9 负责；QA 独占修改现有验证器、INTERFACES/ART_MANIFEST、README/TASK_PLAN/INTEGRATION_TESTS 与本报告。AGENTS 未改。当前验证只使用 Base + TFR + 本扩展。

## 1. 本机真实安装与版本（来自实际描述符）

- Base game：`F:/steam/steamapps/common/Hearts of Iron IV/launcher-settings.json`
  - version：`Operation Postern v1.20.2.1.0f3f (cd8b)`，rawVersion：`1.20.2.1`
- The Fire Rises：从顶层 `E:/documents/Paradox Interactive/Hearts of Iron IV/mod/ugc_3350890356.mod` 确认
  - name：`The Fire Rises`
  - version：`1.0.9.1c`
  - supported_version：`1.19.*`（TFR 上游描述符自己的值）
  - path：`F:/steam/steamapps/workshop/content/394360/3350890356`
- TFR 自身 descriptor.mod 使用 replace_path 覆盖 common/ideas、common/ideologies、common/scripted_effects、common/scripted_triggers、events、common/characters 等目录；因此这些目录只按 TFR + 本扩展（及未被覆盖的 vanilla 部分）核对，不引用其它 mod。

版本处理：本扩展两个 descriptor 的 supported_version 保持 `1.20.*`，与本机 Base game 实际版本 1.20.2.1 对齐；TFR 自己的 descriptor 明确写 `supported_version = "1.19.*"`，而本机 Base 是 `1.20.2.1`。这是实际的声明不一致，**不是可以忽略的“描述符滞后”**；两者能否在此组合运行未做实机验证，本报告不宣称兼容。依赖声明仍只有 The Fire Rises。

## 2. 本次改动

| 文件 | 改动 |
|---|---|
| `descriptor.mod` | version `0.1.0` → `0.2.0-tfr-debug`；依赖仍只有 `The Fire Rises`。 |
| `../claude_apla_expansion.mod` | 删除依赖行 `"潜龙腾渊（中国扩展与完善）"`；version → `0.2.0-tfr-debug`；保留 name `Claude: Temporary Authority` 与 path `E:/documents/Paradox Interactive/Hearts of Iron IV/mod/claude_apla_expansion`。 |
| `common/scripted_effects/claude_apla_takeover_scripted_effects.txt` | `claude_apla_takeover_copy_valid_laws_effect` 中删除 TFR 1.0.9.1c 不存在的 20 条 `LRD_LAW_*`；删除当前 TFR 带 `allowed` 块的 `FAF_involuntary_repatriation_law` 与 `FRA_foreign_legion_integration`；注释改为 TFR 1.0.9.1c 来源，不再提 178/197 或 LRD。白名单现有 156 条法律，全部在 TFR 有定义且无 `allowed` 块。 |
| `common/country_tags/claude_apla_takeover_country_tags.txt` | 注释不再引用 LRD；改为“CLD 不在 vanilla 1.20.2.1 与 TFR 1.0.9.1c 的 country_tags 中定义”。TAG 定义本身未变。 |
| `docs/TFR_ONLY_ADAPTATION.md` | 新增本事实报告。 |

本次 runtime 没有修改既有 localisation 键；debug 新模块（3c9）另有自己的双语 `claude_apla_debug_l_*.yml`。没有修改任何现有玩法逻辑（除法律白名单移除非法条目外）。

### 2.1 QA 与 debug 后续（本轮）

- **QA**（只读/文字改动）：删除现有验证器的 LRD 根、`--lrd` 参数与回退，改查真实 TFR 描述符；`validate_integration.py --require-complete` 加入真实 TFR 外部事件解析、DESCRIPTOR_TFR_ONLY、ART_MANIFEST 的 definition_root/texture_root 校验和 DEBUG 跨模块合同。
- **QA**：`docs/ART_MANIFEST.json` 14 条 reuse 记录全部补真实 TFR/BASE 的 definition_root 与 texture_root；`docs/INTERFACES.json` 改为 TFR-only、补 debug_contract/DEBUG 旗标；README/TASK_PLAN/INTEGRATION_TESTS 当前内容改为 TFR→本扩展的两模组 playset，并记录开局 DEBUG 按钮流程。
- **QA**：新增 TFR 描述符 fixture、fake-LRD 隔离负向 fixture、同符号 TFR 阳性对照与 `--lrd` CLI 拒绝检查；原 22 个 fixture 保留。
- **DEBUG（3c9）**：新增 `claude_apla_debug_*` events/decisions/categories/scripted_effects/scripted_triggers/on_actions、双语 loc 与独立只读 `tools/claude_apla_debug_validate.ps1`；QA 未改其运行代码。

## 3. 符号 / 资源核对（只用 Base + TFR + 本扩展）

### 3.1 外部 helpers / triggers

| 名称 | TFR 定义位置 | 本扩展使用 |
|---|---|---|
| `new_country` | `common/scripted_effects/00_TFR_scripted_effects_ZZZ_generic.txt:5241` | 接管建国 |
| `war_with_PREV` | `common/scripted_effects/00_TFR_scripted_effects_ZZZ_generic.txt:5566` | 接管效果 |
| `USA_civil_war_divisions` | `common/scripted_effects/TFR_scripted_effects_USA.txt:6014` | 接管建国时重建基础师模板 |

本扩展没有引用其它外部 scripted effect/trigger。

### 3.2 法律与 idea

- 白名单 156 条：全部在 TFR `common/ideas` 中有定义（idea 定义扫描），全部当前不含 `allowed` 块。
- 原 178 条中：
  - 20 条 `LRD_LAW_*` 在 Base+TFR 无定义，已删除；
  - `FAF_involuntary_repatriation_law`、`FRA_foreign_legion_integration` 在当前 TFR 定义带 `allowed` 块，按白名单“只复制无 allowed 的法律”原则已删除。
- 本扩展所有 `has_idea`/`add_ideas` 引用的 idea 均能在 TFR+本扩展中找到定义（移除上述条目后无缺失）。

### 3.3 国家 / 州 / 单位

- CLD：Base 1.20.2.1 与 TFR 1.0.9.1c 的 country_tags 都没有 CLD；本扩展 `common/country_tags/claude_apla_takeover_country_tags.txt` 唯一提供 CLD。
- 外部 tag：`APA`、`RCA`、`CAC`、`ORE`、`WAS`、`BBC`、`PDX` 均在 TFR `common/country_tags/TFR_countries.txt` 中定义。运行文件内未发现无法解析的 3 字母 TAG token。
- 州：931 / 932 / 941 均存在于 TFR `history/states`：
  - 931 = DC（TFR `931-DC.txt`）
  - 932 = San Francisco（TFR `932-San Francisco.txt`）
  - 941 = Sacramento（TFR `941-Sacramento.txt`）
  - 注意 TFR 的州编号含义与 vanilla 不同（vanilla 931/932/941 分别是 Cumbria / Isle of Man / Tocantins），因此必须按 TFR 核对；`apla.22` 的 `set_capital = { state = 941 }` 与 TFR 的 Sacramento 对应。
- 单位类型：本扩展不直接写 unit type/template，只调用 TFR 的 `USA_civil_war_divisions`；该 helper 及其四个通用师模板来自 TFR。

### 3.4 旗标 / 意识形态 / 角色

- `APA_politics_unlocked_flag`：TFR `events/TFR_events_APA.txt:689`（`apla.22` 的 immediate）设置；`apla.22` 在本文件 673-709 行，由 TFR 的加州统一决议（`common/decisions/TFR_decisions_APA.txt:7011-7040` 的 `APA_annex_cali_decision` complete_effect）触发。本扩展只读取该旗标作为接管门槛，不创建 APA、不改写 TFR 流程。
- 全局旗标：`USA_american_civil_war_global`、`USA_american_civil_war_over_global`、`RCA_northwest_republic_cascadia_flag` 均由 TFR 设置；Cascadia 旗标设置于 `common/decisions/TFR_decisions_USA_factions.txt:775`，本扩展北方事件 `events/claude_apla_north_events.txt:202` 只读取它。
- 本扩展引用的唯一外部国家旗标是 `APA_politics_unlocked_flag`；其余外部旗标核对无缺失。
- 意识形态：`neo_socialism` 定义在 TFR `common/ideologies/TFR_ideologies.txt:121`（communist 下的子意识形态）；接管效果 412-416 行使用它 promote Claude。
- 角色：外部角色没有按 ID 引用；本扩展自有角色 `claude_apla_claude` 定义在 `common/characters/claude_apla_cld_characters.txt`。

### 3.5 GFX / 纹理

- 本扩展运行文件引用的全部 GFX 名称均可在本扩展 / TFR / Base 的 gfx 定义中解析，无缺失（验证器分别索引 project、Base、TFR，TFR 优先）。
- `GFX_Generic_Cascadia`：TFR `interface/TFR_event_pictures.gfx` 定义；纹理在 TFR。
- 四张通用事件图（parliament / read_write / conference / factory）的 GFX **定义在 TFR `interface/eventpictures.gfx`**，但它们引用的 `gfx/event_pictures/*.dds` 纹理实际位于 **Base**；TFR 没有自带这些旧通用纹理。ART_MANIFEST 因此分别记录 `definition_root: TFR` 与 `texture_root: BASE`，不再写成“TFR 定义且 TFR 纹理”。
- `GFX_tiled_plain_bg` 与 `GFX_decision_generic_political_discourse`：TFR 定义、TFR 纹理。
- 5 个通用 idea 图、`GFX_decision_generic_decision`、`GFX_focus_shine_support`：真实 Base `interface/ideas.gfx` / `decisions.gfx` / `goals_shine.gfx` 定义与纹理。
- 验证器按每条 `definition_root` 的真实 .gfx 解析 GFX→texture，再只在声明的 `texture_root` 查纹理；原 22 个 fixture 与 TFR 阳性对照证明“假 LRD 独有符号”不能通过当前 TFR-only 检查。未改动任何美术绑定或像素资源。

### 3.6 其它

- 本扩展正常流程不触发外部事件 ID、不 load 外部国策树；新增 DEBUG 夹具受控调用真实 TFR `usa.5`、`usa.6`（TFR 自己排队）、`usa.104`、`apla.22`，外部事件引用由当前验证器按真实 TFR `events/` 解析，不能以空白名单替代。
- `on_daily_APA` 是引擎按 TAG 生成的每日钩子，不是 TFR/base 显式定义条目（TFR 只有 `on_weekly_APA`）；该钩子保留未改动。
- 状态：运行目录（common/events/history/interface/localisation）中已无 `LRD` / `潜龙` 字符串。

## 4. 保持未动的正常流程（本次未改其代码）

以下既有实现本次没有改写，仅确认不在本次移除范围内：

- 人类从 APA 美国内战流程开始、不自动创建 APA；
- 身份事件 50、听证/最终听证 60、复核 >= 6 的门槛；
- 加州统一后关闭扩权（`APA_politics_unlocked_flag` 门槛）与 `apla.22` 关联；
- `change_tag_from` 到真实 CLD（不是同名 cosmetic tag）；
- 所有 unit leader 迁移后再 `add_country_leader_role` promote Claude；
- 首府捕获先于 `transfer_state`、seed 后检查实际 owner 与 CLD 有州；
- 6+6 后台调度不清玩家当前 focus；
- 北方非空州与地方胜利逻辑；
- 免费原创美术像素与绑定。

以上保持逻辑此前由各自模块静态检查覆盖；本次未改动它们，也没有因此新增实机证据。

## 5. 当前验证结果（QA 已去除 LRD 来源并完成本轮 scoped 检查）

本节是 QA 在本轮的只读/静态核对结果；不启动 HOI4，不读存档，不改运行脚本。

- `tools/validate_phase1.ps1` → exit 0，`STATIC VALIDATION PASSED`（16 PASS / 46 keys）；旧“必须依赖 TFR/LRD”的检查已改为只接受 The Fire Rises，外部三个旗标解析到真实 TFR setter。
- `tools/validate_takeover.ps1` → exit 0，`RESULT: PASS`；`USA_civil_war_divisions` 模板来源恰为 1 个真实 TFR 文件；种子州 941/932/931 与 `neo_socialism` 由真实 TFR 文件核对。1 个保留 warning：`GFX_report_event_generic_parliament` 是 ART_MANIFEST 已交叉核实的合法 Base/TFR 复用，非未完成美术，未为 0 warning 删除守卫。
- `node tools/validate_core_circle.mjs` → exit 0，PASS 428 / FAIL 0 / WARN 0。
- `tools/claude_apla_north_validate.ps1` → exit 0，`NORTH STATIC VALIDATION PASSED`。
- `tools/claude_apla_debug_validate.ps1`（debug 模块独立校验器）→ exit 0，`ALL DEBUG STATIC CHECKS PASSED`；确认按钮 A/B 从 2020 美国新开局可见、人类限定、cost 0、确认前不改世界；静态检查不证明引擎行为。
- `python tools/validate_integration.py --require-complete --json` → exit 0，status=PASS，errors=0，warnings=0，pending=0；TFR 描述符识别为 The Fire Rises 1.0.9.1c；GFX=49,484（仅 project + Base + TFR）；events=23；loc=225/225；13 个有效 approved_reuse GFX。
- `python tools/fixtures/qa/run_fixture_tests.py` → exit 0，24 cases / 0 failures；原 22 保留，新 fake-LRD 负向用例被 `GFX_MISSING` 拒绝，TFR 阳性对照通过，`--lrd` 参数被 CLI 拒绝。
- 以上命令、环境、meta 与详细边界见 `docs/INTEGRATION_TESTS.md` §8。全项目 final gate 与打包仍待主代理 GO。

## 6. 未验证 / 声明边界

- 以上全部为静态文件核对与工具输出，不是游戏运行验证。
- 未进入游戏、未读存档、未操作 launcher/游戏/旧 USB 工程、未修改任何 Workshop/base-game 文件。
- new_country 行为、state 941 首府切换、actual owner/seed 时序、unit leader 迁移与 Claude promote、战争/阵营迁移、CLD 接管后的全美后期脚本兼容、存档/读档、GUI 显示等仍属未实机验证项。
- DEBUG 夹具的实际触发/作用域、`usa.6` 约 4 天队列与 `usa.104`/`apla.22` 旗标时序、确认/取消重入、状态移交与切国后的后台核心圈队列仍需真实游戏验证；受控夹具不能当作自然 USCW/自然加州统一/自然接管的证据。未记录任何启动或实机 PASS。
- 本地改动的法律白名单只声明“当前 TFR 1.0.9.1c 中存在且无 allowed”，不声称游戏内所有法律效果均被实机测试。
