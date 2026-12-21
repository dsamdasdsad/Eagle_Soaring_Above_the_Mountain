# 2026-12-20 USB 下恢复“国会山”内战前决议栏

## 原因
- 14:46 的对局日志显示先用 ZYD_cw_decision 触发 usa.5/usa.16，14:48 usa.6 触发了内战；debug 决策设置了 play_USB_global，LRD 的 USA_civil_war_outbreak_effect 执行 USB = { change_tag_from = USA }，玩家从 USA 切到 USB。
- USA_congress_category 原本 allowed/visible 仅限 USA，并在 USA_shattered_union_global 时隐藏，因此切到 USB 后“国会山”栏及其中的秘密转移装备决议消失。文件没有丢失。

## 本次修改
- 仅给现有 USA_congress_category 增加 USB：
  - 分类 allowed 包含 USA、USB。
  - 分类 visible = 原条件 OR tag = USB，USB 在内战及之后仍可见。
  - 该分类内 22 个决议的 visible 全部改为 USA 或 USB，内容/效果/花费/本地化未改。
- USA 内战前的显示逻辑不变；秘密转移装备决议仍在原“国会山”栏内。
- 备份：_backup_20261220_pre_usb_congress_bar/。

## 需要重载
游戏已经运行，脚本文件不会热加载。退出当前对局并通过主菜单重新开始/读档（或重启游戏）后，USB 的决议列表出现“国会山”，包含原装备转移决议。当前这局若未保存，重开需重新进行。
