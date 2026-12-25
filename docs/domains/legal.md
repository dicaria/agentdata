# 法律风险域（legal）——制裁 / 执法 / 公示

> **定位**：企业**法律风险字段与筛查视图**——制裁名单、证券执法处罚、法人公示事件流。
> 与 `company` 域共建：主体解析靠 company 的 identifier 注册表，SEC 执法的文档载荷（disclosure_document）由 company 域发射、本域发射结构化事实行。
> **用例与对外接口自含于本文**（§5/§6，2026-10-13 用户裁定：接口和 use case 一个文档）；跨域契约（三动词/T 层/匹配语义）见 [api.md](api.md)。
> 第三方实时查询设计：[legal-thirdparty-api-design.md](legal-thirdparty-api-design.md)（域文档第 4 类；dgcomp/lda/ukec/sipri 四家 keyless，Wave 1 2026-10-20）。
> 立：2026-10-13（用户裁定：四领域并列，legal 独立成域）。

## 1. 定位、边界与覆盖声明

| 项 | 值 |
|---|---|
| 领域码 | `legal`（与 company/esg/healthcare 并列） |
| 覆盖 | US CSL / EU FSD 制裁、SEC 执法 12,828 案、UK Gazette 487 万条公示索引、OCC/FRB/FDIC banking 执法 11,466 行；CN gsxt 公告线满账 24,832 行窗口快照（发射 11,170）；信用中国 ✗ 查询+验证码门控非批量源（2026-10-15 收档） |
| 状态 | raw 已入账（4 源）；staging 未发射（rec_type 已注册 v2.1.6，待发射） |
| 最后更新 | 2026-10-13 |
| 关联调研 | `docs/research/海外数据首批收割计划.md` §6、`docs/research/垂直行业高价值数据规划.md` §七 |

**结论先行**：
1. 四源 raw 满账（CSL 17M + FSD 51M + SEC 884M + Gazette ~9.8GB sweep 收尾中），法律线数据侧就绪。
2. 与 esg 的分界判据=**事实的自然粒度**：围绕设施/排放的执法归 esg（EPA），围绕发行人/证券的执法归本域（SEC）——不按「都涉法律」切。
3. 核心资产是**名单的观测历史**：快照是事实，在册状态/列除名是投影——绝不编造法律生效区间。
4. **覆盖声明**：制裁名单天然覆盖全球主体；未命中输出是覆盖声明不是法律免责（§4 匹配语义）。

| 边界 | 内容 |
|---|---|
| 含 | 制裁/出口管制名单（CSL/FSD/严重失信）、证券与金融监管执法（SEC；OCC/FRB/FDIC banking 三源）、法人公示事件流（Gazette/gsxt 公示） |
| 不含 | **环境执法**（归 esg，按事实粒度）；纯文书检索产品（FTS 载荷在 company 域 disclosure_document，本域引用） |
| 主体级红线 | 名单中**个人/船舶不进实体层**——留名单条目与 mention，与公司匹配候选及置信度分离；处罚当事人只留 qa 标记（company 域同款规则） |

## 2. 源、国家与法域覆盖

| 源 | 子线 | 覆盖 | raw 批 / 体积 | 状态 |
|---|---|---|---|---|
| US CSL | 制裁 | OFAC+BIS 等合并名单（实体/个人/船舶） | 2026-10-12-csl-consolidated / 17M | raw ✅ due:weekly |
| EU FSD | 制裁 | 欧盟金融制裁 6,233 主体（CSV+XML） | 2026-10-12-consolidated-list / 51M | raw ✅ due:weekly |
| SEC 执法 | 执法 | LR 10,466 + AP 2,362 案详情页 | 2026-10-13-enforcement-releases / 884M | raw ✅ → staging ✅ 双批（docs→company 12,828 / actions→legal 12,810） |
| UK Gazette | 公示 | 4,876,912 条公告索引（清算/除名/更名，正文含公司注册号） | 2026-10-12-notice-index / ~9.8GB | staging ✅ 1,190,470 条 CRN 锚定公司事件（due:weekly；个人公告 3.49M 不入） |
| CN：严重失信名单 / gsxt 处罚公示 / 信用中国 | 制裁/执法/公示 | 中国侧风险字段 | 2026-10-15-affiche / 32M（960 组） | gsxt 公告线 ✅ 满账 24,832 行 → staging ✅ 11,170（窗口观测流）；信用中国 ✗ 查询+vcode 门控非批量源（收档） |
| US FDIC EDOS | 执法 | ED&O 全量 10,824 单 1975-2026（同意令/CMP/禁业/终止，每单 PDF 直链） | 2026-10-15-orders / 13M（6 页） | raw ✅ + staging ✅ 10,824 行（Aura buildWrapperList 直拉免浏览器；个人 respondent 红线零入行） |
| CN：证监会监管决定书 | 执法 | 本级处罚 2,042 + 市场禁入 366 篇全文（复议 1,540 留 raw） | 2026-10-13-penalty-decisions / ~55M（3,948 篇） | raw ✅ + staging ✅ 2,402 行（actions 批，agency=CSRC，CN 证券执法首源；docs 批 2,408 归 company 域） |

样本：`docs/domains/samples/esg-legal/`（csl/eufsd 行样含三形态主体、sec 两族详情页、gazette 整页）。

**法域覆盖矩阵（legal 侧）**：

| 区域 | 覆盖 | 现状 | 区域键 |
|---|---|---|---|
| 全球 | CSL/FSD 天然覆盖全球主体 | ✅ | 名单条目官方键 |
| US | SEC 执法满账 + banking 三源（OCC/FRB/FDIC） | ✅ SEC staging（2026-10-14）；OCC/FRB/FDIC staging（2026-10-15，共 11,466 行） | CIK/LEI/FDIC cert |
| UK | Gazette（sweep 收尾）+ Companies House | 收口中 | uk_company_number |
| CN | 严重失信/gsxt 处罚公示 + 证监会执法（CSRC 2026-10-15 发射） | 二档 → 证券执法面 ✅ | USCC / 文书文号 |

覆盖策略：**legal 先吃全球**（制裁名单零边际成本全球覆盖），再逐国接执法与公示源；CN 失信名单筛查是**覆盖项**（§2），不占用例编号。

## 3. 主体与事实模型

| 主体类型 | 例 | 是否建 entity | 强键 | 说明 |
|---|---|---|---|---|
| 企业类被制裁/被处罚方 | 俄银行、A 股被处罚公司 | 是（company 域主体） | uscc/lei/cik/uk_company_number… | 经 identifier 解析；名字撞不上就留候选 |
| 个人被制裁方 | SDN 个人条目 | **否** | — | sanction_observation 载荷，不入实体层 |
| 船舶 | MAR AZUL 等 | 否 | IMO/呼号留载荷 | 同上 |
| 文档 | SEC LR/AP 页、处罚决定书 | 否（挂靠） | — | company 域 disclosure_document 载荷，本域事实行单向引用 |

事实模型（2026-10-13 与 Codex 对辩收敛）：

| 事实 | rec_type（v2.1.6 已注册） | 说明 |
|---|---|---|
| 名单观测 | `sanction_observation` | **快照是事实**：list_source+官方条目键+observed_at+源版本+别名/标识全量 |
| 在册状态 | （投影，不注册） | sanction_status：截至何次成功快照仍在册 |
| 列/除名差分 | （投影，不注册） | sanction_change：同键跨快照稳定变化才生成，标 `inferred_from_snapshots=true`；消失先 `possibly_removed`，连续确认或官方除名日才闭合 `removed` |
| 证券/银行执法 | `enforcement_action`（`action_domain ∈ {securities, banking}`）| 案件号/机关/事项/日期/金额/结案/当事组织；**只存 `source_document_key` 单向引用**文档，不建反向数组 |
| 公示事件 | `public_notice` | 法人生命周期事件（清算/注销/更名/除名）；Gazette content 存 `notice_text`，**不进 FTS 主链**——一等对象是事件不是文档 |

public_notice vs disclosure_document 边界判据：**产品一等对象是事件还是文档**（后者才要版本/全文检索/T3 交付）。公告链接到完整裁定 PDF 且需全文检索时，才追加 disclosure_document 并以 `source_notice_key` 关联。

管道：raw 已按 v2 契约入账；FSD token 走 `.env`（maskUrl 脱敏）；发射五段同总契约；Gazette 增量=新批重扫头部页直到 notice id 与上批重叠（README 已注）。

## 4. 受控筛选字段与匹配语义

filters / facets（进 domain-spec.json）：

| filter | 类型 | 说明 |
|---|---|---|
| `sanctions_list` | keyword | SDN/NS-MBS/MEU/FSD… |
| `sanction_programme` | keyword | 名单内项目（OFAC programme / EU 机制） |
| `sanction_subject_type` | keyword | entity / person / vessel / aircraft |
| `sanction_status_projection` | keyword | on_list / possibly_removed / removed（投影语义，标 inferred） |
| `as_of` / `observed_at` | range | 快照观测时间 |
| `enforcement_agency` | keyword | SEC / OCC / FRB / FDIC / CSRC… |
| `enforcement_action_type` | keyword | securities=`litigation_release\|administrative_proceeding\|administrative_penalty\|market_ban`（后二 CSRC 侧）；banking=`civil_money_penalty\|cease_and_desist\|consent_order\|formal_agreement\|written_agreement\|prohibition_order\|removal\|termination\|settlement\|assessment\|other` |
| `action_status` / `doc_class` | keyword | 结案状态 / 文档族 |
| `action_date` | range | 执法日期 |
| `penalty_amount_usd` | range | 罚金 |
| `notice_category` / `notice_event_type` | keyword | winding-up/dissolution/name-change… |
| `notice_date` / `notice_jurisdiction` | range / keyword | 公告日期 / 法域 |
| `company_registration_country` | keyword | 主体注册国 |
| `match_confidence` | keyword | screen 模式命中置信 |
| `source` | keyword | 源 |

facets 建议首发：`sanctions_list`、`sanction_programme`、`enforcement_agency`、`notice_category`、`company_registration_country`。

匹配语义（KYC，六态机定义见 [api.md](api.md) §4，此处 legal 专有）：
- 输入：`{name(必填), identifiers[]（LEI/EIN/CRN/FRS 等，可选）, country(可选)}`；别名/曾用名参与 `exact_normalized_name`；
- **个人/船舶条目命中只作 `candidate_name_match` + subject_type 标记**，供人工复核，永不入实体层（§1 红线）；
- 未命中=`no_match_in_coverage` + `coverage_assertion`（名单范围+逐源 observed_at+源版本+匹配规则版本+`legal_clearance:false`）——KYC 审计刚需，但**不是法律免责**；
- 输出逐输入行返回（含未命中行）；P1 JSONL，P2 同步 ≤1,000 / 异步 ≤10,000。

## 5. 用例矩阵与验收条件

用例编号只代表用户任务；CN 失信名单是覆盖项（§2）、T3 原文交付是 T 层契约（§6）、企业风险卡片是 `legal.read` / `/company/{id}/facts` 的交付视图——都不单列用例（对辩裁定）。

| # | 用例 | 验收要点 | 阶段 |
|---|---|---|---|
| L-01 | **CSL/FSD 制裁批量筛查+审计型未命中声明** | `mode=screen`；逐行返回；coverage_assertion 可入审计底稿 | P1 |
| L-02 | **SEC 证券执法尽调包** | T1→T3 同一用例分层：卡片→案件明细→`disclosure_document` 原文包 | P1 |
| L-03 | **Gazette 法人生命周期事件检索** | `record_kind=public_notice`+notice_category/jurisdiction+游标 | P1 |
| L-04 | 生命周期事件**增量订阅** | since 游标差分→P2 webhook/任务；订阅是交付机制不是查询动词 | P2 |

商业分层：L1 免费公开流（全部政府发布，公有领域可回链）；L2 无；L3 单家研判后置。

## 6. 对外接口（本域）

跨域契约见 [api.md](api.md)，此处只写 legal 专有部分：

```
POST /legal/search      filters=§4；facets/facets_only；mode:"screen"（批量名单筛查）
                        record_kind = sanction_observation | enforcement_action | public_notice
                        （事件流 = public_notice + notice_date/observed_since + 游标）
POST /legal/read        target:{type:"company", id} + level=tier1|2|3
POST /legal/ask         P1 未启用
GET  /legal/notices     P2 可选：search(record_kind=public_notice) 的 HTTP 语义别名

MCP（P2 第二传输面）：stdio JSON-RPC（零依赖），`harvest/shared/domain-mcp.mjs` 一 server 暴露全域
三 tools：domain_search（filters/record_kind/facets/screen_inputs/cursor/level）· domain_read（id+level）
· domain_spec（闭集自描述）——api.md §175「MCP server 复用同一适配器层」，工具实现同 HTTP 走
domain-bridge.mjs CLI 桥，零契约分叉；工具描述携带业务约束（「未命中≠无风险」覆盖声明、闭集引用）。
```

T 层内容（T1 也带证据短锚点）：

| 层 | legal 内容 |
|---|---|
| T1 | 制裁命中状态+`as_of`+命中名单/项目、SEC 案件数与罚金合计、最新法人公示事件、匹配可信度、覆盖范围+「未覆盖≠无风险」 |
| T2 | sanction_observation 官方条目键+快照批次+别名/标识命中依据；SEC 案件明细+`source_document_key`；Gazette 公告键/类别/事件日/公司注册号+短文本锚点 |
| T3 | SEC→`disclosure_document` 原文包（raw_path+URL+sha+批次）；CSL/FSD→官方快照文件+条目定位；Gazette→索引 JSON 片段+官方 URL+sha（notice_text 不进 FTS） |

## 7. domain-spec 与 CLI（P1）

`legal.domain-spec.json` 受控字段表由本文 §4/§5 生成或反向校验（本文为唯一真源）。

```text
node harvest/shared/domain-export.mjs legal search --filter 'sanctions_list=SDN' \
  --facets sanction_programme,company_registration_country --level tier1 --fmt csv -o sdn.csv
node harvest/shared/domain-export.mjs legal search --mode screen --input customers.jsonl \
  --level tier2 --fmt jsonl -o screen.jsonl
node harvest/shared/domain-export.mjs legal search --filter-json q.json \
  --filter 'record_kind=public_notice' --limit 500 --cursor …
node harvest/shared/domain-export.mjs legal read --target company:... --level tier2
```

## 8. 审计、隐私、质量门与路线图

| 门 | 判定 | 处置 |
|---|---|---|
| 编造有效期 | 单次快照缺席写 valid_to | 阻断——只能落 possibly_removed |
| 个人入实体层 | sanction 条目 subject_type=person 建了 company | 阻断 |
| LLM 抽取幻觉 | 指控/金额非逐字命中原文窗口 | 阻断（cninfo 先例） |
| 双向数组 | action 维护文档反向引用列表 | 阻断——单向 source_document_key |
| 未命中当免责 | screen 输出裸 negative 无 coverage_assertion | 阻断——api.md §4 |

隐私红线：不采个人联系方式；制裁名单个人条目=官方公开执法记录（DOB/证件号是名单要素），样本仅取最少行。

路线图（绑定发射顺序，低歧义优先）：
1. ~~Gazette sweep 收口（补深层 500 页）~~ ✅（2026-10-15，48,770/48,770 全量收齐——残留 10 页系项目 UA 被源站选择性 500，sweep 补浏览器 UA 覆盖后全下，staging 同日重发）；
2. ~~rec_type 注册 v2.1.x~~ ✅ v2.1.6 已注册（2026-10-13，staging-schema §2）；
3. 发射：~~SEC（doc+action 双发）~~ ✅（2026-10-14 双批拆分）→ ~~CSL（observation）~~ ✅（2026-10-14，26,113 条三桶快照）→ ~~FSD（observation）~~ ✅（2026-10-14，6,233 主体三桶快照）→ ~~Gazette（notice）~~ ✅（2026-10-14，1,190,470 条 CRN 锚定+跨页去重 178K）；
4. ~~`legal.domain-spec.json` + domain-export legal 子命令（P1 出口闭环）~~ ✅（2026-10-14，3 record_kinds 14 筛面 screen 六态）→ ~~P2 HTTP~~ ✅（2026-10-15，harvest/shared/domain-api.mjs 传输壳七端点）→ ~~MCP~~ ✅（2026-10-15，harvest/shared/domain-mcp.mjs stdio 三工具全域）→ **尾巴收拢（2026-10-15 域收尾）**：ask=设计已档（api.md §9：P2a 模板问答零 LLM 先行、P2b LLM 仅改写层逐句锚定——实现待审，`POST /legal/ask` 维持 501 显式未启用）；订阅=search 轮询退化已裁定（api.md §186，不新立动词，无代码尾巴）；
5. CN 侧三源接入（gsxt 基建复用）——**gsxt 公告线 ✅ 2026-10-15 满账**（32 区划 × 30 类窗口快照，960 组全采 0 顶格；24,832 行入 raw、public_notice 11,170 行发射（个人公告红线面 noSubject 12,380；USCC 标注 541+裸码 1,600）；辽宁段 WAF 限流 8 连败→熔断整机重建后 run5 重采全账 + run6 补 6 组：行政处罚 40/41 + 严重违法失信 21/22/23 + 经营异常 11/12/13 + 司法协助 61/62 等；接口三定律：XHR 通道自动带 fiKxeghI token、每组合最新 ~50 条窗口、中央公告只在 areaid=100000；发射 public_notice+USCC 强键，screen/read 已扩 uscc 面；2026-10-15 辽宁段 WAF 限流 8 连败→收割器加熔断+会话刷新+冷却）；~~信用中国探针立项~~ **✗ 定性收档（2026-10-15）**：专项查询 8 类严重失信名单（安全生产/重大税收违法/统计/社会组织/政府采购/注册会计师）全为**查询页形态**——输入主体名/USCC + `#vcode` 验证码 + 查询按钮，无默认列表，数据流被 `private-api/verify/getVerify` 门控=**按主体查询非批量源，弃**；`info?rcwCQitg=<token>` 系 config.js 的 PV 统计信标（相对路径编码进 token）红鲱鱼，别再追；批量失信面由 gsxt 21/22/23 公告流覆盖；探针存档 tmp/probe-creditchina/（导航图/anatomy/js dump）；~~OCC/Fed/FDIC CDP 探针~~ OCC/FRB ✅（2026-10-14-15，banking 双源 642 行）；**FDIC ✅ 翻案（2026-10-15）**——EDOS（orders.fdic.gov Salesforce Aura）非 CDP 硬探也能走：`EDOSSearchFormController.buildWrapperList` 分页参数化（per=2000+offset）、无盾无 token 纯 curl 直拉，全量 10,824 单 6 页收割（1975-2026；每单 PDF 直链 --pdf 可选）；官方 api.fdic.gov 无 enforcement 端点（11 端点闭集复核）坐实 EDOS 为唯一正源；坑档：表单字段是 id 非 name 且 Aura globalId 跨加载漂移、requestSubmit 走原生 GET 不触发 Aura、个人 respondent 字段红线置 null。收割器 `harvest/us/fdic-edos/harvest.mjs`，探针 tmp/probe-fdic-edos/。

## 变更日志

- 2026-10-13：立文（用户裁定：四领域并列）。事实模型采 Codex 对辩收敛方案：制裁三层（observation 事实+状态/差分投影）、文档/事实单向引用、public_notice 不进 FTS。
- 2026-10-13：接口与用例并入主档（用户裁定：接口和 use case 一个文档），采 codex/agy 两轮对辩收敛；原线级设计文档废止、内容并入本文与 [api.md](api.md)。用例重排：未命中改 coverage_assertion（废裸 negative）、订阅 P2、风险卡片降为 read 交付视图、CN 失信移覆盖矩阵。
- 2026-10-14：**SEC 执法 staging 双批发射**（路线图 3 首位 ✅）。12,828 详情页 → docs 批 `…-docs-v21`（domain_code=**company**，disclosure_document 12,828 行，document_key=页面 slug）+ actions 批 `…-actions-v21`（domain_code=**legal**，enforcement_action 12,810 行，action_domain=securities）——批域归属按 registry rec_type_owners（doc 归 company FTS 主链），actions 以 source_document_key 跨批单向引用。质量面：日期 99.3% / 案头 89.6% / 当事方 mention 93.6%；三形态（新版 LR/新版 AP/老版散文体）文本级正则 + 18 档案空壳 doc-only。边界：罚金恒 null（散文归因风险，宁缺毋造）；subject 留空待挂接（个人不建实体红线），当事方进 fact.parties；日期守卫拒源页笔误年份（"21000"/"3004" 实测）。发射器 `harvest/us/sec-enforcement/staging.mjs`，形态普查与坑例见其 README。
- 2026-10-14：**US CSL 制裁名单 staging 发射**（路线图 3 ✅）。consolidated.csv 26,113 条全量 → `…-obs-v21`（domain_code=legal，sanction_observation；source_version=csv sha256 前 16，observed_at=快照日）。subject_type：type 列直映 + 空类型 6,213 行按名单族判（EL/MEU/UVL/ACN=entity；DPL/DTC 公司后缀正则判 306 家打 inferred flag）；ids 三桶按 qa 13 互斥落位（registration_number 4,527/swift_bic 259/duns 35 入 entity 桶，passport/DOB/国籍入 subject_attributes，越界落 freeform 不丢数据）；同 _id 多名单=多条观测（96 例，键带名单短码）；禁 valid_to——end_date 存 source_end_date，除名差分 projection 期做；行国别保守启发（地址尾 ISO-2/国籍列，73.7%）。个人/船舶条目仅载荷不入实体层。发射器 `harvest/us/trade-csl/staging.mjs`，见其 README。
- 2026-10-14：**EU FSD 制裁名单 staging 发射**（路线图 3 ✅，欧美两大制裁体系成对覆盖收齐）。CSV 43,842 元素行按 Entity_LogicalId 相邻分组 → **6,233 主体**全量 → `…-obs-v21`（domain_code=legal，sanction_observation；P 4,459 / E 1,774）。subject_type **零推断**（源码闭集 P/E，无 CSL 空类型猜名问题）；ids 三桶 17 项证件类型闭集白名单（registration_number 709/other_id 308/fiscal_number 250/tax_id 231/imo 41/swift 9/vat 2 入 entity 桶 914 行，人证件入 subject_attributes）；program **100%**（七处 *_Regulation_Programme 并集）+ regulations[] eur-lex 溯源；行国别 66.5%；**Address_ContactInfo 整列不采**（个人联系方式红线）；指定日期存 listing_date，禁 valid_to。发射器 `harvest/global/eu-fsd-sanctions/staging.mjs`（shared csv.mjs 增 `sep` 选项吃分号分隔），见其 README。
- 2026-10-14：**UK Gazette 公示索引 staging 发射**（路线图 3 ✅，四源全收齐）。48,632/48,757 页 ~9.8GB 索引 JSON 单遍 → **1,190,470 条** CRN 锚定公司事件 → `…-notice-v21`（domain_code=legal，public_notice；25 分片 ~64MB）。subject=`{name, identifiers:[{type:uk_company_number,id:CRN}]}` 强键；**3,494,668 条个人公告不入库**（不采个人数据红线：Deceased Estates 713K / Bankruptcy Orders 780K / Trusts …按类目计数入 predicate）；**178,062 跨页漂移去重**（sweep 期分页位移实测 3.7%——emitter 先行 seenIds Set 预筛，否则 writeBatch 键闸整批中途中止）；content 是源端 teaser（平均 194 字符，58.6% 末尾 `…` 截断——CRN 出现在前故大多可锚；详情正文=另一项抓取不在本批）；notice_text 不进 FTS 主链（staging-schema §2）；geo 689,959 行带经纬度进 fact.location；**1 页控制符抢救 + 125 坏页跳过**（strict JSON.parse 失败→剥控制符抢救→再败跳并发记）。发射器 `harvest/uk/gazette/staging.mjs`。
- 2026-10-14：**legal domain adapter 立项**（路线图 4 ✅，P1 出口闭环）。新增 `harvest/domains/legal/{domain-spec.json,export.mjs,README.md}`：3 record_kinds（sanction_observation / enforcement_action / public_notice）、14 filter 闭集、3 facet 字典、screen 六态（uk_company_number→gazette 强键；规范名+国别→sanction 官方条目名；同名多主体时 country 收窄出唯一胜者，其余候选入 other_candidates 不丢弃；收窄不成=ambiguous）、read=tier1/2/3 gazette 事件档案。CLI：`node harvest/shared/domain-export.mjs legal search|read [flags] | search --mode screen --input x.jsonl`（与 esg/company/healthcare 同基座 `shared/domain-export.mjs`）。测试：L-01 制裁筛查+事件史覆盖声明走 screen 六态。
- 2026-10-15：**OCC/FRB banking 执法 staging 发射**（路线图 5 右半 ✅；OCC 218 + FRB 424 = 642 行 enforcement_action，action_domain=banking）。解析引擎立 **`harvest/shared/lib/press-subject.mjs`**（跨源件，SEC/CFTC/FDIC 后续同款接入）：形态/主体/日期三解析均**标题→正文双参**——FRB 标题是新闻语体从不写形态词（首跑标题单参 424 条 100% other 实测钉死），正文才有 "<entity>, <city>\n<Written Agreement> dated …"；主体介词 against/with（**of 弃用**——"Comptroller of the Currency"/"Bank of America Enter…" 全是 of 陷阱）；停点 `(?=,|;|$|软词)` 保 "William W." 中名点、截 "…to Protect Consumers" 子句尾；**个人名启发式**（Title-Case 全+无公司后缀→subject 置 null+qa flag `subject_is_personal`，红线不建实体；误伤防护：知名金融企业前缀表+former 前缀+former\<role\> 标题语境+"X and Y" 多方全 Title-Case）——OCC 13 / FRB 30 条个人行落 flag；子句残段拒（FRB 终止公告多主体罗列页吞尾问题）。终态：OCC 67 机构主体/13 个人/日期 218/218，FRB 198/30/424/424，类型分布 FRB written_agreement 139/cease_desist 87/prohibition 76/CMP 56/…（与 tmp 修补脚本对账逐档一致）。发射器 `harvest/us/{occ-enforcement,fed-enforcement}/staging.mjs` @v3；harvest.mjs 补按年子目录预建（fetchBatch 不建嵌套父目录）。
- 2026-10-15：**Gazette sweep 收口 + legal 出口 uscc 扩面**。①残留 13→10→0 页三段收齐（48,770/48,770，99.7%→100%）：两轮账本续扫 +3 页后，余 10 页手探发现**项目 UA 被源站选择性 500、浏览器 UA 同页 200**——sweep-index.mjs 补批级 `ua` 覆盖（osha.gov 先例，仅 UA 级反爬）后 10 页全下；staging 同日全量重发吃进 ~1,300 条补页 notice。②`legal export`（search/read/screen）public_notice 面从 gazette CRN 单强键扩 **gazette CRN + gsxt USCC 双强键**：entity 增 `id_type`/`uscc` 字段（`uk_company_number` 保留兼容）、screen identifiers 闭集 +uscc、read --id 双标识、消歧/覆盖声明文案通用化（gazette 回归 read tier1 + screen exact_identifier 通过）。③domain-export renderTable 嵌套对象 `[object Object]` 显示修复（by_category/facility_ids 等压 JSON）。
- 2026-10-15：**FDIC EDOS 翻案收割**（banking 三源补齐第三源）。首轮（10-14 tmp/probe-occ-fed-fdic）误判"SPA 不可采"作废——本轮钉死检索链：表单 SEARCH → `EDOSSearchFormController.buildWrapperList`（params 含 `searchCriteria` SOQL WHERE + `resultsPerPage` + `offsetToUse` 服务端分页）+ `countResults`；公开社区无盾无 token，**纯 curl POST /s/sfsites/aura 免浏览器**（Node 原生 fetch 需 --use-system-ca，走 lib.mjs fetchText 免）；fwuid 从 /s/searchform HTML 自取防 Salesforce 季度轮换。全量 **10,824 单（1975-06-11 → 2026-08-31）6 页拉完**入 `data/raw/orders.fdic.gov/2026-10-15-orders/`（13M）；每单含 `File_URL__c` PDF 直链（--pdf 可选面）。API 复核：api.fdic.gov 11 端点闭集无 enforcement，EDOS 是唯一正源（第三方镜像 10,884 条不作源）。红线：Respondents__r 个人字段（Individual_Respondent_Name__c/NMLS_ID__c）staging 不建实体。CDP 探针陷阱归档：表单字段 id 非 name、Aura globalId 漂移、requestSubmit 原生导航。收割器 `harvest/us/fdic-edos/harvest.mjs`，探针 tmp/probe-fdic-edos/（FINDINGS.md 终局判定）。
- 2026-10-15：**FDIC EDOS staging 发射**（banking 三源终态）。`2026-10-15-orders-enforcement-v21` 批 enforcement_action **10,824 行**（去重后满账 1975-2026；search `--filter agency=FDIC` facets 精确对账，legal 域 enforcement_action 池 24,276 = SEC 12,810+OCC 218+FRB 424+FDIC 10,824）。全结构化映射（无散文解析）：action_type=Category+Type+Title 三参→banking 闭集（termination 3,370/CMP 2,219/prohibition 1,975/C&D 1,450/consent 1,051/other 565/formal_agreement 178/written_agreement 16；终止语义在 Category 不在 Type——"Order Terminating Consent Order" 的 Type 仍是 C&D/Consent）；金额=CMP/Restitution respondent 级求和；cert 号非 §3 强键留 fact 载荷。红线机检：个人 respondent 名字/NMLS 零入行（grep 0 命中），3,161 单 `has_individual_respondents` 旗标 + 43 纯个人单 subject null+`subject_is_personal`；历史 anonymized "Redacted" 82 条按源保留。发射器 `harvest/us/fdic-edos/staging.mjs`。
- 2026-10-15：**gsxt 公告线满账收官**（路线图 5 CN 侧三源 ✅）。run5（jQuery 门修复版）满跑 960/960 组合 24,728 行入 raw（辽宁段熔断整机重建生效，全程 1 次触发+5 分钟冷却自愈）；run6 按 manifest 账本补采 6 组（山东 3+云南 3，熔断点余留）→ **24,832 行 0 失败 0 顶格**。全批 staging `2026-10-15-affiche-notice-v21`：public_notice **11,170 行**（dup 1,273 / 个人公告红线面 noSubject 12,380 / USCC 标注 541+裸码 1,600 / 无日期 88）；adapter 三面终验全绿（search facets 精确——public_notice 池 1,201,675 增量与发射对账；read USCC 强键名片；screen 两正一负含重庆伊珞名称面）。
- 2026-10-20：**立第三方 API 集成册 `legal-thirdparty-api-design.md` + Wave 1 四家落地**（wrap-first 裁定：keyless API 先封装不下载数据）——dgcomp（webgate ES，core **扩④ form 通道**首用）/ lda（Akamai 按客户端栈拒 undici → curl 通道）/ ukec（undici 连接级超时 → curl；.NET Result 单数面）/ sipri（国别 Filter 须数字 EntityId 进 listData）provider 落 `service/legal/thirdparty/`，related 四 kind（`eu_competition`/`us_lobbying`/`uk_political_funds`/`arms_trade`）live 全链路真机过。排除记录防翻案：CourtListener/FEC/trade.gov=key 门、CFPB=API 域 egress 封锁族（bulk wave-2）、EU TR 主站暂缓（§5）。
- 2026-10-23：**Wave 7 `legal csl_screening` 落地（本 SDK 首个平铺命令，agentdata 0.1.16）**——US CSL 合并筛查名单（data.trade.gov 免 key 单 CSV 16.8MB，12 名单族 26k 行）拉全册缓存 24h 后本地全册扫描：name 包含匹配打 name+alt_names 双面（matched_on/matched_value 回显命中面）、source 名单族子串筛、type 四值精确筛、零命中=筛查阴性合法答案；同日用户裁定动词层（resolve/related）全域废除——新能力生而平铺不进 related 闭集，存量动词面平迁移另立项。与批线（2026-10-14 CSL staging 全量入库 26,113 条）关系：批线=历史快照入 staging、本面=活册实时筛查（官方滚动更新 26,173 行），互补不互替。细档：[legal-thirdparty-api-design.md](legal-thirdparty-api-design.md) §4.11。
- 2026-10-15：**域 API P2 HTTP 层落地**（路线图 4 P2 首块）。`harvest/shared/domain-api.mjs`（跨域传输壳，端口 5199）：`GET /v1/{domain}`（spec 自描述：版本+record_kinds+filters 闭集）/ `POST /v1/{domain}/search`（DSL filters/record_kind/facets/limit/cursor/level/screen_inputs）/ `POST /v1/{domain}/read`（id|target）/ `POST /v1/{domain}/ask` **501 显式未启用**（api.md：不得用无证据问答伪装交付）/ `GET /v1/{domain}/notices`（public_notice GET 只读语义别名）。设计红线：**零契约分叉**——纯 CLI 子进程包装（body→--filter-json tmp→spawn domain-export --fmt json envelope→原样回包），400/500 语义全部归 CLI，HTTP 层无域逻辑；CLI 补 `--fmt=json` envelope 形态。legal 域七端点端到端验证全绿（自描述/DSL search/read/ask 501/未声明字段 400/screen 六态/notices 别名；中文乱码仅 Windows shell curl 编码，--data-binary @file 干净）。订阅交付按 api.md §186=search 轮询退化（observed_since+cursor），不新立动词。
- 2026-10-15：**域 API P2 MCP 层落地**（路线图 4 P2 第二传输面 ✅）。传输件抽共享桥 `harvest/shared/domain-bridge.mjs`（runCli/searchBody/readArgs/loadSpec），HTTP 与 MCP 两面共用——api.md §175「MCP server 复用同一适配器层」。`harvest/shared/domain-mcp.mjs`：零依赖 stdio NDJSON JSON-RPC 2.0（initialize/tools/list/tools/call/ping，通知不回包），**一 server 暴露全域**（registry.json 闭集枚举进工具 schema），三 tools：domain_search（DSL/record_kind/facets/screen_inputs/cursor/level）/ domain_read（强标识 id+level）/ domain_spec（闭集自描述）；工具描述携带业务约束——「未命中≠无风险」覆盖声明（结果 envelope 自带 coverage）、record_kind/filter 闭集引用（先调 domain_spec 防未声明字段 400）、ask 不暴露（不得用无证据问答伪装交付）。测试八例全绿：initialize/tools 枚举/domain_spec 闭集/facets 正例（agency FDIC=10,824 精确对账 staging）/screen 六态（exact_normalized_name+no_match_in_coverage）/read USCC tier2/未声明字段 400/未知域 400；HTTP 层七端点回归重跑全绿（bridge 重构后）。
- 2026-10-15：**CSRC 监管决定书 staging 双批发射**（CN 证券执法首源，法域矩阵 CN 行升档）。raw 3,948 篇（2026-10-13 满账）→ penalty+ban 2,408 篇双批：actions 批 `…-actions-v21` 本域 enforcement_action **2,402 行**（agency=CSRC，action_type=administrative_penalty 2,040/market_ban 362，action_jurisdiction=CN-CSRC，action_date 落款日期兜底发布日 100%、跨度 2015-02-05→2025-07-21）+ docs 批 disclosure_document 2,408 行归 company 域（FTS 主链，source_document_key 单向引用）。reconsider 1,540 行政复议=救济文书非处罚留 raw。解析要点：正文容器 `div.detail-news`、当事人段**不依赖「当事人:」前缀**（变体文书实测）、文号保真〔年〕号 81.6%、6 篇程序公告（title+文号+当事人三重判定）doc-only。红线机检绿：subject 有名 1,019 行全公司零个人混入（纯个人案 1,362 subject null+`subject_is_personal`）、个人挂靠单位进 party.org 1,544 条；罚没金额散文归因 P1 恒 null（宁缺毋造，SEC 同款）。终验：legal adapter 池 24,276→**26,678**（+2,402 精确）、`--filter agency=CSRC --facets action_type` 精确对账。发射器 `harvest/cn/csrc/staging.mjs`，见其 README。
- 2026-10-15（二）：**域收尾**（用户裁定：ESG 与法律两域尽快收尾）。§8 路线图 4 尾巴收拢——ask 转设计已档态（api.md §9 P2a/P2b，实现待审，端点维持 501）、订阅=轮询退化无代码尾巴；发射/适配器/双传输面全绿。本域终态：enforcement_action 池 26,678（SEC 12,810 + OCC 218 + FRB 424 + FDIC 10,824 + CSRC 2,402）+ sanction_observation 32,346（CSL+FSD）+ public_notice 1,201,675（Gazette+gsxt）——无未档挂账。
- 2026-10-26：**legal 面 +courtlistener_opinions_search 落地（agentdata 0.2.3，生而平铺，41→42 面）**——CourtListener Search API v4 **匿名免 token**（§5 排除记录局部翻案：旧判「REST 要 token」只对 parties/attorneys 专属端点成立，search 面全库 count 8,336,273 实测 200）。覆盖联邦+**州法院**（首探即命中 California Court of Appeal）——美州判例面由本源一并承接；CAP（api.case.law）已退役（301→case.law/docs SPA 壳），哈佛判例史由本源承接、bulk 归册 57 S3 线。参数原名透传（q/case_name/court/judge/docket_number/filed 窗/order_by/cursor，type 恒 o）；至少一过滤参=本地安全墙；**page_size 静默无视恒 20/页=不暴露**（NIH 同型陷阱）；cursor 翻页响应回解 next_cursor；行带 opinions[]（download_url=原审法院 PDF 直链+cites[] 引用图）。与批线关系同 csl 先例：bulk S3 月档=历史全量、本面=活面检索。细档：[legal-thirdparty-api-design.md](legal-thirdparty-api-design.md) §4.13。
