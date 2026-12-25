# company 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`；消费方盘点=自引用闭环无外部用户、0.1.6 行为 / 0.2.1 命名两次分叉）。本文 Node `service/` 双栈表述自此为历史记录；选型/机制/限流/缓存真源仍有效，由 Python 实现承接。

> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/company/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。

> 状态：v2（2026-10-19 二轮用户裁定：**key 注册型源不进路线**——SAM.gov/FCA/PatentsView/DOL 四卡降 watch，company 服务层第三方面收紧为 M1 keyless-only，Wave 1 四件同日交付；v1 同日立项：桌面调研 + agy 独立评审 + WebSearch 现况核——SAM.gov 日额度分层、CourtListener 2026-05 砍额度、FCA 50req/10s、OpenSanctions CC BY-NC 4.0 均已核）
> 立项语境（2026-10-19 用户裁定链）：存储 vs API 准则——要成为证据锚定事实（raw_path+sha256+locator）的走 harvest 批线下载存储；点查/最新值/偶发全文检索走第三方 API 实时面（service 层）。每域一册第三方 API 集成设计（healthcare 册为范式，见 §9）。
> 文档类：`docs/domains/<domain>-thirdparty-api-design.md`（域文档第 4 类，见 §9）；前读：[company.md](company.md)（主档）+ [company-api.md](company-api.md) §8（enrichment 能力登记）+ [healthcare-thirdparty-api-design.md](healthcare-thirdparty-api-design.md)（范式册，机制真源 §8.1 SDK 设计不复述）。

## 1. 定位与边界

**管什么**：company 服务层（company-api.md 检索契约 → 网关 → MCP）背后的第三方**实时查询与归一层**——对外工具回答不了的增量问题（联邦生意往来、监管名册现值、全文偶发检索、股权控制链），现场打第三方 API，配上 join 逻辑。

**不管什么**：
- 批量收割。CN/US/UK/JP/KR/TW/EU 等已入仓源走 harvest 批通道（§6 对照表），见 company.md §源。
- ESG 评级（esg 域册）、政府采购（procurement 域册，TED 等）、法院诉讼（legal 域册，CourtListener 等）——各归各册，本文只留跨域指针（§5）。

**CN keyless 诚实结论**（与 healthcare 册同判）：面向全量企业工商登记的「免费、公开、标准 RESTful、无验证码」官方 API **不存在**。gsxt 定位是公众查验终端而非数据开放平台（三定律窗口，见 memory gsxt-affiche-api-window）；地方开放平台只出脱敏静态离线文件；信用中国查询是验证码门控非批量源（memory creditchina-query-captcha-dead-end）。商业聚合（天眼查/企查查/启信宝）全付费 = M4 远期，不立卡。**分流策略**：上市主体放弃 gsxt 走交易所披露面（已全量入仓）；非上市主体严禁在线撞 gsxt，服务层只读本地 staging，未命中回「离线任务排队」。

**存储 vs API 准则（用户既定）+ 两条补充裁定建议**：
- 既定：证据锚定事实 → 批线存储；点查/最新/偶发 FTS → API 实时面。
- **补充一（openFDA 先例劈开；2026-11-17 翻案）**：healthcare 的「本地已有语料→查询面暂缓」先例在 company 域按数据形态二分——~~结构化指标点查维持暂缓~~（SEC XBRL companyfacts：本地已季度批量收 XBRL，staging 查询成本远低于维护在线客户端）→ **2026-11-17 批 E8 翻案重启上 SDK**（四面上线 0.3.66，见 §4.44）：三前提全塌——E: 盘失窃本地 XBRL 快照灭失、MCP hub.py PATH_ALLOWLIST 查无财报路径、用户裁定 keyless 照旧上；**非结构化全文检索例外放行**（EDGAR FTS：本地不建 TB 级倒排索引就替代不了官方全文秒查，借官方算力当外部只读索引面）。
- **补充二（Snapshot-on-Hit 升格即快照，待用户拍板）**：第三方 API 命中若被升格为实体档案事实（写入我们库），该次 raw 响应 + 请求报文 + 时间戳须落 `data/raw/<provider>/snapshot-<批>/` 并算 sha256，补齐证据四元——不落盘的查询只许作前端展示，不许作档案依据。**此机制跨 store/API 边界，立项待用户裁定后进服务契约**。

## 2. 接入模式（四型，同 healthcare §2）

| 模式 | 形态 | company 当前归属 |
|---|---|---|
| M1 keyless 直查（SDK 式） | 无凭证，礼貌并发 + 缓存 | **GLEIF 家族、EDGAR FTS、USAspending、FDIC BankFind（Wave 1 已交付）+ Wikidata（P2 唯一存项）—— company 主形态** |
| M2 中心单 key + 缓存 | 一枚免费 key，配额天花板已超需求 | **零家在路线**（2026-10-19 裁定：key 注册型不进）——SAM.gov / FCA / PatentsView / DOL 卡降 watch（§5）；机制为 healthcare M2 家与触发式重启保留 |
| M3 key 池 | 多 key 轮换 + 预算账本 | 当前零家需要且零家 ToS 过审（spec 引 healthcare §7，不复制） |
| M4 协商扩容 / 付费档 | 商业许可、商业数据采购 | OpenSanctions（商用许可）、天眼查/企查查/启信宝、OpenCorporates（远期 watch） |

## 3. 选型判据（五问，每卡照此填）

① **join 价值**：与我们语料哪个字段拼得上（拼不上 = 不做）；② **key 负担**：要不要凭证、要不要审批、key 生命周期（SAM.gov 90 天轮换这类要进运维账）——**2026-10-19 裁定升格为硬门：要注册账号/key 的源不进路线**（keyless-only；与 healthcare BYOK 否决案「用户自己申请 key，封装就没有意义」同构），此类卡一律降 watch 触发式；③ **限流算术**：预测需求 / 配额天花板（<50% 才算从容）；④ **许可**：商用是否被默认条款排除；⑤ **缓存性**：主键是否不可变、有无版本化全量可本地化。company 域附加第⑥问：**存储 vs API**——同一数据我们批量线是否已收（已收且结构化 → 先吃本地，同源双面仅限增量/点查场景立项）。

## 4. 候选卡片

### 4.1 GLEIF 家族扩展——P0：从单点校验升级为「名称归一 + 股权控制链」枢纽
- **现状**：`service/company/thirdparty/gleif.mjs` 已落 `resolve kind=lei`（已知 LEI → 实体身份卡，keyless 1 rps/burst 2，TTL 7 天，2026-10-16 实测 undici 200 无 TLS 门控）。
- **扩展（agy 评审最大增量）**：GLEIF API 同一 base（`api.gleif.org/api/v1`）还有两张面——**名称模糊反查**（`/lei-records?filter[entity.legalName]=` + `/matchings` 模糊匹配服务）与**股权控制链**（`/relationship-records` / `lei-records/{lei}?include=direct-parent,ultimate-parent` 直接/终极母公司）——全网唯一免费官方全球企业母子控制链 API。我们 CN/US/EU 语料的股权穿透（境外架构、关联方图谱）目前无解，此面即解。
- **key**：无。**限流**：无公布配额 fair-use，维持自设 1-2 rps。**缓存**：LEI 记录 TTL 7 天现值；关系链变更频率低，TTL 放宽 7-30 天。
- **审计批 C #7 对账（2026-10-21，resolve lei 面六步；上游自描述=live 键面 + filter 值域实探）**：
  - **①③ 字段映射**：**P2-8 已修（0.1.9）**——`registration.last_update` 旧读上游不存在的 `reg.lastUpdate` → 恒 null（真键 `lastUpdateDate`，EQUINOR ASA 实值 2026-09-16T13:20:00Z）；双栈修复，Node 侧拆纯映射 `cardFromUpstream` 供离线测。其余 14 映射键全对（registeredAt.id=LOU RA 码、registeredAs 带空格原样、creationDate ISO 截 10 位）。
  - **② 值域**（filter[...] total 实探）：`entity.status` 二值 {ACTIVE 3.20M, INACTIVE 256K}；`registration.status` 六值 {ISSUED 1.99M, LAPSED 1.21M, RETIRED 257K, DUPLICATE 6.5K, ANNULLED 1.7K, MERGED 0}——**TRANSFERRED 非法值**；`entity.category` 四值 {GENERAL, BRANCH, FUND, SOLE_PROPRIETOR}（ISO 第五值长名两种拼写均 400，未滤得）。同卡双口径活例：Equinor Fond registration=LAPSED 而 entity=ACTIVE。
  - **⑤⑥**：docs 站 resolve-lei 示例补 `last_update` 真值行 + notes 补「entity_status 运营口径 vs registration.status 发放口径」一句；verify 活体针「last_update 非 null」。
- **审计批 C #8 对账（2026-10-21，resolve name 面；同 provider 第二脸）**：
  - **② 匹配语义定谳**：`filter[entity.legalName]`=**词元级匹配非子串**——「Fond」3,498 命中而「ond」仅 4（词元等值）；词序无关（「ASA Equinor」=「EQUINOR ASA」=1）；变音符折叠（nor 命中 Nör）；`%`/`_` 词元内通配（Equi% → 41）。与 EITI 子串 LIKE 不同门，docs 面已分写。
  - **②④ P3-12 已修（0.1.9）**：**page[size] 真限=200**（实探 201→400、200 全发 200 行）——前钳 100 且 CLI help 记「真限 100」系误记（eiti `_size` 同病灶第二例），双栈改钳 200；**Node 补 `limit_applied` 回显**（Python 本有，双栈分叉收口）。
  - **③**：candidates 映射 5 键全对；total 取 meta.pagination.total（截断可见）。
  - **⑤⑥**：docs 站 resolve-name notes/boundary 补词元语义+通配符+200 上限，示例补 `limit_applied`；verify 活体针「limit_applied 回显」；Node 拆纯映射 `candidatesFromUpstream`+`namePageSize` 供离线测。
- **审计批 C #9 对账（2026-10-21，related parent 面；同 provider 第三脸）**：
  - **② 值域三态定谳**：`relationships['direct-parent'].data` 有三形状——真母公司 `{type:"lei-records"}`（Bloomberg Finance→Bloomberg L.P./Bloomberg Inc.）；**自报无母公司=reporting-exceptions**（Equinor，id 形如 `LEI|7|<sha>|DIRECT_ACCOUNTING_CONSOLIDATION_PARENT|`）；缺席。另出土 `direct-children`/`ultimate-children`/`isins` 关系（未实现，备将来）。
  - **①④ P1-4 已修（0.1.10）**：旧 include= 道把 reporting-exception id 当 LEI 铺给用户（`direct_parent.lei` 与 reason 双中招，双栈同病；实害坐实 2026-10-21）——**改道专用端点** `/lei-records/{lei}/direct-parent|ultimate-parent`（各回母公司**全卡**、无母公司 404→诚实 null），N+1 补查同步消失（旧 3 连发→2 连发）。Node 拆纯映射 `parentCardFromUpstream`。
  - **③**：专用端点数据形状同 lookup 全卡（复用 `cardFromUpstream` 路径）。
  - **⑤⑥**：docs 站 parent notes 改「专用端点直出母卡」、boundary 补「自报无母公司（reporting exception）→ 诚实 null」；verify 活体针「direct_parent: null」；离线双测各+1（旧 include 道测随改道重写）。
- **join**：名称 → LEI → `direct/ultimate parent` ↔ 我们各法域主体的关联方/母子公司识别。
- **端点细则（relationship 请求参数形状）接入时首验**。**模式 M1**。

### 4.2 SEC EDGAR Full-Text Search（efts.sec.gov）——P0：全文检索例外放行首件
- **用途**：2001+ 全部申报文件正文级检索（10-K/8-K/DEF 14A 内文里查公司名/条款/实体提及）——「哪些公司财报里提到过 X 供应商」类问题直答。§1 补充一的「全文检索例外」就是为它立的。
- **端点**：`https://efts.sec.gov/LATEST/search-index?q=<词>&forms=<型>&dateRange/custom startdt/enddt`；响应 JSON `hits.hits[]`（`_source` 带 ciks/display_names/file_date/file_type/adsh），adsh 直拼我们 sec 语料的 accession 键。
- **key**：无。**限流**：官方公平访问政策 **10 req/s 封顶、UA 必带**（与已入仓 sec 批线同一政策家族）。已核（2026-10-19）。
- **join**：CIK/adsh ↔ sec 全家桶语料（submissions/XBRL/10-K 索引）。
- **模式 M1**。

### 4.3 USAspending——P0：联邦生意往来穿透（用户点名「关联查询有用」的本命面）
- **用途**：联邦合同/拨款/直接支付按受款人检索与汇总——「这家公司在联邦政府有多少生意、哪些机构买的」。
- **端点**：`api.usaspending.gov`——`/v2/autocomplete/recipient/`（名称→recipient hash/UEI）→ `/v2/search/spending_by_award/`（POST 过滤）→ `/v2/recipient/<id>/`（受款人档案汇总）。
- **key**：**无（已核 2026-10-19）**；免 key 档 ~1,000 req/hr/IP + 30 req/5s 突发，够点查量级；要提额挂免费 api.data.gov key。
- **审计批 C #13 对账（2026-10-22，related fed_awards 面）**：
  - **② 值域两定谳**：①`page_metadata` **无 total**——仅 `{page, hasNext, last_record_unique_id, last_record_sort_value}` 分页游标，端点不给命中计数；②`time_period` 窗口语义=奖项时段与窗**有交集**（FY2021 窗 2020-10-01~2021-09-30 实测返回 Start Date 2018 年起的跨窗长期合同），非「始于窗内」。`recipient_search_text` 数组形状（422 教训）复核成立；autocomplete `uei/duns` 恒 null 复核成立（另出土 `recipient_level` 键 null 未映射）。响应自描述面：`limit` 回显 + `messages` 数组。
  - **①④ P3-17 已修（0.1.10）**：旧 `total_estimate` 名不副实（对象里根本没有 total）→ 更名 `page_metadata` + 顶层 `has_more`（hasNext）截断可见；reason 追加「（还有更多）」。Node 拆纯映射 `awardsFromUpstream`。
  - **③**：六键行映射全对（fields 请求即回显）；未映射键记录 internal_id/awarding_agency_id/agency_slug/spending_level。
  - **⑤⑥**：docs 例卡补 has_more + notes 补窗口交集语义（例卡数据本就是活证据——2007Q4 窗命中 2006 年起合同）；verify 活体针 has_more；离线双测各+1。
- **join**：公司名/UEI/CAGE ↔ sec 语料公司名；UEI 与 SAM.gov 卡（4.5）互为锚。
- **风险**：母子公司层级不合并——同名/集团误击，交由我们 join 层用 CIK/LEI 收窄，不做盲目名称直拼。
- **模式 M1**。

### 4.4 FDIC BankFind Suite——P0：银行机构归一
- **用途**：美国受保银行/储贷机构主档点查（法律名、总部、状态、CERT/RSSD/FDIC 证号）——「这个名字是哪家乡银行、还活着吗」。
- **端点**：`banks.data.fdic.gov/api/institutions`（filters + fields + 分页），文档 `banks.data.fdic.gov/docs/`。
- **key**：**无（已核 2026-10-19）**；限流无官方硬公布，社区口径 ~1,000 req/hr/IP 量级，响应带 rate-limit 头——接入首验对头取真值。
- **审计批 C #10 对账（2026-10-22，resolve cert 面）**：
  - **② 值域三定谳**：①`fields` 参数生效但 **null 值字段整个省略**——「缺席」与「null」不可分（SVB 无 ESTYMD 键，非空串非 "N/A"）；②**在业行 `ENDEFYMD='12/31/9999'` 哨兵**（BofA 3510 实测；直铺=每家活行都标 9999 终结）；③日期全 MDY 串（`'03/10/2023'`）跨区易误读。`meta.parameters` 回显请求参数（自描述对账凭据）。零命中= totals 0 + data []（非错误）。旧主机 banks.data.fdic.gov 仍 200（301 后共存）。
  - **①④ P3-14 已修（0.1.10）**：机构卡缺 `established_date`/`end_date`、日期直铺 MDY——双栈补 `mdyToIso`（MM/DD/YYYY→YYYY-MM-DD）+ 纯映射 `institutionFromUpstream`（8 键卡；**哨兵→null**，真终结日才落值；ENDEFYMD 口径=倒闭/退保/并购出族同径）。reason 已了结行追加终结日。
  - **③**：FIELDS 扩 `ESTYMD,ENDEFYMD`；双层 data 形状不变。
  - **⑤⑥**：docs 站 cert 例卡换 BofA 真值（established 1904-10-17/end null）；verify 活体针 SVB `end_date 2023-03-10`；离线双测各+1（哨兵/缺席/MDY 三态全覆盖）。
- **join**：机构名 ↔ fdic-edos 批线（我们已存其财务面）CERT 主键；与 FRB/OCC 执法线（fed/occ-enforcement）机构名对拼。
- **模式 M1**。

### 4.5 SAM.gov Entity API——watch（原 P1，2026-10-19 key 类裁定）：UEI 注册面锚点
- **用途**：联邦注册实体现值（UEI、CAGE、注册状态/到期）——USAspending 的注册面补充。
- **裁定（2026-10-19 用户）**：**key 注册型不进路线**——api.data.gov key + SAM 实体角色 + 90 天强制轮换 = 注册门槛叠加长期运维账，不值 UEI 点查；联邦生意面 USAspending keyless 已覆盖（4.3）。重启触发：UEI/CAGE 注册现值出现刚需 + 用户点头（量大则转 DATA_BANK 批线，同样要注册账号，一并触发再议）。
- **key/限流（已核 2026-10-19，比 agy 口径细，重启时用）**：api.data.gov 免费平台默认 1,000 req/hr，但 Entity API **按日计额**——无 SAM 角色 10 次/天（近乎不可用）、SAM 注册实体角色 1,000 次/天、federal 账号 10,000 次/天；**key 90 天强制轮换**（GSA 安全政策）→ 运维账本项。
- **批线替代**：SAM DATA_BANK 每周实体全量 extract——量大走 harvest 批线，API 面只留点查。**按真实查询量择一，不双建**。
- **join**：UEI/CAGE ↔ USAspending 受款人 ↔ sec 语料 EIN。
- **模式 M2（冻结，watch）**。

### 4.6 FCA Register——watch（原 P1，2026-10-19 key 类裁定）：UK 金融监管名册现值
- **用途**：FCA 受监管公司/个人/基金现值（FRN、权限 permissions、护照 passports、处罚史 disciplinary history）——companies-house 语料的监管名册对拼。
- **裁定（2026-10-19 用户）**：**key 注册型不进路线**——免费 key 仍须注册账号拿凭证，同门拦下。重启触发：FRN/permissions 现值刚需 + 用户点头（key 本身是 openFDA 级轻量自助档、无轮换 treadmill，重启成本低）。
- **端点**：`register.fca.org.uk/services/V0.1/`——`Search`（name+type）+ `Firm/{FRN}` 及 Address/Permissions/Regulators/DisciplinaryHistory 等子资源 + `Individuals/{IRN}` + `CIS/{PRN}`。
- **key**：免费自助注册（`register.fca.org.uk/Developer/s/`，Salesforce 门户；`X-Auth-Email` + `X-Auth-Key` 头）。已核（2026-10-19）。
- **限流**：**50 req/10s**，429 后 ~1 分钟封块，官方明示不提供提额。无 SLA。
- **join**：FRN/公司名 ↔ uk/companies-house CRN ↔ 名称模糊互查。
- **模式 M2（冻结，watch）**。

### 4.7 USPTO PatentsView——watch（原 P2，2026-10-19 key 类裁定）：技术资产信号（弱 join）
- **用途**：按受让人（assignee）查专利组合——「这家公司的专利活性」。
- **裁定**：2024 起强制注册 API key（patentsview.org）——key 类硬门拦下（§3 ②）；弱 join 本就触发式，损失小。
- **key/限流（重启时用）**：~45 req/min 口径。已核（2026-10-19）。
- **join**：受让人名 ↔ sec 语料公司名——**启发式弱 join**（受让人名不清洗、子公司挂名混乱），只作信号不作证据。
- **模式 M2（冻结，watch）**。

### 4.8 Wikidata SPARQL——P2：跨库身份跳板
- **用途**：组织名 → QID 消歧 + 官方 ID 互查（SEC CIK / LEI / 日本法人番号等属性链）——各法域 ID 体系间的公共跳板。
- **端点**：`query.wikidata.org/sparql`（keyless，查询 60s 超时，礼貌 1 rps 级）。
- **join**：QID ↔ CIK/LEI/法人番号 属性 ID 接入时首验具体属性号；命中结果长 TTL 缓存（身份映射慢变）。
- **风险**：众包噪声——只作提示候选，不作权威归一（权威归一是 GLEIF/各注册局的活）。
- **模式 M1**——**2026-10-19 裁定后 P2 唯一存项**（keyless 幸存；触发式，无排期）。

### 4.9 Open Ownership（BODS）——P2 待实测
- **价值**：受益所有权（BODS 标准）聚合库，穿境外离岸持股——GLEIF 关系链（只含申报了 LEI 的实体）的对偶补充。
- **现状**：搜索门户 + 批量下载件确认存在；**公开 REST API 形态待实测**（2026-10-19 检索口径不一致：门户可用、API 是否开放未证）。数据批量件本身也可走 harvest 批线（届时归批线，同 OFAC 处置）。
- **模式**：M1/M2 待证；证不出 API 面就转批线，不立 API 卡。若证出**须注册 key**，同落 2026-10-19 key 类裁定（watch，§5）。

### 4.10 DOL Enforcement——watch（原 P2，2026-10-19 key 类裁定）：劳工与安全执法面
- **用途**：劳工部执法行动（工资、安全）按雇主查询——补我们 enforcement 线（sec/fed/occ 之外的 DOL 域）。
- **裁定**：api.dol.gov 须注册 key——key 类硬门拦下（§3 ②）。
- **key（重启时用）**：api.dol.gov 免费注册 key；端点细则与限流接入时首验。
- **join**：雇主名/EIN ↔ sec 语料 ↔ osha-ita（我们已收 OSHA 严重伤害报告，DOL 家族同源）。
- **模式 M2（冻结，watch）**。

### 4.11 扩法域待实测（不占卡位）
- **Corporations Canada（ISED）**：联邦公司注册点查，补 G7 注册局面；API 形态待实测。
- **各国注册局面**按触发式接（问题触及该法域才建），同 healthcare §5 纪律。

### 4.12 Wave 4 四件（2026-10-23，agentdata 0.1.13）——欧盟 VAT 校验 + 欧英公共采购三面

用户点名六源评估（TED/FTS/CF/VIES/Comext/CH bulk）落地的四件 + 两件调研收口；ROR 卡回补（Wave 3 落地未建卡，行登记在 api.md §9.6/company-api.md §8）。

- **VIES（resolve kind=vat）**：欧盟委员会官方 VAT 在线校验（`ec.europa.eu/…/vies/rest-api/ms/{cc}/vat/{n}`，keyless）。语义三分：`isValid:true`→有效（成员国可以 `---` 遮蔽名址——DE 实测遮，诚实记 null）；`isValid:false + userError:INVALID`→合法答案「号无效」（ok:true 非错误）；`userError` 其他值（MS_UNAVAILABLE/TIME_OUT/并发限）→ `upstream_unavailable`（成员国系统未给出结论）。入参须带成员国前缀（希腊 **EL 非 GR** 透传不归一）；`requestIdentifier` 是官方留痕键。TTL 7 天。
- **TED v3（related kind=eu_tenders）**：欧盟公共采购公告（`api.ted.europa.eu/v3/notices/search` **POST expert search，keyless**）。三坑：GET 405（POST-only）；体 `{query, fields[], limit, page}` 且 fields 必须取自 eForms 枚举（错名 400 倾倒全 1,833 字段清单——错误体即文档）；值通配正则 `^[^*?]` 禁前导通配、尾通配=前缀匹配。返回文本字段是语言字典（{'deu':[…]}，展平优先 eng）。**旧封案翻案**：2026-10 的 429 三度封案与「v3 要 key ✗」都是旧面/_noticesfeed 面的结论——search 面本出口直通（procurement 册 2026-10-23 改记）。TTL 24h。
- **UK Find a Tender（related kind=uk_tenders）**：英国门槛上（WTO 线）采购 OCDS 面（`www.find-tender.service.gov.uk/api/1.0/ocdsReleasePackages`，keyless——旧记「另要 key」废）。参数闭集 `stages,limit,cursor,updatedFrom,updatedTo`；**无名称检索参数**→客户端买卖双边包含匹配（恒取满页 100 再过滤，`--limit 3` 取 3 条原页再滤几乎必空——首版实测教训）；日期须**整 ISO 时刻**（裸日期 400，SDK 自动补 T 时刻；单端可省服务端补 now）。TTL 24h。
- **UK Contracts Finder（related kind=uk_cf_tenders）**：英国门槛下小额合同 OCDS 面（`www.contractsfinder.service.gov.uk/Published/Notices/OCDS/Search`，keyless）。**端点翻案**：裸径 `/api/1.0/ocdsReleasePackages` 404、`api.contractsfinder` 主机 000——真工作面是 `/Published/Notices/OCDS/Search`（procurement 册二批 2026-10-20 已验、2026-10-23 复活体 200）；与 FTS 互补成 UK 全景。参数 `publishedFrom/To`（**裸日期合法**——与 FTS 相反）+cursor；**无窗口 releases 恒空**→缺省补近 7 天滚动窗；取页恒 100 同 FTS。supplier id 双形 GB-COH-（CH 号，直挂 harvest/uk/companies-house 批线）/GB-CFS-（CF 自有注册键）。TTL 24h。
- **join 纪律（三采购面同 fed_awards）**：名称拼接 buyer/supplier 面，母子集团不合并，落库前以 VAT（VIES 同键）/LEI/GB-COH 收窄。
- **评估未封两件**：Eurostat Comext（宏观贸易聚合无实体键→调研册 trade-flows）；UK Companies House 批量（已在 harvest 批线+调研册 uk-companies-bulk；API 面要 key→keyless-only 裁定排除，批量件面不受影响）。

### 4.13 欧洲国别注册册实时面三件（2026-10-29，agentdata 0.3.3）——CH Zefix + NO Brreg + FI YTJ

公司域补欧洲三国实时注册册面：瑞士 Zefix（商业公报官方同源 REST）、挪威 Enhetsregisteret（brreg 开放 API）、芬兰 PRH YTJ v3 开放 API。三源全 keyless、JSON、稳定标识齐（ehraid/组织号/businessId）；探针实锚 `tmp/probe-eu-reg-faces/`（2026-10-29）。PII 线实测：三源公开面均无身份证号（NO fnr 不回、只有出生日期；CH 高管不在公开面；FI 无个人槽）——注册册 person 面（董事/CEO+出生日期）可收。限流三源均无公布限额，礼貌档 0.5 rps / burst 2。

#### `ch_zefix_firm_search` — 瑞士 Zefix 企业名检索（辖域 CH）
- 参数：`--name` 必填；`--max-entries`（默认 100，上游回显生效）；`--offset`（maxOffset ~540,003=深度墙）。
- 形状：`{list[], hasMoreResults, offset, maxEntries}`；name **包含式匹配连历史名**（oldNames 也命中）；投影 15 列三键直出：`ehraid`（主档键，单档面入参）/`uid`（CHE 企业识别号）/`chid`（登记册 id）+name/restatus/注册地/法律形式等。
- 坑：status 两值 `EXISTIEREND`（在册）/`GELOESCHT`（已注销）——尽调负面信号在 restatus；检索行无地址详情，要全卡走 `ch_zefix_firm`。

```
agentdata company ch_zefix_firm_search --name "Nestle" --max-entries 3
```

#### `ch_zefix_firm` — Zefix 单档全卡（含并购双边；辖域 CH）
- 端点：`GET /firm/{ehraid}.json`（404=无此 ehraid）。
- 参数：`--ehraid` 必填（纯数字，本地校验）。
- 形状：purpose 全文/地址透传/`oldNames[]` 名称史（带 sequence_nr/translation）+**并购双边：`hasTakenOver[]`=本企业并入的前继、`wasTakenOverBy[]`=接管本企业的后继**——行带 ehraid/uid/chid 三键互指，可直接二跳。
- 坑：高管/董事**不在公开面**（Zefix 公开 REST 无此资源）；并购边是「注册事实」非「股权比例」（无 %，控股比例别处取证）。

```
agentdata company ch_zefix_firm --ehraid 347554
```

#### `no_brreg_enheter` — 挪威 Enhetsregisteret 主档（检索/单档双形；辖域 NO）
- 端点：`GET https://data.brreg.no/enhetsregisteret/api/enheter`（检索）/ `GET /enheter/{organisasjonsnummer}`（单档，404=无此号）。
- 参数：`--navn` XOR `--organisasjonsnummer`（同槽二选一）；检索另 `--page`（**0 基**）/`--size`（1-100 礼貌档）。
- 形状：**真参是挪威语 `?navn=`——`?name=` 400 valideringsfeil**（参数名不迁就英语）；检索面 HAL `{_embedded.enheter[], page:{number,size,totalElements,totalPages}}`；投影 40 键尽调卡：orgnr/navn/organisasjonsform/naeringskode1/antall_ansatte/注册日/konkurs（破产）/under_avvikling（清算）/under_tvangsavvikling（强制清算）/mva 注册位/overordnet_enhet（母组织边）/historiske_navn 名称史。
- 坑：9 位组织号本地校验（不足位/非数字=usage_error，不浪费一发）；空格分隔形自动剥；page 从 0 起（1 基习惯会静默跳页）。

```
agentdata company no_brreg_enheter --navn equinor --size 2
```

#### `no_brreg_roller` — 挪威角色面（董事/CEO/审计师；辖域 NO）
- 端点：`GET /enheter/{organisasjonsnummer}/roller`（404=无此号）。
- 参数：`--organisasjonsnummer` 必填。
- 形状：`rollegrupper[]` 按 `type.kode` 分组：`DAGL`=总经理、`STYR`=董事会（成员+CHAIR/DEPUTY/MAIN substitute 位）、`REVI`=审计师——**审计师常为公司（行带 organisasjonsnummer 而非人名）**；人行=`person.navn.{fornavn,etternavn 拼全名}`+`fodselsdato`（出生日期，公开面无 fnr 身份证号）+`erDoed`；`avregistrert`=退任位、`rekkefolge`=组内顺序位。
- 坑：退任成员仍在响应里（avregistrert 有值=历史行，别当在任）；审计师公司行无 person 槽是常态不是缺数。

```
agentdata company no_brreg_roller --organisasjonsnummer 923609016
```

#### `fi_ytj_companies` — 芬兰 YTJ v3（检索/直查同端点双查；辖域 FI）
- 端点：`GET https://avoindata.prh.fi/opendata-ytj-api/v3/companies?name=|businessId=`。
- 参数：`--name` XOR `--business-id`（同端点双查形态，一命令两面）。
- 形状：`{totalResults, companies[]}`；name **包含式连历史名/分支名**；行投影：`business_id`（嵌套对象 `{value, registrationDate, source}` 拆值，`0194099-3` 形）/`latest_name`=names[0]/`names[]` 全史（type 1 主名/3 分支名，带 version/endDate）/`main_business_line`（TOIMI4 码+三语描述取 en/fi）/company_forms/company_situations/registered_entries 三语描述合串/地址首行。
- 坑：**分页参数上游静默无视——`resultsFrom`/`maxResults` 字节级不生效实测（p63≡p200 md5 一致），页大小恒 ~63 行，`totalResults` 才是真总数**；大家族（如 nokia 系）单发取不全，须更精确名或 business_id 收窄——面不暴露假分页参。

```
agentdata company fi_ytj_companies --name nokia
```

### 4.14 FR annuaire 实时检索面（2026-10-29，agentdata 0.3.4）——recherche-entreprises

#### `fr_recherche_search` — 法国 annuaire-entreprises 官方聚合检索（q 一参通吃名称/人名/SIREN；辖域 FR）
- 端点：`GET https://recherche-entreprises.api.gouv.fr/search?q=&page=&per_page=&etat_administratif=`（etalab/DINUM=annuaire-entreprises.gouv.fr 搜索引擎背后的 API；**api.insee.fr 要 key 的 keyless 翻案面**；探针 tmp/probe-fr-recherche/）。
- 参数：`--q`（必填，名称/高管人名/SIREN 通吃）/`--page`（1 基）/`--per-page`（默认 10）/`--etat-administratif`（A 在册/C 注销）。
- 杀手级：**q=高管人名→跨企业任职图谱一跳**（"BERNARD DE SAINT AFFRIQUE"→37 家任职公司实测）；q=SIREN 精确直查（552032534→total 1；错误号=合法空答案）。
- 形状：`{results[], total_results, page, per_page, total_pages}` 闭式；行 30 键投影——siren/nom_complet/etat_administratif/date_creation·fermeture/nature_juridique（码）/categorie_entreprise（PME/ETI/GE）/tranche_effectif_salarie/NAF 双版/**dirigeants 双槽**（physique=nom/prenoms/**date_de_naissance 年-月粒度**/qualite/nationalite；morale=`{siren, denomination}`=**公司×公司董事边**+Commissaire aux comptes 审计师槽同形）/**finances{年:{ca,resultat_net}}**/tva（"FR…" 全号——SIRENE 月件无此列）/siren_conserve（前继键，透传）/siege（全址+lat/long+siret）/complements est_* 旗族/statut_diffusion（P=部分保密名址抹除）。
- 坑：**per_page 上游显式硬墙 1-25**（超限回法语自描述 erreur——本地先验省一发）；限速真实 burst 型 429 纯文本体+间歇 Connection reset（curl 35）——礼貌档 0.5 rps+退避 20-30s 即过，探针须请求间 sleep（2026-10-29 用户裁定基础限流纪律）；`matching_etablissements` 仅名称检索非空（SIREN 直查时空）。
- observed_at：2026-10-29（p1-p11；date_mise_a_jour 实测 T-1 日更）。

```
agentdata company fr_recherche_search --q danone
```

### 4.15 CO RUES + KR hometax 双国批（2026-10-30，agentdata 0.3.14）——拉美主档 + 韩国状态面

批定位：company 域国别谱扩容（拉美首件+韩国破零）；两面均 keyless、均无 transport 扩展（KR 消灭法探针两翻案后零依赖）。探针 tmp/probe-co-kr/（rues-sample/rues-juridica/rues-pj/hometax-samsung+消灭法双针）。

#### `co_rues_companies` — 哥伦比亚 RUES 商事登记主档（datos.gov.co Socrata）
- 端点：`GET https://www.datos.gov.co/resource/c82u-588k.json?$where=&$limit=&$offset=&$order=`（SODA 正门；datos.gov.co **非 CKAN 是 Socrata**——catalog v1 只是发现面；免 app token 可用）。全库 **9,436,330 行 36 列**；bulk 线（api/views rows.csv 无 Range）不在本面。
- 参数：`--where`（裸 SoQL 逐字透传，与基滤括号 AND 合并）/`--limit` 1-500/`--offset`≥0/`--order`（不吃 NULLS）——ny_open_data/secop 同 Socrata $-契约。
- **PII 双闸（红线，2026-10-30 实测钉）**：①默认基滤 `clase_identificacion='NIT'`——persona natural 行的 `numero_identificacion` 与 `nit` 列**同值=cedula 生份号**（实测 7174354），公司域面只收税实体行（个体户 bulk 需求走 harvest 批线）；②行整形剥离 `num_identificacion_representante_legal`（RL 的 cedula 号）——`representante_legal` 名字保留（officer 边，no_brreg roller 先例）。
- 形状：Socrata **按行省略 null 字段**（自然人行无 NIT/RL 列、法人行 RL 三列族显形）；公司行键=`codigo_camara×matricula`（登记键）+`numero_identificacion`（NIT）+`digito_verificacion`；画像=CIIU 主/次行业+`tipo_sociedad`/`organizacion_juridica` 两级法律形态+`estado_matricula`/`fecha_cancelacion` 状态族+`inscripcion_proponente`（投标人注册号，与 SECOP 供应商宇宙桥接）。无 total 回显不冒充（全库另探 `$select=count`）。
- 坑：无地址列（RUES 主档无场所址——场所件 nb3d--v3n7 639 万行另有 `propietario` 族，批线候选非本面）；许可 **CC-BY-SA 传染性**——站点分发分轨，SDK 查询面不受限。
- observed_at：2026-10-30（三针列形状实证；rowsUpdatedAt 2026-10-02）。

```
agentdata company co_rues_companies --where "razon_social like '%BANCOL%'" --limit 5
```

#### `kr_hometax_biz_status` — 韩国国税厅 사업자등록상태（휴폐업/과세유형）匿名单发
- 端点：`POST https://hometax.go.kr/wqAction.do?actionId=ATTABZAA001R08&screenId=UTEABAAA13&popupYn=false&realScreenId=`（**裸域**——teht. 子域匿名死路；actionId 族在查询串）+七字段平铺 JSON 体（`dongCode`=10 位号中段 2 位/`txprDscmNo`=10 位事业者号/四常量）。
- 参数：`--biz-no`（必填，10 位数字，3-2-5 连字符可省如 `124-81-00998`）。
- **四态全是 result=S 合法答案（非错误）**：营业=「부가가치세 일반과세자 입니다.」（일반/간이/과세특례 과세유형族）；闭业=「폐업자 (…, 폐업일자:YYYY-MM-DD)」（**ISO 日期正则直抽** closed_date）；未注册=「국세청에 등록되지 않은…」（registered=False，VIES INVALID 同族语义）；error=形状残缺原句透传不自答。`txprNm` 匿名恒 null（不泄业主名）。
- **SDK 层翻案两则（2026-10-30 消灭法探针，覆写 harvest 配方）**：①EverSafe 拖尾（JSON 体后缀 42 位 hash）**非必须**——无拖尾裸 POST 200+S 正确态（hometaxbot 混淆 k4 是烟幕）；②浏览器 UA **非必须**——urllib 缺省 UA 直过（非 FAA/JFTC 头指纹门族）。响应=**UTF-8 JSON**（Content-Type 自证；旧 cp949 观察属他 action）。
- 定位：按名单 enrich 状态列（휴폐업现值）非 roster 源；批次 100 건 actionId 已漂移未开挖。坑：`pubcUserNo=""` 空串与 `userReqInfoVO={}` 空对象须原样随体（call_provider 只滤 None）。
- observed_at：2026-10-30（三星 124-81-00998=S 营业一般纳税人+消灭法双针）。

### 4.16 NZ Companies Office 双面批（2026-11-03，agentdata 0.3.30）——公司主档第 15 国（南太平洋破零）

批定位：研究自评 P1 7/7（公司主档登记册线最高分）；两面均 keyless、均无 transport 扩展（诚实 agentdata UA 直过——无 UA/头指纹门，occ.gov 同款礼貌姿态）。探针 tmp/probe-nzco/（研究）+ tmp/probe-company-0330/（实现+真机双发）。

#### `nzco_companies` — 新西兰 Companies Register 登记册搜索（辖域 NZ）
- 端点：`GET https://app.companiesoffice.govt.nz/companies/app/ui/pages/companies/search`（UI 服务面，无公开 API 契约）——**canonical 全参集必带** `mode=standard&type=entities&q=<term>&advancedPanel=true&entityTypes=ALL`：裸 `?q=` 回**空匹配页**（非错误；研究探针钉）。首页省略 `start`/`limit`（省略=上游缺省 15 行，非发 0）。
- 参数：`--q`（必填名称子串）/`--entity-types` ∈ {ALL, LTD, UNLTD, COOP, ASIC, NON_ASIC}（**过滤器表单自语汇 checkbox 码**：LTD/UNLTD/COOP=NZ 本国、ASIC/NON_ASIC=海外注册）/`--start`（行偏移 ≥0，翻页器自语汇）/`--limit` ∈ **{5, 15}**（两值均真机实见；其余页容上游不设防不承诺——usage_error 墙）。
- 形状：**双官方键**——公司号（`viewCompanyDetails('<number>')` 锚抽）+ 16 位 NZBN（跨政府 join 键）；状态=**登记册自词 Registered/Removed 原样保留**（禁译 "Active"）；entityType span 嵌套在 entityInfo 内（NZ Limited Company 等）；地址 div 可选（部分行无）。`has_next`=翻页器自身 start 偏移最大值>当前（无 total 回执不冒充）。零命中=空页非错误（count=0、evidence=[]）。
- 坑：服务器渲染 HTML 三态解析（accept:"text" 通道）；entityInfo 形状未见（如 2007 前遗物无 NZBN）→ 键保号不造值（nzbn/status=null）。
- observed_at：2026-11-03（真机一发 `--q "air new zealand"`=**15 行首页+more pages**；116030 AIR NEW ZEALAND HOLIDAYS LIMITED—NZBN 9429032058956 (Removed) / 102153 (Registered)）。

```
agentdata company nzco_companies --q "air new zealand" --limit 15
```

#### `nzco_directors` — 现任董事名册（辖域 NZ）
- 端点：`GET .../companies/app/ui/pages/companies/<number>/directors`（404=upstream_not_found；`--company-number` 纯数字墙——"104799 = Air New Zealand Limited" 例句带在错误里）。
- 形状：页 H1=「<公司名> (<号>) <状态>」**三确认**——号不匹配即 upstream_error「refusing to attribute rows across companies」（防跨公司错挂）；现任董事=每块 `<td class="director">`：Full legal name（多行空白坍缩）/ Residential Address（**NZ 法定公开字段**，隐私法改后部分遮蔽——登记册现示原样逐字，不补不造）/ Appointment Date（**登记册自词原样**如 "01 May 2025"，不 ISO 化）。ceased 区异构标记（非 td.director 块）天然不进=只回现任。
- 定位：officer 边（no_brreg roller 先例）；PII 立场=法定公开名册逐字（co_sic 同款）。TTL：search 12h / directors 24h（新设主体先于董事变动入索引）。
- observed_at：2026-11-03（真机一发 104799=AIR NEW ZEALAND LIMITED (Registered) **8 现任董事**；Neal Anthony BARCLAY—01 May 2025—17 Bradey Road, Rd 1, Porirua, 5381, New Zealand）。

```
agentdata company nzco_directors --company-number 104799
```

```
agentdata company kr_hometax_biz_status --biz-no 124-81-00998
```

### 4.17 CZ ARES 双面批（2026-11-03，agentdata 0.3.32）——公司主档第 16 国（中东欧破零）

批定位：研究自评 P1 7/7（公司主档登记册线；册 `cz-ares-registry`）；两面均 keyless（捷克国家经济主体登记册的官方 JSON REST——免注册免 key）、均无 transport 扩展（诚实 agentdata UA 直过——无 UA/头指纹门、无验证码）。探针 tmp/probe-company-0332/（实现+真机双发，2026-11-03，六发：单档 200/400/404 + POST 检索 200×2 + 代号校验）。

#### `cz_ares_ekonomicke_subjekty` — 捷克 ARES 经济主体登记册单档（辖域 CZ）

- 端点：`GET https://ares.gov.cz/ekonomicke-subjekty-v-be/rest/ekonomicke-subjekty/{ico}`（官方 JSON REST，免 key）。
- 参数：`--ico`（必填，**上游自身校验器 `[0-9]{8}`**——不合即 400 `CHYBA_VSTUPU`/`VSTUP_NEVALIDNI_FORMAT_ICO`，回执带教学文本「Položka 'ico' : nesplňuje regulární výraz [0-9]{8]」；**面内按同一正则本地拒**（正则原文带在 usage_error 里，不白跑一趟）；**ARES 代号 `ARES_00358750` 不是 IČO**，被同一校验器拒（实测 400）；**拼写合法但查无此主体 → 404 `NENALEZENO` → `upstream_not_found`**（合法答案非错误，走 `notFound:[404]`））。
- 形状：结构化地址带**完整行政区划码梯**（`kodAdresnihoMista`=RUIÁN **地址点码**，地址图 join 键）+ 法定形式码 + VAT 键（`dic`=CZ+ico）+ `datumVzniku`/`datumAktualizace` + CZ-NACE 2008 码表 + **16 册状态矩阵 `seznamRegistraci`**（每册自己的状态 AKTIVNI/HISTORICKY/NEEXISTUJICI/ZANIKLY——**不是公司一个总状态**）+ `dalsiUdaje` 各源变体（res/ros/rzp/vr，法院源带 `spisovaZnacka` 卷号）+ `subRegistrSzr`（SZR 子册登记号）。
- 坑：地址块与登记册状态按上游原样带出（不造不猜）；`pravniForma`（法律形式）与 `pravniFormaRos`（登记册形式）双槽并存，**不可合并**（二者可不同）。
- observed_at：2026-11-03（真机一发 `--ico 45274649`=**ČEZ, a. s.**，地址 Duhová 1444/2, Michle, 14000 Praha 4（地址点码 25583697）、法定形式 121、VAT CZ45274649、成立 1992-05-06、更新 2026-10-08、29 个 NACE-2008 码、16 册矩阵 6 册 AKTIVNI）。

```
agentdata company cz_ares_ekonomicke_subjekty --ico 45274649
```

#### `cz_ares_ekonomicke_subjekty_vyhledat` — ARES 名称检索（POST-only；辖域 CZ）

- 端点：`POST https://ares.gov.cz/ekonomicke-subjekty-v-be/rest/ekonomicke-subjekty/vyhledat`，JSON 体 `{"obchodniJmeno":"<词>","pocet":N,"start":M}`（**POST-only**：GET 回 400）。
- 参数：`--obchodni-jmeno`（必填，名称词；上游键名 camelCase 原样上线）/`--pocet`（1-100 **我方**礼貌上限——上游未公布最大值，不冒充上游墙）/`--start`（行偏移 ≥0）。
- 形状：包封 `{pocetCelkem, ekonomickeSubjekty[]}`——**`pocetCelkem` 是真实总数**（`total`），行是其中一页（`count`）；行字段随源而异（`ico`/`pravniFormaRos`/`dic`/`datumVzniku`/`subRegistrSzr` 各行可有可无——**缺即 null，不造**）。
- 坑（四条实测）：① **上游把记录名折叠为 ASCII、却不管查询词**——查询词里的非 ASCII 字符被丢弃、命中集随之漂移：实测「ČEZ」命中 30 个 "EZ …" 名称，而 ASCII「cez」命中 46 个含 ČEZ 的名称（两者均实测）→ **面内自行折叠查询词**（NFKD + 去组合符 + 丢弃残余非 ASCII，与上游索引同形）并同时回显原词与折叠词（`query_name_original` / `params.obchodniJmeno`）；② **行不共用一个 join 键**——`ico` 只在登记册主源带 IČO 的行上出现，**RZP 主源行只带 ARES 代号 `icoId`**（"ARES_00358750"），而该代号被单档面的 `[0-9]{8}` 校验器拒（实测 400）→ 这类行 `ico`=null（`ico_id` 保留），面在 reason 里点明几行可 join；③ `icoId` **仅对 ROS 家族行**等于 IČO，其余不可当键用；④ 拼写合法但查无 → 404 = 合法答案。
- 定位：公司主档检索面（与 `nzco_companies` 同位——非面上柜，非采购）。
- observed_at：2026-11-03（真机一发 `--obchodni-jmeno "ČEZ"` → 折叠为 "CEZ"，`pocetCelkem`=**46**、本页 5 行；首行 ČEZ Recyklace, s.r.o.（ico 03479919 / VAT CZ03479919 / 主源 ros））。

```
agentdata company cz_ares_ekonomicke_subjekty_vyhledat --obchodni-jmeno "ČEZ" --pocet 5
```

### 4.18 海峡群岛离岸监管册三面批（2026-11-04，agentdata 0.3.33）——公司主档第 17/18 辖域（离岸金融中心破零）

批定位：离岸金融中心监管册双岛批（研究册 `gg-gfsc-registry` + `je-jfsc-registry`，P1）；两面均 keyless、均无 transport 扩展（诚实 UA 直过）。探针 tmp/probe-company-0333/（2026-11-04：双 feed 整拉 + JE Barclays PageSize 5 + 双站条款页）。同批排除记档：cy-drcor / ge-napr（HTML 抓取族默认不过门——语料轨道，不立 SDK 面）。**GG/JE 均为 ISO 3166-1 alpha-2 正式码**（王室属地独立辖域）。

#### `gg_gfsc_registered_businesses` — 根西指定业务登记册（辖域 GG）

- 端点：`GET https://www.gfsc.gg/gfsc-company/feed/registeredbusiness`（整档 JSON feed，免 key；站点搜索的私有后端）。
- 参数：`--name`（contains 本地滤）/`--category`（contains——四类：Prescribed Business - Accountant 74 / Estate Agent 22 / Money Service Providers 20 / Legal Professional 17）/`--ref`（精确匹配，**无位数假设**）/`--limit`（1-100 本地切片，默认 20）。
- 形状：133 行整拉本地扫（afdb 除名册姿势）；行=ref/name/category/detail_path（无 status/surrendered 字段——该 feed 本就没有）；**23 个 ref 同时上榜监管册**（双册实体，跨面 join 证据）。
- 坑：显示字段内嵌 HTML `<a>`——已剥壳取文本+救出 href 为登记册自身详情路径。

```
agentdata company gg_gfsc_registered_businesses --category accountant --limit 20
```

#### `gg_gfsc_regulated_entities` — 根西监管实体登记册（辖域 GG）

- 端点：`GET https://www.gfsc.gg/gfsc-company/feed/regulated`（整档 3,795 行 × 2.4MB，免 key；一次拉取后本地扫，24h 缓存）。
- 参数：`--name`/`--licence`（contains——**标签内嵌逗号**："Secondary Licensee, Pension Provider" 是一个组合组 43 行，按词滤如 `pension provider`）/`--status`（exact：active|inactive——**null 行 1,571 条两不沾**，登记册未表态非数据缺失）/`--surrendered`（`--surrendered`/`--no-surrendered`）/`--ref`（精确）/`--limit`（1-100 本地墙）。
- 形状与四坑（实测）：① **显示字段全部内嵌 HTML**（name/GFSC_x0020_Ref/Licences/View 均为 `<a href="…">text</a>`，name 还带前导 `\t`）——面内剥壳，View 的 href 救为 `detail_path`；② **一行=一牌照组**——同一实体按组多行（26 个 ref 重复；1818 Venture Capital = Investment Licensee 行 surrendered=0 + 已吊销 Primary Licensee 行 surrendered=1）→ 包封双计数 `total_matched`（行）+ `entities_matched`（去重 ref）；③ **surrendered 是 wire 上的 "0"/"1" 字符串**→面内转 bool；④ **ref 不齐 7 位**（legacy 5-6 位：16020/80277/134767）——ref 滤精确匹配、不带位数假设；GreenFund/Natural_Capital_Fund "Yes"→bool。
- 许可：/copyright 页无再利用限制。
- observed_at：2026-11-04（整档 3,795 行拉取：Investment Licensee 649 / Closed Ended Scheme (Registered) 520 / Schemes (Revoked…) 404 / Secondary Licensee 401 / Insurer 328……）。

```
agentdata company gg_gfsc_regulated_entities --licence insurer --status active --limit 20
```

#### `je_jfsc_regulated_entities` — 泽西监管实体登记册检索（辖域 JE）

- 端点：`POST https://www.jerseyfsc.org/umbraco/api/RegulatedEntitiesSearch/GetResults`，JSON 体 `{"Keyword":k,"PageSize":n,"PageNumber":m,"Refiners":[]}`（免 key）。
- 参数：`--keyword`（**必填**——空关键词 POST=整册枚举，本地拒，收割侧另行）/`--page-size`（1-100 我方礼貌上限，默认 20；上游未公布最大值，实测 PageSize 5）/`--page`（1-based；`has_more`=PageNumber<Pages）。
- 形状与三坑（实测）：① **`NoResults` 是结果数、不是零旗**——Keyword "Barclays" → `NoResults=1` 且带一行（Barclays Bank plc, Jersey Branch）——总数活在一个读起来像错误态的键里；零命中=`NoResults=0`+空 Results，合法答案；② 行是**站内搜索行不是登记册记录**（Title/Url/Rank）——`entity_id`=Url 数字尾（…/entity/7262→"7262"），官方牌照文在 `Properties[0].LawSection` **原文照带**并析为 law/code/ref 三元组（"Banking (DC) (ref. DC0076), …"→5 组；原文是契约、三元组是便利）；③ **Refiners 不上送**（facade 选项值=空格拼接小写键 "bankingdc fundservicesbusinessfsb"，上游一改词即断——rasff 先例不收编）。
- 许可：privacy policy 明言公共登记册信息可被访问的第三方使用——无再利用限制。
- observed_at：2026-11-04（Barclays 一发：NoResults=1/Pages=1，五段牌照 Banking DC0076 / FSB2190 / GIMB0207 / IB0209 / MSB0107）。

```
agentdata company je_jfsc_regulated_entities --keyword Barclays
```

### 4.19 KZ GBD_UL 主档单面批（2026-11-04，agentdata 0.3.34）——公司主档第 19 辖域（中亚破零）

批定位：哈萨克 data.egov.kz GBD_UL 法人库（研究册 `kz-egov-gbd-ul`，册 209）——getdata 实时服务端检索形（非 feed 倾倒）；keyless；探针 tmp/probe-company-0334/ 四轮（2026-11-04）。**研究册「免 cookie」同日翻案**：getdata 实有门户会话 cookie 门。

#### `kz_gbd_ul_companies` — 哈萨克法人主档检索（辖域 KZ）

- 端点：`GET https://data.egov.kz/datasets/getdata?index=gbd_ul&version=v1&page=&count=&text=`；信封 `{elements:[13 列行], totalPages, totalCount, currentPage}`。
- 通道（四轮探针钉死）：**裸 getdata / 仅会话 cookie / 仅 XRW+Accept 头组三态全 404 桩**（t1-t13）——活通道=先 `GET /datasets/view?index=gbd_ul` 铸 OPENDATA_PORTAL_SESSION+cookiesession1，再携 Cookie+X-Requested-With+Accept+Referer 头组（t12/t21）；SDK 会话配对缓存 15 分钟（ungm 反伪造同构），**404=配对过期自动重收一次重发**。
- 参数：`--text`（服务端名称滤，total 随滤后计数：ВЕЛЛЕТ→2）/`--page`（1-based）/`--count`（1-20——**上游硬钳**：count=100 回 20 行且 totalPages 按钳后值重算，本地墙附证据防页算说谎）；`index`+`version=v1` 面内恒发（version 缺=Play 500 "null"）。
- 形状与五坑（实测）：① **双语列对 verbatim**（nameru/namekz、okedru/okedkz、statusru/statuskz、addressru/addresskz）+bin（12 位硬键）+datereg+director+id；缺值=""→null；② **column/order 排序参静默忽略**（与基线同序回——不立面，研究册旧判覆写）；③ **过末页静默吸附末页**（page=200199@count=5 回 currentPage=200198 末页 4 行——无空页信号，has_more 读回显页）；④ **datereg 三态原文**（裸日期 / `+06:00` 前统一阿拉木图 / `+05:00` 2024 统一 KZ——同页混形）；⑤ **前 BIN 纪元行 bin=null**（页 1 的 1995-1999 注册行——登记册自述非缺数）；重复行实存（同 bin 同名双行）；totalCount 活体漂移（1,000,786→1,000,989）。
- PII：director=公示高管名（co_rues representante_legal 同口径）。
- observed_at：2026-11-04（t12/t21 通道、t22 钳、t23 ВЕЛЛЕТ→2、t26 吸附、t27 三态）。

```
agentdata company kz_gbd_ul_companies --text "ВЕЛЛЕТ" --count 5
```

### 4.20 IN SEBI 注册中介双面批（2026-11-04，agentdata 0.3.35）——company 域首个 IN 面（监管中介册+负册；公司主档 MCA 注册门控不入）

批定位：印度证券交易委员会 sebiweb 注册中介库（研究册 `in-sebi-intermediaries`，册 232）——37 类目注册中介 + 违约/除名经纪人负册；keyless；探针 tmp/probe-legal-0335/（2026-11-04，诚实 agentdata UA 直连——**研究探针的 proxy+Chrome UA 通道被证伪为不必要**，KR hometax 先例）。同主机与 legal `in_sebi` 共享 host 层桶（wb/wb_proc 同组织跨域双 provider 先例）。

#### `in_sebi_intermediaries` — SEBI 注册中介类目检索（辖域 IN）

- 端点：`POST https://www.sebi.gov.in/sebiweb/ajax/other/getrecognisedintm.jsp`（form-urlencoded 体 `{intmId, search, regNo}`；响应=卡片 HTML 片段，无分页——一次回全命中）。
- 参数：`--category`（37 类目 verbatim 枚举，slug→intmId 映射面内闭集，默认 sb_equity=5,011 家股票经纪商）/`--search` XOR `--regno`（**硬墙二选一**：空 search 全类目**服务端超时**——intmId=30 整类 240s+ 死于研究期，no_brreg navn XOR organisasjonsnummer 同构）。
- 形状与四坑（实测）：① **卡片字段集随类目漂移**（股票经纪商卡：Name/Trade Name/Registration No./Type/[E-mail/Telephone/Address]/Validity/Exchange Name；CRA 卡：+Contact Person/Correspondence Address、无 Trade Name/Exchange、注册号形 `IN/CRA/001/1999`）——逐对收割，已知标签映 snake_case、未知标签 verbatim 照带；② E-mail 以 HTML 实体（`&#64;`）抵达——unescape 后输出；③ **尾部空骨架卡**（仅序号无字段对，i9 实测）——跳过；④ **一实体多所多卡**（regNo 精确查 INB030484617 回 CSE 单卡+骨架；MOTILAL 检索 8 渲染行=7 真卡+尾骨架）——登记册自身多行形状 verbatim 保留，下游去重键=regno+exchange；⑤ **属性引号随面漂移**（中介 AJAX 片段单引号、负册页双引号——同主机两种 markup，解析器两形兼容；负册首版解析器只认单引号回 0 卡，i10 离线钉翻案）。
- PII：Contact Person=公示联系人名（co_rues representante_legal 同口径）。
- observed_at：2026-11-04（i8 MOTILAL→8 渲染行=7 真卡、i9 regNo 精确、r2 CRA CRISIL→1 卡字段变体；L4 活体 `--search MOTILAL` 经 SDK 一发=7 卡——同一 INZ000158836 多所多卡线上可见，l4/intermediaries_motilal.json）。

```
agentdata company in_sebi_intermediaries --category sb_equity --search MOTILAL
```

#### `in_sebi_default_brokers` — SEBI 违约/除名经纪人负册（辖域 IN）

- 端点：`GET https://www.sebi.gov.in/sebiweb/broker/BrokerAction.do?doBroker=yes`——**一发整册 1.24MB 445 卡**，无分页无检索（Accept: text/html 照实测通道）。
- 形状（实测）：卡=Name/Trade Name/Registration No.（INB…）/Exchange Name/Status；Status 三值 Defaulter 80 / Expelled 215 / "Defaulter and expelled" 150；12 所分布（NSE 189/BSE 67/MSE 55…）。
- observed_at：2026-11-04（i10 一发 445 卡；L4 活体经 SDK 一发=445 卡、三值普查 Defaulter 80/双料 150/Expelled 215 进 reason、非映射标签「Default Action Date」原样随行，l4/brokers_full.json）。

```
agentdata company in_sebi_default_brokers
```

### 4.21 TR SPK 公众公司名录单面批（2026-11-04，agentdata 0.3.36）——company 域首个 TR 面（公司主档第 21 辖域）

批定位：土耳其资本市场委员会公众公司名录（研究册 `tr-spk-ws-api`，册 234；与 legal `tr_spk` 同机关跨域双 provider——in_sebi/in_sebi_intm 先例，ws.spk.gov.tr 同主机共享 host 层桶）；keyless；探针 tmp/probe-tr-spk-0336/（2026-11-04，诚实 agentdata UA 直连零附加头——**研究册 Chrome UA+代理+Referer 全套在 SDK 层证伪**，kr_hometax/in_sebi 先例）。

#### `tr_spk_listed` — SPK 公众公司名录（辖域 TR）

- 端点：`GET https://ws.spk.gov.tr/HalkaAcikSirket/api/Sirketler/Borsa`（628 交易所行）+ `…/Sirketler/BorsaDisi`（121 非交易所行）——**两发整墙无翻页无查询面**（本地扫家族，afdb/gg_gfsc 形）；`GET …/api/Sirket/{mersisNo}` = 单记通道 `{sirketVarmi, mesaj, sirket}`。
- 参数：`--name`（contains，unvani）/`--segment` all|borsa|borsadisi（墙选择）/`--limit` 1-100（本地切片墙）；`--mersis`（16 位 MERSIS 硬形状）XOR 扫描滤——二选一。
- 形状与四坑（实测）：① **mersisNo=16 位 MERSIS 主键**（join 土耳其登记册的键；6 Borsa+2 BorsaDisi 行空→null）；② **mkkSicilNo `""`/null 不一致**（均归 null）；kepAdresi（3 行）/unvani（8 行）尾随空格 strip——唯一归一化；③ **生命周期态内联于 unvani**（"(İFLAS NEDENİYLE) TASFİYE HALİNDE…" 前缀 1 Borsa/15 BorsaDisi 行——无独立状态列，登记册自家措辞 verbatim 不拆）；④ **sirketVarmi 撒谎**（t2 钉：册外 MERSIS 0000000000000001 也答 true+全 null sirket 壳）——**found=unvani 非空才是诚实负信号**，null 壳 verbatim 返回、face reason 明说（实体可能仍在 TR 商业登记册，只是非公众公司）。
- 单记通道增益：tur（段名，登记册自家措辞）/faaliyetDurumu/完整街道 adres——列表墙没有的三字段。
- PII：无个人字段（纯公司名录）。
- observed_at：2026-11-04（t1/t2 七端点全 200、İFLAS 行、bogus-MERSIS null 壳控制；L4 活体两发经 SDK：`--segment borsadisi --name AKSEL`→İFLAS 行+121 墙 census、`--mersis 0470003286100012`→单记命中 tur/faaliyetDurumu，l4/listed_aksel.json + l4/listed_mersis.json）。

```
agentdata company tr_spk_listed --segment borsadisi --name AKSEL
agentdata company tr_spk_listed --mersis 0470003286100012
```

### 4.22 RU 俄央行信贷机构册单面批（2026-11-04，agentdata 0.3.37）——company 域首个 RU 面（公司主档第 22 辖域）

批定位：俄罗斯央行信贷机构全册（研究册 `ru-cbr-registers-recipe`，册 235；与 legal `ru_cbr_warning` 同机关跨域双 provider——in_sebi/in_sebi_intm 先例，www.cbr.ru 同主机共享 host 层限流桶）；keyless；探针 tmp/probe-ru-cbr-0337/（2026-11-04，诚实 agentdata UA 直连零附加头——**该结论已在 0.3.37 验收审计中被推翻，见本节第 ⑤ 坑**）。

#### `ru_cbr_credit_orgs` — 俄央行信贷机构全册（辖域 RU）

- 端点：`GET https://www.cbr.ru/banking_sector/credit/FullCoList/`——**一页 HTML ~790KB = 全册 1,897 行 × 9 列 verbatim**（无翻页无查询面——本地扫家族，afdb/gg_gfsc 形；as-of 戳在 `<title>`："по состоянию на DD.MM.YYYY"，每夜重建随 census 上行）。
- 参数：`--name`（contains，Наименование）/`--status`（active|revoked|annulled|liquidation 四态英文闭集——翻译自册内 verbatim 俄文）/`--ogrn`（13 位 ОГРН 精确数字键）/`--limit` 1-100（本地切片墙）。
- 形状与五坑（实测 2026-11-04；⑤为 2026-11-04 验收审计追加）：① **四态 verbatim**：Действующая 358 / Отозванная 282 / Аннулированная 2 / **Ликвидация 1,255**（研究册只名两态——探针纠册；**清算墙=册内最大段即生命周期尾部**，不是边缘噪声）；② **kind 空=万能信贷机构 1,746 行**（册内自家空格约定，保 null 不造词；其余六种：Расчетная НКО 112/НБКО 18/НДКО 8/Платежная НКО 7/НКО ЦК 6）；③ **ОГРН=ЕГРЮЛ 连接键，188 行空**（legacy/清算行→null——join 主档前先过 null 墙）；④ **name 格锚 `/finorg/foinfo/?ogrn=…` =册内档级边**（保 foinfo_path，央行自家 per-entity 详情页；reg_date DD.MM.YYYY verbatim 1989→2026）；⑤ **DDoS-Guard JS 挑战门（2026-11-04 验收审计钉）**：`/banking_sector/*` 与 `/finorg/*` 这棵 HTML 树对**默认 agentdata UA 回 403 挑战桩**（"Checking your browser before accessing"，902 字节，`/.well-known/ddos-guard/js-challenge/`）——研究期「诚实 UA 零附加头 200 直取」的结论在现网不成立；实测 默认 UA 403×2 / **全浏览器文档套件（ext 8 逐请求覆写，afdb/ungm 同族）200×2**（1,897 行、as-of 04.11.2026）；门按**路径树**分布，兄弟面 legal `ru_cbr_warning` 读的 `/Queries/UniDbQuery/` 导出面**不受影响**（同主机不同树）。**挑战页若以 2xx 返回，绝不可当空册解析**（accept:'text' 会把桩交给解析器 → 报「0 of 0 行」的假阴性）——provider 侧显式拦为 upstream_unavailable。
- PII：无个人字段（纯机构登记册）。
- observed_at：2026-11-04（FullCoList 200+四态+ОГРН 空墙钉；L4 活体一发经 SDK：`--name "СБЕР"`→8/1,897 行命中+四态 census，l4/credit_sber.json）；**2026-11-04 验收审计复测（tmp/probe-ru-cbr-0340/）**：默认 UA 403 挑战桩×2（该面现网不可用），套件 200×2 → 修法落地后 `--name "СБЕР" --status active` 活体 1 行命中、扫描 1,897 行、四态 census 358/282/2/1,255、as-of 04.11.2026。

```
agentdata company ru_cbr_credit_orgs --name "СБЕР" --status active --limit 5
agentdata company ru_cbr_credit_orgs --ogrn 1037700000001
```

### 4.23 BR 央行 Olinda 册族四面批（2026-11-04，agentdata 0.3.38）——company 域首个 BR 面（BR 辖域本已由采购面 `br_pncp_contracts` 在册，SDK 仍 22 辖域）

批定位：巴西央行 Olinda odata 册族（研究册 `br-bacen-olinda-recipe`，册 236；与 legal `br_bacen_regimes` 同机关跨域双 provider——ru_cbr 先例，olinda.bcb.gov.br 单主机一桶）；keyless；探针 tmp/probe-br-bacen-0338/（2026-11-04 四轮，诚实 agentdata UA 直连零附加头全 200；%24top 百分号编码直过——transport urlencode 路径安全）。

#### `br_bacen_institutions` — 央行授权机构册四面合并（辖域 BR）

- 端点：`GET /olinda/servico/Instituicoes_em_funcionamento/versao/v1/odata/{Sedes*}` 四资源各一发——SedesBancoComMultCE 154 / SedesCooperativas 752 / SedesSociedades 704 / SedesConsorcios 130 = **1,740 行合并本地扫**。
- 参数：`--name`（contains）/`--family`（banco|cooperativa|sociedade|consorcio 闭集=资源边界）/`--segmento`（contains，只咬 banco/sociedade 行）/`--uf`（2 字母精确）/`--cnpj-root`（8 位根精确）/`--limit` 1-100。
- 形状与坑（实测 2026-11-04）：① **键随资源自家变体**——banco 带 SEGMENTO+CARTEIRA_COMERCIAL（Não 38/Sim 113/* 3）；cooperativa **无 SEGMENTO** 换 CLASSE/CATEGCOOPSING/FILIACAO/ASSOCIACAO；sociedade 15 值 SEGMENTO（Instituição de Pagamento/BNDES/Sociedade de Crédito Direto…）；consorcio 裸地址块——family 列由资源派生，变体列保 verbatim；② **CNPJ=8 位根**（14 位全键在 branches/dasfn 面——join 主档先过此墙）；③ E_MAIL 154/154 banco 行全有、SITIO 144/154。
- observed_at：2026-11-04（四资源 200+四族 census 钉）。

```
agentdata company br_bacen_institutions --family banco --segmento múltiplo --limit 5
agentdata company br_bacen_institutions --cnpj-root 61190658
```

#### `br_bacen_branches` — 央行分支机构全册面板（辖域 BR）

- 端点：`GET /olinda/servico/Informes_Agencias/versao/v1/odata/Agencias?$top=10000&$format=json` + `$skip=10000`——**两页拉全 13,590 行**（$inlinecount 400——册大小=拉到多少；UF top：SP 3,629/RS 1,291/MG 1,285）。
- 参数：`--if-name`（contains，NomeIf 639 家）/`--agency`（contains，NomeAgencia）/`--compe`（3-5 位清算码精确，去前导零容差）/`--uf`/`--cnpj-root`（=CnpjBase）/`--limit` 1-100。
- 形状与坑：① **CNPJ 三段**（CnpjBase 8/CnpjSequencial 4/CnpjDv 2）+行内拼装 **cnpj_full 14 位=RFB 全库连接键**；② **COMPE=PIX/TED 清算键 731 行空**→null；③ Posicao=面板 as-of（02/11/2026 统一）；DataInicio 分行自开日 01/01/1949→（dd/mm/yyyy verbatim）；20 值 Segmento。
- observed_at：2026-11-04（两页 10,000+3,590 拼合钉）。

```
agentdata company br_bacen_branches --if-name CAIXA --uf SP --limit 5
agentdata company br_bacen_branches --compe 4791
```

#### `br_bacen_domains` — 央行验证域册（反钓鱼面，辖域 BR）

- 端点：`GET /olinda/servico/Instituicoes_em_funcionamento/versao/v1/odata/DominiosVerificados` 一发 **1,892 行=1,740 机构×验证域态**本地扫。
- 参数：`--domain`（contains；无域行永不中——阴性靠 tipo）/`--name`（contains，机构名）/`--tipo`（own|member|none 闭集→册内三值词汇）/`--conglomerado`（635 码精确）/`--limit` 1-100。
- 形状与坑：① 三态 own 534 / **member 279（上游错拼「Domínio de intregrante do conglomerado」原样保留**）/ none 1,079——**诚实阴性 1,079 行留在扫描里**（反钓鱼面：无验证域=不信任该「银行」URL 的登记面依据）；② CODIGO_DO_CONGLOMERADO=集团谱系键；③ **BB 两行 CNPJ 00000000 占位原样**（册自家约定）；.com 755/.coop 38。
- observed_at：2026-11-04（1,892 行三态 census 钉）。

```
agentdata company br_bacen_domains --domain itau --limit 5
agentdata company br_bacen_domains --tipo none --limit 5
```

#### `br_bacen_dasfn` — 央行开放数据/开放金融 API 参与目录（辖域 BR）

- 端点：`GET /olinda/servico/DASFN/versao/v1/odata/Recursos?$top=10000…` + `$skip=10000`——**两页拉全 10,419 行×513 CNPJ×4 API 种**（pilar3 9,885/canais_atendimento 422/taxas_cartoes 93/pix_saque 19；五版本 1.2.0 7,447/2.0.0 2,338/2.0.1 576/1.0.1 39/1.1.1 19；Situacao 全 Produção）。
- **路径坑（探针纠册）**：研究册路径 `DASFN/v1` **403**（Olinda 恶构服务路径应答，非门控——诚实 UA 零附加头在 versao 路径 200）；真源=`/DASFN/versao/v1/`。
- 参数：`--cnpj`（14 位全键精确——本册载 CnpjInstituicao 全键，异于 Sedes 根）/`--name`（contains）/`--api`（四种闭集）/`--recurso`（contains）/`--limit` 1-100。
- 形状与坑：① **行=端点粒度**（一 CNPJ 多 recurso）；② **上游把 null Argumento 序列化成字面 "None"**→归一 null（离线钉）；③ URLDados/URLConsulta=活端点+人读页（9,946 行有 URLDados）；④ 联络格=机构角色地址（Ouvidoria/dadosabertos@），非个人数据。
- observed_at：2026-11-04（两页 10,000+419 拼合+Api/Versao census 钉）。

```
agentdata company br_bacen_dasfn --api pix_saque --limit 5
agentdata company br_bacen_dasfn --cnpj 01522368000182
```

### 4.24 TR BDDK 授权机构卡册单面批（2026-11-04，agentdata 0.3.40）——company 域第二个 TR 面（TR 辖域第 21 号的加深：银行监管侧）

批定位：土耳其银行监管署（BDDK）授权机构**卡册** www.bddk.org.tr/Kurulus/Liste/{id}（研究册 tr-bddk-kurulus-recipe，册 237；与 company `tr_spk_listed` 同国不同机关**不同主机**——www.bddk.org.tr 自立一桶 0.5/2）；keyless；探针 tmp/probe-tr-bddk-0340/（2026-11-04 十二类目页全 200，诚实 agentdata UA 直连零附加头）。

#### `tr_bddk_institutions` — 十二类目授权机构卡册（辖域 TR）

- 端点：`GET /Kurulus/Liste/{cat_id}` **十二页**（77 银行 67 / 78 融资租赁 86 / 79 保理 118 / 80 融资 31 / 81 金融控股 3 / 82 资产管理 44 / 83 外资银行代表 36 / 84 银行独立审计 73 / 85 估值 169 / 86 评级 1 / 87 职业协会 3 / 89 储蓄金融 9 = **640 卡**），每页服务端渲染整类目、无分页无检索面 → 十二发全量本地扫（`--category` 单类目则一发）。
- 参数：`--name`（contains，土耳其语不分大小写折叠——İ/I/ı 归一）/`--category`（all|十二 slug 闭集）/`--eft`（数字路由码精确）/`--status`（all|active|exited）/`--limit` 1-100。
- 形状与坑（实测 2026-11-04）：① **卡不在表格里**——页上可见的只有四行联系信息，全量数据在 `<button class="detayliGor">` 的 13 个 data-* 弹窗属性里（ad/aciklama/isFaaliyette/eftKodu/isDijital/telefon/faks/adres/webadresi/sektordenCikisTarihi/kurulKarari）；② **"-" 是占位不是值**——sektordenCikisTarihi 426 张是 "-"、kurulKarari 79 张是 "-"、aciklama 竟有 2 张是 "-" → 诚实空→null（不当日期也不当 0）；③ **终身册**：在营 418 / 退出 222——退出卡即筛查面，但 8 张退出卡无退出日、79 张无决议号（诚实缺口）；④ **决议号两处**：kurulKarari 末位数字（"01.10.2009 - 3373" 与 "01.09.2022/10318" 两种分隔）或 aciklama 散文里的「N sayılı Kararı」（158 张有散文、85 张带号）；⑤ **重名卡不合并**——640 卡=631 组（类目+名），9 组重名且**并非同一条记录**（ZİRAAT FİNANSAL KİRALAMA 一张在营一张退出带决议号 8276；VFS 同日退出两种写法）→ 册方重复即照录，census 报 duplicate_name_groups；⑥ eftKodu=支付路由码 343 张（付款连接键）、isDijital="(Dijital Banka)"=六家数字银行；⑦ **卡上无登记号/MERSIS/税号**——与 SPK 册只能按名+域名弱 join。
- observed_at：2026-11-04（十二页 640 卡 census 钉：418 在营/222 退出、343 带 EFT、6 数字银行、9 组重名）。

```
agentdata company tr_bddk_institutions --category bankalar --limit 5
agentdata company tr_bddk_institutions --status exited --limit 5
```

### 4.25 DE 联邦破产公告双面批（2026-11-04，agentdata 0.3.41）——company 域首个 DE 面（公司主档第 24 辖域）

批定位：德国联邦破产公告（Insolvenzbekanntmachungen）neu.insolvenzbekanntmachungen.de/ap/suche.jsf（研究册 de-insolvenzbekanntmachungen，册 225；与 company 其余各面**不同机关不同主机**——自建主机桶 0.5/2）；keyless 无门控；探针 tmp/probe-de-insolvency-0341/（2026-11-04 十发间隔探针 + SDK 自家两发 L4，诚实 agentdata UA 直连零附加头）。

**通道不是查询 API，是 Jakarta Faces postback 门户**：`GET /ap/suche.jsf` 取 ViewState + form action → `POST` 表单（form-urlencoded，带 Origin + Referer）。① **会话走在路径里**：action = `/ap/suche.jsf;jsessionid=…`——SDK 传输层不带 cookie jar，故 action 必须逐字回传（探针对照：有/无 cookie jar 两种写法同为 1,077 行）；② **ViewState 是一次性 postback 令牌**（拿旧的只会静默重渲染空搜索表单）→ GET+POST 成对、每次重新自举；③ 表单 22 个上游字段原样上送，路径参数不重复进表单体（传输层 urlencoded 分支照 JSON 分支的老规矩剔除路径模板参数）。

#### `de_inso_search` — 联邦破产公告检索面（辖域 DE）

- 端点：`GET /ap/suche.jsf`（表单 + ViewState）→ `POST /ap/suche.jsf;jsessionid=…`（form-urlencoded）
- 参数：`--state`（16 个 Länder 码闭集）/`--subject`（9 个 Gegenstand 码：EROEFF=程序开始、ENT_RSB=免责决定…）/`--date-from`/`--date-to`（门户窗口，默认今日；门户 2022-01-03 上线，更早本地拒）/`--name`（**姓氏/公司全称精确匹配**，大小写不敏感——上游语义，非我们的）/`--first-name`/`--seat`/`--az`（案号四元组）/`--limit` 1-2000。
- 形状与坑（实测 2026-11-04）：① **六个格**：日期/案号/法院/债务人（人读作「姓, 名」）/住所/登记格（`Düsseldorf, HRB 101036`——**硬连接键**，只挂约 9% 行（NW 2026-11-02 = 98/1,077），其余诚实空→null，绝不补造）；② **案号四元组** `<Abteilung> <AR|IE|IK|IN> <lfd>/<Jahr>`，Abteilung 可缺（`IN 261/24` → 上游 `ohne Abteilung` 复选框，实测带框 1 条不带 0 条），号尾可带装饰（`810 IN 1046/26 K-33-`）原样保留；③ **名字精确匹配**——`af-media gmbh` 中 1 条、`AF-Media` 0 条、`Ali` 0 条，首名与住所各有其字段；④ **法院下拉惰性**——选 R3101（Aachen）回的是 Wuppertal/Gera/Charlottenburg/Darmstadt/Dortmund/Osterode/Frankfurt/Potsdam 八家 32 行（无一行 Aachen）→ 面**不暴露**该参数；通配符下拉只改匹配算子，不改精确语义（四种通配符下 `AF-Media` 皆 0 条）；⑤ **上游按自己的配额拒答**——`Ihre Suche ergab zu viele Treffer. Die maximale Trefferzahl beträgt 1000. Bitte schränken Sie Ihre Suche ein.`；单州单日仍渲染到 1,077（超过其自述上限），而两日州窗与 8 日柏林窗都被拒 → **工作粒度=一州×一天**；拒答不是错误，是带原文德语句的结构化状态 + 收窄提示；⑥ **公告全文不在本面**——行内缩放弹窗需真实浏览器点击（普通表单 post 回列表、AJAX 局部响应 `ihd_text` 为空、`GET /ap/text.xhtml` 亦空），本面只给六格公告；⑦ 表单校验错以 usage_error 带上游德语句返回（`Fehler in Feld '…'`），页面形状异常→upstream_unavailable；⑧ **行粒度=公告不是案件**——一个案件一天可有多条公告（NW 2026-11-02 的 `255 IK 107/25` 三条），永不去重。
- observed_at：2026-11-04（NW 2026-11-02 census 钉：1,077 公告 = 676 案件 = 675 债务人 / 98 带登记格 / 401 重复案件行照留）。

```
agentdata company de_inso_search --state NW --date-from 2026-11-02 --date-to 2026-11-02 --limit 5
agentdata company de_inso_search --name "af-media gmbh" --limit 5
```

#### `de_inso_register_lookup` — 登记簿点查面（辖域 DE）

- 端点：同一条 postback 链（表单的登记段）
- 参数：`--register-court`（上游码 `R1101` 或法院名 `Düsseldorf`——**149 个登记法院内嵌**）/`--register-type`（HRA/HRB/VR/PR/GNR/GSR 闭集）/`--register-number`/`--date-from`/`--date-to`/`--limit` 1-2000。
- 形状与坑：① **上游要求三件齐全**——法院+类型+号缺一即拒（`Der Registereintrag muss eindeutig belegt sein`），本地先拒再上线（零请求）；② 一条登记可带多条公告（程序开始/免责决定/分配清单）——粒度仍是公告，不合并；③ 登记格只挂约 9% 行，故本面是这条公告面**唯一稳定的硬连接键入口**（对着商业登记册 HRB/HRA 点查）。
- observed_at：2026-11-04（Düsseldorf HRB 101036 在 2026-11-02 命中 1 行：`504 IN 277/26` / AB Bau-Management GmbH）。

```
agentdata company de_inso_register_lookup --register-court "Düsseldorf" --register-type HRB --register-number 101036 --date-from 2026-11-02 --date-to 2026-11-02 --limit 5
```

### 4.26 JP FSA 持牌机构农场单面批（2026-11-05，agentdata 0.3.42）——company 域首个 JP 面（公司主档第 25 辖域）

批定位：日本金融厅（FSA）持牌/登记机构农场 www.fsa.go.jp/en/regulated/licensed/（研究册 jp-fsa-licensed-xlsx-farm，册 241；**一个 hub 链 31 个 keyless XLSX 工作簿**——31 张独立登记册，各带自家 as-of 戳与各自家表头形状）；keyless 无门控；探针 tmp/probe-jp-fsa-0342/（2026-11-04/05 hub+31 文件全部 200 + PK + sharedStrings，诚实 agentdata UA 4.5s 间隔零解析失败）。与 company 其余各面不同主机——自建主机桶 0.5/2；TTL 每文件 24h（登记册姿态）。

**通道是 bytes 扩展 ⑨**（accept:'bytes'——xlsx 以无损 latin-1 串走传输层，本地 stdlib zipfile 解压；ru_cbr 那次是 inlineStr，这批 31 件全是 sharedStrings——两种串都解析）。**上游零查询面**：31 张册一发各全量本地扫，`--name`（NFKC+casefold 包含）/`--jcn`（13 位精确）都是本地滤。

#### `jp_fsa_licensed` — FSA 持牌机构农场单面（辖域 JP；--category 31 选一）

- 端点：`GET /en/regulated/licensed/{stem}.xlsx`（31 stem；clearing_organizations 一类两件 fico+foreign_fico，其余一类一件）
- 参数：`--category`（**31 slug 闭集，必填**）/`--name`/`--jcn`/`--limit` 1-100（本地切片墙）。
- 活账（2026-11-05 全农场 ~4,082 实体）：city_banks 36（题名自报 Total 36 banks ✓）/foreign_banks 57 ✓/regional_banks 97（册自报 61+34，我们数 62+34+1——honest 差 1 留档）/bank_holding 31 ✓/credit_associations 255/shinkumi_banks 144/keito 1（农林中金独苗+脚注行剔除）/trust_business 61/trust_companies 37 ✓/self_trust 3 ✓/trust_agents 349 ✓（11 个财务局【Number】段合计恰 349）/foreign_bank_agents 46 ✓（另 97 行无名许可史行入 census 不入行）/**fibo 1,957**（最大单册，34 行无 JCN）/fiisp 678/hst 54（JCN 多为'―'→null）/crypto_exchanges 27 ✓（关东 25+近畿 2）/epi 2 ✓/fx_analysis 3/clearing 7（fico 3+foreign_fico 4）/fco 1/beti 2/tr 1/credit_rating 8（**研究册纠错：活册带法人番号列**）/SFBA 2/sfc 1（册自报 1 社，标题行不立实体）/dpc 2/exchange 2/life 41 ✓/nonlife 59（内资 35+分支 24）/ins_holding 14（册自报 15——honest 差 1 留档）/fafia 104（**累积册**：545 表行折叠成 104 行）。
- 形状与坑（实测 2026-11-04/05）：① **一键三拼写**——JCN / Corporate Number / 法人番号 是同一键的三种拼法，映射进一个字段；'―'/'－'（全角破折号）=「不适用」→null 绝不当值；保险两册与 FMI 四册根本没有法人番号（诚实空）；② **'Total N banks' 小计骑在数据行上**（bank_holding 的 'Total 31 companies' 就坐在 Hokuhoku 行）——行留、类不变（小计不是类目）；③ **日期四解码并存**：Excel 序列（43007=2017-09-29，首批 crypto 登记——册自己的历史佐证解码）/平成·令和年号（令和６年４月１日→2024-04-01，NFKC 全角归一）/`21/6/2018` d/m/yyyy 串/'Aug 7, 2008（Dec 6, 2024）' 英文缩写月（fafia 双日期=通报日+更新日）；④ **sintaku 两件振假名**：值形如 `北海道財務局/【計17店】ホッカイドウ…`（汉字+'/'+读法）——**尾随片假名连续段剥除，仅施于这两件**，罗马字册永不施；`【計N社/店】` 局计数入 census.sections；⑤ **fafia 累积册**：一条 firm 行后跟续行（地址碎片+'○'前缀的外国发行人行）折叠进 firm 行，545→104；⑥ **crypto/epi 册局列无表头**——`【Number：N】` 骑 0 列位置（NFKC 把全角 ： 归一 ASCII，正则两形都吃），局前向填充；⑦ **无表头册的实体标记=数字 JCN**（credit_assoc/shinkumi 开头的 label 行带名不带号——没有这条规则 sfc 的整册会被自己的标题行吞掉）；⑧ **多册冻结**：sfc/dpc as-of 2017-10、fico 2016-08、fco 2021-02、tr 2015-01、beti 2013-12——**每文件自家 as-of 入 census**（reason 里带 FROZEN 警示），陈册永不冒充活册；⑨ 表头漂移/缺 sheet → upstream_unavailable，绝不猜解析。
- observed_at：2026-11-05（31 件 census.json 全谱 + 每册题名自报数逐一对账：11 册精确相等，2 册 honest 差 1 留档）。

```
agentdata company jp_fsa_licensed --category crypto_exchanges --limit 5
agentdata company jp_fsa_licensed --category trust_agents --name 北洋 --limit 5
agentdata company jp_fsa_licensed --category crypto_exchanges --jcn 7010401115356
```

### 4.27 CA OSB CCAA 重整案册单面批（2026-11-05，agentdata 0.3.43）——公司主档第 26 辖域（CA 已由 healthcare 立辖）

批定位：加拿大破产监督官办公室（OSB）CCAA 大公司重整案册——open.canada.ca CKAN 包 `92697343-d36d-4427-a1a8-ebac6b2725cc` 后面 **11 个年名 XLSX 资源**（2016-2021 在 ic.gc.ca，2022-2026 在 ised-isde.canada.ca，URL 按季度滚动 `ccaa_open_records_data_q{N}_{YYYY}.xlsx`）；每件是**累积快照**（2026 Q2 件 = 730 案跨 2009→2026）——调用时解析**最新一件**只发一次本地扫，上游零查询面；keyless 无门控；探针 tmp/probe-ca-osb-0343/（2026-11-05 catalog 200 14KB JSON + 文件 200 285,271 bytes PK 零解析失败；2016 代 17 列证据件离线重解析）；**双主机一桶**（catalog 在 open.canada.ca=baseUrl，文件在 ised-isde.canada.ca——主机桶按 baseUrl 派生，provider 桶 0.5/2 是两跳的操作性限速）；TTL 双 op 24h（登记册姿态，季度换 URL 本身就是新缓存键）。

**通道是传输层扩展 ⑩（绝对 URL path op）**：替换进 path 的参数值若本身是完整 http(s):// URL 则**原样直发**（不引号编码、不加 baseUrl 前缀）——目录在 open.canada.ca、资源在另一主机且季度滚动，这正是「目录发路径」的形状；ic.gc.ca 老档自带 `.../$file/x.xlsx` 段（引号编码会打成 %24file）。xlsx 走扩展 ⑨ bytes（sharedStrings，stdlib 解压）。**付费墙裁定**：1978→今全产破产库 Federal Insolvency Records Search 是付费面——keyless-only 裁定下不进路线，仅作披露。

#### `ca_ccaa_records` — OSB CCAA 重整案册单面（辖域 CA；本地扫全家桶）

- 端点：`GET /data/api/action/package_show?id=92697343-…`（CKAN 目录，解析最新年名资源）→ 文件 op `{file_url}` 绝对 URL（扩展 ⑩）。
- 参数：`--name`/`--monitor`（NFKC+casefold 包含，name 兼查 other_names 别名骑列）/`--osb`（精确）/`--province`（**13 码闭集** AB/BC/MB/NB/NL/NS/NT/NU/ON/PE/QC/SK/YT）/`--limit` 1-100（本地切片墙）。
- 活账（2026-11-05 Q2 件）：730 案、跨 2009→2026；省谱 ON 273/QC 155/AB 126/BC 117/NS 21…（**省取 OSB 号后缀非法院串**：QC 后缀 155 vs 法院串 28——后缀是权威）；sealed_orders 12、with_amounts 87、discharged 384、legacy_powers_date_only 274、dirty_osb_year 2。
- 形状与坑（实测 2026-11-05）：① **表头名锚双代际**——2016 代 17 列（"Monitor's Representation"、无雇员/权限/金额列），现役 21 列（"Monitor's Representative"）——两代都解析（同名异拼映射同字段），漂移 → upstream_unavailable 绝不猜；② **三形日期混排**：Excel 序列（39000-50000 守卫，1899-12-30 纪元）/ISO 串/`dd/mm/yyyy`（仅最老件）；源头自带 `20250-05-28` 五位年手误 → null 绝不猜；③ **OSB 号年份手误**（`-2201-`/`-7201-`）照录 verbatim、census 计脏、后缀省份照解；④ **雇员列兼任封存标记**——`*Sealing Order 45` = 法院封存令（sealed_order=true、雇员=null，12 行）；⑤ **金额保留逗号与浮点尾**（`116892209.81999999` 照录浮点）；⑥ **E&Y 大小写双拼写**（'Ernst & Young Inc.' 92 行 vs 'ERNST & YOUNG INC.' 35 行）——census 排行按 casefold 折叠、示最频拼写；⑦ **无公司编号列** → 按名+省联结（reason 明示）；⑧ 旧代 `Monitor Additional Powers` 列带裸日期（2009-12-04 形，274 行）照录原位、census 计 legacy，绝不挪作 discharge；⑨ 表头锚/目录形状/非 zip 体 → upstream_unavailable 三漂移守卫。
- observed_at：2026-11-05。

```
agentdata company ca_ccaa_records --province QC --limit 5
agentdata company ca_ccaa_records --name "MTE Logistix"
agentdata company ca_ccaa_records --monitor "KPMG" --province AB --limit 10
```

### 4.28 ES CNMV entidades 正册单面批（2026-11-05，agentdata 0.3.44）——公司主档第 27 辖域（ES 首面）

批定位：西班牙国家证券市场委员会（CNMV）受监管实体正册——`/portal/consultas/listadoentidad.aspx?id=1&tipoent=0..13` **十四类目一端点**，keyless 单发本地扫（上游零查询面，te=10 带 __VIEWSTATE 壳但裸 GET 已回全量）；2026-11-04 活账 **1,760 实体**（EEA 投资公司自由设立 812 + 欧盟信贷自由设立 469 = 西班牙视角的欧洲金融护照）；探针 tmp/probe-es-cnmv/（14 页全 200；14 份证据件离线重解析 1,760/1,760 行零错、键型全映射）；0.5/2 礼貌档（上游无公布限速窗）、TTL 24h（登记册姿态）。

#### `es_cnmv_entities` — CNMV entidades 正册单面（辖域 ES；十四类目本地扫）

- 端点：`GET /portal/consultas/listadoentidad.aspx?id=1&tipoent=<0..13>`（accept=text——2xx HTML 页即预期载荷非 WAF 挑战）。
- 参数：`--category`（**14 slug 闭集**：securities_firms/portfolio_managers/financial_advisers/eea_investment_firms_branch/eea_investment_firms_passport/non_eea_investment_firms_branch/non_eea_investment_firms_passport/spanish_credit_entities/eu_credit_branches/non_eu_credit_branches/eu_credit_passport/eu_credit_subsidiaries_passport/non_eu_credit_passport/national_financial_advisers）/`--name`（NFKC+casefold 包含）/`--nif`（归一精确，**虚线/光身两形都收**）/`--numero`（精确）/`--limit` 1-100（本地切片墙）。
- 活账（2026-11-04）：te0 证券公司 113 / te1 SGC **0（SGC 清单移自家 ListadoGestorasFTA 页）** / te2 EAF 92 / te3 EEA 设分行 46 / **te4 EEA 自由设立 812** / te5+6 非EEA 1+11 / te7 西信贷 102 / te8+9 信贷分行 50+1 / **te10 欧盟信贷自由设立 469** / te11 子行 **0（空类目）** / te12 非欧信贷 3 / te13 EAF 国家 60。
- 形状与坑（实测 2026-11-04）：① **行不是表**——`<li class="blocks-single">` 内一个 `<a href>` 包 `<span class="tit-small">` 名（绝非裸 li 扫：大页 936-5,243 个 li、193 个是导航）；**href 即键**，实测**十种 (endpoint,tipo) 键型**（esis?nif / eafi?EAF / esisextranjerassuc?CSU|XSU / esisextranjeraslp?CLP|XLP / esisentcredito?ECN|SECC|SECE|ECCLP|ECELP / afn?AFN），键型离谱 → census.unmapped_key_kinds 计数绝不猜；numero 是官方注册号**不可枚举**——只从列表 href 收，绝不合成遍历；② **NIF 双形**（虚线 `A-83217281` / 光身 `B22526768`）——归一联结（去连字符+大写）、--nif 两形都收、原形留 census 事实；③ **大页 `<h1>` 被 cookie 横幅占位**（812 行页横幅「Aviso de cookies」）——标题取 `<title>` 绝不取 h1；④ **空类目=有题零行诚实空报**（te1/te11），reason 明示类目空非滤空、绝不重试；⑤ **大小写陷阱**：`/portal/Consultas.aspx` 403（两种大写化都 403，活路径小写 c）——无题无行页 → upstream_unavailable 带路径提示；⑥ **NIF 键空间与 CNMV 制裁册（datosentidad.aspx，legal 册 134）同源**——正册↔制裁册=执照-制裁生命周期联结（reason 明示）；⑦ 详情页三族（esis/esisextranjeraslp/esisentcredito，150-223KB keyless 200）是调研册二期——本面逐行自带 detail href 供后续组合。
- observed_at：2026-11-04。

```
agentdata company es_cnmv_entities --category securities_firms --limit 5
agentdata company es_cnmv_entities --category securities_firms --nif A-83217281
agentdata company es_cnmv_entities --category eea_investment_firms_passport --name "Goldman" --limit 3
```

### 4.29 ES BORME 日报正册双面批（2026-11-05，agentdata 0.3.45）——公司主档 ES 辖区 #2

批定位：BORME（Boletín Oficial del Registro Mercantil，商事登记官方公报，www.boe.es 托管）——公司生命事件正册的**机器可读孪生**：日页 `/borme/dias/{y}/{m}/{d}/` 一日一发（上游零查询面）+ 每告示 XML `/diario_borme/xml.php?id=`，keyless；语料回溯到 2005 年逐日；探针 tmp/probe-es-borme-0345/（2026-11-05：日页 2026-11-04 解析 56/56 行精确 33A+1B+22C（第一部分另有 sec…B «Otros actos publicados en el Registro Mercantil» 小节=同省名双现）；A 告示 a28.xml MADRID 756 家 articulo↔parrafo 1:1；C 告示 c5782.xml CONVOCATORIAS DE JUNTAS；周日 2026-11-01=404 非出版日）；0.5/2 公报族礼貌档、TTL 日页 24h/告示 7d（已出版告示冻结，fecha_actualizacion 随行=更正重刊可见）。与 4.28 CNMV 是两个主机两个桶（www.boe.es ≠ www.cnmv.es）。

#### `es_borme_day` — BORME 日报日清单（辖域 ES；id 即键、前缀即段）

- 端点：`GET /borme/dias/{y}/{m}/{d}/`（y/m/d 三个路径段参数；accept=text；**notFound [404]**）。
- 参数：`--date`（必填 YYYY-MM-DD；本地校验历法日+拒未来日——「尚未出版」绝不冒充「当日无刊」）/`--kind`（A|B|C 闭集本地段滤）/`--limit` 1-100（本地切片墙；census 恒报全日）。
- 形状与坑（实测 2026-11-05）：① **行是 `<li class="dispo">` 双链**（puntoPDF 签名 PDF + puntoHTML txt.php）——**id 即键、前缀即段**：BORME-A-\*=SECCIÓN PRIMERA（Empresarios actos inscritos，公司生命事件正册；id 带册号段 BORME-A-2026-212-03）、BORME-B-\*=SECCIÓN PRIMERA（«Otros actos publicados en el Registro Mercantil»——注册局的「其他公布」旁册；id 同形带册号段 BORME-B-2026-212-08）、BORME-C-\*=SECCIÓN SEGUNDA（anuncios y avisos legales——股东大会召集、清算资产负债、审计师撤销…；id 不带册号段 BORME-C-2026-5782）；② **行标题不可猜段**：A/B 行是省名（ALICANTE/ALACANT），C 行常为公司名但**也能是省名**——2026-11-04 同日 BARCELONA 三现（A 段省行+B 段省行+C 段行标题 C-2026-5781），id 前缀是唯一权威；③ `<h3 id="sec212A">` 标题 id 编码 `<册号><段>`；④ **行间隙 tempered 不跨 dispo**——链接块漂移的行整行跳过，绝不把下一行的链接偷编成自己的行（漂移显形为 dispo 计数≠解析行数，reason 明示绝不静默吞）；⑤ **非出版日=HTTP 404**（周末/公报假，实测 2026-11-01 周日）——notFound 声明→published:false 结构化答，绝不报错绝不重试；⑥ **日页无 xml.php 链接**——告示 id 从本面 puntoHTML 链取，机器可读孪生由 notice 面组合。
- observed_at：2026-11-05。

#### `es_borme_notice` — BORME 告示 XML（辖域 ES；articulo 开户、parrafo 追事件）

- 端点：`GET /diario_borme/xml.php?id=<BORME-A/B/C id 如原发>`（**id 双形**：A/B 带册号段 BORME-A-2026-212-03、C 不带 BORME-C-2026-5782）（accept=text；notFound [404]——构造合法但未知的 id 传播 upstream_not_found，cz_ares 姿态）。
- 参数：`--id`（必填；**BORME-S-\* 摘要 id 上游 400——本地 id 墙拒**，指向 es_borme_day 取 id）/`--name`（NFKC+casefold 包含，A/B 告示公司名——C 告示无 companies，滤恒零行不是漏）/`--order`（精确 articulo 序号）/`--limit` 1-100。
- 形状与坑（实测 2026-11-05）：① **A/B 告示解析为 companies[]**（B 告示同文法实测）：`<p class="articulo">ORDER - NAME.</p>` 开户、其后每个 `<p class="parrafo">` 追事件段（Constitución/objeto social/domicilio/Capital/Socio único、Nombramientos/Adm. Unico、Reelecciones/Auditor、尾随«Datos registrales. S 8 , H AB 28113, I/A 2 ( 8.10.26).»册页串）——**状态机**：articulo 开、parrafo 追，多段公司同解析（MADRID 756/756 实测 1:1，不赌 1:1）；② **C 告示纯 parrafo**（0 articulo 实测）+ `<departamento>`（如 CONVOCATORIAS DE JUNTAS）——公告文本逐字保留；③ **正文无 NIF/注册号**——联结骑名+Datos registrales 串（S/H/I/A），两者逐字；④ 无 ORDER - NAME 形状的 articulo **留行不丢**（order=None+census.unparsed_articulo 计数）、parrafo 先于首 articulo 计 orphan_parrafo——reason 明示绝不静默；⑤ **id/段不符**（id 前缀 A 而 XML section C）reason 命名漂移。
- observed_at：2026-11-05。

```
agentdata company es_borme_day --date 2026-11-04 --limit 5
agentdata company es_borme_day --date 2026-11-04 --kind A --limit 3
agentdata company es_borme_notice --id BORME-A-2026-212-03 --limit 5
agentdata company es_borme_notice --id BORME-A-2026-212-03 --order 2
agentdata company es_borme_notice --id BORME-C-2026-5782
```

### 4.30 SG data.gov.sg 开放数据平台双面批（2026-11-05，agentdata 0.3.46）——公司主档首个 SG 辖区（ACRA 正册骑国家平台）

批定位：data.gov.sg（新加坡国家开放数据平台）——**ACRA（Accounting and Corporate Regulatory Authority，会计与企业管制局，公司登记主管局）正册的宿主平台**：全目录 `GET /v2/public/api/datasets?page=N`（4,665 集/467 页/每页 10 行，2026-11-05 实测）+ 单集下载铸链 `GET /v1/public/api/datasets/<id>/initiate-download`，keyless。**平台单活门**：仅 api-open.data.gov.sg 干净（www.data.gov.sg 与 api-production.data.gov.sg 对非浏览器代理 Cloudflare 403——提供方从不触碰）；平台并发下会 429（memory 记 20s 退避）→ 礼让档 0.5/2 保守取。**每公司查询面不存在**：ACRA BizFile 逐实体视图=付费墙（keyless-only 裁定出局）——正册（约 213 万实体、UEN 键）以批 CSV 骑本平台。探针 tmp/probe-sg-datagovsg-0346/（2026-11-05：目录 p1 + others-UEN 3.2MB 与 ACRA 正册 234MB 两档 initiate/poll + 铸出 URL 的 Range GET）。ACRA 族在目录内：正册「Entities Registered with ACRA」d_3f960c10fed6145404ca7b821f263b87（2,127,089 行×8 列）、27 册字母卷「ACRA Information on Corporate Entities」（53 列画像，停业原因 14 值）、8 份月度设立/停业面板、others-UEN 册 d_b1d2b840ab9e993570c037b706b39bb8。

#### `sg_datagovsg_datasets` — 平台目录页（辖域 SG；上游零查询面，本地滤当页）

- 端点：`GET /v2/public/api/datasets?page=N`（accept=json；每页 10 行；datasetId 升序）。
- 参数：`--page`（≥1；**page 0 上游静默钳到页 1——本地拒**，绝不把被要的页冒充成别的页）/`--q`（name+description NFKC+casefold 包含，**本地**）/`--agency`（managedByAgencyName 包含，**本地**）/`--format`（精确大小写折叠，**本地**）/`--limit` 1-100（本地切片墙；上游页恒 10 行）。
- 形状与坑（实测 2026-11-05）：① **上游只认 ?page=**——q/pageSize/agency 全静默忽略（实测 ?q=ACRA 回同页行）；无搜索路由（/v2/public/api/search=404）也无单集路由——**--q/--agency/--format 是本地滤**，全目录发现=显式翻页走（礼让档约 467 发）；② **越界页=200 空行全零 totals**（pages=0/rowCount=0/totalRowCount=0——诚实空，beyond_range 映射，绝不报错）；③ 行 8 键：datasetId/createdAt/name/status/description/format/lastUpdatedAt/managedByAgencyName——format='CSV' 大写、status='active'；④ census 带全目录框（4,665 集/467 页）——越界页的零值与在册页的真值同形可辨。
- observed_at：2026-11-05。

#### `sg_datagovsg_dataset_download` — 单集下载铸链（辖域 SG；坐标面——文件体骑批线）

- 端点：`GET /v1/public/api/datasets/<id>/initiate-download` → **201 即回 URL**（两档体量实测均立即铸：3.2MB others-UEN 与 234MB ACRA 正册）；回退通道 `GET .../poll-download` → `{data:{status:"DOWNLOAD_SUCCESS", url}}` 仅在 initiate 无 URL 时走（no_cache 轮询，状态瞬时 TTL 60s）。
- 参数：`--id`（必填，**id 墙 `d_`+32 位小写十六进制**——两枚真 ACRA 族 id 均过墙；构造合法未知 id=裸 404 `{"error":"No table found for dataset ID: …"}` → upstream_not_found，cz_ares 姿态）。
- 形状与坑（实测 2026-11-05）：① **铸出 URL=1 小时 S3 签名直链**（X-Amz-Expires=3600，s3.ap-southeast-1.amazonaws.com）——铸时刻（X-Amz-Date）/窗/真文件名（response-content-disposition filename，如 EntitiesRegisteredwithOtherUENIssuanceAgencies.csv）**全从签名本身解析**，不回 S3 验；② **文件体骑批线**——SDK 只给坐标（ACRA 正册单件 234MB）；S3 跳指引：HEAD 403、GET/Range GET 200/206 带 Content-Range 总长；③ TTL initiate 30m=签名窗一半（缓存命中恒活）；④ 过期铸链不可重用——重发 initiate 再铸。
- observed_at：2026-11-05。

```
agentdata company sg_datagovsg_datasets --limit 5
agentdata company sg_datagovsg_datasets --q ACRA --limit 5
agentdata company sg_datagovsg_datasets --agency "Accounting and Corporate Regulatory" --limit 3
agentdata company sg_datagovsg_dataset_download --id d_3f960c10fed6145404ca7b821f263b87
agentdata company sg_datagovsg_dataset_download --id d_b1d2b840ab9e993570c037b706b39bb8
```

### 4.31 US 州级执照 Socrata 孪生双面批（2026-11-05，agentdata 0.3.48）——SDK 首对 US 子国州轴面（州码前缀命名，ny_open_data 先例）

批定位：US 执照发证权在州（联邦制）——州轴正门双正面（研究册 323 审计 L41 半开改判后的正面簇）：TX TDLR（Texas Department of Licensing and Regulation，约 40 行业的统发执照局）+ WA DoH（华盛顿州卫生部医疗人员凭证册）。两源均 Socrata SoQL verbatim 通道（co_rues/ny_open_data 同契约：`$where` 原文 SoQL / `$limit` 1-500 / `$offset`≥0 / `$order` 拒 NULLS；无 total 回声不伪造——语料数另发 `$select=count` 实探）。**命名裁定**：US 子国面取州码前缀（`tx_`/`wa_`），procurement 域 `ny_open_data`（ny_abo_contracts 族）先例——非 ISO 国家前缀（TX/WA 均非 ISO 3166-1 alpha-2 分配码，无撞）。探针 tmp/probe-us-state-license-0348/（2026-11-05：双源行样+count+四组分面）+ 研究证据 tmp/probe-us-statelicense/（view 元数据 26/11 列钉形）。负六州（CA DCA=Cloudflare Turnstile 硬门、NY NYSED 无 bulk、OH 非 Socrata、FL/NC/UT egress）维持研究判。

#### `tx_tdlr_licenses` — TX TDLR 全执照册（辖域 US；data.texas.gov 7358-krk7）

- 端点：`GET /resource/7358-krk7.json`（Socrata $-通道）。
- 参数：`--where`（原文 SoQL，如 `license_type='Cosmetology Operator' and business_county='TRAVIS'`）/`--limit` 1-500/`--offset`≥0/`--order`（如 `license_number DESC`）。
- 形状与坑（实测 2026-11-05）：① **966,778 行×26 view 列=18 实列+8 `:@computed_region_*` 系统列**——Socrata 逐行省 null 字段，裸 A/C Technician 行只现 9 键而营业所行携 business_address/telephone 族——**个体 vs 营业所二元性在数据里不在 schema 里**；② license_type×license_number=册键（'A/C Technician'×2716 实测行）；③ license_subtype 族 AE 287,713（学徒）/OP 198,702/MA 71,351/REG 57,612/ME 53,899/FA 48,685（分面实测）——同 license_type 下多 subtype 并存（A/C Technician 有 REG 也有 CER）；④ 到期列名自广告格式：`license_expiration_date_mmddccyy`="01/03/2026"（MM/DD/YYYY）逐字收编不解析；⑤ rowsUpdatedAt≈2026-10-18——**TDLR 批刷新（约月）非日刷**→TTL 7d；⑥ ~40 行业 top：Apprentice Electrician 283,425/Cosmetology Operator 198,702/Cosmetology Manicurist 71,351/A/C Technician 61,248/Journeyman Electrician 45,391/Full Service Establishment 35,599/Class A Barber 31,082。
- observed_at：2026-11-05。

#### `wa_doh_credentials` — WA DoH 医疗人员凭证册（辖域 US；data.wa.gov qxh8-f4bd）

- 端点：`GET /resource/qxh8-f4bd.json`（Socrata $-通道，同契约）。
- 参数：`--where`（如 `credentialtype='Physician And Surgeon License' and status='Active'`）/`--limit` 1-500/`--offset`≥0/`--order`。
- 形状与坑（实测 2026-11-05）：① **2,468,860 行×11 列全 text 型**（日期 MM/DD/YYYY 到岸：firstissuedate "09/01/1983"）；当日 count 比研究探针同日 +1 行=**日刷漂移同日可见**（2,468,859→2,468,860，TTL 24h 依此）；② credentialnumber=注册处自家文法硬键：`RN.RN.61687583.MSL`（行业.委员会.号.后缀族）——**1983 年老行 `RN.RN.00079891` 无后缀**（两代键形并存，勿按拆段强解）；③ credentialtype×status 双维：type top Registered Nurse License 377,103/Nursing Assistant Registration 296,694/Nursing Assistant Certification 259915；status 谱 Expired 1,518,554/Active 564,934/Closed 147,469/Superseded 143,809/Pending 39,572/Terminated 14,367/Approved 12,801/**Suspended 6,511**（处置面在册内）；④ **birthyear 列逐行剥除=PII 红线**（研究册 274 LEIE 同判：出生年+全名不建人级实体——名字留、生日不留；公开执业注册册姓名可录=no no_brreg roller 先例）；⑤ ceduedate（继教学到期）与 expirationdate 常同值但不恒同（行 2 ceduedate "04/13/2026"=expirationdate，行 1 同）——两列各存不合并。
- observed_at：2026-11-05。

```
agentdata company tx_tdlr_licenses --limit 3
agentdata company tx_tdlr_licenses --where "license_type='Cosmetology Operator' and business_county='TRAVIS'" --limit 3
agentdata company wa_doh_credentials --limit 3
agentdata company wa_doh_credentials --where "credentialtype='Physician And Surgeon License' and status='Active'" --limit 3
```

## 5. 划转 / 排除 / 暂缓记录（防翻案索引）

| 候选 | 处置 | 依据（日期） |
|---|---|---|
| SAM.gov Entity API（4.5） | **watch（原 P1，key 类裁定）** | 2026-10-19 用户裁定：要注册账号/key 的源不进路线——api.data.gov key + SAM 实体角色 + 90 天轮换运维账不值 UEI 点查；USAspending keyless 已覆盖联邦生意面。重启触发：UEI/CAGE 注册现值刚需 + 用户点头（或 DATA_BANK 批线另议） |
| FCA Register（4.6） | **watch（原 P1，key 类裁定）** | 同裁定——免费 key 仍须注册账号；UK 名册对拼暂无刚需。重启触发：FRN/permissions 现值刚需 + 用户点头（key 属 openFDA 级轻量，重启成本低） |
| PatentsView（4.7）/ DOL Enforcement（4.10） | **watch（原 P2，key 类裁定）** | 同裁定——均须注册 key；弱 join / 待实测本就触发式，损失小。重启触发：刚需 + 用户点头 |
| SEC XBRL companyfacts/companyconcept | **已上 SDK（2026-11-17 翻案）** | 2026-10-19 暂缓（openFDA 先例，本地已季度批量收 XBRL）——三前提塌方后批 E8 翻案重启：E: 盘失窃快照灭失+MCP 查无+用户裁定 keyless 上；四面上线 0.3.66（§4.44；frame/tickers 同簇随批） |
| CourtListener / RECAP | **划转 legal 域册** | 诉讼超 company 边界；且 2026-05 免费档大砍至 5/min·50/hr·125/day（已核），付费档 $10-100/月——两重理由都不在公司域做。legal 册立项时以此卡为起点 |
| TED（EU 采购） | **划转 procurement 域册** | 采购域边界（2026-10-19） |
| FINRA BrokerCheck | **排除**（API 面） | 无官方公开 REST；逆向内部接口 = ToS/封禁/合规三重风险（agy 评审同判）。CRS 年度全量文件是官方正路 → **批线候选**（harvest/us 另案立项），不入本册 |
| SEC IAPD / adviserinfo | **转批线** | 官方无点查 API，只发 Form ADV 全量文件——批线收（harvest/us 另案），不入本册（2026-10-19 事实核） |
| OpenCorporates | **排除 / M4 watch** | 免费档 200 次/月且限非商用、商用 £2,250/年；核心法域官方注册局我们已直采——不值（2026-10-19 复核维持） |
| OpenSanctions | **watch / M4** | 数据 CC BY-NC 4.0（**非 BY-SA**，2026-10-19 许可证核正）——商用须买数据许可或付费 API；我们已有 eu-fsd-sanctions + trade-csl 批线打底，商用许可谈下来前不动 |
| OFAC SDN / EU FSD | **批线** | 静态官方下载件（XML/CSV/ZIP）→ harvest 批线定期更新，API 面不存在也不需要（OFAC 批线 us/trade-csl 与 global/eu-fsd-sanctions 已收） |
| ESMA FIRDS API 面 | **不立卡** | 已全量入仓，API 面零增量 |
| EBA / Banque de France registers | **watch** | 小众、多为静态表格 → 届时批线 |
| 天眼查 / 企查查 / 启信宝 | **M4 watch** | 全付费 + 强反爬，无 keyless 面；gsxt 分流策略见 §1 CN 诚实结论。商用预算到位才启谈 |
| ESG 评级类 | **划转 esg 域册** | 域边界 |
| 港交所 API 面 | **不立卡** | hkex/hkexnews 已全量，无点查需求 |
| TASE 特拉维夫证交所（E25 同批候选） | **暂缓（活门——Incapsula）** | 2026-11-30 探针：api.tase.co.il 全通道（urllib 直连/curl/带浏览器头）一律 Incapsula 403 挑战页——非 robots 声明是 WAF 活门，不硬闯（401/403 门不盲试律）；结构权证册探测日 0 行亦弃。重启触发：出口 IP/通道变化后 re-probe（egress 触发先例：uk-ppd host swap） |
| ATHEX 雅典证交所（E26 同批候选） | **暂缓（改版——soft-404）** | 2026-11-30 探针：www.athexisgroup.com（原 helex.gr 改版）json_data_files 族全线 soft-404——URL 骨架仍在而载荷不再服务（站点重构，p2 探针 tmp/probe-e26/ 存档）；非 robots 门是迁移烂尾，无从 hardening。GR 部分由既有 eu_euronext 搜索面服务（雅典上市股可搜）。重启触发：站点改版收敛后 re-probe（sitemap 族/新 REST 面出现即重启） |

## 6. 已入仓源的服务层复用对照表

批量已通；服务层该不该开查询面按 §1 补充一逐条判：

| 源 | key | 服务层判定 |
|---|---|---|
| us/sec（submissions/XBRL/10-K/DEF14A…26 脚本） | 无（10 rps 公平政策） | 索引与结构化面已够（本地 staging 查询）——**2026-11-17 起 XBRL 结构化四面已上 SDK（0.3.66，§4.44：本地快照灭失后改吃 data.sec.gov 官方点查）**；**EDGAR FTS 全文检索（4.2，P0）照旧**；10 rps 公平政策由 edgar_cik+edgar_xbrl 合闸 5+5 分摊 |
| us/fdic-edos | — | BankFind 点查（4.4，P0）补现值面 |
| us/trade-csl + global/eu-fsd-sanctions | — | 批线已覆盖；OpenSanctions 另判（§5） |
| global/gleif | — | 服务层已落 resolve；家族扩展 4.1 P0 |
| global/esma-firds | — | 不立卡（§5） |
| cn/cninfo + csrc + sse/szse-inquiry | — | 批线已全；无点查需求 |
| cn/gsxt | 无 API | **严禁在线撞**（§1 CN 结论）；服务层只读 staging |
| uk/companies-house（free key） | 有（免费 key，600 req/5min 量级口径） | 批量已全量入仓；现值点查面 **watch**——增量价值出现（如实时注册状态监控）再立项，先吃本地（openFDA 先例） |
| uk/gazette、jp/edinet + nta、kr/dart、tw/twse/tpex/gcis、hk/hkex、au/asx、be/kbo、de/offeneregister | — | 批线已覆盖，无 API 面立项理由 |

## 7. key 池机制

引用 healthcare 册 §7 spec（shared 件设计），**当前零家过审**：SAM.gov 单账号日额分层（多账号规避额度违反 GSA 条款）；FCA 明示不提额；api.data.gov 按应用发放。若远期 CN 商业源（M4）触发再启。

## 8. 优先级与路线

| 级 | 动作 | 模式 |
|---|---|---|
| P0 | GLEIF 家族扩展（名称反查 + 股权链，4.1）→ EDGAR FTS（4.2）→ USAspending（4.3）→ FDIC BankFind（4.4）——四件全 keyless，交付「归一 + 全文 + 联邦生意 + 机构身份」四个高杠杆问题面——**已交付**（2026-10-19 Wave 1：core 三小扩 + 四家 provider，真机六连验） | M1 |
| P1 | （**空**——原 SAM.gov + FCA 按 2026-10-19 key 类裁定降 watch，无 Wave 2） | — |
| P2 | Wikidata（4.8，唯一 keyless 存项，触发式）+ Open Ownership 实测定卡（4.9，证出 keyless 面才立卡） | M1 |
| watch | **SAM.gov / FCA / PatentsView / DOL（key 类裁定，§5）** + OpenSanctions / OpenCorporates / CN 商业聚合 / companies-house 现值面 / EBA（§5） | M2 冻结 / M4 |

落地形态：`service/company/thirdparty/` 域通道（README + `> domain:` 行）+ `service/shared/thirdparty/core.mjs` 复用（gleif.mjs 先例同构）；动词暴露沿 api.md §9 enrichment 契约——`resolve`（kind 闭集 lei/name/cert）+ `related`（kind parent/fed_awards）+ `fulltext`（EDGAR FTS）——Wave 1 已按此交付。Snapshot-on-Hit（§1 补充二）裁定后进 core 契约。

### 8.1 限流与封装机制（core 现有件 + company 三小扩）

**机制与参数分离，core 不认得任何具体 API**——「每个源限流不一样」不是 N 份代码，是每源一张声明表：provider 模块声明 `{id, baseUrl, rate:{rps,burst}, ttl, ops, quota?, cooldown?, auth?}`，core 泛型执行。healthcare Wave 1 五家 + GLEIF 已全走此路（2026-10-16 落地实测）。

**core 已有件**（`service/shared/thirdparty/core.mjs` + `cache.mjs`，机制真源 healthcare 册 §8.1）：
- **每 provider 令牌桶**（进程内 Map）：容量=burst、补充速率=rps，**桶空等待而非硬冲**（30s 等待限→`upstream_rate_limited`）；锁默认=最高礼貌档，CLI 无调参旗标、用户只可下调。
- **429/503 尊重 Retry-After**：幂等 GET 重试 ≤2 次指数退避（1s/2s 与 Retry-After 取大）。
- **缓存优先**：命中零网络；SQLite `thirdparty_cache` 表按 provider+op TTL 惰性淘汰；null TTL=永久（不可变键）。**省配额的根本是缓存不是限流**——TTL 表随卡逐源定（见下）。
- **双传输通道**：fetch 默认，`transport:'curl'` 逐 op 备用（TLS 指纹门控家，GUDID 教训）。
- **错误归一三码**：`upstream_unavailable` / `upstream_rate_limited` / `upstream_not_found`。

**company 三小扩**（core 泛型件，company 域卡驱动、healthcare 同益）：
1. **日额账本 `quota:{day:N}`**：令牌桶只管秒级平滑，管不住「每天 N 次」型配额（SAM.gov 1,000/天、CourtListener 125/天同款）。SQLite 计数表 `thirdparty_quota(provider, utc_day, used)`，取令牌前查账，超额即 `upstream_rate_limited`（detail 带次日重置），**自设日额 < 天花板 50%**（SAM.gov 自设 800/1,000）。UTC 日界。
2. **封块冷却 `cooldown:{seconds:N}`**：「超限罚封一分钟」型限流（FCA 429→~60s 封块）单靠退避会连撞——收到 429 后置内存 `coolUntil`，冷却期内 fail-fast（不烧重试、不硬冲），出冷却自动恢复。
3. **POST 读语义 `op:{method:'POST', idempotent:true}`**：USAspending `spending_by_award` 是 POST JSON body。声明 `idempotent:true` 才参与重试（读语义 POST 同 GET 幂等待遇）；缓存键已含参数、无改动。

**key 注入约定（M2 家）**：provider 声明 `auth:{env:'SAM_API_KEY', in:'query'|'header'}`，core 启动读 env——凭证只进 `.env`（全层级 gitignore，红线），keyless 家零配置。SAM.gov 90 天强制轮换进运维账（key 到期前告警，换 env 即可）。

**company 各源声明表**（Wave 1 落地值；「首验」= 真机连通时对响应头取真值校准）：

| provider | rate rps/burst | 日额 quota | TTL（op 级） | key/认证 | 备注 |
|---|---|---|---|---|---|
| gleif（扩） | 1 / 2（现值不动） | — | resolve 7d；search 7d；relationship 30d | keyless | 30d 依据：股权链变更频率低 |
| edgar-fts | 5 / 10 | — | search 24h | keyless，UA 必带 | 官方封顶 10 req/s，自设半档 |
| usaspending | 0.25 / 5 | — | autocomplete 7d；spending_by_award 24h；recipient 档案 7d | keyless | 免 key ~1,000/hr/IP；0.25 rps≈900/hr 内嵌服从 |
| fdic-bankfind | 0.25 / 5 | — | institutions 30d | keyless | 注册主档慢变；财务面走 fdic-edos 批线不重复 |
| wikidata（P2 触发式，接入时入表） | 1 / 2 | — | 身份映射 90d | keyless | 只作提示候选不作权威归一 |

**watch 家不立声明表**（2026-10-19 key 类裁定）：sam-entity / fca-register / patentsview / dol-enforcement——重启时按 §4 卡重估参数再入表；原拟参数（sam 1/2 + 日额 800、fca 4/8 + cooldown 60s、patentsview 0.5/5）随卡存档备查。

**key 注入约定（M2 家通用件，company 域裁定后零家使用）**：provider 声明 `auth:{env:'…', in:'query'|'header'}`，core 启动读 env——凭证只进 `.env`（全层级 gitignore，红线），keyless 家零配置。机制为 healthcare M2 家（openFDA/e-Stat）保留；日额账本同（CourtListener 125/天型配额是 healthcare 侧现实需求）。

**滚动**（每步对辩验收：令牌桶等待 / 缓存命中 / 日额与冷却 / 错误归一 / 四元出处）：Wave 1 = core 三小扩 + gleif 扩 + edgar-fts + usaspending + fdic——**已交付**（2026-10-19，四家全 M1，`.env` 零改动，真机六连验 + 离线回归全绿）；~~Wave 2 = sam + fca~~ **撤销**（key 类裁定，卡降 §5 watch）；后续仅 wikidata / openownership 触发式。Snapshot-on-Hit 裁定后进 core（`callProvider(..., {snapshot:true})` → raw 落 `data/raw/<provider>/snapshot-<批>/` + sha256）。

## 9. 每域一册约定（文档类规则）

- 命名 `docs/domains/<domain>-thirdparty-api-design.md`；结构照本文 §1-§8 裁剪。四类定案：主档 / 对外版 api / 主题设计（含本类）/ 对外总览 api.md。
- 待建：esg / legal / procurement 三册（legal 册起点 = CourtListener 卡线索见 §5；procurement 册起点 = TED 指针）。
- registry.json 不登记文档；company.md 主档同步时加指针到本册。

---
验证记录（2026-10-19，一轮桌面 + agy 独立评审 + WebSearch 现况核）：
- agy 评审（会话 210e658a，84s）：20 候选逐裁决 + 查漏 4 项（GLEIF 家族扩展 / Open Ownership / DOL / Corporations Canada）+ openFDA 先例劈开 + Snapshot-on-Hit 提案 + CN 分流策略。其中 SAM.gov 「1000/hour」被 WebSearch 核正为**日额分层**（10/1,000/10,000/天 + 90 天 key 轮换）。
- WebSearch 现况核（2026-10-19）：USAspending keyless ~1,000/hr/IP ✓；FDIC BankFind keyless ✓（限流头接入首验）；SAM.gov 日额分层 + 90 天轮换 ✓；CourtListener 2026-05 砍额度（free 125/day，付费 $10-100/月）✓；OpenSanctions CC BY-NC 4.0 ✓（非 BY-SA）；PatentsView 强制 key + ~45 req/min ✓；FCA Register V0.1 免费 key + 50 req/10s + 429 封 1 分钟 ✓；Open Ownership API 形态未证（待实测）。
- 未实测项（接入时首验，healthcare EMA 同款纪律）：GLEIF relationship 请求参数细则、FDIC/Wikidata 真机限流头、Open Ownership API、DOL api key 通道、Corporations Canada API。

验证记录（2026-10-19 二轮，v2 裁定 + Wave 1 交付）：
- **key 类裁定（用户）**：SAM_API_KEY / FCA_AUTH_EMAIL+FCA_AUTH_KEY「不合理，用户如果注册 key 就不是我们这个模式能做的了」——company 服务层第三方面收紧为 **M1 keyless-only**（与 healthcare BYOK 否决案同构）；SAM/FCA/PatentsView/DOL 四卡降 watch（§5），Wave 2 撤销。澄清存档：原设计 key 属**中心侧** `.env`（用户永不持 key），但注册负担本身（SAM 实体角色 + 90 天轮换 treadmill）即门槛，裁定按此执行。
- **Wave 1 真机六连验**：Bloomberg Finance L.P. → Bloomberg L.P. → Bloomberg Inc. 控制链全名出线（GLEIF parents + 母卡补 lookup）；FDIC CERT 3510 → Bank of America N.A.（api.fdic.gov 新家）；EDGAR FTS「rare earth」10-K 3,144 命中；USAspending Lockheed Martin 联邦合同行出线（`/api/v2/` 全树 + `recipient_search_text` 数组形状）；缓存双向（穿透 observed_at / 命中 fetched_at）；错误路 exit 2 全对。离线回归 7 绿。


## 10. 0.2.0 扁平面板（company 批，2026-10-26 Node twin 落地）

2026-10-23 全域裁定（api.md §9 变更日志）在本域的落地：主面=平铺命令 `<company> <源>_<数据集>`（0.2.0 十二面；0.2.1 命名规范 v1.0 落地后 **13 面**——`gleif_parent` 拆直接/终极两面），上游参数原名+我们的默认值；Python agentdata 0.2.0（client.py）是 per-key parity 真源，Node twin（service/company/thirdparty/index.mjs `commands` 表）对位平移——双栈不分叉红线（0.1.6 分叉事故教训）。

**13 命令与通道**（墙只立上游协议硬限/本地安全线，每堵墙注明证据+日期；命令名列为 0.2.1 后的现行形，0.2.0 初版名见括注）：

| 命令 | provider/op | 通道 | 墙/默认（证据） |
|---|---|---|---|
| `gleif_lei_records`（初 `gleif_lei`） | gleif lookup | raw（upstream 手拼 `{lei}`） | lei 必填，20 位规整 |
| `gleif_lei_records_search`（初 `gleif_name`） | gleif search | raw（`{filter[entity.legalName], page[size]}`；0.3.18 增 `filter[entity.jurisdiction]`/`filter[entity.status]`/`page[number]`） | page_size 1-200（批 C #8 实探：201→400、200 全发，2026-10-23）；jurisdiction 吃 ISO 国码与 3166-2 区域码（CH→14、US-MO→1 实探 2026-10-30，**jurisdictionCountry 上游白名单拒不镜像**）；status 三值=实体生命周期（LAPSED 属 registration.status）；page_number 1 基、翻页界=page.lastPage；行带 registered_as 对照键（0.3.18） |
| `gleif_direct_parent` + `gleif_ultimate_parent`（初合为 `gleif_parent`） | gleif direct/ultimateParent | raw（upstream 带 endpoints 回显） | 404=诚实 null 非错误 |
| `fdic_institutions`（初 `fdic_bank`） | fdic-bankfind institutions | `institutionsRaw` **新**（search/filters 原名——0.3.0 起糖衣移除后唯一通道） | search/filters 至少其一=本地安全墙（keyless 全库 27,835 行枚举由批线服务，单查面不给裸扫） |
| `us_sec_submissions`（初 `sec_cik`） | edgar-cik submissions | raw（`{cik10}`） | cik 三态容错（裸数字/前导零/CIK 前缀） |
| `ror_organizations`（初 `ror_org`） | ror search/record | `searchOrgs` **加 page 通道** | query×ror_id XOR——上游是两个端点；每页固定 20 条候选非权威归一；all_status 0.2.9 收编（缺省只回 active——inactive/withdrawn 默认隐藏） |
| `vies_vat` | vies check | raw（`{cc, number}`） | INVALID=合法答案非错误；成员国遮蔽名址（--- → null） |
| `usaspending_spending_by_award`（初 `usaspending_awards`） | usaspending spendingByAward（POST） | `awardsRaw` **新** | recipient_search_text 上游数组语义（2026-10-19 字符串 422 实测）标量自动包一层；limit 1-100（上游 API 文档）；time_period 单端补端（上游对单端窗静默吞）；默认时段 2007-10-01 起（USAspending 纪元） |
| `ted_notices_search`（初 `ted_tenders`） | ted search（POST） | `searchRaw` **新**（query 原名——0.3.0 起糖衣移除后唯一通道） | limit 1-250（2026-10-23 实测：251→400 SEARCH_EXCEEDS_MAX_LIMIT，上游原文 "exceeds maximum allowed value (250)"）；禁前导通配；country ISO-3；cpv 8 位 |
| `gb_fts_release_packages`（初 `uk_fts_tenders`） | fts releases | `releasesRaw` **新**（五参数原名；name=客户端包含过滤糖衣） | limit 1-100（上游页上限）；裸日期补 T 时刻（裸日期 400 实证）；名称线恒取满页 100 再滤 |
| `gb_contracts_finder_published_notices`（初 `uk_contracts_finder`） | cf search | `searchRaw` **新**（参数原名） | limit 1-100；裸日期合法（与 FTS 相反）；双缺省=近 7 天滚动窗是**我们的默认非上游**（无窗口上游恒空，实测）；stages 0.2.9 收编（tender\|award 真过滤，非法值上游 400 自描述） |
| `us_sec_fulltext_search`（初 `sec_fts`） | edgar-fts search | raw（`_meta.params`） | 单端日期自动补端（上游对单端窗静默吞）；dateRange=custom |

**四件套上游回显的两条路线**（与 Python client.py 逐键对位）：多数命令走 `_meta.params`（core callProvider 在命中/穿透两路都回显实发参数）；五处上游手拼（gleif_lei/gleif_name/gleif_parent/sec_cik/ror_org）与 vies `{cc,number}`（路径段参数）按上游真形回显——手拼表是封闭枚举，新增命令默认走 `_meta.params`。

**provider 层六处扩展**（动词面同件复用，capabilities.mjs 不另立行——同一 op 复用面）：fdic `institutionsRaw`、usaspending `awardsRaw`、ted `searchRaw`（FIELDS 常量抽取共享）、fts `releasesRaw`、cf `searchRaw`、ror `searchOrgs` 加 page。**一处签名破坏**：`searchOrgs(q, opts)` → `searchOrgs(q, {page}, opts)`——动词面调用点已同步（0.2.0 批内闭合，无外部消费者）。

**测试纪律**（healthcare 缓存投毒事故三律，tests/node-flat-company.test.mjs 19 例全绿）：① mock 夹具全假值含主键；② 每 fetch-mock 用例 finally `cacheDelete`（清理键直接用 `out.query.upstream`——它就是 `_meta.params` 路线的缓存键参数）；③ 动态键（滚动窗日期）测后清理。POST 语义断言走捕获 `init.body`（usaspending/ted）；URL 参数断言走 `new URL(u).searchParams` 解码后比对。

**真机四连验**（2026-10-26）：gleif_name EQUINOR 穿透→缓存命中四件套回显对拍；ted_tenders 糖衣组装 POST（Siemens×DEU 真实行+deprecations 提示）；vies_vat DE811907980 有效+遮蔽名址注记；sec_fts 单端补端+gte 截顶注记。全仓离线回归 145 通过/0 失败（2 例既存 skip）。

存量动词面（resolve/related/fulltext）已于 0.3.0 移除（全域裁定兑现——「removed in 0.3.0」契约）；已生平铺行不回灌动词。

## 11. 扁平面板真机用例（2026-10-27，13 面逐面一发）

> 口径：每面一发（各面当次调用一次即录），命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值，非手写转述。缓存默认开（TTL 见 §8.1 声明表），复跑命中缓存零网络；`--no-cache` 强制重取。

#### `gleif_lei_records` — LEI → 实体身份卡
- 命令：`agentdata company gleif_lei_records --lei 5493001KJTIIGC8Y1R12`
- 参数：`--lei` 唯一必填=20 位 LEI（形状校验，不合法 → usage_error）。
- 返回：`result={lei:"5493001KJTIIGC8Y1R12", legal_name:"Bloomberg Finance L.P.", name_language:"en", entity_status:"ACTIVE", jurisdiction:"US-DE", registration_country:"US", hq_country:"US", hq_city:"New York", bic:null, mic:null, entity_category:"GENERAL", legal_form:{id,other}, creation_date:"2007-06-05", expiration:{date,reason}, successor_entities:[…继任 LEI…], registration:{status,last_update,next_renewal_date,registrar_id,registered_as}}`（后五槽 0.3.18 参数保真轮补）；`evidence[0]={quote:"LEI 5493001KJTIIGC8Y1R12 = Bloomberg Finance L.P.（ACTIVE，US-DE）", url:"…/lei-records/5493001KJTIIGC8Y1R12"}`。
- 坑：`registration.registered_as` 是**国别注册号对照位**（对位统一社会信用代码那类键，跨源 join 用它不用名）；无此 LEI = 404 诚实 not_found；`successor_entities`=并购后继边（上游 name 实测恒 null，逐 LEI 用本面解名——与 ch_zefix hasTakenOver/wasTakenOverBy 同族边）；有继任者时 reason 追加继任句。

#### `gleif_lei_records_search` — 公司名 → LEI 候选
- 命令：`agentdata company gleif_lei_records_search --filter-entity-legal-name Nestle --filter-entity-jurisdiction CH --page-size 5`
- 参数：`--filter-entity-legal-name` 上游原名（`filter[entity.legalName]`），`--page-size` 1-200（201→400）；0.3.18 三新参——`--filter-entity-jurisdiction`（`filter[entity.jurisdiction]`，ISO 3166-1 国码**与** 3166-2 区域码：CH→14、US-MO→1 命中 Nestlé Purina 实探；**姊妹参 jurisdictionCountry 上游整过滤白名单拒 400，不镜像**）、`--filter-entity-status`（`filter[entity.status]`，ACTIVE/INACTIVE/NULL=实体生命周期，LAPSED 属 registration.status 另一字段勿混）、`--page-number`（`page[number]` 1 基，0 → usage_error）。
- 返回：`result={total:14, page:{currentPage,perPage,from,to,total,lastPage}, candidates:[{lei, legal_name, entity_status, jurisdiction, registration_country, registered_as}×5], limit_applied:5}`——`page.lastPage`=诚实翻页界（裸名 Nestle total 140@15/页→lastPage 10）；`registered_as`=国别注册号对照键（0.3.18，跨册 join 用它）。
- 坑：**法定名包含匹配，非模糊容错**（拼错=零命中，不是近似候选）；`total` 是命中总数、`count` 是本页行数；候选**非权威归一**——落库前以 `gleif_lei_records` 复核。

#### `gleif_direct_parent` — LEI → 直接母公司
- 命令：`agentdata company gleif_direct_parent --lei 5493001KJTIIGC8Y1R12`
- 参数：`--lei` 唯一必填。
- 返回：`result={lei:"5493001KJTIIGC8Y1R12", direct_parent:{lei:"549300B56MD0ZC402L06", legal_name:"Bloomberg L.P.", entity_status:"ACTIVE", jurisdiction:"US-DE"}}`；`evidence[0]={quote:"Bloomberg L.P.（LEI 549300B56MD0ZC402L06，ACTIVE）", url:…}`。
- 坑：**404 = 无申报母公司 → 诚实 null 非错误**（顶层 `direct_parent` 为 null，不报 failed）；与终极面各打一端（`gleif_parent` 合面已按「一命令一端点」拆二）。

#### `gleif_ultimate_parent` — LEI → 终极母公司
- 命令：`agentdata company gleif_ultimate_parent --lei 5493001KJTIIGC8Y1R12`
- 返回：`result={lei:"5493001KJTIIGC8Y1R12", ultimate_parent:{lei:"549300RMUDWPHCUQNE66", legal_name:"Bloomberg Inc.", entity_status:"ACTIVE", jurisdiction:"US-DE"}}`。
- 坑：与直接面结论不同是常态（直接=Bloomberg L.P.、终极=Bloomberg Inc.）——控制链取证要两面都取。

#### `fdic_institutions` — 美国受保银行主档
- 命令：`agentdata company fdic_institutions --search 'NAME:"East West Bank"' --limit 3`
- 参数：`--search`（上游原名，ES 全文，如 `NAME:"…"`）、`--filters`（原名，如 `CERT:628`）；`--limit`（默认 5，**无上游墙**——10000 真返 10000）。**`--fields` 未暴露**：8 列集合由 provider 钉死（`NAME,CERT,CITY,STALP,ACTIVE,REPDTE,ESTYMD,ENDEFYMD`）。0.3.0 起纯原名通道（`--name`/`--cert` 糖衣已移除，等价写法即上式）。
- 返回：`result={total:1, institutions:[{cert:31628, name:"East West Bank", city:"Pasadena", state:"CA", active:true, established_date:"1972-01-01", end_date:null, report_date:"2026-06-30"}]}`；`params.fields` 回显钉死的列集。
- 坑：至少给四通道其一（裸扫 27,835 行全库由批线服务，单查面不给）；`ENDEFYMD` 哨兵 `12/31/9999` → `end_date=null`；`active` 由 ACTIVE 列派生；查不到同名要换 CERT 再试（同名行多）。

#### `us_sec_submissions` — SEC CIK → 注册主体身份卡
- 命令：`agentdata company us_sec_submissions --cik 320193`
- 参数：`--cik` 1-10 位数字，三态容错（裸数字/前导零/`CIK` 前缀都收，内部 pad 10 位）。
- 返回：`result={cik:"0000320193", name:"Apple Inc.", entity_type:"operating", tickers:["AAPL"], exchanges:["Nasdaq"], ein:"942404110", sic:{code,description}, filer_category:"Large accelerated filer", state_of_incorporation:"CA", fiscal_year_end:"0926", former_names:[3], business_address:{city,state_or_country,…}, recent_filings_count:1001, filings_total:2269, last_filing_date:"2026-10-19"}`。
- 坑：`ein` 哨兵 `000000000`=外资 → null；`filings_total` = recent + files 两分页合数（别当单一页计数）；`business_address` 州/国键名是 `state_or_country`（不叫 state）；`former_names` 是曾用名史（改名尽调用）。

#### `ror_organizations` — 研究机构主档（ROR v2 双面）
- 命令：`agentdata company ror_organizations --query EMBL`
- 参数：`--query`（检索面，原名）/ `--ror-id`（单档面，0+8 位或完整 ror.org URL 都收）——**同槽 XOR**；`--page` 翻页（上游每页固定 20 条，无 per_page）；`--all-status`（0.2.9 审计收编——检索面专属，单档面拒）。
- 返回：`result={candidates:[{ror_id:"00yx5cw48", name:"EMBL Australia", aliases:["EMBL"], type:"funder", country:"Australia", country_code:"AU", status:"active", established:1974, website:"http://www.emblaustralia.org/", domains:[], parent:null, external_ids:{fundref:…}}×8], total:8}`。
- 坑：**纯商业主体不在册**（查 `gleif_lei_records_search`）；候选非权威归一；`name` 是 v2 `names[].ror_display` 展平；**上游缺省只回 active 机构**——inactive/withdrawn 整段隐藏（0.2.9 实探 AstraZeneca：默认 22 条全 active vs `--all-status` 23 条含 1 withdrawn），尽调场景须显式带 `--all-status`。

#### `vies_vat` — EU VAT 号在线校验
- 命令：`agentdata company vies_vat --vat DE811907980`
- 参数：`--vat` 整串（前两位=成员国码，内部拆 `{cc}/{number}` 两路径段；希腊 `EL` 非 `GR` 原样透传）。
- 返回：`result={valid:true, user_error:"VALID", country_code:"DE", vat_number:"DE811907980", name:null, address:null, request_date:"2026-10-23T04:18:21.887Z", request_identifier:"", approximate:{name,street,postalCode,city,companyType,matchName,matchStreet,matchPostalCode}}`。
- 坑：`name`/`address` 遇 `---` = **成员国遮蔽名址 → null（合法，不是缺数）**；`valid=false` + `user_error=INVALID` = **合法答案 ok=true**（不是失败）；`user_error` 其他值（成员国系统离线/限流）才归 `upstream_unavailable`。

#### `usaspending_spending_by_award` — 联邦合同/拨款按受款人
- 命令：`agentdata company usaspending_spending_by_award --recipient-search-text "Lockheed Martin" --start-date 2024-01-01 --end-date 2024-12-31 --limit 3`
- 参数：`--recipient-search-text`（上游数组语义，标量自动包一层）、`--award-type-codes`（逗号串→数组，默认合同四型 A,B,C,D）、`--start-date`/`--end-date`（单端自动补端）、`--fields`（逗号串→数组）、`--limit` 1-100、`--page`、`--subawards`。
- 返回：`result={page_metadata:{page,hasNext,last_record_unique_id,last_record_sort_value}, has_more:true, awards:[{award_id:"Z61H", recipient_name:"LOCKHEED MARTIN CORPORATION", award_amount:16416.33, start_date:"2012-11-08", end_date:"2026-07-20", awarding_agency:"Department of Defense", generated_internal_id:"CONT_AWD_Z61H_9700_FA822408G0001_9700"}×3], date_range:{startdt:"2024-01-01",enddt:"2024-12-31"}}`。
- 坑：**行内 `start_date`/`end_date` 是合同期不是查询窗**（查询窗看 `date_range`——上例 2012→2026 合同期 vs 2024 窗并存）；**端点不给 total**——`page_metadata.hasNext` 是断页依据；`award_id` 是截短形（`Z61H`），全键在 `generated_internal_id`；名称拼受款人，母子集团不合并，落库前以 CIK/UEI 收窄。

#### `ted_notices_search` — 欧盟采购公告（TED v3 expert search）
- 命令：`agentdata company ted_notices_search --query 'organisation-name-buyer=Siemens* AND organisation-country-buyer=DEU' --limit 5`
- 参数：`--query`（必填，expert 式表达式——买方名=`organisation-name-buyer=NAME*`、国别=`organisation-country-buyer=ISO3`、CPV=`classification-cpv=`8 位，AND 组合）；`--limit` 1-250（251→400）；`--page`；`--fields`。0.3.0 起纯原名通道（`--name`/`--country`/`--cpv` 糖衣已移除，等价写法即上式）。
- 返回：`result={notices:[{publication_number:"671086-2023", publication_date:"2023-11-03", title:"Germany – Customer survey services – Befragungssoftware …", …}×5], has_more:true}`；`query` 回显=所发表达式 `"organisation-name-buyer=Siemens* AND organisation-country-buyer=DEU"`。
- 坑：**`organisation-name-buyer=X*` 是尾通配的前缀匹配**（不是包含）——`Siemens` 命中 `Siemens*`；前导通配被上游 400 拒绝；`publication_number` 是稳定键；`has_more` 按满页推断（上游不给 total）；**`scopes` 参数勿信**（0.2.9 审计：POST 体给 BOGUS 与 CAN 回同混流——参数被静默丢弃，官方页不载，未收编）。

#### `gb_fts_release_packages` — 英国 WTO 线上采购（Find a Tender OCDS）
- 命令：`agentdata company gb_fts_release_packages --name nhs --updated-from 2026-10-01 --updated-to 2026-10-27 --limit 5`
- 参数：`--stages`（默认 award）、`--limit` 1-100、`--cursor`、`--updated-from`/`--updated-to`（→updatedFrom/To，**裸日期本地补 T00:00:00Z/T23:59:59Z**——裸日期上游 400）、`--name`（客户端包含过滤糖衣）。
- 返回：`result={rows:[{ocid:"ocds-h6vhtk-0790c2", date:"2026-10-27T09:31:30Z", tags:["award","contract"], buyer:"UNIVERSITY HOSPITAL SOUTHAMPTON NHS FOUNDATION TRUST", suppliers:["Eleventh Hour Group Limited"], supplier_ids:["GB-COH-11448279"], award_values:[], tender_title:"W…"}×5], next_cursor:"dXBkYXRlZEZyb20…", has_more:true, total_in_page:100, matched_on:"buyer|suppliers contains"}`。
- 坑：**`name` 是客户端过滤**（上游 OCDS 面无名称检索参数）——故**恒取满页 100 再滤**（`assembled_from.fetch_limit_forced=100` 回显），按 `--limit` 取原页再滤几乎必空；`total_in_page`=100 是原页行数、`count`=筛后行数；`supplier_ids` 是 GB-FTS/GB-COH 注册键（挂批线同键）。

#### `gb_contracts_finder_published_notices` — 英国门槛下合同（Contracts Finder OCDS）
- 命令：`agentdata company gb_contracts_finder_published_notices --name council --published-from 2026-10-20 --published-to 2026-10-27 --limit 5`
- 参数：`--published-from`/`--published-to`（→publishedFrom/To，**裸日期合法**——与 FTS 相反，两面互补）、`--stages`（0.2.9 审计收编：tender|award 原名直达，缺省不发=混流）、`--limit` 1-100、`--cursor`、`--name`（同 FTS 的客户端包含过滤）。
- 返回：`result={rows:[{ocid:"ocds-b5fd17-ce3aaa76-9cbe-4c50-abcb-0c178baf4eb8", date:"2026-10-26T17:34:32Z", tags:["award"], buyer:"Nottingham City Council", suppliers:["Hanson Quarry Products Europe Ltd T/A Heidelberg Materials Contr"], supplier_ids:["GB-CFS-327139"], award_values:[]}×5], next_cursor:"cHVibGlzaGVkRnJvbT0yMDI2…", has_more:true, total_in_page:100, window:{published_from,published_to}, matched_on:"buyer|suppliers contains"}`。
- 坑：**双日期缺省=近 7 天滚动窗（我们的默认，非上游）**——无窗口上游恒空；续走 `--cursor` 请带同一窗口；`supplier_ids` 是 GB-COH/GB-CFS 双形；**stages 真过滤非回显**（0.2.9 实探同窗：基线 100 行混流 award 88+tender 2+planning 3，`--stages tender` 59 行纯 tender/tenderAmendment、`--stages award` 100 行纯 award/awardUpdate）；非法值上游 400 自描述（code 3200「not a valid OCDS stage」）——不设本地墙。

#### `us_sec_fulltext_search` — SEC 申报正文检索 2001+
- 命令：`agentdata company us_sec_fulltext_search --q "artificial intelligence" --forms 8-K --limit 5`
- 参数：`--q`（全文）、`--forms`（表单类型逗号串）、`--startdt`/`--enddt`（**单端自动补端**——上游只在两端同给时才应用区间，单端静默忽略）、`--limit`（客户端切片，≤100）。
- 返回：`result={total:10000, total_relation:"gte", hits:[{adsh:"0001683168-20-000837", cik:"0000790526", company:"RadNet, Inc.", form_type:"8-K", file_date:"2020-03-16", period_ending:"2020-03-13", doc_url:"https://www.sec.gov/Archives/edgar/data/790526/000168316820000837/radnet_8k-ex9901.htm"}×5], limit_applied:5, date_range:null}`。
- 坑：**`total_relation:"gte"` = 截顶≥一万，非精确命中数**；不传日期窗 = 全史 2001+（`date_range` 回显 null）；`adsh` 与 sec 批线语料同键（可 join）；`company` 已剥 `(TICKER)(CIK)` 括号尾。


## 12. 上游参数对账表（面验收标准维度 2——2026-11-03 补册）

每上游一表：已知上游查询参数 → 收编/不收编 + 证据分级（A=官方文档页 / B=一手实测 / C=推断未探）+ 探针日期。**本册只补 0.3.30 / 0.3.32 / 0.3.33 新上游**——更早的欧洲国别注册册等立册早于本标准（0.3.23 验收批立），其对账按各批当时的探针记录在案。

**2026-11-04 补册（本批 0.3.37–0.3.40 新 provider）**：本册新补三表——RU 俄央行 `ru_cbr_credit` / BR 央行 Olinda 册族 `br_bacen` / TR BDDK `tr_bddk`。**归口口径：一 provider 一表**——同机关跨域的 legal 侧 provider（`ru_cbr_warning` / `br_bacen_regimes` / `br_bacen_complaints` / `tr_spk`）**不并入本册**，各立一表于 legal 册 §17（TR SPK 的 company 侧 `tr_spk_borsa` 已在本节成表，不重复建）。**C 级标注约定**：只有研究册（册 235/236/237）记载而本树未复核的项，一律标 **C 级（册载未复核）**，不冒充实测。

### NZ Companies Office（nzco_companies / nzco_directors）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `mode` | ✅ 烤 `standard`（canonical 全参集的一部分） | B（2026-11-03 实测） |
| `type` | ✅ 烤 `entities` | B |
| `q` | ✅ `--q`（**必填**；登记册索引亦可按公司号命中） | B |
| `advancedPanel` | ✅ 烤 `true`（canonical 全参集的一部分——**裸 `?q=` 上游静默回空匹配**，假阴族） | B（2026-11-03 实测：裸 ?q= 空集，全参集有命中） |
| `entityTypes` | ✅ `--entity-types`（闭集 checkbox 码 ALL / LTD / UNLTD / COOP / ASIC / NON_ASIC） | B |
| `start` | ✅ `--start`（**分页器自语汇**：行偏移，page N = (N-1)×limit） | B |
| `limit` | ✅ `--limit`（**只认 5 / 15 两个实测值**，其余上墙；上游分页器露出的即这两档） | B（2026-11-03 实测两值） |
| `has_next` | ✅ 由分页器偏移推出（读上游页脚的分页偏移，非自造布尔） | B |
| 公司号（董事面路径段） | ✅ `--company-number`（纯数字墙；先经 `nzco_companies` 取号） | B |
| 董事面 H1（公司名+号+状态） | ✅ 收编为**归属确认**——H1 与请求号不符即拒配行（不归属他人公司） | B |
| 现役/卸任区分（ceased 区） | ✅ 收编——现役=td.director 块；卸任区异构，**不进本面** | B |
| `format=json` / 内部 API 端点 | ❌ 上游只出 UI HTML——**无 API 形态**，不臆造 JSON 端点 | B（2026-11-03 实测） |
| 股东/抵押/年度申报等其他 tab | ❌ 未立面——本批只做检索与董事两面；其余 tab 形态未探 | C（点名未探） |

### CZ ARES（cz_ares_ekonomicke_subjekty / cz_ares_ekonomicke_subjekty_vyhledat）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 路径段 `ico` | ✅ `--ico`（**上游自身 `[0-9]{8}` 校验器**——本地按同一正则拒，正则原文带在错误里；ARES 代号 `ARES_00358750` 不是 IČO，同拒） | B（2026-11-03 实测：123→400 VSTUP_NEVALIDNI_FORMAT_ICO；ARES_00358750→400） |
| `obchodniJmeno`（POST 体） | ✅ `--obchodni-jmeno`（**上游 camelCase 原样上线**；面内先折叠为 ASCII 再上线——上游只折叠记录名不管查询词，查询词带变音符会漂移命中集：「ČEZ」→30 个 "EZ …"，「cez」→46 个含 ČEZ 的名称） | B（2026-11-03 实测两值） |
| `pocet`（POST 体） | ✅ `--pocet`（1-100 **我方**礼貌上限；上游未公布最大值——不冒充上游墙） | B（发 200 验证）+ C（上限为我方判定） |
| `start`（POST 体） | ✅ `--start`（行偏移 ≥0） | B |
| `pocetCelkem`（包封） | ✅ 收编为 `total`（**真实总数**，非本页行数） | B |
| `ico`（行内） | ✅ 收编为 `ico`（**唯一可 join 键**；RZP 主源行无此键 → null，不拿 `icoId` 顶替） | B（2026-11-03 实测 RZP 行） |
| `icoId`（行内） | ✅ 收编为 `ico_id`（**ARES 代号**；仅 ROS 家族行等于 IČO，代号被单档面校验器拒——不可作 join 键） | B |
| `sidlo` / `kodAdresnihoMista` | ✅ 收编为 `address`（结构化原样）+ `address_text`（`kodAdresnihoMista`=RUIÁN 地址点码，地址图 join 键） | B |
| `seznamRegistraci`（16 册矩阵） | ✅ 收编为 `register_status`（**每册自己的状态**，非公司一个总状态） | B |
| `dalsiUdaje`（各源变体） | ✅ 收编为 `sources`（res/ros/rzp/vr 各一行，含法院源卷号 `spisovaZnacka`） | B |
| `czNace2008` / `czNace` | ✅ 双槽收编（`nace_2008` / `nace`——**两套码表并存**，不合并） | B |
| `subRegistrSzr` | ✅ 收编（SZR 子册登记号） | B |
| `dic` / `financniUrad` / `pravniForma` / `pravniFormaRos` / `datumVzniku` / `datumAktualizace` / `primarniZdroj` | ✅ 逐项收编（`pravniForma` 与 `pravniFormaRos` 双槽不可合并；`dic`=CZ+ico 即 VAT 键） | B |
| `adresaDorucovaci` | ✅ 收编为 `delivery_address`（投递地址，与登记地址分列） | B |
| GET 检索端点 | ❌ **上游检索只出 POST**（GET 回 400）——不臆造 GET 形态 | B（2026-11-03 实测） |
| 16 册各自的明细面（RES/RZP/VR 单册明细） | ❌ 未立面——本批只做 ARES 单档与名称检索两面；各册明细面形态未探 | C（点名未探） |

### GG GFSC（gg_gfsc_regulated_entities / gg_gfsc_registered_businesses）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `companies[]`（整档 feed） | ✅ 整拉本地扫（**feed 无查询面**——afdb 除名册姿势：一次拉取 24h 缓存，全部过滤本地做） | B（2026-11-04 整拉 3,795+133 行） |
| `name` / `GFSC_x0020_Ref` / `Licences` / `View`（HTML 内嵌显示字段） | ✅ 剥壳收编（文本=值；View 的 href=登记册自身详情路径 `detail_path`；name 前导 `\t` 折叠） | B（行 0 逐字段实测） |
| `Filters`（纯文本孪生） | ✅ 监管面收编为 `licence` / 指定业务面收编为 `category`（**组标签原文 verbatim、逗号内嵌**——"Secondary Licensee, Pension Provider" 是一个组合组 43 行；过滤=contains） | B（64 个 distinct 标签计数实测） |
| `surrendered` | ✅ 收编为 bool（**wire 上是 "0"/"1" 字符串**）+ `--surrendered` 过滤 | B（3,270/525 两值实测） |
| `Status` | ✅ 收编（null 1,571 / Active 1,579 / Inactive 645——**null=登记册未表态**，两滤均不沾，非缺失） | B |
| `GreenFund` / `Natural_Capital_Fund` | ✅ 收编为 bool（"Yes"→true；12 行 Yes） | B |
| `id`（feed 内部行号） | ✅ 收编（行唯一 1..5177；**与公开 ref 是两个键**） | B |
| `ref` 精确滤 | ✅ `--ref`（**无位数假设**——legacy 5-6 位 ref 实存：16020/80277/134767） | B（non-7digit 清单实测） |
| 行粒度（一实体多行） | ✅ 包封双计数 `total_matched`（行）+ `entities_matched`（去重 ref；26 个 ref 重复实测） | B（1818 Venture Capital 双行对实测） |
| `limit` | ✅ `--limit` 1-100（**本地切片墙**——上游无分页参） | B（发 200 验证）+ C（墙为我方判定） |
| registeredbusiness 面的 status/surrendered/GreenFund | ❌ 该 feed 本就无这些字段——不臆造 | B（row keys 实测） |
| GFSC 站内搜索 UI 参数 | ❌ 未收编——feed 即该搜索的后端整档，UI 参数无独立价值 | B |

### JE JFSC（je_jfsc_regulated_entities）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `Keyword`（POST 体） | ✅ `--keyword`（**必填本地墙**——空关键词=整册枚举，收割侧另行；PascalCase 键原样上线） | B（2026-11-04 Barclays PageSize 5 一发）+ C（空词枚举行为未实测——按站内搜索语义判） |
| `PageSize`（POST 体） | ✅ `--page-size`（1-100 我方礼貌上限，默认 20；上游未公布最大值——不冒充上游墙） | B（PageSize 5 发 200） |
| `PageNumber`（POST 体） | ✅ `--page`（1-based；`has_more`=PageNumber<Pages） | B |
| `Refiners`（POST 体） | ❌ **不收编不上送**——facade 选项值=空格拼接小写键（"bankingdc fundservicesbusinessfsb"），上游一改词即断（rasff 先例） | B（选项值形状实测） |
| `NoResults`（包封） | ✅ 收编为 `total`（**结果数、非零旗**——Barclays→NoResults=1 且带一行） | B（实测） |
| `Pages` / `PageNumber`（包封） | ✅ 收编为 `pages` / `page` + 推出 `has_more` | B |
| `SuggestedTerm`（包封） | ✅ 收编为 `suggested_term`（null 直传） | B |
| `Results[].Title` / `Url` / `Type` / `Rank` | ✅ 收编为 `name` / `url`（绝对化）/ `type` / `rank`；`entity_id`=Url 数字尾 | B |
| `Results[].Properties[LawSection]` | ✅ **原文照带** `law_section_text` + 析三元组 `law_sections[]`（"Banking (DC) (ref. DC0076), …"→law/code/ref；原文是契约、三元组是便利） | B（Barclays 五段实测） |
| 实体详情页 HTML | ❌ 未立面——Url 指向的登记册详情页为 HTML 面，本批只做检索面 | C（点名未探） |

### KZ GBD_UL（kz_gbd_ul_companies）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 门户会话（`/datasets/view` Set-Cookie） | ✅ 数据集页自举铸会话，配对缓存 15 分钟（ungm 反伪造同构）；404=配对过期自动重收一次 | B（2026-11-04 四轮：裸/仅 cookie/仅头组全 404，cookie+XRW+Accept+Referer 200） |
| `X-Requested-With` / `Accept` / `Referer`（头组） | ✅ 恒发（**仅 cookie 仍 404**——头组是通道的一部分，t13） | B |
| `index=gbd_ul` / `version=v1` | ✅ 面内恒发（**version 缺=Play 500 "null"**） | B（研究册 209；version 形状探针轮 1） |
| `text` | ✅ `--text`（服务端名称滤；total 随滤后计数） | B（2026-11-04 实测 ВЕЛЛЕТ→2） |
| `page` | ✅ `--page`（1-based；**过末页静默吸附末页**——page 200199@count=5 回 currentPage=200198 末页 4 行；has_more 读回显 currentPage） | B（t26 实测） |
| `count` | ✅ `--count` 1-20 本地墙（**上游硬钳 20**：count=100 回 20 行、totalPages 按钳后值重算 50050） | B（t22 实测） |
| `column` / `order`（排序参） | ❌ **静默忽略**（与基线同序回）——不立面不上送 | B（t24/t25 与基线逐行同序实测） |
| 13 列（nameru/namekz/okedru/okedkz/statusru/statuskz/addressru/addresskz/bin/datereg/director/id） | ✅ 双语列对 verbatim 收编；缺值 ""→null；bin=12 位硬键（**前 BIN 纪元行 bin=null**）；datereg 三态原文（裸/`+06:00`/`+05:00`） | B（t12/t23/t27 混形实测） |
| `totalCount` / `totalPages` / `currentPage`（包封） | ✅ 收编为 `total` / `pages` / `page`+推出 `has_more` | B |
| sibling 数据集（gbd_ul 衍生面） | ❌ 死门勿再探（研究册 209 定谳） | B（研究册轮） |

### IN SEBI（in_sebi_intermediaries / in_sebi_default_brokers）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `intmId`（POST 体） | ✅ `--category`（37 类目 verbatim slug→intmId 闭集，默认 sb_equity） | B（2026-11-04 i8 intm30/i9/r2 intm7 三类目路由实测） |
| `search` / `regNo`（POST 体） | ✅ `--search` XOR `--regno` **硬墙二选一**（空 search 全类目服务端超时：intmId=30 整类 240s+ 死于研究期） | B（i8 MOTILAL→8 渲染行=7 真卡、i9 INB030484617 精确；超时=研究册 232 实测） |
| 卡片 title/value 对 | ✅ 逐对收割：已知标签映 snake_case（Name→name…Status→status 共 12）、**未知标签 verbatim 照带**（CRA 卡 Contact Person/Correspondence Address 实测）；E-mail `&#64;` 实体 unescape | B（i8/r2 字段集变体实测） |
| 空骨架卡（仅序号无字段对） | ✅ 跳过（非数据行） | B（i9 尾卡实测） |
| 一实体多所多卡 | ✅ verbatim 保留（登记册自身多行形状；下游去重键=regno+exchange） | B（册 232 MOTILAL OSWAL 多所行） |
| 负册 `doBroker=yes`（GET 一发整册） | ✅ 无参数面（1.24MB 445 卡，无分页无检索）；Accept: text/html 照实测通道 | B（i10 一发 445 卡实测；Status 三值 80/215/150） |
| 卡片外的页面脚手架 | ❌ 不收编（分页器/序号 div 非数据） | B |

### TR SPK Borsa（tr_spk_listed）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 查询参数 | ❌ **上游无查询面**（两墙裸 GET；Swagger v2 全 80 端点中这两列表零参数——本地扫家族） | B（2026-11-04 t1/t2 实测） |
| 路径段 `mersisNo`（单记通道） | ✅ `--mersis`（16 位 MERSIS 硬形状墙；XOR 扫描滤） | B（sirket_0470 命中/sirket_bogus null 壳两发实测） |
| `sirketVarmi`（单记信封旗） | ⚠️ **原样返回但不作存在信号**——册外 MERSIS 也答 true+全 null 壳（t2 钉）；found=unvani 非空才是诚实负信号 | B（bogus 0000000000000001 实测） |
| 10 列（adresIl…unvani） | ✅ verbatim 收编；`""`→null（mkkSicilNo `""`/null 不一致均归 null）；kepAdresi/unvani 尾随空格 strip | B（t1/t2 行形实测） |
| 生命周期状态 | ❌ 无独立列——**内联于 unvani**（"(İFLAS NEDENİYLE) TASFİYE…" 16 行），登记册自家措辞 verbatim 不拆 | B（İFLAS 行实测） |
| 段别 | ✅ 本地 stamp `segment: borsa\|borsadisi`（墙选择参数 `--segment`） | B |

### 4.32 US 城市执照 Socrata 三面批（2026-11-05，agentdata 0.3.49）——SDK 首组 US 市轴面（主机词干命名，'lacity' 非 'la_'）

0.3.48 州轴裁定（面取州码前缀，ny_open_data 先例）延至市轴：**城市面取主机/地方词干**——data.cityofchicago.org→`chi_bacp_licenses`、data.cityofnewyork.us→`nyc_dcwp_licenses`、data.lacity.org→`lacity_registrations`；`lacity` 刻意不用 `la_`——'LA' 是 ISO-3166 alpha-2 老挝，SDK 前缀是国码（tx_tdlr 命名先例的镜像教训）。三域均为 keyless Socrata SoQL verbatim 通道（co_rues/tx_tdlr 契约：$where 原文 / $limit 1-500 / $offset>=0 深翻友好（芝加哥实探 1,210,000）/ $order 拒 NULLS；无 total 回声不伪造）。company 49→52 面，总 163→166。

#### `chi_bacp_licenses` — 芝加哥 BACP 营业执照全史册（辖域 US；data.cityofchicago.org r5kz-chrr，1,210,956 行全史 1997→，TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 双层营业键 | ✅ account_number（跨址企业账户）× site_number（址）+ license_id（次发）+ id=license_number-到期压缩键（'2993638-20261216'）——三城批最富键栈 | B（3 行实测） |
| license_status 码 | ✅ 逐字 verbatim（AAI=在册/AA/AIN/CAN）——**不猜 'clear' 变体**，SoQL 过滤器按原文收 | B |
| 六日期生命周期 | ✅ application_requirements_complete→payment_date→license_approved_for_issuance→date_issued→license_start_date→expiration_date | B |
| 分类学四级 | ✅ license_code×license_description×business_activity_id×business_activity（1475 'Consumption on Premises - Incidental Activity'） | B |
| 刷新节奏 | ✅ payment_date 日刷（探针行携 2026-11-03 付款/11-04 签发）→ TTL 24h（三城唯一日刷） | B |
| 地理栈 | ✅ ward/precinct/police_district/community_area(+name)/neighborhood/ssa + lat/lon/point；:@computed_region_* 5 枚逐行直通 | B |

#### `lacity_registrations` — 洛杉矶在营企业营业税登记册（辖域 US；data.lacity.org 6rrh-rzua，632,799 行，TTL 7d 保守）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 在营企业**营业税登记册非执照册**；预登记可携未来 location_start_date | B |
| location_account | ✅ 账户-地点-段压缩键（'0000000108-0001-3'）——唯一联结键，无 DUNS/登记号列 | B（2 行实测） |
| 行业码面 | ✅ naics+primary_naics_description（721310 'Rooming & boarding houses'）——**三城批唯一行业码面**（芝加哥/NYC 携执照分类学，LA 携 NAICS） | B |
| mailing_* 族 | ✅ present-only 逐行（Socrata 省 null；行 1 无、行 2 携 mailing_address/city/zip） | B |
| computed_region 漂 | ✅ 列数逐行 5↔6（落额外区者多一列）——**原样直通不投影**（verbatim 通道胜 per-face 投影，三面同判） | B |
| TTL | ✅ 无钉死节奏→7d 保守（非日刷证据不足不装日刷） | B |

#### `nyc_dcwp_licenses` — 纽约市 DCWP 执照册（辖域 US；data.cityofnewyork.us w7w3-xahh，72,452 行，TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册身份 | ✅ DCWP 自家申请+执照册**非上锁的 licensed-locations 表**（研究卷钉死） | B |
| 键栈 | ✅ license_nbr=号+局后缀（'0016371-DCA'）over business_unique_id（'BA-1322274-2022' 企业锚带年份） | B（2 行实测） |
| Surrendered 行 | ✅ 留册（history 非在册专集）——status 族 Active/Surrendered/Expired | B |
| 地址族 | ✅ 拆分式 address_type/building/street_name/secondary_name(present-only)/city/state/zip/**borough 自列**（Manhattan 全拼） | B |
| 规划地理栈 | ✅ community_board '105'/council_district/**bin 楼宇 1036083/bbl 地税段 1012940033**/nta 'MN17'/census_tract/census_block_2010_ | B |
| computed_region | ✅ 此主机无（三列地理栈即投影）——与 chi/la 直通判并存不矛盾：通道 verbatim，缺列是主机自己的事 | B |
| 刷新滞后 | ✅ 研究卷钉 ~2.5 月 → TTL 7d | B |

命令面：

```bash
agentdata company chi_bacp_licenses --where "license_description like 'Consumption%'" --limit 5
agentdata company lacity_registrations --where "naics like '7213%'" --limit 5
agentdata company nyc_dcwp_licenses --where "business_category='Secondhand Dealer - General' and license_status='Active'" --limit 5
```

### 4.33 FMCSA 机动车承运人 Company Census 全史册（2026-11-09，agentdata 0.3.51——**0.3.54 已随 transportation 立轴迁册**）

> USDOT 号的语义是运营人册——2026-11-10 用户裁定 A 随第九域迁出 company（55→54 面）。本节判读表（全史册性质/dot_number 硬键/53 键逐行变形/双址块/officer 照录/4a2k-zf79 walk-away/Socrata 通道）与命令面整段迁 [transportation-thirdparty-api-design.md](transportation-thirdparty-api-design.md) §3.3，命令前缀改 `agentdata transportation us_fmcsa_carriers`。company_officer_1/2 公开册照录先例自此由 transportation 域红线承接（CCAR 自然人机主同法）。

### 4.34 ACPR 金融监管主体册+授权时间线双面（2026-11-10，agentdata 0.3.53）——FR 公司主档第二轴（regafi.fr ODS Explore v2.1）

fr_recherche（DINUM 聚合检索）之后的法国第二对公司主体面：**Regafi=ACPR（审慎监管管理局）官方金融部门册**——regafi.fr 的 React/huwise 壳下真后端是 Opendatasoft Explore API v2.1，全开无门。company 53→55 面，总 176→180。

#### `fr_regafi_entities` — ACPR 受监管金融主体册（辖域 FR；regafi.fr ODS prd-banque-entites，**25,890 行**（2026-11-10 活数；研究探针 11-02 计 25,693——册在长），TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 受监管主体全册（银行/支付/投资/电子货币…）——categorie 多值列 24 值词表 facet 实测（Agent PSP 22,485 / Établissement de Crédit 941 / Entreprise d'Investissement 1,009 / Monnaie Électronique 320 / Etablissement de paiement 584…），ACPR 会加新 regime——开放直传不封 | B（group_by facet） |
| 行键 | ✅ id_referentiel=官方键；**lei+siren=双硬键**（SIREN 连 FR 公司主档、LEI 连 GLEIF）；id_entite_parente+denomination_entite_parente=**母公司边** | B（活行实测） |
| 嵌套 | ✅ ODS 双态串行化——cib（银行码史）/nom_commerciaux（更名史：Boursorama→BoursoBank 2023-02-22 活锚）/evenements 时串时对象 →`_parse_json_strings` 原地解析、已解析值不动 | B（双态活证） |
| 通道 | ✅ ODSQL where 本地拼装（等值项 AND 连接+search(denomination) 全文通道）；limit 顶棚 100（ODS v2.1）；total_count 上游回显照录；无门无 WAF（诚实 agentdata UA 直连 200）；0.5/2 | B（2026-11-10 活探） |
| 教训 | ✅ 首活冒烟坐实 **`str(None)`→"None" 串化坑**——None 过滤项拼成 `siren="None" AND …` 得 0 行假答案；_term None 先卫后 str（离线墙钉：缺席过滤永不入 where） | B（当日活修） |

命令面：

```bash
agentdata company fr_regafi_entities --q Lille --limit 3
agentdata company fr_regafi_entities --siren 265907741
```

#### `fr_regafi_authorisations` — ACPR 授权时间线册（辖域 FR；regafi.fr ODS prd-banque-autorisations，**31,107 行**，date_debut 1946→今（实锚 1977-05-27），TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 每授权一行的时间线——id_referentiel 外键 join 实体面；nature_autorisation 七词封闭集（Agrément/Autorisation/Habilitation/Enregistrement/Approbation/Inscription liste/Exemption d'agrément）；situation 封闭对 ACTIF/MANDAT | B（facet 实测） |
| 服务级块 | ✅ ~40 个 \*_json 列族（services_paiement/emissions_cryptos/cautions_réglementées/directives_bancaires…）各带自家 date_debut——**机构级授权史的分块载体**；ODS 双态同上原地解析（cautions 于 réf 36 已解析、secours_api_json 于 id 332 仍 JSON 串——双态同册并存） | B（双态活证） |
| 通道 | ✅ 同 provider 双 op 面（host 层桶共享）；id_referentiel 整数项**不引号**；`"` 值一律拒（本地拼装永不绕内插）；0.5/2 | B |

命令面：

```bash
agentdata company fr_regafi_authorisations --id-referentiel 79 --limit 3
agentdata company fr_regafi_authorisations --nature Agrément --situation ACTIF --limit 3
```

### 4.35 DE Unternehmensregister 结构化检索面（2026-11-12，agentdata 0.3.56）——DE 公司主档第二轴（de_inso 破产公告后的登记册检索）

Unternehmensregister（www.unternehmensregister.de，联邦官方企业登记册发布平台）的结构化检索通道：**三跳令牌链**——POST /de/germany/landing 铸 `{"token": <231 字符>, "status": 200}`（缓存 45min，mx_cnv token-hour fork 先例）→ GET /de/suche 带 token+`RSC: 1`+`Accept: text/x-component` 双头 → **React 服务器组件流**（RSC 行协议 `N:{"…"\n`）里逐行提取 `searchResults` 块。company 54→59 面。

#### `de_register_search` — 企业登记册结构化检索（辖域 DE；unternehmensregister.de /de/suche，TTL：search 跳永不缓存）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 登记册结构化检索——companyDto 行**euid=强连接键**（`DED2601V.HRB252581` 形：州码+法院码+登记类型+号），HRB 裸号须配法院码才唯一；registerNumber/state/legalForm/lastUpdate/publications 随行；公告数=母公司边计数 | B（2026-11-12 活探 tmp/probe-sdk-0356/） |
| 行整形 | ✅ companyDto camelCase 键（registerNumber 非 register_number——首版 reason 读错键恒 "—"，测试钉当场抓修）；[searchTerm]="exact"=**精确短语**；currentPage/totalPages=上游真值照录（Siemens Energy 34 页） | B（活行实测+离线钉） |
| 通道 | ✅ RSC 流 string-aware 花括号配平——引号内花括号/转义引号 decoy 全过（测试钉 decoy）；search 跳永不缓存（令牌链时序——缓存回放会带死令牌）；keyless 无门 | B（活探+离线钉） |
| 墙 | ✅ `q` 必填（空=上游拒绝）；`--offset` 透传（真分页 current_page=offset+1 语义）；结果上限由上游配额把守（"1,000-hit cap" 触发时 reason 显式声明） | B |

命令面：

```bash
agentdata company de_register_search --q "Siemens Energy AG"
```

### 4.36 J-PlatPat 三面 IP 检索（2026-11-12，agentdata 0.3.56）——JP 公司主档 IP 轴（JPO 官方门户 keyless 破门）

J-PlatPat（www.j-platpat.inpit.go.jp，JPO 官方商标/专利/意匠门户）三面一次落齐：**自铸 hash 门**——SPA 不发 cookie，客户端自铸 U=uuid4/L="ja"/D="S0101"/S="www"/T=时刻五件，POST wsc1101 换 ECRL=105/ECKY（缓存 30min 三面共用），Z=sha256 按 ECRL 位拼装（105=0b1101001→bits 1,3,6 ride——sha256(U+"ja"+ECKY)，bit4 D 不参与）。DE/AU/ES/BR/CA 先例后的 JP 柱。

#### `jp_trademark_search` — 商标检索面（辖域 JP；/app/tradeapi/wst0303，TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 出願/登録商標检索——41 键行，holder=APPN_RIGHT_HOLDER_HOLDER[]（**名字级 join，无法人番号**——硬键走 NTA bulk 线）；APP_NUM=出願番号键；katakana 全角、拉丁半半角自归一（"POWER" 中全角存储行实测） | B（2026-11-12 活探） |
| 枚举键 | ✅ 年份切片 FILTER_INFO{ITEM=PER_APP_Y_BY, COND, COMPAR_COND_SIGN}——**SIGN 必带**（COND 无 SIGN 被静默无视：2020 与无滤同答实测）；=/>=/≤/> 全验证；类目 facet PER_DIVISION（Nice）/TRADEMARK_TYPE/APP_TYPE | B（活探矩阵） |
| 通道 | ✅ SIMPLE_SEARCH_DISP 单键体（AUTO_NARROW_FLG=1——上游静默收窄并报 PRE 总数=免费计数）；SEARCH_TARGET_TYPE {APP_REG_INFO:1, BUL:0} 商标面独有 | B |
| 墙 | ✅ 3,000 行单呼帽、无翻页键（PAGE/OFFSET 键=C90001-E schema 拒）；超帽=C90003-E——按年切片再按 facet 桶走；**RSLT_CD=8=captcha**（异常流量下测得）——raise 永不穿越重试；4s/请求礼貌档永不触发 | B（活探） |

#### `jp_patent_search` — 专利检索面（辖域 JP；/app/comsrch/wsp0103，TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 37 键行，holder=APPN_RIGHT_HOLDER[]；**NUM_LST_MAX_CNT:0**（专利面独有——非 0 答 C90001-E 实测）；KNOWN_Y_BY 年维+PER_FI facet | B（活探） |
| OTID 翻案 | ✅ 浏览器体带顶层 OTID:null，但 **null ≡ 键缺席**——transport None 滤除后 A/B 背靠背同答 2,547 行（2026-11-12 实证）→面不发 OTID（缓存键确定性保住） | B（A/B 活证 tmp/probe-sdk-0356/p2b） |
| 通道 | ✅ 同 hash 门同 GET_LISTINFO 契约；AUTO_NARROW 免费计数（ソニー KNOWN_Y_BY 2024 收窄 1,265） | B |
| 墙 | ✅ 同商标面（3,000 帽/SIGN 必带/captcha RSLT_CD=8 raise/C90001-E schema drift raise——面只送已验证形） | B |

#### `jp_design_search` — 意匠检索面（辖域 JP；/app/dtaapi/wsd0203，TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 27 键行，holder=APPN_RIGHT_HOLDER[]；PER_APP_Y_BY 年维+PER_CLASSIFY facet；行意匠出願番号（意匠出願2020-501509 形实测） | B（活探） |
| 通道/墙 | ✅ 同 hash 门同墙族（无 SEARCH_TARGET_TYPE、无 NUM_LST_MAX_CNT:0——两面独有的反面对照钉）；C90003-E 超帽同律 | B（活探+反面钉） |

命令面：

```bash
agentdata company jp_trademark_search --q ソニー
agentdata company jp_patent_search --q ソニー --year 2024 --year-sign ">="
agentdata company jp_design_search --q ソニー
```

### 4.37 KR KIPRIS 专利检索面（2026-11-12，agentdata 0.3.56）——KR 公司主档 IP 轴（kr_hometax 事业者状态后的第二 KR 面）

#### `kr_kipris_patents` — 专利/实用新案检索（辖域 KR；www.kipris.or.kr form-urlencoded GET，TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ KR 专利公开/公报检索——行 AN（出願号）+APC（公开号）双键；TL 带 `<!HS>/<!HE>` 高亮锚 verbatim（连接键前剥）；APBRN "&nbsp;" 占位→null 不伪造；totalCount=上游真值（205 实测） | B（2026-11-12 活探 tmp/probe-sdk-0356/） |
| 查询语义 | ✅ queryText=expression=historyQuery 三参同值 q（verified body only）；form-urlencoded GET；page 1 基 | B |
| 墙 | ✅ "98"=零命中/"99"=墙代码（结构化应答非错误）；**page 帽 255**（越界=99 墙）；**page-size 帽 2000**（本地墙）；q 必填 | B（活探矩阵） |

命令面：

```bash
agentdata company kr_kipris_patents --q 삼성전자 --page-size 3
```

### 4.38 ES OEPM 工业产权公报期索引面（2026-11-12，agentdata 0.3.57）——ES 公司主档知产轴第二柱（es_cnmv/es_borme 后；jp_jplatpat 后 SDK 第二 IP 门户）

#### `es_oepm_bopi` — BOPI 期索引+双分类学（辖域 ES；sede.oepm.gob.es/apibopiweb；issue TTL 24h / 分类学 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 工业产权官方公报（BOPI）单期出版元数据——idPdfUcm/idXmlUcm/idHtmlUcm（**UCM 制品键=真键**，整期 PDF/XML/HTML 取件坐标）+tomo；**id/fechaPublicacion 上游每期都 null BY DESIGN 照录不造**；整期内容（按申请人/商标逐条）在 UCM 制品=第二面非本面（kr_law 二面裁定） | B（2026-11-12 活探 tmp/probe-sdk-0357/——活期 2026-11-04 tomo1 三制品键非空） |
| 通道 | ✅ **空体通道墙**：周末与数字化前（1995-01-04）双负例均 200+0 字节体——op 带 accept:'text' 使 "" 过 transport 体卫兵→published=false 结构化（kr_law/nl_rechtspraak accept 族）；非空体 json.loads 失败=upstream_unavailable 带重探提示（漂移响亮不静默）；日期上游 DD-MM-YYYY 本地从 ISO 转 | B（双负例活探） |
| 墙 | ✅ tomo 1\|2 闭集（1=marcas 商标/2=专利·实用新型·外观设计）；date YYYY-MM-DD 真历日+未来日拒；无 limit（单期文档非行册）；分类学（capitulosTomo{N} 单键 dict 列表 15/16 章+modalidadesTomo{N} 14/8 码含 F/K/L）缓存 7d 随行 | B |

命令面：

```bash
agentdata company es_oepm_bopi --tomo 1 --date 2026-11-04
agentdata company es_oepm_bopi --tomo 2 --date 2026-11-04
```

### 4.39 TR KAP 公共披露平台双面（2026-11-12，agentdata 0.3.57）——TR 公司主档第三/四面（tr_spk_listed/tr_bddk_institutions 后；披露事件流+成员主体册成对）

#### `tr_kap_members` — 平台成员主体册分段面（辖域 TR；www.kap.org.tr GET /tr/api/company/items/{type}/{state}；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ KAP 平台注册发行人册——IGS/A 756 行×27 键；**taxNo+tradeRegNo+tradeRegOffice=TR 公司三联硬键**+mkkMemberOid（MKK 托管键）+stockCode（BIST 代码，非上市 null 照录）+kapMemberTitle+paidCapital+faaliyetDurumu+cityName | B（2026-11-12 活探 tmp/probe-sdk-0357/） |
| 通道 | ✅ **门开四路实测**（cookie+referer+UA/仅 cookie/仅 referer/全裸）——调研期三件套不再强制；裸客户端照发（kr_law 门漂移先例：门再合上=响亮 403 绝非静默）；**egress 注**：本机 env 代理出口对 www.kap.org.tr TLS-reset——直连可用 | B（四路矩阵活探） |
| 墙 | ✅ type 五码闭集（IGS/YK/PYS/BBDK/IGMS）+state 三码闭集（A/P/W）；**W 态占位行过滤律**——上游答且仅答一行假记录（taxNo "111111111111"/tradeRegNo 'A'/title null，FAKIF 形）：从 rows 剔除、census.placeholder_rows 计数、绝不冒充发行人；limit 1-100 本地切片；**sgbfOrtaklikYapisi=结构旗标 verbatim——SGBF 成员实体面依裁定不立（基金管理人 PII 红线）** | B（W 态活探） |

#### `tr_kap_disclosures` — 披露事件流日期窗面（辖域 TR；www.kap.org.tr POST /tr/api/disclosure/members/byCriteria {fromDate,toDate}；TTL 1h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ KAP 披露事件流——publishDate（**TR 格式 "12.11.2026 12:41:43" verbatim**）/kapTitle/disclosureClass/Type/Category/subject/summary/relatedStocks（BIST 联结）/attachmentCount；语料 2009-06 起；链：kapTitle+taxNo→tr_kap_members、stockCodes→BIST 行情轴 | B（10 日窗 2,000+2 日窗 823 活探） |
| 墙 | ✅ **2,000 行响应帽**——10 日窗实测恰好 2,000 最新优先、**无 total 回声绝不伪造**：total_matched=上游行数、≥2,000→likely_truncated=true+reason 带窄窗指引；**窗口本地墙 31 天**；from 必填真历日、to<from 拒、to 未来拒；limit 1-100 本地切片 | B（帽件 exact 计数离线钉 test_flat_0357） |

命令面：

```bash
agentdata company tr_kap_members --type IGS --state A
agentdata company tr_kap_disclosures --from 2026-11-01 --to 2026-11-10 --limit 5
```

### 4.40 US FDIC BankFind Suite 四兄弟面（2026-11-13，agentdata 0.3.58）——存量 provider 同栈扩面先例（fdic-bankfind 一 provider 五面；institutions 后 failures/financials/history/locations 四端全收）

#### `fdic_failures` / `fdic_financials` / `fdic_history` / `fdic_locations` — 倒闭史/季度财务/结构变更史/分行网点四册（辖域 US；api.fdic.gov /banks/*；TTL 7d/24h/7d/7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 四端同栈四册——failures 1934→今日纪念册（4,117 行，**1960 前 CERT null 原样**——编号制晚于它们，FUND 是当时的键）；financials 季报（CERT:628=170 季回溯 1984，161 列默认白名单留七）；history 结构事件日志（Σ585,634 行，CHANGECODE_DESC 人读句）；locations 分行册（CERT:628=5,414 网点，MAINOFF=1 标总行） | B（2026-11-13 活探 tmp/probe-sdk-0358/——四端 census 各一发） |
| 通道 | ✅ **api.fdic.gov 新家直打**（banks.data.fdic.gov 301 后新域，亲测无跳）；四端同 institutions 契约：filters/fields/sort_by/sort_order/limit≤10000/offset 行基；totals.count 官方回显配额 | B |
| 墙 | ✅ **filters 必填**（整库枚举属 corpus 线——institutions 律）；limit 1-10000（上游 validate:too_big 400 实测）；**非法字段名上游静默丢列不报错**——per-face 白名单即护栏（failures 六列/financials 七列/history 八列/locations 七列）；**failures 索引州列是 PSTALP 非 STALP——`STALP:TX`/`CITY:Dallas`/`NAME:"…"` 文本滤在该索引静默零行**（PSTALP:TX=911 行、FAILYR:2009=148 行实测 2026-11-13；locations 的 STALP 正常——MI 2,035 行），help/docstring 已钉 | B（本批 verify 前复探钉） |
| 行整形 | ✅ FAILDATE M/D/YYYY→ISO **原地**（**单位数月合法**——'5/28/1934'，MDY_RE `\d{1,2}` 家族）；REPDTE 'YYYYMMDD'→ISO；**ENDDATE '9999-12-31T00:00:00' 仍开放哨兵→null**（institutions ENDEFYMD 9999 家族）；ASSET/DEP/EQ/NETINC **$ 千套自规原样过永不缩放**（reason 明示）；locations 无日期列 verbatim | B（date 家族离线钉 test_flat_0358） |

命令面：

```bash
agentdata company fdic_failures --filters 'PSTALP:TX' --limit 5
agentdata company fdic_financials --filters 'CERT:628' --sort-by REPDTE --sort-order desc
agentdata company fdic_history --filters 'CERT:628' --limit 10
agentdata company fdic_locations --filters 'CERT:628' --limit 5
```

### 4.41 FR INPI 会计比率双面（2026-11-13，agentdata 0.3.58）——FR 公司主档财务轴（fr_recherche/fr_regafi 后；RN 账目之上唯一免 key 财务面：本体 data.inpi.fr 账号门+CF WAF，经济部 ODS 镜像同数据集全开）

#### `fr_inpi_ratios` — 单公司会计比率逐财年面（辖域 FR；data.economie.gouv.fr ODS Explore v2.1 ratios_inpi_bce/records；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ INPI 依据 RN 账目发布的会计比率逐财年行——CA/毛利/EBE/EBIT/净利水平+负债率/流动比/财务自主/客户·供应商赊账天数/库存周转天数比率（23 字段 verbatim）；type_bilan C=完整/S=简化；total_count 官方回显 | B（2026-11-13 活探 tmp/probe-sdk-0358/——siren 844516393→5 财年行） |
| 通道 | ✅ ODS where 语法墙——**siren 必须双引号**（`where=siren="844516393"`，裸数字=上游语法错实测）：引号 provider 内自拼、用户值含 `"` 本地拒（注入形输入不到线）；fr_regafi 同栈（ODS Explore v2.1） | B（quoted-vs-bare A/B 活探） |
| 墙 | ✅ face 层 siren 或 ≥1 滤必填（~6.8M 行整库枚举属 corpus 线）；siren 恰 9 位（SIRET 根/前缀键拒）；confidentiality ∈ {Public, Partiellement confidentiel, RAPCAC, Publication simplifiee} 封闭四档墙（group_by 实测 5,141,324/1,612,087/57,045/2,689）；limit 1-100（ODS 天花板）；金额 **€ 千 INPI 自规原样过** | B（四档 group_by 活探） |

#### `fr_inpi_ratios_sectors` — 行业基准五分位面（辖域 FR；同栈 ratios_inpi_bce_sectors/records；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ NAF rev.2 类×营收带×财年三维基准面板——每比率 q10/q25/q50/q75/q90 五分位（part_ca_marge_brute_q50 家族）+cohorte，94 字段；**配对即产品**：单公司 fr_inpi_ratios 行的对标基准 | B（2026-11-13 活探——1102×'<2M'×2019 五分位全数） |
| 墙 | ✅ face 层 classe_naf 或 ≥1 滤必填（22,159 行×94 列全面板请滤后取）；exercice 4 位数字墙；classe_ca 营收带 **'<2M' 上游拼写原文**；limit 1-100；`"` 拒 | B |

命令面：

```bash
agentdata company fr_inpi_ratios --siren 844516393 --limit 5
agentdata company fr_inpi_ratios_sectors --classe-naf 1102 --exercice 2019
```

### 4.42 EU EIOPA 养老金注册库 IORP 双轨活查面（2026-11-13，agentdata 0.3.59）——EU 公司主档养老轴（raw 侧 eu-eiopa-iorps-pensions 批 465 的活查孪生——eu_fts/eutl 双轨先例；legal 域 eu_cijeu 同批立 EU legal 面）

#### `eu_eiopa_iorps` — IORP 养老金计划册检索面（辖域 EU；registers.eiopa.europa.eu/publicdataexchange-api-prod/api/iorps POST 独通道；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ EIOPA 公共数据交换 IORP（保险公司职业养老金计划）全册——totalItems 6,099 与 raw 批 465 同宇宙；18 键 camelCase→snake 本地映射（ncaName→nca、legalNameOfManagingEntity→managing_entity 族）；**managing_entity=保险公司 join 键**（携 LEI 行落 LEI：PENSIONS CAIXA 168 LEI 959800HDUYVJXRT4NN58 实锚） | B（2026-11-13 活探 tmp/probe-sdk-0359/） |
| 通道 | ✅ **POST 独通道**（GET=404 实测）；体 {"page"（**1 基**，0→上游 400 实测）, "pageSize"（≤100）, "sortField":"id" **钉死本地**, "sortOrder":"asc", "filters":{}}——**sortField 无效值上游静默钳 totalItems=0**（陷阱不冒头，钉死 'id' 即通道契约）；populatedColumns[18] 随行 | B（page 0 400 + sortField 钳零双活探） |
| 墙 | ✅ page 1 基墙（0 拒在电前）；pageSize 1-100；registrationStart 'DD/MM/YYYY' **verbatim 绝不重解析**（欧陆日形照录） | B |

命令面：

```bash
agentdata company eu_eiopa_iorps --limit 5
```

### 4.43 BR BNDES 融资操作台账面（2026-11-13，agentdata 0.3.60）——company 域 BR 第二机关源（br_bacen 央行册族后的国家开发银行轴；Solr 网关免 key——客户名索引+代理行 CNPJ 双键）

#### `br_bndes_financiamento` — BNDES 融资操作检索面（辖域 BR；gateway.apis.bndes.gov.br /operacoes/web/select Solr；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ BNDES（国家经济社会发展银行）融资操作台账 Solr 检索——q=PETROBRAS numFound=82 实锚；68 字段文档→30 列扁平行：cliente（受益企业）/documentoCliente（**客户端 CNPJ 索引遮罩 'XXXXXXXXX00146' 仅末五位**）/agenteFinanceiro+**cnpjAgenteFinanceiro（融资代理行 CNPJ 不遮罩——00000000000191=Banco do Brasil 实锚）**/naturezaCliente（PRIVADA / PÚBLICA DIRETA / PÚBLICA INDIRETA 国私维度）/uf/municipio/anoPosicao/dataContratacao/valorContratacao/valorDesembolsado/taxaJuros/prazoAmortizacao/prazoCarencia/instrumentoBndes/produtoBndes/setorApoiado/cnae/porteCliente/liquidada/numeroContrato/subcreditos | B（2026-11-13 活探 tmp/probe-e2/br_bndes_A-C.json） |
| 通道 | ✅ GET /operacoes/web/select?q={q}&defType=edismax&qf=cliente_t_p&tdoc=tipoDocumento:cnpj&omitHeader=false&rows=&start=&wt=json——q=客户名骑 cliente_t_p（客户名索引）；fq 服务端滤（uf/naturezaCliente/anoPosicao/municipio_sfm 多值带引号形 `uf:("SP")`、`naturezaCliente:("PÚBLICA INDIRETA")`——重音由 transport 百分编码、上游正确解码）；facet 走**经典形** facet=true&facet.field=…（facet_counts 扁平化对组随行） | B |
| 墙 | ✅ 四墙：①**Tomcat 拒请求目标非法字符**——裸 json.facet JSON 体=400 'Invalid character found in the request target'、fq 裸括号/引号同拒（值百分编码即过）；②**客户端 CNPJ 索引遮罩**——documentoCliente 原文查询 0 命中，公司册 join 键=客户名+uf/municipio 对（代理行 CNPJ 可用）；③**通配 `*:*` 枚举 403 拒**——必须点名客户（name 必填本地墙）；④rows 1-500 / start≥0 本地墙 | B（四墙 A/B/C 活探） |

命令面：

```bash
agentdata company br_bndes_financiamento --name PETROBRAS --rows 5
agentdata company br_bndes_financiamento --name PETROBRAS --uf BA --natureza PRIVADA --rows 5
```

### 4.44 SEC XBRL 结构化财报簇四面（2026-11-17，agentdata 0.3.66）——**2026-10-19 暂缓翻案重启批（批 E8）**：§1 补充一「结构化指标点查维持暂缓」三前提全部塌方——①E: 盘失窃本地 XBRL 快照灭失（新鲜度前提死）；②MCP hub.py PATH_ALLOWLIST 查无财报路径（本地查询面前提死）；③用户裁定「没有的话怎么增加到 SDK，就是用 keyless 的，和之前的 API 一样」。data.sec.gov XBRL API 立第五 provider（edgar_xbrl；data.sec.gov 与 www.sec.gov 各持主机桶、edgar_cik 5+edgar_xbrl 5=10 req/s **flush 到线**——rate-limits §7 异常册第三成员）。探针 tmp/probe-e8/（2026-11-17）。

#### `us_sec_companyconcept` — SEC 单概念时序点查（辖域 US；data.sec.gov /api/xbrl/companyconcept/CIK{cik10}/{taxonomy}/{tag}.json；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 一发行人×一概念×全历史时序点查——Apple RevenueFromContractWithCustomerExcludingAssessedTax 120 facts 18KB（vs 全 dump 4MB 的点查价值）；行 verbatim start/end/val/accn/fy/fp/form/filed/frame+concept 元卡 label/description/unit | B（2026-11-17 活探） |
| **fy/fp 律** | ✅ fact 的 fy/fp 戳的是**申报件财年非 fact 期间财年**——Apple FY2026 10-K 携 FY2025 对比期 val=416,161,000,000 戳 fy=2026/fp=FY；期间只读 start/end；staging-v21-review-sec 规则 3 同律入 SDK | A（探针逐行钉） |
| 墙 | ✅ 404=该发行人从未报此概念=**合法答案 upstream_not_found**（非上游故障）；概念名 **verbatim** 绝不臆造绝不 CamelCase 猜（漂移律见 companyfacts）；taxonomy 未知域→usage_error 带册内清单 | A |

命令面：

```bash
agentdata company us_sec_companyconcept --cik 320193 --concept RevenueFromContractWithCustomerExcludingAssessedTax
agentdata company us_sec_companyconcept --cik 320193 --concept Revenues --form 10-K
```

#### `us_sec_companyfacts` — SEC 发行人 XBRL 全 dump·inventory×concept 双模（辖域 US；data.sec.gov /api/xbrl/companyfacts/CIK{cik10}.json；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 一发行人全部 taxonomy×概念×fact 三层嵌套一发——Apple 3.86MB：dei 2 + us-gaap 512 + ffd 6 概念（2026-11-17 活数）；无 `--concept` = **inventory 形**（taxonomy→概念名清单=**漂移发现面**，每域示例 ≤4）；有 `--concept` = 跨 taxonomy 全系列（`--form` 可滤） | B（活探） |
| **概念漂移律** | ✅ 概念名随年漂移——Revenues 2018 后死→RevenueFromContractWithCustomerExcludingAssessedTax；Apple 无 EarningsPerShareDiluted；**缺席概念=usage_error 带 taxonomy 清单+漂移示例**（缺席=合法答案非上游错误） | A（探针正反钉） |
| 墙 | ✅ cik 必给；taxonomy 默认 us-gaap（dei/ffd/srt 合法）；inventory XOR concept 双模互斥由参数分叉天然保证 | A |

命令面：

```bash
agentdata company us_sec_companyfacts --cik 320193
agentdata company us_sec_companyfacts --cik 320193 --concept Revenues
```

#### `us_sec_frames` — SEC 全市场概念横截面·一发全市场（辖域 US；data.sec.gov /api/xbrl/frames/{taxonomy}/{tag}/{unit}/{frame}.json；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 概念×unit×frame 一发全市场横截面——NetIncomeLoss CY2024=**6,084 实体**（2026-11-17 活数）；行 verbatim accn/cik/entityName/loc/start/end/val | B（活探） |
| **frame 律** | ✅ frame 三形闭集 **CY\<year\> / CY\<year\>Q\<n\> / CY\<year\>Q\<n\>I**（年度/季历/季初值）——本地 regex 墙前置（不花配额），404=该 frame 无人报=合法答案 | A（六坏形活探全拒） |

命令面：

```bash
agentdata company us_sec_frames --concept NetIncomeLoss --frame CY2024
agentdata company us_sec_frames --concept NetIncomeLoss --frame CY2024Q4I --unit USD
```

#### `us_sec_tickers` — SEC ticker↔CIK 目录·三选一反查（辖域 US；**www.sec.gov**/files/company_tickers.json 直通；TTL 86400s）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ SEC 自家 ticker↔CIK 目录 **10,404 行↔7,997 CIK**（2026-11-17 活数）——**share class 共 CIK**（BRK-A/BRK-B 同 1067983）；行键 cik_str→cik 改名其余原样（明文档律） | A（活探） |
| **绝对路径 op** | ✅ 一 provider 两主机先例——data.sec.gov 主 baseUrl、www.sec.gov/files 直通 op 不拼 baseUrl、各持主机桶（build_url 绝对路径透传） | A（线级钉） |
| 墙 | ✅ 三选一必给恰一：`--ticker` 精确（大小写不敏感）/`--name`（title 子串）/`--cik`（反查）；裸枚举本地拒——bulk 归 corpus 线 | A |

命令面：

```bash
agentdata company us_sec_tickers --ticker AAPL
agentdata company us_sec_tickers --cik 1067983
```

### 4.45 发达经济体交易所五面（2026-11-18，agentdata 0.3.68）——**批 E10**：用户裁定「把发达经济体的企业和上市公司数据 API 补充好」——CH/EU/IT/JP 四辖交易所参考/行情轴五面（251→256 面·169→173 provider·company 74→79；**IT 公司域首面**；零新辖区，35 辖区律保持）。**双同日翻案缓议**：at_wiener_borse TLS 证书服 *.factsetdigitalsolutions.com（p1b/p1c）、ca_tmx tsx.com 午前绿午后翻 AWS WAF JS 挑战（p2 探针 45+107+11+71 行全绿 → p2c/p2d/p2e 全 UA 矩阵 202 challenge 含午前正工作 UA·6 分钟冷却后仍拒——urllib 无法执行挑战 JS）——引擎写毕当日撤线，重探后回补。探针 tmp/probe-e10/（2026-11-18）。

#### `ch_six_fqs_search` — 瑞士 SIX 上市宇宙参考查询（辖域 CH；www.six-group.com /fqs/ref.json 命令式 API；TTL 15min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 命令式 select/where/orderby/page/pagesize 原名直通——{totalRows, colNames[], rowData[][]} 拉链成行；段基数 EQ 813/BO 3,010/FU 3,207/IN 2,548（2026-11-18 活数）；EQ 首行 ams-OSRAM AG（AT0000A3EPA4） | B（活探） |
| **列名 oracle** | ✅ 已知非法列（IssuerName/Symbol/ICB/MarketCapitalization 等 11 名）**本地 usage_error 不触网**——上游 400 "Invalid name 'X' in select parameter"（p3b 实测）；默认列=参考预设、**价格列 ClosingPriceCHF/NumberInIssue opt-in**（SIX 收盘价商用警告绝不入预设） | A（正反探针钉） |
| 墙 | ✅ segment 闭集 EQ/BO/FU/EP/DE/IN/OT；pagesize 1-500 礼貌帽；EQ 段 SBISector/SBISectorDesc 多空串 **verbatim 直通不造码**（板块码债券段才填）；FirstTradingDate 无分隔 int 20240930 原样 | A |

命令面：

```bash
agentdata company ch_six_fqs_search --segment EQ --pagesize 10
agentdata company ch_six_fqs_search --segment BO --columns ISIN,IssuerNameFull,SBISector --pagesize 5
```

#### `eu_euronext_instrument_search` — Euronext 七市场工具解析（辖域 EU；live.euronext.com /en/instrumentSearch/searchJSON；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ q=ISIN/名/助记符三态上游自解析；行 {isin,mic,name,symbol,link}——symbol 从 label 内 `<span class='symbol'>` 解析=场内 ticker（AI/2AI/4AI 同股不同场不同码） | B（活探 Air Liquide 6 行） |
| **ISIN+MIC 律** | ✅ Air Liquide FR0000120073 → XPAR+MTAH+ETLX+DPAR×2——一 ISIN 多场上市是常态，**join 键=ISIN+MIC 对**（裸 ISIN 跨场歧义）；DPAR 行含 stock-options=解析器覆盖结构产品 | A（探针钉） |
| 墙/哨兵 | ✅ 零命中上游回单条 "No results found" 哨兵行 SDK 丢弃（0 行=真 0 命中）；尾随 null 聚合行（link 指全量检索页）verbatim 直通非数据行；无分页一查全回 | A |

命令面：

```bash
agentdata company eu_euronext_instrument_search --q "Air Liquide"
agentdata company eu_euronext_instrument_search --q FR0000120073
```

#### `it_borsa_quote` — 意大利交易所个股行情卡（辖域 IT；www.borsaitaliana.it dati-completi HTML 卡；TTL 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ ISIN 直查 27 对 label/value meta verbatim + 数字化卡（name←h1 scheda 锚/ticker/Super Sector/Mercato-Segmento/cap €/last）；ENI 实锚 cap €77,546,623,783·last 25.61 | B（活探） |
| **slug 装饰 + lang 形状律** | ✅ 路径段任意拼写照答 200 同卡（ENI 用 euronext-growth-milan 段实测）——唯一权威键=isin；**lang 引擎钉死 it**——lang=en 回不同尺寸泛化页（页面形状开关非本地化开关） | A（探针钉） |
| **静默泛页 + 桥接律（翻案）** | ✅ 错 ISIN/错 MIC 回 200 泛化页（118,371B 形状）→ found=false 诚实处理；**配对正则标签必须 `[^<]*` 单文本节点**——页面首 strong=面包屑 "Sei in: …"，懒 `.*?` 跨 300+ 字节桥接熔成超帽巨标签→Codice Isin 丢键→卡片在手 found=false（p6p 法证；此前的 content-negotiation 头理论经传输恒定头矩阵**证伪**——裸传输头足量） | A（六轮探针 p6k-p6p） |

命令面：

```bash
agentdata company it_borsa_quote --isin IT0003132476
agentdata company it_borsa_quote --isin IT0003132476 --mic MTAH
```

#### `jp_jpx_stock_detail` — JPX 个股 57 字段全卡（辖域 JP；quote.jpx.co.jp qjsonp F=ctl/stock_detail；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 57 字段 verbatim（ISIN/MKCP 市值 ¥/SHRK 发行股/LOSH 单位/A_HISTDAYL 内嵌日 OHLCV 文本块/INDEX_INFOMATION 連結·単体×Final·Interim EPS 年表/52 周高低带日期）；丰田 7203 实锚 MKCP ¥49,827,287,188,440·SHRK 14,594,987,460 | B（活探） |
| **dict 键律** | ✅ section1.data 是 **dict 键 "{code}/T"** 非数组——引擎取首值；未知代码=上游空 dict→detail=None 诚实零（非错误） | A（探针钉） |
| 墙 | ✅ qcode 本地闸 strip("/").isdigit()（7203/T 剥 /T）；数字串 verbatim 不解析（详情面逐字契约）；Referer 门同 list 面 | A |

命令面：

```bash
agentdata company jp_jpx_stock_detail --qcode 7203
agentdata company jp_jpx_stock_detail --qcode 6758
```

#### `jp_jpx_stock_list` — JPX 上市股票目录分页（辖域 JP；quote.jpx.co.jp qjsonp F=ctl/stock_list；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 全段 hitcount 4,490/pagecount 45（maxdisp=100，2026-11-18 活数）；映射 TTCODE2→code（130A 字母尾码 verbatim）/FLLN+FLLNE 日英双名/LISSE 板/JSEC 33 业种/DPP+DV 价量/ROE·PER·PBR | B（活探） |
| **maxdisp 地板律** | ✅ 上游地板 25——传 10 实回 25 行且 pagecount 按地板算 180（实测定谳）；引擎钳上限 100 不钳下限、页算术交上游 | A（探针钉） |
| **Referer 门** | ✅ 裸请求 503 リファラー——引擎 extra_headers 常驻 Referer …/jpxhp/en/index.aspx?f=e_stock_list（双面同律；HTML 列表页是占位壳，qjsonp 网关是唯一数据路） | A（正反探针钉） |

命令面：

```bash
agentdata company jp_jpx_stock_list --section 1 --maxdisp 100
agentdata company jp_jpx_stock_list --section 3 --page 2
```

### 4.46 SEC 申报件正文抓取面（2026-11-18，agentdata 0.3.69）——**批 E11**：用户问「这个美股上市公司数据 8-K/EX-99 正文 ⚠️ 只有索引没有正文，这个我们 API 没有正文吗？」——两层核实：SDK 面 submissions=目录/fts=命中元数据（EFTS 无摘要）/xbrl=事实，正文本体只有 doc_url 链接；raw 语料线 8-K 400,593/10-Q 107,151/6-K 153,327 全部 index-only。E11 补 SDK 正文层（256→257 面·173→174 provider·company 79→80；US 纯深入零新辖区，35 辖区律保持）；raw 线 6-K/8-K 语料收割另列后续规划。探针 tmp/probe-e11/（2026-11-18，p1-fetch+p2-shapes 两轮）。

#### `us_sec_filing_document` — 申报件正文抓取（辖域 US；www.sec.gov/Archives 第五 provider edgar_arch；TTL 7d=申报件冻结）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 双形态：`--url`（fts 回传 doc_url 形——**SSRF 前缀墙** regex 只放 sec.gov/Archives/edgar/data/）XOR `--cik`+`--accession`（同给必互证）；`--list` 同面双模=目录表 | A（正反探针钉） |
| **SGML 信封两形律** | ✅ 旧件（RadNet 8-K 2020）SGML 包裹 `<DOCUMENT>\n<TYPE>EX-99.1\n<SEQUENCE>2\n<FILENAME>…\n<DESCRIPTION>…\n<TEXT>`（字段值读到行尾）…`</TEXT>\n</DOCUMENT>`——内体=首个 `<TEXT>` 到**最后一个** `</TEXT>`（贪心：内嵌字面 `</TEXT>` 仍真闭在后）；新件（Apple FY2026 10-K）裸 iXBRL `<?xml` 直通 envelope=False。检测=体首 `<DOCUMENT>` | A（p10/p13 两形实测 77,860B/1,650,118B） |
| **index.json 纯目录律** | ✅ 每个 era 都是纯目录——type 列是**图标名**（text.gif/compressed.gif）非文档类型；连 2026 件也无 isPrimaryDocument（108 行 Apple 目录实测）。主文档权威源=submissions recent 窗 primaryDocument（**自动主文档**：无 --filename 时 index→submissions→doc 三发；超窗老 accession 落 index 单候选律或 usage_error 列候选） | A（p2/p6/p9 钉） |
| **脚手架/假 accession 律** | ✅ 每目录带脚手架行（{adsh}-index-headers.html/-index.html/.txt）+幽灵 filename1.htm 占位；**scaffold-only 目录=假 accession**——上游 200 幽灵清单绝不洗白成合法空目录→upstream_not_found（p11 实测）；真文档误 accession 走 404 诚实路 | A |
| 墙/传输 | ✅ cik 路径段强制（accession-only 路径 403——永远两段路径）；accept='bytes' ext-9 latin-1 往返无损、sha256 over 原始字节；解码链声明charset→utf-8→cp1252→utf-8 replace；--text stdlib HTMLParser 零依赖（script/style 跳过、块标签换行、charref 解码） | A |

命令面：

```bash
agentdata company us_sec_filing_document --cik 790526 --accession 0001683168-20-000837 --filename radnet_8k-ex9901.htm --text
agentdata company us_sec_filing_document --url "https://www.sec.gov/Archives/edgar/data/790526/000168316820000837/radnet_8k-ex9901.htm"
agentdata company us_sec_filing_document --cik 790526 --accession 0001683168-20-000837 --list
```

### 4.47 发达经济体交易所宇宙+HKEX 深挖五面（2026-11-18，agentdata 0.3.70）——**批 E12**：用户裁定「hkex 你要做就做深，应该网页有公告解析这些」——AT/AU 两辖交易所上市宇宙补位 + HKEX 宇宙/公告检索/公告正文三面深挖（257→262 面·174→177 provider·company 80→85；provider +3：at_wiener/au_asx/hk_hkex；**au_asx=AU 公司域首面**；AT/AU 纯深入，**HK 为 SDK 第 36 辖区**——用户「hkex 做深」裁定钦点开新辖（AT/AU 在册、HK 此前 SDK 无面，实测订正））。批内两案：E10 上午撤线的 at_wiener 同日下午 DigiCert 正链复绿——翻案缓议律「同日翻案先复测」正用即复活；hk_hkex 一 provider 两主机（www.hkex.com.hk 宇宙+www1.hkexnews.hk 公告，各持独立礼貌桶——edgar_xbrl 先例）。探针 tmp/probe-e12/（2026-11-18，probe+engine-correction 两轮——五面 live 全绿：wiener 58 行/ASX 2,060 行/HKEX 17,336 行/search 三模 5+2,831+20/document 748,377B sha256 cc70d57e4a36…）。

#### `at_wiener_borse_listed` — 维也纳交易所上市股票宇宙（辖域 AT；www.wienerborse.at /aktien-{prime,standard}-market/；TTL 1h=盘中行情表）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **TLS 翻案复活** | ✅ E10 上午撤线因 *.factsetdigitalsolutions.com 证书错配——**上游自己的**；同日下午重探 DigiCert 正链 CN=www.wienerborse.at 全 200，即复活（同日翻案先复测律正用） | A（同日两轮探针钉） |
| 册性质 | ✅ 两段服务端渲染表（prime 47 发行人+standard 段，全段 live 58 行）；ISIN 骑公司页 slug（…/agrana-beteiligungs-ag-AT000AGRANA3/）——唯一 per-row 结构化 id；服务端排序旋钮存在但引擎恒走默认序 | B（2026-11-18 live census） |
| **ISIN 尾斜杠律** | ✅ slug 尾带斜杠——尾锚正则必须 `(AT[A-Z0-9]{10})/?$`（无 `/?` 零行静默） | A（live 零行→修正→全绿钉） |
| **span-stack 律** | ✅ 一格叠多值按元素边界拆（span/a/b/small/div/p/**br**）：Diff.%与绝对值共格（双 div）、日期时间共格（`<br>`）、买卖价量共格——裸剥标签粘成 "18.11.202612:03:29" | A（live 解析对账钉） |
| **德数律** | ✅ 逗号小数（"11,7500"）/句点千分位（"3.265"）/Mio.×1e6·Mrd.×1e9（"734,2 Mio."→734200000.0）——解析值进 *_num，原串同行 verbatim | A（live 锚） |
| 墙 | ✅ segment all\|prime\|standard 闭集；`--code` 无 ticker 列故为 ISIN 尾/名头礼貌别名（文档声明非上游参数）；零行 upstream_changed 表形漂移墙 | A |

命令面：

```bash
agentdata company at_wiener_borse_listed --segment prime --isin AT000AGRANA3
agentdata company at_wiener_borse_listed --segment all --name agrana
```

#### `au_asx_listed` — ASX 上市公司目录 CSV（辖域 AU；www.asx.com.au /asx/research/ASXListedCompanies.csv；TTL 1d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ **三段式 CSV**——行0 横幅 as-at 锚（"ASX listed companies as at …"）/行1 空行/行2 表头/行3+ 数据；live 2,060 行（BHP 锚） | B（2026-11-18 live census） |
| GICS 列 | ✅ 27 组闭集且 **Not Applic/Class Pend 是合法值非脏数据**（不洗——外国/暂分类发行人的诚实态） | B（live census） |
| 选择器 | ✅ --code ticker 精确（大小写不敏感）/--name 子串/--gics GICS 组子串（含 "Not Applic" 合法值）/--limit 切片；**AU 公司域首面**（AU 纯深入） | A |

命令面：

```bash
agentdata company au_asx_listed --code BHP
agentdata company au_asx_listed --gics "Not Applic" --limit 5
```

#### `hk_hkex_securities` — HKEX 证券宇宙册（辖域 HK；www.hkex.com.hk ListOfSecurities.xlsx；TTL 1d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ xlsx=zip+xml 纯 stdlib 解析（真值骑 per-cell `<x:v>` t="str"）；**三表头行**——行1 标题/行2 "Updated as at 18/11/2026"（as-at 锚）/行3 十八列表头/行4+ 数据（17,336 行=股 2,812+轮证 6,908+CBBC 5,830+债 1,322+ETP 453+REIT 11；**非纯股宇宙**故面名 securities 非 listed） | B（2026-11-18 live census） |
| **维度谎律** | ✅ `<x:dimension ref="A1:R8">` 低报现实——行是真话，永不按 dimension 裁 | A（live 解析钉） |
| **P 列表头律** | ✅ 行3 P 列表头是**多行 Spread Table 图例**（"Spread Table
1 = Part A
3 = Part B
5 = Part D
4 & 6 = Part E"）——探针散字"4"读数是**探针伪影**，首跑即被表头墙截获修正（墙设计的胜利，如实披露非粉饰）；数据行携带部件码 1/3/5/4/6 | A（live 表头墙实测） |
| R 列 | ✅ 配对人民币柜台码（如 82805）——双柜台存在处才有 | B（live 行形） |
| 表头墙 | ✅ 18 列逐字校验（`&`→`&amp;` 转义形），漂移即 upstream_changed 带实表头报错 | A |
| code 匹配 | ✅ 数字归一比较——前导零两侧皆可省（"700" 命中 "00700"，"1" 命中 "00001"） | A（测试钉） |

命令面：

```bash
agentdata company hk_hkex_securities --category Equity --code 700
agentdata company hk_hkex_securities --category "Derivative Warrants" --limit 5
```

#### `hk_hkexnews_search` — HKEXnews 披露易公告检索（辖域 HK；www1.hkexnews.hk titleSearchServlet.do + prefix.do + eds 词典；TTL 1h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **双重编码律** | ✅ titleSearchServlet.do 回 `{"result": "<escaped array>"}`——两次 json.loads；TOTAL_COUNT 骑每行（2026-11-18 全市场单日 11,189 件） | A（live 钉） |
| **三互斥模式** | ✅ `--stock`（码或名——prefix.do JSONP `cb({stockInfo:[{stockId,code,name}]})` 剥包不绕解析，resolve→searchType=1；00700→stockId 7609 live 锚）XOR `--title`（关键词 searchType=0，live 窗 2,831 件）XOR `--codebook`（六本 /ncms/script/eds/ 词典 verbatim——tierone_e/tiertwo_e/tiertwogrp_e/doc_e/activestock_sehk_e 17,652/inactivestock_sehk_e 894）；sum-1 互斥墙 | A（live 三模钉） |
| **codebook 长度勿钉死** | ✅ tierone_e 探针快照 15 条、live 20 条——**词典自家长**，引擎/CLI 永不硬编码长度 | A（live 钉） |
| **两纪律** | ✅ HeadlineCategoryStart 2007-06-25（t1/t2/t2g 码）vs DocumentTypeStart 1999-03-31（document_type 前纪码，doc_e 17 型）——公告检索回溯 1999-04-01 | B（config.js 锚） |
| market/分页 | ✅ market 闭集 SEHK\|GEM（同窗 GEM 691 件）；first= 偏移，rowRange 实测尊重至 1000；DATE_TIME 港式 DD/MM/YYYY HH:MM verbatim；每行拼 full_url 供 document 面 | B（live 分页测） |

命令面：

```bash
agentdata company hk_hkexnews_search --stock 00700 --row-range 20
agentdata company hk_hkexnews_search --title "monthly return" --from-date 2026-11-01
agentdata company hk_hkexnews_search --codebook tierone_e
```

#### `hk_hkexnews_document` — HKEXnews 公告 PDF 正文抓取（辖域 HK；www1.hkexnews.hk /listedco/{link}；TTL 7d=发布即冻结）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ FILE_LINK 路径 PDF 200 keyless——E11 正文抓取模式复用（sha256+size_bytes+content_latin1 无损往返，`content_latin1.encode("latin-1")`==原始字节）；live 锚 748,377B sha256 cc70d57e4a36… 与 curl 字节等 | A（live 对账钉） |
| **path_safe 律（本批头牌律）** | ✅ `{link}` 替换值携斜杠的 op 必须声明 `"path_safe": "/"`——否则 build_url 的 quote 把 `/listedco/…` 变 `%2Flistedco…` 粘进主机（www1.hkexnews.hk%2Flistedco…），urllib 对垃圾主机名 CONNECT、代理答 400（"Tunnel connection failed: 400 Bad Request" 形——**主机形 URL 错非代理错**，curl 同 URL 却绿是判别指纹） | A（live 排障钉） |
| **SSRF 双墙** | ✅ --url 形 regex 只放 www1.hkexnews.hk(/listedco/…)；--link 形 /listedco/ 前缀+非空校验；--url XOR --link 互斥墙 | A |
| 无 --text | ✅ PDF 非 HTML——文本抽取留 harvest 线（E11 的 --text 是 HTML 面；此处只有字节层） | A |
| 嗅探 | ✅ %PDF 魔数→file_type="PDF"，非 PDF 诚实 "unknown"（不猜） | A（测试钉） |

命令面：

```bash
agentdata company hk_hkexnews_document --url https://www1.hkexnews.hk/listedco/listconews/sehk/2026/1118/2026111800448.pdf
agentdata company hk_hkexnews_document --link /listedco/listconews/sehk/2026/1118/2026111800448.pdf
```


### 4.48 CSE 交易所对+HKEX 权益披露三面（2026-11-19，agentdata 0.3.71）——**批 E13**：用户裁定「你就继续做API」——CA 加拿大证券交易所交易所族对 + HK 披露易权益披露三面深挖（262→267 面·177→179 provider·company 85→90；provider +2：ca_cse/hk_hkexdi；CA/HK 皆在册**零新辖区，36 辖区律保持**；HK 为「hkex 做深」裁定的第二 provider——di.hkex.com.hk 自立一桶）。两面**裁定不出**：日期轴验证码墙（NSSrchDate 市场级反滥用——主体/人轴是合法 keyless 路线，勿破）；SDW/CCASS searchsdw.aspx 定负（上游条款 §2.3 禁程序访问）。ca_tmx 再探 2026-11-19 仍 AWS WAF 202 挑战，维持挂起。探针 tmp/probe-e13/（2026-11-19，五面 live 全绿——PAU 全卡/739 行宇宙/00700 ns 宽窗 8 行/CS20260916E00005 表 positions 三态+BNY Mellon 链/C5 281→313 同日 live 增长）。

#### `ca_cse_listed` — CSE 上市宇宙册（辖域 CA；thecse.com /en/api/webapi/listed-companies/；TTL 1h=行内盘中字段）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 站型 | ✅ **Next.js 头挂 WordPress**——数据全骑站点自有 /api/* JSON（build manifest /_next/static/<buildId>/_buildManifest.js 枚举发现，非抓页）；**/en 前缀+尾斜杠强制**——裸路径 308 且 slashless 目标 404，钉死绝不骑重定向 | A（live 钉） |
| 上游零查询面 | ✅ 单 JSON 数组 739 行一发全量——选择器全本地（symbol 精确/name 子串/sector·status·security_type 精确皆大小写不敏感/tier int/limit 切片）；status 四值闭集=**负册过滤器**（Active 628/Suspended 85/Halted Pending Fundamental Change 23/Delisted 3；tier 2×731/1×8；Equity 735/Debenture 2/ETF 2；CAD 733/USD 6） | A（census 钉） |
| trading_date 逐行末笔 | ✅ 非截止锚——Urbana 2014 行仍带 2014；行 20 键 snake_case verbatim（outstanding_shares 全行在） | A |
| 非 JSON 数组 | ✅ upstream_unavailable 绝不猜（站 API 搬家即重探） | A（测试钉） |

命令面：

```bash
agentdata company ca_cse_listed --status Active --limit 20
agentdata company ca_cse_listed --sector Mining --tier 2 --limit 10
```

#### `ca_cse_company` — CSE 单发行人市场全卡（辖域 CA；thecse.com /en/api/webapi/company/；TTL 5min=行情字段）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **静默空律** | ✅ 未知符号=**200 零字节体**（application/json 0B）→ found=false 非 raise 绝不造（it_borsa 静默形先例）；accept:"text"+手工 parse 使 0B 体与 JSON null 可判别 | A（live 钉 badsym） |
| 死键 | ✅ `metatdata` [sic] 上游自标废弃（removal_date 2022-07-01）——只读 `metadata`、绝不外发死键；非 dict 体→found=false 不抛 | A |
| 卡面 | ✅ metadata（20 键宇宙谱+description）/quote bid-ask/ticker OHLCV/trades 逐笔含 buy_dealer·sell_dealer 做市商名/depth_by_order·depth_by_price/CSE2 孪生块/consolidated 合并/legal 免责声明文本——verbatim 除死键 | A（PAU live 卡；AGMD=非在册符号静默空 live 负例） |

命令面：

```bash
agentdata company ca_cse_company --symbol PAU
```

#### `hk_hkexdi_corp_list` — 披露易单公司权益册六面（辖域 HK；di.hkex.com.hk NSSrchCorp.aspx 会话 POST→列表 GET；TTL 30min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **会话四件套合缓存** | ✅ {__VIEWSTATE/__EVENTVALIDATION/__VIEWSTATEGENERATOR/cookie} 合缓存 30min——jp_jftc 绑定对律推广（单存页体必发死态）；直入 cache API（call_provider 只缓存响应体、不携 set-cookie 对）；死会话（回声页无链接）no_cache 重举一次再试；POST 本身无缓存（会话态不可复用） | A（live 全链钉） |
| **corpn 骑链接** | ✅ 六链接（as=NSAllSSList/cs=NSConstdSSList/ns=NSNoticeSSList/ad=NSAllDirList/nd=NSNotice3AList/an=NSAllFormList）sa2/sid/cid/sd/ed/corpn 参数 verbatim 解出；**回声页只回股票码（lblSCCriteria）无名字**——corp 名取链接 corpn 参数（&amp; 转义还原），Name of listed corporation 回声正则留兜底 | A（live 钉——corp_name None 排障实录） |
| **caption 骑表头行首格** | ✅ 册面 "Complete list of…→" 与真列粘连同格——表头锚 _HEADER_ANCHORS 五已知列名（Form Serial Number/Name of director/Name of substantial shareholder/Date of notice/Date of change）首个、**绝不 cells[0]**；50 数据行/页（"53" 计数含横幅+表头） | A（live 排障钉——cells[0] 锚法 total 8/行 0 实测） |
| **前导零律** | ✅ 股票码过滤 digits+lstrip("0") 双侧归一——前导零是数字（朴素归一 "00700"≠"700"） | A（排障实录） |
| DION 地板 | ✅ from_date<2017-07-03 本地拒（上游静默钳到面板开张日）；日期 ISO/YYYYMMDD/dd/mm/yyyy 皆收本地转 dd/mm/yyyy；默认窗 today-90d | A |
| 两面不出 | ✅ 日期轴验证码墙（NSSrchDate 市场级反滥用）勿破；SDW searchsdw.aspx 定负（上游条款 §2.3 禁程序访问） | A（条款钉） |

命令面：

```bash
agentdata company hk_hkexdi_corp_list --stock-code 00700 --list an --from-date 2025-01-01
agentdata company hk_hkexdi_corp_list --stock-code 00700 --list ns --from-date 2025-01-01
```

#### `hk_hkexdi_form` — 披露易权益申报表全文（辖域 HK；di.hkex.com.hk NSForm2/NSForm4 纯 GET；TTL 24h=发布即冻结）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 序列墙 | ✅ fn 必参 `^(CS|DA|IR)\d{8}E\d{4,}$` 本地拒绝不触网；前缀路由 op（IR→form4/CS·DA→form2）绝不猜；**纯 GET 无会话**——与 corp_list 会话通道独立 | A（测试钉） |
| **positions 签名先行** | ✅ 三态块表头签名 "Total number of shares" 拆分规则必须先跑——其首 DATA 行读 Long/Short/Lending（通用表头拆分规则拒收该表）；positions={Long position/Short position/Lending Pool: {total_number_of_shares, percentage_figure}} | A（live 排障钉——通用规则拒收 positions=None 实测） |
| controlled 链 | ✅ 表头[0].startswith("Name of controlled corporati")→controlled_corporations=官方股权穿透图（CS20260916E00005 live：The Bank of New York Mellon ← The Bank of New York Mellon Corporation 100.00·Y，四行）；股数带逗号照录 | A |
| 表 verbatim | ✅ tables[{index/header/rows}] 每张带表头拆分（CS 形张数随表走——live 12/13/17 三形：三态块/容量·衍生权益代码图例 2201·16021…/联合·信托·其他·关系附表）；pageDefaultTitle 锚取表题 | A |

命令面：

```bash
agentdata company hk_hkexdi_form --fn IR20261118E00140
```

#### `hk_hkexdi_ir_summaries` — 披露易调查结果日报流（辖域 HK；di.hkex.com.hk NSC5Sum.aspx 无会话 GET；TTL 1h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **横幅独立行** | ✅ 页日期横幅骑表头上方独立行——序列形护栏 `^IR\d{8}E\d{4,}$` 拒收非序列首格；表头行（Form Serial Number）与 // 注释行跳；50 数据行/页·Total records 281（逗号兼容正则） | A（live 钉） |
| 行定形 | ✅ {form_fn, form_url（NSForm4 纯 GET 直发）, serial, release_date, specified_date, stock_code, report_name}——五列 verbatim+两合成键；serial 即 form 面硬键 | A |
| 过滤律 | ✅ --stock-code digits+lstrip("0") 双侧归一（同 corp_list）；**过滤在先切片在后**——filtered 首行是命中首行非页首行（02656 行滤出实测） | A（测试钉） |

命令面：

```bash
agentdata company hk_hkexdi_ir_summaries --stock-code 02656
agentdata company hk_hkexdi_ir_summaries --pg 2
```

### 4.49 NZX 脱水态三面+SIX 官方公告双面（2026-11-19，agentdata 0.3.72）——**批 E14**：完备化轴「发达经济体上市公司数据做完整」续行——NZ 新西兰交易所+CH 六所官方公告五面（267→272 面·179→181 provider·company 90→95；provider +2：nz_nzx/ch_six_onot；NZ/CH 皆在册**零新辖区，36 辖区律保持**；NZ 为交易所族新户——nzco 机关册之外 NZX 交易所册并立；ch_six_onot=同主机第二 provider（sheldon 公告管线 vs ch_six_fqs 参考查询——服务族分桶，edgar 先例）。nz_nzx 全线走 **SSR 脱水态**：robots 只允许 SSR 页（/api/ 与 /search 绝不触碰——合规表面即全表面）；ch_six_onot 四律钉死：show* 全死/issuerWords page-1 快照/pageSize 钉 100/?page 无视。探针 tmp/probe-e14/（2026-11-19，p1-p10 十探——五面 live 全绿：master 427 行两页全等/TRA 全卡审计师 Staples Rodway·FYE 3/31·直事人 9当现/announcements 200 行 id 锦定 484034/six 六日窗 515·可达 415·A 377 主导/detail 371045 11 键）。

#### `nz_nzx_listed` — NZX 上市宇宙册（辖域 NZ；www.nzx.com /markets/{board} SSR 脱水态；TTL 15min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **master 恒等律** | ✓ q0 `["activeInstruments"]` = 全交易所 master 427 行×16 键，**NZSX/NZDX 两页同集逐字相等**——板只选行情面板 q2 〚marketInfo,board〛（NZSX 178 股/NZDX 135 债 type F securityClass W；master F 类滤 164 行） | A（live 钉） |
| 在市哨兵 | ✓ lastListedDate **3000-01-01=在市**（官方登记册原样照录）；master=ACTIVE 集——退市即消失无档案，快照差分=退市台账属 harvest 侧 | A |
| quotes 合并 | ✓ --quotes 按 code 合并面板活行情（未命中=None 静默）；面板与 master 同页同脱水态一次拿齐零额外请求 | A（测试钉） |
| robots 红线 | ✓ robots.txt disallow /api/ 与 /search——SDK 只碰 SSR 页；脱水态就是合规表面的全部 | A |


命令面：

```bash
agentdata company nz_nzx_listed --board NZSX --code TRA --quotes
agentdata company nz_nzx_listed --board NZDX --security-class F --quotes --limit 5
agentdata company nz_nzx_listed --name airport
```

#### `nz_nzx_company` — NZX 发行人治理卡（辖域 NZ；www.nzx.com /companies/{code} SSR 脱水态；TTL 15min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **面板标签律** | ✓ 四面板 queryKey 尾标即卡标：k[1]于 company/* （contact/summary/directors）、**〚instruments,company,code】面板标 instruments 绝不撞 company 键**（标签碰撞修正实成本批法） | A（live 钉） |
| 治理四锤 | ✓ summary 面板 financialYearEnd{month,day}+auditor+solicitor+primaryRegistry+primaryListingVenue（TRA 实测 Staples Rodway/Chapman Tripp/Computershare）；directors 官方登记册 verbatim（endDate 3000-01-01 哨兵=现任） | A |
| 诚实 404 | ✓ 坏代码=上游真 404 且脱水态 queries 为空→found=false；**404 无体→meta 为观测时刻合成**（from_cache False+fetched_at now+note）绝不造数据（与 CSE 零字节形同族不同态） | A（测试钉） |


命令面：

```bash
agentdata company nz_nzx_company --code TRA
```

#### `nz_nzx_announcements` — NZX 公告流（辖域 NZ；www.nzx.com /markets/{board}/announcements SSR 脱水态；TTL 30min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **页参无视律** | ✓ `?page=2` 上游服务端无视——每页脱水总是第 1 页→**最新 200=SSR 全表面定案**（分页不是本页的能力，边界入册不绕过） | A（live 钉） |
| id 序锦 | ✓ q0 〚announcements,recent,board】 state.data={"data":[…]} 200 行 id 降序 verbatim（探日 max 484034）；--code/--type/--price-sensitive 本地过滤可组合 | A |


命令面：

```bash
agentdata company nz_nzx_announcements --code MFT --price-sensitive true --limit 5
agentdata company nz_nzx_announcements --board NZDX --limit 10
```

#### `ch_six_official_notices` — SIX 官方公告窗口流（辖域 CH；www.six-group.com /sheldon/official_notices/v2/find.json；TTL 1h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **show* 全死** | ✓ 8 组合矩阵（裸窗/showFL/showA=false/大小写变体…）逐字相同——服务端类型过滤已亡，老 recipe 的 show* 语义陈化；本面 noticeType 本地过滤、绝不外发 show* | A（live 钉） |
| issuerWords page-1 快照 | ✓ 活但只答部分页（43/143）且深页乱码持久（4 重试全非 JSON）——钉为 page-1 快照律，verbatim 透传不二猜 | A（p9） |
| pageSize 钉 100 | ✓ 200 破页（p3 空）、1000 答空 itemList 但 totalCount 回显=**静默超限形**——引擎钉 100；可达上限 ~5 页/窗（515 vs 415）→窗口约 1 周一轮全覆盖 | A |
| 双态耐性重试 | ✓ 乱码 200（重试 4s）与 502（重试 8s）各一次 no_cache；**乱码体绝不缓存为好**；双败才报 upstream_unavailable | A（测试钉） |
| 日期墙 | ✓ DD-MM-YYYY 形拒收（去横线后形合法但日月年错位——自测找出）；要求 ISO 首段 4 位；from>to 墙 | A（测试钉） |


命令面：

```bash
agentdata company ch_six_official_notices --type EX --limit 5
agentdata company ch_six_official_notices --from-date 2026-11-13 --to-date 2026-11-19 --issuer Vontobel
agentdata company ch_six_official_notices --page 3
```

#### `ch_six_notice_detail` — SIX 公告单件全文（辖域 CH；www.six-group.com /sheldon/official_notices/v2/details/{noticeId}.json；TTL 24h=发布即冻结）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 11 键全文 | ✓ itemList[0] number/isin/text（全文）/contact/contactPerson/contactPhone/valorNumber+列行回显；person/phone/valor 多 null 照录 | A（live 钉） |
| FL 裸日期 | ✓ FL（首挂）类 title 是裸日期串（“Part I”/“17.11.2026”）——语义在 text，不猜不补 | A |
| 负例 | ✓ 空 itemList→found=false（id=1 实测）；非整数/≤0 usage_error 墙 | A |


命令面：

```bash
agentdata company ch_six_notice_detail --notice-id 371045
```

### 4.50 Xetra/Frankfurt T7 宇宙三面+KRX Global 双面（2026-11-20，agentdata 0.3.73）——**批 E15**：完备化轴「发达经济体上市公司数据做完整」续行——DE 德意志交易所 T7 可交易工具宇宙+Newsboard 事件流 + KR 韩国交易所全球门户宇宙+指数五面（272→277 面·181→183 provider·company 95→100；provider +2：de_xetra/kr_krx；DE/KR 皆在册**零新辖区，36 辖区律保持**；de_xetra=G7 交易所宇宙轴五/七（CH/CA-via-CSE/IT/JP/AT/AU/HK/NZ 之后德国进门——GB 无交易所源·TMX WAF 挂起，「收口」系超claim 0.3.74 纠正），kr_krx=KR 第五柱（hometax/kipris/law/fss 后交易所首户）。de_xetra 骑 cashmarket.deutsche-boerse.com（og:description 自述 formerly xetra.com——站点已迁、robots 零 Disallow）；kr_krx 骑 **三姐妹门系唯一开放户**（data.krx 会员墙+Akamai、kind.krx WAF、global robots Allow:/ 逐字——一门一策，枚举门族再判死刑）。探针 tmp/probe-e15/（2026-11-20，p1-p18——五面 live 全绿：XETR 5,558 行 153 列 ETF 3,204/CS 1,614·XFRA 56k 债重/RSS 100 条滚窗·XFRA: BVU 复牌/search 100 行锚容器·page 2 无态同构/grid All 2,769=kospi 781+kosdaq 1,834+konex 154 对平/indices 5 条 KOSPI 4,904.5）。

#### `de_xetra_instruments` — Deutsche Börse T7 可交易工具宇宙（辖域 DE；cashmarket.deutsche-boerse.com /resource/blob/{id}/{hash}/data/t7-*.csv；TTL 页 1h·CSV 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **blob 哈希律** | ✓ /resource/blob/{id}/{hash} 每次上传换版（XETR 1528/acb0d600… vs 三日前异值实测）——CSV 链接**每次从落地页重解析**永不硬编码；页 TTL 1h<CSV TTL 6h（页先过期保链接新鲜） | A（live 钉） |
| 404 诱饵律 | ✓ /Tradable-Instruments-Frankfurt/Downloads=404 假门——XFRA 真 CSV 挂 Xetra 节下 /Tradable-Instruments-Xetra/boersefrankfurt（文件名 t7-xfra-BF-…）；两 venue 各自落地页各自解析 | A |
| ext-10 全 URL | ✓ csv op path=`{blob_path}` 代换值是完整 https URL——baseUrl 不前缀（edgar_xbrl tickers 先例），CSV 域与 provider 域同主各持桶 | A（测试钉） |
| CSV 形 | ✓ ';' 分隔：行 1-2 元数据（Market/Date Last Update——键不带冒号，**Date Last Update=快照锚**随响应走）行 3 表头行 4+ 数据；**153 列 verbatim 不裁剪**；BOM 时有时无（transport 文本通道 utf-8 直解，解析层 lstrip ﻿ 兜底——离线测试钉） | A |
| 计数漂移律 | ✓ XETR ≈5.5k（ETF 3,204 vs 三日前 3,179）/XFRA ≈56k 债重——**逐日漂移永不钉数**；instrument_type/pag/isin 全本地过滤 | A |

命令面：

```bash
agentdata company de_xetra_instruments --instrument-type ETC --limit 5
agentdata company de_xetra_instruments --venue frankfurt --isin AT000000STR1
agentdata company de_xetra_instruments --instrument-type ETF --pag NORDAMERIKA
```

> **0.3.113 墙前移（第二席，LuxSE 四面之后）**：`venue` 的墙原先排在 RSS 下载**之后**——未知场馆先付出一次整份 RSS 下载再回 usage_error。现与 `--isin`（`instruments`）同规矩：联网之前判定，零下载。发现经过：批 E15 的`test_venue_wall` 因此每跑一次套件真连一次官网，且在无网络环境下答的是 upstream_unavailable 而非 usage_error（断网代理对照跑套件时现形）——测试已 mock 并钉 usage_error + 零联网（`test_flat_0373::XetraNewsboard`）。

#### `de_xetra_newsboard` — Xetra/Frankfurt Newsboard 事件流（辖域 DE；…/Xetra-Frankfurt-Newsboard/4091644!rss；TTL 30min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **百条滚窗律** | ✓ RSS=最新 100 条滚动窗（~15h 探日节奏）——**小时轮询=无损节奏**，更深处走 search 面；window_note 随响应注明边界 | A（live 钉） |
| 标题三件套 | ✓ 标题自带场馆前缀（XETR:/XFRA:）+事件类+ISIN 或记忆码（"XETR: DIVIDEND/INTEREST INFORMATION - 23.11.2026 - IE000T8QD852"/"XFRA: BVU: Wiederaufnahme/Resumption"）——venue/event 拆自标题、venue/event_type/isin 本地过滤可组合 | A |
| 漂移墙 | ✓ 非 XML 体（WAF 页裸 & 即破 well-formed）→upstream_unavailable 绝不造行；零命中=诚实零非错误 | A（测试钉） |

命令面：

```bash
agentdata company de_xetra_newsboard --venue XFRA
agentdata company de_xetra_newsboard --event-type suspension
agentdata company de_xetra_newsboard --isin IE000T8QD852
```

#### `de_xetra_newsboard_search` — Newsboard 全史检索（辖域 DE；…/4091644!search?query=&pageNum=&hitsPerPage=100；TTL 1h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **全史深线** | ✓ 检索面=全史（退市公告回溯 2020 编号块——ISIN 走 href 路径可单查），RSS 滚窗之外的档案层 | A（live 钉） |
| pageNum 无态律 | ✓ 页 1 无 state token 即答（gzip+b64 态参数内嵌 sort 不外发）——pageNum 纯无态翻页，100 hits/页 | A |
| 锚容器律 | ✓ 每行是 `<a class="teasable-search-result-link" href=…>` 包裹——链接住在 search-result-content **之外**；四元组 href（ISIN 在路径）/date/tagline/text 逐字段解析 | A |

命令面：

```bash
agentdata company de_xetra_newsboard_search --query IE000T8QD852
agentdata company de_xetra_newsboard_search --query Aussetzung --page 2
```

#### `kr_krx_listed` — KRX Global 上市宇宙册（辖域 KR；global.krx.co.kr OTP 双步 GLB99000001.jspx；TTL 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **OTP 双步律** | ✓ POST GenerateOTP.jspx（name=form×bld）铸一次性 base64 码→**2s 间歇**→携 {market_gubun, code, bldcode} 回投→block1 全宇宙一发（~2,769 行×10 列**无分页**；All=2,769 与 kospi 781+kosdaq 1,834+konex 154 对平） | A（live 钉） |
| **bld 全路径律** | ✓ bld 取宿主页 `<form data-bld>` 全路径形 `GLB/03/0308/0308010000/glb0308010000`——endpoint 名 GLB99000001 是 form action **非真 bld**；错对答 200 零字节（**静默空律**：E15 探针复犯实锤——空体≠成功） | A |
| **码不入键律** | ✓ 一次性 OTP 码绝不进缓存键（进键则次次重铸、缓存永不中）——grid 骑手铸 code-less 键 cache_key_for("grid",{market_gubun,bldcode})、OTP 步恒 cache=None；二次调用=纯缓存命中零铸码（离线测试钉） | A（测试钉） |
| 数字伴随律 | ✓ lst_stk_vl/cpt/par_pr 千分位逗号串 verbatim + *_num 整数伴随（Wiener 小数律韩版）；std_ind_cd 2+2+2 六位层级前缀过滤（'07'/'0746'/'074604' 皆合法） | A |

命令面：

```bash
agentdata company kr_krx_listed --board kosdaq --limit 5
agentdata company kr_krx_listed --industry 074604
```

#### `kr_krx_indices` — KRX 主指数快照（辖域 KR；global.krx.co.kr /main/main.jspx?bld=index_list 纯 GET；TTL 15min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **免 OTP 族** | ✓ main.jspx?bld=index_list 纯 GET 即答（listed_company_list/listing_list/news_list 同族）——无 OTP 舞步的旁门面 | A（live 钉） |
| 原串保真 | ✓ cmpr_rt 保上游原始科学计数法字符串 verbatim（"4.54…E00"）**永不重排版**；指数集漂移（探日 5 条——KOSPI/KOSDAQ/KOSPI 200/KRX 300/Korea Value-up） | A |

命令面：

```bash
agentdata company kr_krx_indices
```


### 4.51 UK FCA data-API 四面+EU ESEF 双面（2026-11-23，agentdata 0.3.74）——**批 E16**：完备化轴「发达经济体上市公司数据做完整」续行——GB 金融行为监管局数据 API 四索引族（FIRDS 参考数据 169.6M/NSM 监管通知流 5.57M/Official List 官方名单 15,160/每日活动 119,810）+ EU ESEF 申报语料（filings 索引 27,817+XBRL facts）六面（277→283 面·183→185 provider·company 100→106；provider +2：gb_fca/eu_esef；GB/EU 皆在册**零新辖区，36 辖区律保持**；gb_fca=**G7 交易所宇宙轴六/七**（GB 走 FCA 监管册——Official List 即上市证券官方名单，非 LSE 行情源；CA 仅 CSE、TMX WAF 挂起——E15「收口」措辞本批纠正），eu_esef=EU 第二面（eu_eiopa_iorps 后）。gb_fca 骑 api.data.fca.org.uk（**gb_* 非 uk_***——§三 ISO 律；register.fca.org.uk SPA 的点击声明是 UI 门、keyless 数据 API 才是开面；robots Content-Signals search=yes/ai-train=no/use=reference）；eu_esef 骑 filings.xbrl.org（ESEF Regulation 公共语料 JSON:API——**上游 ~10/min 429 钳实测→0.1 rps 礼让**；站点文档请批量用户留 contact UA——SDK 默认 agentdata/&lt;version&gt; 不动、END USER 可自设 AGENTDATA_CONTACT）。探针 tmp/probe-e16/（2026-11-23——六面 live 全绿+smoke fixtures 回灌离线测试；离线测试另抓出三只 fix-forward bug：firds date_field 转发丢参/ESEF 通配只配前缀名/faces 层 company 形参遮蔽包导入）。

#### `gb_fca_firds_search` — FCA FIRDS 参考数据检索（辖域 GB；api.data.fca.org.uk POST /search?index=firds-view；TTL 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 错误形律 | ✓ 残缺体=404 "Unable to search the data"→upstream_unavailable；错 facet 值=静默 200 total 0——**过滤词表本地先校验**（6 criteria 键/9 排序键） | A（live 钉） |
| keyword XOR | ✓ keyword 体仅 {from,size,keyword}（早退形无 sort）；criteria 体恒附 techattrbts_nvrpblshd=false（**未发布记录永不外露**）+active_flag=Y 默认（--include-inactive 放行） | A |
| 日期律 | ✓ dd/MM/yyyy 且须 to-界——SDK 补 31/12/2099 FAR_FUTURE；--date-field 三选 publication/first_trade/termination | A |
| 窗律 | ✓ from+size≤10,000 本地先查（SDK 页帽 5,000） | A |
| 键归一 | ✓ MIC/LEI/ISIN/CFI 大写+形状校验本地先拒 | A |

命令面：

```bash
agentdata company gb_fca_firds_search --isin-sngl-noindx GB0008847096
agentdata company gb_fca_firds_search --issr 2138002P5RNKC5W2JZ46 --include-inactive
```

#### `gb_fca_nsm_search` — NSM 监管通知流检索（辖域 GB；api.data.fca.org.uk POST /search?index=nsm-search；TTL 15min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **双径律** | ✓ 文本路径须 latestFlag:"Y"+primarySearch 双字段（document_content×headline；TEXT_MODES=match_all_words/exact_match）；criteriaObj 成员 LIST 型（lei/type/source/format/tag_esef/company） | A（live 钉） |
| 词表 | ✓ 138 通知类型/来源/格式/2 日期域/11 排序键全实测收编本地校验——错值=静默 200 total 0 的坑不外露 | A |
| 日期律 | ✓ 全 ISO 秒级（与 OL/FIRDS 的 dd/MM/yyyy 相反——**逐索引日期律**） | A |
| 行形 | ✓ populated 字段 only（null 逐行省略）+download/html/json/csv 四链绝对化到 data.fca.org.uk/artefacts/ | A |
| 合规墙 | ✓ SPA 的 collectAnalytics/蜜罐 URL 永不触、**Range 头永不发**（10054 断连实测） | A |

命令面：

```bash
agentdata company gb_fca_nsm_search --company "GRAINGER PLC" --limit 5
agentdata company gb_fca_nsm_search --text "dividend" --text-mode exact_match --limit 5
```

#### `gb_fca_official_list` — FCA 官方名单主册（辖域 GB；api.data.fca.org.uk POST /search?index=official-list-main；TTL 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 主册 census | ✓ 15,160 行——上市证券官方名单（GB「上市宇宙」的监管正源，G7 第六门）；listing categories 11 严格闭集（如 "Equity shares (commercial companies)"） | A（live 钉） |
| 文本路径 | ✓ primarySearch 三字段（security_isin/lei/issuer_name 裸串值） | A |
| 日期律 | ✓ dd/MM/yyyy 骑 security_initial_admission_date | A |
| 行形 | ✓ api_id+_source verbatim（populated only——settled Barclays 行 8 键/placeholder Dorada 行 5 键） | A |

命令面：

```bash
agentdata company gb_fca_official_list --security-isin GB0031348658
agentdata company gb_fca_official_list --text "Barclays" --limit 5
```

#### `gb_fca_official_list_activity` — 官方名单每日活动流（辖域 GB；api.data.fca.org.uk POST /search?index=official-list-daily-activity；TTL 1h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 四值封闭集 | ✓ security_activity 必填（Admission/Suspension/Restoration/Cancellation）本地先校验 | A（live 钉） |
| **对象形** | ✓ securityActivityDateCriteria 是对象（非 criteriaObj 数组成员——活动索引自家形状） | A |
| 日期律 | ✓ 全 ISO 秒级（同 NSM、反于 OL/FIRDS） | A |
| 行形 | ✓ _source verbatim（无 api_id） | A |

命令面：

```bash
agentdata company gb_fca_official_list_activity --security-activity Admission --limit 5
```

#### `eu_esef_filings` — ESEF 申报索引（辖域 EU；filings.xbrl.org /api/filings JSON:API；TTL 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 语料 census | ✓ 27,817 申报/7,505 发行人/28 国（GB 2,982/806——DE/IE 缺席：德语区走 Bundesanzeiger/DART 另源） | A（live 钉） |
| filter 形 | ✓ JSON 列表 [{name,op,val}] 紧凑序列化+sort 必带；page[size]≤1000；**越尾页=200 空 data[] meta.count 不变**（诚实空页） | A |
| fxo_id 真形 | ✓ {LEI}-{YYYY-MM-DD}-ESEF-{CC}-{seq}（-0 原报/-1+ 修正——amendment 尾序号解析） | A |
| published | ✓ GB 行恒 null 不外露（上游设计非缺陷） | A |
| 礼让 | ✓ 上游 ~10/min 429 钳实测→0.1 rps；contact-UA 请求留给 END USER（AGENTDATA_CONTACT） | A |

命令面：

```bash
agentdata company eu_esef_filings --country GB --limit 5
agentdata company eu_esef_filings --lei 2138002P5RNKC5W2JZ46
```

#### `eu_esef_facts` — ESEF XBRL 事实面（辖域 EU；filings.xbrl.org /api/filings/{id}+申报件 json_url；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| **by-LEI 选取律** | ✓ filings 翻页（size 100 sort -period_end ≤5 页）取同期末最新 processed 且带 json_url 的申报 | A（live 钉） |
| **周期律** | ✓ duration 端点排他（end-exclusive）、midnight instant=次日→**含尾日=原值−1 天** | A |
| 概念过滤 | ✓ local-name 双匹配（Revenue* 前缀通配吃任意分类学前缀 ifrs-full: 等——离线测试抓出的前缀-only bug 本批修正） | A |
| 默认口径 | ✓ 只当期年报（对比期/中期丢弃——--all-periods/--include-interim 放行） | A |
| 链律 | ✓ json_url 恒 ABSOLUTE 化且守 host | A |

命令面：

```bash
agentdata company eu_esef_facts --lei 2138002P5RNKC5W2JZ46 --concept "Revenue*"
agentdata company eu_esef_facts --filing-id 25006 --all-periods
```


### 4.52 EDGAR 持仓披露族三面（2026-11-23，agentdata 0.3.75）——**批 E17**：完备化轴「发达经济体上市公司数据做完整」续行——SEC EDGAR 的「谁持有谁」层：13F 机构季度全持仓+Form 4 内部人交易流水+Schedule 13D·G 大额持仓卡三面（283→286 面·**provider 185 持平**——族式复用首户：edgar_cik submissions+edgar_arch Archives index/doc 双桶合闸，edgar_ownership 系模块 id 非配额；company 106→109；US 在册**零新辖区，36 辖区律保持**）。三面骑 submissions recent 窗（~1000 件/CIK）枚举+Archives 目录 law 挑文件+结构化 XML 本地解析。探针 tmp/probe-e17/（2026-11-23——13F Berkshire 89 仓 $304.2B 实卡/Form 4 Upstart S 卖行/13D·G Inseego 发行侧+Royce 申报侧全绿；**live smoke+离线夹具共抓出三只 release-blocking bug 本批修毕**：13G 申报人卡提取器误用 value-inner 探针全字段 None（filers[{}] 空卡）+13D 双布局 issuerCIK 拼写未处理+Form 4 post_shares 探针停在孙级 <value> 一层之外（活体行静默丢 post_shares/nature_of_ownership——夹具跑出后引擎改读孙级并复跑活体实证 post_shares=38,963））。STOCK Act 国会议员交易披露（PD/PTXA/PTR）实证 **不在 EDGAR**——另在众议院 PDPC/参议院 EFD 系统，本批定负不收。

六律入册（全探针钉）：

| 律 | 裁定 | 证据级 |
|---|---|---|
| **XSL 壳律** | ✓ 13F-HR 与 Schedule 13D/G 的 submissions primaryDocument 指向**人类渲染壳**（"xslForm13F_X02/primary_doc.xml"、"xslSCHEDULE_13G_X02/primary_doc.xml"——ElementTree 直接死"not well-formed"）；真 XML 在批次根（index op 的目录清单解析，永不走 primaryDocument）；Form 4 系唯一例外（其 primaryDocument 即根级真 XML wk-form4_*.xml） | A（live 钉） |
| **根级 XML 挑选律** | ✓ 13F information table=根级 *.xml 减 primary_doc.xml（Berkshire 批次 ["60471.xml","primary_doc.xml"]→60471.xml；FTS _id 示数值命名为常态）；多个候选 'info' 名优先、仍歧义→usage_error 列候选（--list 是检查门） | A |
| **namespace 律** | ✓ 三 schema 三 regime——13F informationTable（2014+）默认 ns `…/thirteenf/informationtable`（裸 findall("infoTable") 零行）；13D/G 双默认 ns `…/schedule13d`/`…/schedule13g`（root 同名 edgarSubmission）；Form 4 ownershipDocument **无 ns**——全程 localname 匹配 | A |
| **值单位律** | ✓ 13F value 2023-Q1 起千美元→整美元（按 reportDate 判界）——value_units 随卡携带，求和永不歧义（Berkshire ALLY 472,572,546=12,561,737 股×~$37.6 整美元自洽实证） | A |
| **八字串并集律** | ✓ submissions 对 13D/G **新旧两族串并存**——结构化时代 "SCHEDULE 13D/G(/A)"+legacy HTML 时代 "SC 13D/G(/A)"（Royce 一窗 121+727 并存实证）——枚举按八字串并集抓全 | A |
| **孙级 value 律** | ✓ Form 4 交易表字段包裹形 `<X><value>…</value></X>`——postTransactionAmounts **双层包裹**（sharesOwnedFollowingTransaction→value，pform4c 实证 38,963 孙级）；natureOfOwnership 同样 `<value>` 包裹（pform4d trust 件实证，非直接文本）——探针停中层=空文本=字段静默消失 | A |

#### `us_sec_13f_holdings` — 13F 机构季度全持仓（辖域 US；www.sec.gov Archives 批次根 information table XML；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 侧挂 | ✓ 13F 骑**机构 CIK**（发行人自己 CIK 下无 13F——Berkshire=1067983、桥水=1350663） | A（live 钉） |
| live 卡 | ✓ Berkshire Q3-2026：89 仓·value sum $304,196,581,325（usd）——ALLY 双行双管理人（other_manager ["4"]/["2,4,11"]）=多管理人联合申报活样，**同发行人不去重合并** | A |
| 行形 | ✓ 发行人/类别/CUSIP/股数（shrsOrPrnAmt→sshPrnamt 包裹）/市值/投资裁量/三权投票/put_call/other_manager——稀疏律缺省键剃除 | A |
| 量级 | ✓ 窗内 13F-HR 9,606 件（2026-10-01..11-23）；--limit 默认 1 期（单期可达数百行） | A |

命令面：

```bash
agentdata company us_sec_13f_holdings --cik 1067983 --limit 1
agentdata company us_sec_13f_holdings --cik 1350663 --limit 4
```

#### `us_sec_form4_transactions` — Form 4/5 内部人交易行（辖域 US；www.sec.gov Archives wk-form4_*.xml；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 侧挂 | ✓ 发行人与内部人 CIK **同挂**（发行人侧一发全体内部人流水；Upstart 1647639 实证 officer S 卖行） | A（live 钉） |
| 行形 | ✓ 摊平交易行：non_derivative 先 derivative 后（期权行带 exercise/expiration/underlying）；owner 名骑每行；transaction_code verbatim 不解读（S=卖/A=授予/M=行权——码表在上游）；post_shares 走**孙级 value 律**（sharesOwnedFollowingTransaction→value 双层包裹） | A |
| owners 卡 | ✓ is_director/is_officer/is_ten_percent_owner+officer_title 关系卡随件 | A |
| 量级 | ✓ 全市场约 270 件/交易日（2026-11 实测）；--form 闭集 4/4-A/5/5-A；q-token 敏感（FTS 探针 "common stock" 544 vs "transfer" 8 同窗） | A |

命令面：

```bash
agentdata company us_sec_form4_transactions --cik 1647639 --limit 2
agentdata company us_sec_form4_transactions --cik 1647639 --form 4/A --limit 5
```

#### `us_sec_13dg_stakes` — Schedule 13D·G 大额持仓卡（辖域 US；www.sec.gov Archives 批次根 primary_doc.xml；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 双布局律 | ✓ 13D 走 schedule13d ns+reportingPersons→reportingPersonInfo 块（字段全直接子元素+申报人带 CIK）；13G 走 schedule13g ns+coverPageHeaderReportingPersonDetails 块（四权藏 reportingPersonBeneficiallyOwnedNumberOfShares 包裹层、不带 CIK）；issuerCik(G)/issuerCIK(D) 拼写双形→卡级查找大小写不敏感 | A（live 钉） |
| live 卡 | ✓ Inseego 发行侧：Royce 13G/A 30,000 股 .18%（四权全）+Nokia 联合 13D 2,721,196 股 14.2%（双实体各挂同仓）——解析器双布局都吃、字段名统一 | A |
| legacy 时代 | ✓ SC 13D/G HTML 件 parsed=False 只给元数据+doc_url——**数据绝不伪造**；要内容接 us_sec_filing_document --url | A |
| 稀疏守恒 | ✓ class_percent 逐字照录（".18"=0.18% 不重排）；issuer_cik 缺席行键剃除 | A |

命令面：

```bash
agentdata company us_sec_13dg_stakes --cik 1022652 --limit 3
agentdata company us_sec_13dg_stakes --cik 906304 --limit 5
```

共享件修正随批披露（两枚）：① edgar_arch.index_rows 的 is_document 正则扩 `.xml`——13F 批次是**全 XML 目录**（只有 information table+primary_doc），htm/html/txt-only 正则曾把真申报误判为 bogus-accession 的 scaffold-only 形（脚手架门本身不弱化：幽灵行是 .htm/.txt；E11 fixtures 验证安全）。② edgar_ownership.parse_form4 的 post_shares 探针原写 `postTransactionAmounts→sharesOwnedFollowingTransaction` 中层名——中层自身 .text 为空、真值在其 `<value>` 孙级子元素（pform4c 子树实证），活体烟测行 0 曾静默缺 post_shares/nature_of_ownership 两键——test_flat_0375 夹具首跑抓出、引擎改读孙级后复跑活体实证 Upstart 行 post_shares=38,963（夹具对 natureOfOwnership 形先写错为直接文本、探针 pform4d 翻案为 `<value>` 包裹——引擎原实现无误）。


### 4.53 UK LSE 交易所宇宙族十面——**批 E18**：G7 交易所宇宙轴七/七收官（provider `gb-lse` 一 provider 跨三主机：apidata.londonstockexchange.com keyless REST + www.londonstockexchange.com sitemap/全文页 + cache-api.lsegissuerservices.com IR 画像；2026-11-24 探针 tmp/probe-e18/）

批 E18 把伦敦证券交易所宇宙族整体封进 SDK（用户裁定 E18=LSE 裁剪版）：faces 286→296、providers 185→186、company 109→119；GB 纯深化零新辖（36 辖律保持）——**G7 交易所宇宙轴七/七收官**：US NasdaqTrader/JP JPX/DE Xetra+Frankfurt/FR（eu_euronext）/IT Borsa/CA CSE + GB 本批 LSE 直连——0.3.74「GB 经 FCA Official List 补位六/七」措辞就此超越（旧块保留不删、新块纠正；CA 仍系 CSE 而非 TMX，TMX WAF 挂起）。红线有意不进（行情/市场数据皆授权商品）：instrument-summaries/trade-summaries/rdp pricing/tmv/tradingstatus/validate/AIM advisers/fdc-token→samllogin→tns 逐笔链/OHLCV 棒线——SDK 只取宇宙/主档/画像/RNS 语料层。探针五发（tmp/probe-e18/，2026-11-24）：①BARC nrdp 主档卡（instrumentId 4753/isinCode GB0031348658/sedol 3134865/mic XLON/issuerCode BASDE）+BARC.L 桥+UKX 9/11 成员 2.23%+fundamentals PE 8.13；②五册 sitemap 62,713 页普查+RNS 当月 35,272；③easyJet form-8-3 全文 54,674 字符（披露人 Hudson Bay Capital）；④VOVOD/BASDE issuer-opted 双证；⑤BASDE 地址卡+2024-09 档底拒答实证。

| 律 | 内容 | 证据级 |
|---|---|---|
| 信封律 | apidata 每答 `{"statusCode":200,"message":…,"data":…}`——unwrap data；非 200 诚实 upstream_unavailable | A（探针五发全中） |
| 200 空体瞬态律 | apidata 偶发 200 零字节体（2026-11-23 三度实测皆复访自愈）——no_cache 重问一发后再 raise "EMPTY twice"；永不作覆盖边界 | A |
| www 降级瞬态律 | www 页亦降级——article 面先答 200 无 articleBody、数分钟后全套 165KB（SDK 自家 UA 亦过）——no_cache 重问一发、新答覆写毒缓存；永久无体=真 miss | A（2026-11-24 活证） |
| 头部指纹门间歇律 | 2026-11-23 探针须 Accept/Referer（缺则 403 Missing Authentication Token）、2026-11-24 裸 UA 亦 200——门间歇开；头部照骑（零成本） | A |
| issuer-opted 覆盖律 | IR 画像覆盖按发行人自选——VOVOD 33 instruments 全卡、BASDE 系 Barclays 自家 issuerCode 仍 404 | A（双证） |
| 平行逗号串律 | FTSE indexCode/indexName/indexWeight 三列逗号串严格 zip、空槽=非成员、错位先 raise 不猜 | A |
| path_safe 律 | article op `{url}` 尾携类目/哈希斜杠——path_safe="/"（引号化→%2F→200 空壳页；TNA document_uri 同律） | A |

#### `gb_lse_bond_details` — 通用证券卡（/cmdf/v1/securitybonddetails?tidm=；翻案律）

| 判读点 | 实测 |
|---|---|
| 翻案律 | securitybonddetails 系**通用证券卡**非债券专属——BARC 股票答全卡 maturityDate null（调研文档「equities 答 404」被探针翻案） |
| 诚实 404 | 未知 TIDM→notFound [404]→found=false |

命令面：

```bash
agentdata company gb_lse_bond_details --tidm BARC
```

#### `gb_lse_fundamentals` — 基本面卡（/fundamentals/v1/lookup?ric=）

| 判读点 | 实测 |
|---|---|
| RIC 键律 | ric 走 BARC.L 形（ric_lookup 桥产出） |
| 卡键 | snake_case 上游自词 verbatim：pe_ratio/earnings_per_share/free_float_shares/outstanding_shares/company_market_cap |
| 量锚 | BARC：PE 8.13/市值 52,831.47（m GBP） |

命令面：

```bash
agentdata company gb_lse_fundamentals --ric BARC.L
```

#### `gb_lse_index_membership` — FTSE 指数成员（/cmdf/v1/ftseindexconstituents?tidm=）

| 判读点 | 实测 |
|---|---|
| 平行逗号串律 | indexCode/indexName/indexWeight 三列逗号串严格 zip——空槽=非成员、错位（4/4/2 形）先 raise 不猜 |
| 行语义 | 行只对带 weight 的槽；BARC 实测 UKX 2.23%（9/11 成员走查） |

命令面：

```bash
agentdata company gb_lse_index_membership --tidm BARC
```

#### `gb_lse_issuer_address` — 发行人地址/官网（/issuer-address-website/v1?issuerCode=）

| 判读点 | 实测 |
|---|---|
| 供键律 | issuer_code=nrdp 卡 issuerCode 字段回投——链路 nrdp→address |
| 卡形 | BASDE：1 Churchill Place, Canary Wharf, London, E14 5HP + 官网 www.barclays.com |
| 诚实 404 | 未知 issuerCode→found=false |

命令面：

```bash
agentdata company gb_lse_issuer_address --issuer-code BASDE
```

#### `gb_lse_issuer_profile` — IR 画像（cache-api.lsegissuerservices.com/profile/{code}；第三主机）

| 判读点 | 实测 |
|---|---|
| code 非 ticker | code=**nrdp displayissuercode**——VOVOD=Vodafone（非 VOD）：33 instruments、admissiondate 1988-10-26 |
| issuer-opted 律 | BASDE 系 Barclays 自家 issuerCode 仍诚实 404——覆盖按发行人自选，双证 |
| 403 三码律 | "Forbidden"=未知路由/"Missing Authentication Token"=路由存在面未注册/404=发行人未收录 |

命令面：

```bash
agentdata company gb_lse_issuer_profile --code VOVOD
```

#### `gb_lse_ric_lookup` — TIDM→RIC 桥（/rdp/v1/ric?tidm=）

| 判读点 | 实测 |
|---|---|
| 桥产出 | BARC→BARC.L——fundamentals 面的键供给；rrpsric 对照列随卡 |
| 桥断 | 空答/未知 TIDM=诚实 404 |

命令面：

```bash
agentdata company gb_lse_ric_lookup --tidm BARC
```

#### `gb_lse_rns_archive` — RNS 月档（/en/sitemap-news-{yyyy-MM}.xml）

| 判读点 | 实测 |
|---|---|
| slug 熔体律 | 类目-公司熔体（form-8-3-easyjet-plc）永非公司名——category 过滤吃熔体串、total 骑全档数 |
| 档底律 | sitemap-news-{yyyy-MM}.xml 存在回溯 **2024-11**——更老=S3 AccessDenied 403；滚窗 ~25 月即深度天花板、本地先拒 |
| 量锚 | 当月 35,272 URL、全月 ~44k-49k；form-8-3 ≈2,938/月、form-8-5 EPT ≈1,870/月、NAV ≈2,545/月——25 月窗投影 ≈13 万 form-8-*（调研文档 uk-lse-apidata-universe.md 全月普查数为准） |

命令面：

```bash
agentdata company gb_lse_rns_archive --month 2026-10 --category form-8-3 --limit 5
agentdata company gb_lse_rns_archive --month 2026-11 --limit 3
```

#### `gb_lse_rns_article` — RNS 全文（/en/news/article/{url}）

| 判读点 | 实测 |
|---|---|
| path_safe 律 | `{url}` 尾携类目/哈希斜杠——path_safe="/"（引号化→%2F→200 空壳页；TNA document_uri 同律） |
| articleBody 解码 | 服务端内嵌 JS 串——\x22/—/£/\/ 全谱解码；RichTextGrid 四元组元数据（Company information/RNS Number/Released On/Source）；ISIN 全文扫（US 目的 form-8-3 合法性无 ISIN） |
| 降级瞬态律 | 200 无 articleBody→no_cache 重问一发、新答覆写毒缓存；永久无体=真 miss |
| 全 URL 等价 | 全 URL 或裸尾（category/hash 段）皆收——params 回显原始实参 |
| 量锚 | easyJet form-8-3 全文 54,674 字符、披露人 Hudson Bay Capital |

命令面：

```bash
agentdata company gb_lse_rns_article --url https://www.londonstockexchange.com/en/news/article/form-8-3-easyjet-plc/aa77-b0-c2-4e-8b-441fb9
```

#### `gb_lse_security_master` — NRDP 主档卡（/nrdp/v1?tidm=；join 键卡）

| 判读点 | 实测 |
|---|---|
| 信封律 | {"statusCode":200,…,"data":…} unwrap；非 200 诚实 upstream_unavailable |
| 200 空体瞬态律 | 零字节→no_cache 重问一发→"EMPTY twice" 方 raise；永不作覆盖边界 |
| join 键卡 | instrumentId/isinCode/sedol/mic/issuerCode 五键一卡——BARC：4753/GB0031348658/3134865/XLON/BASDE（issuer BASDE 直通 issuer_address/issuer_profile 两面） |
| quote 证据链 | evidence url 指 www quote 页 /en/quote/equity/BARC |

命令面：

```bash
agentdata company gb_lse_security_master --tidm BARC
agentdata company gb_lse_security_master --tidm 0A00
```

#### `gb_lse_universe` — 五册宇宙（/en/sitemap-security-{book}.xml）

| 判读点 | 实测 |
|---|---|
| URL 即 TIDM 全集律 | /en/quote/{book}/{tidm}/{slug} 路径段三件拆（book/tidm/slug）——quote 页 URL 就是 TIDM 全集无需他源；total 骑全档数、limit 只截行 |
| 五册闭集 | equity/bonds/etps/others/turquoise——book 参数本地先拒他值；BARC 国际序 SEDOL 0A00 形并存 |
| 量锚 | 五册计 62,713 页：equity 5,761/bonds 45,455/etps 5,471/others 2,032/turquoise 3,993（2026-11-24 普查） |

命令面：

```bash
agentdata company gb_lse_universe --book equity --limit 5
agentdata company gb_lse_universe --book bonds --limit 3
```

修正随批披露（三枚）：① release-blocking——gb_lse._call_rest 的 ask() no_cache 双绑（闭包绑定 no_cache=no_cache 后重问 ask(no_cache=True) 再传 → TypeError——200 空体重问从未真跑过；探针全非空故活体未触发；test_flat_0376 夹具首跑抓出、kw.pop 修毕复跑绿）。② docs——0.3.75 的 §9.6 roll 曾压缩稿/全稿两份并存（夹在 0.3.73/0.3.74 之间）——本批移除、§9.6 自此单一 oldest-first 序列（changelog entry 113 披露）。③ census——form-8-3 ≈5,077/月旧数作废、以调研文档 uk-lse-apidata-universe.md 全月普查数为准（form-8-3 ≈2,938/form-8-5 ≈1,870/NAV ≈2,545 每月——25 月窗投影 ≈13 万 form-8-*；capabilities.mjs 与 rate-limits.md 同步改毕）。
### 4.54 Nasdaq Nordic 四所筛选器族十面+MFN 北欧披露线三面——**批 E20**：SE 辖区破零（provider `nasdaq-nordic` 十操作单主机 api.nasdaq.com/api/nordic + provider `se-mfn` 三操作 mfn.se；2026-11-24 探针 tmp/probe-e20/）

批 E20 把北欧交易所族整体封进 SDK（用户裁定 E20=Nasdaq Nordic）：faces 296→309、providers 186→188、company 119→132；**SE 辖区破零**——公司主档 36→37 辖（E15 后首枚新辖；nasdaq_nordic_* 五所跨辖区记 EU、se_mfn_* 记 SE）。nasdaq_nordic 骑 api.nasdaq.com/api/nordic——哥本哈根/斯德哥尔摩/赫尔辛基/冰岛四所一主机十操作（五呼 census Σ=1,112：Main 255+238+210+0+First North 409）；**curl 通道首次承重**——api.nasdaq.com Akamai JA3 指纹门（urllib 全头组合 403/curl 裸 UA 200 同小时双栈实证 ctrl.sh），十操作全 transport="curl"（此前 curl 皆保险骑乘，本次是门）。红线有意不进：全部行情列（23 报价/量列+summaryData sharePriceChange×6+priceNotation+qdHeader 内嵌 primaryData/bid/ask/52 周）剥在面层——SDK 只取宇宙/身份/股份基座/公司档案/指数/停牌/ETF 层。se_mfn 骑 mfn.se——北欧披露线（NewsWeb API egress-blocked 后 MFN 线的可收编代表；harvest 侧 NewsWeb/MFN 两条披露线自此合流进 SDK）：JSON Feed spec content-negotiation（探针日 HTML 解析计划当日活体翻案——SDK 钉 JSON 面、形漂 raise）。探针（tmp/probe-e20/，2026-11-24）：①五呼 census Σ=1,112+缺省段陷阱实证；②IX447=OMXS30 恰 30 成员+IX10282 Nordic 120 截断实证；③Maersk TX2195 四卡（info/summary/fundamentals/company_details）+ERIC 双所 lookup；④86 IX+32 ETF+16 停牌现态；⑤JA3 双栈 ctrl.sh；⑥AMBU JSON Feed 48/页 walk+软/硬 404 双证。

| 律 | 内容 | 证据级 |
|---|---|---|
| curl 通道承重律 | api.nasdaq.com 是 JA3 指纹门非查询门——urllib 全头组合 403、curl 裸 UA 200（同小时双栈实证）；十操作全 transport="curl"——SDK curl 通道首批承重（此前仅保险骑乘） | A（ctrl.sh 双栈） |
| 信封律 | api.nasdaq.com 每答 `{data,messages,status}` 包裹——模块 `_payload` unwrap 一层；messages 可骑在 200 上（notifications） | A |
| 400-10003 律 | 未知 instrument → **400** "Instrument not found"（非 404）——notFound=[400] 全册首户；found=false | A |
| 星族 200 壳律 | 未知 index id → **200 Drupal HTML 壳**（BOM+`<html>`）——SdkError upstream_unavailable(status=200) 捕获→found=false（202 WAF 传播形） | A |
| 百行窗律 | index_members 上游恒回首 100 行、offset/size 不接——Nordic 120 (IX10282) 截断无翻页面；>100 是记录帽非覆盖声明 | A |
| 缺省段陷阱 | MAIN_MARKET 缺 segment 只答 Large Cap——segment 必拼（闭集 LARGE_CAP/MID_CAP/SMALL_CAP/SPAC）；FIRST_NORTH 不接 segment；market 不接小写国码（400） | A |
| 42 键超集行律 | 四筛选器（universe/indexes/halt/etf）一行形：23 报价/量列剥（红线）、19 身份/条款键留（strikePrice/couponRate/contractSize/expirationDate/totalExpenseRatio 系条款非行情） | A |
| summaryData 键普查剥律 | 卡面活体键普查（n09b）：todayHighLow/fiftyTwoWeekHighLow/yearHighLow/openingPrice/volume/noOfTrades + sharePriceChange{Week,Month,3Month,6Month,Year,YTD}×6 + priceNotation 剥；shares/marketCap/isin/green 旗/icbCode/sectorName/insSegment/venues {label,value} 卡留 | A |
| content-negotiation 律 | mfn.se canonical 路径 Accept: application/json 答 JSON Feed spec、浏览器答 HTML——SDK 钉 JSON 面、形漂 raise；robots 禁**尾缀**（*.xml$/*.rss$/*.atom$/*.json$）不触裸路径 | A（同日翻案） |

#### `nasdaq_nordic_company_details` — Morningstar 公司档案卡（/api/nordic/company-details?instrumentId=）

| 判读点 | 实测 |
|---|---|
| 键律 | TX orderbookId（join 键——非 ISIN 非 ticker；universe/lookup 产出） |
| 卡形 | 五嵌套卡 companyProfile/stockStyle/fiscalYearEnd/employees/website——{label,value} 形，faces 层读 companyProfile.value |
| 未知 id | 200 Drupal 壳→found=false（星族壳律） |

命令面：

```bash
agentdata company nasdaq_nordic_company_details --instrument-id TX2195
```

#### `nasdaq_nordic_etf` — ETP 板 ETF 真枚举（category=ETF）

| 判读点 | 实测 |
|---|---|
| category 律 | nordicApiSettings 默认 'ETP' 答 400——真枚举值 ETF（32 只 probe 日）；settings-default 失真律 |
| 单页 | 一页+pagination 块随行；行只保身份列（42 键超集行剥报价列） |

命令面：

```bash
agentdata company nasdaq_nordic_etf
```

#### `nasdaq_nordic_fundamentals` — Morningstar 比率卡（九键 verbatim metric/value 平卡）

| 判读点 | 实测 |
|---|---|
| 卡键 | Price/Earning TTM、Price/Book、Price/Sales、Rev Growth、EPS Growth、Operating/Net Margin、ROE、Debt/Equity——metric/value verbatim 行 |
| 量锚 | Maersk TX2195 PE 10.59（probe 日） |
| 未知 id | 200 Drupal 壳→found=false（星族壳律——fundamentals 骑 /star/{id}/key-stats，星族非 400-10003 族） |

命令面：

```bash
agentdata company nasdaq_nordic_fundamentals --instrument-id TX2195
```

#### `nasdaq_nordic_index_members` — 指数成员（IX orderbookId）

| 判读点 | 实测 |
|---|---|
| 键律 | IX447=OMXS30 恰 30 成员净走（≤100 窗律下干净） |
| 截断律 | Nordic 120 IX10282 首 100 截断——window_note 随行披露帽，>100 是记录帽非覆盖声明 |
| join | 成员行携仪器身份列（orderbookId 回接四仪器卡） |

命令面：

```bash
agentdata company nasdaq_nordic_index_members --index-id IX447
```

#### `nasdaq_nordic_indexes` — 指数板（86 条 IX 目录）

| 判读点 | 实测 |
|---|---|
| 量锚 | 86 indexes（2026-11-24 普查） |
| 形 | IX 前缀 orderbookId+ICB GI/PI 分类族；行只保指数身份（报价列剥） |
| 下游 | IX id 供给 index_members |

命令面：

```bash
agentdata company nasdaq_nordic_indexes
```

#### `nasdaq_nordic_instrument_info` — qdHeader 主档平卡

| 判读点 | 实测 |
|---|---|
| assetClass 律 | assetClass=SHARES 必带（缺=400 10001 "Mandatory field missing"）——面内恒发 |
| 卡形 | qdHeader 平卡：symbol/companyName/exchange（Nasdaq Copenhagen/Stockholm/Helsinki/Iceland）/segment/marketStatus/ISIN/currency |
| 剥 | 内嵌 primaryData/bid/ask/52 周=行情剥（红线） |

命令面：

```bash
agentdata company nasdaq_nordic_instrument_info --instrument-id TX2195
```

#### `nasdaq_nordic_instrument_summary` — 股份基座卡

| 判读点 | 实测 |
|---|---|
| 量锚 | TX2195：9,586,488 shares·系列市值 DKK 188.6bn（188,566,218,960）（probe 日） |
| 形 | 嵌套 {label,value} 卡——faces 层读 shares/marketCap/isin 的 .value |
| 剥 | 日高低/52 周/量块+sharePriceChange×6+priceNotation 剥（键普查律；本批红线上修） |

命令面：

```bash
agentdata company nasdaq_nordic_instrument_summary --instrument-id TX2195
```

#### `nasdaq_nordic_lookup` — 查询解析器（分组列表）

| 判读点 | 实测 |
|---|---|
| 形 | data={group,instruments[]} 列表——一司多所多币（Ericsson B: ERIC B/SEK + ERIBR/EUR 双行） |
| join 键 | orderbookId（非裸名非 ISIN——同司跨所跨币只有它稳定） |
| 未知 q | 零 group→found=false（诚实） |

命令面：

```bash
agentdata company nasdaq_nordic_lookup --q Ericsson
```

#### `nasdaq_nordic_trading_halt` — 停牌现态板（category=TRADING_HALT）

| 判读点 | 实测 |
|---|---|
| 语义 | 现态册非事件流（TMX suspended/Euronext Newsboard 北欧对应物）——16 只 probe 日、逐日移动 |
| 剥 | 行报价列空、照剥（42 键超集行律不变） |

命令面：

```bash
agentdata company nasdaq_nordic_trading_halt
```

#### `nasdaq_nordic_universe` — 四所一呼 census

| 判读点 | 实测 |
|---|---|
| 量锚 | Σ=1,112：Main 255(CPH)+238(STO)+210(HEL)+0(ICE)+First North 409（2026-11-24 普查；ICE Main 现态为零） |
| 缺省段陷阱 | MAIN_MARKET 缺 segment 只答 Large Cap——segment 必拼；FIRST_NORTH 不接 segment（growth 板无帽分层） |
| 行形 | ISIN/orderbookId/symbol/sector/currency/green 旗（42 键超集行剥 23 报价列） |

命令面：

```bash
agentdata company nasdaq_nordic_universe --market CPH --segment LARGE_CAP
agentdata company nasdaq_nordic_universe --category FIRST_NORTH
```

#### `se_mfn_article` — 单条披露全卡（单条目 JSON Feed）

| 判读点 | 实测 |
|---|---|
| path 律 | verbatim 取自 wire/issuer_feed 条目（/{channel}/a/{slug}/{title-uuid8}）；path_safe="/" |
| 卡形 | content.publish_date UTC 权威+issuer 卡（slug/name/isins/leis/tickers）+subjects（多发行人披露）+properties（lang/tags/type/scopes）+body text+html verbatim |
| miss 双形 | 未知 path=诚实 404→found=false；200 零条目 feed=同 miss（软 404 不装数） |

命令面：

```bash
agentdata company se_mfn_article --path /nir/a/ambu/transactions-under-ambus-share-buyback-program-eccc77cf
```

#### `se_mfn_issuer_feed` — 发行人深档（48/页 offset 翻）

| 判读点 | 实测 |
|---|---|
| 分页律 | 48 条/页 offset 无上限——Ambu p1 2026-11→p2 2025-12 无缝（probe 日）；offset 按 len(entries) 步进走全档 |
| soft-404 | 未知 slug=200 空条目 feed——诚实空回（与 article 的诚实 404 双形分立） |
| slug 律 | MFN 发行人 slug（[a-z0-9-]，ambu 形——非股票代号；wire 条目 author.slug 取） |

命令面：

```bash
agentdata company se_mfn_issuer_feed --slug ambu --offset 48
```

#### `se_mfn_wire` — 全线流（/all/s/{market} 五市）

| 判读点 | 实测 |
|---|---|
| 流段律 | /all/s 301→/all/s/nordic——显式 market 恒骑（nordic/sweden/denmark/finland/norway 闭集） |
| 行形 | 条目携 path/date(UTC)/title/issuer(slug/name/isins/leis/tickers)/subjects/lang/tags/type/scopes/channel——feed 零行情元数据（HTML 页 tooltip 报价不进 JSON 面） |
| 合流叙事 | NewsWeb API egress-blocked 后北欧披露线可收编代表——harvest 侧 MFN 线 SDK 化（wire=新披露雷达、issuer_feed=深档、article=全卡三层） |

命令面：

```bash
agentdata company se_mfn_wire --market sweden
```

修正随批披露（零枚）：本批无 fix-forward——红线泄漏（summaryData sharePriceChange×6+priceNotation）在批内引擎夹具编写时由探针键普查（n09b）抓出、面层剥集当批修毕未出货；curl 通道 kw.pop 律（ask() 重问 wrapper）系 0.3.7x 既有修法、本批首次承重自证。

### 4.55 TMX 加拿大目录+GraphQL 网关族十三面——**批 E21**：CA 纯深化（provider `ca-tmx` 一 provider 两主机——www.tsx.com 目录 JSON 四操作 + app-money.tmx.com Apollo GraphQL 九操作；2026-11-27 探针 tmp/probe-e21/）

批 E21 把 TMX 加拿大交易所族整体封进 SDK（用户裁定 E21=TMX）：faces 309→322、providers 188→189、company 132→145；CA 纯深化、辖区零新增（37 持）。**E10 撤缓正式收官**——tsx.com 2026-11-18 pm 翻 AWS WAF JS 挑战（probe-e10 p2c-p2e 全 UA 矩阵挑战化、E13 2026-11-19 复探仍负）之后，2026-11-23（r542 watch1123）与 2026-11-27 两次出站口全部干净 14/14 200：**门是出站 IP 信誉窗不是头指纹**（换出口即过，头部/栈无关）。**双栈律（nasdaq-nordic 对照面）**：urllib 裸 SDK UA 在两主机全 200（probe-e21 dualstack.py）——无 JA3 门，全部操作默认 urllib，**无 transport="curl" 钉**。GraphQL 契约来自 webpack chunk 考古（extract_gql.py 走出 38 操作全文——introspection 生产关闭 400 明示）。红线有意不进：行情面全数排除（延迟报价/盘口、价格史 OHLCV 1997 起、指数价格史、逐笔经纪名、movers/trending、新闻×2（QuoteMedia/SeekingAlpha 聚合——三方内容）、分析师共识（付费估计品）、cannabis 板、watchlist/alerts 登录族）；公司档案卡**红线剥在 query 层**——getQuoteBySymbol 上游 48 字段卡按 41 字段选集请求，quote 块（price/priceChange/percentChange/volume/openPrice/dayHigh/dayLow/prevClose/close/vwap/weeks52high-low/alpha/averageVolume*/day21|50|200MovingAvg）**从不请求**（词级测试在 test_ca_tmx.py——priceToBook/priceToCashFlow 是保留键，子串匹配会误伤）。探针（tmp/probe-e21/，2026-11-27）：①目录五呼（search tsx/a=140 行 17 多仪器行/tsxv/a、recent 113、delisted 18、suspended tsxv 70）+9 GraphQL（profile 39 活键+2 null、short BUSINESS_DATE 2026-11-25、insider 477 行 23 键、insact 三窗、^TSX 215 成分+keyData、WSH data.quote.data=事件 LIST、filings 10 行 urlToPdf→quotemedia 禁面、dividends 分页、searchInstruments 6 行）；②双栈 dualstack.py 四呼全 200；③38 操作全文 gql_ops.txt。

| 律 | 内容 | 证据级 |
|---|---|---|
| 两主机一 provider 律 | www.tsx.com 目录 JSON（裸 GET）+ app-money.tmx.com Apollo GraphQL（POST JSON）——绝对路径操作（hk_hkex/edgar_xbrl/gb_lse 先例）；Origin https://money.tmx.com + Referer https://money.tmx.com/ 恒骑网关（目录主机不发） | A（dualstack.py） |
| 双栈律 | urllib 裸 UA 两主机全 200——无 JA3 门、无 curl 钉（nasdaq-nordic 对照面）；WAF 窗律：202 挑战复现→upstream_unavailable 传播、换出站口复探勿强攻 | A（dualstack.py 四呼） |
| WAF 窗律 | 2026-11-18 AWS WAF JS 挑战窗口 = 出站 IP 信誉键控（E10 撤缓→2026-11-23 翻案→2026-11-27 复证）——非头指纹非栈指纹 | A（三天三出站口） |
| 目录信封律 | `{last_updated, length, results, isHttpError}`——length 是权威计数、last_updated 是 epoch 普查瞬时（四操作同值=同一次普查快照）；无 results 信封→upstream_unavailable | A |
| 前缀律 | search/{exchange}/{q} 名称 OR 代码前缀双匹配——单字母扫描携 ~10% 纯名称行（HDGE 经名称 "Accelerate…" 入）；宇宙普查按 symbol 去重；行=公司级 {symbol,name,instruments:[…]} 一父多子（.U 美元变体、AB 类股；tsx/a 17/140 多仪器行） | A |
| 事件窗律 | recent/delisted 是滚动 ~12 周窗（探针日 113/18 行）且**无分页**（?page=2 字节级同页）——月度清扫是归档义务、此门无深回填；suspended 是**现存态登记**（仅 name/symbol 无日期——快照非事件流，nasdaq_nordic_trading_halt 的 TMX 对应物） | A |
| GraphQL 信封律 | `{data:{…}}` 成功 / `{errors:[…]}` 失败——errors 信封→upstream_unavailable 携首条 message；introspection 关闭（400 明示） | A |
| 档案红线 query 层律 | 41 字段选集（身份/交易所+行业+市值+PE/股息族+beta/eps/ROE/ROA/负债股本比+股本+描述+联络+员工）——quote 块 20 键词级缺席（**priceToBook/priceToCashFlow 保留**，子串≠词）；RY 实测 39 活键+2 null（marketPlace/sharesESCROW） | A（词级测试） |
| WSH 形状律 | `data.quote.data` 是事件 LIST（event_id/company_id/isin/stock_symbol/event_type EAD·ECC/event_date/**event_status**/event_url/event_name/qmSymbol "RY:CA"）；**event_date MM/DD/YYYY 原样**（美序不改写）——Wall Street Horizon 上游；日程事实非行情 | A |
| 文件仅元数据律 | getCompanyFilings 回 filingDate/description/name/size/urlToPdf——urlToPdf 落 app.quotemedia.com，其 robots（302→static.quotemedia.com 站点设置）`Disallow: /` 白名单不含 /data/——**PDF 内容禁面**（指针值 verbatim 保留、绝不抓取） | A |
| 董监高深度律 | getInsiderTransactions(monthDuration) 控深度——12≈477-496 行、120=4,177 行≈十年（SEDI 上限）；夹取 1..120；聚合视图 getCompanyInsidersActivities 三窗（threeMonths/sixMonths/twelveMonths）per-insider buy/sell 聚合+activitySummary 每期净额 | A |
| 缓存穿线律（E20 缺陷随批修复） | E20 nasdaq_nordic 引擎把 cache/no_cache 收下但没穿进 call_provider——十操作面 TTL 形同虚设永不缓存（mock 测试测不出）；本批两模块全部穿线（test_ca_tmx.py cache-threading law 钉） | B（代码审计） |

#### `ca_tmx_company_profile` — TMX 发行人主档卡（app-money GraphQL getQuoteBySymbol 41 字段选集）

| 判读点 | 实测 |
|---|---|
| 键律 | TMX ticker 形（RY、BIP.UN；大写归一）——GraphQL null→found=false |
| 卡形 | 身份（symbol/name/exchangeName/exShortName/exchangeCode/marketPlace）+行业（sector/industry）+市值（MarketCap/MarketCapAllClasses）+PE/股息族（frequency/yield/amount/currency/ex-date/pay-date/3y/5y）+beta/eps/ROE/ROA/负债股本比+股本（shareOutStanding/totalSharesOutStanding/sharesESCROW）+PB/PCF+描述（long/fulldescription）+联络（website/email/phone/fullAddress）+员工+currency/datatype/issueType/secType/qmdescription |
| 红线 | quote 块 20 键**从不请求**（query 层剥——发出去的 query 里就没有，不是收回后剥） |

命令面：

```bash
agentdata company ca_tmx_company_profile --symbol RY
```

#### `ca_tmx_delisted` — 退市事件窗（www.tsx.com delisted/{exchange}）

| 判读点 | 实测 |
|---|---|
| 行形 | {name, date(epoch), symbol}——探针日 18 行 |
| 窗律 | 滚动 ~12 周、**无分页**（?page 忽略字节级同页）——window_note 随行披露，月度清扫归档 |
| 交易所 | tsx\|tsxv 闭集（--exchange） |

命令面：

```bash
agentdata company ca_tmx_delisted --exchange tsx
```

#### `ca_tmx_directory_search` — 上市目录前缀检索（www.tsx.com search/{exchange}/{q}）

| 判读点 | 实测 |
|---|---|
| 前缀律 | 名称 OR 代码双匹配——单字母扫 ~10% 纯名称行；普查按 symbol 去重 |
| 行形 | 公司级 {symbol, name, instruments:[{symbol,name}]}——tsx/a 140 行 17 多仪器（.U/AB 子仪器） |
| 信封 | last_updated epoch 普查瞬时+length 权威计数随行 |
| 形参 | q 1-40 字符、无路径分隔符；exchange tsx\|tsxv |

命令面：

```bash
agentdata company ca_tmx_directory_search --exchange tsx --q bank
```

#### `ca_tmx_dividends` — 股息史分页（getDividendsForSymbol）

| 判读点 | 实测 |
|---|---|
| 行形 | {exDate, amount, currency, payableDate, declarationDate, recordDate} |
| 分页 | page 1..500/batch 1..100（缺省 1/10）；hasNextPage+pageNumber 随行——翻页走 hasNextPage |
| 锚 | RY page1 batch10：10 行 hasNext=True（probe 日） |

命令面：

```bash
agentdata company ca_tmx_dividends --symbol RY --page 1 --batch 10
```

#### `ca_tmx_filings` — 监管文件登记·仅元数据（getCompanyFilings）

| 判读点 | 实测 |
|---|---|
| 行形 | {filingDate, description, name, size, urlToPdf} |
| 禁面律 | urlToPdf 落 app.quotemedia.com（robots Disallow: / 白名单不含 /data/）——指针 verbatim 保留、PDF 内容绝不抓取 |
| 形参 | limit 1..50（缺省 10）；from_date/to_date API 级透传（上游支持、格式未证——探针只证 symbol+limit） |

命令面：

```bash
agentdata company ca_tmx_filings --symbol RY --limit 10
```

#### `ca_tmx_index_constituents` — 指数成分+keyData（getIndexConstituents+getIndexKeyData 双根）

| 判读点 | 实测 |
|---|---|
| 形参 | 指数符带 ^（^TSX 形闭集校验）——^TSX 215 成分（RY 权重 7.7% probe 日） |
| 双根 | constituents: {symbol, quotedMarketValue, longName, shortName, weight, exShortName, exchange, exLongName} + keyData: {adjMarketCap, avgConstituentMarketCap, numConstituents, top10HoldingsAdjMarketCap, ytdPriceReturn*, peRatio, pbRatio, priceToSales, divYield, pcfRatio}（*ytdPriceReturn 是指数级收益统计卡键、非价格序列——保留） |
| 红线 | 指数价格史不进（getIndexPriceHistory 排除） |

命令面：

```bash
agentdata company ca_tmx_index_constituents --index-symbol ^TSX
```

#### `ca_tmx_insider_activities` — SEDI 聚合视图（getCompanyInsidersActivities）

| 判读点 | 实测 |
|---|---|
| 形 | insiderActivities 三窗（threeMonths/sixMonths/twelveMonths）per-insider buy/sell 聚合（name/trades/shares/sharesHeld/tradeValue）+ activitySummary 每期净额（buyShares/soldShares/netActivity/totalShares/buyTrades/sellTrades/totalTrades） |
| 分工 | 逐笔台账在 ca_tmx_insider_transactions——聚合面做画像、台账面做审计 |

命令面：

```bash
agentdata company ca_tmx_insider_activities --symbol RY
```

#### `ca_tmx_insider_transactions` — SEDI 逐笔台账（getInsiderTransactions）

| 判读点 | 实测 |
|---|---|
| 行形 | 23 键原生行（transactionTypeCode/filer/insiderNumber/filingdate/relationship/securitydesignation/marketvalue…）——SEDI 直通车逐行 |
| 深度律 | month_duration 1..120 夹取——12≈477-496 行、120≈4,177 行≈十年（SEDI 上限）；缺省 12 |
| 载荷 | RY 12 月 477 行（probe 日） |

命令面：

```bash
agentdata company ca_tmx_insider_transactions --symbol RY --month-duration 12
```

#### `ca_tmx_instrument_search` — 跨所仪器解析器（searchInstruments）

| 判读点 | 实测 |
|---|---|
| 行形 | {symbol, name, exchange, instrumentType equity\|etf}——跨所含美国交叉上市（A:US NYE 形） |
| 互补 | 目录检索 CA-only，此面补跨国维度——"bank" 6 行（probe 日） |
| 形参 | keywords 1-80 字符 |

命令面：

```bash
agentdata company ca_tmx_instrument_search --keywords bank
```

#### `ca_tmx_recent_listings` — 新上市事件窗（www.tsx.com recent/{exchange}）

| 判读点 | 实测 |
|---|---|
| 行形 | {name, date(epoch), symbol}——探针日 tsx 113 行 |
| 窗律 | 滚动窗、无分页——月度清扫归档、无深回填 |

命令面：

```bash
agentdata company ca_tmx_recent_listings --exchange tsx
```

#### `ca_tmx_short_interest` — 双周空头持仓（getCompanyShortInterest）

| 判读点 | 实测 |
|---|---|
| 行形 | {QM_TICKER "RY:CA", BUSINESS_DATE, TICKER, SHORT_INTEREST, SHORTINTERESTPCT, DAYSTOCOVER10DAY/30/90} |
| 锚 | RY BUSINESS_DATE 2026-11-25、SHORT_INTEREST 11,960,786（probe 日） |
| miss | GraphQL null→found=false（双周序列小盘稀疏） |

命令面：

```bash
agentdata company ca_tmx_short_interest --symbol RY
```

#### `ca_tmx_suspended` — 停牌现存态登记（www.tsx.com suspended/{exchange}）

| 判读点 | 实测 |
|---|---|
| 行形 | {name, symbol} 仅二键——**无日期**：现存态快照非事件流（nasdaq_nordic_trading_halt 对应物） |
| 量锚 | tsxv 70 行（probe 日） |

命令面：

```bash
agentdata company ca_tmx_suspended --exchange tsxv
```

#### `ca_tmx_wsh_events` — 企业事件日历（getWSHEventData·Wall Street Horizon 源）

| 判读点 | 实测 |
|---|---|
| 形状律 | data.quote.data 是事件 LIST——event_id/company_id/isin/stock_symbol/event_type（EAD 业绩公告·ECC 电话会·CON 状态）/event_date/event_status/event_url/event_name/qmSymbol "RY:CA" |
| 日期律 | event_date MM/DD/YYYY 原样（美序不改写——下游解析自担） |
| join | ISIN 上载——registry join 键；RY 实测 1 事件 EAD 12/03/2026 Confirmed |

命令面：

```bash
agentdata company ca_tmx_wsh_events --symbol RY
```

修正随批披露：①**E20 缓存缺陷修复**——nasdaq_nordic.py 十操作 cache/no_cache 穿线补齐（原收而不传、TTL 形同虚设），se_mfn.py 原本正确未动；②本批 ca_tmx 引擎编写时即穿线（test_ca_tmx.py cache-threading law 钉）。


### 4.56 法兰克福搜索族宇宙+EQS 披露线双 provider 八面——**批 E22**（DE 纯深化：provider `de-bf`——api.boerse-frankfurt.de POST 搜索族四操作 + provider `de-eqs`——www.eqs-news.com 披露线五操作；2026-11-27 探针 tmp/probe-e22/，18/18 live 绿）

批 E22 把法兰克福交易所的公开搜索族宇宙与 EQS Group 披露线整体封进 SDK（用户裁定 E22=DE 深化）：faces 322→330、providers 189→191、company 145→153；**DE 纯深化零新辖——37 辖律保持**。de-bf 是 harvest 侧 15,664 证券宇宙考古（company-mining 仓）之后的 SDK 面封装：**公开壳律**——非搜索数据端点 200 答 2 字节 {} 壳，搜索族是唯一门（price_information/single+equity_key_data α/β=**excluded faces 记录不包装**，行情红线）；**CORS 律（harvest 期定谳本批复验）**——Origin/Referer 绝不发（Spring 栈 403 跨源相似形），诚实 agentdata UA 裸答 200；**红线剥在投影层**——equity 行=身份+keyData+sustainability（overview/performance 不出模块）、ETP 行保基金身份半（AUM/TER/SFDR/mic）。de-eqs 是 26 年披露线的 keyless 封装：**robots 立场**——~128 具名 AI-bot UA 组 Disallow:/ 而 wildcard `User-agent: *` `Allow: /` 治诚实 UA（live 验证；admin-ajax 40 动作 POST 族/charts Bearer 门/租户静态键永不触——keyless 律）；六类目全谱（corporate/ad-hoc §15 WpHG/voting-rights §40/directors-dealings §138/uk-regulatory/other-CMI）。

| 项 | 裁定 | 依据 |
|---|---|---|
| 双 provider 切分 | de-bf（api.boerse-frankfurt.de 四操作：equity_search/etp_search POST+ranking/criteria GET）+ de-eqs（www.eqs-news.com 五操作：search/search_page/article/company_feed/latest 全 GET SSR HTML） | A（一 provider 一主机一礼貌桶；hk_hkex/edgar 先例） |
| CORS 律 | Origin/Referer **绝不发**——transport 缺省不带、模块 extra_headers 恒 None | A（harvest 期 403 定谳+本批 live 复验；test_de_bf 钉 extra_headers None） |
| 行情剥律（红线） | equity 行投影=身份(isin/wkn/slug/name)+keyData+sustainability，overview/performance 两行情块剥；ETP 行 overview 剥五行情键+performance、基金身份半（AUM/TER/SFDR/mic/币）保留；排行成员剥到 {isin,slug,instrumentName} | A（授权商品红线在投影层执行；test_de_bf sorted(row) 钉） |
| 漂移律 | recordsTotal/字典计数逐日动（equity 15,664→14,599、indices 21,499→21,502 四天）——随行 total 携带永不钉；模块源码不带这些数字（docstring 仅记录史） | A（test_de_bf carry-verbatim 钉 999999 直通+缺数 None） |
| 公开壳律 | 非搜索数据端点 200 空 {} 壳→upstream_unavailable；price_information/single+equity_key_data α/β=excluded faces（记录不包装） | A（探针 §壳实测；excluded 清单在研究册） |
| robots 立场（de-eqs） | 具名 AI-bot Disallow:/ 但 wildcard Allow:/ 治诚实 UA；禁面（/wp/、/wp-admin/、/wp-json/、/?s=、/search/、admin-ajax POST 族、charts Bearer、租户静态键）**永不触**；页 2+ 走平 GET /search-results/page/{N}/ | A（robots.txt 活体+live 验证；test_de_eqs ops 路径钉） |
| 表格重载律 | 自营股交易公告=1 干净段落+6 表（47 行 EUR+18 行 GBP 台账+发行人 LEI 卡+ISIN 卡；裸切片 9 表含 3 布局壳）→投影=段落+cell 清洗表格行（台账即数据非拍平文本） | A（Cairn Homes 活体；test_de_eqs tables 钉） |
| 窗律 | company_feed/latest=服务端渲染 30 条窗（data-page-limit=30）只页 1——深页骑禁面 admin-ajax，深档靠随时间扫窗（harvest 侧职务） | A（探针 data-page-limit 活体；window_note 随行） |

#### `de_bf_criteria` — 法兰克福检索标准字典（GET equity_search_criteria_data）

| 项 | 值 |
|---|---|
| 行 | 六节 {countries,indices,regions,sectors,segments,stockExchanges} 各 {originalValue,translations.others}；--section 单节切片 {section,entries,count} |
| 墙 | 一发 1.86MB 大结果——点查用 --section；漂移计数永不钉 |

（实测：indices 21,502 条）

```bash
agentdata company de_bf_criteria --section indices
```

#### `de_bf_equity_universe` — 法兰克福股票宇宙页（POST /v1/search/equity_search）

| 项 | 值 |
|---|---|
| 参数 | offset/limit（1..100）；--index ISIN→body.indices+**同发 stockExchanges:["XFRA"]**（两态行为下皆稳，DAX 40/40） |
| 行 | 身份(isin/wkn/slug/name)+keyData（市值/PE/PB/股息族/EPS 对）+sustainability（esgRiskScore/industryAverage）；overview/performance 剥 |
| 信封 | {rows,total(=recordsTotal 随行),offset,limit,params,_meta}；{} 壳→upstream_unavailable |

（实测：p1 25 行 recordsTotal 14,599——四天前 15,664，漂移律活体）

```bash
agentdata company de_bf_equity_universe --offset 25 --limit 50
```

#### `de_bf_etp_universe` — 法兰克福 ETP 宇宙页（POST /v1/search/v2/etp_search）

| 项 | 值 |
|---|---|
| 行 | instrumentType+身份+keyData（benchmark/issuer/replicationMethod/useOfProfits）+overview 基金半（AUM/TER/SFDR/mic/币）——五行情键+performance 剥 |

（实测：recordsTotal 3,662 漂移中）

```bash
agentdata company de_bf_etp_universe --limit 50
```

#### `de_bf_index_ranking` — 法兰克福指数排行三块（GET ranking_data_of_index）

| 项 | 值 |
|---|---|
| 参数 | --index ISIN（ISO-6166 墙）；--mic 4 字（缺省 XETR）；--limit 1..50 |
| 行 | most_traded/tops/flops 三块成员剥到 {isin,slug,instrumentName}；index_name i18n 包裹 verbatim；as_of=envelope time |

（实测：DAX DE0008469008 三块 40/40/40）

```bash
agentdata company de_bf_index_ranking --index DE0008469008 --mic XETR --limit 10
```

#### `de_eqs_article` — EQS 披露单条全文（/news/{cat}/{slug}/{uuid}_en）

| 项 | 值 |
|---|---|
| 参数 | --url 全匹配 XOR --category/--slug/--uuid 三段（uuid 36 字符墙；company URL 本地拒） |
| 行 | {url,category,published,title,company{slug,uuid,name},isins(noisin 滤+去重),paragraphs,tables,text} |
| 墙 | **切片律**——正文=news-details__content→首个 data-news-sidebar（标记嵌开标签内→最后未闭合 "<" 截断）；**表格重载律**——段落+表格行分离 |

（实测：Cairn Homes 自营股公告 6 表/84 行、LEI 635400DPX6WP2KKDOA83）

```bash
agentdata company de_eqs_article --url https://www.eqs-news.com/news/uk-regulatory/cairn-homes-plc-transaction-in-own-shares/7e17e007-5ef4-43c9-a5c6-8980dbafa29c_en
```

#### `de_eqs_company_feed` — EQS 发行人披露窗（/company/{slug}/news/{uuid}）

| 项 | 值 |
|---|---|
| 参数 | --slug+--uuid（公司 UUID 36 字符墙——坐标来自 search companies 段或 article h1 公司链接） |
| 行 | {slug,company_uuid,rows(同 search 行形),count,page_limit,window_note} |

（实测：sap-se 30/30 满窗）

```bash
agentdata company de_eqs_company_feed --slug sap-se --uuid 5b70fd47-ea7c-11e8-902f-2c44fd856d8c
```

#### `de_eqs_latest` — EQS 首页最新披露窗（/）

| 项 | 值 |
|---|---|
| 行 | {rows,count,page_limit}——六类目全谱活窗；TTL 10min |

（实测：首页 30 条）

```bash
agentdata company de_eqs_latest
```

#### `de_eqs_search` — EQS 披露检索（/search-results/）

| 项 | 值 |
|---|---|
| 参数 | --q（1..80——ISIN/WKN/名/词）；--searchtype 封闭四值 all\|news\|company\|events **本地校验**（错值上游静默降级 all）；--page 1..500（页 1 骑 search 门、2+ 骑平 GET search_page 门） |
| 行 | **锚行律**——<a data-api-type="news"> 带 data-news-url/item/uuid/isin/languages（单引号 JSON dict→values 排序）；内列 date（嵌 div）/news-type（label）/company/headline；companies 段 href 去重；noisin{n}→null |
| miss | 零命中=200 空行诚实空；漂移空页→upstream_unavailable |

（实测：sap 25 行+noisin 行 5；DE0007164600→sap-se 联结；页 2 走通）

```bash
agentdata company de_eqs_search --q sap
```

### RU 俄央行信贷机构册 — 银行间信贷机构全册（ru_cbr_credit_orgs；www.cbr.ru；2026-11-04 验收审计活探 / 2026-11-04 批次研究探）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 查询/分页参数（全册裸 GET `/banking_sector/credit/FullCoList/`） | ❌ **上游无查询面**——一页 HTML（~790KB，1,897 行 × 9 列）整册下发，无翻页无检索 → 本地扫家族 | B（2026-11-04 t1 实测 200 全册；2026-11-04 验收审计复测 全套件 200×2） |
| `№ п/п` | ✅ 收编为 `no`（册内自家行序，照录） | B（2026-11-04 行形实测） |
| `Вид` | ✅ 收编为 `kind`（**1,746 行空 = 万能信贷机构**——册内自家空格约定，保 null 不造词） | B（2026-11-04 行形实测） |
| `Регистрационный номер` | ✅ 收编为 `reg_no` | B（2026-11-04 行形实测） |
| `ОГРН` | ✅ 收编为 `ogrn`（ЕГРЮЛ 连接键；**188 行空**→null） | B（2026-11-04 行形实测） |
| `Наименование` | ✅ 收编为 `name` | B（2026-11-04 行形实测） |
| `Организационно-правовая форма` | ✅ 收编为 `org_form` | B（2026-11-04 行形实测） |
| `Дата регистрации Банком России` | ✅ 收编为 `reg_date`（DD.MM.YYYY verbatim，1989→2026） | B（2026-11-04 行形实测） |
| `Статус лицензии` | ✅ 收编为 `license_status`（**四态 verbatim**：Действующая / Отозванная / Аннулированная / Ликвидация） | B（2026-11-04 census 358/282/2/1,255） |
| `Местонахождение` | ✅ 收编为 `address` | B（2026-11-04 行形实测） |
| 标题戳 `по состоянию на DD.MM.YYYY` | ✅ 收编为 `census.as_of`（册每夜重建，戳随册走） | B（2026-11-04 实测 as-of 04.11.2026） |
| 名称格锚 `/finorg/foinfo/?ogrn=…` | ✅ 收编为 `foinfo_path`（册内 per-entity 详情边） | B（2026-11-04 行形实测） |
| `User-Agent` + 全浏览器文档头组（ext 8 逐请求覆写） | ✅ 收编为通道覆写——**上游是头指纹门不是查询面**：默认 agentdata UA 回 **403 DDoS-Guard JS 挑战桩**（"Checking your browser before accessing"，902 字节，`/.well-known/ddos-guard/js-challenge/`） | B（2026-11-04 验收审计活探：默认 UA 403×2 / 全套件 200×2，1,897 行、as-of 04.11.2026） |
| 挑战页伪 2xx（stub 体） | ❌ 不收编——显式拦为 `upstream_unavailable`（否则 accept:'text' 把桩交给解析器 → 报「0 of 0 行」的假阴性） | B（2026-11-04 验收审计活探） |
| 兄弟导出端点 `/Queries/UniDbQuery/DownloadExcel/123126` | ❌ 不收编——**同机关不同 provider、不同路径树**：本面读 `/banking_sector/` HTML 树，导出面归 legal `ru_cbr_warning`（门按路径树分布，导出面不受影响） | B（2026-11-04 验收审计活探） |
| （上游无查询面）`--name` / `--status` / `--ogrn` | ✅ **全部为本地扫过滤**（上游无对应查询参——不臆造上游名）；`--status` 是 `license_status` 四态的英文闭集翻译面（行内保俄文原文） | B（2026-11-04 `--name "СБЕР"` 活体 8 行命中；2026-11-04 `--name "СБЕР" --status active` 活体 1 行、扫 1,897 行） |

### BR 巴西央行 Olinda OData 册族 — 授权机构/分行/验证域/API 参与目录四面（br_bacen_institutions / br_bacen_branches / br_bacen_domains / br_bacen_dasfn；olinda.bcb.gov.br；2026-11-04）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `$top` | ✅ 面内恒发 `10000`（册大小=拉到多少） | B（2026-11-04 四资源 200 实测） |
| `$skip` | ✅ 面内恒发 `10000`——**仅当首页回满 10,000 才翻第二页**（branches 13,590 = 10,000+3,590；dasfn 10,419 = 10,000+419） | B（2026-11-04 两页拼合实测） |
| `$format` | ✅ 面内恒发 `json` | B（2026-11-04 实测） |
| `%24top`（百分号编码形） | ✅ 收编——urlencode 后 `%24top` 原样过线（transport 路径安全，透传不二次解码） | B（2026-11-04 活探钉） |
| `$inlinecount=allpages` | ❌ **不收编**——本版不支持，回 **HTTP 400**；册大小只能靠拉到多少 | B（2026-11-04 实测 400，册 236 坑族 + 设计卡 §4.23 载） |
| `$count` | ❌ **不收编**——回 **HTTP 403**（禁） | C（册 236 载，**本树未复核**） |
| `?AnoMes=`（query-param 形） | ❌ **不收编**——回 **HTTP 400 URI malformed**（OData 函数必须括号形） | C（册 236 载，**本树未复核**） |
| `IfDataCadastro(AnoMes=…)` | ❌ **不收编**——**全矩阵 HTTP 500「Erro desconhecido」=服务端坏非语法错**（202609/202606/202603/202512/202509/0/202612 × top10000/10/无 top）；IFDATA 面不立面 | C（册 236 载，**本树未复核**） |
| `IfDataValores(AnoMes,TipoInstituicao,Relatorio='…')` | ❌ **不收编**——同上，全矩阵 HTTP 500 | C（册 236 载，**本树未复核**） |
| `ListaDeRelatorio()` | ❌ **不收编**——同一 FunctionImport 族唯一活口（16 报表名目录），IFDATA 面本批不立面（「复活前该面勿再探」） | C（册 236 载，**本树未复核**） |
| `RankingOuvidorias` 服务（`Periodos` / `Relatorios(Ano=…,Periodo=…,TipoPeriodo=…)`） | ❌ **不收编**——活但**冻结**（最新期=2021Q4，序列 2017S1→2021T4 停更）；现役投诉面走 rdrweb（legal `br_bacen_complaints`）；其行键=Ano/Periodo/TipoPeriodo 全词，键错即 400「key value invalid」 | C（册 236 载，**本树未复核**） |
| 路径段 `versao/v1` | ✅ 面内恒发（Olinda 服务真源路径形） | B（2026-11-04 实测） |
| 路径 `/DASFN/v1`（研究册形态） | ❌ **不收编**——回 **HTTP 403**（Olinda 恶构服务路径应答，**非门控**：诚实 UA 零附加头在 versao 路径 200） | B（2026-11-04 实测 403 vs 200，活探钉） |
| `/DASFN/versao/v1/` | ✅ 收编为 dasfn 面真路径 | B（2026-11-04 活探钉） |
| 资源 `SedesBancoComMultCE` / `SedesCooperativas` / `SedesSociedades` / `SedesConsorcios` | ✅ 各收编为 institutions 面一个来源（154/752/704/130 = 1,740 行合一），`--family` = banco\|cooperativa\|sociedade\|consorcio | B（2026-11-04 四族 census 钉） |
| 资源 `DominiosVerificados` | ✅ 收编为 domains 面（1,892 行） | B（2026-11-04 实测） |
| 服务 `Informes_Agencias` + 资源 `Agencias` | ✅ 收编为 branches 面（13,590 行两页） | B（2026-11-04 两页拼合实测） |
| 服务 `DASFN` + 资源 `Recursos` | ✅ 收编为 dasfn 面（10,419 行两页） | B（2026-11-04 两页拼合实测） |
| institutions 列 `CNPJ` / `NOME_INSTITUICAO` / `SEGMENTO` / `E_MAIL` / `SITIO_NA_INTERNET` / `DDD` / `TELEFONE` / `ENDERECO` / `COMPLEMENTO` / `BAIRRO` / `MUNICIPIO` / `MUNICIPIO_IBGE` / `UF` / `CEP` | ✅ 逐列收编（`CNPJ`=**8 位根**——14 位全键在 branches/dasfn 面；join 主档先过此墙） | B（2026-11-04 行形实测） |
| `CARTEIRA_COMERCIAL` / `CLASSE` / `CATEGCOOPSING` / `FILIACAO` / `ASSOCIACAO` | ✅ 逐列收编（banco 带 CARTEIRA_COMERCIAL；cooperativa **无 SEGMENTO** 换这四列——键随资源自家变体，列保 verbatim） | B（2026-11-04 四族键集实测） |
| `CnpjBase` / `CnpjSequencial` / `CnpjDv` | ✅ 收编为 `cnpj_root`/`cnpj_sequencial`/`cnpj_dv` + 行内拼装 `cnpj_full`（14 位=RFB 全库连接键） | B（2026-11-04 行形实测） |
| `NomeIf` / `NomeAgencia` / `CodigoCompe` / `Segmento` / `Posicao` / `DataInicio` | ✅ 逐列收编（COMPE=PIX/TED 清算键，**731 行空**→null；Posicao=面板 as-of 02/11/2026；DataInicio=分行自开日 1949→ dd/mm/yyyy） | B（2026-11-04 实测） |
| 分行面地址块 `Endereco` / `Numero` / `Complemento` / `Bairro` / `Municipio` / `MunicipioIbge` / `UF` / `Cep`（大小写变体） | ✅ 收编为分支地址块 snake 键 | B（2026-11-04 行形实测） |
| `INSTITUICAO_FINANCEIRA` / `DOMINIO` / `TIPO_DE_DOMINIO` / `CODIGO_DO_CONGLOMERADO` / `CONGLOMERADO` / `PROPRIETARIO_DO_DOMINIO` / `CNPJ_NO_REGISTRO_DO_DOMINIO` | ✅ 逐列收编（TIPO 三态 own\|member\|none——**上游错拼「Domínio de intregrante do conglomerado」原样保留**；`CNPJ` 的 **00000000 占位**原样） | B（2026-11-04 实测行键取 `PROPRIETARIO_DO_DOMINIO`/`CNPJ_NO_REGISTRO_DO_DOMINIO`——册 236 另记短形 `PROPRIETARIO_DO_REGISTRO`/`CNPJ_NO_REGISTRO`，本面按实测行键收编） |
| `Api` / `Versao` / `CnpjInstituicao` / `NomeInstituicao` / `Recurso` / `Argumento` / `Situacao` / `URLDados` / `URLConsulta` / `NomeContato` / `EmailContato` | ✅ 逐列收编（`Argumento` 上游把 null 序列化成字面 `"None"`→归一 null；`CnpjInstituicao`=**14 位全键**，异于 Sedes 根；联络格=机构角色地址非个人数据） | B（2026-11-04 四族 Api census 钉 + 离线钉） |
| （上游只有上列 `$` 系与路径段）`--name` / `--family` / `--segmento` / `--uf` / `--cnpj-root` / `--if-name` / `--agency` / `--compe` / `--domain` / `--tipo` / `--conglomerado` / `--cnpj` / `--api` / `--recurso` | ✅ **全部为本地扫过滤**（不臆造上游查询参）；`--limit` 1-100 为本地切片墙 | B（2026-11-04 四资源 200 + 四族 census 钉） |
| （上游其余参数未探） | ❌ **不收编**——本批只探上列参数族；OData 通用查询项（`$filter` / `$select` / `$orderby` / `$expand` / `$apply` 等）**未逐一实测**，不臆造其行为（下游若需筛选语义，须再启探针） | C（点名未探） |

### TR BDDK 授权机构卡册 — 十二类目终身册（tr_bddk_institutions；www.bddk.org.tr；2026-11-04）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 路径段 `{cat_id}`（`/Kurulus/Liste/<id>`） | ✅ 收编为 `--category` 十二 slug 闭集（77 银行 67 / 78 融资租赁 86 / 79 保理 118 / 80 融资 31 / 81 金融控股 3 / 82 资产管理 44 / 83 外资银行代表 36 / 84 银行独立审计 73 / 85 估值 169 / 86 评级 1 / 87 职业协会 3 / 89 储蓄金融 9 = **640 卡**） | B（2026-11-04 十二页全 200 实测） |
| 查询/分页参数 | ❌ **上游无查询面**（每类目服务端渲染整册，无 AJAX 无分页无 key）→ 本地扫家族 | B（2026-11-04 十二页实测） |
| `<button class="detayliGor">` 的 `data-*` 属性组 | ✅ 收编——**卡不在表格里**：页上可见的只有四行联系信息，全量数据在按钮的 data-* 弹窗属性（须先抽按钮再解属性；按 `<tr>` 解析会误判空壳） | B（2026-11-04 实测 640 卡） |
| `data-ad` | ✅ 收编为 `name`（土耳其语变音 verbatim） | B（2026-11-04 行形实测） |
| `data-aciklama` | ✅ 收编为 `description`（公司事件史富矿：更名/并购/牌照转移，带决议号+日期） | B（2026-11-04 实测） |
| `data-eftKodu` | ✅ 收编为 `eft_code`（EFT 路由码=支付连接键；**343 张有**） | B（2026-11-04 census） |
| `data-isFaaliyette` | ✅ 收编为 `active` 布尔（"1"=在营 / "0"=已退出；418 在营 / 222 退出） | B（2026-11-04 census） |
| `data-isDijital` | ✅ 收编为 `digital` 布尔（"(Dijital Banka)" 六家数字银行，其余空） | B（2026-11-04 census） |
| `data-telefon` / `data-faks` | ✅ 收编为 `phone` / `fax`（站点自家版式 verbatim） | B（2026-11-04 行形实测） |
| `data-adres` / `data-webadresi` | ✅ 收编为 `address` / `website` | B（2026-11-04 行形实测） |
| `data-sektordenCikisTarihi` | ✅ 收编为 `exit_date`（dd.mm.yyyy；**"-" 是占位不是值**→null，426 张带占位；8 张退出卡无退出日→诚实 null，不补造） | B（2026-11-04 实测） |
| `data-kurulKarari` | ✅ 收编为 `decision` + 末位数字析 `decision_no`（"01.10.2009 - 3373" 与 "01.09.2022/10318" 两种分隔；**79 张 "-"**→null） | B（2026-11-04 实测） |
| `data-aciklama` 散文里的「N sayılı Kararı」 | ✅ 收编为 `decision_no` 备源（kurulKarari 缺失时回填；158 张有散文、85 张带号） | B（2026-11-04 实测） |
| `data-toggle` / `data-target`（弹窗模态的） | ❌ 不收编（模态壳属性，非卡数据） | B（2026-11-04 行形实测） |
| `"-"` 占位值（`sektordenCikisTarihi` 426 / `kurulKarari` 79 / `aciklama` 2） | ❌ 不作值收编——归一为 null（**不能当日期也不能当 0**；翻车实录：`-` 计成退出 640） | B（2026-11-04 实测） |
| 类目页内分组小标题（Mevduat Bankaları / Kalkınma ve Yatırım Bankaları / Yabancı Bankaların Türkiye Şubeleri） | ❌ 不收编——分组靠可见文本锚，**不在属性里**；面内只保类目级 | B（2026-11-04 实测） |
| 登记号 / MERSIS / 税号 | ❌ **上游卡上不存在**——与 SPK 册只能按名+域名弱 join（诚实弱点，不补造） | B（2026-11-04 实测：卡上无此三键） |
| 根页 `www.bddk.org.tr`（7.7MB 菜单/新闻壳） | ❌ 不收编——枚举 `/Kurulus/Liste/` 族用 root 页 href 索引即可，勿全量解析 | C（册 237 载，**本树未复核**） |
| （上游无查询面）`--name` / `--category` / `--eft` / `--status` | ✅ **全部为本地扫过滤**（`--name` 土耳其语不分大小写折叠 İ/I/ı 归一）；`--limit` 1-100 为本地切片墙 | B（2026-11-04 十二页 640 卡 census 钉：418 在营/222 退出、343 带 EFT、6 数字银行、9 组重名） |

### 4.57 空头/持股垂直八 provider 十二面——**批 E23**（GB/NL/IE/NO/DK/FI/SE/HK 纯深化零新辖——37 辖律保持；七新 provider uk-fca/nl-afm/ie-cbi/no-ssr/fi-finsa/se-fi/hk-sfc + **dk-ft 跨域复用（SDK 首个跨域 id 复用）**；2026-11-27 探针 tmp/probe-e23/，18/18 live 绿）

批 E23 把 EU/UK 空头持仓+大额持股+董监交易的持有人级监管披露族整体封进 SDK（用户裁定 E23=空头/持股垂直）：faces 330→342、providers 191→198、company 153→165。这是「发达经济体上市公司数据做完整」轴的**股东侧合订本**——E17 EDGAR 持仓族（13F/Form 4/13D-G）的大西洋对岸：七个 regulator 各持一份法定公开的持有人级空头册/持股册，EU Short Selling Regulation (EU) 236/2012 + UK SR 2011/1261 的公开披露层，全部 keyless。**dk-ft 是 SDK 首个跨域 provider id 复用**：一主机一礼貌桶铁律压过域纯度——www.finanstilsynet.dk 已在 legal 域持 0.25 rps/burst 2 桶，company 侧月档面直接进同桶（公司模块声明逐字对齐 legal 册的 0.25/2），面名带 ft 段自证血缘。每 provider 的上游法均 2026-11-27 活体探针定谳（probe 脚本+产物 tmp/probe-e23/ 永存）。

| 项 | 裁定 | 依据 |
|---|---|---|
| provider 切分 | uk-fca（www.fca.org.uk 出版面四操作——**区别于 E16 gb_fca 的 api.data.fca.org.uk**：一主机一 provider）+nl-afm（一 export.aspx GUID 四册）+ie-cbi（页+xlsx 对）+no-ssr（OpenAPI v2 双形）+dk-ft（复用 legal 桶）+fi-finsa（DataTables 双 op）+se-fi（SSR 表）+hk-sfc（索引+周档） | A（一 provider 一主机一礼貌桶；gb_fca/hk_hkex 先例） |
| dk-ft 跨域复用 | **SDK 首个跨域 id 复用**——www.finanstilsynet.dk 单主机单桶 0.25/2，company 模块声明逐字；in_sebi/tr_spk 是「同机关跨域双 provider」、dk-ft 是「同桶真复用」 | A（一主机一桶铁律＞域纯度；rate-limits v1.67 dk-ft 行并注） |
| 行情红线 | 全家族无行情面——空头百分比/持股百分比是**监管披露事实**非行情（与 ca_tmx_short_interest 同位），不触 OHLCV/quote 红线 | A（研究红线轴裁定） |
| 个人数据 | 持有人名=监管登记公开信息照录（CLAUDE.md 裁定：公开监管登记的持有人名/董监高名照录） | A |
| 上游法入册 | 每模块 docstring 携带当日活体法（见 mapping 卡+rate-limits v1.67）；漂移计数永不钉 | A（test_flat_0380 离线律钉） |
| TTL 家族 | uk-fca history 1d/aggregated 1h/reportable 7d；nl-afm short 1h/holdings 7d/directors 1d；ie-cbi 1h；no-ssr 1h；dk-ft 页+文件 1d；fi-finsa 1h；se-fi 1h；hk-sfc 索引+文件 1d | A（重发节奏=文件节奏） |

#### `dk_ft_short_positions` — 丹麦金融监局月档空头（www.finanstilsynet.dk）

| 项 | 值 |
|---|---|
| 行 | 9 列按位：持有人/登记号/Issuer/CVR/ISIN/净空头%/日期/状态/报告号；'1,47'→1.47+raw |
| 墙 | **月档律**（theme 页只列最近两 {yyyy-mm} 月档、取最新；-01 聚合诱饵永不匹配）；**四表律**（English 解析/Dansk 回退）；**双 CVR 律**；**索引律**（9 列按位非表头文字） |

（实测：2026-10 档 9,328 行、史回 2012-11-01；provider 复用 legal 桶 0.25/2）

```bash
agentdata company dk_ft_short_positions --offset 0 --limit 50
```

#### `fi_finsa_short_positions` — 芬兰 FIN-FSA 空头册（www.finanssivalvonta.fi）

| 项 | 值 |
|---|---|
| 参数 | --scope current\|all；--offset/--limit（**原生分页律**：→start/length，total=recordsTotal） |
| 墙 | **载荷形状门**——只应答忠实 DataTables 具名列服务端态+X-Requested-With；数字键/裸载荷=HTTP 500；百分值诚实浮点（IE 分数陷阱对照面） |

（实测：current 32+all 11,059 行回 2013）

```bash
agentdata company fi_finsa_short_positions --scope all --offset 0 --limit 50
```

#### `hk_sfc_short_positions` — 香港证监会聚合空头周档（www.sfc.hk）

| 项 | 值 |
|---|---|
| 参数 | --date YYYYMMDD（缺省=最新档）；--offset/--limit；--stock-code 精确滤 |
| 墙 | **robots 路径律**（/-/media/ 放行、页路径大小写敏感 verbatim）；**最新优先律**（取 max 日期 token——last href 是 2012-08-31 最老档）；**确定 URL 律**（?rev= 可省）；**聚合专属律**（HK 持有人级法定保密）；BOM+DD/MM/YYYY+证券代码无前导零 |

（实测：742 周档回 2012-08-31、最新档 1,269 行）

```bash
agentdata company hk_sfc_short_positions --date 20261120 --offset 0 --limit 50
```

#### `ie_cbi_short_positions` — 爱尔兰央行空头册（www.centralbank.ie）

| 项 | 值 |
|---|---|
| 行 | Current+Historical 双 tab 全返；角标形状（A1 标题/B1:G1 表头/行 2 起 B..G）；尾行 'Last Updated:' 戳跳过 |
| 墙 | **sfvrsn 滚动律**（xlsx href token 每次重发滚动 973→977——页恒先抓、全 href 骑文件 op，钉 token=服务陈旧）；**陈旧标题律**（Historical 表内标题仍 'Current'、TAB 名即真相）；**分数单位陷阱**（0.006=0.6%、raw+honest pct 双写）；**序列日期律**；**python 栈律**（curl 0B——urllib 唯一） |

（实测：current 51（当日重发普查 4）+historical 563）

```bash
agentdata company ie_cbi_short_positions
```

#### `nl_afm_directors_dealings` — 荷兰 AFM 董监交易册（www.afm.nl）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit；--issuer 子串滤 |
| 墙 | **GUID 身份律**（四册同一 /export.aspx、GUID 即册身份、缓存键折叠排序参）；**cp1252 分号律**（引号逗号名——stdlib csv reader）；**页脚戳律**（'Datum laatste update' 行→updated_at） |

（实测：9,645 行）

```bash
agentdata company nl_afm_directors_dealings --offset 0 --limit 50
```

#### `nl_afm_short_positions` — 荷兰 AFM 空头册（www.afm.nl）

| 项 | 值 |
|---|---|
| 参数 | --scope actueel\|historie（GUID 对）；--offset/--limit；--holder 子串/--isin 精确（滤先于切片） |
| 墙 | cp1252 分号律+'à' verbatim；**双形律**（csv ISO vs xml US 日期——只走 csv）；robots 只禁 /sitecore（FCA 无查询串律的对照） |

（实测：actueel 735+historie 21,949）

```bash
agentdata company nl_afm_short_positions --scope historie --offset 0 --limit 50
```

#### `nl_afm_substantial_holdings` — 荷兰 AFM 大额持股册（www.afm.nl）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit（默认 50）；--kvk 精确/--issuer 子串 |
| 墙 | 311,091 行×23 列大册——TTL 7d 恒客户端切片；**逗号百分律**（'4,73 %' verbatim 永不浮点化）；Kvk-nr×发行人=join 键 |

（实测：311,091 行×23 列/114MB）

```bash
agentdata company nl_afm_substantial_holdings --offset 0 --limit 50
```

#### `no_ssr_short_positions` — 挪威 SSR 空头册（ssr.finanstilsynet.no）

| 项 | 值 |
|---|---|
| 参数 | --form holders\|aggregate（json 摊平/csv 聚合两操作） |
| 墙 | **spec 路径律**（/api/v2/instruments/export-csv——旧 /api/v2/export-csv 404）；**模式漂移律**（v2 三层嵌套 instrument→events→activePositions）；**24 月滚动窗**（非档案——全史在 FCA/NL 面）；**大小写重复律**；聚合 MM/DD/YYYY verbatim |

（实测：106 instruments/摊平 10,521 行×127 持有人/聚合 3,463 行）

```bash
agentdata company no_ssr_short_positions --form aggregate
```

#### `se_fi_short_positions` — 瑞典 FI.SE 空头册（www.fi.se）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit |
| 墙 | **死路律**——~333 Emittent?id={LEI} href 服务端 404（重平台后、四变体实证）：聚合专属直至 FI.SE 重建（随 bump 重探）；**LEI 格律**（行门 cell[1] [A-Z0-9]{20}）；逗号小数 '0,56 %'→0.56+raw；**fi.se=瑞典 registrar 非芬兰**（fi-finsa 才是芬兰） |

（实测：333 个 LEI）

```bash
agentdata company se_fi_short_positions --offset 0 --limit 50
```

#### `uk_fca_short_aggregated` — 英国 FCA 聚合净空头 CSV 对（www.fca.org.uk）

| 项 | 值 |
|---|---|
| 参数 | --scope current\|historic（两静态文件） |
| 墙 | **无查询串律**（robots Disallow:/*?——面 URL 恒裸静态路径）；**路径双姓律**（CSV 在 documents/、xlsx 在 data/——跨连 404）；**双源滞后律**（CSV 跑在 xlsx 前、近月以 CSV 为威权）；**PS26/5 断代**（historic 起于 2026-05-01）；**BOM 律**；**漂移律**（计数随行） |

（实测：current 431+historic 11,700——四天前 11,190，漂移律活体）

```bash
agentdata company uk_fca_short_aggregated --scope historic
```

#### `uk_fca_short_history` — 英国 FCA 净空头全史 xlsx（www.fca.org.uk）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit（limit 1..10000）；--holder 子串不区分大小写/--isin 精确（滤先于切片） |
| 墙 | **表戳律**——单表表名携带 as-of（'Historic Disclosures 10.07.2026'）：全量重发非追加、戳即 as_of；**双源滞后律**（xlsx 落后聚合 CSV 数月）；Excel 序列日期防御（1899-12-30 纪元）；108,851 行大档切片永不全量回传 |

（实测：108,851 行/602 持有人/921 ISIN/2012-10-31 起——census 漂移律）

```bash
agentdata company uk_fca_short_history --offset 0 --limit 50 --holder marshall
```

#### `uk_fca_short_reportable` — 英国可申报股票清单（www.fca.org.uk）

| 项 | 值 |
|---|---|
| 行 | Share ISIN×公司×加入日×主/其他类——空头禁令豁免宇宙；整列 UK 空头线的宇宙底册锚（FCA 面=「谁在做空」、此面=「什么股票可申报」） |

（实测：1,365 行）

```bash
agentdata company uk_fca_short_reportable
```
### 4.58 TW 双所第一批四 provider 十五面——**批 E24**（**TW 新辖——SDK 第 38 个辖区（37→38）**、首次 TW jurisdiction；四新 provider tw-twse/tw-twse-openapi/tw-tpex-openapi/tw-mops；2026-11-30 探针 tmp/probe-e24/，15/15 live 绿）

批 E24 把台湾双所一网打尽的第一批封进 SDK（用户裁定 E24=TW 双所第一批）：faces 342→357、providers 198→202、company 165→180。这是「发达经济体上市公司数据做完整」轴的东亚合订本——E18 LSE（G7 七/七）、E20 Nasdaq Nordic、E21 TMX、E22 法兰克福+EQS、E23 空头/持股垂直之后，TWSE 上市+TPEx 上柜/兴柜+MOPS 披露网关三线同批，全部 keyless。**transport 扩展 (12) `ssl='relaxed'` 生于此批**——THE SKI-LESS CERT LAW：四 TW 主机（www.twse.com.tw/openapi.twse.com.tw/www.tpex.org.tw/mops.twse.com.tw）证书均缺 Subject Key Identifier，Python OpenSSL 直拒（CERTIFICATE_VERIFY_FAILED）、curl/schannel 裸 GET 能过 www.twse.com.tw 但 MOPS POST 握手 exit 35——urllib + relaxed context（CERT_NONE + check_hostname False，transport.py 模块级单例）是唯一活栈；落地为 provider 声明级 `"ssl": "relaxed"` 旗标，threading `ssl_relaxed=True` 进 `_send` 全调用径（未声明 provider 不受影响——非全局降级）。每 provider 的上游法均 2026-11-30 活体探针定谳（probe 脚本+产物 tmp/probe-e24/ 永存）。

| 项 | 裁定 | 依据 |
|---|---|---|
| provider 切分 | tw-twse（www.twse.com.tw `/rwd/zh` 两操作）+tw-twse-openapi（openapi.twse.com.tw `/v1/opendata` 七操作）+tw-tpex-openapi（www.tpex.org.tw `/openapi/v1` 四操作）+tw-mops（mops.twse.com.tw `/mops/api` 两操作）——一主机一 provider 一礼貌桶（MOPS 域名挂 twse 但物理主机独立故独立桶；gb_lse 三主机先例对照） | A（一主机一桶铁律） |
| ssl='relaxed' | provider 声明级旗标 threading 进 _send；四 TW provider 全声明；测试钉单例+旗标贯通+对照组不受染 | A（无 SKI 证书族 2026-11-30 活体定谳；probe-e24 双栈对照） |
| 行情红线 | MI_QFIIS 外资持股比率+tpex_3insti_qfii 全市场持股册=**监管披露事实**收（E23 空头百分比同位）；三法人买卖超日流=行情红线**不进** | A（研究红线轴裁定） |
| 民國日期 | 逐字携不换算（'115/11/18'、'11510'、出表日期 '1151129'——115=2026）——换算是客户端事 | A（registry 逐字律） |
| 个人数据 | 董监姓名/大股东名/监察人=公开登记照录（CLAUDE.md 裁定） | A |
| X/公发层 | ap03_X=HTML 已探——profiles 只开 listed/public；_X 财报=诚实空模板照收（模板即事实）；TPEx 侧 _X 不存在（裸 _X=404 HTML） | A（探针定谳，不臆测层全集） |
| TTL 家族 | tw-mops search 1d/stream 10m；tw-tpex profiles/director/financials 1d、qfii 4h；tw-twse profiles/director/dividends/financials/major/revenue 1d、universe 4h、delisted/remuneration 7d | A（重发节奏=档节奏；盘中面短 TTL） |

#### `tw_mops_company_search` — MOPS 关键词公司检索（mops.twse.com.tw）

| 项 | 值 |
|---|---|
| 行 | {keyword, groups, server_datetime}——result.companyList 分组+SPA 路由逐字 |
| 墙 | **安全桩周界**——robots.txt 本体即 833B WAF 桩（门非声明）、旧 Struts 树迁 mopsov 已 robots 禁**不碰**、主站只有 /mops/api/* JSON 网关活着且免钥；queryFunction:False 恒送；空 keyword usage_error |

（实测：2330→1 组/1 行 台積電全名）

```bash
agentdata company tw_mops_company_search --keyword 2330
```

#### `tw_mops_material_info_stream` — MOPS 当日重大讯息流·TW 的 TDnet（mops.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --market sii\|otc（缺省 sii）；count=200 恒送 |
| 墙 | **当日律**——t05sr01_1 只答当前交易日无日期参、漏一天永失（收割侧收盘后日档义务）；**明细 404 边界**——行携 url.parameters（serialNumber/companyId/date）仅作 join 键（t05sr01_1_detail 302→/mops/error/404 双探阴）；subject 内嵌 CRLF、evidence 拍平；TTL 10m 盘中面 |

（实测：2026-11-30 盘中 1-3 行、sii/otc 两 marketKind 同态）

```bash
agentdata company tw_mops_material_info_stream --market otc
```

#### `tw_tpex_company_profiles` — 上柜/兴柜公司基本资料册（www.tpex.org.tw）

| 项 | 值 |
|---|---|
| 参数 | --market otc\|emerging（→路径码 O/R）；--offset/--limit 客户端切 |
| 行 | {market, rows, total, offset, limit}——英文外壳（Date/SecuritiesCompanyCode/CompanyName）+中文行项 |
| 墙 | **英文外壳律**；**无参快照律**（民國出表日期 '1151129' 骑行、无史参） |

（实测：899 OTC+377 兴柜）

```bash
agentdata company tw_tpex_company_profiles --market emerging
```

#### `tw_tpex_director_holdings` — 上柜董监持股册（www.tpex.org.tw）

| 项 | 值 |
|---|---|
| 参数 | --market otc\|emerging；--company 客户端滤 |
| 墙 | **滤读英中双壳键**（CompanyName/CompanyAbbreviation/公司名稱/公司代號/SecuritiesCompanyCode——同册两代壳并存）滤后切片；公开登记姓名照录；月档 |

（实测：17,658 OTC+6,947 兴柜；中美晶（5483）双滤=21 行）

```bash
agentdata company tw_tpex_director_holdings --company 中美晶
```

#### `tw_tpex_financials` — 上柜季财报（www.tpex.org.tw）

| 项 | 值 |
|---|---|
| 参数 | --statement income\|balance（→06\|07）+--market otc\|emerging（→O\|U——财报面市场码第三态）+--industry 六码——全进路径 |
| 墙 | **键风格软化律**——ap06 答 Year/Season 而 ap07 答年度/季別（同一对细胞）、逐字携不臆测；**市场码律**——_X 公发层只在 TWSE host（裸 _X 此处=404 HTML）；**行恒等律** 06/07 同产业行数恒等=交叉锚不钉数 |

（实测：ci 892+892 OTC、48 兴柜）

```bash
agentdata company tw_tpex_financials --statement balance --industry bd
```

#### `tw_tpex_foreign_holdings` — 外资及陆资持股全市场排行（www.tpex.org.tw）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit 客户端切（无参面） |
| 墙 | **全市场 900 行 STOCK 册**——www 面 top-400 截断的对照面；**两所默认相反律**（TPEx 省 cate=全、TWSE 必须 ALLBUT0999）；买卖超交易流兄弟面=行情红线不进 |

（实测：900 行、Rank 1=82.5%）

```bash
agentdata company tw_tpex_foreign_holdings --limit 5
```

#### `tw_twse_company_profiles` — 上市公司基本资料册（openapi.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --layer listed\|public（→L/P）；--offset/--limit |
| 行 | {layer, rows, total, offset, limit}——8 位營利事業統一編號=FIA 税籍册 join 脊柱 |
| 墙 | **X 唯财报律**——ap03_X=HTML 页已探、profiles 只开 listed/public；中文键原生（TPEx 英文壳对照）；**无参快照律** |

（实测：1,098 L+301 P）

```bash
agentdata company tw_twse_company_profiles --layer public
```

#### `tw_twse_delisted` — 终止上市 25 年全史（www.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --start/--end YYYYMMDD（默认 20010101..20261231）；--offset/--limit |
| 墙 | **民國日期逐字不换算**（'115/11/18'）；**双形漂移律**（tables[].data 旧形或顶层 data 新形皆收）；robots 允 /rwd/zh |

（实测：266 行 2001-2026、民國 90/01/20 最早）

```bash
agentdata company tw_twse_delisted --start 20200101 --end 20261130
```

#### `tw_twse_director_holdings` — 上市董监持股册（openapi.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --company 客户端滤（子串/代号） |
| 墙 | **尾随空格键律**——'選任時持股 ' 带尾空格、键一律 strip 后成形；設質股數列=质押面；公开登记姓名照录；月档（資料年月 '11510'） |

（实测：27,501 行/10.4MB；2330=42 行）

```bash
agentdata company tw_twse_director_holdings --company 2330
```

#### `tw_twse_dividends` — 股利分派册（openapi.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --company 客户端滤 |
| 行 | 股利年度/期别/董事会与股东会决议日期+每笔现金/股票配息行携決議（擬議）進度状态 |

（实测：1,280 行；2330=4 行）

```bash
agentdata company tw_twse_dividends --company 2330
```

#### `tw_twse_financials` — 上市季财报（openapi.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --statement（→06\|07）+--layer listed\|public（→L\|X）+--industry 六码——全进路径 |
| 墙 | **路径码律**；X=公发层现为诚实空模板（一行全白）照收；**无参快照律**=只有最新季无史参（民國骑行）；行恒等律 1,053+1,053 ci 交叉锚；全中文报表行项+千分位数字串逐字 |

（实测：ci 1,053+1,053）

```bash
agentdata company tw_twse_financials --statement balance --layer public
```

#### `tw_twse_listed_universe` — 上市宇宙+外资持股（www.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --date YYYYMMDD 可选（缺省=当前交易日）；response=json+selectType=ALLBUT0999 恒送；--offset/--limit |
| 行 | {rows, total, offset, limit, stat, title, columns, params}——證券代號+名稱+ISIN+發行股數+全體外資及陸資持股比率一发全谱 |
| 墙 | **ALLBUT0999 诱饵律**——selectType=ALL=stat OK 零行非错误；**双形漂移律**；**当日窗律**——台北 ~14:00 前空=诚实空非失败；千分位数字串逐字 |

（实测：1,375 行×12 列、session 20261127）

```bash
agentdata company tw_twse_listed_universe --date 20261127
```

#### `tw_twse_major_shareholders` — 大股东（>10%）名册（openapi.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --company 客户端滤 |
| 墙 | **纯名录册**——上游无股数、每公司 >10% 持有者逐名照录（登记事实）；0 行=诚实零（台积电无单一 >10% 持有人） |

（实测：1,072 行；2330=0 行诚实零）

```bash
agentdata company tw_twse_major_shareholders --company 2330
```

#### `tw_twse_monthly_revenue` — 月营收披露（openapi.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --company 客户端滤（子串/代号） |
| 行 | 当月/上月/去年同月营收+MoM/YoY 百分比；最新月快照（資料年月 民國 '11510' 骑行） |

（实测：1,091 行；2330=1 行）

```bash
agentdata company tw_twse_monthly_revenue --company 2330
```

#### `tw_twse_remuneration` — 董监酬金四表（openapi.twse.com.tw）

| 项 | 值 |
|---|---|
| 参数 | --table director\|supervisor\|director_combined\|supervisor_combined（→A\|B\|C\|D 进路径；缺省 director_combined） |
| 墙 | **ap29 陷阱律**——裸无后缀路径=200 HTML 非 JSON、只四后缀表真；公司级聚合无个人名；年档 TTL 7d |

（实测：A=980 董事/B=1 监察人（2019 公司法改制后监察人制已绝、聯嘉投控独存）/C=998 真总额（双帽者 ~2.2 倍）/D=1）

```bash
agentdata company tw_twse_remuneration --table director
```

### 4.59 SGX 交易所数据族单 provider 六面——**批 E25**（SG 纯深化零新辖（38 held）；一新 provider sg-sgx（api.sgx.com 纯 GET 免钥）；2026-11-30 探针 tmp/probe-e25/，6/6 live 绿）

批 E25 把新加坡交易所（SGX）的公开数据面收进 SDK（「发达经济体上市公司数据做完整」轴的东南亚合订本——E18 LSE、E20 Nasdaq Nordic、E21 TMX、E22 法兰克福+EQS、E23 空头/持股、E24 TW 双所之后）：faces 357→363、providers 202→203、company 180→186。api.sgx.com 一主机纯 GET 免钥（无需 Origin 头）；robots 姿态——api.sgx.com 的 robots.txt 答 HTTP 403（无声明，按开放面处理）；**api2.sgx.com 的 robots Disallow:/ ——绝不碰，SDK 无任何路由解析到它**。五条批律当庭实测入册（每条都有对照探针）：META-LIE 律（securities 的 meta.totalItems 说 1 而数组是真相）、ENVELOPE-DRIFT 律（11-20 平铺 ↔ 11-30 嵌套两形都收）、DEAD-PARAM 律（服务端过滤参数答原册不滤——一切过滤本地）、PAGE-START=0 基页号律（pagestart 是 0 基页号非行偏移——pagestart=250&pagesize=250 答空实测）、PAGE-CAP 律（corpinfo/corpact/circulars 帽 250、finrep 尊至 1000）。**红线**：securities/v1.1 是上游 53 字段行情面板——投影身份核八字段，b/bv/s/sv/o/h/l/c/p/v/vl/change_vs_pc*/trading_time 全不出。TASE（IL）活门搁置：api.tase.co.il 全通道 Incapsula 403（§5 有档）；结构权证册探测日 0 行弃。

#### `sg_sgx_securities` — 证券注册表·身份核投影（api.sgx.com securities/v1.1）

| 项 | 值 |
|---|---|
| 参数 | --type/--market/--company 全本地滤（上游零参数单发）；--offset/--limit 本地切片 |
| 墙 | **META-LIE 律**——meta.totalItems 说 1 而数组是真相（1,351 行×14 器类×53 字段探测日）；**ENVELOPE-DRIFT 律**——11-20 平铺单列、11-30 {meta,data:{prices:[…]}} 两形都收；**红线投影律**——45/53 字段是行情面板，只出身份核八字段（nc/n/issuer-name/m/sc/cur/type/ls）；ls P=在市、S=停牌候选旗（26 行，上游语义自证有限、逐字携） |

（实测：566 stocks（LVR 17LIVE GROUP 首行/AZG 8Telecom/1Y1 9R）；totalItems=1 而数组 1,351 行当庭对照；tmp/probe-e25/）

```bash
agentdata company sg_sgx_securities --type stocks --limit 3
```

#### `sg_sgx_companies` — 发行人档案册（api.sgx.com corporateinformation/v1.0）

| 项 | 值 |
|---|---|
| 参数 | --company（companyName/ibmCode 含滤——全册逐页走完再滤再切）；--offset/--limit 定址整册 |
| 墙 | **PAGE-START=0 基页号律**——pagestart 是 0 基页号非行偏移（pagestart=250&pagesize=250 答空——实测）；页帽 250；731 发行人 3 页走完；listedDate 原样字符串（'20 September 1999 on SGX Mainboard'）；registeredOffice 四行照录（含尾行空白） |

（实测：--company DBS → 1 行（ibmCode 1L01、incorporatedOn 19990309、background 发行人自述多段全文）；fetched_pages 3；tmp/probe-e25/）

```bash
agentdata company sg_sgx_companies --company DBS
```

#### `sg_sgx_market_metadata` — 代码桥册（api.sgx.com marketmetadata/v2）

| 项 | 值 |
|---|---|
| 参数 | --company（issuerName/stockCode/ibmCode/chineseName 含滤）/--has-isin/--asset-class（精确折叠）全本地滤 |
| 墙 | **诚实计数律**——totalItems=行数（securities 谎言的反照）；单发 ~8.6MB 缓 24h；20 字段 verbatim 大多为 null（assetClass/ETF 描述符只在对应行活）；行无行情字段（元数据非行情——不在红线）；chineseName 官方中文名照录 |

（实测：19,325 行单发（19,256 ISIN-bearing 11-20 探针）；WILLAS-ARRAY BDR↔1BF7↔BMG9643L1349 威雅利电子；tmp/probe-e25/）

```bash
agentdata company sg_sgx_market_metadata --company WILLAS-ARRAY --limit 2
```

#### `sg_sgx_financial_reports` — 财报文档索引（api.sgx.com financialreports/v1.0）

| 项 | 值 |
|---|---|
| 参数 | --page（1 基映射 pagestart=page-1 服务端真翻页）+ --limit（尊至 1000）；--company 只滤已取页 |
| 墙 | **页帽例外册**——pagesize 尊至 1000（13,728 件 14 页走完；其余三册钳 250）；url=links.sgx.com 指针携绝不 fetch（ca_tmx filings 先例）；跨境发行人骑册（FNMA 实证在页）；行含上游簿记字段（createdBy SHAREPOINT\\system）照录；documentDate epoch ms UTC 逐字不换算 |

（实测：page 2 @5 → 13,728 total/2,746 pages；FNMA Disclosure Statement ×5 同页；tmp/probe-e25/）

```bash
agentdata company sg_sgx_financial_reports --page 2 --limit 5
```

#### `sg_sgx_corporate_actions` — 公司行动事件册（api.sgx.com corporateactions/v1.0）

| 项 | 值 |
|---|---|
| 参数 | --page 1 基 + --limit 1-250 服务端翻页；--company/--annc-type 只滤已取页（本地） |
| 墙 | **DEAD-PARAM 律本尊**——anncType/companyName 作服务端参数答原册不滤（荒诞参数/貌似过滤/裸问三答字节相似——实测对照）；页帽 250（讨 1000 予 250）；particulars 带率额（'Rate: SGD 0.01  Per Security'）；exDate/datePaid/recDate/dateAnnc 四 epoch 逐字；anncType 自由值列（首页 250 行见 6 值：INTEREST 103/DIVIDEND 76/ENTITLEMENT 41/XOTHERSX 23/RIGHTS 6/OFFER 1） |

（实测：40,423 事件/13,475 页@3；LHN LIMITED Rate: SGD 0.01 Per Security exDate 1802966400000 id 2295334；tmp/probe-e25/）

```bash
agentdata company sg_sgx_corporate_actions --annc-type DIVIDEND --limit 3
```

#### `sg_sgx_circulars` — 通函文档索引（api.sgx.com circulars/v1.0）

| 项 | 值 |
|---|---|
| 参数 | --page 1 基 + --limit 1-250 服务端翻页；--company 只滤已取页 |
| 墙 | 页帽 250；**行无 url 字段**——evidence url 是上游问句指针（faces.py 理由串声称 url 的失真由 capture 当庭揭出、发稿前修）；重复行上游常态（MACQUARIE Call Warrants 同日两 id 58698/58699 照录不叠）；subject 全文标题；documentDate epoch ms 逐字 |

（实测：25,363 件/8,455 页@3；CDC DATA CENTRES €5,000,000,000 SECURED EURO MEDIUM TERM NOTE PROGRAMME id 58700；tmp/probe-e25/）

```bash
agentdata company sg_sgx_circulars --limit 3
```

### 4.60 LuxSE 交易所宇宙族单 provider 六面——**批 E26**（**LU 新辖——SDK 第 39 个辖区（38→39）**、首次 LU jurisdiction；一新 provider lu-luxse（www.luxse.com keyless Next.js SSR——无 REST 无 auth 面，全走服务端渲染页+公开 sitemap 族）；2026-11-30 探针 tmp/probe-e26/，6/6 live 绿）

批 E26 把卢森堡证券交易所（LuxSE）收进 SDK（交易所宇宙轴的又一家欧洲所——E18 LSE、E20 Nasdaq Nordic、E21 TMX、E22 法兰克福+EQS、E25 SGX 之后；卢森堡=欧洲债券上市重镇，306,439 证券页主档以债券/计划为绝对主体）：faces 363→369、providers 203→204、company 186→192。一主机 www.luxse.com 免钥；robots 姿态——robots.txt 答 200 仅禁 `/pdf-viewer/` 与 `/api/editing/`，sitemap 族与 issuer/security 页全开、零争议路径。五条批律当庭实测入册：**SITEMAP-IS-THE-UNIVERSE 律**（/sitemapIndex.xml 枚举 /sitemap/{FAM}/{N}.xml 四业务族 INDICE/ISSUER/PROGRAMME/SECURITY，第 20 条 siteplan.xml 非业务族——siteplan 是站点导航；运行时永不 fetch 索引本身）、**PAGE-N-IS-ZERO-BASED 律**（SECURITY 段 0 基——SDK --page 1 基映射 wire page-1；上游每页帽 20,000 locs，total 按页计不并走——16 发 ~38MB 客户端逐发）、**LD+JSON 律**（详情页唯一 luxse-structured-data 块的 @graph 载全卡——裸 script 标签即载荷，RSC flight 是备不是门；无 @graph 时裸节点直取，有 @graph 时全图合并）、**SLUG 照录律**（上游 camelCase 压缩 slug——GoldmaSachIntBk/BNPParibasIssu——照录绝不重推 squeeze 算法，gb_lse RNS slug 律本族）、**LEI 桥**（发行人 Organization 携 leiCode+address.addressCountry——ISIN↔issuer-ID↔LEI↔国家免费接 GLEIF）。诚实失败双律入册：honest 404（notFound 404→found=false 不重试）+200-无卡降级律（空首读 no-cache 重问一次再判，gb_lse 降级律）。**红线**：INDICE 43 页是指数点位/涨跌行情面——SDK 只枚举身份（loc/lastmod/族），点位/涨跌/trading 数据不出；详情卡身份+披露指针无价（url 指针携不 fetch）。ATHEX（GR）同批候选搁置：json_data_files 族改版后 soft-404（§5 有档）。

> **0.3.113 墙前移（四面同改：indices / issuers / programmes / securities）**：offset 与 limit 原先只在切片函数里判——也就是在站点地图下载**之后**；`--limit 0` 这类非法值会先把整张族页拉下来（ISSUER 族约 1MB）再回 usage_error。现与 `--isin` 同规矩（模块自己的注释：fail fast, before any wire call）：联网之前判定，非法值零联网。发现经过：批 E26 的 `test_slice_law` 第三个调用落在 mock 块外，每跑一次套件就真下载一次ISSUER 族页，2026-12-16 那次下载半途中断（裸 IncompleteRead，见传输层**截断体律**）才现形——调用已收回 mock并钉零联网（`test_flat_0383::test_walls_first` 覆盖四面）。

#### `lu_luxse_indices` — 指数页枚举（www.luxse.com /sitemap/INDICE/0.xml）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit 本地切片（单发答全册） |
| 墙 | **SITEMAP-IS-THE-UNIVERSE 律本尊**——/sitemapIndex.xml 枚举 /sitemap/{FAM}/{N}.xml 四业务族（INDICE/ISSUER/PROGRAMME/SECURITY），第 20 条 siteplan.xml 非业务族（站点导航）；单页族一发答全册（探测日 43 行）；行=loc+lastmod+changefreq 照录；**红线**——loc 指向 /market-overview/luxse-index/{id} 点位/涨跌行情页，SDK 只枚举不 fetch 页面 |

（实测：43 行；loc 样本 …/luxse-index/43/45/46/68/69；tmp/probe-e26/）

```bash
agentdata company lu_luxse_indices --limit 5
```

#### `lu_luxse_issuers` — 发行人册枚举（www.luxse.com /sitemap/ISSUER/0.xml）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit 本地切片（整册单页一发） |
| 墙 | **整册单页律**——ISSUER 族单页答全册（探测日 6,342 发行人页 ~957KB——大页不分裂）；行=(slug, issuer_id) 键入 issuer_detail（/issuer/{slug}/{id} loc 解析）；空首读=瞬态 no-cache 重问一次再判（降级律本面） |

（实测：6,342 行 ~957KB；样本 GoldmaSachIntBk/71091、CreditSuisseAG/37812、BNPParibasIssu/48266；tmp/probe-e26/）

```bash
agentdata company lu_luxse_issuers --limit 5
```

#### `lu_luxse_programmes` — 债券发行计划册枚举（www.luxse.com /sitemap/PROGRAMME/0.xml）

| 项 | 值 |
|---|---|
| 参数 | --offset/--limit 本地切片（整册单页一发） |
| 墙 | 整册单页律本面（探测日 2,020 计划页）；计划页组 bond securities——security_detail 的 isRelatedTo 引用 programme id，(programme_id, name) 卡在证券卡图内解析（计划页本身不另立详情面）；loc 形 /programme/{slug}/{id}（Programme-Romania 形照录） |

（实测：2,020 行；样本 Programme-Romania/13811、Programme-NatlBkGreece/12449、Programme-MorganStanleyCo/14230；tmp/probe-e26/）

```bash
agentdata company lu_luxse_programmes --limit 5
```

#### `lu_luxse_securities` — 证券册枚举（www.luxse.com /sitemap/SECURITY/{page}.xml）

| 项 | 值 |
|---|---|
| 参数 | --page（1 基映射 wire page-1，本地帽 1000）+ --isin（取页后本地精确滤，fail-fast 预检先于线上）+ --offset/--limit 本地切片 |
| 墙 | **PAGE-N-IS-ZERO-BASED 律本尊**——上游段 0 基（/sitemap/SECURITY/0.xml 起），--page 1 基映射 page-1（sg_datagovsg 先例）；**total 按页计律**——每页帽 20,000 locs，探测日 16 页×20,000+尾 6,439=306,439，全册行走 16 发客户端逐发不并走（~38MB/扫）；越尾页上游 404 诚实空 |

（实测：306,439 locs/16 页；page 1 首行 XS3309321639/507279；--isin FI4000549308 骑 wire 段 1（--page 2）命中；tmp/probe-e26/）

```bash
agentdata company lu_luxse_securities --page 2 --isin FI4000549308
```

#### `lu_luxse_issuer_detail` — 发行人详情卡（www.luxse.com /issuer/{slug}/{issuer_id}）

| 项 | 值 |
|---|---|
| 参数 | --slug（上游 camelCase 压缩串照录）+ --issuer-id（数字 id）；fail-fast 预检先于线上 |
| 墙 | **LD+JSON 律**——页内唯一 luxse-structured-data 块的 @graph 载全卡，Organization #issuer-{id} 取卡（无 @graph 时裸节点直取）；**SLUG 照录律**——GoldmaSachIntBk/BNPParibasIssu 形 camelCase 压缩串照录绝不重推（squeeze 算法机器位不进名）；**LEI 桥**——Organization 携 leiCode+address.addressCountry（ISIN↔issuer-ID↔LEI↔国家免费接 GLEIF）；honest 404（notFound 404→found=false 不重试）+200-无卡降级律（空首读 no-cache 重问一次，gb_lse 降级律） |

（实测：GoldmaSachIntBk/71091 → GOLDMAN SACHS INTERNATIONAL BANK 全卡——LEI N9FYJ29MC81JI74MJE92、addressCountry GB；tmp/probe-e26/）

```bash
agentdata company lu_luxse_issuer_detail --slug GoldmaSachIntBk --issuer-id 71091
```

#### `lu_luxse_security_detail` — 证券详情卡（www.luxse.com /security/{isin}/{security_id}）

| 项 | 值 |
|---|---|
| 参数 | --isin（ISO 6166 校验本地拒）+ --security-id（数字 id）；fail-fast 预检先于线上 |
| 墙 | **LD+JSON 律**——FinancialProduct 节点按 ISIN+'LuxSE security ID' 双 identifier 键匹配（上游 schema.org profile 自家 propertyID 原文）；provider[]/isRelatedTo 图内解析成 issuers[]/programme（图引用不外发）；**found=false 三路诚实律**——honest 404/200-无卡（降级重问一次后仍无）/双键错配皆 found=false 不伪造；**红线**——身份+披露指针无价（url 指针携不 fetch） |

（实测：XS3309321639/507279 → 'BNPParibasIssu 04/04/2029 Veolia Environnement'——issuer BNP PARIBAS ISSUANCE BV（LEI 7245009UXRIGIRYOBR48/NL）×计划 14292 'Base Prospectus for the issue of CERTIFICATES issued under the Note, Warrant and Certificate Programme (Exempt CERTIFICATES excluded)'；tmp/probe-e26/）

```bash
agentdata company lu_luxse_security_detail --isin XS3309321639 --security-id 507279
```

### 4.61 US SEC 季档双面——全索引 13F 名册 + DERA 财报表集（批 E27 前半，2026-12-03，agentdata 0.3.85）

批记：`us_sec_13f_filings`（provider `edgar_fullindex`）+ `us_sec_financial_statements`（provider `edgar_fsds`）同批上线——www.sec.gov 主机桶第五、第六员（5/5 桶内匀速，UA 必带）。369→373 面、204→207 provider、company 192→194；US 纯深化零新辖（39 辖不动），全 keyless。探针 2026-12-03 tmp/probe-e27-compose/（e27live1.mjs 206 Range+magic、e27live2.mjs 解压头、dbg_fullindex.py 全量解析）+ 离线钉 tests/test_flat_0385.py（31 钉）。

三层分工：本批名册面答「谁在本季申报了什么表型」（全索引 form.gz）；事实面答「申报件里有什么数字」（DERA FS sets）；13F 持仓本体在 `us_sec_13f_holdings`（逐 CIK infotable）——名册/事实/持仓各司其职。

#### `us_sec_13f_filings` — EDGAR 全索引季档 13F 名册（辖域 US；www.sec.gov /Archives/edgar/full-index/{Y}/QTR{n}/form.gz；TTL 24h）

| 判读点 | 裁定 | 证据级 |
| --- | --- | --- |
| 形 | 一季一 ~4.8MB gz、47.2MB 解压、302,570 行（2026q3 实测）、297 表型 | A（实测） |
| PREAMBLE 律 | 解析锚 "Form Type … File Name" 列头行，绝不数行数——前言长度漂移动不了数据窗 | A（解压头钉） |
| 双分隔律+右锚剥律 | 现行档 SPACE-ALIGNED 零管道（2026q3 与 2010q3 两端实测皆零管道符）；行从刚性右尾剥：path（无空格 .txt 收尾）← ISO 日期 ← 数字 CIK；LABELS-DON'T-BOUND——列头标签不框数据列、长公司名溢出右移（列位切割与 2+ 空格切都毁名，唯右锚剥保全）；公司名 verbatim（内部双空格/数字全保）；管道五段为防御分支保留 | A（实测两端） |
| 空季守门 | 锚在而两分支零行 → upstream_unavailable 拒答空季——本批活体近失：分隔假设错时曾静默答空季（0 行 ≠ 没数据） | A（实测翻案） |
| 族前缀律 | --form 13F=四员族一发（13F-HR/13F-HR/A/13F-NT/13F-NT/A），精确成员收窄；13F-NT=零持仓活动信号（机构位置报告而无持仓——季对季差分读作账户重组、仓位清零） | A（实测 9442/406/1949/15） |
| 名册/持仓分工 | 本面=谁申报了：一行一 accession，accession=档径文件名去 .txt、url=www.sec.gov/{path} 绝对化、path 原样随行；持仓本体在 us_sec_13f_holdings | A |
| 全季普查 | form_counts 全表型计数随行回送（一趟扫、全季构成免费）、scanned_rows 诚实 | A（实测 297 表型） |
| 无地板律 | 季档回溯 1990 年代中，真首季不本地钉——更早季=upstream 404 诚实 | A |
| TTL | 24h——闭季冻结，但当季 form.gz 全季生长 | A |
| 匀速 | 5/5 桶（www.sec.gov 族第六员），UA 必带 | A |

命令面：

```bash
agentdata company us_sec_13f_filings --quarter 2026q3 --limit 5
agentdata company us_sec_13f_filings --quarter 2026q3 --form 13F-NT --limit 5
agentdata company us_sec_13f_filings --quarter 2010q3 --cik 1436866
```

（实测：2026q3 全季 302,570 行/13F 族 11,812（9,442 HR+406 HR/A+1,949 NT+15 NT/A）；2010q3 存档季 203,929 行/13F 族 4,382——两端皆右锚剥律绿；tmp/probe-e27-compose/）

#### `us_sec_financial_statements` — DERA 财报表集季档（辖域 US；www.sec.gov /files/dera/data/financial-statement-data-sets/{Y}q{N}.zip；TTL 7d）

| 判读点 | 裁定 | 证据级 |
| --- | --- | --- |
| 形 | 一季一 ~65MB zip（206 Range 已验）；**NOT /Archives/edgar/data/**——该主机径不供此 bulk；sub.txt 申报人名册（表头驱动 12 字投影：adsh/cik/name/sic/countryba/st/cityba/period/form/fp/fy/filed）+ num.txt 事实行（8 列） | A（实测） |
| 双模律 | 名册模（默认）答全季申报人行；--cik 切事实模（num.txt 按 CIK 收窄+--tag/--form 过滤） | A（实测两模） |
| CIK JOIN 律 | num 无 cik 列——事实 join adsh→sub、cik 零剥离比较 | A（实测 48 行） |
| 季窗律 | fp/fy 是申报件自家财年标签——事实期间只读 ddate/period，绝不拿 fp/fy 当期间；2009q1 地板、更早本地 usage_error | A |
| 流式律 | num ~390 万行×8 列逐行流过（zipfile.open+TextIOWrapper latin-1）绝不整载；facts_truncated/num_rows_scanned 诚实回显 | A（实测 3,905,397 行扫到尾） |
| 诚实零 | 标签错=0 行如实答（Apple 320193 tag Revenues=0 行、tag RevenueFromContractWithCustomerExcludingAssessedTax=48 行）——零命中≠没数据，判读先查标签 | A（实测） |
| TTL | 7d——发布季档=冻结史 | A |
| 匀速 | 5/5 桶（www.sec.gov 族第五员），UA 必带 | A |

命令面：

```bash
agentdata company us_sec_financial_statements --quarter 2026q3 --form 10-K --limit 5
agentdata company us_sec_financial_statements --quarter 2026q3 --cik 320193 --tag Revenues --limit 5
```

（实测：2026q3 sub 6,516 申报人行、10-K 344；事实模 CIK 320193 一申报件、num 流扫 3,905,397 行到尾；tmp/probe-e27-compose/）

### 4.62 US CMS Open Payments 阳光法案册（批 E30，2026-12-07，agentdata 0.3.92）

批记：`open_payments`（provider `open_payments` 新桶）上线——US 药企/器械商对医生与教学医院的支付与持股披露册（Affordable Care Act §6002 阳光法案，CMS 运营）。389→391 面、218→219 provider、company 194→195；US 纯深化零新辖（39 辖不动），全 keyless。**公司视角先行**（开放议题3①裁定：具名自然人面板不立面，个人只进 payload 行）；探针 2026-12-07 tmp/probe-wrap-e30/（DCAT 目录 74 数据集实捕 + 双 CSV 全量落档）。

三模分工：kind=catalog 答「册里有什么」（74 数据集族读）；kind=summary 答公司面板（BY_AMGPO 聚合文件——0.8MB 小档可面载）；kind=ownership 答医生-药企持股反向道（OWNRSHP 1.0MB 小档，**必须带 payer 过滤**——无过滤即 usage_error，公司键控裁定）；9.2GB General/897MB Research 逐笔明细**诚实记档不立面**（收割线语义，catalog 模留 url 指针）。

#### `open_payments` — CMS 阳光法案三模面（辖域 US；openpaymentsdata.cms.gov /data.json + download.cms.gov 档；TTL 24h）

| 判读点 | 裁定 | 证据级 |
| --- | --- | --- |
| 形 | DCAT-US 3.0 data.json 74 数据集；版本目录**月滚**（P06302026_06032026 形）绝不硬编码——一律经 catalog 解析（ca_osb 季滚族律）；下载落在 download.cms.gov 第二主机（extension-10 绝对 URL op，catalog-host→download-host 分裂照录） | A（实测） |
| COMPANY-VIEW 律 | 开放议题3①：具名医生面板不立面——个人只作为 payload 行出现；summary 模按 AMGPO（药企/教学医院聚合主体）键控聚合；ownership 模**必须** --payer-id/--payer 二选一过滤，无过滤本地 usage_error 拒答（公司键控，不供全库医生普查） | A（裁定+实现） |
| BULK-SCALE HONESTY | General 逐笔 9.2GB / Research 897MB（2025 档实测）——face 不装得下也不该装：catalog 模记 url 与字节数，明细收割走 offline 线；**小档例外**——BY_AMGPO 0.8MB / OWNRSHP 1.0MB 全量 200 忽略 Range（200-full-body 律），可面载流扫 | A（实测双档头+全量落档） |
| KIND 解析序 | _KIND_RES 桶序：OP_DTL_GNRL→general、OP_DTL_RSRCH→research、OP_DTL_OWNRSHP→ownership、PBLCTN_SMRY_BY_AMGPO_BY_NTR→summary_amgpo、PRFL|profile→profile（**先于** PBLCTN_ 宽桶——PBLCTN_RPTG_ORG_PRFL_SRCH 是 profile 不是 summary），余 PBLCTN_→summary_other | A（实测 74 行分类冒烟） |
| Socrata 无门 | openpaymentsdata.cms.gov/api 404（DKAN 无 Socrata 层）——CSV 档是唯一结构化门，别试 API 族 | A（实测 404） |
| robots | openpaymentsdata.cms.gov robots = Allow:/ Crawl-delay 5 → 0.2 rps 钉（5s 一发）；download.cms.gov robots 404 无规则（默认礼貌 0.2 rps 同档） | A（robots 实查） |
| 流式律 | summary/ownership 全档 DictReader 流扫不整载；total_matched/rows_scanned 诚实（summary 聚合块 {natures, transactions, total_amount} 仅在带 payer 过滤时算——全库聚合无意义不装） | A（实现+实测） |
| 列投影 | summary 5 列 verbatim（AMGPO_ID/Nature_Of_Payment_Type_Code/Number_of_Transaction/Total_Amount/AMGPO_Name，quoted CSV utf-8-sig 解）；ownership 30 列→20 列投影（医生身份列全保、地址块/Change_Type/州国列裁） | A（实测列头） |
| TTL | catalog 24h（月滚目录当日有效）；file 24h | A |
| 匀速 | 0.2 rps（Crawl-delay 5 上限——SDK 最慢档之一） | A |

命令面：

```bash
agentdata company open_payments --kind catalog --limit 10
agentdata company open_payments --kind summary --payer-id 100000000167 --year 2025 --limit 5
agentdata company open_payments --kind ownership --payer-id 100000005369 --year 2025 --limit 5
```

（实测：catalog 74 行六桶分类、version_dir PGYR2019_P06302026_06032026 月滚实证；summary payer-id 100000000167（PFIZER INTERNATIONAL LLC）2025 档 13,266 行流扫命中 4 nature 行、聚合 535 笔 \$1,402,022（--payer PFIZER 子串跨 Pfizer 系实体 46 行）；ownership payer-id 100000005369（ESSENTIAL DENTAL SYSTEMS INCORPORATED）2 行医生持股（Physician_Profile_ID 752056/885629、各 \$1,246,788）——**Pfizer 不在 2025 ownership 档**（持股档是小型支付方画像，药企巨头在 summary 侧）；无 payer 过滤的 ownership 调用本地 usage_error 拒；tmp/probe-wrap-e30/）

### 4.63 ATS 招聘足迹双面（批 E32，2026-12-07，agentdata 0.3.95）

批记：`greenhouse_jobs` + `lever_postings`（新 provider `greenhouse`/`lever` 两桶）上线——册761 第五类招聘足迹：公司自家 ATS 公开招聘板即组织扩张信号（title × location × 部门 × offices × 时间戳）。391→395 面、219→223 provider、company 195→197；**GLOBAL 纯加深零新辖**（39 辖不动——国别是逐行 offices/country 数据维度非源属性，naming §三.3）；全 keyless，探针 2026-12-07 tmp/probe-ats-0394/。

#### `greenhouse_jobs` — Greenhouse 公开招聘板（辖域 GLOBAL；boards-api.greenhouse.io /v1/boards/{board}/jobs；TTL 24h）

| 判读点 | 裁定 | 证据级 |
| --- | --- | --- |
| SLUG-WALK 律 | board token=公司自家 slug（stripe/coinbase/airbnb）小写直走——**无中央目录**，404=未命中非封锁（netflix/brex 实测 2026-10-20）；词典须从自家公司主档生成 | A（实测） |
| ONE-SHOT-NO-PAGING | 整板一发（stripe 752 行单响应）；上游无 page 参数；meta.total=len(jobs) 非分页总数 | A（实测） |
| 板级可选字段 | departments/offices 板填不填自由（stripe 两空→诚实空表非错误；airbnb 双填=组织结构信号） | A（实测双板） |
| content 开关 | ?content=true 加逐行 JD HTML+education（重载荷默认关）；--content 直通 | A（实测） |
| 行整形 | id/title/location.name/departments[]/offices[]/first_published/updated_at/application_deadline/url | A |
| 匀速 | 1/2 礼貌档（无公布配额）；TTL 24h | A |

#### `lever_postings` — Lever 公开招聘板（辖域 GLOBAL；api.lever.co /v0/postings/{company}?mode=json；TTL 24h）

| 判读点 | 裁定 | 证据级 |
| --- | --- | --- |
| MODE-JSON 律 | 无 mode=json 上游 302 到 HTML 壳（浏览器默认形非错误）——引擎钉死 mode=json | A（实测 2026-10-20 复验 2026-12-07） |
| MS 律 | createdAt 是**毫秒**纪元（13 位实测）——naive 秒读在 Windows 溢出 datetime；//1000 落地 | A（实测踩坑翻案） |
| ONE-SHOT-NO-PAGING | 整列一发（leverdemo=10 行）；上游无页参 | A（实测） |
| 行整形 | id/title/department/team/location/all_locations[]/commitment/workplace_type/country/salary_range(verbatim-shaped 可 null)/created_at(ISO)/url；--content 加 description_plain | A |
| 匀速 | 1/2 礼貌档；TTL 24h | A |

命令面：

```bash
agentdata company greenhouse_jobs --board stripe
agentdata company lever_postings --company leverdemo
```

（实测 2026-12-07：stripe 板 749 open posting(s)（前日探针 752——板上自然消长）；leverdemo 10 行全字段落档；tmp/probe-ats-0394/）


## 9. 0.3.112 E46 招聘启事专题七面（2026-12-16；册787 + 册788）

> 辖域：SE / IE / NO / SG / CA（五辖均已持有）+ GLOBAL 族（同 Ashby 规）——39 辖不动；company 197→203、economy 31→32；面 463→470、provider 265→270；counts.license 62→65。
> **SR 与 Ashby 两例外律候选本批不收**：api.smartrecruiters.com robots `*` 组 `Disallow: /`（仅豁免 LinkedInBot，逐字存档）；api.ashbyhq.com robots **401=不可读**（册788 自错反刍：不可读≠开）。两家的许可件③不成立——存档条款均为客户协议（数据许可只授 Ashby/SR 自己或其客户；SR 使用守则明禁「strip or mine data」）。证据全档 `tmp/probe-jobs-03111/../probe-jobs-03112/probe3*`，待用户裁定。

#### `se_jobtech_jobsearch` — 瑞典全国招聘检索（JobTech，CC0 带内）
- 命令：`agentdata company se_jobtech_jobsearch --q systemutvecklare --limit 3`
- 律：**四件套律**——OpenAPI spec 挂 API 宿主（swagger.json 存档）且 info.license 直书 CC0、security 缺席=keyless 有据；**SPEC-IS-THE-WALL 律**——spec 自带 limit≤100/offset≤2000 本地先拦（45 参数只收已测键）；**PII 红线**——application_contacts 具名联系人/雇主电话邮箱/apply 邮箱全不入行（apply 深链是唯一联系面）；--full 加结构化描述 needs/requirements/conditions；总量三天 1,052→1,066（活库）；配额未核（文档宿主出口复位）→1 rps。
- 命令：`agentdata company se_jobtech_ad --id 31854131`——单件卡：结构化描述+apply 深链+removed 状态；未知 id 干净 404。

#### `ie_jobsireland_jobs` — 爱尔兰公共职位库（定页 100 行）
- 命令：`agentdata company ie_jobsireland_jobs --page 1`
- 律：**定页律**——pageSize 被上游无视→恒 100 行/页只按 page 翻；**死检索律**——q 是死槽（nurse 与乱码同答 4,325，UNGM 死槽先例不发）；行带雇主名+companyId；活库律——4,430→4,325 数日漂移；条款页客户端路由→许可无键。
- 命令：`agentdata company ie_jobsireland_job --id 31854131`——单件卡：JD 文本/apply 通道（type/url/auth 旗）/expiration/薪酬包。

#### `no_nav_arbeidsplassen_jobs` — 挪威 NAV 公共招聘板（RSC 内嵌面）
- 命令：`agentdata company no_nav_arbeidsplassen_jobs --q utvikler`
- 律：**RSC 内嵌面律**——搜索在服务端执行：`RSC: 1` 头取 text/x-component 流，面本地逐出现位花括号配对解析 searchResult 段（**flight 引用律**——流尾 `"ops:searchResult"` 是引用非载荷，rfind 选中即空手而归）；**FROM 律**（probe2e 五候选实测）——翻页只认 `from`（0 基索引），page/offset/side/p 全被无视、页大小恒 25；**$undefined 律**——flight 流的 `"$undefined"`/`""` 归一 null；**条款律**——/vilkar-api 逐字「Alle kan bruke tenesta. Tenesta er kostnadsfri」+转发/统计/分析明授+个人资料法条件（联系人数据不入投影）；robots 全开；载荷 62KB→359KB 一周。

#### `sg_mycareersfuture_jobs` — 新加坡官方职位板（UEN 键）
- 命令：`agentdata company sg_mycareersfuture_jobs --search engineer --limit 3`
- 律：**UEN 律**——postedCompany.uen=Acra 注册号（join SG 名册的键）；**过滤计数律**——total 与 countWithoutFilters 并列（countWithoutFilters=无分面过滤、search 计入：84,136→search engineer 12,627）；**自加缺省参律**——上游 _links 静默补 salary=0；翻页 **0 基** page×limit（相离实测 0）；稳定 id——metadata.jobPostId（MCF-2026-*），createdBy 是唯一剔除键。

#### `ca_jobbank_postings_bulk` — 加拿大 Job Bank 月档（economy 域；无雇主列律）
- 命令：`agentdata economy ca_jobbank_postings_bulk --month 2026-11 --limit 3`
- 律：**无雇主列律**——65 列无公司列、第 0 列是快照 id→劳动力市场面（职业×地区×薪资）归 economy；**整档律**——2026-11 档 62,184,232 B UTF-16LE+制表符（Content-Range 活体），ext-10/9 整取+24h 缓存（一发 105 秒）、流式解析只物化窗口行；**NA 标记律**——"NA"/"*No data"→null；**原样律**——行键=发布方 65 列表头折 snake、值逐字；带内许可 ca-ogl-lgo；Crawl-delay 20→0.05 rps 共桶。2026-11 档 rows_total=58,935（活体）。

#### `se_jobtech_ad` — 0.3.112 E46 招聘启事面
- 命令：`agentdata company se_jobtech_ad --id 31854131`
- 详见 §9 与模块 docstring（律全在 engine 模块的 docstring 里）。

#### `ie_jobsireland_job` — 0.3.112 E46 招聘启事面
- 命令：`agentdata company ie_jobsireland_job --id c55b0b3da93b44ee9bafafa4f950d310`
- 详见 §9 与模块 docstring（律全在 engine 模块的 docstring 里）。

## 13. 0.3.120 E54 招聘信号与企业册三面（2026-12-23；零裁定三源批）

### 13.1 `ie_cro_companies` — 爱尔兰 CRO 公司册整册（opendata.cro.ie CKAN；0.3.120 生而平铺）
- 命令：`agentdata company ie_cro_companies --q "acme" --limit 5`
- 律：**STAY-OFF-THE-API**（robots 禁 /api/——只碰数据集页与页面自带资源直链）· **HOST-DUAL-FORM**（www.cro.ie 脚本 403）· **WHOLE-REGISTER**（47.8MB zip 整取 24h 缓存逐调全扫，832,348 行×21 列）· 活跃态=`Normal `（尾空格，过滤双侧 strip）；许可 cc-by-4.0

### 13.2 `us_oflc_disclosures` / `us_oflc_rows` — DOL OFLC 外籍劳工披露（performance 页；0.3.120 生而平铺）
- 命令：`agentdata company us_oflc_disclosures --program LCA` · `agentdata company us_oflc_rows --file LCA_Disclosure_Data_FY2025_Q4.xlsx --limit 5`
- 律：**HEADER-SUITE**（dol.gov 全层 Akamai 指纹门——默认 SDK 头连 robots.txt 都 403，全套浏览器头走 op ext 8b）· **INDEX-IS-THE-PAGE**（清单=页面锚链 199 件）· **WHOLE-FILE**（季档 50-80MB 整取纯标准库解析）· **CELL-LETTER**（空单元格缺席按 r 字母映射）· 日期=Excel 序列数逐字 · EMPLOYER_FEIN=强键；许可 public-domain

## 14. 0.3.121 E55 ATS 招聘板二期四面（2026-12-24；Ashby + Workday）

### 14.1 `ashby_jobs` — Ashby 职位板整板（官方文档化 Posting API；0.3.121 生而平铺）
- 命令：`agentdata company ashby_jobs --org notion` · `agentdata company ashby_jobs --org ashby --compensation --content`
- 律：**POSTING-API**（单一文档化端点 `GET https://api.ashbyhq.com/posting-api/job-board/{JOB_BOARD_NAME}?includeCompensation={true/false}`——developers.ashbyhq.com/docs/public-job-posting-api，页更新 2026-10-23）· **ONE-SHOT-NO-PAGING**（整板一次响应，notion 174 岗≈3.2MB）· **LISTED-ONLY**（isListed=false 的职位扣留并计数 unlisted_withheld，不上架——照发布方自己的开关）· **HEAVY-BY-DEFAULT**（上游恒发双描述，默认行不带，--content 才加）· **VERBATIM-ENUM**（employmentType 活体出现文档枚举外的 Contract、workplaceType 可 null，逐字）
- 合规依据（2026-12-24 实读）：官方文档化产品面 · 文档站 robots `Allow: /` 并明示 llms.txt 供自动化读者 · 字段表自带 `scrapeableCompensationSalarySummary` · www.ashbyhq.com robots `Allow: /`。如实记：api.ashbyhq.com 的 robots.txt 回 401（网关对未鉴权非公开路由的统一回应=不可读，按用户 2026-12-24 裁定纳入，仅限 Ashby）；条款是 Ashby 与其客户的协议、对第三方读取无涉=沉默非许可；官方页把用途写成本机构自建招聘页用——未授予亦未禁止第三方读取
- 许可：无声明（不钉键——ATS 惯例）

### 14.2 `workday_sites` / `workday_jobs` / `workday_job` — Workday 租户招聘站（CXS 门；0.3.121 生而平铺）
- 命令：`agentdata company workday_sites --tenant toyota.wd503` · `agentdata company workday_jobs --tenant capitalone.wd12 --q engineer --limit 5` · `agentdata company workday_job --tenant capitalone.wd12 --path /job/Plano-TX/Associate--Tech-Operations---Knowledge-Management_R1008137-1`
- 律：**SITE-ALLOW**（合规核心写进代码：每次调用先读该租户 robots.txt，只服务 `User-agent: *` 下有显式 `Allow: /<Site>/` 的站点；被 Disallow 的站点、无 Allow 的站点、robots 不可读的租户一律本地拒绝不发请求——四租户模板一致）· **ACCEPT-NEGOTIATION**（robots.txt 是 text/plain，Accept 不含即 406 且与 UA 无关；默认 SDK UA 三道门全放行——更正 12-10「406=指纹门」）· **TENANT-SPLIT**（数据中心后缀只在主机名，入路径=422）· **LIMIT-20**（limit>20 上游 400，本地校验先于任何请求）· **TWO-DATE**（详情 start_date 是 ISO 日期，列表 posted_on 是人读相对串）
- 边界如实：CXS 是招聘页背后的 JSON 门，非官方文档化 API；限流是租户级的（thermofisher.wd5 对自动化客户端挂 Cloudflare 质询 429=不解不绕；不存在的租户名同码，两者不可区分，均不服务）；tenant/site 由调用方自带（雇主自家招聘页上的一条链接），无中央目录
- 许可：无声明（不钉键——ATS 惯例）

### 14.3 更正：`us_oflc_rows` 默认投影（THE FILE'S-OWN-CORE LAW）
- 命令：`agentdata company us_oflc_rows --file PERM_Disclosure_Data_FY2025_Q4.xlsx --limit 5`
- 0.3.120 的默认投影按 LCA 披露表设计，在其余列族上几乎全空（PERM 140 列：14 键里 5 个有值；各附录窄表 5–28 列：1–3 个）。0.3.121 起默认按文件自适应：窄表（≤20 列）整表投影；宽表=14 个招聘信号概念经有序别名表落到该表**自有列名**（LCA 仍为原 14 列；PERM 读 emp_business_name/emp_fein/pwd_soc_code/class_of_admission），无对应列的概念不出键、不补 null；别名命中不足 5 个的陌生宽表退到自身前 14 列。结果新增 `projection`（sheet/core/head/fields）标明走了哪条；EMPLOYER_FEIN 强键在 PERM 行里是 emp_fein（经 signal() 别名解析）

> 0.3.124 E58（2026-12-25）：培训线批 company 五面（`us_ipeds_institutions` / `us_ipeds_completions` / `us_ipeds_cip` / `us_ipeds_cip_soc` / `us_scorecard_field_of_study`，0.3.122）与学徒制资格登记册批 company 三面（`us_ra_sponsors` / `gb_ofqual_organisations` / `gb_ofqual_qualifications`，0.3.123）随 **training 立本地域**迁出 company（218→210 面）——面节逐字迁 [training-thirdparty-api-design.md](training-thirdparty-api-design.md) §4.2 与 §5，命令前缀 `company` → `training`，面名/参数/jurisdiction 零改。
