# Faction coefficient proposal — NOT approved / NOT implemented

Requested final benefit: clamp(support,0,1)*clamp(influence,0,1)*C. Only the resource C=1.0 is fixed by the user example. Other values below are a reviewable balance proposal, not accepted requirements. Existing political/economic focus bonuses remain separate additive layers unless user explicitly replaces them. No tier-bonus double stacking.

| Faction | Proposed modifier | Proposed C at100% support and influence | At50% support &50% influence |
|---|---|---:|---:|
| Social democrats/pro | consumer_goods_factor | -0.20 | -0.05 (-5% relative consumer-goods factor, NOT -5 percentage points of factory allocation) |
| Social democrats/pro | production_speed_buildings_factor | 0.25 | +6.25% |
| Democrats/neo | political_power_gain (flat daily PP) | 1.0 | +0.25 PP/day |
| Democrats/neo | stability_factor | 0.20 | +5% stability modifier |
| Conservatives/con | business_value_factor | 0.25 | +6.25% business output factor |
| Conservatives/con | local_resources_factor | 1.0 | +25% resources (user example) |
| Innovationists/ino | industrial_capacity_factory | 0.25 | +6.25% factory output |
| Innovationists/ino | research_speed_factor | 0.20 | +5% research speed |

Unit evidence: installed LRD localisation/simp_chinese/TFR_custom_modifiers_l_simp_chinese.yml names business_value_factor as 商业产值系数 and income_growth_factor as 月度收入增长. These are NOT the same mechanic. User said 商业增长; confirm intended business-output factor vs monthly income growth before binding. Similarly daily PP gain and PP percentage are distinct; proposal uses daily flat gain, not a percentage. No dockyard bonus requested; do not add one automatically.

If influence stays zero-sum, all four factions cannot reach their full C simultaneously. If influence becomes independent, all four maxima can coexist; evaluate combined consumer goods/PP/research caps accordingly. Do not assume every C should equal1 just because resource C is1.

## Pure arithmetic examples for future source-executed tests
- resource: .5*.5*1=.25
- no support or no influence:0
- support.5/influence.40->.45: resource.20->.225
- support2/influence2 clamped: resource1.0
- negative inputs clamped0

Testing the arithmetic table alone is not a mod test. Actual helper-script extraction/evaluation and runtime modifier attachment must be verified after implementation.
