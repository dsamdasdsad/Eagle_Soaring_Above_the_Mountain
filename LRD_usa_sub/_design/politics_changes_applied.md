# 政治线落地记录（2026-12-19）

## 名称
- descriptor.mod / LRD_usa_sub.mod: name = "Eagle Soaring the Mountain"（中文：鹰翱山巅）

## 三线设计（我拍板的部分）
- 社民线（进步派）= 砍生活消费品 → 提经济：consumer_goods_factor 只在社民节点（-0.10/-0.03/-0.10/-0.15），配 business_value_factor / income_growth_factor / personal_value_factor；social_democrat_drift 只在社民线
- 民主党线（与政府的交易）= 民权 → 社会/贫困：society_development_monthly & poverty_development_monthly 只在民主党线；social_liberal_drift 只在民主党线（+ 监管企业 -market liberal、企业税 -market liberal、平等法案 -libsoc）
- 国民联盟线 = 经济 + 动员：business_value_factor / income_growth_factor 拉满，war_support / conscription_factor / mobilization_speed 只在联盟线；conservative / market_liberal / auth_dem / nationalist drift 只在联盟线
- 每条线的 pp 获取只有根部 3 个用 political_power_factor（15%/20%/15%），平摊的 political_power_gain 只留在 7 个标志性国策

## 具体改动（相对他填的表）
- 与进步派谈判：不变
- 与政府的交易：+ society .02, + poverty .02
- 组建国民团结联盟：+ conscription .05, + mobilization .05
- 经济自由法案：删 soclib .025 / society .025 / poverty .05；+ consumer_goods -.10, + business_value .10
- 支持少数族裔企业：删 pp gain .10 / soclib .01 / society .02 / poverty .01；+ consumer_goods -.03, + personal_value .10
- 民权法案：删 socdem .025；+ poverty .03（旧 stability .05 保留）
- 监管企业：删 pp gain .05 / consumer_goods -.15；+ society .02, + poverty .02
- 恢复州与地方税：删 society .01 / poverty .02；+ income_growth .05, + business_value .05
- 扩大《爱国者法案》：不变
- 打击托拉斯：删 soclib .025 / society .01 / poverty .02；+ business_value .15
- 重审教育体系：删 society .01 / poverty .02 / soclib .01；+ research_speed .05（academic .05 保留）
- 平等法案：删 socdem .025；+ stability .05
- 提高企业税：删 pp gain .05 / socdem .02 / consumer_goods -.05；+ business_value -.05, + poverty .02
- 振兴消费市场：删 soclib .025；+ business_value .10
- 信托资金：删 pp gain .05 / soclib .01；+ income_growth .05
- 保护组织权法案：删 soclib .025 / society .05 / poverty .05；+ personal_value .15, + income_growth .05
- 平价医疗法案：删 socdem .025；其余保留
- 重塑合众之魂：不变
- 赋予总统紧急权力：不变

## 代码改动
- TFR_national_focus_USB.txt: 19 个政治国策 completion_reward 的 USB_politics_* add_to_variable 重写
- TFR_ideas_USB.txt: 6 个政治 idea tooltip（civil rights / equality / corp taxes / PRO / trust funding / emergency powers）按最终合并值重写
- TFR_dynamic_modifiers_USB.txt: USB_congress_dynamic +10 键（political_power_factor, command_power_gain, compliance_growth, resistance_growth, consumer_goods_factor, business_value_factor, personal_value_factor, income_growth_factor, research_speed_factor, academic_development_monthly）
- history/countries/USB - USB.txt: +10 个 USB_politics_*_dynamic_var 初始化
- 待办：重审教育体系 科研槽 +1（非 modifier，add_research_slot）；经济自由法案 +75 政治点 = 原来就有的 add_political_power 75，不动
