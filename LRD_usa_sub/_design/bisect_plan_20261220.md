# LRD_usa_sub 崩溃排查记录 + 二分计划（2026-12-20 深夜）

## 已确认的事实
- 崩溃签名: hoi4.exe 0xC03A66 (asm: cmp byte ptr [rdx+0x10], 0)；rdx 是垃圾字符串指针（"eptembre"/"cision_c"/" decisio"）
- 该函数附近字符串: POLITICS_INVALID_IDEA_REMOVED / POLITICS_INVALID_IDEA_REPLACED / "%s couldn't remove/replace invalid idea %s"
  → 引擎在“无效政府理念（法案）被移除/替换”的处理里踩了悬空指针
- 一整天 34/35 次崩溃都是这同一个地址（10:36 就有）→ 不是当天后来的经济学/政治学改动引入

## 当前测试版改动（还没恢复！）
1) USB_secure_the_capital: reward 只剩 log + add_political_power=1（stub）；select_effect 注释；cost 1
2) USB_negotiate_with_progressives: reward stub（上一轮）
3) USB_decrease_civilian_unrest 调用注释
备份都在 _backup_20261220_test/

## 已排除
- 与进步派谈判的奖励内容（stub 仍崩）
- 保卫首都的奖励内容（stub 仍崩）
- bdnspch 事件链（调用全删后仍崩）
- 内战启动时机（等 1 天/等 8 天仍崩，时间会漂）
- 调试决议的 CUB 换 tag 野路子（改成官方 play_USB_global 后仍崩）
- 平民骚乱理念 swap（注释后仍崩）

## 今晚新发现（待修）
- submod 的 USB 国策引用了两个 LRD 底包里不存在的法案：
  USB_NSS_education_law、USB_controlled_emigration（来自 TFR 最新版 00_TFR_laws_social.txt）
- 已把这两条法案定义从 TFR 最新版拷进 submod 的 TFR_ideas_USB.txt（country 块尾）
  → 这正是“无效理念/非法理念”类崩溃的高危来源
- 审计方式: 全 ideaId(LRD+submod) 对 submod 全部脚本 add_ideas/remove_ideas/has_idea/swap_ideas 求差集
  结果只有这两个缺失（focus 文件里）

## 下一步（二分计划）
A. 恢复测试版 → 保持两法案修复，先跑一遍常规流程
B. 继续静态审计同类高危：
   - LRD 旧法案文件 vs TFR 最新版 ideas 引用的其他 USB 专属 law / idea
   - 反向: submod TFR_ideas_USB.txt 里 allowed/visible 引用的 focus 是否存在
C. 动态二分（若仍崩）：
   1. 关掉 USB_congress_dynamic 新增 10 个 key → 看崩不崩
   2. 关掉经济学/政治学全部 hidden_effect add_to_variable（逐组）
   3. 只保留原版 TFR focus（去掉我们新增的 tooltip ideas）
   —— 每次只测一组，用 focus.autocomplete 加速
