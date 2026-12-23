# Claude: Temporary Authority（HOI4 · The Fire Rises 专用原型）

> [0.3.0 Alpha 更新、统一验收和安装说明](docs/ALPHA_030.md) · 下方保留早期开发记录。

> **当前状态：TFR-only 原型，尚未做引擎实机验收；本轮 scoped 静态检查已做。用户自行实机测试，未在引擎验证；已存在静态结果仅记录快照。** `in_game_verified = false`。静态检查不能证明事件/scope、读档、GUI 或接管继承。  
> 唯一支持对象：**Base game + The Fire Rises (TFR) + 本扩展**。当前安装核验：Base `1.20.2.1`（launcher-settings），TFR `1.0.9.1c`，TFR 自己的 `supported_version = "1.19.*"`。这是真实的声明不一致，**未做兼容性实机验证**，不能称为“只是描述符滞后”。  
> 当前代码与验证只按 Base + TFR + 本扩展书写；非 TFR 的旧依赖记录已退出当前验证路径。

## 这是什么

- 面向 **The Fire Rises** 的单机子模组。玩家在 APA 内经历第一阶段；满足当前 TFR 的加州统一条件与授权门槛后，召开连续性授权听证，**玩家明确切换到真实后继国家 CLD**（Claude: Temporary Authority）。CLD 中玩家使用正常国策槽，Claude 的 6 个后台核心圈国策自行推进（另有 6 个玩家国策，6+6 双轨）。
- 本 mod 的 “Claude” 是 **CPU 内脚本化角色**，不是联网大模型服务，也不代表 Anthropic 代表团。
- **未付费出图、未上传素材、未安装图像 MCP。** 自由 GFX/原图绑定已交付，合法 Base/TFR 复用按 [docs/ART_MANIFEST.json](docs/ART_MANIFEST.json) 的 `approved_reuse` 交叉核对；每条都写明 `definition_root` 与 `texture_root`（TFR 或 BASE），由验证器按真实 .gfx→texture 解析。合法复用不等于占位美术。

## 依赖与启用（两模组 playset）

- **只启用两件：The Fire Rises + Claude: Temporary Authority（本扩展）**。加载顺序：TFR → 本扩展。
- 不加入旧工程、其他 submod 或其他上游整合包；本扩展不读取、不验证、不回退到 TFR 以外的模组。即使本机安装了别的东西，也不在 playset/验证范围内。
- 本扩展**未自动启用**，不修改 launcher、playset 或 dlc_load；请在启动器自建独立 playset。
- 顶层 `.mod` 的 `path=` 写死为本机绝对路径；换机器/移动文件夹后必须手工改成本机路径。**不宣称跨机开箱兼容。**
- TFR 自己的 `replace_path` 会覆盖多个 common/events 目录；本扩展逻辑只在 TFR + 本扩展需要覆盖的地方追加，不修改 base/TFR 源文件。

## 开局 DEBUG 测试：点按钮，不用控制台

仅限**新建测试存档**。正常不点 DEBUG 时，本类别不会自动改世界；DEBUG 回调只有确认后才设置 pending 旗标，未确认/取消时不运行。

1. 进游戏，选 **2020 美国新开局**，打开决议页，找到类别 **“DEBUG——仅限 TFR 新测试档的测试夹具”**（英文 “DEBUG — TFR-only test fixtures”）。无需先打美国内战、无需切 APA、无需开控制台。
2. **按钮 A：“DEBUG：一键开始 APA 第一阶段合作测试 / Start the APA Phase-1 cooperation test”**  
   点击 → 在确认事件里点 **确认**（取消不改世界）→ 游戏排入 TFR 真实的 `usa.5`，并保留它自己的约 4 天后 `usa.6`；等待约 4 个游戏日，期间 debug 按钮隐藏。TFR 创建/切换到 APA 后，debug 专用每日回调触发真实 USC `usa.104` 战争链和真实 `claude_apla.1` 开场。需要时直接推进时间，不必再点。
3. **按钮 B：“DEBUG：一键准备‘加州统一→听证→接管→核心圈’测试 / Prepare California victory → hearing → takeover → core-circle test”**  
   点击 → 确认 → 必要时先走 A 的同一 TFR 真实链；然后在 APA 拥有并控制州 941（萨克拉门托）时触发真实 `apla.22`，把 Claude 影响提高到至少 60，并记录台账/身份前置。**它停在真实听证之前**，不设置接管完成旗标，不完成任何国策，不启动核心圈。若 941 未取得，安全中止并锁定本存档 B。
4. 之后由玩家自己点击真实决议 **“召开连续性授权听证 / Convene the Continuity Authorization Hearing”** 并确认；真实接管事件创建 CLD，随后启动真实核心圈。**CLD 不继承** APA 未花掉的政治点、储备人力、未完成科研/生产队列、自建师模板或装备改型。
5. **按钮 North：“DEBUG：准备 North 前置条件（仅 CLD） / Prepare North prerequisites (CLD only)”**  
   仅 CLD 显示；确认后只给两个 North 前置旗标（风险评估、军队誓约），不启动 North、不宣战、不完成国策。仍需点击真实 North 启动决议并走它自己的确认链。

确认/取消事件、防重入和“确认前无世界变更”的静态合同在 [docs/INTERFACES.json](docs/INTERFACES.json) 的 `debug_contract`；逐按钮说明与验证边界见 [docs/DEBUG_TESTING.md](docs/DEBUG_TESTING.md)。这些是**受控夹具**：不证明自然 USCW、自然加州统一或自然接管；所有实际世界变化、切国、事件时序、动画/UI 仍待实机。

## 正常游玩门槛（当前脚本概览）

- **第一阶段**：APA 的开场事件、4 条决议、影响力变量 `claude_apla_influence_var`（0..100）；身份事件 `claude_apla.3` 需影响 ≥ 50（并已开启合作、已公开台账）。
- **第二阶段**：当前 TFR 的加州统一结果（真实 TFR 的 `apla.22` 设置 `APA_politics_unlocked_flag`）+ 台账/身份前置 + 影响 ≥ 60 + 人类控制 APA + CLD 尚不存在；由真实听证决议与接管效果进入 CLD。
- **6+6**：CLD 的 6 个玩家国策 + 6 个 Claude 后台核心圈国策；设计为并行，实际不打断玩家当前国策仍待实机。
- **北方入口**：风险评估 + 军队誓约 → 确认启动 → 14 天准备（期间可取消）；分层结算与取消运行时行为待实机。

## 已知原型限制（不要忽略）

- **正常战役范围**：支持从美国内战爆发起由人类控制 APA 的流程；DEBUG 入口只是新测试档的受控快捷路径，不是自然路线。旧“战后才进入/中途切入”流程仍不在正常范围、未测试、不保证。
- **继承缺口**：接管不保留 APA 的政治点数、预备人力、未完成科研/生产线队列、自定义师模板或装备改型；接管后重建 4 个通用模板，3 个上游 locked 模板行为未测。
- **全美后期边界**：切换到真实 CLD 后，TFR 对既有 TAG 的硬编码后期脚本可能识别不到 CLD；这是已知边界，不在已支持范围。
- **没有引擎/新建存档证据**：事件触发、scope、AI、仅人类一次、存读档、UI 布局、军团/装备/将领/科技/战争继承、North 分层结算等全部待实机；完整人工表见 [docs/INTEGRATION_TESTS.md](docs/INTEGRATION_TESTS.md)。
- **美术**：自有 GFX/绑定与合法 Base/TFR 复用均已静态交叉；实际画面、shine 动画、inlay 头像布局与渲染仍待实机，`in_game_verified = false`。

## 测试与存档

- **只使用新建测试存档**；不要碰主存档/封存档；测试前备份；两模组独立 playset。
- 当前验证命令、fixture 与已知缺口见 [docs/INTEGRATION_TESTS.md](docs/INTEGRATION_TESTS.md)。fixture 24 例只证明静态检查器能抓错；不是游戏行为证据。
- 最终全项目验证与打包由主代理在齐套后执行；本版尚未生成/覆盖交付 zip。新版目标包名 `claude-apla-tfr-debug-prototype.zip`，只含本扩展目录与它自己的顶层 `.mod`，不含存档、日志或旧 mod；旧包不覆盖。
