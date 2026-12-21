# USB 经济线改动落地记录（2026-12-19）

来源: econ_modifier_grid.csv（他填）+ 我的 review 修正

## 修正（自动按 review 写下）
- 零失业率 月度社会发展 2 → 0.02
- 加强军工复合体 月度军事发展 2 → 0.02
- 叫停奢侈品生产 生活消费品工厂系数 +0.1 → -0.1；民用→军用花费 +0.15 → -0.15
- 强迫企业服从 四建造 0.2/0.2/0.25/0.25 → 0.1/0.1/0.15/0.15；生活消费品 -0.15 → -0.08
- 吹哨 生活消费品工厂系数 -0.05 → -0.03；利率系数 -0.1 → +0.05
- 加强对财阀的控制 商业产值系数 +0.05 → -0.05；利率系数 -0.05 → +0.05；稳定度 +0.1 → +0.05；生活消费品 -0.25 → -0.12
- 打击战时投机倒把 转换费 -0.5/-0.5 → -0.25/-0.25
- 提供经济刺激政策 收入增长 0.1 → 0.05；商业产值 0.15 → 0.1
- 举国一致 每日政治点数获取 0.5 → 0.25；军用工厂产出 0.25 → 0.2

## 落地方式
- 22 个国策: completion_reward 里原来的 USB_economy_* add_to_variable 按新值重写；CSV 没列的同名键沿用旧值
- 战争机器超负荷运转: 改 USB_supercharge_the_war_machine_idea idea 的 modifier（原来的民用/产业园建造 -0.15 按 CSV 改成 +0.25）
- idea tooltip 同步为对应的 USB_economy 最终值
- 动态修正 USB_stakeholder_economy_dynamic 新增: tax_business_rate / misc_income
- 新增 submod 的 history/countries/USB - USB.txt（base 副本 + 这两个变量 set_variable = 0）
- 备份: _backup_20261219_econ/（三个文件的 before_econ 版本）
