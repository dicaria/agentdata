# 企业登记与披露域（company）

> **定位**：与 legal / esg / healthcare **并列**的领域——各国**登记库**（企业目录）+ **披露库**（年报/招股书/问询/执法发布）+ 资质名单。
> 主数据契约（company 表 / identifier 注册表 / 合并规则 / edge 模型）归总契约 `company-master-data-design.md` / `staging-schema.md`，本域引用而不独占（各域都向同一张主数据汇流）。
> 第三方实时查询/归一层设计：[company-thirdparty-api-design.md](company-thirdparty-api-design.md)（域文档第 4 类；GLEIF 家族扩展 + EDGAR FTS + USAspending + FDIC 四件 P0 keyless）。
> 立：2026-10-13（用户裁定：披露等企业数据应有类似 healthcare 的顶层 domain）；同日改并列结构（用户裁定：取消底座域概念，领域并列）。

## 1. 元信息与结论先行

| 项 | 值 |
|---|---|
| 领域码 | `company`（登记+披露；与 legal/esg/healthcare 并列） |
| 覆盖 | 全球企业主体（上市 + 非上市），当前 10 国 + 2 全球层：CN / US / JP / DE / UK / TW / HK / KR / AU / BE + GLEIF / FIRDS |
| 状态 | 采集中 → 部分已入库 → 出口雏形已有（lead-export 系）；对外接口契约已立（§9-§12，[api.md](api.md) 总纲）；披露检索层未建 |
| 最后更新 | 2026-10-13 |
| 关联调研 | `docs/research/披露检索线-raw与更新设计.md`（披露层缺口与更新设计）、`中国工商与上市公司数据源调研.md`、`海外数据首批收割计划.md`、`1stauthor-接口范式对标.md` |

**结论先行**：
1. 本域是企业数据的主表——`db/leads.db` 24.5 万企业主体，主键 `company_id`；legal/esg 等域经 identifier/edge 与本域对齐主体，**并列互不隶属**（统一档案走 `GET /company/{id}/facts` 委托各域 read）。
2. **当前最大增量在披露层**：问询函 / CSRC 处罚 / 纪律处分 / 8-K / 6-K / 10-Q 正文全缺（风险线空白），通道与更新设计已立（见关联调研）。
3. 登记层多国已成规模（UK 3,575 万行 attribute_fact / JP 583 万 / DE 531 万 / GLEIF 344 万），瓶颈在**披露层的检索能力**（FTS 未建）。
4. 更新机制骨架已有（`due:` 标记 + `due.mjs` 巡检，11 源在册），filings 线与 CN 披露新源尚未接入。

## 2. 领域边界与红线

| 项 | 内容 |
|---|---|
| 含 | 公司登记库（各国 registry）、证券披露库（年报/招股书/临时公告/问询/处罚/执法）、名单（资质/制裁/采购）、企业间关系（股权/供应链/集团/承销） |
| 不含 | 产品库（产品标识不作企业合并键——跨领域硬约束 #1）；个人库（PRD 红线） |
| 主体级红线 | 不采个人联系方式；处罚当事人 / 董监高个人**只作 qa 标记与 mention，不入实体层** |

## 3. 主体类型与实体化规则

| 主体类型 | 例 | 是否建 entity | 强键 | 说明 |
|---|---|---|---|---|
| 企业（上市+非上市） | A 股公司、美国 SEC 注册主体、UK CH 主体 | 是 | `uscc` / `cik` / `uk_company_number` / `lei` / `dart_corp_code` / `tw_uscc` / `kr_brn`…（identifier 注册表，closed） | L1 强键撞键即合并，L2 归一化同名，L3 候选 |
| 机构（非公司） | 医院、大学、政府机构 | 是，flag 非公司 | 部分有机构号 | 机构不冒充企业（healthcare 域已立同款规则） |
| 个人 | 董监高、处罚当事人、内部人 | **否** | — | `fact.parties[].role=person`，只留 qa 标记 |
| 文档 | 年报、问询函、处罚决定、8-K | 否（挂靠） | — | 以 `disclosure_document` 行挂到 subject 公司（§5.1） |

## 4. 数据源清单（三层分组）

逐国明细与实时数字见 `reports/country-samples/`（`build-country-samples.mjs` 自动生成，勿手抄）。档位定义见模板。各源 raw 形态的眼见为实切片见 `docs/domains/samples/company/`（9 件 + 脱敏规则 + 缺陷注记，2026-10-14 立包）。

### 4.1 登记层（registry：主体从哪来）

| 源 | 域 | 覆盖 | 状态 |
|---|---|---|---|
| gsxt | www.gsxt.gov.cn | CN 企业资质核验 | 已入库（qualification 47.5 万 / 43 qtype） |
| Companies House | download.companieshouse.gov.uk | UK 全量主体 | staging 已发（attribute_fact 3,575 万行），未入库 |
| NTA 法人番号 | www.houjin-bangou.nta.go.jp | JP 583 万主体 | raw ✅（未解析） |
| North Data | daten.offeneregister.de | DE 531 万 | raw ✅（未解析） |
| DART / GCIS+TWSE+TPEX / HKEX / ASIC / KBO | — | KR / TW / HK / AU / BE | 各自成线（raw-staging 不等） |
| GLEIF / FIRDS | global | 344 万 LEI / 430 万 ISIN 参考 | raw ✅，GLEIF 已发 staging |
| NZ Companies Register | app.companiesoffice.govt.nz | NZ 在册公司（公司号 + 16 位 NZBN 双官方键） | SDK 面 ✅ nzco_companies / nzco_directors（0.3.30，keyless；采集未立项） |

### 4.2 披露层（disclosure：本域当前主战场）

| 源 | 域 | 覆盖 | 状态 |
|---|---|---|---|
| cninfo 年报+招股书 | www.cninfo.com.cn | CN 上市公司（157 批 22.5 万记录） | 已入库（doc 3,639 + edges/profiles） |
| EDGAR filings 族 | www.sec.gov | US 10-K 族/DEF 14A/EX-21/XBRL/招股书 p0-p3 + 退市宇宙 | staging 已发（machine/llm/prospectus v21 批） |
| SEC 执法 | www.sec.gov | LR 10,466 + AP 2,362 = 12,828 案 | raw ✅ + staging ✅ 双批（docs 12,828 归本域 / actions 12,810 归 legal 域，2026-10-14） |
| EDGAR form.idx | www.sec.gov | 2021Q1-2026Q3 全表单索引（1.08GB） | raw ✅（索引层，正文按需） |
| HKEXnews 年报 | www1.hkexnews.hk | HK 2,663 PDF | raw ✅ 收官 |
| EDINET | api.edinet-fsa.go.jp | JP 有報 XBRL | 骨架入库，key 待申领 |
| CSRC 监管决定书 | www.csrc.gov.cn | CN 证券执法 2,408 篇（处罚 2,042+禁入 366；复议 1,540 留 raw） | raw ✅ 满账 + **staging 已发**（docs-v21 批 2,408 行 disclosure_document；执法面归 legal 域 actions-v21 批） |
| **沪深问询函 / 纪律处分** | szse / sse | 10,222 封已发（沪 2,932 + 深 7,290） | **沪深双发已收**（2026-10-16/18。沪 `cn/sse-inquiry`：query.sse.com.cn sqlId=BS_KCB_GGLL_NEW + Referer 门，raw 30 列表页 + 2,929 PDF/623MB（NTKO 包装体双变体验证门），staging 2,932 行；深 `cn/szse-inquiry`：ShowReport/data main_wxhj **真数据在 [0].data**（[1] 恒空，曾误读白判限流），20 行/页 370 页池 7,389 去重 7,290，附件双主机 www/reportdocs 回退 + UpFiles 双子目录 zqjghj/fxklwxhj，raw 7,175 函 + 6,753 复/6.2GB，staging 7,290 行；两批 qa 门皆 0 错 0 flag，创业板无中央目录走 cninfo 另案） |
| **8-K / 6-K / 10-Q 正文** | www.sec.gov | 40 万 / 15.3 万 / 10.7 万件 | 仅索引，正文未收（关联调研 §三 US 补全） |

### 4.3 名单层（lists：信号与筛选）

| 源 | 覆盖 | 状态 |
|---|---|---|
| 工信部/各地工信厅名单（专精特新等） | CN 资质信号 | 已入库 |
| EU FSD + US CSL 制裁名单 | 全球风险筛查 | raw ✅ + due:weekly 在册（**产品视图与事实发射归 `legal` 域**，本表留行作源登记） |
| 政府采购意向（鄂/津） | 商机信号 | 已入库（144 条，量小） |
| quantdata 财务底表 | CN 上市公司财务 | **已归档（2026-10-14 用户裁定退役**：raw/staging/代码 → data/archive/quantdata.local/，db 40,922 行事实清账，§12.5 主源裁定翻转——财务数字回年报文本线） |

## 5. 事实模型（怎么存）

### 5.1 rec_type 归属

rec_type 词表归总契约 `staging-schema.md` 管理（closed vocabulary，对辩+版本号），本域无主场特权。增量一项：

| 事实 | rec_type | 现状 |
|---|---|---|
| 披露文档（问询函/处罚决定/8-K/执法发布…） | `disclosure_document` | **已注册 v2.1.6**（2026-10-13；载荷=staging-schema §2，doc_class 词表见 §5.2，首个实例 = SEC 执法发射） |

### 5.2 受控词表（领域命名空间）

| 词 | 语义 | 极性 | 状态 |
|---|---|---|---|
| `doc_class::问询函/关注函/监管函` | 交易所监管问询 | **负面信号** | **归本域**（2026-10-13 用户裁定）；受控值随 staging-schema v2.1.6 词表维护 |
| `doc_class::行政处罚决定/市场禁入/纪律处分` | 监管处罚 | **负面** | **归本域**（同上） |
| `doc_class::8-K/6-K/执法发布LR/执法发布AP` | 重大事件/执法 | 中性（事件） | **归本域**（同上） |
| `attribute_code::risk_*` | 风险属性（被问询/被处罚计数） | **负面** | 待立项（P2，词表进白名单前先对辩） |

> 词表归属裁定（2026-10-13）：**披露文档族 `doc_class` 全量归企业线（company 域）**，其他域（legal/esg…）按 `disclosure_document.text_ref` 引用原文、只加本域视角字段，不自持文档族前缀——legal.md §6 T3 的 SEC 原文包即此模式。`disclosure_document` rec_type 已注册 staging-schema v2.1.6（其他会话对辩落地）。
>
> 极性硬约束：负面事实绝不写进 `status='有效'` 的资质语义（跨领域硬约束 #3）。

### 5.3 标识三类

| 类 | 例 | 企业合并键 | 说明 |
|---|---|---|---|
| 企业强键 | uscc / cik / lei / uk_company_number… | 能 | identifier 注册表（closed） |
| 证券标识 | stock_code / us_ticker / isin | **否，需经 `company_listing` 解析** | 可变可复用 |
| 文档/事实键 | source_row_key / accession / 处罚决定文号 | 否 | 幂等去重用，不并实体 |

### 5.4 幂等键与时间语义

幂等键清单以 `data-storage.md` §3 UNIQUE 表为准（identifier / edge / evidence / source_record / procurement…）。时间语义三分类在本域全占：登记库=**快照**（跨批比较得增量）、披露文档=**事件**（有公布日）、资质/上市状态=**有效期区间**。

## 6. 存储布局

总契约见 `data-storage.md`。本域特有约定：

| 层 | 约定 |
|---|---|
| raw | 披露文档文本层 `<file>.pdf.txt` / `.html.txt` 落 raw 批内 + manifest `text_layers` 登记（cninfo 先例） |
| staging | `disclosure_document` 行的 `text_ref` 指向文本层，`doc_tokens` 供出口算预算 |
| db | `doc` 表为文档主表（+ `doc_class` 受控值）；FTS5 trigram `doc_fts` 属投影，可从 staging+文本层重建（关联调研 §5.3） |

## 7. 管道命令（逐源五段 + 巡检）

```bash
node harvest/<国>/<源>/harvest*.mjs [参数]        # → raw + manifest（账本续跑）
node harvest/<国>/<源>/emit-*/parse-*.mjs …      # → staging v2.1
node harvest/<国>/<源>/qa-staging-v2.mjs <域/批> # → 原地打标
node harvest/<国>/<源>/promote-staging-v2.mjs …  # → db（唯一写入口）
node harvest/shared/lead-export.mjs <子命令> …   # → 出口
node harvest/shared/due.mjs --due                # 更新巡检（本域源清单见关联调研 §四表）
```

每源目录 README 记端点全图与坑（既有惯例）；`due:` 标记随源落 README，本域新增标记清单以关联调研 §四为准。

## 8. 质量门（领域专属）

| 门 | 判定 | 阻断/标记 |
|---|---|---|
| 机构非公司 | 医院/大学/政府进 entity | flag `非公司`，不阻断 |
| 处罚/披露中的个人 | 当事人为自然人 | 标记 `role=person`，**不入实体层** |
| LLM 抽取幻觉 | 名称非逐字命中原文窗口 | 阻断（errors）——cninfo llm-exec-box 先例 |
| 退市主体 | 不在活跃 ticker 表 | **照收**（用户裁定：退市公司也是客户） |

## 9. 受控筛选字段（filters / facets，进 domain-spec.json）

跨域 Filter DSL（`eq`/`any`/`range`/`_not`/`_or`，未声明字段 400）见 [api.md](api.md) §3。本域 `record_kind` 三种，filter 按其分组：

| filter | 类型 | 适用 record_kind | 说明 |
|---|---|---|---|
| `company_registration_country` | keyword | company | 主体注册国（严禁与披露机关法域混写一字段） |
| `registration_status` | keyword | company | 两态 `active`/`unverified`（快照投影，带 as_of；数据现实见 company-api.md 字段值词表，中文状态词不入门） |
| `industry_naics` / `industry_cn` | keyword | company | 行业双轨（US NAICS / CN 国民经济分类） |
| `established_year` | range | company | 成立年 |
| `employee_count` / `revenue_latest` | range | company | 规模区间（覆盖随源走，未具备≠不符合） |
| `stock_code` / `us_ticker` / `isin` | keyword | company | 证券标识**经 `company_listing` 解析回主体**（§5.3，不作合并键） |
| `doc_class` | keyword | disclosure_document | §5.2 受控词表（问询函/行政处罚决定/市场禁入/8-K…） |
| `issuer_agency` | keyword | disclosure_document | 发文机关（CSRC/上交所/深交所/SEC/FCA…） |
| `doc_date` | range | disclosure_document | 文档公布日（事件语义，§5.4） |
| `disclosed_company_id` | keyword | disclosure_document | 披露指向主体（强键优先，名称归一候选须回传依据） |
| `kw` | 全文 | disclosure_document | 全文检索第 4 维（见下段；当前 title LIKE 兜底，FTS5 全文层后续） |
| `qtype` | keyword | qualification | 资质类型（高企/小巨人/专精特新…，43 值） |
| `qualification_year` | range | qualification | 资质年度（如小巨人批次年） |
| `province` | keyword | qualification | 省级行政区（名单源直录） |
| `license_no` | keyword | qualification | 许可证号（经营许可等） |
| `issuing_authority` | keyword | qualification | 颁发机关 |
| `effective_from` / `effective_until` | range | qualification | 有效期区间（active/expired 投影） |
| `risk_*`（白名单） | range | company | 被问询/被处罚/被禁入计数（P2，§5.2） |
| `source` / `source_observed_at` | keyword / range | 全部 | 源与观测时间（快照/事件/区间三类语义见 §5.4） |

**全文检索**是 disclosure_document 专属第 4 维：`kw`（FTS5 trigram，≥3 字 CJK 子串；2 字词 LIKE 兜底）——命中窗口即 T2 引文，不另设「搜索动词」（对辩裁定：检索是 search 的参数不是新操作）。

facets 建议首发：`doc_class`、`issuer_agency`、`doc_date(年)`、`qtype`、`company_registration_country`、`registration_status`。

## 10. 用例矩阵与验收条件

用例编号只代表用户任务；覆盖缺口进 §4 矩阵、交付格式进 §11 T 层契约，都不占用例编号。

| # | 用例 | 验收要点 | 阶段 |
|---|---|---|---|
| C-01 | **找相似企业（lookalike）** | 种子名单 + qualification 聚类 + edge 扩展；联系方式缺口 L2 只补重点实体；每行四元 | ✅ 可跑（`lead-export`） |
| C-02 | **披露检索：谁被问询/被处罚/被点名** | `record_kind=disclosure_document` + `kw`+`doc_class`+主体+时间窗；T1 卡片四元；负面极性不进 `status='有效'` | **P1 待建**（rec_type 已注册 v2.1.6；剩 doc_fts + domain-export 落地） |
| C-03 | **供应链/集团关系扩展** | EX-21 子公司 + 年报供应链 edge；弱键（PARENT 名字）挂接不卖集团事实（api.md §2） | ✅ 可跑 |
| C-04 | **企业档案（主体→全画像）** | `read` + `GET /company/{id}/facts` 委托各域 read 层级，不另定义字段 | ✅ 雏形（`export-profile`）→ P2 接口化 |
| C-05 | **资质/名单条件筛选** | qtype/issuing_authority/有效期组合；过期资质不得混入有效集合 | ✅ 可跑（`lead-export qual`） |
| C-06 | 制裁/执法名单筛查 | **委托 `legal` 域** screen（CSL/FSD/SEC）；本域供主体解析与档案聚合 | legal 域 L-01 承接 |

商业分层：L1 全部免费公开流；L2 企查查/天眼查、Apollo/ZoomInfo 按需补全（只补重点实体）；L3 单家研判后置（§13）。

## 11. 对外接口（本域）

跨域契约（三动词/T 层四元/Filter DSL/匹配六态）见 [api.md](api.md)，此处只写 company 专有部分：

```
POST /company/search     filters=§9；facets/facets_only；mode:"screen"（批量名单筛查）
                         record_kind = company | disclosure_document | qualification
                         （披露检索 = record_kind:disclosure_document + kw 全文）
POST /company/read       target:{type:"company", id} + level=tier1|2|3
POST /company/ask        P1 未启用
GET  /company/{id}/facts 统一企业档案入口：委托各域 read 层级（api.md §1），不另定义字段
```

T 层内容（企业主键聚合；T1 也带证据短锚点）：

| 层 | company 内容 |
|---|---|
| T1 | 主体卡：法定名/注册号/注册国/成立年/行业/企业状态 + 上市状态 + 资质摘要（高企/小巨人…）+ 风险信号计数（被问询/被处罚，`risk_*` 标注）+ 来源覆盖 + 「未覆盖 ≠ 无风险」 |
| T2 | qualification 明细（qtype/机关/有效期/证据引文）；disclosure_document 明细（doc_class/日期/标题/kw 命中窗口引文 200-500 字/文本锚点）；edge 明细（子公司/客户/供应商 + 挂接依据 edge/断言等级） |
| T3 | 证据包：raw_path + 官方 URL + sha256 + 抓取时间 + 源批次 + 表/行/段落锚点；披露文档走 `text_ref` → 文本层 `<file>.pdf.txt`（§6），`doc_tokens` 供预算 |

## 12. domain-spec 与 CLI（P1）

`company.domain-spec.json` 受控字段表由本文 §9/§10 生成或反向校验（本文为唯一真源）。

```text
# 披露检索（C-02）
node harvest/shared/domain-export.mjs company search \
  --filter 'doc_class=行政处罚决定' --filter 'doc_date>=2024-01-01' \
  --facets doc_class,issuer_agency --level tier1 --fmt csv -o cases.csv

# 全文 + 主体（嵌套 DSL 走 --filter-json 唯一权威入口）
node harvest/shared/domain-export.mjs company search --filter-json q.json \
  --limit 200 --cursor …        # q.json = {record_kind:"disclosure_document", kw:"资金占用",
                                #            disclosed_company_id:"<company_id>", doc_date:{gte:"2024-01-01"}}

# 主体档案（C-04）
node harvest/shared/domain-export.mjs company read --target company:<id> --level tier2

# 批量名单筛查（C-01/C-06 前置：主体解析）
node harvest/shared/domain-export.mjs company search --mode screen --input suppliers.jsonl \
  --level tier1 --fmt jsonl -o screen.jsonl
```

## 13. 商业分层

| 层 | 任务 | 工具 | 边界 |
|---|---|---|---|
| L1 | 各国登记/披露/名单免费公开流灌库 | 本域全部源 | 绝不动付费 API |
| L2 | 按需补联系方式/深度字段 | 企查查/天眼查（CN）、Apollo/ZoomInfo（US） | 按条计费，只补重点实体（C-01 已论证缺口） |
| L3 | 单家综合研判 | Agent + L1/L2 | 后置 |

## 14. 合规与红线（落到数据层）

- 个人信息：采集端剥除（董监高姓名留任职事实、不留联系方式；处罚当事人只留 qa 标记）。
- 交易所/披露源条款：礼貌速率逐文档拉取、不做镜像（HKEXnews README 先例）；SZSE/SSE WAF 指纹问题走浏览器真实请求复刻，不做规避性绕行。
- 政府作品（SEC 执法、CSRC 处罚决定、EU 名单）公有领域/官方发布，可收录并回链。

## 15. 现状盘点与待办

### 15.1 盘点（2026-10-14 实查）

| 指标 | 值 | 查法 |
|---|---|---|
| 企业主体 | 297,973（中国 230,277 / TW 42,689 / 美国 9,100 / KR 3,966 / 港上市他国注册 KY·BM·CN 等 2,800+ / 国别未定 5,907） | `SELECT count(*) FROM company` |
| 强键 identifier | 82,232 行 / 66,524 主体（tw_uscc 42,699 · cik 8,031 · uscc 6,309 · dart_corp_code 3,991 · kr_brn 3,953 · kr_jurir_no 3,952） | `identifier` |
| 上市 company_listing | 15,443 行 / 15,434 主体（A股 cninfo + KRX 2,670 + HKEX 2,829 + ASX 2,047 + TPEx 1,254 + TWSE 1,086） | `company_listing` |
| 资质 | 475,298（43 qtype） | `qualification` |
| 关系 | edge 55,095 / company_relationship 47,362 / relationship_assertion 86,268 | 各表 |
| 证据 | evidence 70,910 | `evidence` |
| 文档 | doc 3,639（招股书 3,314 / 年报 239） | `doc` |
| UK staging | attribute_fact 35,750,419 行（未入库） | staging manifest 账本 |
| raw 规模 | 9.2GB+（SEC 执法 +884MB，2026-10-13） | `du -sh` |

> 2026-10-14 增量：+52,612 主体（KR 3,966 / TW 43,775 / AU 2,047 / HK 2,824，域通道 promote-staging-v2 落库）；同日修复跨country错并 78 处（twse/asx 旧引擎无国别约束名称匹配所致，修复后重推，零污染——tmp/probe-company-domain/repair-merge-v2.mjs）。

### 15.2 待办（按阻塞排序）

1. **披露线 P0**：~~CSRC 处罚 sweep → 双批发射~~ ✅（2026-10-15，docs 2,408 + actions 2,402，§4.2）→ 沪深问询探针收尾 → SEC 执法 parse→staging（raw 已满账，只欠发射）。
2. FTS5 检索层 + `company search record_kind=disclosure_document` 出口（C-02，§10/§11）。
3. filings 线更新接 due（fullindex 当前季刷新 + submissions 增量锚点）。
4. `company.domain-spec.json` 由 §9/§10 生成（domain-export CLI 落地时）。
5. **country 形态归一**：`company.country` 三形并存（中文「中国/美国」239k · ISO2 `TW/KR/KY/CN…` 50k · 英文名 `United Kingdom/China/Germany…` ~1.5k）+ SEC EX-21 表头脏值 `'`×212——canonical = ISO 3166-1 alpha-2（v2.1 §3.1 方向）。不归一则 tier-3 跨源永不合并（China ≠ 中国 ≠ CN 三键各立门户）。
6. **identifier 存量证券键迁出**：us_ticker 7,638 + stock_code 5,557 + ticker 102 = 13,297 行违反强键闭集（§5.3「证券键绝不进 identifier」，旧 SEC/cninfo promote 遗留）——迁 company_listing 侧或删除，防跨所同码错并复活。

### 15.3 开放问题

1. ~~`doc_class` 词表归本域还是各垂直自持前缀？~~ **已裁定（2026-10-13）：全量归本域**，其他域经 `disclosure_document` 引用原文、只加本域视角字段（§5.2 词表归属裁定）。
2. `attribute_code::risk_*` 白名单粒度（计数 vs 最近事件 vs 双轨）。
3. UK 3,575 万行入库的批次切分与持锁策略（DB 单写锁约束）。

## 变更日志

- 2026-11-03：**0.3.30 SDK 双面批（company 21→23 面）——NZ Companies Office 登记册**`nzco_companies`（登记册搜索：canonical 全参集必带——裸 ?q= 空匹配；公司号 + NZBN 双官方键；登记册自词状态 Registered/Removed 原样保留；分页器自语汇 start×limit∈{5,15} 双值实测、其余不设防不运）+ `nzco_directors`（现役董事：H1 三确认防跨公司错挂、全名/法定公开居住地址/任命日原词；ceased 区异构天然不进）——研究自评 P1 7/7、公司主档第 15 国；探针 tmp/probe-company-0330/；卡片与实收见 company-thirdparty-api-design.md。
- 2026-10-19：**立第三方 API 集成册 `company-thirdparty-api-design.md`**（域文档第 4 类，healthcare 册范式 + agy 独立评审 + WebSearch 现况核）——四接入模式/五问判据+存储-vs-API 第⑥问/11 卡片（P0 四件全 keyless：GLEIF 家族扩展=名称反查+股权控制链、EDGAR FTS 全文例外放行、USAspending 联邦生意、FDIC BankFind；P1 SAM.gov 日额分层+FCA Register）/划转排除暂缓 13 项防翻案（CourtListener→legal、TED→procurement、FINRA 排除、companyfacts 暂缓等）；CN keyless 不存在诚实结论与 gsxt 分流策略；Snapshot-on-Hit 升格即快照机制**待用户拍板**。
- 2026-10-15：**CSRC 监管决定书 staging 双批发射**（`harvest/cn/csrc/staging.mjs`，SEC 家范式）：docs 批 `2026-10-13-penalty-decisions-docs-v21` 本域 disclosure_document **2,408 行**（doc_family=csrc_penalty_decision/csrc_ban_decision，document_key=doc_id）+ actions 批 enforcement_action **2,402 行归 `legal` 域**（agency=CSRC，legal.md 同日志）；reconsider 1,540 行政复议留 raw 不发；红线机检绿——subject 有名 1,019 行全公司零个人混入（纯个人案 1,362 subject null+qa flag）、个人挂靠单位进 party.org 1,544 条；罚没金额 P1 恒 null（宁缺毋造）。§4.2/§15.2-1 同步。
- 2026-10-14：**raw 样本包立包** `docs/domains/samples/company/`（9 件：GLEIF cursor 页 / OpenRegister jsonl（officers 脱敏保键形）/ FIRDS FULINS_C XML 头 / NTA zenkoku 表头行 / GSXT ekeyareas 一页 / 山东 10 地市企业级文件并档 / 河北工信公告 docx / CSRC 处罚决定 html / HKEXnews 年报前 4 页；个体工商户不进行值）。**三缺陷入 README 注记**：KBO `download_cbe.zip`=HTML 跳转页且 v2 批空（挂重采）、GSXT ekeyareas 仅 125 文件 2,686 行（稀疏）、山东青岛空批。§4 引用同步。
- 2026-10-14（三）：**立对外版 API 参考 `company-api.md`**（用户裁定：API 文档要对外）——覆盖声明/快速开始/三记录层/字段值词表（数据现实版）/分页/三层 read/screen 六态/错误/时效诚实声明；§9 两处对齐数据现实（country 三形态+脏值、registration_status 两态）并挂对外参考指针。
- 2026-10-14（二）：**api.md §5 P1 CLI 本域落地**——`harvest/domains/company/{export.mjs,domain-spec.json}` + 引擎 `harvest/shared/domain-export.mjs`；db 补 qualification(company_id,qtype)/(qtype) 与 doc(company_id) 热径索引；同层多字段单 EXISTS 同锚（qtype+province 命中同一资质行，跨行泄漏修复）；C-02 披露检索 kw 走 title LIKE（FTS5 全文层仍为后续）。
- 2026-10-14：域治理三件套（`docs/domains/registry.json` 机器真源 + `check-domains.mjs` 三方校验 + manifest `domain_code` v2.1.8）与本域通道轴 `harvest/domains/company/`（promote/qa 泛化引擎）落地；KR·TW·AU·HK 四线 promote 入库 +52,612 主体；跨country错并修复重推（国别未知不做名称匹配）；§15.1 刷新，country 形态归一与 identifier 证券键迁出入待办 §15.2-5/6。
- 2026-10-13：立文。披露层缺口盘点与 raw/更新/检索设计同日落 `docs/research/披露检索线-raw与更新设计.md`（本文 §4.2/§5.1/§7 引用其为准）。
- 2026-10-13：改并列结构（用户裁定：取消底座域概念，company/legal/esg/healthcare 并列）。定位改为「登记+披露」；rec_type 主场表述撤销（词表归 staging-schema 总契约）；制裁名单与筛查用例划 `legal` 域；`esg.md`/`legal.md` 同批立文。
- 2026-10-13：**并入 api.md 总纲范式**（用户裁定：披露接口归企业这条线）。§9-§12 重构为 受控筛选字段/用例矩阵/对外接口/domain-spec 四节（对齐 esg/legal）；用例 UC-01~05 改编号 C-01~06，制裁筛查委托 legal 域；`doc_class` 词表归属开放问题裁定：**全量归本域**（§5.2）；kw 全文定为 search 参数而非新动词。原 §10-§12 顺移 §13-§15。
