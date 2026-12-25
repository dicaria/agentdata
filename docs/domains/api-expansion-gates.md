# API 扩容闸门与域轴裁定（api-expansion-gates）

> **性质**：域治理配套册——两轮外部对辩（claude×codex，2026-10-29，简报 `tmp/probe-interface/codex-domain-debate-r{1,2}.*`）收敛的裁定落档。路线册（`docs/research/领域数据源调研/api-expansion-roadmap.md`）的 §六/§〇b 修订以本册为准绳。
> **读者**：实现会话（收割批+域面）、调研会话（新源立册）。
> **立册**：2026-10-29。

## 一、域轴：统一域码，能力分叉

- **唯一域码真源** = `docs/domains/registry.json`（v2，closed 七域：company/healthcare/esg/legal/procurement/research/security）。「5 域封闭」旧表述作废。
- 域码同时管语料轴（record_kind 归属/域通道）与 SDK 轴（包名/CLI 第一段），但**域存在 ≠ 有实时包 ≠ 每源双通道**。
- 每源两属性登记（落路线§〇b 台账两列，不建第五处真源）：
  - `delivery` = `corpus | realtime | both`
  - `source_mode` = `api | bulk | html`
- SLA/新鲜度不单列：并入状态词+快照日期+实时面测试证据。

## 二、双通道收口（修正路线§〇.4 单管线画法）

- **纯 bulk 无查询 API 的源**：只落语料 `record_kind`（qtype 登记+DoD 见§四），**零新 CLI 面**。
- **双通道源**（上游有活 API 且过§三门）：语料批与实时面**独立交付、独立排期、独立验收**——互不阻塞发布门。
- 「SDK 面六处登记」闸门只适用实时面；语料落库走 qtype/域文档登记。
- 已有实时面与路线行重叠的（gleif/ted/dgcomp/climatetrace）：拆三动作——复用已有面 / 新增 corpus 收割 / 修订元数据，不重开面。

## 三、实时面准入七门（新增面逐条过，缺一即拒）

1. 上游结构化 API（JSON/XML 契约稳定），参数范围可文档化且可本地预校验；
2. keyless 无账号墙（2026-10-19 裁定复述）；
3. 可限流：有官方 rate 数字，或可观察 429/Retry-After 自适应；
4. 分页闭式可复现（cursor 或 offset+limit，墙文档化）；
5. verify 探针可钉（离线形状断言+活面一发+限流钉入 test_rate_compliance）；
6. 许可明确允许自动化+存储+再分发（不明确即拒）——**只对新面 prospective 生效，不回溯存量 50 面**（2026-10-29 实现方裁并）；
7. 稳定标识+错误语义可验证（记录 ID/版本戳、4xx/5xx 可区分）。

**HTML 抓取族默认不过门**（JFTC/KFTC/IN CCI/SG ACRA/FCC/ACCC/FERC 等）：一律 corpus 快照批收（留采集时间/覆盖/解析器版本/失败率）；「网页可抓」不构成豁免——唯官方机器可读稳定端点+明确许可+可测试分页契约才逐源过闸。

## 四、语料 record_kind「可查询产品」DoD 七条（对接 staging 五型，零新 schema）

1. qtype/record_kind 登记：名称+所属域+来源+schema/version 语义；
2. 稳定主键+来源记录标识+去重/更新规则（重复收割幂等 promote）；
3. 最小可查询字段：record_kind/主键/来源/时间快照/核心过滤字段；
4. 接通用 search/read：record_kind 过滤+cursor 分页+level 分层可用；
5. facets/过滤字段配置+空结果/非法过滤/跨 kind 行为验证；
6. 查询索引+单页上限+默认排序+cursor 稳定性写明；
7. 端到端样本测试（harvest→staging→promote→search/read）+快照日期/覆盖/版本变化登记。

## 五、归位裁定（细目）

- **grants**：CORDIS 主归 research（研发·论文·科研机构语义）；company 只消费派生关联视图（公司↔项目↔资助边）。EU FTS 主归 esg（公共资金/补贴口径）。
- **跨域通则**：主记录唯一归属+派生关系多域消费；原始记录不复制为多域主数据。
- **双补贴边消歧**（EU FTS×CORDIS 同一受益企业）：规范化 VAT（国别前缀+时效校验）优先 → PIC↔VAT 受控映射（记映射版本）次之 → 置信度记账，低置信标 `ambiguous` 不自动并。
- **reference（宏观/参考码/贸易流）**：横切 namespace，**不是第八域**、不进 registry；Eurostat/WDI/Comext 虽 keyless 活 API 但用户查参考值非企业——P2 有首个交付面后再锁 CLI 形态（决策门：`agentdata reference <dataset>` 型与两段式约定对齐性比较）。
- **procurement**：域已注册。P0 只收语料（DoD 验收）；PNCP/SECOP 实时面 = 0.3.x 独立准入批（过§三门后立 `agentdata/procurement/` 第七包——根 cli.py 域元组+文档散文为仅有的枚举点，已实证机械）。OCP 镜像族（MX/UY/PY）永不实时面。

## 六、路线册修订指令（待其进 main 后照改）

1. §〇b 台账加 `delivery`/`source_mode` 两列并回填既有行；PNCP/SECOP 标 `both`+「realtime=0.3.x 独立准入批」注。
2. §〇b 加「状态与新鲜度」注记规约（快照日期/覆盖期/最近验证写既有字段）。
3. §六「维持 5 域封闭」历史化，改引 registry v2 七域；reference 写明横切 namespace 定性。
4. §六或新节写入本册§三（七门+HTML 默认 corpus）与§二（双通道独立交付）。
5. 新增「record_kind 可查询产品 DoD」段=本册§四。
6. 新增「跨域实体关联与补贴消歧」段=本册§五。
7. P2 段：reference CLI 只记 namespace 原则+「首个交付面后锁形态」决策门。

## 变更日志

- 2026-10-29：立册——两轮对辩收敛（R1 独立立场/R2 六分歧逼折中）；实现方裁并两处：许可门 prospective-only、HTML 门默认 corpus 严格例外。
