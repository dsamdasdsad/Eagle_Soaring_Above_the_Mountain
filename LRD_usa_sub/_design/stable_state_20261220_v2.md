# 稳定状态 v2（2026-12-20 07:50 验证）

用户实测：TFR 350 国策树 + 其余 LRD 底包 → 不崩（跑到 2 月 8 号之后）。

## 保留
- common/national_focus/TFR_national_focus_USB.txt —— TFR 树 + 我们的经济/政治数值与 tooltip idea
- common/ideas/TFR_ideas_USB.txt（含 18 个 tooltip idea）
- common/dynamic_modifiers/TFR_dynamic_modifiers_USB.txt
- history/countries/USB - USB.txt
- common/ideas/00_TFR_laws_*.txt ×4
- interface/TFR_interface_factions_notice.gui
## LRD 原版（不要动）
- events / decisions / categories / scripted_effects / scripted_triggers / 国策 USA
## 已确认不要恢复
- TFR 版 decisions + categories + scripted_guis（一恢复就崩：先 2/8 崩，补 gui 后保卫首都就崩）
