# 2026-12-20 tooltip 补齐
- 13 个政治国策(无 effect_tooltip 的): 加 effect_tooltip → 各自新建的 *_idea（name = USB_congress_dynamic，显示的数值 = USB_politics 新值）
  名单: negotiate_with_progressives / deals_with_liberals / consolidate_the_conservatives / pass_the_economic_freedom_act / minor_reparations_for_minorities / regulate_corporations / fund_farming / lower_our_debts / bust_the_trusts / revisit_the_education_system / revitalize_the_consumer_market / revitalize_the_affordable_care_act / restore_the_soul_of_the_nation
- 吹哨: 新建 USB_blow_the_whistle_idea（tax_business_rate_factor 0.15 / tax_business_rate 0.1 / interest_rate_factor 0.05 / consumer_goods_factor -0.03）+ effect_tooltip
- 共识交易: 把原来只在 has_country_flag USB_agreement_flag1 下才显示的 effect_tooltip 改成无条件显示（否则看不出改后的数值）
- 其余 6 个已有 tooltip 的政治国策（civil rights / equality / corp taxes / PRO / trust / emergency）之前已对齐数值
