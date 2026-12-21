# 国会派系与拜登健康线实装记录（2026-12-20）

## 用户最终确认
- 四派影响力各自独立累积，各自最高 100%；支持度、影响力均为决议/事件/国策可改变的国家变量。
- “重塑合众之魂”本意为 70 天，已将 `USB_restore_the_soul_of_the_nation` 的 `cost` 从 70 改为 10。
- 联邦线 = 经济左线，全知者线 = 经济右线。
- 特朗普在健康倒计时结束前被打败：拜登退休，不死亡；倒计时先结束：拜登死亡，副总统暂任，战后卡利古拉。
- 联邦线原本没有入口；本次新增 `uoaexp.1` 事件作为入口，不新增任何决议。

## 已实装
1. 新增 `common/scripted_effects/uoa_exp_politics_effects.txt`：
   - 覆盖继承的 `USB_balance_influence`：取消“增加一派就扣其他三派”的零和再分配，改为四派各自 [0,1] 截断。
   - 覆盖 `USB_congress_support_change`：保留原有国会总支持度计算方式，但将四派独立影响力按总和归一化成投票份额，避免独立 0..100% 让立法总支持度超过 1。
   - `uoa_exp_refresh_congress_buffs` 用 `支持度 × 影响力 × 常数` 重新设置派生变量，不累加，避免重复触发叠乘。
   - 每个派系每项收益都绑定动态修正变量。
2. 当前采用的系数（用户只明确资源常数 1.0；其余为可调默认值，需按平衡反馈调整）：
   | 派系 | 经济/政治修正 | 常数 | 满支持满影响力 |
   |---|---|---:|---:|
   | 社民 pro | 生活消费品系数 | -0.20 | -20% |
   | 社民 pro | 建造速度 | +0.30 | +30% |
   | 民主 neo | 每日政治点数 | +1.00 | +1.00/日 |
   | 民主 neo | 稳定度系数 | +0.20 | +20% |
   | 保守 con | 商业产值系数 | +0.50 | +50% |
   | 保守 con | 资源获取 | +1.00 | +100% |
   | 革新 ino | 工厂产出 | +0.50 | +50% |
   | 革新 ino | 研究速度 | +0.30 | +30% |
   示例：保守支持 0.5、影响力 0.5、资源常数 1.0 = `0.5×0.5×1.0=0.25`。
3. 四派动态修正改为新派生变量（`USB_{neo,pro,con,ino}_influence_dynamic`）。
4. 20 个旧支持度等级隐藏精神仍保留，用 `modifier = {}` 清空旧数值效果，避免与新的连续 buff 叠加；其触发/移除事件与阵营平衡修正未删除。
5. `common/on_actions/00_submod_test_on_actions.txt` 增加 `on_daily`：每天刷新派生 buff，并运行路线检查。
6. 拜登健康：`USB_biden_health_timer_mission` 改为一次性 1449 天倒计时（政治线 833 天 + 经济线 651 天，合计 1484 天，减去完成“确保首都安全”已花的 35 天；均按名义国策天数），超时调用 `uoa_exp_biden_death_by_health`，不再循环衰减。已补回当前国策覆盖中缺失的 `bdnspch.1` 事件调用，否则健康任务不会启动。原有健康事件对任务剩余时间的加减效果仍保留，因此实际到点可能有少量偏差。
7. 路线判定：
   - 联邦：拜登存活 + `USB_reunified_flag` + `USB_emergency_presidential_powers`（包含 PRO/ACA/重塑合众之魂） + 经济左线 `USB_nationalize_the_war_effort`。触发 `uoaexp.1`，置 `uoa_exp_federal_route_flag`。
   - 全知者：拜登存活 + 内战后特朗普败北（USC 不存在/投降/投降进度 >0.8） + 经济右线 `USB_a_hand_on_our_shoulder`（同舟共济约等于该线终点；已可解锁 `USB_NSS_flag`）。
   - 特朗普败北但未满足上述前置：拜登退休，哈里斯暂代，置 `uoa_exp_caligula_after_war_flag`；内战结束后触发 `usb.49`。
   - 健康倒计时先结束：拜登死亡，置 `USB_biden_died_flag`、提升哈里斯，战后同样走 `usb.49`。
   - 全知/联邦路线触发后移除原健康任务，避免之后继续按旧倒计时杀拜登。
8. 本地化：更新原中文字派提示条显示新 buff 数值，并在 `localisation/english/uoa_exp_l_english.yml` 补英文对应键；两个 uoa_exp 新文件均为 UTF-8 BOM。

## Playtest 前调整（用户 2026-12-20 要求）
- 恢复“国会山”系统只留给内战前的 USA：恢复两个 USA 决策文件到 `_backup_20261220_pre_usb_congress_bar/`，category 仅 allowed tag=USA、visible 仅 NOT shattered。
- 国会大厅的保守派显示名改为“国民团结联盟”（National Unity Coalition）。
- 删除 5 个企业影响等级 idea（USB_lower/low/medium/high/higher_corporate_influence_idea），删除依赖它们的 1 个企业影响任务和 3 个企业影响决议；历史初始添加、企业影响工具提示调用一并清理。
- 企业影响 helper 覆盖为空；`usb.12`（企业密谋）和 `usb.17`（企业接管）trigger 设为 `always = no`，企业影响不再增长，也不会触发政变/接管。
- 删除 `uoaexp.1` 事件入口；`USB_a_hand_on_our_shoulder` 与 `USB_nationalize_the_war_effort` 显式互相 `mutually_exclusive`，并移除两者对企业影响的 available 限制。
- `USB_expand_our_resources`（扩大资源开发）和 `USB_expand_our_reach`（拓展海外贸易）各加入一级石油危机缓解：严重→中等→轻微→移除。
- 静态验收 28/28 通过，但仍未启动 HOI4 引擎验证。

## 重要限制与未验证项
- 没有实际启动 HOI4 验证。所有结论来自 Clausewitz 文本解析和源文件静态检查；必须进游戏/读档确认无解析错误、动态修正生效、旧精神清空后没有意外交互。
- `USB_balance_influence` / `USB_congress_support_change` 采用同名兼容覆盖；若引擎对重复 scripted_effect 严格报错或加载顺序异常，需要改为显式上游适配方案。
- 现有其他事件/国策仍可能直接改动影响力/支持度；本次没有把它们全部改成仅由决议提升。国会总支持度现在是归一化投票份额，不再是四派独立影响力的原样相加。
- 经济右线假定以 `USB_a_hand_on_our_shoulder` 完成代表；经济左线以 `USB_nationalize_the_war_effort` 完成代表。联邦“政治线”按完成 `USB_emergency_presidential_powers` 判定。
- 不再使用事件选择路线：`uoaexp.1` 事件已删除，经济左/右线由两个显式互斥的国策终点决定；联邦/全知状态由每日脚本按国策完成状态设置标记，没有额外国策内容。健康事件现有时间加减未全部去除，1449 天是完成“确保首都安全”后的名义剩余基准。
- 无内核/内存读取、无游戏控制；只读 MCP 只能查文件和日志。

## 回滚
首次实装备份在 `_backup_20261220_politics_overhaul/`；playtest 前备份在 `_backup_20261220_pre_playtest/`；国会山旧补丁备份在 `_backup_20261220_pre_usb_congress_bar/`（本次已恢复美国本土独立且内战前可见的原文件）。
