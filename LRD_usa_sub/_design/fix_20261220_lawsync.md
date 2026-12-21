# 2026-12-20 深夜/清晨 法案文件同步

- 发现 LRD 底包的 4 个 00_TFR_laws_*.txt 比 TFR 最新版少 38 个法案（USB_NSS_education_law、USB_controlled_emigration、common_prosperity_law 系列、PRC_* 等）
- 处理: 用 TFR 最新版同名 4 个文件整体覆盖 submod/common/ideas/
- 手动插入到 TFR_ideas_USB.txt 的 2 个法案已撤回（避免重复定义）
- 恢复全部测试改动: 保卫首都/与进步派谈判奖励、cost、select_effect、USB_decrease_civilian_unrest 全部还原
- 复查: submod 所有 add_ideas/remove_ideas/has_idea/swap_ideas 引用的 idea 现在 0 缺失
