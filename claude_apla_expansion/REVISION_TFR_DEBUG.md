# TFR-only 与开局 DEBUG 修订交接

## 用户确认的目标
- 只支持 The Fire Rises 本体，不依赖潜龙，不用潜龙内置的旧 TFR 来填补引用。
- 开局人类玩家就能看到 DEBUG 决议栏；不需要控制台、等待自然内战或先手动切 APA。
- 用户最新要求先把工作完成：使用当前开放的 DeepSeek Flash 路由，不再等待新版型号；仍禁止 Pro。
- 截止：北京时间 2026-12-23 00:00 前。

## 恢复前已核实的半完成状态（历史快照；本轮正在修订）
- [内部描述符](<E:/documents/Paradox Interactive/Hearts of Iron IV/mod/claude_apla_expansion/descriptor.mod>) 已只剩 The Fire Rises。
- [顶层描述符](<E:/documents/Paradox Interactive/Hearts of Iron IV/mod/claude_apla_expansion.mod>) 仍有潜龙依赖。两者尚未同步，不能视为改造完成。
- 本次检查尚无 debug 命名的实现文件；上一版压缩包仍是旧目标，不作为新版交付。
- 全部源码/资源/验证器仍需只基于本体＋TFR＋本扩展重新核对，不能只删依赖文本。

## 当前状态（QA 随后核对；上面的恢复前快照仅作历史）
- 两个 descriptor 现已同步为 version `0.2.0-tfr-debug`，依赖只留 `The Fire Rises`；顶层绝对 path 仍按本机写入。
- DEBUG 模块已落盘：`claude_apla_debug_*` 类别、3 个 cost-0 决议、确认/取消事件、受控 `on_daily_APA` 回调、双语 loc 和独立只读校验器；2020 美国新开局人类可见可点，不用控制台。QA 的跨模块 DEBUG 合同和 fake-LRD 负向 fixture 已接入。
- QA 已删除现有验证器的 LRD 根/回退，ART_MANIFEST 与当前 README/TASK_PLAN/INTEGRATION_TESTS 改为 Base+TFR+本扩展；静态结果见 `docs/INTEGRATION_TESTS.md` §8。
- **无 engine PASS；全项目 final gate 与新包仍待主代理 GO。** 旧包不覆盖。

## DEBUG 的最低验收合同
1. 默认开局可见，cost=0、AI 不会用，不依赖美国内战标志才出现。
2. 改地图或切玩家前有明确的游戏内确认，标记仅用于新的测试存档；没点入口时正常流程保持原样。
3. 至少能进入第一幕合作测试，以及直接准备统一后听证／真实接管／6+6测试；无需正常打到内战或统一加州。
4. 先核实 TFR 的合法初始化链，再选择立即准备内战/APA片段或隔离 fixture。不得盲调不明事件顺序；重复点击不得重复初始化。
5. 可跳过测试前提，但要清楚标为受控场景；继续走真实接管与核心圈入口，不伪造 completed 旗标冒充自然路线证据。
6. 通过静态检查仍不等于游戏中显示或可玩；新档引擎证据仍单列待测。

## 当前执行策略
用户说明已补充 token，并要求不再纠结新模型、先完成工作。本轮使用已开放的 deepseek-flash，分别委派运行兼容、DEBUG 实现与独立验证；不调用 Pro，不改模型授权，不读取密钥。此前失败可能留下部分改动，因此各实现者须读当前文件再编辑。不得把上面的历史快照或旧包当成新版完成证据。

恢复后先读现有文件再改，保留旧测试包；新版另用 claude-apla-tfr-debug-prototype.zip。
