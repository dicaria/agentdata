# healthcare 域 API 合流方案（omnihub 服务轨 × enrichment 第三方轨）

> 状态：设计稿 v1（2026-10-19 立项——方案化用户当日裁定：「只考虑用户使用，是不是可以一致？他做的查我们的数据需要访问我们服务器，我们第三方是封装的，但 rate limit 这些控制都是有的」；待用户审定后分阶段落地）
> 文档类：主题设计稿（`<domain>-<topic>-design.md`，域文档三类约定之一）
> 前读：[healthcare-api.md](healthcare-api.md) §1-§8（lead-discovery 检索契约）+ §9（omnihub v2.3 实装登记——其开头定位声明预留「两轨合流与否属后续拍板项」，**本稿即该拍板的设计面**）；[api.md](api.md) §8-§9（P2 网关 + enrichment 跨域契约，在 feat/three-co-baseline-in-git）；[healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md)（provider 卡与 BYOK 否决案）。

## 1. 问题：用户视角的两面割裂

合流对象是**已上线的两个面**（不含 §1-§8 检索契约，见 §5.4 边界）：

| 用户可感知维度 | omnihub 读面（healthcare-api.md §9.3/§9.5） | enrichment 动词（api.md §9，网关已载） |
|---|---|---|
| 入口 | MCP（OAuth 浏览器授权）/ HTTP GET | SDK（pip install）/ CLI / 公网网关 POST |
| 鉴权 | subject JWT / MCP OAuth | **零凭证**（keyless local，api.md §9.1 三承诺） |
| 形态 | 资源型：GET + 查询参数 + 游标，信封 `{items, limit, next_cursor}` | 动词型：`resolve/evidence/trials/label`，信封 `rows[] + source{}` |
| 数据 | 库内快照（omnihub_db，Σ≈2,146 行按用例精灌） | 第三方实时 + 我方缓存 |
| 新鲜度语义 | `observed_at`（落库时刻，无担保陈旧度） | `from_cache` + **TTL 担保**（「结果最多陈旧多久」） |
| 执行出口 | 全走 omnihub 服务器 | local 走用户机器/网络出口 |
| 限流归属 | 服务端治理（**§9.1 未登记配额档——已知缺口，见 §3.4**） | SDK 内建礼貌档（锁默认=最高档，只可下调）+ 缓存 TTL |

**用户不关心「这行数据是库内还是第三方实时」**——只关心问医疗域问题时从任一入口拿到一致形状的答案、一致的新鲜度声明、一致的错误语义。现状要装两套（MCP client + SDK）、学两套鉴权、记两套信封。

## 2. 合流三原则（不发明新机制，只做登记归位）

### 2.1 execution 二分本来就是「谁的出口、谁的配额」的形式化

api.md §9.2 已裁定的 `execution:"local"|"hosted"` 语义表恰好覆盖两面：

| | omnihub 读面 | enrichment local | enrichment hosted（未来 keyed 工具） |
|---|---|---|---|
| 归位 | **= hosted 的一种**（backend=omnihub_db，我方出口、我方服务治理） | 用户出口，「限流是用户自身」，SDK 礼貌档 | 我方中心桶，429 `rate_limited` |

即：omnihub 读面不需要改造，只需**按 enrichment 契约的 execution 语义登记**——用户看到的限流故事统一为「execution 字段声明谁的出口=谁的配额」，不再有两套心智模型。

### 2.2 行形统一：source 字段组跨面同构

语料行（api.md §8.2）、enrichment 行（§9.3）、omnihub 行（§9.3 信封）三者收敛到同一字段组（差异只在取值，不在形状）：

```
source = { source|provider,            // 库内源 id 或第三方 provider 枚举
           execution: local|hosted,    // 谁的出口（=谁的配额）
           backend: db|staging|omnihub_db,   // 存在哪（cache 不是 backend，对辩既定）
           from_cache?,                // enrichment 行缓存命中标注
           observed_at | fetched_at }  // 快照时刻 | 实时取数时刻
```

新鲜度两义并存且**同字段组可判**：库内行 `observed_at` 无担保陈旧度、实时行 TTL 进能力表按 provider+op 逐条声明——两者在同一 docs 页面并排呈现（§6），用户按需选用。

### 2.3 docs-as-code 单真源：文档站已落地，合流只是「把第二个真源接进来」

`site/docs-app`（169a5b9，feat/three-co-baseline-in-git）已落地：Rspress 1.47.2 + Scalar vendored，参考表全部生成不手抄——能力矩阵页由 `service/shared/gateway/capabilities.mjs`（CAPABILITIES 单真源）经 `gen/capabilities.mjs` 渲染，`openapi.yaml` 由 `docs/domains/registry.json` 生成。**合流的发布层动作 = 把 omnihub 读面登记进同一单真源链**（§6），不是再建一个文档入口。

## 3. 统一契约层（用户可见的一致性交付物）

### 3.1 行形与信封

- omnihub 行追加 `source` 字段组（backend=`omnihub_db`、execution=`hosted`、observed_at=updated_at 透出）；typed 列与 `raw` 溯源不动。
- 信封不强行归一：`{items,limit,next_cursor}`（资源型）与 `{rows,facets,next_cursor}`（动词型）**语义同为游标分页，字段名差异在 docs 站两个 tag 组里并排声明**即可——强行改信封是破坏性变更，收益仅 aesthetic（对辩预判：不做）。

### 3.2 错误码并闭集

omnihub 读面错误并入 api.md §8.3 闭集口径：429 恒为我方 `rate_limited`（hosted 桶）、上游不可达 502 `thirdparty_upstream_unavailable`、auto 两头不可达 503 `capability_unavailable`——**enrichment 四码（§9.4）已经为此设计好，omnihub 侧对码即可**。

### 3.3 新鲜度声明对齐

- omnihub `aggregate/timelines` 兼作数据新鲜度巡检面（§9.6 已有）——docs 能力矩阵页给每个 omnihub 端点配 `latest observed_at`（从此端点取），与 enrichment 行的 TTL 并排。
- trials 双面分工进工具 description 与 docs（§5.4）。

### 3.4 omnihub 侧补登记配额档（已知缺口修复）

§9.1 只登记了 subject JWT，无配额声明。hosted 语义要求：每 subject 限档（对齐网关 60 req/min 桶口径或另定）、429 `rate_limited` + `Retry-After`、docs 站登记——此项与合流无关也该补，属**顺手前置**。

## 4. 面级合流动作（纯加法，不动两面上线行为）

### 4.1 MCP 面：enrichment 四动词注册进 omnihub MCP

- omnihub MCP 现行 `{c}.healthcare.<资源>.<op>`（国家面前缀）+ `import.healthcare.*`；enrichment 动词为跨法域能力轴 → 命名**不带国家前缀**：`healthcare.resolve` / `healthcare.evidence` / `healthcare.trials` / `healthcare.label`（与 `cn.healthcare.trials.list` 快照面不撞名；`healthcare.*` 无前缀命名空间现空置，仅 `import.*` 与旧名对 `drug.approval.*` 占位）。
- 工具 description 必须声明轴语义：「实时富集（TTL 见能力表）」vs 国家面工具的「库内快照」——这是 agent 选面的唯一依据。
- MCP 侧这些动词 = hosted 执行（走网关或 omnihub 内嵌 enrichment 客户端，二选一由 omnihub 侧实现定，**对外行为无差**）。

### 4.2 SDK 面：agentdata 加库内读面包（hosted client）

- SDK 新增 omnihub 读面方法（打 omnihub HTTP，subject 凭证由用户侧配置或 PAT 复用——鉴权统一见 §4.3）；响应按 §3.1 行形包装。
- `execution:"auto"` 路由规则扩展（文档化，不静默改道，api.md §9.2 既定风格）：库内有的走 hosted 读面、增量/新鲜问题走 local enrichment、`trials` 按新鲜度需求择面。

### 4.3 鉴权分层表（docs 站发布，一张表讲完）

| 入口 | keyless local | hosted（omnihub 读面 / 网关检索 / enrichment hosted） |
|---|---|---|
| SDK | 无凭证（api.md §9.1 承诺不变） | PAT / subject 凭证 |
| MCP | ——（MCP 动词全 hosted） | MCP OAuth（omnihub 现行）或 PAT |

BYOK 否决案不翻案：local 全家（rxnav/epmc/gudid/ctgov/dailymed/gleif）全 keyless。

### 4.4 trials 双面 = 特性而非冲突

- `cn|us.healthcare.trials.list/get`：库内快照（us/clinicaltrials 源，全量可翻页、可聚合）。
- `healthcare.trials` 动词：CT.gov v2 实时面（TTL 7 天担保，新鲜单查/增量）。
- docs 与工具 description 双声明；**不合并**（合并=拿快照的翻页性换实时的担保度，两头受损）。

### 4.5 不合流清单（防范围蔓延）

- **导入面**（`import.healthcare.*`、POST /v1/import/*）：管理员能力，不进 SDK、不进用户 docs 站能力矩阵。
- **检索契约三动词**（api.md §1-§8：search/read/screen + Filter DSL + T 层）：与 omnihub 资源型读面的范式合流（或网关吸收 omnihub 端点）是**独立拍板项**，本稿不含——healthcare-api.md §9 定位声明的诚实边界维持。
- **旧名对**（`drug.approval.search/get`）：六个月窗口撤除计划照旧。

## 5. 前置件与随行件

| 序 | 项 | 性质 | 说明 |
|---|---|---|---|
| ① | **label 红线裁定** | **唯一硬前置** | MCP 挂 `healthcare.label` = 把 DailyMed 说明书元数据面暴露给 MCP 全体用户 = 放大「对外提供」面（healthcare.md §11-2 备案义务红线触发口径「进 staging 并向外提供药品信息」）。裁定前 label 动词**不注册** MCP，SDK/网关面维持现状（Wave 1 已落地、未放量）。 |
| ② | qtype 映射表初稿 | 随行 | enrichment 行回填库内时的 qtype 语义对齐（approval/clearance/nrdl/… 与动词产出的事实类型对照），初稿随 Phase 1 出。 |
| ③ | RxCUI/ATC 补列 omnihub | 随行（可后置） | fact_approval_row/fact_pricing_row 加 rxcui/atc 列（或 subject_identifier 式旁表），使 enrichment 归一键可回写库——合流的增值闭环，但非用户可见一致性的依赖项。 |
| ④ | omnihub 配额档登记 | 顺手前置 | §3.4。 |

## 6. docs 子站落点（发布层，已落地基建上做增量）

现状（169a5b9，feat/three-co-baseline-in-git）：`site/docs-app` = Rspress 1.47.2 + Scalar `@scalar/api-reference` 1.74.0 vendored；生成链 `capabilities.mjs`（单真源）→ `gen/capabilities.mjs` → 能力矩阵页，`registry.json` → `gen/openapi.mjs` → `openapi.yaml` → Scalar 单页。

合流增量（**接入第二真源，不建第二入口**）：

| 动作 | 落点 | 真源 |
|---|---|---|
| omnihub 读面 7 端点进 openapi.yaml（新 tag 组 `healthcare-serving`） | `gen/openapi.mjs` 扩展 | omnihub 侧路由表（`/v1/{c}/*`）导出的机器可读清单——**omnihub 侧需出 openapi fragment**（对接件，唯一跨仓依赖） |
| CAPABILITIES 表增 hosted 行（domain/capability/provider=`omnihub_db`/execution=hosted/TTL=—快照/端点引用） | `capabilities.mjs` 扩展 | 同上 fragment |
| 新手写页 `src/serving.md`：两面选型指南（快照 vs 实时、双面 trials、鉴权分层表 §4.3、新鲜度声明 §3.3） | docs-app 手写页 | 本文 §3-§4 |
| api.md §12 更新 | 文档修订 | §12 现行「选型未实施（VitePress/Starlight 候选）」已被实装推翻 → 改记 Rspress+Scalar 已落地实况（随 feat/three-co-baseline-in-git 合入 main 时一并修） |

## 7. 分阶段落地与验收

| Phase | 内容 | 验收 |
|---|---|---|
| **0 前置** | label 红线裁定（用户）；omnihub 配额档登记；qtype 映射表初稿 | 裁定记录进 healthcare.md changelog；429 带 Retry-After 实测 |
| **1 登记合流**（纯文档+登记，不动服务） | §3.1 行形登记进两份 api 文档；omnihub openapi fragment 出件；CAPABILITIES 增 hosted 行；api.md §12 修订 | docs 站构建后两面同站可查、能力矩阵含 hosted 行；`site/check.mjs` 过 |
| **2 面合流**（服务增量） | MCP 注册 `healthcare.{resolve,evidence,trials,label}`（label 视 Phase 0 裁定）；SDK 加 omnihub 读面 client + auto 路由扩展 | 同一问题从 MCP 与 SDK 两入口取数，行形/错误码/新鲜度声明一致；trials 双面 description 各自声明 |
| **3 检索契约并入**（独立拍板项，非本稿承诺） | 三动词/Filter DSL 与 omnihub 资源面的范式合流评估 | —— |

## 8. 与既有裁定的关系（防翻案索引）

- **BYOK 否决案**（2026-10-16，thirdparty-design §1）：local 全家 keyless，本稿不触碰。
- **cache 不是 backend**（api.md §9.3 对辩裁定）：§2.2 行形沿用。
- **三动词唯一操作模型**（api.md §1，2026-10-13 codex/agy 对辩）：enrichment 是能力轴不是第四动词；本稿同理不把 omnihub 资源面塞进三动词。
- **429 恒为我方桶**（api.md §9.4）：§3.2 沿用。
- **healthcare-api.md §9 定位声明**「两轨范式分轨」：本稿合流的是**用户可见一致性层**（行形/错误/新鲜度/docs/入口），范式层（资源型 vs 动词型）维持分轨——Phase 3 才议。

## 9. company 域同构扩展（机制跨域，登记现状各异）

合流三原则（§2）是机制层裁定，天然跨域——api.md §9 enrichment 契约本就标「跨域契约」；CAPABILITIES 表也已含 company 行（`resolve kind=lei` / gleif / local）。company 不需要第二份合流方案，只需要**补齐两侧登记**：

| 轨 | company 现状（2026-10-19） | 缺口 |
|---|---|---|
| 检索契约 | [company-api.md](company-api.md) §1-§9 完整（record_kinds company/qualification/disclosure_document；read 三层 / screen 六态）；P1 引擎全功能适配器 | —— |
| 第三方 enrichment | [company-thirdparty-api-design.md](company-thirdparty-api-design.md) 草案 v1（2026-10-19 入 main，11 卡：GLEIF 家族 / EDGAR FTS / USAspending / FDIC BankFind 四 P0） | 卡片→SDK 能力落地后逐行进 CAPABILITIES（现仅 lei 1 行） |
| omnihub 资源面 | MCP tools/list 112 工具**含 company/dealcenter**，但 healthcare-api.md §9 只登记了 healthcare 子域——company/dealcenter 面**未盘点未登记** | 盘点 → openapi fragment + CAPABILITIES hosted 行 + docs 站 tag 组 |

**company 增量动作**（并入 §7 同 Phase 批次，不另立 Phase）：

1. **Phase 1 增项**：盘点 omnihub company/dealcenter 面（端点/表/信封/过滤参数），产出第二份 openapi fragment；`dealcenter` 归域判定待盘点后按 api.md §7.4 域类型登记判据定（company 子资源 or 独立域）。
2. **Phase 2 增项**：docs 站 company tag 组（`gen/company.mjs` 数字对账基建已在，词表真源同 company.md §9）；MCP 注册 / SDK hosted client 同批带 company（若 omnihub 面就绪）。
3. **红线预检**：company 册 §5 划转/排除记录（OpenSanctions CC BY-NC 等许可阻塞）在 MCP 暴露前过一遍——healthcare label 红线（§5①）的同构问题，逐域注册时**每域一查**。

## 10. 竞品借鉴（2026-10-19 评估，7 点分诊）

对竞品 API（deepxiv 类）领先项逐条分诊——**5 采纳、1 缓、1 方向既定**；全部是契约/生成器层小改动，无一触及两轨合流架构，落点并入 §7 Phase 批次：

| # | 竞品能力 | 裁定 | 落点与说明 | Phase |
|---|---|---|---|---|
| 1 | **每域一 Skill**（agent 先读再调；自描述生成的单页 md） | **采纳**（性价比最高） | docs-app 增 `gen/skill.mjs`：domain-spec.json + CAPABILITIES + omnihub fragment → `skill-<domain>.md` 单页；`llms.txt` 从一行链接升级为逐域 Skill 索引——生成器基建全在，纯新增一个 gen | 2 |
| 2 | **独立 facets 端点**（`GET /facets?field=`，agent never guesses） | **采纳** | 设计早已有（api.md §3：facets 为 search 参数 + GET 别名「至多作 P2 缓存别名」），网关**未实装**——补 `GET /v1/{domain}/facets`（无条件全字段分布 + 缓存 + `?field=` 单列）。鉴权维持 Bearer PAT 不单开免 key：网关边缘统一令牌桶是防滥用底座，分布面属读放大端点更不能裸奔——竞品「免 key」让位于统一鉴权 | 2 |
| 3 | **403 带 remediation**（`details.grant/alternative/how`——错误告诉你怎么办） | **采纳** | api.md §8.3 错误信封加可选 `remediation{grant?, alternative?, how?}`：`forbidden`→grant（缺哪个域的 token 授权）、`capability_unavailable`→alternative（提示 local 执行路径）、`personal_data_redacted`→how（合规替代口径）。SDK errors.py 与网关同码表同源（§8.3 两壳不漂移纪律不变） | 2 |
| 4 | **Playground 内嵌每页**（浏览器直调/流式事件查看器） | **缓**（需真 API） | Scalar try-it 需 live 服务 + CORS；网关公网开服后进 api.md docs 发布章 backlog 评估，现阶段做不了不硬做 | 3 |
| 5 | **工效学三件**：批量 read（50 ids）/ `format=json\|md\|html` / meta(latency_ms, cached) | **采纳（分化）** | 批量 read：`read` 的 target 改受数组 ≤50（screen 管匹配、批量 read 管已知取件，二者互补）；`format=md` 采纳（agent 友好渲染器，html 缓）；meta **大半已有**——`latency_ms` 仅诊断可选（api.md §9.5 既定）、`from_cache` 已在 source 行形，delta 只是可选顶层 `meta` 载荷归拢 | 2-3 |
| 6 | **CLI 自描述子命令**（竞品 `fa spec <domain>` 直打印） | **采纳** | SDK 加 `agentdata spec <domain>`：打印 domain-spec + 能力表 + 错误闭集——与网关 `/v1/domains` 自描述、docs-app 生成器**同一真源输出**（单真源纪律不破） | 2 |
| 7 | **中英双语**（EN 主 + ZH 派生，`/zh/` 路由，连 playground 字符串都成对） | **方向既定、实施缓** | 2026-10-19 已裁「API 层英文真源」路线——竞品上线实证该路线行业可行；Rspress 原生 i18n，docs-app `/zh/` 派生进文档站二阶段 | 3 |

## 变更日志

- 2026-10-19（二）：**增 §9 company 域同构扩展**（机制跨域沿用、缺口=omnihub company/dealcenter 面未盘点登记；三增量动作并入既有 Phase，红线预检每域一查）+ **§10 竞品借鉴 7 点分诊**（5 采纳 1 缓 1 方向既定：per-domain Skill / facets 独立端点 / 403 remediation / 批量 read+format=md / CLI spec 子命令进 Phase 2；playground 缓至网关公网后；双语方向既定实施缓）。同日实况修正：MR !45 已合 main；`feat/three-co-baseline-in-git` 整条实现线（SDK 0.1.2 / 网关 / docs 子站 / enrichment 六能力 / api.md §9）此前**从未推送远端**，本日已备份推送；company 第三方册（11 卡）同日入 main。
- 2026-10-19：立稿 v1。方案化当日用户裁定（只考虑用户使用，两面可一致；rate limit 两侧都有=execution 语义归位）。确立三原则（execution 登记归位 / source 行形同构 / docs 单真源接入）、四项面级动作（MCP 四动词注册、SDK hosted client、鉴权分层表、trials 双面特性化）、label 红线为唯一硬前置、Phase 0-3 分阶段；docs 子站落点按已落地实况（Rspress+Scalar+CAPABILITIES）设计为「接入第二真源」。
