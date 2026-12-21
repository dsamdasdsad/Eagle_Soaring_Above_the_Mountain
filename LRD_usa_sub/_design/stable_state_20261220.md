# 可用状态（2026-12-20 早晨，已验证不崩）

用户实测：这套组合 内战→保卫首都→与进步派谈判 全部能跑，不崩。

## 当前 submod 内容
- 从归档恢复（TFR 新版层）:
  - common/national_focus/TFR_national_focus_USB.txt (350 国策)
  - common/ideas/TFR_ideas_USB.txt (含我们 18 个 tooltip idea)
  - common/dynamic_modifiers/TFR_dynamic_modifiers_USB.txt
  - history/countries/USB - USB.txt
  - common/ideas/00_TFR_laws_*.txt ×4 (TFR 新版)
- 保持 LRD 底包原版: events/USA+USB, decisions/USA+USB(+categories), scripted_effects/triggers USB, focus USA, ideas USA ...
- 调试决议/事件/on_actions 保留
- 我们的经济/政治数值在这颗 focus 文件里还在（之前写的）

## 未恢复
- events/TFR_events_USB.txt (TFR 新版，bdnspch 调用已删版本在归档)
- decisions/TFR_decisions_USB.txt (同上)
- scripted_effects/triggers USB (TFR 新版)
- interface/TFR_interface_factions_notice.gui 还在

## 归档
- mod/_LRD_usa_sub_crash_archive_20261220/ — 崩溃状态全量
- _backup_20261220_test/, _backup_20261220_before_rollback/ 等

## 下一步（待用户确认）
一次恢复一类 events/decisions/scripted，每类后测一次。
