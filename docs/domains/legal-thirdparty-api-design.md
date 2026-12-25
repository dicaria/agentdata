# legal 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`；消费方盘点=自引用闭环无外部用户、0.1.6 行为 / 0.2.1 命名两次分叉）。本文 Node `service/` 双栈表述自此为历史记录；选型/机制/限流/缓存真源仍有效，由 Python 实现承接。

> domain: legal · 立册 2026-10-20 · 姐妹册：`legal.md`（主档）/ `api.md`（对外契约总纲）
> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/legal/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。
> 选型真源：`docs/research/领域数据源调研/_meta/raw层启动规划-2026-10-20.md` §8（四型接入模式）§9（wrap-first 裁定）

## 1. 定位与边界

- legal 域 thirdparty 面=**尽调负面信号与披露关联的实时单查**（竞争案/游说/政治资金/军贸），批线快照（B(a) 分页入 raw）与本面互补不互替。
- 全 provider 遵守 **keyless-only 裁定**（2026-10-19）：要注册/key 的面不进路线（见 §5 排除记录）。
- 复用 company/healthcare 册既定机制：core `callProvider`（令牌桶/缓存/三码闭集）、四元不可省（result/reason/evidence/source）、`enrichSource` 出处定形。

## 2. 接入模式

同 company 册 §2 四型。本域 Wave 1 全部为 **B(b) 实时单查**（wrap-first：keyless API 先封装、不下载——用户 2026-10-20 裁定）；批线（DG COMP 全量分页+decision PDF、UN 制裁 XML 件）走 harvest 独立排期。

## 3. 选型判据（五问）

同 company 册 §3：①官方 API 面 keyless？②点查价值（公司名/国别直查）？③限流可礼貌档？④契约稳定？⑤与批线语料 join 键清晰？

## 4. 候选卡片（Wave 1 四家全落地，2026-10-20）

### 4.1 DG COMP 竞争案件库（webgate ES API）——P0：EU 竞争/补贴面本命
- 端点 `webgate.ec.europa.eu/es/search-api/rest/search/grouped`（competition-cases.ec.europa.eu 门户搜索后端，apikey=公网 SPA 配置明文的数据库标签，非凭证）；体=multipart FormData 内嵌裸 ES bool DSL。
- 75,220 案（AT 2,733/M 10,390/SA 62,097）；SA 案 title=受益企业名——补贴事件流；decision PDF 免 key 直下（批线收）。
- **instrument 闭集（2026-10-21 distinct 实探对齐，闸门① specimen）**：上游 `caseInstrument ∈ {AT, M, SA, InstrumentDMA}`——DMA 原始值带 `Instrument` 前缀，猜 `DMA` 直发 term 打不中（静默 0 行）。0.1.6 闭集从首见样本归纳漏整类数字市场法案（55 案筛不到，P2-5）；0.1.9 起 `--instrument` 收别名 `DMA`（大小写不敏感）归一字面进 term，行级 `instrument` 保持上游字面透传、`instrument_kind` 给稳定短码。闭集注释带实探日期，出现第五值=上游扩面须重探。
- 已核坑：query 参 `text` 必填（缺省 400）；grouped 仍逐文档行须按 groupById 去重；`caseTitle` 带高亮 Markup。
- 机制注记：**core 扩④ form 通道首用**（POST 体=FormData 内嵌 JSON blob 字段，控制参走 query）。

### 4.2 US LDA 游说披露 API v1——P0：美游说双实体面
- `lda.gov/api/v1/{filings,registrants,clients,…}`（官方 OpenAPI 规格；匿名可用、限流更严——规格原文自述）；1,987,245 申报。
- client=被游说企业/registrant=游说公司双名面；`income/expenses` 只在季报型；filing_document_url 直链申报件。
- **审计批 A 对账（2026-10-21，官方 OpenAPI v1.0.0 自描述+实探）**：①上游 /filings/ 有 35 个过滤参（filing_type 57 值闭集、filing_period、金额 min/max、dt_posted 窗、foreign_entity_* 族）——本面刻意暴露 3（client_name/registrant_name/filing_year），扩面先拉 `/constants/*` 九端点对官方闭集（闸门①）；filing_year 官方枚举 1999–2026。②**名称过滤=包含匹配**（实探 `Bloom`→BLOOMBERG PHILANTHROPIES 458 命中；规格未声明语义）——零命中提示已由「精确过滤」改「包含匹配」，verify.py 语义针固化。③行级 31 字段映射 15 核心含 filing_type_display/termination_date（批 A 补）；income 序列化为字符串金额。④未包上游面：/contributions/（MM/YY 献金）、/lobbyists/（游说个体人）、9 个 /constants/*——Wave 2 候选。
- 已核坑：**Akamai 按客户端栈拒 undici（恒 403，换 UA 无效）→ curl 通道**；DRF 尾斜杠必须；域已迁 lda.gov（senate 301）。

### 4.3 UK Electoral Commission 政治资金——P0：UK 捐款+贷款双面
- `search.electoralcommission.org.uk/api/search/{donations,loans}`；企业捐助人名直查（Companies House 号内联）。
- **审计批 A 对账（2026-10-21 实探；逆向契约——门户后端无官方 API 自描述，形状证据=本日裸探）**：①查询语义=名称包含匹配（`J C Bamford` 捐赠 167 笔、`Bamford` 贷款 0 笔）；donations 行 62 字段、loans 行 65 字段，本面映射 8 核心。②**P2 修复（0.1.9）：贷款行无 `LenderName` 键——交易对手在 `LoanParticipantName`、类型在 `LoanType`**；0.1.9 前贷款面 donor_or_lender/type_description 恒 null（实探 Labour 贷款面 176 笔全是个人贷方）。verify.py 语义针固化。③ donations 有意未映射但可扩：CashValue/NonCashValue、NatureOfDonation、ReceivedDate、IsAggregation、AttemptedConcealment。
- 已核坑：undici 连接级超时 → curl 通道；loans 三元组重复参缺一 → `Total=-1` 假成功；.NET 家族响应（Result 单数/Value/`/Date(epoch)/`）；donations from/to 缺省补登记册全史区间（2001-02-16→）。

### 4.4 SIPRI 军贸转移库（atbackend /api/p）——P1：国别负面信号面
- `atbackend.sipri.org/api/p/trades/search`（匿名；29,916 笔 1950→）+ `/countries/getAllCountriesTrimmed` EntityId 表（385 国，准静态）。
- **国别面非公司面**（buyer/seller=国名；公司宇宙在 Top-100 XLSX 批线件）——定位=地缘风险信号（归 legal 式负面面，defense-trade 不独立立域裁定）。
- **审计批 A 对账（2026-10-21 复探，上游当日复活——前判「TCP 死」为间歇故障过期）**：①逆向契约维持（无官方 API 自描述；形状证据=2026-10-20/21 实探）——trades POST 体、countries GET 全量表。②值域：type 闭集 {delivered, orders}；pageSize 100=上游真限（limit_applied 已回显）；国名解析=385 国表精确匹配（大小写不敏感），未命中给近似提示。③字段映射：行含 tradeId/buyer/seller/orderYr(+Est)/deliveryYr/units(+Est)/desg/desc/category——映射 13 列全覆盖；status/statusEst 未映射（口径未核，列账待查）。④**零命中是合法答案**：United States→Angola 历史上无大笔移交（0 行非故障）——docs 示例已换 Soviet Union→Angola（真机 5 行：BTR-60PB/BRDM-2/T-54/T-34/Strela-2），边界注写明。⑤docs 站摘录已补（2026-10-21 真机捕获，zh+en 双页）。
- 已核坑：国别 Filter 须数字 EntityId 进 `listData`（国名进 value1 → 500）；响应裸数组；sorts 须 map。

### 4.5 Federal Register API——P0：联邦法规全文检索面（Wave 3，2026-10-23）
- `www.federalregister.gov/api/v1/documents.json`（keyless；1994+ 日发布流 1.01M 件：RULE/PRORULE/NOTICE/PRESDOCU）；`conditions[term]` 全文级 + `conditions[publication_date][gte|lte]` 双端窗 + per_page（上游上限 1,000、我方礼貌档 50）。
- **本域首个 fulltext 动词**（legal 此前只有 related 负面面）；document_number 稳定键，单档 `/api/v1/documents/{doc}.json` 带 raw_text_url/body_html_url——语料批线取全文的锚。
- 已核坑（2026-10-23 真机）：**日期窗单端被静默忽略**（与 EDGAR FTS 同型陷阱——本 wrapper 双端成对传、单端直接拒）；空 abstract 上游常回空串（归一 null）；省略 fields[] 回全字段（单条数 KB，礼貌档无碍）。
- live 正例：`asbestos` 2026-01-01~2026-09-30 → 34 命中（DOL Proposed Rule 2026-14840）；TTL 检索 24h（日更流）/单档 30 天。
- **0.2.9 审计扩参（2026-10-28，官方 documentation.json 对账+实探，探针件 tmp/sdk020/legal-audit/）**：conditions 家族收编 3/15→6/15——`conditions[type][]`（闭集四值 RULE/PRORULE/NOTICE/PRESDOCU **本地校验：非法值上游静默 0 行**（type=BOGUS→200 count=0 无 400，假阴陷阱；合法值真过滤 asbestos+PRORULE=426 vs 无滤 2551，description 自述「of type Proposed Rule」）；单值/param——数组成员须重复键，transport dict 不支持，多值 OR 记档不收）、`conditions[agencies][]`（机关 slug，值域 GET /api/v1/agencies；EPA slug 实测生效自述「from Environmental Protection Agency」）、`conditions[cfr][title]/[part]`（法典锚定；part 可范围形 "1-50" 且官方明言 requires title——cp 无 ct 本地拒；title=40&part=763 实测 33 件全 Rule=TSCA 段；cfr 单发生效但本面 q 必填是检索面语义）。**order 白名单误封翻案**：第四官方值 executive_order_number（实测 200）——旧三值白名单把它拒了，已修。未收官方参记档：effective_date 窗、presidential_document_type/president、docket_id/regulation_id_number（官方单数形）、sections/topics/significant/near、fields[]、format=csv、批量多号 documents/{n1;n2}、facets、public-inspection 族（P3 候选按需再评）。

### 4.11 US Consolidated Screening List（data.trade.gov 单 CSV）——P0：制裁筛查面（Wave 7，2026-10-23）
- `data.trade.gov/downloadable_consolidated_screening_list/v1/consolidated.csv`（**免 key 16.8MB 单件**；12 名单族合并 26,173 行×**29 列**（2026-10-28 全量实探值域，探针件 tmp/sdk020/legal-audit/csl-full.csv）：SDN 19,471 / Entity List 3,419 / DPL 1,596 / ITAR Debarred (DTC) 801 / SSI 286 / **MEU 70** 等；行数随官方滚动再生成漂移）——本 SDK **首个平铺命令 `legal csl_screening`**（2026-10-23 用户裁定「动词层无意义，`<域> <具体API>` 直连」起新能力生而平铺，不进 related 闭集）。
- **筛查=本地全册扫描**：上游 search.trade.gov 搜索面要 key（§5 排除行不变），单 CSV 一次拉全册缓存 24h、之后任意次筛查零网络——批筛查无配额面的 keyless 等价物；`total_matched` 本地全量精确（非上游截顶）、`scanned_rows` 审计回显（全册确实扫过，活册 26,173 行滚动更新）。
- 匹配语义：name 包含匹配（大小写不敏感）打 **name+alt_names 双面**（matched_on/matched_value 回显命中面——alt 命中回正名，如 "Super Trade"→SPC Supachoke）；source=名单族子串筛（如 "Entity List"）；type=Entity|Individual|Vessel|Aircraft 精确筛（EL/ACN 行 type 可空，筛空集非故障）；**零命中=筛查阴性合法答案**。
- 行整形（**0.2.9 审计 15→28 列补齐**，2026-10-28 对账 29 列 CSV 头）：多值列拆数组（alt_names/programs/ids/addresses/nationalities/dates_of_birth/citizenships/places_of_birth）；单值列 remarks（**SDN 护照/DOB/关系细节常只在此**——尽调最高价值列）、federal_register_notice（列名出处，可 join §4.5 FR 面）、license_requirement+license_policy（设计卡自称两列都留——归位）、standard_order、title（个人头衔）、船六件（call_sign=船舶替代识别键/vessel_type/gross_tonnage/gross_registered_tonnage/vessel_flag/vessel_owner）、source_list_url、start_date/end_date/source_information_url——弃 1 列仅 _id（行键无外部语义）。
- 已核坑：CSV 引号包裹含逗号+`""` 转义（自写状态机解析器，Node 侧无 csv 依赖；Python csv 模块天生处理）；`_id` 列非全数字（ACN 行是 sha 形）；官方滚动再生成（行数逐日漂移）。**0.2.9 值域勘误**：官方页列 13 族但 CSV 实值 12 族——FSE（Foreign Sanctions Evaders）官方在册 CSV 零行；MEU 族在册（70 行，此前册文漏记）；「ITAR Debarred (DTC)」含 "ITAR" 子串——`--source ITAR` 生效（子串筛实证）。

### 4.12 eCFR（www.ecfr.gov 双面）——P1：法典化现行态·节级检索（Wave 8，2026-10-26）
- `GET /api/search/v1/results?query=&per_page=&page=` + `GET /api/versioner/v1/titles.json`（**免 key 双面**）——**生而平铺第二例 `legal ecfr_search` / `ecfr_titles`**；与 §4.5 Federal Register 对位：FR=日发布流（「每天改了什么」），eCFR=官方日更整合的法典现行态（「现行条款在哪」）——同一主题 asbestos，FR 给 34 件拟规/终规过程档，eCFR 给 1,436 个现行节级命中。
- **分页参数只认 query/per_page/page/date**：limit/max_results/agencies 均 400 `Found unpermitted parameter: :limit` 自曝（错误体即文档，同 TED 1833 字段案）；page=3 经 meta.current_page=3 回显 + total_pages=718=1436/2 自洽复验真绑定。**0.2.9 审计收编 `date`**（YYYY-MM-DD，历史时点检索——该日在效的条款版；实测 asbestos 无 date=1,436 vs date=2024-01-01=339，行带 starts_on/ends_on 有效窗，探针件 tmp/sdk020/legal-audit/ecfr-date.json）。
- 命中行=**节级现行态**：七级法典坐标 hierarchy{title,subtitle,chapter,subchapter,part,subpart,section,appendix}（代码形）+headings（人名形）+hierarchy_headings（标签形）；starts_on~ends_on=该版条款生效窗（闭窗=已被替代，节级变化语义，meta.description 自述 "Changes to sections matching…"）；change_types（effective/initial）、removed/reserved 布尔、structure_index（版本器回查锚）。coords 映射成可读引用串（"40 CFR Part 763 Subpart E Appendix D…"）供回 join 执法面。
- 已核坑：① headings/excerpt 自带 `<strong>` 高亮 markup——excerpt 原样保留（HTML 面），evidence 引文层剥净（双栈同法）；② titles.json 的 reserved 册 up_to_date_as_of=null——**判空跳过不比大小**（max() 直比 TypeError 坑，双栈同防）；as_of=全库日更水位（实测 T-2）。
- live 正例：`asbestos` → 1,436 节命中（页 1/718）；titles → 50 册/现行 49/as_of 2026-10-22。TTL 双面 24h（法典日更节奏）；礼貌档 0.5/1。

### 4.13 CourtListener Search API v4——P0：美联邦+州判例检索面（0.2.3，2026-10-26）
- `GET https://www.courtlistener.com/api/rest/v4/search/?type=o`（**SEARCH GATE 2026-12-08：匿名巷已死**——401 "Authentication credentials were not provided." 逐呼全参、v3 同锁（"Anonymous users don't have permission"）；`/api/rest/v4/courts/` 匿名仍 200 全量 3,363 法院=门是 search 端点专项非站点级；2026-10-26 建档 keyless 可用→10-26→12-08 间回归。token 可复面归用户裁，keyless-only 裁定下面保留答干净 401 SdkError；bulk 史料走 S3 月档不受影响）——原判**「匿名免 token」**系 §5 表「CourtListener REST 排除 wrap」局部翻案：旧判「REST 要 token」只对专属端点（parties/attorneys 点查）成立，search 检索面当时匿名可用（全库 count 8,336,273）。**`legal courtlistener_opinions_search`** 生而平铺落地。
- **覆盖联邦+州法院**（首探即命中 California Court of Appeal）——「美州判例面」由本源一并承接；Caselaw Access Project（api.case.law）已退役（301→case.law/docs SPA 壳），哈佛判例史由本源承接（bulk 归册 57 S3 线）。
- 参数原名透传：q/case_name/court（court_id，如 calctapp）/judge/docket_number/filed_after/filed_before/order_by/cursor；type 恒 "o"。至少一过滤参=本地安全墙（全库裸扫归批线）。
- 已核坑：**page_size 静默无视恒 20/页**（page_size=5 仍回 20 行——NIH 同型陷阱）→不暴露该参；翻页只认 cursor（响应 next URL 回解 next_cursor）。行带 opinions[]：download_url=**原审法院 PDF 直链**（courtinfo.ca.gov 实例）+local_path=CL 镜像+cites[] 引用图。
- live 正例：case_name="acme corp"+court=calctapp → 2 命中（Watson Bowman Acme 首位）；docket_number=F070067 → 精确 1。TTL 24h；礼貌档 0.5/3（无限速响应头，保守档）。
- **0.2.9 审计快照（2026-10-28）——匿名门变天**：search 端点对匿名回 401「Authentication credentials were not provided」（curl 裸头/浏览器头套件/SDK 三通道同拦；2026-10-26 匿名尚可用 8.3M count）——**v4 其余端点仍匿名 200**（courts/ 对照实测=端点级门非 IP/栈级）。按 keyless-only 裁定本面**降 watch**（上游恢复匿名或引 token 是上游决策；批线 S3 bulk 不受影响）。**限流口径结清**：官方只公布认证档 5/min·50/hr·125/day（wiki Rate Limits 原文），匿名档数值官方不公布（api-usage 页原文「not reported here」）——30/day=自设保守档、429+Retry-After=唯一实测信号（旧「待黑盒实测」欠账结清）。记档不收（官方在册未探针，鉴权门下无法 keyless 验证）：stat_ 六值（默认只回 Published=静默窄化，stat_Unpublished/stat_Unknown 增行）、semantic=true（判例语义检索）、highlight=on（snippet）、type 另五值 r/rd/d/p/oa。

### 4.14 TNA Find Case Law（caselaw.nationalarchives.gov.uk）——P0：UK 判决线首源（0.3.8，2026-10-29）
- 端点：`GET /atom.xml`（feed 即搜索 API，官方 OpenAPI 由 feed 头 `rel=service-desc` 自指——nationalarchives/ds-find-caselaw-docs 公开 repo）+ `GET /{document_uri}/data.xml`（Akoma Ntoso 单档）。
- 八参上游原名：`party`/`judge`（**整词匹配**当事人/法官名）、`query`（全文）、`court`/`tribunal`（法院码数组 explode 重复键）、`order`（±date/±updated/±transformation）、`page`/`per_page`、`minimum_availability`（metadata/document/full-text）。
- 行三标识：`tna:uri`（机器稳定键；2025-04 前旧式 court/year/seq 含斜杠、其后 d-<uuid>）+ `tna:identifier` ukncn（中性引证 `[2026] EWHC 2298 (Admin)` 人读官方键）/fclid 双标识 + `tna:contenthash`（正文 SHA256）。feed 头 `link rel=last` 直出总页数。
- **licence 门（keyless-but-licence 首例）**：Open Justice Licence 允许商用复用、**明文禁 bulk 计算分析**（免费申请制）——SDK 面=定向检索/滚动监控合规面，全库枚举收割归 licence 申请后批线。
- 限速官方 1000 req/滚动 5 min（≈3.3 rps）——礼貌档 0.5 rps；TTL search 1d / judgment 7d（判决缓变更，contenthash 检文本变更）。
- 辖域：**GB**（发证机关=英国国家档案馆 TNA）。
- 机制注记：**transport 两小扩同批**——`build_url` 增 `path_safe`（路径参保留 `/`：document_uri 含斜杠，全转义会 %2F 毒化）+ 查询参 doseq 列表序列化（explode 重复键）。

### 4.15 Colombia SIC 制裁库（datos.gov.co Socrata 73dx-n59j）——P0：CO 制裁面（0.3.16，2026-10-30）
- 端点：`GET https://datos.gov.co/resource/73dx-n59j.json`——SIC（Superintendencia de Industria y Comercio）消费者保护制裁**决议已生效**公开册，3,938 行 2013→（`$select=count` 在案，admission 时点计数）；与 co_secop_contracts 同平台同 $-契约（Socrata）。探针 2026-10-30（tmp/probe-co-sicoex/）。
- $-四参上游原名：`$where`（raw SoQL——公司键列 `multado`，如 `upper(multado) like '%ECOPETROL%'`）、`$limit`（1-500 礼貌墙）、`$offset`（分页走 offset——**无 total echo**，勿按回显猜页数）、`$order`（`fecha_emitida DESC` 形）。
- 行七列原样：`radicado`（案号）/`res_sancion`（决议号）/`fecha_emitida`（决议日期）/`multado`（被罚主体名=公司键，**name-only 无 NIT 列**——join co_rues_companies 是语料线的事）/`valor`（COP 罚金）/`conducta`（违法行为）/`sector`（行业）。**无 PII 遮蔽槽**：册子本身无证件号列，被罚主体名是 SIC 公开记录本体——co_secop 的 proveedorMascarado 遮蔽契约**不搬运**。
- 机制注记：**mode M1**（keyless）；辖域 **CO**；TTL 24h；限流 1/2 礼貌档（Socrata 匿名档，与 co_secop 同平台同档）。CLI help 里 `%` 过 argparse % 插值——`%%ECOPETROL%%` 转义（procurement/cli.py 先例同款）。

### 4.16 AfDB 除名册（afdb.org json-feed）——P0：非洲 MDB 除名面 `afdb_debarred_entities`（0.3.21，2026-11-02）
- 端点：`GET https://www.afdb.org/en/debarred-entities-json-feed`——**裸 JSON 数组一发全量** 1,440 行×7 列（FIRM 1,196/INDIVIDUAL 244）；`-csv-export` 姊妹面字节同内容（选 JSON 弃 CSV）、`-xml-export` 是 2.4KB 桩（弃）。探针 2026-11-02（tmp/probe-debar-0321/）。
- **Cloudflare UA 指纹门**（2026-11-02 对照实验钉死）：默认 agentdata UA 先 200 后复发 403、裸 `Mozilla/5.0` 恒 403、**全 document 套件（Chrome UA+Sec-Fetch document/navigate+Referer+sec-ch-ua 三件）连发恒 200**——与速率无关 → ext8 全套浏览器头覆写（UNGM 0.3.12 同族），测试 B7 断言套件形状。
- 行七列照录：`Type`/`Name`/`Nationality`/`From`/`To`（**空=进行中** 169 行）/`Basis`（**跨行除名边自证**：`CROSS DEBARMENT : WBG` 653/`CROSS-DEBARMENT: ADB` 377/…IDB 161+2/…EBRD 127 vs `DEBARMENT:AFDB` 120——**上游标点不一致**（带空格 vs 连字符），basis 过滤=contains、按银行 token 过滤）/`Notes`（ONGOING/INDEFINITE/空）。
- 本地扫型面：上游无查询面 → 整件拉取缓存 24h 后本地 contains 扫描；limit 墙 1-100（本地载荷墙）；辖域 **GLOBAL**（MDB 跨国，wb_procnotices 先例）；限流 0.2/1。

### 4.17 加拿大 SEMA 制裁册（international.gc.ca sema-lmes.xml）——P0：CA 制裁面 `ca_sema_sanctions`（0.3.21，2026-11-02）
- 端点：`GET https://www.international.gc.ca/world-monde/assets/office_docs/.../sanctions/sema-lmes.xml`——Consolidated Canadian Autonomous Sanctions List（SEMA 特别经济措施法合并册），**live 5,708 条**（persons 3,526/entities 2,181——其中 **731 船带 IMO 号**=THETIS-MRV 族 join 键；census 11,328=累计口径）。
- **Accept 内容协商门**（2026-11-02 钉死）：静态 XML 资产拒 `Accept: application/json`→406；`text/xml`/`*/*` 即过、UA 无关 → op 声明 `accept:'text'`+ext8 覆写 `Accept: text/xml, */*`（测试 B7 断言）。
- 标签**双语成对**（`Country-Pays`/`GivenName-Prenom`/`EntityOrShip-EntiteOuNavire`…11 键）、值也双语（`Syria / Syrie`、船型 `General Cargo/Multi Purpose | Cargo classique/navire polyvalent`——**| 分语言半边**）；Aliases 分号分隔；`TitleOrShipType` 兼人衔与船型。kind 推导：IMO 在=ship/EntityOrShip 在=entity/否则 person；人名=`GivenName LastName` 组装（上游姓氏全大写照录）。name 过滤=contains over 名+aliases（`matched_on` 回命中面）；country=contains over 双语格（Syria/Syrie 同中）。
- 本地扫型面（同 4.16 契约）；辖域 **CA**；限流 0.2/1（单件 2.9MB）。

### 4.18 IDB 制裁册（data.iadb.org CKAN DataStore）——P0：拉美 MDB 除名面 `idb_debarred_entities`（0.3.21，2026-11-02）
- 端点：`GET https://data.iadb.org/api/action/datastore_search?resource_id=cd0bd9ac-18c6-44bc-8592-9be468c2efd9`——官方题名 "Dataset of Sanctioned firms and individuals"（CC BY 4.0），**live 1,343 行**（census 2,603=累计口径）。注意 `/dataset/download/<id>/csv` 回的是**数据集元数据 CSV** 非行数据（s12 复核钉死）——行数据走 datastore_search。
- **服务端检索面**（本批唯一非本地扫）：`q` 全文（带 rank 回显）原名、`filters` JSON 字段→值**精确**（`{"To": "Ongoing"}`）原名、`limit`/`offset`/`sort`（`From desc` 形）、`include_total` 恒带（total 精确回显）。四件套 `query={source: raw, upstream: 实发参数全量}`（测试 B4 回放）。
- 行 13 列：`Title`（公司/人名）/`Entity`（Firm/Individual）/`Nationality`/`Country`（**多国格存在**：`" Kenya, United Republic of Tanzania, Zambia"`；**前导空格上游实有**——映射层 strip）/`From`（**纳秒文本 `"2009-07-10 00:00:00.000000000"` 照录**）~`To`（`"Ongoing"` 或日期）/`Prohibited Practice`/`Source`（**跨行除名标记**：`ADB cross debarment`/`WBG cross debarment`）/西语列 `Tipo de sancion del BID`/`IDB Sanction Source`（SCOM）/`Other Name`。
- 辖域 **GLOBAL**；限流 0.5/2（CKAN 无公布配额自设）；TTL 24h。

### 4.19 世界银行除名册（apigwext SAP 网关）——P0：全球 MDB 除名面 `wb_debarred_firms`（0.3.21，2026-11-02）
- 端点：`GET https://apigwext.worldbank.org/dvsvc/v1.0/json/APPLICATION/ADOBE_EXPRNCE_MGR/FIRM/SANCTIONED_FIRM` + 头 `apikey`——**单发全量无分页**（1.77MB；页面自述 3h 刷新，行数随活册漂移：admission 1,546→验收 1,540）。
- **apikey=页面 inline script 内嵌浏览器公开常量**（`var propApiKey`，每位访客同值）——非注册凭证、dgcomp CS_PROD_ODSE_PROD 同类，按先例作模块常量入库（模块 docstring 留论证）；**无 UA 门**：plain agentdata UA+此 key=200（2026-11-02 钉死）。
- 行收窄 45→12 金字段：`SUPP_ID`（WB 供应商键）/`SUPP_NAME`/`SUPP_TYPE_CODE`（F 1,268/I 269/U 8/C 1）/`LAND1`+`COUNTRY_NAME`/地址对/`SUPP_ELIG_STAT`（DEBARRED 890/X-DEBARRED 656）/`DEBAR_FROM_DATE`~`DEBAR_TO_DATE`（**2999-12-31=无限期哨兵**照录）/`DEBAR_REASON`（**跨行除名边自证**：`Cross Debarment: AfDB` 或采购指南条款号）/`INELIGIBLY_STATUS`。**DNB/REGISTER 标识字段 schema 在但全空**——name×country 是 join 通道；China 领衔 392 家。
- 本地扫型面（csl 同契约）；辖域 **GLOBAL**；限流 0.2/1；TTL 24h（上游 3h 刷新，日级筛查够用）。

### 4.20 The Gazette 官方公报（thegazette.co.uk data.json）——P0：UK 官方记录事件流面 `gb_gazette_notices`（0.3.27，2026-11-03）
- 端点：`GET https://www.thegazette.co.uk/all-notices/notice/data.json`（keyless；伦敦/爱丁堡/贝尔法斯特三版官方公告记录，1992 起数字化，OGL 许可；不滤总量 f:total=4,887,099 实测）。
- **两参数死径钉死**（2026-11-03 实测）：`noticecode=` 上游静默无视（非过滤参）、`categorycode=` 回空——事件过滤只认 `noticetypes`（**+-拼接**，`2410+2432`；本地另收逗号形并去重）。
- 公司破产码章 `--insolvency` 预设 13 码（2404/2408/2410/2411/2414/2421-2424/2431/2432/2607/2702）——与显式 noticetypes 并集；gazette 公报破产配方（memory）按 noticeCode 2404-2432 过滤的 SDK 化。
- 行：`title`=公司名（公司破产码族上）、`placed_by`=f:name+f:familyName（清算人 "Lee Barmby" 或集中送刊版名 "London Gazette"）、`geo:Point`=注册办坐标（place_lat/place_long）、`f:total` 是**字符串**本地转 int；noticetypes=2432 total=157,792 实测。
- 墙：至少一滤（裸搜索=4,887,099 条 bulk-download 墙本地硬拒附证据数）；page_size 1-100（上游硬帽，任意值可用）；辖域 **GB**；限流 0.5/2；TTL 12h（日更三版）。

### 4.21 爱尔兰税务局违约人名册（revenue.ie 法定季度公告）——P0：IE 税务负面信号面 `ie_revenue_defaulters`（0.3.27，2026-11-03）
- 两步解析：`GET …/list-of-defaulters/index.aspx`（keyless，~72KB HTML）只链**当年**季×部×3 格式件（本地只认 .csv；march part1 是 .xls 一次孤例按格式滤自然跳过）→ 匹配 `defaulters-list-part-{1|2}-{march|june|september|december}-{YYYY}.csv`（octet-stream）。
- **Accept 406 门（真机验收钉，2026-11-03）**：transport 缺省 `Accept: application/json` 双端点全拒 406——ext-8 覆写 "text/html, */*" 过门（ca_sema 家族第四员：406 内容协商门族再添一员；`accept:'text'` 只改响应校验不改请求头，见 transport.py:323）。
- **part 1/part 2=两张不同的表（真机验收翻案，预实现探针只录得 part 2 形）**：part 1=法院判罚（Issue Type / Name / Address / Occupation / Fine Amount € / Sentence Imposed / No. of Charges——表头 "Fine Amount     €" 的 € 字节是 **U+FFFD 替换符**（文件自身乱码），归一收编；"24,172.00"→int 去 .00）；part 2=Revenue 和解（…Tax/Interest/Penalties/Total/Additional particulars/Unpaid）。`kind` 字段（court_penalties|revenue_settlements）回显行 schema。
- CSV 坑钉：**UTF-8 BOM** 剥、**表头尾随空格**（"County "/"Total "）本地归一、金额=引号逗号千分位（"549,292"）偶带注记（"114,659 (including surcharge of 10,423)"→取前数）→int；空=缺 None 与事实 0 两分（Unpaid 空=已缴讫）；文本列空=缺 None、非空照录（上游尾随空格是数据）。
- 个人与公司同册（"CORRIGAN, MICHAEL" FARMER 与 LIMITED 并列）；**PII=co_sic 先例**：法定公示的法院判罚与和解（Section 977 TCA 1997 季刊义务），姓名地址照录。
- `--year+--month` 双给或双缺（缺省=索引最新季）；缺季=upstream_not_found 列实有季；辖域 **IE**；限流 0.2/1；TTL index 24h（季更）+csv 7d。

### 4.22 OCC 银行执法公告（occ.gov 月度新闻发布）——P0：US 银行监管执法面 `us_occ_enforcements`（0.3.28，2026-11-03）
- 发现链三跳（全 keyless、**无门控**——裸 urllib+缺省头 200）：按年新闻发布目录 `/news-events/newsroom/news-issuances-by-year/news-releases/{YYYY}-news-releases.html`（结构化 `<td data-column>` 行 Date/ID/Title，ID="NR 2026-93" 形）→ 题名含 "Enforcement Actions" 的月度发布（~11-12 件/年；**题名措辞随纪元漂移**：2026+ "OCC Announces Enforcement Actions for {Month} {YYYY}"、2020 "…and Terminations"、2010 裸题——过滤只认公因子；目录页 2005-2026 全验证活）→ 发布正文 `/news-issuances/news-releases/{YYYY}/nr-occ-{YYYY}-{N}.html`。
- **双 body schema 同面**（`form` 回显 sentences/tables/mixed）：**句式**（2024+）=每动作一 `<li>`——动作类型词锚 docket PDF（`/static/enforcement-actions/ea{DOCKET}.pdf`，相对/绝对两形归一）、CMP 句带 million/billion 倍数（"$750 million"→750000000 int）、`(Docket No. AA-ENF-YYYY-NN)`=官方键（**join EASearch 数据库 1989+——库不立面**，年墙附证据）+ IAP 段（"actions against IAPs" 标记分段；institution-affiliated party 个人禁令——**姓名法定公示 co_sic 先例**照录）；**多实体变体**一 `<li>` 列多行（"against three subsidiary banks of X, City, State : B1 ; B2 ; and B3." + 共享违法事实句）→ 按州名锚逐 chunk 爆开、`holder*` 三字段随行、缩写 docket（"AA-SO-23-55, 56, and 57"）照录。**表式**（≤2020）=每节 `<h2>`（Cease and Desist Orders 等）+四列表（No./Name-Bank-City/State/Date——**名与城同格末逗号切**，银行名自带逗号 "M.Y. Safra Bank, FSB, New York" 切得准；No. 格锚 PDF→`action_docs` 与句式对齐）。
- 参数：`--year`（2005 起本地墙）/`--month`（全名任意大小写；**月选择跨纪元**——2026+ 题名 regex、旧目录读 MM/DD/YYYY 日期列）/`--all`（走全年）；缺年=当年、缺月=年内最新件；缺月件=upstream_not_found 列实有月；双 schema 均不匹配=upstream_unavailable（上游改版哨）。
- 实测（2026-11-03，tmp/probe-legal-0328/）：2026 年 10 件执法发布；nr-occ-2026-93（Oct）=4 行（Amex CMP $350M dockets 46+47、BoA CMP $750M docket 41、Hamblin/Organista 两 IAP 禁令）；nr-occ-2020-20=表式 20 行（Stumpf/Hardison/Loughlin WF 三案+Citibank 一节）；nr-occ-2024-3=多实体 Industry Bancshares 三子行+US Bank CMP $15M。
- 辖域 **US**；限流 0.5/2；TTL listing 12h（活目录）+release 30d（发布件不可变）。

### 4.23 CFPB 消费者投诉库（consumerfinance.gov CCDB）——P0：US 消费者金融负面信号双面 `cfpb_complaints`/`cfpb_suggest_company`（0.3.31，2026-11-03）
- 端点：检索面 `GET https://www.consumerfinance.gov/data-research/consumer-complaints/search/api/v1/`（keyless、CC0、免注册；语料 **18,879,284** 条投诉，日更重建索引）；联想面 `GET …/api/v1/_suggest_company/`（尾斜杠是路由的一部分）。
- **信封是 OpenSearch 形不是列表**：`{took, timed_out, _shards, hits{total{value,relation}, max_score, hits[{_index,_id,_score,_source}]}, aggregations?, _meta{license,last_updated,last_indexed,total_record_count,is_data_stale,has_data_issue,break_points}}`；`_source` 载 15 个官方投诉字段（complaint_id/company/product/sub_product/issue/sub_issue/date_received/date_sent_to_company/state/zip_code/submitted_via/timely/company_response/company_public_response/tags）。
- **两个公司通道语义不同（本案最易踩的一条）**：`search_term` 是**模糊**通道（`field=company` 把它收到公司字段）；`company` 过滤是**精确且大小写敏感**——`company=TRANSUNION` 回 0 命中，语料自己的拼写 `"TRANSUNION INTERMEDIATE HOLDINGS, INC."` 回 2,591,659。品牌名不是语料键，**解析通道是 `cfpb_suggest_company`**。
- **死参数 `term`**：上游接受并静默忽略——`field=company&term=Discover` 回全语料（18,879,284 命中、每条 score 1.0）。活名是 `search_term`。
- **聚合块是重物**：`no_aggs=false`（上游缺省）一次 ~380KB/~20s（实测 400,573 B）；本面默认走瘦身路（`no_aggs=true`），`--aggregations` 显式要。且**聚合块的逐字段 doc_count 不可靠地跟随过滤**（0 命中过滤下 product/state 归零而 company 仍报全语料；2,591,659 命中过滤下 state 仍报 18,879,284）——它是**全语料值域普查**不是分面计数，面里如实说明。
- **闭集来自语料普查**（2026-11-03 聚合普查：各桶 doc_count 之和=全语料，故值域完整）：timely {Yes,No} / submitted_via {Web,Referral,Phone,Postal mail,Fax,Email} / company_response 8 值（另 21 条投诉无此字段）/ state 63 码（50 州+DC+属地+武装部队码 AE/AP/AA+自由邦 FM/PW/MH）。**刻意不设墙**：issue（179 值）、company_public_response（10 桶、覆盖约 55%）、tags（3 值、多为 null）、zip_code。
- 数组过滤参数上游 `explode: true` → 线上是**重复键**；字符串值**绝不按逗号切**（语料公司名自带逗号）。分页令牌 `search_after` = `_meta.break_points["<页>"]` 的两值下划线连接（"<score>_<id>"）。
- 墙：size 1-100（上游硬帽）、frm 0-100000、日期 YYYY-MM-DD、四个闭集；`--field` 单独给（无 `--search-term`）= 静默无效返回全语料 → 本地 usage_error 拦下。
- 联想面线上是**裸 JSON 数组**（规范里建模成 SuggestResult 对象——两种形状都解析）；线上参数名是 `text`（规范写的 `suggest_text` 会得 400 `{"text": ["This field is required."]}`）。
- 辖域 **US**；限流 0.5/2（上游不公布配额）；TTL 检索 6h（语料日更）+联想 24h。

### 4.24 印度证券交易委员会执法令库（sebi.gov.in/sebiweb AJAX 片段）——P0：IN 执法令面 `in_sebi_orders`（0.3.35，2026-11-04；legal 域首个 IN 面）
- 端点：`POST https://www.sebi.gov.in/sebiweb/ajax/home/getnewslistinfo.jsp`（form-urlencoded 体=站点自家 16 字段全 body；响应=HTML 片段）。**公开列表页 GET 分页参被无视**——只有 AJAX 片段通道能翻页（册 231 定谳）。
- **无状态单一通道形**（2026-11-04 三轮 13 钉）：`next="n"` + `doDirect=<零基页>` + 过滤组同一 body——页 1/检索/日期窗/类目路由全走它（ip3 r3 钉：next=n+doDirect=0+search 与 next=s 等价；r1b：next="s" 是「重开检索」语义、**无视 doDirect** 恒回页 1——面内从不用 s）。
- 片段形状：首部隐藏输入（`totalpage` **值不带引号** `value=258`、`nextDel`=页宽 25 或 0、`nextValue`=1-based 回显）→ 页脚 `<p>&nbsp;1 to 25 of 6433 records</p>` → `<tr role='row'>` 行（Date + Title/href）→ `#@#` 分隔 + 面包屑（active_page 复述类目名）。
- 参数：`--category`（**11 类目 verbatim** slug→smid 闭集：sat_orders=1 / member_orders=2（默认，语料 6,433）/ settlement_board=3 / settlement_court=146 / rti_aa=4 / schemes=5 / ao_orders=6（12,020）/ court_orders=7 / special_courts=77 / quasi_judicial=133 / regulation_30a=138；smText 必须带类目官方名——研究册「缺一即异常」对 smText 被证伪（i5 同 25 行）但全 body 恒发不冒险）/`--search`（站点自家实体滤，Adani→17；maxlength 200）/`--from-date`/`--to-date`（**DD-MM-YYYY**——表单原生格式；2026-10 窗→5 令）/`--page`（1-based→doDirect=page-1）。
- 形状与坑：① **越末页=净空页**（`<p>No record(s) available.</p>`+nextDel=0，total 页脚缺席→None；**非吸附**——kz_gbd_ul 相反）；② 行=日期原文（"Nov 03, 2026"）+题+令 PDF 直链；③ 过滤跨页保持（r1 按排除法钉：search=Insider+doDirect=1（25 条仅 1 页）回净空页=过滤在、越末页在）；④ 类目语料量级差 6,433/12,020——totalCount 活体。
- PII：令文主体是公司/个人处罚对象——法定公示发布（co_sic 先例口径）。
- 辖域 **IN**；限流 0.5/2（上游不公布配额；诚实 agentdata UA 直连全 200——研究探针的 proxy+Chrome UA 通道被证伪不必要，KR hometax 先例）；TTL 12h（令库日更）；同主机与 company `in_sebi_intm` 共享 host 层桶；L4 活体 `--search Adani` 经 SDK 一发=17 令 p1/1（§18，l4/orders_adani.json）。

```
agentdata legal in_sebi_orders --search Adani
```


### 4.25 土耳其资本市场委员会行政执法双册（ws.spk.gov.tr IdariYaptirimlar，Swagger v2）——P0：TR 罚款面 `tr_spk_fines` + 交易禁令面 `tr_spk_bans`（0.3.36，2026-11-04；legal 域首个 TR 面）
- 端点：`GET https://ws.spk.gov.tr/IdariYaptirimlar/api/TumIdariParaCezalari`（罚款整册）+ `…/api/IslemYasaklari/Kisiler`（禁令人墙）+ `…/api/IslemYasaklari/Sirketler`（禁令公司墙）+ `…/api/IslemYasaklari/Sirket/{mersisNo}`（公司禁令边）。全部 keyless 裸 JSON 数组。
- **通道翻案（t1/t2 2026-11-04，tmp/probe-tr-spk-0336/）**：研究册（册 234）探针须 Chrome UA+代理+Referer——SDK 层全套证伪：诚实 agentdata UA 直连零附加头，七端点全 200（kr_hometax/in_sebi 先例）。
- 罚款整册形状：**一发 1.3MB = 全册 2,281 行 × 14 列 verbatim**（id…ihlal；上游无查询面——POST `IdariParaCezalari` 体 `{"yil":…}` 被静默忽略钉死；按年 GET 兄弟端点能答但整册一发时冗余）→ 本地扫：`--name`（contains，unvan——公司或人名）/`--year`（kurulKarar 年，2016→2026）/`--limit` 1-100。
- 罚款行为钉：**2,281 行中 1,281 行是自然人**（mkkSicilNo 掩码形 `28***449********`——人物明细端点 `/Kisi/{id}` 键=未掩码 MKK 号，公开面不给 → 人物行保两列不装明细，t2 答空钉）；unvan null 6 行；yasa（1 行）/madde（4 行）几乎恒 null——违规实质在 teblig（公报警条款）+ihlal；davaBilgisi Var 682/Yok 1,599 且 **yargilamaAsamasi 恰在 Var 行填值**（Dava açıldı/Yargılama sürüyor 406、Davanın reddi 263、kabulü 13）；tutar=TL 罚额（min 9,321 → max 362,123,139.86）；census（persons/firms/dava_var/year 跨）随 reason 出。
- 禁令形状：**双墙一次拉齐**（295 人 `{mkkSicilNo(掩码), isimSoyisim}` + 3 公司 `{mersisNo(16 位 MERSIS 主键), unvani}`），公司行自动补明细 GET——**禁令边=被禁股票** `{pay(发行人全名), payKodu(BIST 代码，如 ALKLC), kurulKararTarihi/No}`（禁令的实质；unvan 可带 "(N)" 后缀 verbatim）；冷调 = 2 列表 GET + 3 明细 GET。`--name` contains 覆盖人名/公司名/**被禁发行人名**（筛发行人即中禁令方行）；`--type` person|company。
- PII：处罚对象为公司与个人——法定公示登记册发布（co_sic/SEBI 先例口径），人名 verbatim 记录不另立实体。
- 辖域 **TR**（SDK 首个 TR 辖域，20→21）；限流 0.5/2（上游不公布配额）；TTL 24h 全 op（登记册姿态——随委员会决议长行）；同主机与 company `tr_spk_borsa` 共享 host 层桶（www.sebi.gov.in 一主机双 provider 先例）；L4 活体两发（§19，l4/fines_ferudun.json + l4/bans_company.json）。

```
agentdata legal tr_spk_fines --name "FERUDUN" --year 2025
agentdata legal tr_spk_bans --type company
```

### 4.26 俄罗斯央行非法金融警示册（cbr.ru UniDbQuery DownloadExcel 123126）——P0：RU 警示负面册面 `ru_cbr_warning_list`（0.3.37，2026-11-04；legal 域首个 RU 面）
- 端点：`GET https://www.cbr.ru/Queries/UniDbQuery/DownloadExcel/123126?FromDate=01/01/2014&ToDate={今天UTC MM/DD/YYYY}&posted=False`（美式日期序，%2F 编码直过；FromDate=01/01/2014 无害超发——册史自 2021-02 起；ToDate=今天 UTC，随每夜重建滚缓存键）。keyless，一发全册。
- **通道（t2 2026-11-04，tmp/probe-ru-cbr-0337/）**：诚实 agentdata UA 直连零附加头 → 200 + 干净 `PK\x03\x04`（研究期路径无需特殊处理）。**transport 扩 ⑨ 首启 `accept:'bytes'`**：体以无损 latin-1 串过栈（1 字节=1 字符——utf-8-replace 会以 U+FFFD 毒化 ZIP），provider 层 `.encode('latin-1')` 还原 + stdlib zipfile 解压（curl 栈文本解码毁二进制体 → usage_error 拦截；空 200 体走专属 upstream_unavailable 错）。
- 册形状：**一发 ~3.1MB xlsx = 27,635 行 × 12 列 verbatim**（2026-11-04 钉；2021-02-01→2026-11-03 跨；sheet 无 sharedStrings.xml 全 inline string；Excel 序列日期 epoch 1899-12-30 → ISO）。上游无查询面 → 本地扫族：`--name`（contains，Название）/`--inn`（ИНН 精确数字键）/`--site`（contains，**Сайт AND Адрес 双列**）/`--violation`（六种英文闭集）/`--type`（六型英文闭集）/`--limit` 1-100。
- 六违规种（verbatim 俄文，2026-11-04 钉）：Признаки "финансовой пирамиды" 14,054 / 非法证券从业者 7,356 / 非法放贷人 2,567 / 违规募资 116 / 非法平台运营者 16 / 非法保险活动 57——行保原文逗号/换行并置（**两行内嵌裸 \r\n** 原样保留），滤器拆段逐个匹配；六记录型 verbatim：Интернет-проект 22,798（占八成）/Юридическое лицо 3,030/Точка присутствия 924/Компания 818/ИП 64/Прочее 1。
- 行为钉：ИНН 仅 3,094/27,635 行有（互联网项目不带→null）；**互联网项目行的地址列载 t.me/*/workers.dev 前端**（站点列空）——`--site` 双列通吃即为此设；Регионы "0"（互联网项目行）保 verbatim 不解读；Дополнительно 语义未公布保 verbatim 不造义；record_id 采样行空→null。
- PII：FZ 115 框架下央行消费者保护警示册**法定公开**——名称/地址/站点 verbatim 转录（co_sic_sanctions/ie_revenue 先例口径），非泄漏个人数据。
- 辖域 **RU**（SDK 首个 RU 辖域，21→22）；限流 0.2/1（重单件主机，ie_revenue 静件姿态；同主机与 company `ru_cbr_credit` 共享 host 层桶）；TTL 24h（登记册姿态）；L4 活体一发（§20，l4/warning_pyramid.json）。

```
agentdata legal ru_cbr_warning_list --violation pyramid --limit 5
agentdata legal ru_cbr_warning_list --site t.me --type internet_project --limit 5
```


### 4.27 巴西央行特别机制册（olinda.bcb.gov.br regimes_especiais）——P0：BR 机构清算/接管负面册面 `br_bacen_regimes`（0.3.38，2026-11-04；legal 域首个 BR 面）
- 端点：`GET /olinda/servico/regimes_especiais/versao/v1/odata/Regimes?$top=10000&$format=json` 一发全册本地扫。keyless。**通道（2026-11-04，tmp/probe-br-bacen-0338/）**：诚实 agentdata UA 直连零附加头 → 200（Olinda 门族全开）。
- 册形状：**25 行 × 12 列 verbatim**——今日单态 **LIQUIDAÇÃO EXTRAJUDICIAL 全 25 行**（司法外清算=国家接管清算轨道；Inicio 02/08/2013→30/04/2026 dd/mm/yyyy verbatim）；行载清算组自家联络块（Responsavel 25/25/Emails/Telefones）——**验证面**：对上 CNPJ 即知机构在清算，联络块直通清算人。
- 键与滤器：**CnpjInstituicao 14 位全键 + CnpjRaiz 8 位根每行双载**——`--cnpj` 8/14 双收双匹配；`--name`（contains）；`--uf`（2 字母精确）；`--limit` 1-100 本地切片墙。空结果=**无特别机制在册**（合法阴性）。
- 辖域 **BR**（**非新辖域**——BR 早由采购面 `br_pncp_contracts` 在册，SDK 仍 22 辖域）；限流 0.5/4（礼貌出版权威面姿态；同主机 olinda.bcb.gov.br 与 company `br_bacen` 四面共享 host 层桶）；TTL 24h（登记册姿态）；L4 活体一发（§20，l4/regimes.json）。

```
agentdata legal br_bacen_regimes --limit 25
agentdata legal br_bacen_regimes --cnpj 33171211
```

### 4.28 巴西央行 RDR 投诉指数排名（www3.bcb.gov.br rdrweb）——P0：BR 机构消费者投诉指数面 `br_bacen_complaints`（0.3.39，2026-11-04）
- 端点：`GET /rdrweb/rest/ext/ranking`（期间目录 JSON：13 年 2014→2026）+ `GET /rdrweb/rest/ext/ranking/arquivo?ano=&periodicidade=&periodo=&tipo=`（每期间一发 `;` 分隔 cp1252 CSV）。keyless。**通道（2026-11-04，tmp/probe-br-bacen-0339/）**：诚实 agentdata UA 直连零附加头 → 200（tipo 空格经 quote_plus 成 `+` 上游照收）；CSV 走 transport bytes 通道（ext9 latin-1 无损往返→cp1252 自解）。
- **期间目录即轴（ghost 组合 204 零字节实证）**：`(ano, periodicidade, periodo, tipo)` 全对目录验证——墙在 wire 之前（usage_error 附可用组合+「older panels: pass an explicit --ano」提示）。**解析序=年优先**（live `--periodo 4` 翻案：不带年若跨年解析会静默落到 2016 BIMESTRAL p4 老面板——年默认=目录最新年，periodicidade/periodo 在年内验证）。默认=该 tipo 最新槽位（2026 TRIMESTRAL p3 banks / SEMESTRAL p1 consortiums，活体 2026-11-04）。
- 册形状：**schema 随时代漂移、行内 present-only**——banks 2019+（Top 15/Demais 两段、Conglomerado 行无 CNPJ、Banco/financeira 行 8 位根、answered/upheld/upheld_extrapolated/analyzed 计数族+CCS/SCR 客户族）；banks 2014-18（按客户规模分段、regulated_upheld/regulated_other/unregulated/complaints_total 族+**FGC 客户列**、月度期）；**consortiums（CNPJ AC 8 位根全行覆盖——唯一键全覆盖支、Administradora de consórcio 命名、consorciados 客户列）**。活体锚：banks 2026-T3 221 行（Top 15×15+Demais×206；73/221 带 Índice、**max 859.383,75=MW IP**（pt-BR 千分位+逗号小数→float 859383.75，小基数支付机构巨指数真值）；ITAU 集团 Índice 43,20→43.2）；consortiums 2026-S1 85 行（39 带 Índice、max 9.281,1）；2015 MENSAL p6 73 行（21 带 Índice、AGIPLAN 行 FGC=319）。
- 键与滤器：`--name`（contains，机构/管理公司名）；`--cnpj` 8 位根或 14 位全键（前 8 位匹配）；`--tipo banks|consortiums`（英文闭集→上游词）；`--ano/--periodicidade/--periodo`（目录验证）；`--limit` 1-100。**Índice 只对排名机构计算——诚实空→null 非 0**；行标签（3º/1º/Mês 值）verbatim。
- 辖域 **BR**（0.3.38 首入后第二面）；限流 0.5/4（**异主机 www3.bcb.gov.br 自立一桶**——与 olinda 册族分家）；TTL 24h 双 op（期间件发布即定稿）；L4 活体三发（§20，l4_cons/l4_2015.json）。

```
agentdata legal br_bacen_complaints --name ITAU --limit 5
agentdata legal br_bacen_complaints --tipo consortiums --name ADEMICON
agentdata legal br_bacen_complaints --ano 2015 --periodicidade MENSAL --periodo 6 --name AGIPLAN
```

### 4.29 美联邦能源监管委员会 eLibrary（elibrary.ferc.gov AdvancedSearch）——P0：US 能源全生命周期档案检索面 `us_ferc_elibrary`（0.3.50，2026-11-09）
- 端点：`POST https://elibrary.ferc.gov/eLibraryWebAPI/api/Search/AdvancedSearch` body {searchText, docketSearches:[{docketNumber, subDocketNumbers:[]}], dateSearches:[{dateType, startDate, endDate}], resultsPerPage, curPage}。keyless（检索册 285 候选 9 分 P0 位）。
- **通道（2026-11-09，tmp/probe-sdk0350/ p01/p15）**：**Cloudflare UA 指纹门**——礼貌 agentdata UA=403，Chrome UA+Accept+Origin+Referer 全浏览器头套件=200（afdb ext-8 家族，头套件常驻 provider）。totalHits=**4,722,924 档 1980→**（FERC 监管全生命周期：管道证书 CP-*/水电执照 P-*/费率案/指令/评论）。
- 键与滤器：`--text`（searchText，缺省=上游自家 "*" 通配）、`--docket`（子档后缀 verbatim：CP17-101 或 CP17-101-007）、`--date-type` 四值闭集（filed_date/issued_date/posted_date/created_date）+`--date-from/--date-to`（**双给或双缺**，YYYY-MM-DD 历法验证）、`--page`（curPage）、`--limit` 1-1000（resultsPerPage 实测顶）。滤器可组不合=all。
- 行为钉：**acesssionNumber 保上游自拼三 s 照录**（官方键——join 上游下载/深档）；docketNumbers[] 数组原样；filedDate MM/dd/yyyy 原样；行 verbatim minus "reference" 内部对键；PDF 骑下载端点 SDK 域外（coordinates-only）。
- 辖域 **US**；限流 0.5/2；TTL 12h（活检索语料）；L4 活体一发（§22，l4/ferc_docket.json）。

```
agentdata legal us_ferc_elibrary --docket CP17-101 --limit 5
agentdata legal us_ferc_elibrary --text "aliso canyon" --limit 5
```

### 4.30 爱尔兰游说登记册（api.lobbying.ie）——P0：IE 游说申报检索面 `ie_sipo_lobbying`（0.3.50，2026-11-09）
- 端点：`GET https://api.lobbying.ie/api/Search`。keyless（册 300 候选 9 分 P0 位；SIPO=Standards in Public Office Commission——2015 规范法下的游说登记册）。
- **通道（2026-11-09，tmp/probe-sdk0350/ p02）**：无门无配额——但 **13 参全强制契约**：queryText/subjectMatters/subjectMatterAreas/publicBodys/jobTitles/returnDateFrom/returnDateTo/period/dpo/client/responsible/lobbyist/lobbyistId + currentPage/pageSize，缺任一或该送显式空串处送 null（call_provider 丢参）即 **404 不 400**。面侧全送显式空串（空串语义=不过滤）。
- 册形状：Total=**123,591 申报**（2026-11-09 活体）；行=19 键投影（Period/PeriodName/SubjectMatter*/NilReturn/IsOnBehalfOfClient/SubmittedDate/CeaseLobbying/…）+ **Lobbyist/Clients/Dpos 三对象 verbatim——Lobbyist.CompanyRegistrationNumber=CRO 公司键**（与公司册 join 通道，reland IE 双面闭环）。
- 键与滤器：`--query-text`/`--client`/`--dpo`/`--public-bodys`/`--period` 透传；`--return-date-from/--return-date-to` **DD-MM-YYYY**（ISO 送上游=500，本地格式墙前置）；`--page`（currentPage）、`--limit` 1-1000（pageSize）。
- 辖域 **IE**（ie_revenue 后第 2 面）；限流 0.5/2；TTL 24h（登记册姿态）；L4 活体一发（§22，l4/sipo.json）。

```
agentdata legal ie_sipo_lobbying --query-text energy --limit 5
agentdata legal ie_sipo_lobbying --return-date-from 01-01-2026 --return-date-to 31-12-2026 --limit 5
```

### 4.31 爱沙尼亚党产监察署（erjk.ee /et/api）——P0：EE 党产双面 `ee_erjk_quarterly_reports`/`ee_erjk_election_reports`（0.3.50，2026-11-09；legal 域首个 EE 面）
- 端点：`GET https://erjk.ee/et/api/quarterly-reports/queries/receipts?party_id=all&category_id=all&period=show_all`（**一发 455 行党×期×类目矩阵**）+ `GET /et/api/quarterly-reports/parties`（18 行党册）+ 发现链 `GET /et/api/events/{event_id}/organisation-reports/{organisation_id}`（[{report_id, report_title}]——Põhiaruanne=主报告/Täiendaruanne=补充）+ 本体 `GET /et/api/events/reports/{report_id}?report_type=receipts`。全 keyless。
- **通道（2026-11-09，tmp/probe-sdk0350/ p03-vs-p03b/p12/p13/p14）**：无门无配额——但 **/et/ 语言前缀墙**：裸 /api/* 答 301 重定向（p03 24KB 重定向壳 vs p03b 200 干净体），工作基址 erjk.ee/et/api/*。
- 册形状：季报矩阵 455 行（18 党 × 期 2013→ × 类目；party_id 162=Eesti Iseseisvuspartei/period 2013/category 111 Rahaline annetus/amount **"1400.00" 字符串**→float 本地转）；选举报告**按 "姓名 DD.MM.YYYY" 人键字典**→本地摊平 rows[]{person, birthdate, payment_date, receipt_group, payer, **reg_code=RIK 商业注册键**（与公司册 join）, amount}。
- 键与滤器：季报 `--party-id`（党册 id 或 all）/`--period`（YYYY 2000-2100 或 show_all）/`--limit` 1-100 本地；选举 `--report-id` 直取或 `--event-id+--organisation-id` 发现对（Põhiaruanne 优先，available_reports 回显）/`--limit` 1-500 本地。事件轴 2025 地方议会选举 event_id=8345、2024 欧洲议会 8191、2023 国会 6892（p03b）。
- PII：自然人捐款人行（姓名+生日+金额）=爱沙尼亚党产法定公开申报照录（public interest 姿态，co_sic 先例）。
- 辖域 **EE**（**SDK 首个 EE 辖域，27→28**）；限流 0.5/2；TTL 矩阵/发现 24h + 报告本体 7d（发布冻结）；L4 活体一发（§22，l4/erjk.json）。

```
agentdata legal ee_erjk_quarterly_reports --party-id 162 --limit 5
agentdata legal ee_erjk_election_reports --report-id 494641 --limit 10
```

### 4.32 乌克兰国家预防腐败署党册（politdata.nazk.gov.ua /api/v2）——P0：UA 党产双面 `ua_nazk_parties`/`ua_nazk_party_reports`（0.3.50，2026-11-09；legal 域首个 UA 面）
- 端点：`POST https://politdata.nazk.gov.ua/api/v2/parties` + `POST /api/v2/party/{party_id}/reports`，body {page, pageSize, draw}，results={list, count}。全 keyless（册 299 候选 8.5 分 P0 位；NAZK politdata v2 平台）。
- **通道（2026-11-09，tmp/probe-sdk0350/ p04）**：无门无配额——但 **全 POST 契约**（每端点 GET=404）与 **pageSize 服务端钳制**（送 10 回 20）：面送 verbatim、count 回读真实（载荷墙不是限速线）。**NOT data.nazk.gov.ua**——申报库主机本网络 egress-blocked，另案盯守（politdata 是党册侧，两主机分立）。
- 册形状：党册 count=**321 党**（行 verbatim：id=**uuid 键 party_reports 面**/code 登记号/name/head_info 具名党务/register_address/contacts）；报告清单窗 2021→2026Q3，行内嵌 **public_summary（上游算好的类目聚合收支 sums+row_counts——零额外调用）**+report_type/year/quarter/is_party_office（地方党部同清单）。
- 键与滤器：parties `--page`/`--limit`（pageSize 1-100，服务端钳制如实回显）；party_reports `--party-id` **必给**（uuid）+`--page`/`--limit`。
- 辖域 **UA**（**SDK 首个 UA 辖域，28→29**）；限流 0.5/2；TTL 24h 双面（登记册姿态）；L4 活体一发（§22，l4/nazk.json）。

```
agentdata legal ua_nazk_parties --limit 5
agentdata legal ua_nazk_party_reports --party-id d0f1e224-e3de-45a2-8d12-43e4e9faee92 --limit 5
```

### 4.33 法国竞争管理局罚款册（data.gouv.fr 官方镜像）——P0：FR 反垄断罚款面 `fr_adlc_sanctions`（0.3.51，2026-11-09；legal 域首个 FR 面）
- 端点：两跳链全 keyless——① `GET https://www.data.gouv.fr/api/1/datasets/entreprises-sanctionnees-financierement-par-lautorite-de-la-concurrence-depuis-2009` 解析最新 csv 资源；② 资源 URL **带构建戳每次更新滚动**（`…/20261108-110109/sanctions-depuis-2009.csv`）→ **transport 扩 ⑩ 绝对 URL 直取**（ca_osb 先例），dataset TTL 1h + csv TTL 24h（月度构建期间冻结）、timeout 120s。
- **通道（2026-11-09，tmp/probe-sdk0350/l5/ p01+p02+p09）**：权威自有域 autoritedelaconcurrence.fr 本出口 egress-blocked——官方 data.gouv 组织是活通道；同形伪装域 autorite-concurrence.fr 全栈死，勿走。无门无配额。
- 册形状：**1,208 行×5 列**（2026-11-08 构建：id_decision/Entreprise/Montant individuel/Montant total/Annee）；金额**十进制串→float 本地转**（"10000000.0" 与 "12670000" 混形；ee_erjk 先例），空格→None；BOM U+FEFF lstrip。
- **口径（本面核心）**：**总额≠行和，两官方数并载不互算**——Montant total 是案级数（每行重复）而 individuel 是行级份额：26-D-05 行和 15,260,000 vs 册自报 12,670,000；15-D-19 案级 €672,332,000（Geodis/SNCF 各 €196,062,000>La Poste €99,186,000）。照录，永不互算。
- 键与滤器：`--entreprise`（Entreprise 列 casefold 子串）/`--id-decision`（精确 case-insensitive "26-D-05"）/`--year`（≥2009 墙——册自题 "depuis 2009"）/`--limit`（1-200，全过滤**本地**——整册一发）。
- 辖域 **FR**（legal 域首面——fr_recherche 属 company）；限流 0.5/2。

```
agentdata legal fr_adlc_sanctions --id-decision 26-D-05 --limit 5
```

### 4.34 意大利监管局决定库（www.arera.it atti e provvedimenti）——P0：IT 五网监管决定面 `it_arera_decisions`（0.3.51，2026-11-09；**SDK 首个 IT 辖域**）
- 端点：`GET https://www.arera.it/atti-e-provvedimenti`（裸 TYPO3 服务端渲染；keyless；accept:text；timeout 60s）。ARERA 监管意大利五网——电/气/水/废/区供热——决定库 1996→今日。
- **通道（2026-11-09，tmp/probe-sdk0350/l5/ p03+p09）**：**无门无 WAF**（ARCEP/CRE 表亲中最干净——裸 urllib 缺省头全通）。1,560 页×10 行/页，**计数在 pager**："Numero pagine: `<b>`1560`</b>` per `<b>`15599 risultati`</b>`"（千分位点剥）。
- 墙（全本地）：**tipologia 九词封闭集精确匹配**（Delibera 11,851/Determina 2,125/Consultazione 1,056/Parere 227/Memoria 174/Relazione 59/Rapporto 41/Segnalazione 36/Altro 27——配方逐门实测，非前缀游戏）；anno 1996→当年（册自下拉 32 档无断年）；page≥1。
- **单文档形确定性单卡**：anno=2022&numero=312&tipologia=Delibera 活证恰好一卡=312/2022/R/eel。行=服务端渲染卡五则量：detail（/dettaglio/<YY>/<NNN>-<YY> 站内锚）/tipologia/date（DD/MM/YYYY verbatim）/**sigla 硬键**（NNN/YYYY/SETTORE）/oggetto（html.unescape）。
- **PDF 路径不拼 sigla**——fileadmin 命名跨纪元漂移（2026: 398-2026-A.pdf；1996: 3-96.pdf），真径在详情页（SDK 域外，面出 detail 锚即止）。settore 隐藏域 verbatim 透传（码空间是表单自家的未钉死）。
- 辖域 **IT**（**SDK 首个 IT 辖域，29→30**）；限流 0.5/2；TTL 12h。

```
agentdata legal it_arera_decisions --anno 2022 --numero 312
```

### 4.35 美国商品期货交易委员会执法行动册（www.cftc.gov Drupal views）——P0：US 期货执法面 `us_cftc_enforcement`（0.3.51，2026-11-09）
- 端点：`GET https://www.cftc.gov/LawRegulation/EnforcementActions/index.htm`（Drupal 服务端渲染 views 表；keyless；accept:text；**ext-8 全浏览器头套件常驻 provider**）。
- **通道（2026-11-09，tmp/probe-sdk0350/l5/ p04+p08）**：**UA 指纹门且当日漂移实证**——research 探针（p04，早）裸 UA 200→同日 p08（晚）裸 UA **403**→全浏览器套件 200（ext-8 与 us_ferc 同族）。**三个走不通的出口**：solr-search 端点 Cloudflare 后、publicreporting.cftc.gov 域名转售死、data.cftc.gov egress reset——views 表是唯一活面。
- 册形状：**页即纪元**——10 行/页、?page=0..260（page 260 止于 1995-07-27 MG Refining and Marketing $2.25M=册底）≈2,610 件 1995→2026；行=**`<time datetime>` ISO+MM/DD/YYYY verbatim**+release_path（/PressRoom/PressReleases/… 站内锚）+**release_number=锚尾**（官方件号 9320-26）+title（&amp; 与尾空格 unescape+空白归一）+related_docs[]{url（/media/ 直链）, label（Final Judgment/Consent Order…**单行至多 6 实钉**）}；行须 time+release 双要素（表头行自然落选）。
- 墙：year 1995→当年；**1998 断年墙**（年度下拉自缺 1998——历史断年如实记录）；page≥0（**0 基**上游原样）；越末页=空表如实报非吸附。
- 辖域 **US**；限流 0.5/2；TTL 12h（随新闻稿更新）。

```
agentdata legal us_cftc_enforcement --year 1995 --page 260
```

### 4.36 墨西哥全国银行证券委员会金融制裁册（apim-servicios.cnbv.gob.mx Azure APIM）——P0：MX 金融执法面 `mx_cnv_sanctions`（0.3.55，2026-11-12；**legal 域首个 MX 面**）
- 端点：`GET https://apim-servicios.cnbv.gob.mx/sanciones/v1/api/sanctions`（keyless-by-publication——APIM 订阅键 `Ocp-Apim-Subscription-Key` 硬编码于公开 React 前端 bundle main.70a7baf4.js env 对象，AU ACMA 族「发布即匿名」；**同 bundle 另泄露一枚 OpenAI sk-proj- 键=他人凭证，绝不携带不复制全文**）。
- **通道（2026-11-12，tmp/probe-sdk-0355/）**：**分页全在响应头**——体=裸 JSON 行数组（无信封无 total 字段），`x-total-items`/`x-total-pages` 报过滤集总数（11,593 行 2026-11-12，自 2026-11-10 册 11,597 漂移）→ **transport ext-11 `resp_headers` 首户**（op 声明即回响应头）；请求头分页 `X-Page-Number`（**0 基**）+`X-Page-Size`（10-1000，bundle pageSizeOptions 10/20/50/100/500/1000）+可选 `X-Order-Field`/`X-Order-Type`（ASC|DESC——imposedOn 双向实测：DESC 头行 2026-09-30、ASC 头行 2017-05-09）。
- **缓存裁定：op 永不缓存**——全分页态骑头、URL 逐页恒同，(op, params) 缓存键必把第 5 页递成第 0 页的体；ext-11 只在 miss 路路面（缓存回放无头=totals None 不伪造，`totals_from_headers({})→(None,None)` 钉死）；0.5 rps 档让免缓存走查保持礼貌。
- 册形状：行 11 键 verbatim——`obligatedSubject`（受监管实体全名=**公司 join 键**）/`sector`/`subSector`/`type`（Multa (Sanción Pecuniaria)/Amonestación…）/`amount`（**数值 MXN**）/`conduct`（违规文）/`imposedOn`+`publishedOn`（YYYY-MM-DD 双日期轴）/`pagado`（缴纳旗）/`officeNumber`（CNBV 文号）；覆盖 2014-01-10 Lineamientos 以降**含非监管 AML 面**（Centros Cambiarios / Transmisores de Dinero / SOFOMES E.N.R.——他册不载的差异化面）。
- 墙：page_number ≥0（0 基上游语义 verbatim）；page_size 1-1000（bundle 顶）；order_type 必 ASC|DESC 且 **order_type 须伴 order_field**；`headers_sent` 回显**剥除 APIM 键**（公开键上信封=噪音+伪 credential 观感，测试钉 `Ocp-Apim-Subscription-Key` 不出现在信封 JSON 全文）。
- walk-away：fallback 主机 publicacion-sanciones-service.cnbv.gob.mx/api（bundle isUsingFallback）未接线；sectores 枚举端点 …/pes/v1 未接线（无已验证需要）；detail `/sanctions/{id}/detail`（casfimKey+personType Moral/Física+yearOfOccurrence）=后续面。
- 辖域 **MX**；限流 0.5/2；**无 TTL（op 设计性免缓存）**。

```
agentdata legal mx_cnv_sanctions --page-size 3 --order-field imposedOn --order-type DESC
```

### 4.37 墨西哥联邦行政秘书处在禁公务员册（datos.gob.mx CKAN DataStore）——P0：MX 公务员廉政负面面 `mx_sabg_sanctioned_servants`（0.3.55，2026-11-12）
- 端点：`GET https://www.datos.gob.mx/api/3/action/datastore_search?resource_id=d5da6695-1a3b-4a86-93e2-4297e9463370`（servidores_publicos_sancionados_vigentes，SABG 月更）。
- **通道（2026-11-12，tmp/probe-sdk-0355/）**：**datastore 旁路**——直连 CSV 下载（repodatos.atdt.gob.mx，Akamai edgesuite）本网络全栈 403，但 CKAN datastore 把整册内联成 JSON，keyless 经 www.datos.gob.mx 可读；普通 agentdata UA 直过。
- 册形状：在禁快照 435 行（2026-11-12；**历史已解禁档在 PDN S3 ZenEdge 挑战门后=另一案，不本面**）；行 13 列 verbatim：`expediente`（案号）/姓名三段（`apellido_paterno`+`apellido_materno`+`nombre`）/`autoridad`（裁决体）/`dependencia`（部会）/`sancion_impuesta`（Inhabilitación）/`causa`（Abuso de autoridad…）/**`inicio`→`fin` 在禁窗**（判行活性的两日期——fin 已过=行离册）/`ley`（LFRASP 法源）。
- 查询语义（实测）：`q`=全文（Abuso→78 行）；`filters`=JSON 字段→值精确（`{"ley": "LFRASP"}`→364）；`sort`="fecha_resolucion desc" 式；offset 翻页；`include_total` 恒送——total 随每响应回（在禁册规模恒在场）。
- 墙：limit 1-1000 礼貌帽（CKAN 墙 32000、整册才 435——防手滑拉顶）；filters 须 dict 形（CLI JSON 文本通道→dict 归一，坏 JSON/非 dict 形拒）；字符串值 trim（idb 同款归一）。
- PII 立场：法定公示原文照录（姓名/案号/事由）——ie_sipo/ie_revenue 族先例；**不建人级实体**。
- 辖域 **MX**；限流 0.5/2；TTL 24h（月更快照）。

```
agentdata legal mx_sabg_sanctioned_servants --q Abuso --limit 3
```

### 4.38 荷兰司法判例公开库检索（uitspraken.rechtspraak.nl /api/zoek）——P0：NL 判决语料面 `nl_rechtspraak_search`（0.3.55，2026-11-12；**legal 域首个 NL 面**）
- 端点：`POST https://uitspraken.rechtspraak.nl/api/zoek`（keyless POST；idempotent 读语义）。
- **通道（2026-11-12，tmp/probe-sdk-0355/）**：**严格 PascalCase 体每一键必到**——缺 Instanties/Datum*/Advanced/CorrelationId 任一、空 SearchTerms、非 zt0 Field（zt1-zt5 全试）、非空 Contentsoorten 均答 HTTP 200+Angular mededeling 错误 HTML（非 JSON——2026-11-02 册记的 IIS-302 现落在 SPA 路由）；本面只送唯一已验证形；POST 读语义=参数即体（call_provider 路由 method=POST op 非路径参数入 JSON 体）。
- 册形状：~479k 公开判决（"verzoek"→478,767，2026-11-12）；`{ResultCount, Results[], FacetCounts?}`——行 17 键：**`TitelEmphasis` 即 ECLI**（join 键）/`DeeplinkUrl` 直链/`InterneUrl`/`Uitspraakdatum`+`Publicatiedatum`（DD-MM-YYYY 文本）/`GerechtelijkProductType`（uitspraak|conclusie——法律总长意见流 18k 行）/`Tekstfragment`/`Rechtsgebieden`/`Proceduresoorten`/`Vindplaatsen`/`Publicatiestatus`/`IsInactief`；**册至 1847**（UitspraakDatumAsc 头行 19-03-1847）；`pdf_url` 逐行派生（ECLI 冒号→下划线 `/api/pdfdownload/…`——真 ECLI 实测 %PDF-1.7）**不取二进制**（PDF=批管线事务）；`facets=True` 同呼六轴 FacetCounts（Contentsoorten/Rechtsgebieden/Instanties/Proceduresoorten/DatumPublicatie/DatumUitspraak——省第二来回）。
- **CorrelationId 裁定**：上游要求在场但不相关的客户端遥测——per-call uuid 会碎缓存键，故按请求体自身 md5 定长 32hex 摘要（同形请求=同键；测试钉共享缓存下两连呼仅 1 发）。
- 墙：`q` 必填（空 SearchTerms=mededeling 错误页，空册走查=批事务）；sort_order 封闭四集（Relevance/PublicatieDatumDesc/UitspraakDatumDesc/UitspraakDatumAsc 全实测）；page_size 1-200 本地帽（150 上游实测无钳制）；start_row ≥0。
- walk-away：旧 OAI data.rechtspraak.nl 面维持退役（404）；详情页=3.9KB SPA 壳永不爬（坐标全在行内）。
- 辖域 **NL**；限流 0.5/2；TTL 24h（判决发布后静态）。

```
agentdata legal nl_rechtspraak_search --q onrechtmatige --page-size 3
```

### 4.39 韩国国家法令数据库检索（law.go.kr /lssc/lawSearchList.re）——P0：KR 法令面 `kr_law_statutes`（0.3.56，2026-11-12；**legal 域首个 KR 面**）
- 端点：`POST https://law.go.kr/lssc/lawSearchList.re`（keyless form-urlencoded POST；idempotent 读语义）。
- **通道（2026-11-12，tmp/probe-sdk-0356/）**：**HTML 片段即载荷**——响应是服务端渲染的表格片段非 JSON；op 带被 `accept:"text"`（nl_rechtspraak 先例：call_provider 对无旗 op 的 2xx 非 JSON 一律疑 AWS WAF 挑战——accept:'text' 声明「HTML 页就是数据」）；诚实 agentdata UA 直过零附加头。
- 册形状：现行法令全库（총 6,842건 在 총 건수 行出现时照录；**活片段无 total 回声——有才报绝不伪造**）；行=`<a onclick="lsViewWideAll('법령ID','시행일자',…)">` 锚+`title` 全文（`군사법원법\n[시행 미정] [법률 제22013호, 2026. 9. 29., 일부개정]` 实锚）；**lawId=连接键**（详情页 lsViewWideAll 首参）、efYd=시행일자、title 内 [시행/공포 메타]（제N호/日期/일부개정 전부개정/new 제정/시행 미정）本地拆解。
- 查询语义（实测）：`q`→`lawNm`（section=lawNm 表单族）；p9="2,4"+p18="0"+p19="1,3" 闭集烤死（verified body only——其余组合未探不送）；`ef_yd` 99990101=哨兵「시행 미정」（未施行法令的 시행일자 位）；`outmax` 1-100 本地帽；`page` 1 基。
- 墙：`q` 必填（空 lawNm=上游整册枚举=批管线事务）；重复锚（同 lawId 两行=link+row 变体）不合并照录；PDF/全文=详情页事务非本面。
- 辖域 **KR**；限流 0.25/2；TTL 24h（法令施行后静态）。

```
agentdata legal kr_law_statutes --q 상속세 --page-size 3
```

### 4.40 韩国判例检索（law.go.kr /lssc/precViewList.re）——P0：KR 判例面 `kr_law_precedents`（0.3.56，2026-11-12）
- 端点：`POST https://law.go.kr/lssc/precViewList.re`（同 provider 双 op 面；keyless form-urlencoded POST；idempotent 读语义）。
- **通道**：同 4.39（HTML 片段即载荷，accept:"text"）；锚形与法令面分道——判例锚带 `javascript:precView('사건번호',…)` 前缀（statutes 锚无 javascript:——双面锚形分立的法律）。
- 册形状：判例目录（行=`<a href="javascript:precView('2002두9292',…)">`+`title`（`부가가치세부과처분취소\n[대법원 2003. 12. 12. 선고 2002두9292 판결]` 实锚）；**caseNo（사건번호）=连接键**；[법원 date 선고 caseNo 판결] 法院/宣判日/案号/文书类元组本地拆解；无 meta 行（title 缺 [..] 块）诚实空档不造）。
- 查询语义（实测）：`q` 全文族；outmax 1-100；page 1 基；表单族与 statutes 共享宿主差异仅 section/锚形。
- 墙：`q` 必填；判例全文（precView 目标）=详情页事务非本面；无 total 回声同律——绝不伪造。
- 辖域 **KR**；限流 0.25/2；TTL 24h（判例宣告后静态）。

```
agentdata legal kr_law_precedents --q 부가가치세 --page-size 3
```

### 4.41 ES BOE 官方国家公报日刊目录面（2026-11-12，agentdata 0.3.57）——legal 域首个 ES 面（es_borme 属 company；www.boe.es 同主机跨域双 provider）

#### `es_boe_sumario` — 单出版日全目录（辖域 ES；www.boe.es/datosabiertos/api/boe/sumario/{YYYYMMDD}；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 单出版日 BOE 全目录——行键 **identificador（BOE-A-…=THE key）**+control（部委文号）+titulo+url_xml/url_html+url_pdf{bytes,paginas}（**szBytes/szKBytes 上游字符串本地 int 铸形**）；条目全文（item 级 xml.php 恒 XML 无视 Accept）=第二面非本面（kr_law 二面裁定）；档案深至 1960s（1965-01-05 全日实测） | B（2026-11-12 活探 tmp/probe-sdk-0357/——11-10 全日 259 条、T 日 210 条、T 段 TRIBUNAL CONSTITUCIONAL·Sentencias·BOE-A-2026-23751） |
| 通道 | ✅ JSON 通道走**内容协商**——Accept: application/json 即 SDK 默认头（裸无 Accept 答 400 XML）；www.boe.es host 层桶与 es_borme（company）共享（同主机跨域双 provider——tr_spk/tr_spk_borsa 先例），礼貌档按 host 计 | B |
| 册形状 | ✅ **四种嵌套形**（departamento.item / epigrafe[].item / texto.item / texto.epigrafe[].item——T 段嵌最深）+容器层 dict-OR-list（singleton-collapse 族）——`_as_list` 归一+`_walk_items` **depth-blind 递归 census 对账**：walked_items≠parsed items=reason 带 ROW SHAPE DRIFT（形漂显形为缺口而非丢行）；行带 seccion/departamento/epigrafe 面包屑 | B（四形 fixtures 离线钉 test_flat_0357） |
| 墙 | ✅ date YYYY-MM-DD 真历日+未来日拒（「未出刊」绝不伪装「无刊」）；section 九段闭集（1/2A/2B/3/4/5A/5B/5C/T，大小写折叠）本地滤；limit 1-100 本地切片（census 恒报全日）；**周六/往期节假日=404 XML**（"La información solicitada no existe"）→notFound→published=false 结构化永不重试 | B（周六 2026-11-07 负例活探） |

命令面：

```bash
agentdata legal es_boe_sumario --date 2026-11-10 --limit 5
agentdata legal es_boe_sumario --date 2026-11-10 --section T
```

### 4.42 CA 省级证券执法双面（2026-11-13，agentdata 0.3.58）——legal 域 CA 省级证券轴破零（ca_sema 联邦制裁册后；ASC 执法库+BCSC 纪律名册成对）

#### `ca_asc_enforcement` — 阿省证监会执法库元数据面（辖域 CA；www.asc.ca→platform.cloud.coveo.com Coveo 三跳；token TTL 12h / search TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ ASC 执法文件库（notices/decisions/orders/enforcement pipeline）——2001→今日，totalCount 7,304 **数的是带重复索引**（÷3≈2,435 唯一档）；行=title/clickUri（cm.asc.ca PDF）/issuer/category/content_type/date（z95xcreateddate epoch ms→ISO）/is_archived/investor_alert/file_ref | B（2026-11-13 活探 tmp/probe-sdk-0358/——三跳链端到端+3× 重复矩阵） |
| 通道 | ✅ **Coveo 三跳**：GET /coveo/rest/token 铸 JWT（claims 带 organization=albertasecuritiescommissionprod2a34tiy7、exp=24h）→本地 base64url 解 payload 取 org→POST platform.cloud.coveo.com/rest/search/v2?organizationId={org} Bearer+JSON——**云端直打**（站内代理 /coveo/rest/v2/query 404 实测，站自家 JS 亦打云端）；绝对 URL 立面 org 烤进查询段（ukec 律）；token 缓存 12h（24h exp 窗内安全）、缓存键钉 org 常量不随 token 刷新分叉 | B（token 一次铸造+双搜索键离线钉 test_flat_0358） |
| 墙 | ✅ limit 1-100 本地礼貌层（Coveo 自家墙 1000）；**每档一页答 3×**——clickUri 去重首胜+duplicates_dropped 计数；legacy 脏题名 'Q:\SCC_ADM\…' 文件路径**原样保留**（题名即历史记录——is_legacy_path_title 旗标+页级 junk_titles 计数，剥除 ruled out）；z95xpdoproceedingdate -17955907200000 年-1400 哨兵不映射 | B |
| 边界 | ✅ **纯元数据面**——cm.asc.ca PDF 对非浏览器客户端 403（本 egress 实测）：行带 documentId+Uri，PDF 二进制归 harvest 层（kr_law 二面裁定） | B（rawfile 403 活探） |

#### `ca_bcsc_disciplined` — 卑诗证监会纪律当事方名册面（辖域 CA；gateway.bcsc.bc.ca form-POST 独通道；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ BCSC 纪律当事方名册——1,834 行全库（recordsTotal 回显配额）；行=当事方名/item_type='Disciplined Party'/date（Order Date）/pdf_links（directLinkUrl1-3 对 www.bcsc.bc.ca 绝对化）/news_release_number/order_effective_date/reporting_issuer/abstract | B（2026-11-13 活探 tmp/probe-sdk-0358/——全库 1,834+行 1 Posen Order Date 2026-11-02） |
| 通道 | ✅ **form-POST 独通道——JSON 体→500 实测**（通道即门）：17 键浏览器实测体 verbatim——draw/start/length+order 日期降序+search[value]+IndexName+FilterTags[]/TemplateIds[] GUID 对（钉纪律册模板）+**SearchFields[]×3**（重复键=transport urlencoded 通道 doseq 形，本批新增）+Facets[0][*]；Origin/Referer 浏览器语境头+agentdata UA 诚实保留 | B（JSON-body 500 对照活探） |
| 墙 | ✅ **空串≠缺键**——search[value] 空串=全库载体、缺键=静默空页（线上契约）；party_type 词表=站自家 facet 值本端不可枚举（'Company'→532 实测）；limit 1-100/offset≥0；date 'Nov 2, 2026'→ISO **手写月表**（strptime %b 地区敏感）；无 facets 回显块=体契约漂移信号（shape 卫兵带 500 提示） | B（facets 缺席负例离线钉 test_flat_0358） |
| 口径 | ✅ 零命中=干净筛查（reason 明示）；PII=public-enforcement 语义（受制裁当事方名照录——ca_sema/occ 先例）；**ca_amf（魁省 AMF）同批缓收**——lautorite.qc.ca 对非浏览器客户端 CF 403（tr_ekap 先例），下批重检 | B |

命令面：

```bash
agentdata legal ca_asc_enforcement --q 'Thomson' --limit 5
agentdata legal ca_bcsc_disciplined --q 'Posen' --limit 3
agentdata legal ca_bcsc_disciplined --party-type Company --limit 5
```

### 4.43 法国金融市场监管局执法/自律双面（2026-11-13，agentdata 0.3.59）——FR 第二 legal 机关（fr_adlc 竞争轴后的金融监管轴；REST listing 双端点单发全量）

#### `fr_amf_sanction` — AMF 制裁决定公布册面（辖域 FR；www.amf-france.org/fr/rest/listing_sanction/{theme}/{from}/{to}；TTL listings 24h / taxonomy 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ AMF 官方制裁公布册 REST 通道全量——454 行单发无分页；行=sanction id（SAN-2026-07）/date（2026-07-23）/amount（'210 000 €' 文本照录）/parties 多方 `<br/>`-split 拆行/recours oui\|non→bool/pdf 相对路径本地绝对化 | B（2026-11-13 活探 tmp/probe-sdk-0359/） |
| 通道 | ✅ GET REST listing——`{"data":[cards]}` 顶包装、infos 嵌一层（11-03 站册书形已漂=今日活体法）；12-tid 词表本地铸形 resolve_theme casefold 归一；'all/all'≡0/9999999999（全史窗） | B |
| 墙 | ✅ theme 闭集墙（未知词=上游 'unknown theme'，本地先拦）；日期 ISO YYYY-MM-DD 或 unix 秒双形（其余本地拒）；date_from>date_to 本地墙；**单发全量无分页**（上游无分页参数——limit 本地切片） | B（三墙活探） |

#### `fr_amf_transaction` — AMF 交易/自律公告册面（辖域 FR；同栈 /fr/rest/listing_transaction；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 交易/投资者警示公告册 138 行同形通道；行=TRA-2026-05/actor（'M. Thierry Marie' 人名照录）/amount（'15 000 &euro;' HTML 实体→'15000' 数字串→float 本地铸形） | B（活探） |
| 墙 | ✅ 双面同 12-tid 词表+三墙同栈；amount HTML 实体剥离律（&euro; 家族） | B |

命令面：

```bash
agentdata legal fr_amf_sanction --theme all
agentdata legal fr_amf_transaction --theme all
```

### 4.44 欧盟法院判例检索（infocuriaws.curia.europa.eu elastic-connector）——2026-11-13，agentdata 0.3.59——legal 域首个 EU 面（CELEX→EUR-Lex 桥）

#### `eu_cijeu_search` — CJEU 判例元数据检索面（辖域 EU；POST /elastic-connector/search DSL 单通道；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ CJEU 判例（jurisprudence tab）元数据检索——'state aid' totalHits 5,049；行 camelCase→snake 本地映射（logicDocId→logic_doc_id 族）；**CELEX→EUR-Lex 桥** evidence=`https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:{celex}` | B（2026-11-13 活探 tmp/probe-sdk-0359/） |
| 通道 | ✅ POST DSL 全键体 verbatim——searchTerm/multiSearchTerms[]/pagination{pageNumber **0 基**+pageSize+from/to **1 基窗**（from=p·size+1 本地铸形）}/language **UPPER**（'en'→'EN'，小写=500）/tabName:'jurisprudence'/isAllTabsRequest/ecli:''/publishedId:''/usualName:''/logicDocId:''/repJurExpand/advancedFiltersValue[]/isSearchExact/searchSources:['document','metadata'] | B（byte-equal 体对照活探：非 DSL=78 字节 'An error occurred' 500） |
| 墙 | ✅ pageSize 1-100；language 大写墙；q 必填（DSL searchTerm）；page 0 基=合法值不 re-coerce（page-semantics 律例外面） | B |

命令面：

```bash
agentdata legal eu_cijeu_search --q 'state aid' --limit 5
```

### 4.45 拉脱维亚KNAB 政党资金双面（2026-11-13，agentdata 0.3.59）——legal 域首个 LV 面（LV 新进全账；党册 registrationNumber=LV 公司登记码硬 join 键）

#### `lv_knab_parties` — 政党正册面（辖域 LV；info.knab.gov.lv /api/parties?limit=&page=；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ KNAB（遏制腐败与预防局）政党正册 112 党；行=public_id/name/registration_number（**LV 公司登记码=公司域硬 join 键**）/founded ISO+raw DD.MM.YYYY 双形/liquidated；SUVERĒNĀ VARA reg 40008361364 founded 16.06.2026 实锚 | B（2026-11-13 活探 tmp/probe-sdk-0359/） |
| 通道 | ✅ GET 双参数；**limit 1-500 回声 verbatim 无钳**（500 全量实测）；page 1 基 | B |
| 墙 | ✅ **无服务端词过滤**（?search= 静默无视实测——词过滤本地客户端做，绝不冒充上游过滤） | B（search 无视对照活探） |

#### `lv_knab_payments` — 捐赠台账交易面（辖域 LV；同栈 /api/payments?party_public_id=；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 交易级行 78,081 行日滚至昨日（Jeļena Aferonoka 75.00 EUR 2026-11-09 实锚）；行=捐→党→额→向→日五元组：donor_first_name/last_name/donor/donor_code_masked（'211186*****' **国家遮罩 verbatim 绝不脱敏**）/amount float（负=流出）/currency/date ISO+raw；totals {page:{EUR,LVL}, total:{EUR 27,150,720.15, LVL 13,364,765.51}}（LVL=2014 入欧元前 legacy）随行 | B（totals 双币实锚） |
| 墙 | ✅ payments party_public_id **服务端**过滤（一党 121 行实测）——可选不给=全库账本翻页（€27.15M / LVL 13.36M corpus totals 实锚）；**两面非对称**：parties 全量扫、payments 按 party 键收窄才轻 | B |

命令面：

```bash
agentdata legal lv_knab_parties --limit 100
agentdata legal lv_knab_payments --party-public-id 18d79e11cea1652dde8b0bd46e09681c --limit 20
```

### 4.46 瑞士联邦党资监管基金会 EFK 党资树（2026-11-13，agentdata 0.3.59）——legal 域首个 CH 面（ politikfinanzierung.efk.admin.ch 三语段强制）

#### `ch_efk_party_financings` — 联邦党资公示树面（辖域 CH；/api/frontend/v1/{de\|fr\|it}/party_financings；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ EFK 联邦党资公示三级树（年→actor→form）本地拍平；2025 树活锚（Die Mitte id 59 campaign 593/594 forms 109/110；FDP id 60 form 111）；download_path 相对路径本地绝对化 download_url | B（2026-11-13 活探 tmp/probe-sdk-0359/） |
| 通道 | ✅ GET `{lang}` 段强制（de/fr/it；**无段=404 实测**）；响应 {data:{tree_roots[]}, meta:{powered_by:'Sitrox', data_checksum_sha256}}；**2024 空 root=真实答案**（published=false 语义不 retry） | B（segmentless 404 活探） |
| 墙 | ✅ year 精确+actor casefold-substring 均**客户端本地滤**（上游全量回树无滤参——诚实标注 local filter）；lang 闭集墙 | B |

命令面：

```bash
agentdata legal ch_efk_party_financings --lang de --year 2025
```

### 4.47 印度 India Code 法令库检索（2026-11-13，agentdata 0.3.59）——IN 第二 legal 面（in_sebi 后的成文法轴）

#### `in_indiacode_search` — India Code 法令检索面（辖域 IN；indiacode.gov.in/server/api/discover/search/objects；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ India Code 中央+邦法令全库检索——'companies act' 13,530 件/6,765 页（size=2 实锚）；20+ dc.* 元数据键 verbatim（act_id/act_number/act_year/enact_date/collection/department/ministry/chapters/sections/ref_act/repealed/state/uri…）；sample uuid d4bd5677-…，state Chhattisgarh，repealed 'false'（**字符串布尔照录不转**） | B（2026-11-13 活探 tmp/probe-sdk-0359/） |
| 通道 | ✅ GET query/size（≤100）/page（**0 基**）；_embedded.searchResult{page, _embedded.objects[]} 三层嵌套本地拆；hitHighlights=每键首高亮随行 | B |
| 墙 | ✅ **q 必填**（空 q=空答实测，本地墙拦在电前）；repealed 字符串布尔律 | B |

命令面：

```bash
agentdata legal in_indiacode_search --q 'companies act' --limit 5
```

### 4.48 瑞士金融市场监管局执法新闻检索（2026-11-13，agentdata 0.3.59）——CH legal 第二面（efk 党资轴后的执法公告轴）

#### `ch_finma_enforcement_news` — FINMA 执法/公告检索面（辖域 CH；www.finma.ch/{en\|de}/api/search/getresult form-POST；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ FINMA 站内检索索引（执法新闻+决定公告）——'Julius Bär' Count 125 实锚；响应 {Items, Count, Skip, SkipNext, ResultsPerPage:20, MaxResultCount:1000, Facets[]}；行日期 '29 September 2026'→ISO 手写月表（strptime %b 地区敏感律） | B（2026-11-13 活探 tmp/probe-sdk-0359/） |
| 通道 | ✅ form-urlencoded POST——**Skip 必骑 URL 查询段**（体 Skip 上游静默无视实测）；体 ds={0FA14E55-5B20-4578-8910-BBCD590DE3AD}（**页面内嵌公开常量**=wb_debarred/dgcomp 族先例，模块常量入库非 .env）+Order=4+query；Referer/Origin 浏览器语境头+agentdata UA 诚实保留 | B（URL-vs-body Skip A/B 活探） |
| 墙 | ✅ query 非空强制（空 query=Count 0 真机活法，本地墙拦）；MaxResultCount 1000 深翻帽（Skip 窗内翻）；rows [:size] 本地切片 | B |

命令面：

```bash
agentdata legal ch_finma_enforcement_news --q 'Julius Bär' --limit 5
```

### 4.49 澳大利亚联邦立法登记册标题面（2026-11-13，agentdata 0.3.60）——legal 域首个 AU 面（成文法轴破零：OData v1 三集合，Act 13,754 件）

#### `au_frl_titles` — 联邦立法登记册（FRL）标题面（辖域 AU；api.prod.legislation.gov.au/v1 /titles OData v1；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 议会法律顾问办公室（OPC）联邦立法登记册标题全集——collection 三集合：Act 13,754 / Compilation ≈1,600 / Notifiable Legislation ≈700；行 id（C2004A00375 形）/name/makingDate/collection/subCollection/isPrincipal/isInForce/status（首行 'Repealed' 实锚）/year/number/seriesType/nameHistory[]/statusHistory[]；evidence=`https://www.legislation.gov.au/`+id | B（2026-11-13 活探 tmp/probe-e2/au_frl_titles.json——@odata.count=13754） |
| 通道 | ✅ GET OData v1 JSON——**`$` 选项名不得百分编码**（%24top=400 实测）：选项名烤进 op 路径模板、transport 只替换值 token；值（$filter 表达式/$search 词）百分编码正确且上游接受；**裸主机 api.legislation.gov.au 复位 TLS，基址钉 api.prod.legislation.gov.au** | B（编码/主机双活探） |
| 墙 | ✅ collection 闭集墙（Act / Notifiable Legislation / Compilation 三选一，未知本地先拦）；top 1-1000；$filter 由 SDK 自拼（collection eq 'Act' 形）——不暴露原文 OData 语法给调用方 | B |

命令面：

```bash
agentdata legal au_frl_titles --collection Act --top 5
```

### 4.50 巴西竞争管理局 CADE 高级检索案件面（2026-11-13，agentdata 0.3.60）——legal 域第二个 BR 机关（BACEN 银行轴后的竞争轴；strSEI form-POST 独通道+全标量 base64 混编码）

#### `br_cade_pesquisa_avancada` — CADE 案件检索面（辖域 BR；pesquisaavancada.cade.gov.br /sei/modulos/pesquisaavancada{module}/servicos.php form-POST；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ CADE（经济保护行政委员会）案件册三模块单发——apac（经营者集中）90 / tcc（行为承诺）476 / consulta（一般咨询）74 实锚；行 id_procedimento/protocolo_formatado（'08700.007160/2013-27' 实锚）/tipo_processo（'Finalístico: Apuração de Ato de Concentração'）/decisao1/decisao2/documentos[]（id_documento/nome_tipo/data_documento/link=不透明密文 token 原样保留）/linkProcessual | B（2026-11-13 活探 tmp/probe-e2/br_cade_*.json——三模块 tamanho 实测） |
| 通道 | ✅ form-urlencoded POST（servico=pesquisaSimples）+Referer /consulta+X-Requested-With；**应答每一标量 base64 且解码字节非均质**——部分列 UTF-8（'Certidão'=C3 A2）、部分列 cp1252（'Finalístico'=单 0xED），UTF-8 strict 先试→cp1252 回落→可打印全检；tamanho=总数、sql=base64 SQL 回声（模块背后的视图名可证） | B（混编码 A/B 活探） |
| 墙 | ✅ **error=true+'Sua pesquisa não encontrou nenhum protocolo correspondente!'=空答非故障**（PETROBRAS→0 行 / JBS→2 行双探）；**日期字段装饰性**——上游回显固定窗 01/12/2014→01/01/2030，面不发送也不宣称日期过滤；module 闭集墙（apac/tcc/consulta）；limit≥1 本地切片 | B（空答/回显窗双活探） |

命令面：

```bash
agentdata legal br_cade_pesquisa_avancada --name PETROBRAS --limit 5
agentdata legal br_cade_pesquisa_avancada --name JBS --limit 5
```

### 4.51 加拿大边境服务局 CBSA 公开预裁定清单面（2026-11-13，agentdata 0.3.60）——legal 域 CA 第三机关（ASC/BCSC 省级证券后的海关税则轴；CARM 公开裁定 REST）

#### `ca_cbsa_rulings` — CBSA 关税预裁定清单面（辖域 CA；ccp-pcc.cbsa-asfc.cloud-nuage.canada.ca /carmwebservices/v2/carm/publicrulings/list；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ CBSA 关税分类预裁定（advance rulings）公开册全量 1,234 件单发无分页；行 rulingsId（'8000001670' 字符串形）/classificationNumber/date/product/type；limit/offset 本地切片 | B（2026-11-13 活探 tmp/probe-e2/cbsa_list.json） |
| 通道 | ✅ GET REST——**lang=en 必带**（缺=400 实测，烤进 op 路径两处）；`&&` 行分隔律与实体转义同详情面 | B |
| 墙 | ✅ 无上游过滤参数（单发全量）；rulingsId 是字符串非数字（勿按 int 铸形）；limit≥1 / offset≥0 本地墙 | B |

命令面：

```bash
agentdata legal ca_cbsa_rulings --limit 5
```

### 4.52 加拿大边境服务局 CBSA 单件预裁定详情面（2026-11-13，agentdata 0.3.60）——CA 海关税则轴第二面（清单面的 per-ruling 深查；applicant 块=进口商公司 join 面）

#### `ca_cbsa_ruling` — 单件预裁定详情面（辖域 CA；同栈 /carmwebservices/v2/carm/publicrulings/rulingsdetails/{rulings_id}；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 单件裁定全文——analysis/decision/introduction/reference/consent/product_description/trs_number/external_reference+applicant 四行块（'Furukh Khan / Bed Bath & Beyond Inc. / 700 Liberty Avenue Union / NJ 07083 US' 实锚；**第二行=进口商公司名=公司域 join 键**，第一行是联系人） | B（2026-11-13 活探 tmp/probe-e2/cbsa_detail.json） |
| 通道 | ✅ GET REST 同栈；lang=en 必带同律；文本字段 `&&` 为行分隔+HTML 实体（&nbsp;/&amp;）→本地拆行+unescape | B |
| 墙 | ✅ rulings-id 必填墙（键=清单面 rulingsId，字符串形照录不 cast）；空卡=unknown id→upstream_not_found 姿态 | B |

命令面：

```bash
agentdata legal ca_cbsa_ruling --rulings-id 8000001670
```

### 4.53 德国联邦议院游说登记册全量导出面（2026-11-13，agentdata 0.3.60）——legal 域首个 DE 面（游说披露轴：18MB JSON 单发导出；官方 REST v1/v2 要 ApiKey 不上路）

#### `de_lobbyregister_entries` — 联邦议院游说登记册面（辖域 DE；www.lobbyregister.bundestag.de /sucheJson?sort=REGISTRATION_DESC；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ Lobbyregister 全册单发 JSON 导出 18.0MB / 7,044 条（R2.27 自家 schema）：registerNumber（'R008328' 形）/registerEntryDetails{registerEntryId,legislation,detailsPageUrl,validFromDate}/accountDetails{activeLobbyist,firstPublicationDate,**accountHasCodexViolations**}/lobbyistIdentity{identity(ORGANIZATION\|PERSON),name,entrustedPersonsCount,membersCount,membershipsCount}/activitiesAndInterests/employeeFTE/**financialExpensesEuro/totalDonationsEuro/totalMembershipFees**/regulatoryProjectsCount/statementsCount/contractsCount——德国游说法披露金额与计数=合规级列 | B（2026-11-13 活探 tmp/probe-e2/de_lobby_list.json——17,988,779 字节） |
| 通道 | ✅ GET 单发全量（timeout 120s）；**导出面无服务端过滤**（SSR 页 /suche 另有 filter[activelobbyist][true]+pageSize/paging——面不仿冒）→整册缓存 24h、滤在本地；resultCount/sourceDate 随行 | B |
| 墙 | ✅ 官方 REST API v1/v2 ApiKey 门=keyless-only 裁定出局；name/active/identity/codex-violations/legislation 全本地滤（诚实标注 local filter，绝不冒充上游过滤）；limit≥1 / offset≥0 本地 | B |

命令面：

```bash
agentdata legal de_lobbyregister_entries --identity ORGANIZATION --limit 5
agentdata legal de_lobbyregister_entries --codex-violations true --limit 5
```

### 4.54 丹麦金融监管局检查报告与决定档案面（2026-11-13，agentdata 0.3.60）——legal 域首个 DK 面（gbapi 两步通道：页内嵌 config 回声体+Referer 强制）

#### `dk_ft_inspektionsredegoerelser_og_afgoerelser` — Finanstilsynet 监督档案检索面（辖域 DK；www.finanstilsynet.dk /gbapi/search/getPage JSON POST；TTL config 6h / search 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 金融监管监督档案（检查报告+决定）全库 4,038 件——'Danske Bank'→1,651 / 2025 年→214 实锚；行 type（Redegørelse\|Påbud\|Påtale）/title/url/date（ISO data-date+DD-MM-YYYY 展示形双存）/teaser——pageHtml HTML 卡本地解析 | B（2026-11-13 活探 tmp/probe-e2/dk_*.json——totalResultCount 实测） |
| 通道 | ✅ **两步**：①GET 档案页取 archive-search-result div 的 data-config（HTML-escaped JSON→unescape）；②POST /gbapi/search/getPage JSON 体**回声 config verbatim**——**Referer 必带**（缺=400 'Incorrect request referer header'）、**userInput 必须嵌套对象**（字符串形=400）{query,months[],categorizations[],additionalFilters{},template:'All'}+from/to 年窗（`${year}-01-01T00:00:00`…`${year}-12-31T23:59:59`）+exactMatch | B（Referer/嵌套体双负例活探） |
| 墙 | ✅ 年窗服务端（页 label '2025 (214)'=API 计数精确一致实测）；page 1 基、每页 10 件；year 1900-2100 本地墙；pageHtml 文本数字实体（&#xF8;=ø）unescape 不透传 | B |

命令面：

```bash
agentdata legal dk_ft_inspektionsredegoerelser_og_afgoerelser --year 2025 --page 1
agentdata legal dk_ft_inspektionsredegoerelser_og_afgoerelser --q 'Danske Bank' --page 1
```

### 4.55 意大利竞争管理局 AGCM 案件检索面（2026-11-13，agentdata 0.3.60）——legal 域第二个 IT 机关（it_arera 公用事业后的竞争轴；Domino openagent 通道+IP 绑定 Cloudflare 门）

#### `it_agcm_ricerca_provvedimenti` — AGCM 案件册检索面（辖域 IT；www.agcm.it /dotcmsCustom/getDomino；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 三 replica 五 view——dbconc（经营者集中）vw0401=12,878 / vw0301=944 / vw0201=1,132、dbcons（消费者保护）vw0301=8,508（计数随周历漂移，研究册 12,874 为一周前值）；行=td data-label 键值卡，案由单元格带 /dettaglio?db=…&uid=… 链=详情键 | B（2026-11-13 活探 tmp/probe-e2/agcm_*.html——count 探针五发实测） |
| 通道 | ✅ GET 顶平查询参数无路径段——replica/agent 骑在 urlStr 里（10.200.70.10:8080/{replica-id}/ag0101dot?openagent）；**start=-1=计数探针**（应答带 count div 无表——上游自家计数通道）；maxresults 200 实测天花板；data-label 属性容忍 '=' 周围空格 | B |
| 墙 | ✅ **Cloudflare 门 IP 绑定非指纹绑定**——直连 egress 全路径 403 'Cf-Mitigated: challenge'（Chrome UA 与 agentdata UA 同拒）、本机 HTTPS_PROXY egress 同 URL 200（urllib 继承环境代理；403 不重试——门不是限速）；**words 单 token 墙**（多词名如 BPER BANCA→HTTP 5000，本地先拦）；replica×view 闭集墙 | B（403/200 双 egress 活探） |

命令面：

```bash
agentdata legal it_agcm_ricerca_provvedimenti --words Telecom --maxresults 5
agentdata legal it_agcm_ricerca_provvedimenti --replica dbcons --view vw0301 --maxresults 5
```

### 4.56 意大利竞争管理局 AGCM 信用评级册面（2026-11-13，agentdata 0.3.60）——IT 竞争轴第二面（dbrating：公司名→意大利税码 join 面）

#### `it_agcm_rating` — AGCM 信用评级册面（辖域 IT；同栈 dbrating replica C1257AEE00509302 / view vInternetWebdot；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 信用评级决定册 17,669 行——行内自带 **Sede legale / Cod fiscale / Società / Data Decisione / Esito / Rating / 到期日**（公司名→意大利税码 join 面，codice fiscale 直连公司册）；**rating 值=图标文件名**（/images/icons/2S0P.gif→本地提出码） | B（2026-11-13 活探 tmp/probe-e2/agcm_rows_rating.html） |
| 通道 | ✅ 同 getDomino 通道（urlStr=dbrating/ag0101dot）；start=-1 计数探针同律；words=SAMSUNG 窄卡实测 | B |
| 墙 | ✅ words 单 token 墙+IP 绑定 Cloudflare 门同栈；maxresults 1-200 本地墙；无 --replica/--view 旗标（面已钉死 dbrating/vInternetWebdot） | B |

命令面：

```bash
agentdata legal it_agcm_rating --words Telecom --maxresults 5
```

### 4.57 意大利竞争管理局 AGCM 案件详情面（2026-11-13，agentdata 0.3.60）——IT 竞争轴第三面（清单行 uid 的深查：四带字段卡+关联 provvedimenti 链）

#### `it_agcm_dettaglio` — AGCM 案件详情卡面（辖域 IT；www.agcm.it /dotcmsCustom/getDominoDetail；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 单案字段卡——**粗体标签 div+值 div 骨架**（值 div 无标签），按 DATI GENERALI / ISTRUTTORIA / DECISIONE / PROVVEDIMENTI COLLEGATI 四带分组（C12837-BCU 案实锚：Fattispecie/Ipotesi/Data avvio/Esito）；关联 provvedimenti=卡内 li>a 链表（编号+日期行文） | B（2026-11-13 活探 tmp/probe-e2/agcm_detail_case.html） |
| 通道 | ✅ GET urlStr={replica}/ag0102dot?openagent&p={uid}（detail 端点换 agent ag0102dot）；Referer dominoDetail.html | B |
| 墙 | ✅ uid 必填（32-hex unid，取自清单行 dettaglio 链）+replica 三选一（dbconc/dbcons/dbrating）——**uid 属错 replica=空卡**→upstream_not_found；IP 绑定门同栈 | B |

命令面：

```bash
agentdata legal it_agcm_dettaglio --uid 0636576186F0C551C1258D5B0054C6E8 --replica dbconc
```

### 4.58 波兰竞争与消费者保护局 UOKiK 主席决定索引面（2026-11-13，agentdata 0.3.60）——legal 域首个 PL 面（Domino ReadViewEntries 全量枚举：三级 position 树 22,344 决定）

#### `pl_uokik_decisions` — UOKiK 决定索引面（辖域 PL；decyzje.uokik.gov.pl /bp/dec_prez.nsf ReadViewEntries XML；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 主席决定全册单发 XML 15.1MB——viewentry position 三级树：1=praktika 类 12 个 / 1.1=年 216 个 / 1.1.1=决定 22,344 件（unid 32-hex）；决定行 text 节点=转义 HTML 三物：决定号（'Numer decyzji: DIH-II-39/2026'）/决定日（'Data decyzji: 06.11.2026'）/当事方（anchor href 带 act=decyzjekontr） | B（2026-11-13 活探 tmp/probe-e2/pl_rve_full.xml——15,191,549 字节） |
| 通道 | ✅ GET 单发全枚举（timeout 120s）；**无服务端过滤**（视图枚举非搜索）→整册缓存本地滤（lv_knab_parties 先例）；**方括号在标记内侧**（'[&lt;B&gt;]Jakość paliw[&lt;/B&gt;]'）→标签移除不插分隔符、括号间取 label；XML 文本节点内 HTML 转义**先 unescape 再剥标签**（反序=标记漏出为字面文本） | B（转义序活探） |
| 墙 | ✅ **宿主半数请求 TLS 复位**（urllib URLError——transport 重试 2 次指数退避吸收，120s 超时配套）；year/practice/party 全本地滤（诚实标注）；limit≥1 / offset≥0 本地。**WAF GATE 2026-12-09**（tmp/probe-census-legal/ round-1+2）：索引+详情卡同答 245B "Request Rejected … Your support ID is: …" 拒页（浏览器 UA 不通=出口级），2026-11-13 建档 22,344 条尚活→11-13→12-09 间回归；**修前拒页解析成 0 viewentry、面答「zero decisions match the filter (an empty result is a legitimate answer)」——诚实外形的静默降级**；修=`parse_index`+`decision_raw` 双守卫（拒页标记→clean upstream_unavailable SdkError）——勿把门当空册 | B（2026-12-09 curl 直探+SDK CLI 复呼） |

命令面：

```bash
agentdata legal pl_uokik_decisions --year 2026 --limit 5
agentdata legal pl_uokik_decisions --party ORLEN --limit 5
```

### 4.59 波兰竞争与消费者保护局 UOKiK 决定详情面（2026-11-13，agentdata 0.3.60）——PL 竞争轴第二面（决定卡十字段+PDF 深查）

#### `pl_uokik_decision` — UOKiK 决定卡面（辖域 PL；同栈 /bp/dec_prez.nsf/1/{unid}?editDocument&act=Decyzja；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 单决定卡两列表——Numer decyzji / Data wydania decyzji / Sygnatura akt / **Uczestnicy postępowania（当事方）** / Rodzaj praktyki / **Kara（罚款）** / Branża / Region / Decyzja（PDF 链）/ Odwołanie do sądu / Orzecznictwo；PDF 形状 `/bp/dec_prez.nsf/43104c28a7a1be23c1257eac006d8dd4/{unid-lower}/$FILE/{name}.pdf` 本地绝对化 | B（2026-11-13 活探 tmp/probe-e2/pl_detail.html） |
| 通道 | ✅ GET HTML 卡；`<td><b>LABEL:</b></td><td>VALUE</td>` 行骨架本地解析（首见键优先） | B |
| 墙 | ✅ unid 必须 32-hex（本地墙）；空卡=stale id→upstream_not_found；TLS 复位律同栈。**WAF GATE 2026-12-09 同栈**：README 锚 unid EA4EB25AA6D1956FC1258EA3003605A7 "not found" 实为拒页非档腐——`decision_raw` 补拒页守卫（拒页标记→upstream_unavailable 非 stale-id 判语） | B（2026-12-09 curl 直探） |

命令面：

```bash
agentdata legal pl_uokik_decision --unid EA4EB25AA6D1956FC1258EA3003605A7
```

### 4.60 美国海关与边境保护局 CROSS 裁定详情面（2026-11-13，agentdata 0.3.60）——legal 域 US 海关税则轴（§5 暂缓行落定：search 面 reCAPTCHA Enterprise 门，按号详情免门）

#### `us_cbp_ruling` — CROSS 单件裁定面（辖域 US；rulings.cbp.gov /api/ruling/{ruling_number}；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 222,344 件关税预裁定库（CROSS）的单件详情——rulingNumber/rulingDate/subject/categories/tariffs/isUsmca/isNafta/relatedRulings/modifies-modifiedBy/revokes-revokedBy/operationallyRevoked/text（CRLF 垫纯文本正文，954699 号实锚：'Steel Wire Rod; 7227.20.00…'）；**抬头块=进口商 join 面**——本地按 Mr./Ms./Mrs./Dr. 称谓行定位联系人、**进口商公司名取其下一行**（954699 实锚：'Mr. Y. Yoneyama' → **Sumitomo Corporation of America**），抬头直书公司时（Corporation/Inc./Ltd/LLC 开头）取该行本身，header[] 与 text 原文照录不丢 | B（2026-11-13 活探 tmp/probe-e2/cbp_detail.json） |
| 通道 | ✅ GET REST 免 key；**/api/search 在 reCAPTCHA Enterprise 门后 403**——只有按号详情面在路（册大小走 stat 面）；url=**预签名 S3 直链 900s 过期**（X-Amz-Expires=900）——不缓存不重用 | B（search 403 活探） |
| 墙 | ✅ ruling-number 4-8 位数字本地墙；S3 链过期即废（重发详情再取新链）；正文 CR 垫清洗后按行结构化 | B |

命令面：

```bash
agentdata legal us_cbp_ruling --ruling-number 954699
```

### 4.61 美国海关与边境保护局 CROSS 册统计面（2026-11-13，agentdata 0.3.60）——US 海关税则轴第二面（search 门下的宇宙计数通道：lastupdate 戳+可检索裁定总数）

#### `us_cbp_stat` — CROSS 册统计面（辖域 US；rulings.cbp.gov /api/stat/lastupdate；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 册自家维护戳+可检索裁定计数（222,344 件实锚）——search 面被封后这是唯一官方宇宙计数通道（census 框随行） | B（2026-11-13 活探 tmp/probe-e2/） |
| 通道 | ✅ GET REST 零参数单发；TTL 12h（册每夜重发布，计数日更） | B |
| 墙 | ✅ 无旗标面（零参数）；计数键名漂移容错（totalSearchableRulingsCount→totalRulings→count→rulings 四键回落，不造词） | B |

命令面：

```bash
agentdata legal us_cbp_stat
```

### 4.62 法国司法行政门户月档判决双面（2026-11-16，agentdata 0.3.61）——FR 司法判决轴破零（fr_adlc 竞争轴、fr_amf 金融监管轴后的法院判决轴：Conseil d'État+CAA 两级月档 zip；CEIS 302 直链族——data.gouv 数据集页陈年滞后而目录路径活）

#### `fr_court_judgments` — 行政法院月档判决清单面（辖域 FR；opendata.justice-administrative.fr /DCE/{yyyy}/{mm}/CE_{ym}.zip 与 /DCA/{yyyy}/{mm}/CAA_{ym}.zip；TTL 72h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 官方整月判决档（CE 2026-10：791 件·zip 2.7MB·2026-11-11 更新；CAA 2026-10：2,340 件·11.3MB·2026-11-14 更新；history 2021-06→，当月档滚动更新次月中旬定型） | B（2026-11-16 活探 tmp/probe-e3/） |
| 通道 | ✅ 月档 zip 直链零门控（accept:'bytes' 通道族——latin-1 往返+stdlib zipfile，ru_cbr/br_bacen 先例）；XML 无命名空间裸标签切片；15 键元数据行（ecli/doc_id/dossier_number/jurisdiction/lecture_date/solution/formation 等） | B |
| 墙 | ✅ court 闭集 ce·caa（DCE/DCA 目录对）；月未出=404 如实报；**CAA 档无 Numero_ECLI 元素**（CAA_202610.zip 0/24 实测）——ecli=None 是 CAA 行合法形非缺陷；CE 行 ECLI 与档内文件 stem 同键 | B |

命令面：

```bash
agentdata legal fr_court_judgments --year 2026 --month 10 --court ce
```

#### `fr_court_judgment` — 单件判决全文面（辖域 FR；同 provider 月档内单 XML 定取；TTL 72h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 键设计 | ✅ doc_id 双形收：CE ECLI（案号+日期尾恰是文件 stem——ECLI:FR:CECHR:2026:503183.20261001→DCE_503183_20261001 本地映射）或档内 stem 直取（DCA_20BX01837_20261007 CAA 形）；年月自尾 8 位数字派生定向月档 | B（2026-11-16 活探 tmp/probe-e3/） |
| 载荷 | ✅ Texte_Integral 内嵌 HTML verbatim（行内标签照录不净化）+清单面 15 键全随行；月档缓存命中后单件零额外网络 | B |
| 墙 | ✅ 缺件=not_found（档在而文件不在）；坏 zip=upstream_unavailable；坏 doc_id 形（既非 ECLI 又非 stem）=usage_error 前置拒 | B |

命令面：

```bash
agentdata legal fr_court_judgment --doc-id ECLI:FR:CECHR:2026:503183.20261001
```

### 4.63 美国货币监理署执法行动检索库面（2026-11-16，agentdata 0.3.61）——US 银行监管执法轴第二面（0.3.28 us_occ_enforcements 新闻稿面的孪生库面：EASearch 结构化库 1989→；**名位避撞**——enforcements 名位已被占，取上游门户名 EASearch、provider 立第二 id us_occ）

#### `us_occ_ea_search` — OCC 执法行动库检索面（辖域 US；apps.occ.gov /EASearch/Search/ExportToJson；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 全史结构化库（1989→2026 无滤一发 ~6,072 行·1.2MB——面拒无滤调用（usage_error：bulk 留 bulk 位），须至少一滤）/q=institution 子串（"Wells Fargo"→164 行含 National City Bank 银行系连锁） | B（2026-11-16 活探 tmp/probe-e3/：occ_q.json 164 行+occ_term.json 2,344+occ_2026.json 50） |
| 通道 | ✅ GET query-string 零门控（0.3.28 已钉同主机无门）；flags 送 "true" 字符串（terminatedOnly→2,344 行实测）；startDteMin/Max ISO 日期 | B |
| 行整形 | ✅ 14 字段（docket AA-ENF-YYYY-NN 与 0.3.28 新闻稿面同键互通）/amount 逗号剥离本地转 float（"75,000,000.00"→75000000.00）/pdf_urls 本地派生 ea{docket}.pdf/CSV 孪生导出的 Type 列落 TypeDescription 槽（JSON 行缺该列时） | B |

命令面：

```bash
agentdata legal us_occ_ea_search --q "Wells Fargo" --start-dte-min 2020-01-01
```

### 4.64 荷兰消费者与市场管理局出版物册双面（2026-11-16，agentdata 0.3.62）——NL 竞争/消费监管轴第二对（nl_rechtspraak 判决线后的监管决定线：ACM 出版物册 2003→；列表页 JS window 实测不放宽，**sitemap 即通道**——/sitemap.xml 是自身的 9 页索引 ?page=1..9）

#### `nl_acm_publications` — ACM 出版物册清单面（辖域 NL；www.acm.nl /sitemap.xml?page=1..9 全 submap 扫；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 全量出版物语料 13,401 URL（2003→2026；每 submap ~2,000 URL 带 lastmod；lastmod 可缺（940/2,000 对匹配实测）——缺=合法形记 null）；slug 分类学 substring 口径与研究钉平：concentratie ≈2,275 / boete·onderzoek 各 457 / kartel 175（kartelafspraken 复合词计数——**word-boundary 会漏** kartel 54 假阴性） | B（2026-11-16 活探+SDK Client 全链 tmp/probe-e4/） |
| 通道 | ✅ sitemap 零门控（**acm.nl 无 Accept 墙**——默认 application/json 也伺服，SDK 礼貌 UA 直过）；一次列表=索引+9 submap 全缓存（12h），后同呼零网络 | B |
| 墙 | ✅ category 闭集 boete·concentratie·onderzoek·kartel·cbb·rechtbank（slug-token 启发式**非上游字段**）；q=slug 子串；limit 1-100 本地载荷墙 | B |

命令面：

```bash
agentdata legal nl_acm_publications --category kartel --limit 5
```

#### `nl_acm_publication` — ACM 出版物单件面（辖域 NL；同 provider 详情页 {url} 绝对位（ext-10）；TTL 72h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 键设计 | ✅ doc_id 双形收：数字 id（经缓存的 sitemap 语料集解析成 URL——不在册=not_found）或全 URL 直取（粘贴自动剥 https://www.acm.nl 前缀） | B（2026-11-16 活探 tmp/probe-e4/：doc_id 896 全链回放） |
| 载荷 | ✅ content-block 字段族荷兰语标签 verbatim：Publicatiedatum/Publicatietype/Beslisdatum/**Zaak（Zaaknummer+/nl/zaak/{id} 案链）/Partijen（嵌套第二 h3——当事方名实测捕获 "Heijmans en Solétanche Bachy" 形）**/Trefwoorden/Onderwerpen+pdf_urls（旧出版物走 /old_publication/{name}.pdf 原样） | B |
| 墙 | ✅ **Partijen 是 Zaak 块内嵌套第二 h3**——解析器把块内每个 h3 配到下一 h3 的跨段（只配首个会丢当事方）；zaak_id 自 /nl/zaak/(\d+) 派生 | B |

命令面：

```bash
agentdata legal nl_acm_publication --doc-id 896
```

### 4.65 西班牙证监会制裁册面（2026-11-16，agentdata 0.3.62）——ES 金融监管执法轴破零（company 侧 0.3.44 es_cnmv_entities 十四类目册的同机关 legal 面；**provider 立第二 id es_cnmv_sanctions**——wb/wb_proc·us_occ 先例，company 侧 es_cnmv 保留）

#### `es_cnmv_sanctions` — CNMV 制裁册面（辖域 ES；www.cnmv.es /Portal/Consultas/RegistroSanciones/verRegSanciones.aspx?page=N；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 5 年窗滚制裁册（90 决议·page0 默认 5 行实测；fresh 行 2026-10-29/10-02——册在滚）；EN 镜像 ?lang=en 同数据可读 | B（2026-11-16 活探 tmp/probe-e4/：page0 5 行+--party Sapiens 全页扫 1/90） |
| 通道 | ✅ Referer=IniRegSanciones.aspx 即伺服（SDK 礼貌 UA+per-call extra_headers 直过）；**尾页数滑窗**——2026-10-19 钉 19 页→11-16 实测 18 页（page=18 已 302→400），**尾页必须自 page0 链接发现绝不硬编码**，越尾=本地 not_found 不吃 400 | B |
| 行整形 | ✅ severity 仅 muy_graves·graves 二层（grave 单数形档如 --party 记）；parties_companies（S.L./S.A./S.V./SGIIC/S.A.U./S.E./S.A.B. 后缀正则）与 parties_persons（don/doña+2-4 大写词）拆行；boe_ref "(BOE de …)" 与 pdf_url（verdocumento?e=token）verbatim | B |

命令面：

```bash
agentdata legal es_cnmv_sanctions --party Sapiens
```

### 4.66 韩国金融服务委员会制裁 excel 册面（2026-11-16，agentdata 0.3.62）——KR 金融监管执法轴第二对（kr_law 成文法/判例轴后的执法册：FSS 제재제도 excel 全量档；**transport 首例 POST × bytes 组合**——ext-7 urlencoded × ext-9 bytes）

#### `kr_fss_sanctions` — FSS 制裁册面（辖域 KR；www.fss.or.kr POST /fss/job/openInfo/excelDown.uxls；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 全史 5,804 行（2008-10-02→2026-11-09；11-03 钉 5,786→11-16 实测 5,804——册在滚）；xlsx 全 inlineStr 零 sst；270KB 一发 | B（2026-11-16 活探+SDK transport 预检 tmp/probe-e4/:fss_excel.xlsx 5,804 行；--layer institution 实测 2,922/5,804） |
| 通道 | ⚠️ **WAF GATE 2026-12-08**（tmp/probe-census-legal/ round-1）：excelDown POST 答 200 text/html 310B 主机 WAF 块页（"The request / response that are contrary to the Web firewall security policies have been blocked"）非 PK xlsx——2026-11-16 建档尚活→11-16→12-08 间回归；**SDK 缺陷修**：`rows_from_upstream` 校 PK magic 答 clean upstream_unavailable SdkError（修前 HTML 喂 zipfile 炸裸 BadZipFile 回溯逃出信封）；list.do HTML 册页同日实测仍活（664KB）——面降级为门错误非静默，换出口 IP 或等门开 | B（2026-12-08 curl 直探+SDK CLI 复呼） |
| 行整形 | ✅ **表头错位律**——表头读 제재조치일|제재조치요구일|제재조치내용…而数据行 A=机构名/B=日期 yyyymmdd/C·D·E=三层制裁内容（机构/任员/职员）/F=部门：**一律列字母键 `<c r="A2">` 取值绝不按序**（空胞从 XML 脱落）；三层分布 none=1,245（**PDF 附件行**——内容在附档不在 xlsx，诚实记 null）/E=1,125/C+D+E=1,057/C+E=730/C+D=639/C=496/D+E=291/D=221 | B |

命令面：

```bash
agentdata legal kr_fss_sanctions --layer institution --limit 5
```

### 4.67 JP 審決・判決庫双面 + IN CCI 双册 + AU ACCC 动作流（2026-11-16，agentdata 0.3.63）——批 E5 五面：JP **首个 legal 辖区**（公正取引委員会 snk.jftc.go.jp——jp_fsa_licensed 是 company 侧先例）+ IN CCI 竞委会两册 + AU ACCC 执法动作流（au_cer/ausTender/ASIC 后第四 AU legal 面）；legal 237→242、providers 164→167、辖区 33 持平（纯深挖）；同批复检缓收双维持：uk_ico/us_fcc（见 §5）

#### `jp_jftc_decisions` — JFTC 審決・判決庫检索面（辖域 JP；snk.jftc.go.jp POST /DC004；TTL 检索 6h/会话 30min）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 全库 6,220 件裸扫（2026-11-16）；ソニー→14 件实测；決定/審決/判決/排除命令/課徴金納付命令 类型族；TERMS 🟢 PDL 1.0（kiyaku 页 verbatim——出典：公正取引委員会） | B（tmp/probe-e5/ 活探+DC004 HTML 钉形） |
| 通道 | ✅ **UA 指纹门**——裸 urllib 403 379B 桩、pinned Chrome 全套头 200（afdb ext-8 律）；**Laravel CSRF+会话成对**——DC001 `_token` 与 cookie 成对缓存（cache_key_for("session") 直取缓存 API：call_provider 只缓存体不缓存 set-cookie 对），陈旧对 419→面内重拉一次再试；一表单三 tab：search_type=1+dsubject[0-4]（**dandOr 是 AND/OR 连接词下拉非槽位**——首轮探针 0 行陷阱） | B |
| 行整形 | ✅ 行=rank+DC005 case_id+title+type span（**class 属性跨三行**）+court+事件番号（**列表行半角令和07年/DC005 全角令和７年——和历同表归一 R=2018+n/H=1988+n/S=1925+n**）+適用法条+pdf_url+KB（a.pdf_dl+`<span>484.379 KB</span>`）+ac_one 双概要（処分の概要+事案の概要）；计数=`検索結果：([\d,]+)件`（全角冒号）；**page 1 基 10 行/页——maxOnePageItem=30 张贴不认（实测）** | B |

命令面：

```bash
agentdata legal jp_jftc_decisions --subject ソニー --limit 5
agentdata legal jp_jftc_decisions --branch J05 --era R --year 8 --limit 5
```

#### `jp_jftc_decision` — JFTC 案件全文单件面（辖域 JP；snk.jftc.go.jp GET /DC005/{case_id}；TTL 72h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ h_cont 平铺 div 律：title/law+court（首 `<br` 块两行）/event_no（**全角 verbatim：令和７年（行夕）第１９４号**）/section（h3 決定/審決…）+section_date ISO（令和８年２月２０日→2026-02-20）/parties（**《氏名》官方匿名化 verbatim 保留**）/主文+事実及び理由全文/judges（裁判長裁判官）；別紙〈略〉=上游桩；DC005 无 PDF 链接——文书骑列表行 a.pdf_dl | B（tmp/probe-e5/ DC005 钉形） |
| 通道 | ✅ 套头 GET 无会话需求（Referer=DC001）；case_id 形墙 `^[A-Z0-9]{16,24}$`（不入歪路径）；无 h_cont=not_found | B |

命令面：

```bash
agentdata legal jp_jftc_decision --case-id R080220R07G05000194K
```

#### `in_cci_antitrust_orders` — CCI 反垄断令册面（辖域 IN；www.cci.gov.in POST /antitrust/orders/list；TTL 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 1,246 行（2026-11-16）；Competition Act 2002 s.19-27 令；TERMS 🔴 NIC prior-permission 族（it_agcm/de_lobbyregister/kr_fss 姿态 verbatim——查询即过手不托管重散） | B（tmp/probe-e5/ 活探） |
| 通道 | ✅ **token 属性错位律**——`name="_token" type="hidden" value=…`（type 骑 name 与 value 之间，相邻正则必空）；**DataTables POST 逐字节回放**：tab_type=antitrust+draw/start/length+search[value]+order[0][column]=0/dir=asc+5 列 case_no/description/section/order_date/pdf×5 属性；CSRF+会话成对缓存陈旧 419 重拉（jp_jftc 舞步同款） | B |
| 行整形 | ✅ case_no（"02\/2026" 反斜杠斜杠工件 verbatim）/section（title span 剥壳→Section 26(1)）/description（**近期行='XYZ' 占位——当事人在令 PDF 里绝不猜**）/order_date dd/mm/yyyy verbatim/attachments（**file_content=HTML 转义 JSON 数组**——unescape 再 json.loads，file_name "images\/antitrustorder\/en\/…" 归一→file_url）/detail_urls（files HTML 直链）；q=search[value] 上游全局、case_no/order_type 页内 | B |

命令面：

```bash
agentdata legal in_cci_antitrust_orders --q electricity --limit 5
agentdata legal in_cci_antitrust_orders --case-no 02/2026
```

#### `in_cci_combinations` — CCI 合并管制令册面（辖域 IN；www.cci.gov.in GET /combination/orders-section31；TTL 6h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 1,491 行（2026-11-16）；s.6(2)/s.31 合并通知令；combination_no C-2026/10/1485 形；**party_name 真当事人非 XYZ**；form I/II/III=通知表格型；order_type Green Channel Notices… | B（tmp/probe-e5/ 活探） |
| 通道 | ✅ **POST 答 405——DataTables 默认 GET（无类型声明陷阱）**；9 列+form_type/order_status/searchString/search_type/fromdate/todate 空串伴参；Accept: application/json+XHR 头；party→searchString 上游；token 错位律同 antitrust 面 | B |

命令面：

```bash
agentdata legal in_cci_combinations --party "Asia Initiatives" --limit 5
agentdata legal in_cci_combinations --status Approved --form-type I --limit 5
```

#### `au_accc_actions` — ACCC 执法动作流面（辖域 AU；www.accc.gov.au news-centre drupal_ajax；TTL 12h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ topic 12039=Compliance and enforcement ≈3,106 件/125 页×25 卡（2026-11-16）；Media release/Speech/Update 丝带类型族；路径族 /media-release/、/about-us/news/media-updates/、/about-us/news/speeches/；TERMS 🟢 CC BY 4.0 verbatim（Disclaimer-and-copyright node/454）——attribution "Source: ACCC © Commonwealth of Australia"；AU-gov 标准族（au_cer/ausTender/ASIC） | B（tmp/probe-e5/ 活探+accc_terms_real.html 钉形） |
| 通道 | ✅ **Drupal 10 lazy views**——裸 ？page=N 永不渲染条目、/views/ajax 答 404，唯一通道=listing URL 自带 `_wrapper_format=drupal_ajax`→200 text/html 包 `<textarea>` JSON 命令流 [{settings},{insert ≈103KB HTML}]；**UA 指纹门**——pinned Chrome 全套头（afdb ext-8 律）；**页 0 基、页码从实体转义 &amp;page= 取**——裸 [?&]page= 正则永远看见第 0 页（probe15 教训钉模块注释） | B |
| 行整形 | ✅ 卡=`<div data_url="{path}" … data_type="accc-news\|acccgov-update">`（**data_url 属性独行——ws 宽容正则**，probe14 零匹配教训）；丝带 div=类型标签；publish--day/--month/--year 三 span→ISO（三月 EN 月）；h2 标题（&#039; 实体反解）；acccgov-summary；terms-badge 主题徽章（topic%3A{id}+标签）；action_type=news\|update 内容型 tab；q 本地页内子串 | B |

命令面：

```bash
agentdata legal au_accc_actions --limit 5
agentdata legal au_accc_actions --type news --page 3 --limit 5
```

### 4.68 UK NMW naming rounds 双面 + US CFTC RED List/Dispositions 双面（2026-11-16，agentdata 0.3.64）——批 E6 负面名单批

批记：4 面/2 provider（gb_nmw 新 provider、us_cftc 就地扩 2 op）；GB/US 纯深挖零新辖域；legal 82→86、SDK 242→246 面、167→168 provider。同日双负复探：uk_ico（CF managed challenge 已罩主站 sitemap——全浏览器头套件+Node undici 双 403；2026-10-30 尚 keyless，门在加深）与 us_fcc（仍 387B Access-Denied 壳）续缓收（§5 索引行更新）。

#### `gb_nmw_round` — NMW naming-round 单轮档案面（辖域 GB；www.gov.uk /government/news/{slug} HTML；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 单轮档案（标题/正文摘要/attachment xlsx 元数据——金额与雇主数由 rounds 面下钻）；TERMS 🟢 OGL v3.0（gov.uk 全站） | B（tmp/probe-e6/ 活探+captures-e6/ 钉形） |
| 通道 | ✅ **content API 空体律**——/api/content 新闻稿 body 为空、附件只活 HTML 页（EUASL 坐标面先例——xlsx 本体走批线，transport JSON/text-only 不破）；**附件名无年份尾律**——…_16_October.xlsx 手拼年份必 404（41B 体）；slug 必来自 rounds 行（gov.uk slug 重定向撞车——外来 slug 墙+同 host 白名单 www.gov.uk） | B |
| 行整形 | ✅ 单对象非 rows：title+body 摘要+attachments[]（url/title/bytes；重复 URL 去重钉）+published/updated 诚实 null（页面无 article:*time meta——发布日唯一真源在 rounds 面 public_timestamp） | B |

命令面：

```bash
agentdata legal gb_nmw_round --slug 6-million-repaid-to-workers-as-government-cracks-down-on-employers-underpaying-their-staff
```

#### `gb_nmw_rounds` — NMW naming-rounds 轮次检索面（辖域 GB；www.gov.uk /api/search.json；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ gov.uk 自家 search API 上的固定语义册（BIS→DBT naming rounds 新闻稿族）；TERMS 🟢 OGL v3.0 | B（tmp/probe-e6/ 活探） |
| 通道 | ✅ **钉查询律**——q=`"named and shamed" "minimum wage"`+filter_format=press_release+order=-public_timestamp 是册子自己的固定语义非用户参；用户只握 --count 1-100（家族礼貌墙）与 --start 偏移（start=0 固定家首） | B |
| 行整形 | ✅ 行=title+link（slug——round 面键）+public_timestamp（发布日唯一真源）；total 在 API 首块、不逐页回填 | B |

命令面：

```bash
agentdata legal gb_nmw_rounds --count 5
agentdata legal gb_nmw_rounds --count 5 --start 10
```

#### `us_cftc_dispositions` — CFTC 处分决定册面（辖域 US；www.cftc.gov /LawRegulation/Dispositions/index.htm?page=N；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 46 页≈456 件最新优先（2026-11-16）；reparation/执法处分决定；TERMS ⚪ 联邦公共领域沿 us_cftc（0.3.51 册） | B（tmp/probe-e6/ 活探+captures-e6/ 钉形） |
| 通道 | ✅ 同 host www.cftc.gov 沿 ext-8 全浏览器头套件（0.3.51 裸 UA 403 漂移律）；page 0 基 10 行/页 | B |
| 行整形 | ✅ **锚即 PDF 律**——blurb 格锚链 /REDlist/node/{id} 直达决定书本体（/sites/default/files/YYYY/MM/）；Docket 号（25-R016）在摘要格 `<br/>` 后 `_DOCKET_RE` 直抽；实体/whitespace 摘要行（"Jane O'Brien & Others v. Testbroker, LLC"）无 docket 如实缺非硬造 | B |

命令面：

```bash
agentdata legal us_cftc_dispositions --page 0
```

#### `us_cftc_redlist` — CFTC RED List 未注册外国实体册面（辖域 US；www.cftc.gov /LearnAndProtect/Resources/Check/redlist.htm?page=N；TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 284 实体 29 页 0..28（2026-11-16）；未注册外国实体警示册；TERMS ⚪ 联邦公共领域沿 us_cftc | B（tmp/probe-e6/ 活探+captures-e6/ 钉形） |
| 通道 | ✅ **字母序律**——册体按实体名字母序整册排，Date Entered 散布 2015→2023 非排序键（翻页检索勿按日期二分）；**items_per_page 装饰律**——views 暴露的页参设置是摆设，放大页参回 0 行，页大小恒 10 末页 4 行；同 host 沿 ext-8 头套件；page 0 基 | B |
| 行整形 | ✅ 行=实体名（含 Individual/Entity 型别）+国家+Date Entered MM/DD/YYYY verbatim+行锚 /REDlist/node/{id} | B |

命令面：

```bash
agentdata legal us_cftc_redlist --page 0
```

### 4.69 US CFTC OGC Opinions & Adjudicatory Orders 册面（2026-11-17，agentdata 0.3.65）——批 E7 单面深挖

批记：1 面/0 新 provider（us_cftc 第三次就地扩 op）；US 纯深挖零新辖域；legal 86→87、SDK 246→247 面、168 provider/35 辖区不动。同日调研四负记档：kr_ftc 站改组（NEOCMS 板不在导航）、CFTC staff letters JS 渲染无 tbody、TED v3 search 秒 429+键险、climate TRACE 早已 0.2.6 世代上 v7（路线行陈旧非候选——§5/roadmap 记档）。

#### `us_cftc_opinions` — CFTC OGC 意见与裁决令册面（辖域 US；www.cftc.gov /LawRegulation/OpinionsAdjudicatoryOrders/index.htm?page=N；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ 9 页 0..8×10 末页 7 行≈87 件、日期降序 2012→2025（2026-11-17）；dispositions 之上的赔偿上诉/初裁层（OGC——当事人先行对题 "Eric Thompson, … v. …"）；TERMS ⚪ 联邦公共领域沿 us_cftc | B（tmp/probe-e7/ 活探+captures-e7/ p0/p8 双纪元钉形） |
| 通道 | ✅ 同 host www.cftc.gov 沿 ext-8 全浏览器头套件（0.3.51 裸 UA 403 漂移律）；page 0 基 10 行/页；**双纪元 PDF 路径律**——新行锚 /sites/default/files/YYYY/MM/、旧行锚 legacy /idc/groups/public/%40lropinionsandadjudicaryorders/documents/legalpleading/ 均原样（%40=@，"adjudicary" 上游自拼错永不归一——归一即断链） | B |
| 行整形 | ✅ **复数 docket 列表律**——多案由行 caption "CFTC Docket Nos. 20-R007; …; and 20-R025" 整串分号列作一个 docket_no（单数正则会抓 "Nos" 的散"s"；无空格分号 "18-R019;18-R020" 同律）；**旧代 docket 容忍律**——旧行丢 "CFTC " 前缀（"Docket No. 10-R015"）、非 R 系编号（"11-E-01"）、NFA 仲裁对（"CRAA 12-03"）皆由 opinions 专用容忍正则捕（dispositions 共享 `_DOCKET_RE` 保持 CFTC 锚定不动）；docket 锚 caption **内联**（dispositions 是 `<br/>` 后——两册摆位不同）；锚文本连 docket 一起吞、title 原样保 docket 不剥；2012 两行真无 docket caption 诚实 None | B |

命令面：

```bash
agentdata legal us_cftc_opinions --page 0
agentdata legal us_cftc_opinions --page 8
```

### 4.70 US BIS EAR Part 744 双面——实体清单筛查 + UVL/MEU 补编（2026-12-03，agentdata 0.3.85）——批 E27 后半

批记：`us_bis_entity_list` + `us_bis_744_supplements`（同 provider `us_bis`，1/2 桶）——legal 87→89、369→373；US 纯深化零新辖（39 辖不动），全 keyless。**页即册律**：一页 16.5MB UTF-8 HTML（bis.gov /regulations/ear/744）载全部 Part 744——§744.1-§744.17 正文+三补编表；无 REST、无文件分发、无增量；robots 对 /regulations 零 Disallow（2026-12-03 实查）。整页单发取回（accept bytes）缓存 24h，之后零网络全册本地筛——bulk 归批线（裸拉墙：三滤全缺=usage_error）。恰好三表形状守门（非三表=upstream_unavailable）。双源钉形：离线同页 artifact tmp/probe-audit/r542/probe1202/shell1/el744 + 真机 2026-12-03（EL 3,421+5 脚注行/UVL 186/MEU 79）；离线钉 tests/test_flat_0385.py。

#### `us_bis_entity_list` — Part 744 §744.16 实体清单筛查（辖域 US；www.bis.gov /regulations/ear/744；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 形 | 五格行：country \| entity \| license_requirement \| policy \| FR 引链；3,421 实体+5 脚注行（2026-12-03 册） | A（实测） |
| 全格 join 键律 | entity=td2 全格 verbatim（空白坍缩）——名+地址+a.k.a. 逗号联一格，绝不首逗号切；1,953/3,421 行带 a.k.a. 提及、838 块状别名表抬成 aliases[]；matched_on 回显 entity/alias/name | A（实测） |
| td1 承袭律每行跑 | country 空白=承上组——[Reserved]/结构性行也能合法开组（初版只在非保留行跑承袭、夹具首跑抓出后移到行首——修复随批披露、活体复验计数中性） | A（翻案钉） |
| 分数 sup 排除律 | td3 脚注引用 `<sup>N</sup>` 只映 1-5 号脚注 dict；页上 11 个 "1<sup>1</sup>⁄2 Miles" 分数排版形由数字相邻/分数斜杠前瞻规则排除（typography≠脚注） | A（实测） |
| FR 双形 | "76 FR 71869, 11/21/11" 与 "85 FR 64017 , October 9, 2020"（逗前空格）皆收 | A（实测） |
| 本地筛 | name=contains（entity+aliases+name 三路）；country=精确大小写不敏感；fr-citation=子串；裸拉墙≥1 滤 | A（实测） |
| 匀速 | 1/2 桶（16.5MB 单页），TTL 24h | A |

命令面：

```bash
agentdata legal us_bis_entity_list --name HiSilicon --limit 5
agentdata legal us_bis_entity_list --country "CHINA, PEOPLE'S REPUBLIC OF" --fr-citation "85 FR" --limit 5
```

（实测：--name HiSilicon 5 命中/3,421 扫——HiSilicon Optoelectronics Co., Ltd., Wuhan, Hubei, China. 全格 verbatim、policy Presumption of denial、84 FR 22963 双形收；--country PRC --fr-citation "85 FR" 304 命中；tmp/probe-e27-compose/）

#### `us_bis_744_supplements` — Part 744 补编双册 UVL/MEU 筛查（辖域 US；www.bis.gov /regulations/ear/744；TTL 24h）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 形 | 三格行（country \| entity \| FR 引链）：UVL（§744.21 未经核实清单）186+MEU（§744.22 军事最终用户）79（2026-12-03 册）；--source-list all/UVL/MEU 池收窄、行带 source_list 辨谱系 | A（实测） |
| td1 承袭律 | 同实体清单——每行跑（空 country 承上组）；UVL/MEU 行同律 | A |
| [Reserved]/结构性律 | 计数入 census（4 [Reserved]+7 结构性标签）永不作条目——三格行 td2 纯标签+空 td1/td3=上下文非数据 | A（实测） |
| MEU 国别 | 79 行国别全为 CHINA, PEOPLE'S REPUBLIC OF（2026-12-03 实查）——MEU 是对华定向清单的活体证据 | A（实测） |
| 本地筛 | 同实体清单三滤；裸拉墙≥1 滤；bulk 归批线 | A |

命令面：

```bash
agentdata legal us_bis_744_supplements --source-list MEU --country "CHINA, PEOPLE'S REPUBLIC OF" --limit 5
agentdata legal us_bis_744_supplements --name "Institute" --source-list UVL --limit 5
```

（实测：--source-list MEU --country "CHINA, PEOPLE'S REPUBLIC OF" 79/79 全量、UVL 186；--name Institute --source-list UVL 2 命中（Shanghai Institute of Applied Physics, Chinese Academy of Sciences）；tmp/probe-e27-compose/）

## 5. 划转 / 排除 / 暂缓记录（防翻案索引）

| 源 | 处置 | 依据 |
|---|---|---|
| ICO（ico.org.uk 执法政策面） | **watch（CF 门复活，缓收维持）**——2026-10-30 R6 探针过、2026-11-03 全浏览器头套 403 "Just a moment" 5.7KB 桩、2026-11-16 E5 复测仍 managed challenge（curl 与 urllib 双栈同拒，http2 栈本机无）、**2026-11-16 E6 复探再负**——全浏览器头套件+Node undici 双 403，CF 已罩主站 sitemap（10-30 尚 keyless→门在加深非抖动）、**2026-11-17 E7 复探仍负**（tmp/probe-e7/p13：sitemap+首页双 403，三连负） | Cloudflare 挑战门不稳（offshore-registries 谱系同型）；SDK 面在门上不可 ship——门回落再评（E8+ 复探队列） |
| US FCC 执法行动库（fcc.gov EDO/Applications 追踪面） | **缓收（E5 新探 2026-11-16）**——探针撞 Cloudflare managed challenge，与 uk_ico 同门同批缓收；**2026-11-16 E6 复探再负**——仍 387B Access-Denied 壳（自家 WAF 壳非 CF 挑战页）；**2026-11-17 E7 复探仍负**（tmp/probe-e7/p13：/enforcement 同壳，三连负） | CF 门族；SDK 面在门上不可 ship——门回落再评（E8+ 复探队列） |
| UK NMW/NMRL 名录（gov.uk） | **已立面（0.3.64 翻案，§4.68）**——名录 xlsx 本体仍批线沿 ZIP 二进制墙（euasl 定案不破：transport JSON/text-only）；立在册子自家的新闻检索 API+HTML 档案：gb_nmw_rounds+gb_nmw_round 双面，附件只回元数据不回 xlsx 字节 | xlsx=ZIP 二进制墙（0.3.22 euasl 定案：SDK transport JSON/text-only）——调研 §〇.2 自分形照录；search API+HTML 档案面无此墙（2026-11-16 E6 活探） |
| CBP CROSS 裁定库 | ~~暂缓待用户裁域槽位~~ → **已立面（0.3.60 翻案，§4.60/§4.61）** | 用户裁定落 legal 域海关税则轴（不开第九域）：search 面 reCAPTCHA Enterprise 门 403 不路，按号详情+册统计双面收编 |
| CourtListener REST | **search 面 2026-10-28 起匿名 401（§4.13 快照）——降 watch**；专属端点（parties/attorneys 点查）仍排除 wrap（批线 S3 bulk 已收） | search 面 2026-10-26 曾匿名免 token、10-28 加鉴权门（v4 其余端点仍开放）；专属端点要 token（key 门） |
| FEC API（api.data.gov） | 排除 wrap（批线 S3 bulk 已收） | 要 key（key 门）；bulk 免 key |
| trade.gov CSL API（search 面） | 排除 | 要 key（key 门）——**CSV 下载面不在此列：Wave 7 已 wrap（§4.11），单 CSV 免 key** |
| CFPB 投诉 API | ~~排除 wrap~~ → **已立面（0.3.31 翻案）** | 原判据是「API 域 egress 封锁族」——指的是 **api.* 域族**不是 CCDB 宿主。2026-11-03 实探：consumerfinance.gov 的 CCDB 检索面**免 key 免注册、无门控、CC0**，从本机 egress 直连 200（bulk zip 批线仍归 wave-2） |
| EU Transparency Register 主站 API | 暂缓 | 主站三连重置；门户镜像快照走批线 |
| MOFCOM 不可靠实体清单 | 批线 A-HTML | 零机读面（无 API 无 bulk） |
| EBRD 除名册 | 暂缓（CDP 二期） | 行门：列表参数含 parentPath 不可绕（0.3.21 探针，tmp/probe-debar-0321） |
| ADB 除名册 | 暂缓 | SPA 壳：数据在 JS 运行时后装，无静态机读面（0.3.21 探针同上） |
| EUASL 航空安全名单 | 暂缓（transport-compliance 批候选） | xlsx 解析面（自闭合 `<c/>` 坑已记）；AOC/ICAO 双键 join THETIS-MRV 归运输合规线 |

## 6. 已入仓源的服务层复用对照

批线（harvest/global|us/…）语料行 backend=db|staging，不经本面；本面 provider 行 backend 语义=cache（api.md §9.3 定形）。

## 7. 优先级与路线

- **Wave 1（本册，2026-10-20）**：四家全落地（dgcomp/lda/ukec/sipri），live 全链路真机过。
- Python twin（sdk/python/agentdata/providers/）已随 agentdata 0.1.6 落地（2026-10-20，五 provider + transport 扩④ form 通道）；transport 声明按栈分家——lda/ukec Node 侧 curl、Python urllib 实测直连。
- Wave 2 候选：TNA Find Case Law atom 检索（party 过滤）、CMA gov.uk 三面链、IN CCI——按需立卡再评。
- **Wave 7（2026-10-23）**：csl_screening 落地（§4.11）——首个平铺命令；制裁簇其余四源（EU FSD 三段链/UN XML/SECO/DFAT）仍批线即收未 wrap，多名单族筛查需求触发再评（CSL 已并 SDN/EL/DPL/ITAR/SSI 五主力族）。
- **Wave 8（2026-10-26）**：ecfr_search/ecfr_titles 落地（§4.12）——生而平铺第二例；legal 域「现行态×日更流」对位双面收口（eCFR×FR）。
- 批线姊妹：UN 制裁 XML（wave-1 下载）、DG COMP 全量+PDF（B(a) 独立排期）。

## 8. 限流与封装机制

core 现有件全继承（令牌桶/429 罚封/日额账本/三码闭集/form 通道扩④/curl 通道）。本域礼貌档统一 0.5 rps/burst 2（四家上游均无公布配额，自设低于社区天花板）：

| provider | rate | TTL | 通道 | 备注 |
|---|---|---|---|---|
| dgcomp | 0.5/2 | search 7d | fetch+form | apikey=公网配置明文（非凭证） |
| lda | 0.5/2 | filings 7d / registrant·client 30d | **curl** | Akamai 栈门控；匿名限流更严 |
| ukec | 0.5/2 | donations·loans 24h | **curl** | 连接级超时（undici 不通） |
| sipri | 0.5/2 | trades·countries 30d | fetch | 国别表 30 天缓存（准静态） |
| csl | 0.2/1 | screening 24h | fetch+`accept:'text'` | 单 CSV 16.8MB 全册（180s 长超时）；本地筛零上游请求 |
| ecfr | 0.5/1 | search·titles 24h | fetch | 分页只认 per_page/page（400 自曝）；节级现行态语义 |
| federalregister | 1/2 | search 24h / document 30d | fetch | 日期窗须双端（单端静默忽略）；per_page 上限 1,000、我方礼貌档 50 |
| wb | 0.2/1 | sanctioned_firms 24h | fetch+ext8 apikey | 单发全量 1.77MB；apikey=页内嵌公开常量；无 UA 门 |
| afdb | 0.2/1 | debarred 24h | fetch+**ext8 全套浏览器头** | Cloudflare UA 指纹门（0.3.21 钉死）；单发全量 276KB |
| idb | 0.5/2 | debarred 24h | fetch | CKAN DataStore 服务端检索；无公布配额自设 |
| ca_sema | 0.2/1 | listings 24h | fetch+`accept:'text'`+ext8 Accept | 406 内容协商门→text/xml；单件 2.9MB XML |
| gazette | 0.5/2 | search 12h | fetch | 公共检索面礼貌档；noticetypes 为唯一事件过滤参（noticecode/categorycode 死径）；page-size 硬帽 100 |
| ie_revenue | 0.2/1 | index 24h / defaulters 7d | fetch+`accept:'text'`+**ext8 Accept** | **406 内容协商门→text/html, \*/\***（双端点，2026-11-03 真机钉）；静态文件宿主礼貌档；季更件（csv octet-stream）；两部两 schema |
| occ | 0.5/2 | listing 12h / release 30d | fetch+`accept:'text'` | **无门控**（裸 urllib+缺省头 200，2026-11-03 钉）；发布件不可变（30d）；双 body schema 句式/表式 |
| cfpb | 0.5/2 | complaints 6h / suggest 24h | fetch | **无门控无 key**（CC0，2026-11-03 钉）；语料日更重建索引；默认 `no_aggs=true` 瘦身（上游缺省 false 一次 ~380KB/~20s）；company= 精确大小写敏感，解析通道=suggest 面 |

**limit 契约（2026-10-21 审计批 A 起，全 SDK 一致）**：数值上限维持各上游真限不统一（~~lda/ukec/dgcomp 100=我方礼貌档~~ 2026-10-26 实探翻案：lda page_size **硬钳 25**、ukec rows **硬钳 50**、dgcomp pageSize **硬顶 100**——三者「100=礼貌档」系误记，上游无公布配额但各有真限；动词面冻结旧礼貌档、0.2.0 raw 通道墙清楚失败）；凡发生截顶（请求 limit > 实际生效页大小），结果信封回显 `limit_applied`——截断必须可见，静默截顶视为缺陷（P3-7 教训）。

## 9. 0.2.0 扁平面板（legal 批，2026-10-26 Node twin 落地）

全域裁定（api.md §9）在本域落地：主面=8 平铺命令（Wave 7/8 已生 csl_screening/ecfr_search/ecfr_titles 三命令 + 本批五命令）；Python agentdata 0.2.0（client.py）是 per-key parity 真源，Node twin（service/legal/thirdparty/index.mjs commands 表）对位平移。

| 命令 | provider/op | 通道 | 墙/语义 |
|---|---|---|---|
| `dgcomp_cases_search`（初 `dgcomp_cases`） | dgcomp search | `searchRaw` **新** | query 裸 ES bool DSL 原名通道（CLI 传 JSON 文本，parse 后回显 dict）× name/instrument 糖衣（组装 SPA 同款 DSL）XOR；pageSize 墙 1-100（2026-10-26 实测 200→静默 100 行）；apiKey=公网 SPA 静态标签随 body 回显 |
| `lda_filings` | lda filings | `searchRaw` **新** | client_name/registrant_name/filing_year/ordering/page 全原名直达，双名可并用（上游 AND）；limit 墙 1-25（2026-10-26 实测 26/50/100/500 静默只回 25）；至少其一=本地安全墙（全库 70,545+ 行枚举归批线） |
| `gb_ec_donations` + `gb_ec_loans`（初合为 `uk_political_funds`） | ukec donations+loans | `donationsRaw`/`loansRaw` **新** | query 原名直达；from/to 缺省我们补端（2001-02-16 登记册起点→今——缺省上游 Total=-1 假成功）；rows 墙 1-50/面（2026-10-26 实测 51→50、200→50）；四件套嵌套 upstream={donations, loans} 双面实发参数、query 键记检索词（本命令独有形） |
| `sipri_trades_search`（初 `sipri_arms_trade`） | sipri trades | `searchRaw` **新** | filters 裸 POST 体原名通道（数字 EntityId 进 listData，原样透传不归一）× supplier/recipient 国名糖衣（先解 30 天缓存 EntityId 表，国名进 value1 会 500）XOR；pageSize 墙 1-100；raw 通道单跳无 countries 调用、resolved_countries=null |
| `federalregister_documents`（初 `federalregister_docs`） | federalregister search | `searchRaw` **新** | conditions[term]/[publication_date][gte|lte]/per_page/page/order 原名直达；单端补端成恒双端（缺 startdt→1994-01-01、缺 enddt→今——单端上游静默忽略 2026-10-23 实测）；per_page 礼貌档 50（上游上限 1,000）；四件套带 search 键（本命令独有形） |

四件套 upstream=provider raw 通道回显的 params（dgcomp 含 apiKey/text 全 form 体、sipri 含全 POST 体）。糖衣通道（dgcomp name/instrument、sipri supplier/recipient）带 deprecations（0.2.x 保留、0.3.0 移除）。存量动词面 related/fulltext 0.2.x 兼容保留。§8 limit 契约行同步翻案（lda/ukec/dgcomp 真限）。

测试纪律：dgcomp/sipri/federalregister 走默认 fetch → 离线 mock 全链（tests/node-flat-legal.test.mjs 12 例）；lda/ukec 走 curl（Akamai/连接级门控，不可 fetch-mock）→ 离线只测用法墙（墙在触网前拦），线材由真机烟测验。真机七连验（2026-10-26）：dgcomp 糖衣 Google×SA 2 案 / dgcomp raw DSL InstrumentDMA 55 案 / lda_filings Google LLC 648 申报 / uk_political_funds Unite 捐款 2,048+贷款 11（窗口 2001-02-16~今）/ sipri 糖衣 US×Angola 零命中合法空 + Russia×China 3 行证据 / sipri raw Recipient=[8] 单跳透传 / federalregister asbestos 单端补端 2026-10-01~2026-10-26。全仓回归 170/168 pass/0 fail（2 既存 skip）。

## 10. 扁平面板真机用例（2026-10-27，10 面逐面一发）

> 口径：每面一发（各面当次调用一次即录），命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。缓存默认开（TTL 见 §8），复跑命中缓存零网络；`--no-cache` 强制重取。
> 例外一面：`lda_filings` 当次为上游 403（环境类，见该面小节双态记法）。

#### `csl_screening_list` — 合并制裁名单筛查
- 命令：`agentdata legal csl_screening_list --name "VTB BANK" --limit 3`
- 参数：`--name`（打 **name + alt_names 双面**，大小写不敏感）；`--source`（名单族子串筛，如 "Entity List"）；`--type`（Entity|Individual|Vessel|Aircraft 精确筛）；`--limit`。
- 返回：`result={total_matched:15, scanned_rows:26173, limit_applied:3, rows:[{name:"VTB BANK PUBLIC JOINT STOCK COMPANY", alt_names:["JSC VTB BANK","BANK VTB OPEN JOINT STOCK COMPANY","BANK VNESHNEY TORGOVLI OPEN JOINT STOCK COMPANY",…]}×3]}`。
- 坑：**筛查 = 本地全册扫描**（单 CSV 16.8MB 一次拉全册缓存 24h，之后任意次筛查**零网络**——无配额面的 keyless 等价物）；`scanned_rows`=确实扫过的行数（审计位），`total_matched`=本地精确命中（**非上游截顶**）；**零命中 = 筛查阴性合法答案**；`--name` 命中 alt 面时回显 `matched_on`（alt 命中回正名）；`csl_screening` 是 0.1.16 发布名冻结别名（行为同 `csl_screening_list`）。

#### `ecfr_search` — 法典现行态节级检索
- 命令：`agentdata legal ecfr_search --q asbestos --limit 5`
- 参数：`--q`（检索词）、`--limit`（→上游 `per_page`）、`--page`。
- 返回：`result={rows:[{coords:"40 CFR Part 763 Subpart E Appendix D to Subpart E of Part 763", hierarchy:{title:"40", subtitle:null, chapter:"I", subchapter:"R", part:"763", subpart:"E", subject_group:null, section:null, appendix:"Appendix D to Subpart E of Part 763"}, headings:…, excerpt:…, starts_on:…, ends_on:…, change_types:…, removed:…, reserved:…, structure_index:…}×5], count:5, limit_applied:5, total:1436, total_pages:288, current_page:1, description:"Changes to sections matching 'asbestos'"}`。
- 坑：**分页只认 query/per_page/page**（`limit`/`max_results`/`agencies` 均 400 `Found unpermitted parameter`）；`coords` = 七级法典坐标（回 join 执法面用）；`starts_on~ends_on` = **该版条款生效窗**（节级变化语义，非全文检索；闭窗=已被替代）；`excerpt` 自带 `<strong>` 高亮 markup 原样保留（HTML 面）；现行**全文**流走 `federalregister_documents`（日发布流），两面包围同一主题。

#### `ecfr_titles` — 法典册级目录
- 命令：`agentdata legal ecfr_titles`
- 参数：无（本面无入参）。
- 返回：`result={count:50, active:49, as_of:"2026-10-23", titles:[{number:1, name:"General Provisions", latest_amended_on:"2022-12-29", latest_issue_date:"2026-08-10", up_to_date_as_of:"2026-10-23", reserved:false}×50]}`。
- 坑：`reserved` 册的 `up_to_date_as_of` **可能为 null**（判空跳过，别直比大小——max() 直比 TypeError 坑）；`as_of` = 全库日更水位（实测 T-2，不是当日）；`count`=50 册 / `active`=49 现行（差值=保留册）；按节查现行态走 `ecfr_search`。

#### `dgcomp_cases_search` — EU 竞争/补贴案检索
- 命令：`agentdata legal dgcomp_cases_search --name Google --instrument SA --limit 3`
- 参数：`--query`（原名通道 = 裸 ES bool DSL，CLI 传 JSON 文本）/ `--name`、`--instrument`（糖衣组装 SPA 同款 DSL）——同槽 XOR；`--page`、`--limit`（墙 1-100）。
- 返回：`result={total:2, rows:[{case_number:"SA.124330", title:"SPOT - Google", instrument:"SA", instrument_kind:"SA", member_state:"BEL", companies:[], sectors_nace:[], decision_date:null, initiation_date:"2026-07-23", dg:"COMP", url:"https://competition-cases.ec.europa.eu/…"}×2], limit_applied:3}`；`params` 回显完整 form 体（含 `apiKey:"CS_PROD_ODSE_PROD"`=公网 SPA 静态标签**非凭证**）。
- 坑：**instrument 闭集 AT|M|SA|DMA**——上游 DMA 原始值带 `Instrument` 前缀，猜 `DMA` 直发**静默 0 行**（不报错）；`--instrument DMA` 收别名后按字面进 term，行级 `instrument` 仍透传上游字面、`instrument_kind` 给稳定短码；**SA 案 title = 受益企业名**（补贴事件流）；grouped 响应仍逐文档行须按 groupById 去重；`text` 参上游必填（缺省 400）。

#### `lda_filings` — 美游说申报检索
- 命令：`agentdata legal lda_filings --client-name "Google LLC" --limit 25`
- 参数：`--client-name`（被游说企业）/ `--registrant-name`（游说公司）双名可并用（上游 AND）；`--filing-year`（官方枚举 1999–2026）；`--page`、`--ordering`、`--limit`（**墙 1-25**：26/50/100/500 静默只回 25）；至少其一 = 本地安全墙（全库 70,545+ 行枚举归批线）。
- 返回（**2026-10-26 真机 PASS**，`tmp/probe-agentdata-sdk/verify-023-run1.log` 18:10）：`--client-name "Google LLC"` → 648 条申报（行带 filing_type_display/termination_date/income/expenses 序列化为字符串金额、filing_document_url 申报件直链）。
- 2026-10-27 10:34 复验（`verify-025-gate.log`）：`upstream_unavailable` / HTTP 403——**Akamai 按客户端栈拒 undici（换 UA 无效）**，属环境类门控非请求写错。**两态并存：数据面曾通、当日被门**——判读顺序：先换出口/客户端栈定性，再判参数。**名称过滤 = 包含匹配**（`Bloom`→BLOOMBERG PHILANTHROPIES 458 命中；规格未声明语义，勿当精确过滤）。

#### `gb_ec_donations` — 英国政治捐款
- 命令：`agentdata legal gb_ec_donations --query Sainsbury --limit 3`
- 参数：`--query`（名称**包含匹配**）；`--from`/`--to`（缺省我们补登记册全史区间 2001-02-16→今——上游缺 from 恒 `Total=-1` 假成功）；`--start`、`--limit`。
- 返回：`result={total:75, rows:[{donor_or_lender:"Lord David Sainsbury", recipient:"Labour Party", recipient_registration:null, value_gbp:100000.0, date:"2026-05-22", type_description:"Cash", donation_action:null, ec_ref:"C0840522"}×3], date_range:{from:"2001-02-16", to:"2026-10-27"}}`。
- 坑：**rows 上游硬钳 50**（2026-10-26 实测；传 51→50、200→50）——`total` 是全量数、`count` 是页内行数，差额即钳制；`recipient_registration` 对受款政党是注册号（企业捐助人名直查 Companies House 号内联）；与贷款面是**两面两命令**（0.2.1 按「一命令一端点」拆自合面 `uk_political_funds`）。

#### `gb_ec_loans` — 英国政治贷款
- 命令：`agentdata legal gb_ec_loans --query bank --limit 2`
- 参数：`--query`（名称包含匹配）；`--start`、`--limit`（rows 墙 1-50）。
- 返回：`result={total:138, rows:[{donor_or_lender:"Barclays Bank Plc", recipient:"Conservative and Unionist Party", recipient_registration:"1026167", value_gbp:2000.0, date:"2022-12-01", type_description:"Authorised Participant Loan", donation_action:null, ec_ref:"AL0562494"}×2]}`。
- 坑：**贷款行没有 `LenderName` 键**——交易对手在 `LoanParticipantName`、类型在 `LoanType`（0.1.9 前本面 donor_or_lender/type_description 恒 null）；**同名不同面**：`J C Bamford` 捐款 167 笔、同一关键词在贷款面 0 笔——两义务必各打一面。

#### `sipri_trades_search` — 军贸转移国别面
- 命令：`agentdata legal sipri_trades_search --supplier "United States" --type delivered --limit 3`
- 参数：`--filters`（裸 POST 体原名通道）/ `--supplier`、`--recipient`（国名糖衣：先解 30 天缓存的 385 国 EntityId 表，再进 `listData`）同槽 XOR；`--type` 闭集 delivered|orders；`--page`、`--limit`（墙 1-100）。
- 返回：`result={rows:[{trade_id:16, supplier:"United States", recipient:"Argentina", order_year:1977, order_year_est:true, delivery_year:1978, units:6, units_est:false, designation:"S-2E Tracker", description:"anti-submarine aircraft", category:"Aircraft", sub_category:…}×3], limit_applied:3, resolved_countries:{supplier:{…}}, params:{filters,logic,type,status,pageNo,pageSize,sorts}}`。
- 坑：**国名不能直接进 value1**（上游 500）——必须数字 EntityId；`resolved_countries` 回显解出的国别（糖衣路径的证据位，raw 路径为 null）；**国别面非公司面**（公司级宇宙在 Top-100 XLSX 批线件）；`*_est` 位=估计值（order_year_est/units_est）；**零命中是合法答案**（US→Angola 历史上无大笔移交）。

#### `federalregister_documents` — 联邦法规/公告日发布流
- 命令：`agentdata legal federalregister_documents --q asbestos --startdt 2026-01-01 --enddt 2026-09-30 --limit 3`
- 参数：`--q`（→`conditions[term]`，全文级）；`--startdt`/`--enddt`（→`conditions[publication_date][gte|lte]`）；`--order`、`--page`、`--limit`（→per_page）。
- 返回：`result={rows:[{document_number:"2026-14840", title:"Asbestos", type:"Proposed Rule", publication_date:"2026-07-22", abstract:"OSHA is providing an additional comment period to allow interested people to comment on OSHA's proposal to revise the Asbestos standards. Following consi…"}×3], count:3, limit_applied:3, total:34, total_pages:12, date_range:{startdt,enddt}}`。
- 坑：**日期窗单端被上游静默忽略**——本层恒补双端（缺 startdt→1994-01-01、缺 enddt→今），`date_range` 回显实际生效区间；`document_number` 是稳定键（单档 `raw_text_url` 供批线取全文）；空 abstract 上游回空串（归 null）；本域**唯一 fulltext 面**（其余为负面/关联面）。

#### `courtlistener_opinions_search` — 美联邦+州判例检索
- 命令：`agentdata legal courtlistener_opinions_search --q asbestos`
- 参数：`--q`、`--case-name`、`--court`（court_id，如 calctapp）、`--judge`、`--docket-number`、`--filed-after`/`--filed-before`、`--order-by`、`--cursor`；`type` 恒 "o"；至少一过滤参 = 本地安全墙（全库裸扫归批线）。
- 返回：`result={total:23712, count:20, rows:[{cluster_id:9369904, docket_id:66751694, case_name:"LAOSD Asbestos Cases", case_name_full:"", court:"California Court of Appeal", court_id:"calctapp", court_citation_string:"Cal. Ct. App.", date_filed:"2023-01-23", docket_number:"B313982", status:"Published", opinions:[{download_url, local_path, cites}]}×20], next_cursor:"cz0xNDEuNzg2NDcmcz00ODU0MzQ1JnQ9byZkPTIwMjYtMTAtMjcmcD0y"}`。
- 坑：**`page_size` 被上游静默无视、恒 20/页**（传 5 仍回 20——NIH 同型陷阱）→ 本层不暴露该参；**翻页只认 `cursor`**（响应 next URL 回解 `next_cursor`）；`download_url` = **原审法院 PDF 直链**（非镜像）；`cluster_id`/`docket_id` 是稳定键，`case_name` 非稳定（曾用名/简称会变）。

#### `gb_cma_cases` — UK 竞争与市场管理局案库检索（0.2.11 生而平铺）
- 命令：`agentdata legal gb_cma_cases --q google --count 5`
- 参数：`--q`（案名/描述词，原名直达；缺省=全库枚举 ~2,591 案活数）、`--count`（默认 20，礼貌档 1-100）、`--start`（偏移翻页，默认 0）；`filter_format=cma_case` 是面语义固定参非用户参数。
- 返回：`result={total:24, count:5, rows:[{slug:"google-beatthatquote-com", title:"Google / BeatThatQuote.com", public_timestamp, description, organisations:["Competition and Markets Authority"], url}×N]}`——案名=当事公司对「A / B」型即当事方检索面；行内 slug 直连 gb_cma_case。
- 坑：**search 行 `_id`≡base_path 非 UUID**（UUID 只在 content API——行映射不冒充 content_id，slug 是双面联结键）；count 上游无墙（count=1000 整发 1000 行 2026-10-29 实测）——墙是本地礼貌档非上游钳；gov.uk **参数极简主义**（organisations/order 组合参 422）——面只收 q/count/start，扩参须逐组合实探。

#### `gb_cma_case` — UK CMA 单案全档（0.2.11 生而平铺）
- 命令：`agentdata legal gb_cma_case --slug nexfibre-slash-substantial-merger-inquiry`
- 参数：`--slug`（案页 base_path 尾段，search 行直出；整条 `/cma-cases/<slug>` 或绝对 URL 粘贴自动剥前缀）。
- 返回：`result={slug, content_id:"6757eb5e-d1fe-46e1-be23-224ce9699b9a"（UUID 稳定键）, title:"nexfibre / Substantial merger inquiry", first_published_at, public_updated_at, withdrawn:false, change_history:[{note, public_timestamp}×11], attachments:[{title, url=决定 PDF 直链, content_type, content_id}×18], body_html, organisations, url}`。
- 坑：**change_history 上游序=新→旧**（[0]=最近演变「Invitation to comment…」、末位="First published"——勿当旧→新读）；withdrawn_notice 空对象=在册（bool 归一）；attachments 逐份带 gov.uk 资产 content_id；TTL 7 天（案卡缓变，演变靠 change_history 补）。

## 11. 0.3.8 新面真机用例（2026-10-29，2 面逐面一发）

> 口径同 §10：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。证据 `tmp/probe-tna/`（r2- 前缀二轮）。

#### `gb_tna_caselaw_search` — UK 判决检索（0.3.8 生而平铺）
- 命令：`agentdata legal gb_tna_caselaw_search --party Barclays --per-page 3`
- 参数：八参上游原名——`--party`/`--judge`（当事人/法官名**整词匹配**）、`--query`（全文）、`--court`/`--tribunal`（法院码，可重复 explode，如 `--court uksc --court ewhc`）、`--order`（±date/±updated/±transformation，缺省 -date）、`--page`（≥1）、`--per-page`（礼貌档 1-50=上游缺省 50）、`--minimum-availability`（metadata/document/full-text，缺省 full-text）。
- 返回：`result={rows:[{uri:"d-2d120c68-0546-4435-8b8c-4190ae3b3c68", neutral_citation:"[2026] EWHC 2298 (Admin)", fcid:"t68nwv3m", title:"Barclays Bank UK PLC & Ors, R (on the application of) v Financial Ombudsman Service Limited", court:"High Court (Administrative Court)", published:"2026-09-07T00:00:00+00:00", updated, contenthash, html_url, data_url, pdf_url}×3], count:3, page:1, per_page:3, total_pages:18, feed_updated:"2026-09-07T09:44:47+00:00", license:"https://caselaw.nationalarchives.gov.uk/open-justice-licence"}`。
- 坑：**total_pages 来自 feed 头 link rel=last**（非计数 API）；party 是**整词**匹配（Barclays 命中 Barclays Bank UK PLC；多词短语按序全文才进 `--query`）；entry `author/name`=法院名（非作者）；**licence 禁 bulk**——勿按 total_pages 全库枚举式翻页收割（定向检索/滚动监控面）。

#### `gb_tna_caselaw_judgment` — UK 单判决全档（0.3.8 生而平铺）
- 命令：`agentdata legal gb_tna_caselaw_judgment --document-uri ewhc/admin/2026/2298`
- 参数：`--document-uri`（search 行 `uri` 直出；旧式 `ewhc/admin/2026/2298`、新式 `d-<uuid>`、`tna.<fclid>` 三形都收；整条 URL/带 `/data.xml` 尾粘贴自动剥壳）。
- 返回：`result={uri, neutral_citation:"[2026] EWHC 2298 (Admin)", court_code:"EWHC-KBD-Admin", case_number:"AC-2024-LON-003318", title:"Barclays Bank UK PLC & Ors, R (on the application of) v Financial Ombudsman Service Limited", date:"2026-09-07", judges:["MR JUSTICE DEXTER DIAS"], parties:[{name:"BARCLAYS BANK UK PLC", role:"claimant"}×9 企业+个人], contenthash, frbr_uri:"https://…/id/ewhc/admin/2026/2298", text:"<判决正文纯文本>", text_length:31967}`。
- 坑：**FRBRname/FRBRthis 案名与 URI 在 `value` 属性非元素文本**（Akn 属性承载惯例——按 text 读恒空）；当事人→角色边在 `header/<party as="#claimant|#defendant" refersTo="#eId">`（**官方结构化边**，企业+个人名都有——个人名是公开司法记录非 PII 剔除对象，但对外话术按「公开判决当事人」表述）；`judgmentBody` 全量 itertext 抽取（~32k 字/件，含页眉脚注连线符）；2025-04 前旧档可能无 header 结构（fields 容 null）。

## 12. 0.3.16 新面真机用例（2026-10-30，1 面一发即录）

> 口径同 §10/§11：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。

#### `co_sic_sanctions` — Colombia SIC 制裁库检索（0.3.16 生而平铺）
- 命令：`agentdata legal co_sic_sanctions --limit 3 --order "fecha_emitida DESC"`
- 参数：`--where`（raw SoQL，缺省不发）/`--limit`（1-500 礼貌档）/`--offset`/`--order`（缺省不发）——$-四参上游原名。
- 返回（2026-10-30 实回）：`result={rows:[{radicado:"24 503714", res_sancion:"40639", fecha_emitida:"2026-05-29T00:00:00.000", multado:"MICREDITOYA MICROFINANCIERA SAS", valor:"353999520", conducta:"Usura", sector:"Servicios de financiación"}×3], count:3, limit_applied:3, params:{"$limit":3,"$offset":0,"$order":"fecha_emitida DESC"}}`；evidence quote 形=`{multado} — {conducta} ({sector}), COP {valor}, res. {res_sancion} of {fecha_emitida}`。
- 坑：册子**无 total echo**（reason 里的 3,938 是 admission 时点计数非 API 回显）；`multado` 列含个人名（GABRIEL AMARANTO SUAREZ MANOTAS 实测在册）——SIC 公开制裁记录本体，非 PII 遮蔽对象；`$order` 是唯一排序通道（缺省序=入库序非时间序）。

## 13. 0.3.21 新面真机用例（2026-11-02，4 面一发即录）

> 口径同 §10-§12：每面一发即录（ca_sema 零命中后补一发真值过滤取证，间隔 5s），命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。

#### `afdb_debarred_entities` — 非洲开发银行除名册（0.3.21 生而平铺，本地扫）
- 命令：`agentdata legal afdb_debarred_entities --name "CHINA RAILWAY" --limit 3`
- 参数：`--name`（contains over Name）/`--type`（FIRM/INDIVIDUAL 精确）/`--basis`（contains over Basis——**按银行 token 过滤**：WBG/ADB/IDB/EBRD，上游标点不一致）/`--limit`（1-100 本地载荷墙）。
- 返回（2026-11-02 实回）：`result={rows:[{Type:"FIRM", Name:"China Railway 20th Bureau Group Corporation Ltd", Nationality:"China", From:"2026-09-24", To:"2027-10-23", Basis:"DEBARMENT:AFDB", Notes:""}×3], total_matched:39, scanned_rows:1440, limit_applied:3}`。
- 坑：**Cloudflare UA 指纹门**（ext8 全套浏览器头恒过、裸 UA 复发 403——对照实验钉死非速率门）；`To` 空=进行中；Basis 标点两态（`CROSS DEBARMENT : WBG` 带空格 vs `CROSS-DEBARMENT: ADB` 连字符）——过滤必须 contains 勿精确。

#### `ca_sema_sanctions` — 加拿大 SEMA 制裁册（0.3.21 生而平铺，本地扫）
- 命令：`agentdata legal ca_sema_sanctions --country Syria --limit 3`
- 参数：`--name`（contains over 名+aliases，`matched_on` 回命中面）/`--country`（contains over 双语格——Syria 与 Syrie 同中）/`--limit`（1-100）。
- 返回（2026-11-02 实回）：`result={rows:[{kind:"entity", name:"General Intelligence Directorate;", aliases:[], country:"Syria / Syrie", ship_imo:null, schedule:"Part 1", item:"1", date_of_listing:"2011-05-24", matched_on:null}×3], total_matched:262, scanned_rows:5708, limit_applied:3}`。
- 坑：**406 内容协商门**（Accept: application/json 被静态 XML 资产拒——op 带 `accept:'text'`+覆写 `text/xml, */*`）；标签与值都双语（`Country-Pays`、`Syria / Syrie`）；人名=GivenName×LastName 组装（上游姓氏全大写照录）；731 船带 IMO=THETIS-MRV join 键；部分 EntityOrShip 值带尾分号——上游数据质量照录。

#### `idb_debarred_entities` — 美洲开发银行制裁册（0.3.21 生而平铺，服务端检索）
- 命令：`agentdata legal idb_debarred_entities --q SHANDONG --limit 3`
- 参数：`--q`（全文，原名）/`--filters`（JSON 字段→值精确，如 `'{"To": "Ongoing"}'`）/`--limit`（1-100 礼貌档）/`--offset`/`--sort`（`From desc` 形）。
- 返回（2026-11-02 实回）：`result={rows:[{_id:43939, Title:"Shandong Hualong Landscaping Engineering Co., Ltd.", Entity:"Firm", Nationality:"China", Country:"China", From:"2015-06-09 00:00:00.000000000", To:"Ongoing", "Prohibited Practice":"Fraud", Source:"WBG cross debarment", rank:0.0573}×3], total:5, limit_applied:3, offset:0}`；`query={source:"raw", upstream:{resource_id:"cd0bd9ac-…", limit:3, offset:0, include_total:"true", q:"SHANDONG"}}`。
- 坑：`/dataset/download/<id>/csv` 回**数据集元数据**非行数据（行数据走 datastore_search）；`From` 纳秒文本照录；Country/Prohibited Practice **前导空格上游实有**（映射层 strip）；live total 1,343（census 2,603=累计口径勿混）。

#### `wb_debarred_firms` — 世界银行除名册（0.3.21 生而平铺，本地扫）
- 命令：`agentdata legal wb_debarred_firms --name "CHINA RAILWAY" --country CN --limit 3`
- 参数：`--name`（contains over SUPP_NAME）/`--country`（contains over COUNTRY_NAME **或** LAND1 精确——China/CN 双中）/`--type`（F/I/U/C 精确）/`--limit`（1-100）。
- 返回（2026-11-02 实回）：`result={rows:[{SUPP_ID:1136471, SUPP_NAME:"CHINA RAILWAY 20TH BUREAU GROUP CORPORATION LTD", SUPP_TYPE_CODE:"F", LAND1:"CN", COUNTRY_NAME:"China", SUPP_ELIG_STAT:"X-DEBARRED", DEBAR_FROM_DATE:"2026-10-16", DEBAR_TO_DATE:"2027-10-23", DEBAR_REASON:"Cross Debarment: AfDB"}×1], total_matched:1, scanned_rows:1540, limit_applied:3}`。
- 坑：apikey=页面 inline script 内嵌**浏览器公开常量**（非 .env 凭证，dgcomp 先例）；**无 UA 门**（plain UA+key=200）；`DEBAR_TO_DATE` 2999-12-31=无限期哨兵照录；行数随活册漂移（admission 1,546→验收 1,540）；DNB/REGISTER 字段全空——join 走 name×country。**跨册互证实录**：本行 `Cross Debarment: AfDB`+To 2027-10-23 与 afdb 面同名行（DEBARMENT:AFDB，To 2027-10-23）两册对上——跨行除名边活体成立。

## 14. 0.3.27 新面真机用例（2026-11-03，2 面一发即录；ie 两发=两 schema 各证）

> 口径同 §10-§13：每面一发即录（ie 双发是两张不同的表各证一发，非重跑），命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。

#### `gb_gazette_notices` — The Gazette 官方公报检索（0.3.27 生而平铺，服务端检索）
- 命令：`agentdata legal gb_gazette_notices --text acme --insolvency --page-size 5`
- 参数：`--text`（全文）/`--noticetypes`（码表 +- 拼）/`--insolvency`（13 码章预设，与显式码并集）/`--start-date`+`--end-date`（发表窗）/`--page`（≥1）/`--page-size`（1-100 上游硬帽）/`--sort`（latest-date|oldest-date）。
- 返回（2026-11-03 实回）：`result={total:25, count:5, page:1, page_size:5, rows:[…], params:{text:"acme", "results-page":1, "results-page-size":5, noticetypes:"2404+…+2702"}}`；`query={source:"raw", upstream:{同 params}}`。
- 坑：**两个死参数**——`noticecode=` 被上游静默无视（真过滤参=`noticetypes`）+`categorycode=` 回空；`f:total` 是字符串本地转 int；**2002 存量迁移行 title=类目名、placed_by="User Migration"**（公司名只在 content 里；现代行 title=公司名、placed_by=清算人（小写照录，如 "odeth thomas"）或版名 "London Gazette" 或 "Gazette production team Gazette production team" 倍词原样）；裸搜索=4,887,099 条墙本地硬拒；noticetypes=2432 单码 total=157,792（census 锚）。

#### `ie_revenue_defaulters` — 爱尔兰税务违约人名册（0.3.27 生而平铺，索引→CSV 两步）
- 命令：`agentdata legal ie_revenue_defaulters --part 1`（缺省即最新季 june 2026）；第二发 `--part 2` 证另一张表。
- 参数：`--part`（1|2——**两部=两张不同的表**）/`--year`+`--month`（双给或双缺，缺省=索引最新季）。
- 返回（2026-11-03 实回，part 1）：`result={quarter:"june 2026", part:1, kind:"court_penalties", count:55, rows:[…], available_quarters:["march 2026","june 2026"]}`——首行 `{issue_type:"PENALTIES DETERMINED BY A COURT …", name:"COLLINS, FIONNUALA", fine_amount:24172, sentence_imposed:null, charges:null}`、次行 `COSS, JOHN fine 0 + "6 MONTHS IMPRISONMENT" + charges:1`（**0 罚金=事实 0 非 None**）。
- 返回（同日 part 2 补证）：`kind:"revenue_settlements", count:20`——`3 ROCKECO LIMITED tax 549,292/total 1,266,198/unpaid null（已缴讫）`、`ALLEN RECRUITMENT … (NOW IN LIQUIDATION) total 4,147,088 全额 unpaid`、`CARITAS HEALTHCARE UNLIMITED COMPANY total 560,815/unpaid 200,119`。
- 坑：**Accept 406 门**（transport 缺省 application/json 双端点全拒——ext-8 "text/html, */*" 覆写过门，ca_sema 家族第四员；`accept:'text'` 只改响应校验不改请求头）；**part 1 表头 "Fine Amount     €" 的 € 字节是 U+FFFD 乱码**（文件自身编码事故，归一收编）；法院罚金 ".00" 尾去零（"24,172.00"→24172）；文本列非空照录（上游尾随空格是数据：`"DNK HOME DELIVERIES LIMITED "`）；索引只链当年件（march+june 在册），老年份归档页本面刻意不walk。

## 15. 0.3.28 新面真机用例（2026-11-03，1 面；两发=两 body schema 各证，ca_sema 补发先例）

> 口径同 §10-§14：每面一发即录（occ 双发是句式/表式两种 body 各证一发，非重跑），命令可直接复制。

#### `us_occ_enforcements` — OCC 银行执法公告（0.3.28 生而平铺，listing→release 两跳，本地解析）
- 命令：`agentdata legal us_occ_enforcements --year 2026 --month October`（缺省 year=今年、month=该年最新一份执法公告）；第二发 `--year 2020 --month February` 证表式 schema。
- 参数：`--year`（2005–今年——逐年列表页实证范围）/`--month`（全名，选该月公告）/`--all`（走全年每份，行带各自 release_nr）。
- 返回（2026-11-03 实回，句式）：`result={year:2026, form:"sentences", count:4, rows:[…], releases_in_year:[10 件 NR 2026-3…93], selected:[NR 2026-93]}`——Amex 行 `{kind:"bank", action_types:"Cease and Desist Order and Civil Money Penalty", name:"American Express National Bank", city:"Sandy", state:"Utah", violations:"deficiencies in the bank's BSA compliance program…", cmp_amount:350000000, dockets:["AA-ENF-2026-46","AA-ENF-2026-47"], action_docs:[ea*.pdf 绝对链], related_release:"2026-87"}`、BoA 行 `cmp_amount:750000000, docket 41`、Hamblin IAP 行 `{kind:"iap", role:"Vault Teller at a Cincinnati, Ohio, branch of Fifth Third Bank, N.A.", reason:"embezzling customer funds. The Bank suffered a loss of approximately $292,000", docket 43}`。
- 返回（同日表式补证）：`form:"tables", count:20`（NR 2020-20）——首行 `{kind:"order", ea_no:"2020-005", order_type:"Cease and Desist Orders", who:"M.Y. Safra Bank, FSB", city:"New York", state:"New York", date:"1/30/2020"}`（**who 单元格名+行+市挤一格，最后逗号切开——行名自带逗号不误切**）、Hardison 行 who="Hope Hardison, Wells Fargo Bank, National Association"。
- 坑：**双 body schema**（2024+ 句式 "Actions taken against banks are:" + `<li>` 每行动作 / ≤2020 表式 `<h2>` 节 + 4 列表——`rows_from_release` 按 schema 检测，`form` 回显）；**CMP 措辞缩放**（"civil money penalty is $750 million"→750000000，million/billion 倍数）；**月选择跨纪元**（2026+ 标题自带 "for October 2026"；2020/2010 标题无月——回落列表页日期列 MM/DD/YYYY 推断；点不存在的月=upstream_not_found 列出各公告实际月）；**多实体变体**（"against three subsidiary banks of X : B1 ; B2 ; and B3" 共担违规段）按行爆炸，`holder/holder_city/holder_state` 挂母体、缩写 docket（"55, 56, and 57"）照录；**IAP 双铰链**（"， for "/"， based on "——认罪句走后者）+docket 尾切；年份下限 2005（EASearch 1989+ 在 SDK 外，docket AA-ENF-\* 是官方 join 键）；**无任何门控**（裸 urllib+缺省头 200 实钉）。


## 16. 0.3.31 新面真机用例（2026-11-03，2 面逐面一发）

> 口径同 §10-§15：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。

#### `cfpb_suggest_company` — CFPB 公司名联想面（0.3.31 生而平铺，裸数组）
- 命令：`agentdata legal cfpb_suggest_company --text Discover`
- 参数：`--text`（必填，线上原名）/`--size`（1-100，缺省 10）。
- 返回（2026-11-03 实回）：`result={text:"Discover", count:3, suggestions:["DISCOVER BANK","Account Discovery Systems, LLC","Discovery Auto Sales LLC"], params:{text:"Discover", size:10}}`；`query={source:"raw", upstream:{text:"Discover", size:10}}`；evidence 三条=三条原拼写 + 联想面 URL。
- 坑：线上是**裸 JSON 数组**（规范建模成 SuggestResult 对象——两种形状都解析）；参数名是 `text` 不是规范里的 `suggest_text`（后者回 400）；尾斜杠是路由的一部分；这是 `company=` 精确过滤的**唯一解析通道**（品牌名不是语料键）。

#### `cfpb_complaints` — CFPB 消费者投诉检索面（0.3.31 生而平铺，OpenSearch 信封）
- 命令：`agentdata legal cfpb_complaints --search-term Discover --field company --size 3`
- 参数：`--search-term`（模糊全文本）/`--field`（company|all，须与 search-term 同给）/`--company`（**精确+大小写敏感**，可重复）/`--product`/`--issue`/`--state`/`--zip-code`/`--submitted-via`/`--timely`/`--company-response`/`--company-public-response`/`--tags`（数组过滤，可重复）/`--date-received-min|max`/`--company-received-min|max`（YYYY-MM-DD）/`--frm`（0-100000）/`--size`（1-100）/`--sort`（四值闭集）/`--search-after`/`--aggregations`（反向自上游 `no_aggs=false`）。
- 返回（2026-11-03 实回）：`result={total:44503, relation:"eq", count:3, rows:[{complaint_id:"9992717", company:"DISCOVER BANK", product:"Mortgage", sub_product:"Home equity loan or line of credit (HELOC)", issue:"Applying for a mortgage or refinancing an existing mortgage", sub_issue:"Application denials", date_received:"2024-09-02T17:35:46.000Z", date_sent_to_company:"2024-09-03T19:57:07.000Z", state:"NV", zip_code:"89512", submitted_via:"Web", timely:"Yes", company_response:"Closed with explanation", company_public_response:null, tags:"Older American"}×3], size:3, frm:0, sort:null, aggregations:null, last_updated:"2026-11-03T12:00:00-05:00", last_indexed:"2026-11-03T12:00:00-05:00", total_record_count:18879284, is_data_stale:false, has_data_issue:false, break_points:{…}}`；`query={source:"raw", upstream:{search_term:"Discover", field:"company", size:3, no_aggs:"true"}}`；三行分别是 Mortgage/NV、Debt collection/CA、Credit card/VA。
- 坑：**`company=` 精确且大小写敏感**（`TRANSUNION` → 0 命中，语料原拼写 → 2,591,659；先跑联想面取原拼写）；**`term=` 是死参**（静默回全语料）；**上游缺省 `no_aggs=false`**（一次 ~380KB/~20s——本面默认瘦身，`--aggregations` 才要）；**聚合块逐字段 doc_count 不跟随过滤**（0 命中过滤下 company 仍报 18,879,284）——它是全语料值域普查不是分面计数；数组过滤上游 explode（重复键），字符串值不按逗号切（语料公司名自带逗号）；`search_after` 令牌 = `_meta.break_points` 两值下划线连接。


## 17. 上游参数对账表（面验收标准维度 2——2026-11-03 补册）

每上游一表：已知上游查询参数 → 收编/不收编 + 证据分级（A=官方文档页 / B=一手实测 / C=推断未探）+ 探针日期。**本册补 0.3.27/0.3.28/0.3.31 四个新上游**——0.3.21 及更早的十四个上游立册早于本标准（0.3.23 验收批立），其对账另按各批当时的探针记录在案，不在此补写。

**2026-11-04 补册（本批 0.3.36–0.3.39 新 provider）**：本册新补四表——RU 俄央行 `ru_cbr_warning`（0.3.37）/ BR 央行 `br_bacen_regimes`（0.3.38）/ BR 央行 `br_bacen_complaints`（0.3.39）/ TR SPK `tr_spk`（0.3.36 遗留）。**归口口径：一 provider 一表**——同机关的 company 侧 provider 不并入本册（`ru_cbr_credit`/`br_bacen`/`tr_spk_borsa` 各在 company 册 §12 成表；`br_bacen_regimes` 与 company `br_bacen` 同 host `olinda.bcb.gov.br` 但**分属两 provider**，故分表；`br_bacen_complaints` 更在独立 host `www3.bcb.gov.br` rdrweb 上，自成一表）。**C 级标注约定**：只有研究册（册 234/235/236）记载而本树未复核的项，一律标 **C 级（册载未复核）**，不冒充实测。

### The Gazette（gb_gazette_notices）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `text` | ✅ `--text` | B（2026-11-03 实测） |
| `noticetypes` | ✅ `--noticetypes`（+-join；`--insolvency` 是其糖衣并集——企业破产码章 2404/2408/2410/2411/2414/2421-2424/2431/2432/2607/2702） | B |
| `noticecode` | ❌ **上游静默忽略**——生效过滤参是 `noticetypes`，`categorycode` 同为空集 | B（2026-11-03 实测） |
| `categorycode` / `sub-categorycode` | ❌ 上游回空集 | B（2026-10-19 配方探针） |
| `start-publish-date` / `end-publish-date` | ✅ `--start-date` / `--end-date` | B |
| `sort-by` | ✅ `--sort`（闭集 latest-date / oldest-date；缺省上游=latest-date） | B |
| `results-page` / `results-page-size` | ✅ `--page` / `--page-size`（上游硬帽 100，本地墙 1-100） | B |
| 零过滤（裸检索） | ❌ **本地墙至少一滤**：裸搜枚举全册 4,887,099 条——bulk 墙 | B（2026-11-03 实测） |
| `f:total`（字符串计数） | ✅ 收编为 `total`（上游回字符串，本层转 int） | B |
| 单条详情（`/notice/<id>/data.json?view=linked-data`） | ❌ 未立面——列表面够用；如需另开 | C（点名未探） |

### 爱尔兰税务局欠税人册（ie_revenue_defaulters）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| （**两跳无查询参**：index 页 → 季报文件） | ✅ 收编为解析链：`/en/corporate/press-office/list-of-defaulters/index.aspx` 取当前年季度文件链接（12 件 = 2 季 × 2 部 × 3 格式） | B（2026-11-03 实测） |
| `--year` / `--month` / `--part` | ✅ 走解析链选文件（`--part` 选分部；缺省最新季） | B |
| CSV 文件本体（`Accept: text/html, */*`） | ✅ 收编——**上游对缺省 `application/json` 回 406**，本层按 ext-8 覆写头（ca_sema 族第四枚） | B（2026-11-03 实测） |
| pdf / xlsx 兄弟件 | ❌ 记档不收——同季 CSV 已覆盖同一批数据（解析成本更低） | B |
| 历史年份（index 不链） | ❌ 上游不可达（index 只链当前年）——不做路径猜测 | B |
| 表头归一（尾空格 / BOM / € / FFFD） | ✅ 收编为解析层（本地归一，不外露为参数） | B |

### OCC 执法公告（us_occ_enforcements）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 路径段年份（`/news-releases/{YYYY}-news-releases.html`） | ✅ `--year`（默认当前日历年；逐年发布页 2005-2026 实存） | B（2026-11-03 实测） |
| 执法发布件筛选（标题含 "Enforcement Actions"） | ✅ 本地筛（上游按年发布全部新闻稿，执法件按标题族识别） | B |
| `--month` | ✅ **本地选件**（由发布件标题的月份推出；跨纪元回落到 listing 日期） | B |
| `--all-year` | ✅ 本地取全年（默认只取当月发布件） | B |
| 发布件正文（双 body schema） | ✅ 收编——句式（2024+）与表式（≤2020）两套解析器 | B |
| `--release`（直取指定发布件） | ❌ 未立面——本面自 listing 解析发布件链接，不外露路径参数 | C（点名未探：直取路径形态未验） |
| 检索/分页参 | ❌ 上游无——逐年发布页是静态列表页 | B |

### CFPB 消费者投诉库（cfpb_complaints / cfpb_suggest_company）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `search_term`（全文本，模糊） | ✅ `--search-term` | B（2026-11-03 实测） |
| `field`（company\|all） | ✅ `--field`（闭集两值；**必须与 `--search-term` 同给**——单独给是静默无效返回全语料，本地 usage_error 拦下） | A（官方 OpenAPI）+ B |
| `company`（数组，`explode:true`） | ✅ `--company`（**精确 + 大小写敏感**；`TRANSUNION` → 0 命中，语料原拼写 → 2,591,659；品牌名不是语料键，解析通道=联想面） | B（2026-11-03 实测） |
| `product` / `issue` / `zip_code` / `tags`（数组） | ✅ `--product` / `--issue` / `--zip-code` / `--tags`（自由文本，不设闭集——issue 实测 179 值、tags 3 值多 null、zip_code 无域） | B |
| `state`（数组，63 码） | ✅ `--state`（本地大写归一；闭集=2026-11-03 语料普查的 63 码） | B |
| `submitted_via`（6 值） | ✅ `--submitted-via`（闭集：Web/Referral/Phone/Postal mail/Fax/Email） | B（普查） |
| `timely`（Yes/No） | ✅ `--timely`（闭集） | B（普查） |
| `company_response`（8 值） | ✅ `--company-response`（闭集；另 21 条投诉无此字段） | B（普查） |
| `company_public_response` | ✅ `--company-public-response`（**不设闭集**——实测 10 桶、覆盖约 55%，闭集会把另一半合法值拒掉） | B（普查） |
| `date_received_min` / `date_received_max` | ✅ `--date-received-min` / `--date-received-max`（YYYY-MM-DD） | A+B |
| `company_received_min` / `company_received_max` | ✅ `--company-received-min` / `--company-received-max`（YYYY-MM-DD；**公司收件日**，与投诉收件日两套窗） | A+B |
| `frm`（偏移） | ✅ `--frm`（0-100000；OpenAPI maximum 100000，schema 的 minimum 1 是首页惯例，默认偏移 0） | A+B |
| `size`（页长） | ✅ `--size`（1-100，上游硬帽） | A+B |
| `sort` | ✅ `--sort`（闭集四值：relevance_desc/asc、created_date_desc/asc） | A（官方 OpenAPI） |
| `search_after`（分页令牌） | ✅ `--search-after`（形如 "<score>_<id>"，取自 `_meta.break_points["<页>"]`；helper `search_after_from`） | A（官方 OpenAPI）+ B |
| `no_aggs` | ✅ 反向收编为 `--aggregations`（上游缺省 false=带 380KB 聚合块/~20s；本面默认 true 瘦身，显式要聚合才翻回） | B（2026-11-03 实测） |
| `term` | ❌ **上游死参**——接受并静默忽略（`field=company&term=Discover` 回全语料 18,879,284 命中、每条 score 1.0）；活名是 `search_term` | B（2026-11-03 实测） |
| `text`（联想面） | ✅ `--text`（必填；线上参数名是 `text`，规范写的 `suggest_text` 会得 400 `{"text": ["This field is required."]}`） | B |
| 联想面 `size` | ✅ `--size`（1-100） | B |
| 联想面的其余过滤通道（规范 SuggestResult 里的分面字段） | ❌ 记档不收——线上裸数组只有公司串，分面未上线 | C（点名未探：线上无分面字段） |
| 投诉详情单条面（`/complaints/<id>` 形态） | ❌ 未立面——检索面已给出全部 15 字段 | C（点名未探：详情路径形态未验） |
| bulk zip 批件 | ❌ 批线（wave-2）——本面只做检索 | B |

### SEBI 执法令库（in_sebi_orders）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `smid`（POST 体） | ✅ `--category`（11 类目 verbatim slug→smid 闭集，默认 member_orders=Orders of Chairperson/Members 6,433） | B（2026-11-04 i1 smid=2 / i7 smid=6（12,020）路由实测） |
| `smText` / `sText` / `ssText`（POST 体） | ✅ 面内恒发类目官方名（smText）+ Enforcement/Orders 定语；研究册「缺一即异常」对 smText 被证伪（i5 缺 smText 仍同 25 行）——全 body 恒发不冒险 | B（i5 对照实测） |
| `next` + `doDirect`（POST 体） | ✅ `--page`（1-based→`next="n"`+`doDirect=page-1` 零基——**单一无状态通道形**：页 1/检索/日期窗/类目全走它；`next="s"`=重开检索语义、无视 doDirect 恒回页 1，面内从不用） | B（i1/i2 直跳、ip2 r1/r1b 过滤跨页、ip3 r3 等价性实测） |
| `search` | ✅ `--search`（站点自家实体滤；Adani→17；maxlength 200 本地墙） | B（i3 实测） |
| `fromDate` / `toDate` | ✅ `--from-date` / `--to-date`（**DD-MM-YYYY**——表单原生格式本地墙附格式证据；2026-10 窗→5 令） | B（i4 实测） |
| `fromYear` / `toYear` / `deptId` / `sid` / `ssid` / `ssidhidden` / `intmid` / `nextValue`（POST 体） | ✅ 面内恒发定值（站点 JS 原样——协议支架非用户面） | B（p8 wire 钉 + ip1 全通） |
| 片段首部隐藏输入（`totalpage` 值不带引号 / `nextDel` / `nextValue`） | ✅ `totalpage`→`pages`（正则容忍无引号形）；nextDel=0=净空页信号 | B（i1/i6 实测） |
| 页脚 `1 to 25 of 6433 records` | ✅ →`total`（+`count`/`has_more`）；**越末页页脚缺席→total=None 且回 `<p>No record(s) available.</p>` 净空页——非吸附**（kz_gbd_ul 相反） | B（i6 doDirect=99999 实测） |
| 行 `<td>Date</td><td><a class='points'>` | ✅ →`{date（原文"Nov 03, 2026"）, title（unescape）, url（令 PDF 直链）}` | B（i1 实测） |
| `#@#` 后面包屑 | ❌ 不收编（active_page 复述类目名——类目已在 category_name） | B |

### RU 俄央行非法金融警示册 — 非法金融实体负面册（ru_cbr_warning_list；www.cbr.ru；2026-11-04 批次研究探 / 2026-11-04 验收审计活探）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 导出 id 路径段 `123126`（`/Queries/UniDbQuery/DownloadExcel/<id>`） | ✅ 收编为固定路径（UniDbQuery 通用导出族的警示册号） | B（2026-11-04 实测 200 + 干净 PK 魔数） |
| `FromDate` | ✅ 面内恒发 `01/01/2014`（**美式日期序 MM/DD/YYYY**；无害超发——册史自 2021-02-01 起） | B（2026-11-04 实测；设计卡 §4.26 载） |
| `ToDate` | ✅ 面内恒发「今天 UTC」（MM/DD/YYYY；随每夜重建滚缓存键） | B（同上） |
| `posted` | ✅ 面内恒发 `False` | B（同上） |
| `backUrl`（`%2Finside%2Fwarning-list%2F`） | ❌ **不收编不上送**——上游接受（册 235 记录的带参 URL 回 27,636 行 200），但它只是站内返回锚、无筛选语义；我方不发亦 200 | C（册 235 载，**本树未复核**） |
| 响应体（xlsx 二进制 ~3.1MB，`PK\x03\x04`） | ✅ 收编为 transport 扩 ⑨ `accept:'bytes'`（体以无损 latin-1 串过栈——utf-8-replace 会以 U+FFFD 毒化 ZIP；provider 层 `.encode('latin-1')` 还原 + stdlib zipfile） | B（2026-11-04 实测干净 PK 魔数；2026-11-04 审计复核 from_cache=false） |
| 12 列 `Дата` / `Название` / `ИНН` / `Адрес` / `Сайт` / `Признаки, установленные Банком России` / `Регионы` / `Согласно ЕГРЮЛ/ЕГРИП, деятельность прекращена` / `Дополнительно` / `Внутренний идентификатор записи` / `Дата последнего обновления данных` / `Тип записи` | ✅ 逐列 verbatim 收编为 snake 键（sheet 全 inline string，无 sharedStrings.xml） | B（2026-11-04 实测 27,635 行 × 12 列） |
| `ИНН`（24,541/27,635 行空） | ✅ 收编为 null（互联网项目不带税号——**不拿他键顶替**） | B（2026-11-04 实测 3,094 行有 ИНН） |
| `Признаки…` 单元格多值 | ✅ 收编为 `violations` 原文 + 逐段匹配（逗号/换行拆段——**两行内嵌裸 \r\n** 原样保留） | B（2026-11-04 六违规种 census 钉） |
| `Регионы`="0" / `Дополнительно` 数值 / `Внутренний идентификатор записи` 空 | ✅ 原样保留 / null（语义未公布**不造义**） | B（2026-11-04 实测） |
| `Тип записи` 六型（Интернет-проект / Юридическое лицо / Точка присутствия / Компания / Индивидуальный предприниматель / Прочее） | ✅ 收编为 `record_type` verbatim + `--type` 英文闭集映射 | B（2026-11-04 census 22,798/3,030/924/818/64/1） |
| （上游无逐行查询面）`--name` / `--inn` / `--site` / `--violation` / `--type` | ✅ **全部为本地扫过滤**（`--site` 吃 Сайт AND Адрес 双列——互联网项目行的地址列带 `t.me/…` 机器人与 `*.workers.dev` 前端域名） | B（2026-11-04 L4 活体：pyramid 14,666/27,635 命中） |
| 其余查询/分页参数 | ❌ **上游无查询面**——整册一发 3.1MB xlsx，27,635 行本地扫 | B（2026-11-04 实测） |

### BR 巴西央行特别机制册 — 司法外清算负面册（br_bacen_regimes；olinda.bcb.gov.br；2026-11-04）

> 同 host 同框架的 Olinda 公共死参（`$inlinecount=allpages` / `$count` / `?AnoMes=` / IFDATA 双 FunctionImport / `RankingOuvidorias`）**已逐条成表于 company 册 §12 `br_bacen` 表**，此处不重复列。

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `$top` | ✅ 面内恒发 `10000`（一发取全 25 行） | B（2026-11-04 实测 200） |
| `$format` | ✅ 面内恒发 `json` | B（2026-11-04 实测） |
| 服务路径 `regimes_especiais` + 资源 `Regimes` | ✅ 收编为唯一端点（`/olinda/servico/regimes_especiais/versao/v1/odata/Regimes`） | B（2026-11-04 实测） |
| `CnpjInstituicao`（14 位全键）/ `CnpjRaiz`（8 位根） | ✅ 双收双匹配——`--cnpj` 8 位根或 14 位全键都收（根对齐 institutions 面） | B（2026-11-04 实测：每行双键俱在） |
| `NomeInstituicao` | ✅ 收编为 `name`（`--name` contains） | B（2026-11-04 实测） |
| `Tipo` | ✅ 收编为 `tipo`（今日单态 **LIQUIDAÇÃO EXTRAJUDICIAL 全 25 行**——册自家措辞 verbatim） | B（2026-11-04 census 钉） |
| `Inicio` | ✅ 收编为 `inicio`（dd/mm/yyyy verbatim，02/08/2013→30/04/2026） | B（2026-11-04 实测） |
| `Responsavel` / `Emails` / `Telefones` | ✅ 逐列收编为清算组自家联络块（`Responsavel` 25/25 有——法定公示的自然人名照录，不另立人级实体） | B（2026-11-04 实测） |
| `Endereco` / `Municipio` / `UF` / `CEP` | ✅ 收编为地址块（UF=2 字母州码） | B（2026-11-04 实测） |
| （上游只有上列 `$` 系与路径段）`--name` / `--cnpj` / `--uf` | ✅ **全部为本地扫过滤**；`--limit` 1-100 为本地切片墙；空结果=**无特别机制在册**（合法阴性） | B（2026-11-04 实测 25 行 + L4 活体一发） |
| （上游其余参数未探） | ❌ **不收编**——OData 通用查询项（`$filter` / `$select` / `$orderby` / `$expand` / `$apply` 等）**未逐一实测**，不臆造其行为（下游若需筛选语义，须再启探针） | C（点名未探） |

### BR 巴西央行 RDR 投诉指数排名 — 消费者投诉指数面（br_bacen_complaints；www3.bcb.gov.br；2026-11-04）

> 独立 host（`www3.bcb.gov.br` rdrweb，与 Olinda 册族分家）→ 自成一表。

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 期间目录端点 `/rdrweb/rest/ext/ranking` | ✅ 收编为**期间轴**（目录 JSON 键 `anos`/`periodicidades`/`periodos`/`tipos`；13 年 2014→2026） | B（2026-11-04 实测 200） |
| `ano` | ✅ `--ano`（目录年；**解析序=年优先**——不带年若跨年解析会静默落到 2016 BIMESTRAL 老面板） | B（2026-11-04 实测 banks 2026-T3 221 行） |
| `periodicidade` | ✅ `--periodicidade`（MENSAL 2014-2015 / BIMESTRAL 2016 / TRIMESTRAL 银行 / SEMESTRAL 财团 2017→） | B（2026-11-04 实测 2015 MENSAL 老期） |
| `periodo` | ✅ `--periodo`（年内验证；与目录不符→usage_error 附可用组合 + 「older panels: pass an explicit --ano」） | B（2026-11-04 实测） |
| `tipo` | ✅ `--tipo` 闭集 banks\|consortiums → 上游词 `Bancos e financeiras` / `Consorcios`（含空格的词经 quote_plus 成 `+`，上游照收） | B（2026-11-04 实测两型） |
| ghost 组合（目录未列的 (ano, periodicidade, periodo, tipo)） | ❌ **不收编**——上游回 **HTTP 204 + 0 字节体**；我方在 wire 之前用目录校验拦下（usage_error 附可用组合） | B（2026-11-04 实测 204/0B） |
| CSV 头行首列 `Ano` | ✅ 收编为 `ano`（**按列位取头行第 0 列**，不按名匹配；随行落库，供多期拼接） | B（2026-11-04 行形实测） |
| `Instituição financeira` / `Administradora de consórcio` | ✅ 收编为 `name`（随 tipo 变的两列择一——banks 取前者、consortiums 取后者） | B（2026-11-04 实测两型） |
| `CNPJ IF` / `CNPJ AC` | ✅ 收编为 `cnpj_root`（8 位根；**consortiums 唯一全行覆盖**；conglomerate 行该列留空→null） | B（2026-11-04 实测 consortiums 85 行全有） |
| `Categoria` / `Tipo` | ✅ 收编为 `categoria` / `tipo`（标签 verbatim：`Top 15 - Bancos, Financeiras e Instituições de Pagamento` / `Demais Bancos, Financeiras e Instituições de Pagamento` / `Menos de dois milhões de clientes` / `Mais de dois milhões de clientes`；`Conglomerado` / `Banco/financeira`） | B（2026-11-04 实测 + 离线钉 `test_flat_legal_br_bacen_complaints.py` 行形） |
| `Índice` | ✅ 收编为 `indice`（**pt-BR 逗号小数 + 千分位**→float；**只对排名机构计算**——诚实空→null 非 0） | B（2026-11-04 实测 max 859.383,75 → 859383.75；73/221 有值） |
| `Trimestre` / `Mês` / `Semestre`（期间列三形随 era 变） | ✅ 收编为 `periodo`（择列解析） | B（2026-11-04 实测 banks T / consortiums S / 2015 M 三形） |
| 计数列族（`Quantidade total de reclamações respondidas` / `Quantidade de reclamações procedentes` / `Quantidade de reclamações procedentes extrapoladas` / `Quantidade total de reclamações analisadas` / `Quantidade de reclamações reguladas procedentes` / `Quantidade de reclamações reguladas - outras` / `Quantidade de reclamações não reguladas` / `Quantidade total de reclamações` / `Quantidade total de clientes – CCS e SCR` / `Quantidade de clientes – CCS` / `Quantidade de clientes – SCR` / `Quantidade de clientes – FGC` / `Quantidade de clientes – Consorciados`） | ✅ 逐列收编为 `answered`/`upheld`/`upheld_extrapolated`/`analyzed`/`regulated_upheld`/`regulated_other`/`unregulated`/`complaints_total`/`clients_total`/`clients_ccs`/`clients_scr`/`clients_fgc`/`clients_consorciados`——**行内 present-only**（schema 随时代漂移） | B（2026-11-04 实测 2015 老期列族 + FGC） |
| 分号分隔与尾随 `;`（cp1252 无 BOM） | ✅ 收编为解析层（假空列剔除；cp1252 自解保 Índice/– 字符） | B（2026-11-04 实测） |
| （上游无行级查询面）`--name` / `--cnpj` | ✅ **全部为本地扫过滤**（`--cnpj` 8 位根或 14 位全键，前 8 位匹配） | B（2026-11-04 L4 活体三发） |

### TR SPK 行政执法双册 — 罚款整册 + 交易禁令双墙（tr_spk_fines / tr_spk_bans；ws.spk.gov.tr；2026-11-04）

> 同机关的 company 侧 provider `tr_spk_borsa`（主档）已在 company 册 §12 成表，本表只管 legal 两面（负面执法）。

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 罚款整册端点 `TumIdariParaCezalari` | ✅ 收编为 fines 面——**一发 1.3MB 全册 2,281 行**（无分页无检索） | B（2026-11-04 t1 实测 200） |
| POST 体 `{"yil": …}`（`IdariParaCezalari` 按年筛参） | ❌ **不收编不上送**——上游**静默忽略**（回与全量同包）；按年 GET 兄弟端点能答，但整册一发时冗余 | B（2026-11-04 实测钉死；rate-limits v1.23→v1.24 载） |
| 禁令人墙 `IslemYasaklari/Kisiler` | ✅ 收编为禁令人墙（295 行：`mkkSicilNo` **官方打码** `28***449********` + `isimSoyisim`） | B（2026-11-04 t2 实测） |
| 禁令公司墙 `IslemYasaklari/Sirketler` | ✅ 收编为禁令公司墙（3 行：`mersisNo` 16 位 MERSIS 全键 + `unvani`） | B（2026-11-04 t2 实测） |
| 路径段 `mersisNo`（`IslemYasaklari/Sirket/{mersisNo}`） | ✅ 收编——公司行自动补明细 GET（**禁令的实质=被禁股票**：`pay` 发行人全名 / `payKodu` BIST ticker / `kurulKararTarihi` / `kurulKararNo`） | B（2026-11-04 L4 活体：ALKLC 边） |
| 人物明细端点 `IslemYasaklari/Kisi/{id}` | ❌ **不收编**——上游以**打码后的 mkkSicilNo** 作 id 回**空数组**（其键=未打码 MKK 号，公开面不给）→ 人物行只保两列，不装明细 | B（2026-11-04 t2 实测答空） |
| 14 列（`id` / `mkkSicilNo` / `unvan` / `kurulKararTarihi` / `kurulKararNo` / `aciklama` / `yasa` / `teblig` / `madde` / `tutar` / `davaBilgisi` / `yargilamaAsamasi` / `kurulKarari` / `ihlal`） | ✅ 逐列 verbatim 收编（`aciklama` 内嵌换行保 verbatim；`yasa` 仅 1 行 / `madde` 仅 4 行非空——**违规实质在 `teblig` + `ihlal`**；`tutar`=TL 罚额 9,321→362,123,139.86） | B（2026-11-04 实测 2,281 行 census） |
| `mkkSicilNo` 打码形 / `unvan` null 6 行 | ✅ 原样收编（**1,281/2,281 行为自然人**；打码键不可反查，不造未掩码值） | B（2026-11-04 实测） |
| `davaBilgisi` / `yargilamaAsamasi` | ✅ 原样收编（Var 682 / Yok 1,599；`yargilamaAsamasi` 恰在 Var 行填值） | B（2026-11-04 实测） |
| Swagger v2 机读目录（`/swagger/v2/swagger.json`，80 端点） | ❌ **不收编**——是选面用的机读目录，非数据面（本面端点集已定） | B（2026-11-04 实测；company 册 §12 TR SPK Borsa 表同源记载） |
| （上游其余参数未探） | ❌ **不收编**——本表只覆盖上列七端点；Swagger 目录中**其余端点的查询参未逐一实测**，不臆造其行为（要立新面须再启探针） | C（点名未探） |
| （上游无行级查询面）`--name` / `--year` / `--type` | ✅ **全部为本地扫过滤**（`--name` 吃 `isimSoyisim`/`unvani`/`pay`——筛被禁发行人即中禁令方行；`--year`=决议年 2016→2026） | B（2026-11-04 L4 活体两发） |

## 18. 0.3.35 新面真机用例（2026-11-04，1 面一发即录；**legal 域首个 IN 面**）

> 口径同 §10-§16：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。

#### `in_sebi_orders` — SEBI 执法令库检索面（0.3.35 生而平铺，无状态 AJAX 片段单通道）
- 命令：`agentdata legal in_sebi_orders --search Adani`
- 参数：`--category`（11 类目闭集，缺省 member_orders）/`--search`（≤200 字符）/`--from-date`/`--to-date`（**DD-MM-YYYY**，本地墙）/`--page`（1 起，doDirect=page-1 零基）。
- 返回（2026-11-04 实回，tmp/probe-legal-0335/l4/orders_adani.json）：`reason="SEBI orders (Orders of Chairperson/Members): 17 orders matching \"Adani\", page 1/1, top Sep 29, 2026 — Corrigendum to the final order in the matter of Adani Group Companies"`；`result={total:17, pages:1, page:1, count:17, has_more:false, category:"member_orders", category_name:"Orders of Chairperson/Members", rows:[{date:"Sep 29, 2026", title:"Corrigendum to the final order in the matter of Adani Group Companies for alleged MPS violation", url:"…corrigendum-…_104795.html"}, {date:"Sep 28, 2026", title:"Final order in the matter of Adani Group Companies for alleged MPS violation", url:"…ORDER_1790584774.pdf"}, …6,433 库中的 17 条 Adani 全史 2013-2026], params:{16 字段全送——smid:"2"/smText:"Orders of Chairperson/Members"/next:"n"/doDirect:"0"…}}`；evidence 前五条=日期·标题+令文直链。
- 坑：**一条无状态 POST 通道管翻页+检索+日期窗**（公共列表页的 GET 翻页参上游不吃）；`total` 真源=页脚 `1 to 25 of N records` 非隐藏 totalpage（后者 value= 无引号仍可解析）；**越末页=净空页非吸附**（No record(s) available + total→None——kz_gbd_ul 反面）；每页 25 行上游定死；无任何门控——诚实 agentdata UA 直连全通（代理+Chrome UA 通道已证伪，kr_hometax 先例）；与 company 域两面同主机 www.sebi.gov.in 共享 host 层桶 0.5 rps。

## 19. 0.3.36 新面真机用例（2026-11-04，legal 两面一发即录；**legal 域首个 TR 面**）

> 口径同 §10-§18：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。

#### `tr_spk_fines` — SPK 行政罚款整册扫描面（0.3.36 生而平铺，本地扫家族）
- 命令：`agentdata legal tr_spk_fines --name "FERUDUN" --year 2025`
- 参数：`--name`（contains，unvan——公司或人名）/`--year`（kurulKarar 年 4 位硬墙）/`--limit`（1-100 本地切片）。
- 返回（2026-11-04 实回，tmp/probe-tr-spk-0336/l4/fines_ferudun.json）：`reason="SPK administrative fines: 1 of 2,281 rows matched (name contains \"FERUDUN\"), karar year 2025 — 1,281 of 2,281 subjects are individuals (mkkSicilNo arrives masked), karar years 2016→2026, dava Var 682; …"`；`result={total_matched:1, scanned_rows:2281, census:{persons:1281, firms:1000, dava_var:682, year_min:"2016", year_max:"2026"}, rows:[{id:1156, mkkSicilNo:"13***010********", unvan:"FERUDUN ÇAVUŞER", kurulKararNo:"67/2403", tutar:335245775.74, davaBilgisi:"Var", yargilamaAsamasi:"Dava açıldı/Yargılama sürüyor", …14 列 verbatim}]}`；evidence=`FERUDUN ÇAVUŞER · karar 67/2403 2025-12-25 · ₺335,245,775.74 · VI-104.1…`。
- 坑：整册一发 1.3MB（上游无查询面——POST `yil` 体静默忽略）；人名掩码 MKK（人物明细端点键=未掩码号不公开）；census 随 reason 出（零命中=干净筛查）；通道=诚实 UA 直连零附加头（Chrome UA+代理+Referer 研究套已证伪）。

#### `tr_spk_bans` — SPK 交易禁令双墙面（0.3.36 生而平铺，公司行自动补禁令边）
- 命令：`agentdata legal tr_spk_bans --type company`
- 参数：`--name`（contains——人名/公司名/**被禁发行人名**）/`--type`（person|company）/`--limit`（1-100）。
- 返回（2026-11-04 实回，tmp/probe-tr-spk-0336/l4/bans_company.json）：`reason="SPK trading bans: 3 of 298 rows matched (295 persons + 3 companies on the walls, type company) — company rows carry bans = …"`；`result={total_matched:3, scanned:{persons:295, companies:3}, rows:[{kind:"company", mersisNo:"0167136819300001", unvani:"BEYLERBEYİ PORTFÖY YÖNETİMİ ANONİM ŞİRKETİ", bans:[{pay:"ALTINKILIÇ GIDA VE SÜT SANAYİ TİCARET ANONİM ŞİRKETİ", payKodu:"ALKLC", kurulKararTarihi:"2025-11-07T00:00:00", kurulKararNo:"58/2069"}]}, …3 公司各带边]}`；evidence=`BEYLERBEYİ … · MERSIS 0167136819300001 · banned: ALKLC (ALTINKILIÇ …) karar 58/2069 2025-11-07`。
- 坑：冷调=2 列表 GET+3 明细 GET（公司禁令边=BIST 代码实质）；人物行保两列（掩码 MKK 键不可查明细）；与 `tr_spk_fines` 同 provider 同限流桶。

## 20. 0.3.37 新面真机用例（2026-11-04，1 面一发即录；**legal 域首个 RU 面**）

> 口径同 §10-§19：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。

#### `ru_cbr_warning_list` — 俄央行非法金融警示册整册扫描面（0.3.37 生而平铺，本地扫家族；transport 扩 ⑨ `accept:'bytes'` 首启）
- 命令：`agentdata legal ru_cbr_warning_list --violation pyramid --limit 5`
- 参数：`--name`（contains，Название）/`--inn`（ИНН 精确数字键）/`--site`（contains——Сайт AND Адрес 双列，互联网项目前端在地址列）/`--violation`（pyramid|illegal_securities_professional|illegal_lender|illegal_investment_solicitation|illegal_platform_operator|illegal_insurance_activity）/`--type`（internet_project|legal_entity|individual_entrepreneur|presence_point|company|other）/`--limit`（1-100 本地切片）。
- 返回（2026-11-04 实回，tmp/probe-ru-cbr-0337/l4/warning_pyramid.json）：`reason="Bank of Russia warning list: 14,666 of 27,635 rows matched, violation=pyramid — register span 2021-02-01→2026-11-03, ИНН present on only 3,094 rows; …"`；`result={total_matched:14666, scanned_rows:27635, census:{total:27635, with_inn:3094, date_min:"2021-02-01", date_max:"2026-11-03", by_record_type:{Интернет-проект:22798, Юридическое лицо:3030, Точка присутствия:924, Компания:818, Индивидуальный предприниматель:64, Прочее:1}, by_violation:{…六种逐段计}}, rows:[{date:"2026-11-03", name:"550D&A …", record_type:"Интернет-проект", …12 列 verbatim}]}`。
- 坑：整册一发 3.1MB xlsx（上游无查询面）；`accept:'bytes'` 无损 latin-1 通道（utf-8-replace 毒化 ZIP 的教训——curl 栈已拦）；inline string 解析（无 sharedStrings.xml）；Excel 序列日期 → ISO；违规种滤器拆逗号/换行逐段匹配（行保 verbatim 含裸 \r\n）；`--site` 双列通吃（互联网项目 t.me/*/workers.dev 前端在地址列）；零命中=册上无警示（合法答案）。

## 21. 0.3.47 新面真机用例（2026-11-05，2 面逐面一发即录；**legal 域首个 AT 面**）

> 口径同 §10-§20：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。RIS OGD API v2.6（data.bka.gv.at，keyless CC BY 4.0）双端点：Judikatur（判例 ~1.01M 件/16 分庭）+ Bundesrecht/BrKons（合并联邦法 442,058 件）；www.ris.bka=WAF 壳永不触碰，ogd.ris=全文主机（API 行自带 URL，SDK 只给坐标）。探针 tmp/probe-at-ris-0347/（8 发）。

#### `at_ris_judgments` — RIS Judikatur 判例检索面（0.3.47 生而平铺；16 分庭 exact-case 闭环集）
- 命令：`agentdata legal at_ris_judgments --court Justiz --case-number "2 Ob 52/16k" --limit 3`
- 参数：`--court`（16 值 exact-case 闭环集，默认 Justiz=OGH/OLG/LG/BG 合并）/`--q`（Suchworte 全文）/`--case-number`（Geschaeftszahl 原空格）/`--norm`（规范引用轴）/`--date-from`/`--date-to`（Entscheidungsdatum 窗，YYYY-MM-DD）/`--page`（Seitennummer，1 基）/`--limit`（1-100 本地切片）。
- 返回（2026-11-05 实回）：`reason="RIS Judikatur shard Justiz: page 1 of 2 (27 documents; census 2026-11-03 138,516, live drift is the daily refresh), Geschaeftszahl 2 Ob 52/16k — page size pinned at 20 upstream; rows carry ECLI verbatim and document coordinates…"`；`result={court:"Justiz", page:1, page_size:20, total:27, rows:[{ris_id:"JJR_20170427_OGH0002_0020OB00052_16K0000_002", ecli:"ECLI:AT:OGH0002:2017:RS0131523", geschaeftszahlen:["2Ob52/16k","6Ob114/25w"], dokumenttyp:"Rechtssatz", entscheidungsdatum:"2026-09-29", texts:[…坐标（Geschaeftszahl/Dokumenttyp/Gericht/Entscheidungsdatum/DokumentUrl）], dokument_url:"https://ogd.ris.bka.gv.at/Dokument.wxe?…"}], census:{corpus_apps:16, corpus_documents:1008601, shard_census_2026_11_03:{Justiz:138516, Vwgh:357753, …16 分庭}}}`；`evidence[0].quote="ECLI:AT:OGH0002:2017:RS0131523 · 2Ob52/16k · Rechtssatz · 2026-09-29"`。
- 坑：**Applikation 大小写墙**（Vwgh 200；VWGH 答 200+OgdSearchResult.Error 体自曝 schema 词典；`?Vwgh=true` 布尔形被静默无视→悄悄答 Justiz——三态最毒的一种，本地闭环墙拦在电前）；**PageSize 钉 20**（DokumenteProSeite 3/10/50/100 全 schema 验证失败）；**越末页=HTTP 500 德语页墙**（重试后 upstream_unavailable，绝不给空页——先读 total 再翻 ceil(total/20) 内）；Geschaeftszahl 挤压格（行内 "2Ob52/16k" 与查询原空格 "2 Ob 52/16k" 同hit 27 行）；分庭域分离（2 Ob 案号在 Justiz，Vwgh 上同号 0 行=合法答案）；XML→JSON cast（单值裹 {"item":v}，Hits 总数在 "#text"）；'+'≡'%20' 字节同（实测）。

#### `at_ris_statutes` — RIS Bundesrecht/BrKons 合并联邦法面（0.3.47 生而平铺）
- 命令：`agentdata legal at_ris_statutes --q GmbH --limit 3`
- 参数：`--q`（Suchworte 全文，GmbH→6,908）/`--page`/`--limit`（1-100 本地切片）。
- 返回（2026-11-05 实回）：`reason="RIS Bundesrecht/BrKons: page 1 of 346 (6,908 documents; census 2026-11-03 442,058) (Suchworte contains \"GmbH\") — consolidated federal law: Stammnorm/Novellen BGBl axes + in-force window; …"`；`result={page:1, page_size:20, total:6908, rows:[{nor_id:"NOR40058033", organ:"BKA (Bundeskanzleramt)", kurztitel:"13. Nachtrag zum Arzneibuch", eli:"https://www.ris.bka.gv.at/eli/bgbl/ii/2004/416/P3/NOR40058033", kundmachungsorgan:"BGBl. II Nr. 416/2004", typ:"V", dokumenttyp:"Paragraph", artikel_paragraph_anlage:"§ 3", paragraphnummer:"3", stammnorm_publikationsorgan:"BGBl. II Nr.", …}], census:{shard:"BrKons", corpus_documents_2026_11_03:442058}}`。
- 坑：NOR id+ELI 双坐标；Stammnorm/Novellen BGBl 双引用轴；**Ausserkrafttretensdatum present-only**（在效规范无此键——缺席=在效）；越末页 500 墙同 Judikatur；Applikation 固定 BrKons（Bundesrecht 唯一子应用，面内写死）。

## 22. 0.3.50 新面真机用例（2026-11-09，6 面逐面一发即录；**legal 域首个 EE 与 UA 面，辖域 27→29**）

> 口径同 §10-§21：每面一发即录，命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。执法/党产实时面第一梯队四源六面：FERC eLibrary（POST 检索+Cloudflare UA 指纹门）+ SIPO 游说册（13 参 404 墙）+ ERJK 双面（/et/ 前缀墙）+ NAZK 双面（全 POST+pageSize 服务端钳位）。探针 tmp/probe-sdk0350/（15 发）+ 真机四件 l4/{ferc_docket,sipo,erjk,nazk}.json。

#### `us_ferc_elibrary` — FERC eLibrary 档案检索面（0.3.50 生而平铺；Cloudflare UA 指纹门）
- 命令：`agentdata legal us_ferc_elibrary --docket CP17-101 --limit 5`
- 参数：`--text`（searchText 全文）/`--docket`（docketNumber，子档后缀 verbatim：CP17-101-007）/`--date-type`（filed_date/issued_date/posted_date/created_date 四值闭集）+`--date-from`/`--date-to`（双给或双缺，YYYY-MM-DD）/`--page`（curPage）/`--limit`（1-1000，resultsPerPage 实测顶）。
- 返回（2026-11-09 实回）：`reason="FERC eLibrary: 8,763 documents match (docket CP17-101) — page 1 × 5 (5 rows); the corpus spans 1980→today over pipeline certificates, hydro licenses, tariffs and rate cases; docketNumbers list + the three date faces ride every row"`；`result={total:8763, page:1, page_size:5, count:5, rows:[{documentId:"DCD76394-…", description:"Environmental Compliance Monitoring Report for the Northeast Supply Enhancement Project…", category:"…", acesssionNumber:"20261102-3003", issuedDate:"…", filedDate:"…", postedDate:"…", docketNumbers:[…], score:…, …16 键 verbatim minus reference}]}`；`query.upstream={searchText:"*", docketSearches:[{docketNumber:"CP17-101", subDocketNumbers:[]}], dateSearches:[], resultsPerPage:5, curPage:1}`。
- 坑：**Cloudflare UA 指纹门**（礼貌 agentdata UA=403；Chrome UA+Accept+Origin+Referer 全套=200——afdb ext-⑧ 家族第五员，面内自带头套）；**acesssionNumber 上游自拼三 s 照录**=官方键（PDF 骑下载端点 SDK 域外）；date_type 四值闭集、单界日期不发（本地墙）；wildcard 语义 searchText="*"（上游自家形，verbatim 发送）；全档 totalHits=4,722,924（1980→，p01 活锚）。

#### `ie_sipo_lobbying` — 爱尔兰 SIPO 游说登记册检索面（0.3.50 生而平铺）
- 命令：`agentdata legal ie_sipo_lobbying --query-text energy --limit 5`
- 参数：`--query-text`/`--client`/`--dpo`/`--public-bodys`/`--period`/`--return-date-from`/`--return-date-to`（DD-MM-YYYY）/`--page`（currentPage）/`--limit`（1-1000）。
- 返回（2026-11-09 实回）：`reason="SIPO lobbying register: 6,102 returns — filtered: queryText — page 1 × 5 (5 rows); each row carries the three-party shape (Lobbyist CRN × Clients Cro × Dpos) — the register's own join keys, verbatim"`；`result={total:6102, page:1, page_size:5, count:5, rows:[{Id, Period, PeriodName, SubjectMatterText, …, NilReturn, Lobbyist:{…CompanyRegistrationNumber…}, Clients:[…Cro…], Dpos:[…]}]}`；`query.upstream` 全 13 参实发（`queryText:"energy", subjectMatters:"", …, lobbyistId:""`——空值显式）。
- 坑：**13 强制参数缺一即 404**（空值必须显式空串——面组装全套）；**日期 DD-MM-YYYY、ISO=HTTP 500**（本地墙拦在电前）；全册 Total=123,591（p02 活锚）；Lobbyist.CompanyRegistrationNumber=CRO 联结键（43.6% 登记人携带——其余诚实缺席）；Period 是上游 dict 形（verbatim 保留）。

#### `ee_erjk_quarterly_reports` — ERJK 季度报告收款矩阵面（0.3.50 生而平铺；**SDK 首个 EE 辖域**）
- 命令：`agentdata legal ee_erjk_quarterly_reports --party-id 162 --limit 5`
- 参数：`--party-id`（政党册整数 id：162=Eesti Iseseisvuspartei、163=Keskerakond；缺省 all）/`--period`（单年如 2025；缺省 show_all=2013→ 全史）/`--limit`（本地切片）。
- 返回（2026-11-09 实回）：`reason="ERJK party-finance matrix: 9 aggregate rows for party 162, full history — e.g. Eesti Iseseisvuspartei 2013 Rahaline annetus €1,400, Eesti Iseseisvuspartei 2014 Rahaline annetus €14,585, Eesti Iseseisvuspartei 2017 Rahaline annetus €30; …"`；`result={party_id:"162", period:"show_all", total:9, rows:[{party_name:"Eesti Iseseisvuspartei", period:"2013", category_name:"Rahaline annetus", amount:1400.0, …}]}`；`query.upstream={party_id:"162", category_id:"all", period:"show_all"}`。
- 坑：**amount 列是十进制串**（"1400.00"→1400.0；空格=诚实 null——真机面 reason 已护 None 格式）；全矩阵一发 455 行（p13 活锚——party×period×category 聚合，政党捐款法定仅自然人）；/et/ 前缀墙（裸 /api=301）。

#### `ee_erjk_election_reports` — ERJK 选举/候选人收款报告面（0.3.50 生而平铺；公司硬键层）
- 命令：`agentdata legal ee_erjk_election_reports --report-id 494641 --limit 10`
- 参数：`--report-id`（精确槽位直取——L4 形）或 `--event-id`+`--organisation-id`（发现对——解析组织槽位取主报告 Põhiaruanne，全部槽位随行 available_reports）/`--limit`。
- 返回（2026-11-09 实回）：`reason="ERJK election report 494641: 236 receipt entries, 0 carrying a payer reg_code (the RIK company edge)"`；`result={report_id:"494641", report_title:null, total:236, rows:[{person:"AADU JÕGIAAS", birthdate:"…", payment_date:…, receipt_group:"Isiklikud vahendid", payer:null, reg_code:null, amount:78}, …]}`；`query.upstream={report_id:"494641", report_type:"receipts"}`。
- 坑：**人键 "NAME DD.MM.YYYY" 拆 person+birthdate（键形保留不重打）**；**reg_code=RIK 登记册码（法人 payer 时）——但上游在自然人行复用此字段装 payer 生日（活体 23.06.1986，verbatim 照录绝不重打）**；`""`→null 诚实空；发现形实测（org 163 三槽：494641 Põhiaruanne+510970/500446 Täiendaruanne）；报告本体 TTL 7d（发布冻结）。

#### `ua_nazk_parties` — NAZK 政党正册面（0.3.50 生而平铺；**SDK 首个 UA 辖域**）
- 命令：`agentdata legal ua_nazk_parties --limit 5`
- 参数：`--page`/`--limit`（pageSize——**服务端钳位：ask 5 回 20**）。
- 返回（2026-11-09 实回）：`reason="NAZK party register: 321 parties — page 1 (asked 5, got 20 — the upstream clamps pageSize to its own preference); rows carry code (registration number), head_info and the party uuid that keys ua_nazk_party_reports"`；`result={total:321, page:1, page_size:5, count:20, rows:[{id:"d0f1e224-e3de-45a2-8d12-43e4e9faee92", is_active:true, code:"40392899", name:"ПОЛІТИЧНА ПАРТІЯ «ОБ'ЄДНАНА КРАЇНА»", head_info:{head_last_name:"Хомідов", …}, register_address:"…", …}]}`；`query.upstream={page:1, pageSize:5, draw:1}`。
- 坑：**全 POST**（GET=404；datatables {page,pageSize,draw} 体——draw 任一 int 即可）；**pageSize 服务端钳位**（ask 5→20 实回——page_size 回声所问、count 回声所得，绝不冒充）；count=321 是册总数非页大小； politdata 主机（data.nazk.gov.ua 申报库另主机——egress 阻断，另册盯守）。

#### `ua_nazk_party_reports` — NAZK 政党报告清单面（0.3.50 生而平铺）
- 命令：`agentdata legal ua_nazk_party_reports --party-id d0f1e224-e3de-45a2-8d12-43e4e9faee92 --limit 5`
- 参数：`--party-id`（政党 uuid——取自 ua_nazk_parties 行 id）/`--page`/`--limit`。
- 返回（2026-11-09 实回）：`reason="NAZK party reports for d0f1e224…: 16 reports — page 1 (asked 5, got 16); each row embeds public_summary (aggregated receipts/expenses — the zero-call money view) and the report uuid for the payment-detail faces"`；`result={party_id:"d0f1e224-…", total:16, page:1, page_size:5, count:16, rows:[{id:"9222d1f0-…", report_type:"main", year:2021, quarter:2, is_party_office:false, signed_date:"2021-08-03 15:43:55", public_summary:{v:2, receipts:{monetary_contributions:{sum:…, row_count:…}}, expenses:{…}}, …}]}`；`query.upstream={party_id:"d0f1e224-…", page:1, pageSize:5, draw:1}`。
- 坑：**public_summary 零额外交call**（上游自聚合收支——sums+row_counts 随行）；报告 uuid 键后续九资产面/八支付型面（monetary_contributions 携 payer_name/payer_type；payer_code 上游掩码「конфіденційна інформація」）；is_party_office=true 地方党部报告同清单；全 POST+钳位同政党面。
## 23. 0.3.110 新面真机用例（批 E44，2026-12-15 法规条令四面上三门；册 774 在队三枚+de_gesetze_laws 索引面；探针 tmp/probe-legal-03110/）

队列对账：册子队列对 SDK 实有面 diff 出 27 面在队未落码（economy 9 / research 10 / legal 3 / security 1 / transportation 4）；
本批取 legal 三门（册 774 破门）。robots 三主机先读后调、按体判读：www.legislation.gov.uk 星号组仅三条禁
（*/data.pdf、*/data.docx、/defralex）——data.xml 不在其列；同一文件带 `Crawl-delay: 5`（→0.2 rps）；
data.riksdagen.se robots.txt 404 HTML 壳=无规则；
www.gesetze-im-internet.de `User-agent: *` / `Disallow:` 空=全放行。

首稿自纠（推送前改正）：首稿按「想当然的元素名」写解析、夹具也是同样想当然的形状——议会法只答 35 行骨架、
法定文书答 0 行、德文摘录粘成元数据团、目录少计 511 部、robots 漏读 Crawl-delay 行。数字审计
（tmp/probe-legal-03110/reverify_numbers.py）与 probe5–9 对着存档的真实响应体逐数重测后重写三个模块。
**落笔前实测律**：解析器对着存档响应体写、夹具照真实结构造、数字取探针输出原值——并且必须经 SDK 做活体检查
（裸 URL 探针看不见 SDK 传输层默认 Accept 引出的 406 / JSON 形）。

律（随模块 docstring 与 test_flat_03110 钉，69 钉）：

- **DATA-FORMAT DOOR 律**（gb_legislation_data）：legislation.gov.uk 一部法=一个 data.xml，在 ELI 路径
  /{uri}/data.xml——ukpga/2010/25=788,466B 整部 Act、uksi/2020/1=175,504B 法定文书、最大法 15MB 未压缩
  （ukpga/2006/46，36.8s）；uri 不带后缀；子 URI（/section/2、/part/1、/schedule/2、/body）同形回该片段。
- **P1-IS-THE-PROVISION 律**（gb）：条文单元是 `<P1>`——Count(P1)==NumberOfProvisions 在 33 份、17 类文书上
  无一例外（28 份带条文、5 份为空；221/28/143/16/3…2,123）；元素名 Section/Article/Regulation 在这个视图里
  不承载条文（ukpga/1974/37 的 55 个 `<Section>` 在效果表里），Part/Chapter/Schedule 是容器不是条文。
- **ID-VOCABULARY 律**（gb）：kind=id 的末一个词表词——section-1（议会法）、article-1（法定文书形，上游一律
  叫 article）、regulation-3、schedule-2-paragraph-28→Paragraph；无词表 id 或无 id=BlockAmendment 下插入
  他法的文本→InsertedText（无 DocumentURI）。
- **HEADING-IS-THE-GROUP 律**（gb）：P1 自身无 Title；标题=仅含一条 P1 的最内层 `<P1group>` 的 Title；
  多条 P1 共享的组标题降为 context（kind Group）；ScheduleBody / cross-heading 直属的条文无标题。
- **TWO-NOT-FOUND 律**（gb）：不存在的 id 答 404 Page Not Found、超出上游合法范围的 id 答 400 Invalid Request
  （HTML）——同答 upstream_not_found（状态码随错误带回）。
- **SHELL 律**（gb）：NumberOfProvisions=0 且只有 `<Metadata>`=只以 PDF 发布的文书（ssi/2023/1、wsi/2023/1）——
  卡完整、text_available=false、rows 空、alternatives 列 PDF（robots 禁抓的标出）且不取。
- **FRAGMENT 律**（gb）：/contents、/introduction 无编号条文（total=0、注记说明）；NumberOfProvisions=0 但有正文的
  无编号旧法（aosp/1693/23）答 unnumbered 注记；EU 类文书的条文在 EURetained/EUBody 下。
- **ROBOTS-EXCEPT-XML 律**（gb）：robots 三禁全是 PDF/DOCX 形（*/data.pdf、*/data.docx）与 /defralex——官方数据
  格式 data.xml 是核准机器巷。
- **CRAWL-DELAY 律**（gb）：同一份 robots 的 `*` 组带 `Crawl-delay: 5`→provider 钉 0.2 rps/burst 1（open_payments
  先例）。**首读只看了 Disallow 行、钉成 0.5 rps——数字审计重读全文才改正；robots 判读必须通读全文。**
- **ACCEPT 律**（gb，E42 同款再现）：SDK 传输层默认 `Accept: application/json` 在 uksi/2020/1/data.xml 上答
  406 Not Acceptable（ukpga/2010/25 容忍——上游自身不一致）→op 自带 `Accept: */*`（扩展 8b，Europe PMC 先例）。
  **经 SDK 的活体检查才发现，裸 URL 探针看不见。**
- **XML-ZIP 律**（de_gesetze_law）：gesetze-im-internet.de 一部法=一个 {abbr}/xml.zip，内含单个 BJNR*.xml，
  DII 形 `<dokumente><norm>`（StGB 143,364B zip→630 norms）；rows=norms 按文序，--full 加全文。
- **CASE 律**（de_gesetze_law）：`/stgb/xml.zip` 200 而 `/stgb/XML.zip` 404（实测两轮）——路径大小写敏感，
  abbr 小写本地墙（形墙 [a-z0-9_-]，连字符放行）。
- **NORM-COUNT 律**（de_gesetze_law）：StGB 630 norms=563 带 enbez 标签（562 带 §：553 条文+9 条「(XXXX) §§…」
  已废止占位）+1 Inhaltsübersicht·66 条 Gliederung 标题·1 条法律级。首稿写「563 带 § 标签」——探针打印的是
  `total with enbez: 563`，带 § 的实为 562。
- **TEXT-IS-TEXTDATEN 律**（de_gesetze_law）：norm 正文只取 `<textdaten><text>`；首稿读整棵 norm，元数据粘进正文
  （「StGB§ 44Fahrverbot…」）、结构性标题读成数字串（「StGB010030010450Nebenfolgen」）、fussnoten 混入。
  行={kind, enbez, titelzeile, titel, excerpt}，kind=section/repealed/contents/heading/law/preamble/other；
  标题 norm 的 titelzeile=gliederungsbez、titel=gliederungstitel。
- **TITLE-IS-THE-LAW'S 律**（de_gesetze_law）：法律标题=法律级 norm 的 langue/kurz（§ 级 titel 是条标题，不得
  抬成法名）；example=全法首条 §（切片再小也能给出示例）。
- **LETTER-IS-THE-PATH 律**（de_gesetze_laws）：26 页 Teilliste_A..Z 全存在、共 6,002 部法律（B 925 / S 571 /
  M 541 / A 400 …），一呼=一字母页；letter 闭集 A-Z 本地墙。
- **TITLE-IS-THE-PAGE 律**（de_gesetze_laws）：每条带三名——URL 缩写 abbr、官方缩写 kurz（链接文本）、完整标题
  titel（`<abbr title>`）；6,002 条全带三名，kurz 与 slug 不同者过半；行保留页面原序；--q 对三名做大小写
  不敏感本地子串。
- **HYPHEN 律**（de_gesetze_laws）：6,002 个缩写里 511 个带连字符（zo-_rzte、ata-ota-g、aug_1abs2bek_02-1989）——
  `[a-z0-9_]+` 正则静默丢弃，首稿只数到 5,491 部、A 页 388 条（实为 400）。
- **LATIN-1 律**（de_gesetze_laws）：页面 iso-8859-1、响应头 text/html 无 charset（A 页 2,072 个非 ASCII 字节）——
  op 走 bytes 通道由模块解码；utf-8-replace 的 text 通道会把标题里的变音全变 U+FFFD。
- **TWO-LANE 律**（se_riksdagen_sfs）：/dokumentlista/ 列表巷（服务端 20 行/页，581 页 11,611 条）+
  /dokumentstatus/{dok_id} 卡巷（每子元素逐字，含全文 text 与 html）。
- **TWO-SHAPE 律**（se，ACCEPT 律）：卡巷按 Accept 协商——application/json（SDK 默认，op 显式声明）回 JSON
  （6,821B），否则回 XML（6,607B）；两种形态读入同一张卡。经 SDK 活体检查才发现，裸 URL 探针只见 XML。
- **SOK-SERVER-SIDE 律**（se）：`sok=` 是上游自家全文检索、骑线上（skatte 1,463 命中/74 页）；`titel=` 是 500
  Serverfel 墙（HTML 错误页）——永不上送；`--page` 是上游 1-based 翻页；`--q`/`--limit`/`--offset` 本地。
- **ABSENT-FIELD 律**（se）：缺字段以 JSON null 或空串到达（实测一页 1,200 值中 565 个空串、100 个 null）→
  行内统一归 null；原始体没有字符串化的 "None"（一次 `str()` 打印造成的误判，核对原始体后撤回）。
- **LOCAL-FILTER 契约**（se / de_gesetze_laws）：total=上游命中数、scanned_rows=本页行数、total_matched=--q
  本地过滤后行数——本地计数不冒充上游计数。
- **EGRESS-WINDOW 注记**（se）：data.riksdagen.se 对部分出口间歇重置连接（RemoteDisconnected 窗口数分钟内
  开关，2026-12-15 实测四轮）——transport 重试带覆盖 RemoteDisconnected（⊂OSError）、顽固窗答
  upstream_unavailable；直连不通、代理巷通。

许可：gb=free-with-attribution（/help/copyright 逐字「All content is available under the Open Government
Licence v3.0 except where otherwise stated」）；se=free-with-attribution（Riksdagen 开放数据页逐字「Öppna data
får användas fritt utan avgifter eller licenser. Ange dock alltid Sveriges riksdag som källa.」）；
de_gesetze_law=public-domain（德国联邦法律=§5 UrhG 官方作品，不受著作权保护；站点 Impressum/Hinweise 无许可声明
——教义为据、注记写明站点未声明）；de_gesetze_laws 不挂键（纯目录）。counts.license 56→59。

顺带排雷：root cli 的 assert 账本 f-string 里有 E23 时代留下的字面量 `{CS|DA|IR}{yyyymmdd}E{seq}`——assert 一直
通过所以从未触发消息插值；E44 首次让 assert 失败（453≠457）时 Python 求值 f-string，`{CS…}` 被当插值 →
NameError。已转义为 `{{CS|DA|IR}}{{yyyymmdd}}E{{seq}}`（渲染消息不变）。
数字审计又扫出前批留下的六处——`{board}`×2、`{code}`、`{month,day}`、`{noticeId}` 与嵌套的
`{meta,data:{prices}}`（扁平正则看不见）——一并转义：整条账本 f-string 现在只剩 `{len(_FLAT_DISPATCH)}`
一个表达式（AST 取节点求值验证，tmp/ledger_escape_fix.py）。

#### `de_gesetze_law`
- 命令：`agentdata legal de_gesetze_law --abbr stgb --limit 5`
- 实测：StGB（Strafgesetzbuch，ausfertigung 1871-05-15，fundstelle RGBl 1871, 127）630 norms=553 section·
  66 heading·9 repealed·1 contents·1 law；§ 1「Keine Strafe ohne Gesetz」正文「Eine Tat kann nur bestraft
  werden, wenn die Strafbarkeit gesetzlich bestimmt war, bevor die Tat begangen wurde.」；`/stgb/XML.zip` 404；
  带连字符的缩写 `zo-_rzte`（ZO-Ärzte）75 norms 可取。

#### `de_gesetze_laws`
- 命令：`agentdata legal de_gesetze_laws --letter S --q stgb`
- 实测：26 页全存在、6,002 部法律（B 925 / S 571 / M 541 / A 400 / W 369 / E 334）；A 页 400 条全带 kurz+titel、
  12 条带连字符；`--letter A --q ärzte` 按标题命中 10 条（ÄApprO 2002「Approbationsordnung für Ärzte」）。

#### `gb_legislation_data`
- 命令：`agentdata legal gb_legislation_data --uri ukpga/2010/25 --limit 5`
- 实测：Constitutional Reform and Governance Act 2010，788,466B，221 条=131 Paragraph·52 Section·38 InsertedText，
  extent E+W+S+N.I.；Section 1「Application of Chapter」(1) Subject to subsections (2) and (3), this Chapter
  applies…；uksi/2020/1=The Police Appeals Tribunals Rules 2020（175,504B，28 Article，Article 1「Citation and
  commencement」）；ssi/2023/1=PDF 壳（0 条、1 个 PDF 备选、note 说明）；ukpga/2010/25/section/2 --full 回 1 条
  多行正文；ukpga/1235/1→400→not-found、ukpga/2010/99→404→not-found。

#### `se_riksdagen_sfs`
- 命令：`agentdata legal se_riksdagen_sfs --sok skatte --limit 5`
- 实测：sok=skatte→1,463 命中/74 页；默认列表 11,611 条/581 页（sfs-2026-2158「Lag (2026:2158) om skatteavtal
  mellan Sverige och Nederländerna」2026-12-03）；--id sfs-2026-2158 回 20 子元素的卡（JSON 形，含全文 text
  与 html；空串字段为 null）。

命令面（四巷速查）：

```bash
agentdata legal de_gesetze_law --abbr stgb --limit 5
agentdata legal de_gesetze_laws --letter S --q stgb
agentdata legal gb_legislation_data --uri ukpga/2010/25 --limit 5
agentdata legal se_riksdagen_sfs --sok skatte --limit 5
```

## 24. 0.3.113 新面真机用例（批 E47，2026-12-16；册 801 在队两枚——国会听证会逐字稿面=会议发言语料轴的 SDK 面出口；探针 tmp/probe-govinfo-03113/）

> 辖域 US（已持有）；legal 93→95；provider 270→271；面 470→472。
> **首并即不可用的记录（缺陷版未发布）**：这对面经 !513 并入 main（未发布的 0.3.112 线）时经 SDK 调用必报 `upstream_unavailable`——三端点回 XML/HTML，op 未声明 `accept: "text"`（**XML-SURFACE 律**），报错还指向「疑似 AWS WAF」。探针通道自己解码响应体、离线钉把 call_provider 整个 mock 掉，两层都绕过了做判断的那一层；补发时离线钉的桩位下移到 socket，上面的传输层真跑（`test_flat_03113.py::TransportPins` 把不可用态原样复现了一遍）。
> **活体门从「16/16 全绿」底下翻出的四处**：标题带着 `<title>` 标签（正则 `<title[^>]*>` 把 `<titleInfo>` 也匹配了）——改用 XML 解析器；证人字段只截到两行标题（TOC 刮取的前瞻在下一行就停了）——证人改取 MODS 自带字段；年份下界与包数区间照抄册 801 未实测——1994 年就有 80 包；把「称谓+姓」出现次数（233）当成了发言轮次——行首规则是 154。检查太松（只断言「标题非空」）是它们当初溜过去的原因。

#### `us_govinfo_hearings_index`
- 命令：`agentdata legal us_govinfo_hearings_index --year 2024`
- 实测：933 包（House 584 / Senate 322 / Joint 27，第 118 届）；2026 年 318 包；2010 年 1,359；1995 年 253。**稀疏年份律**——1994 年 80 包（第 103 届，包号三位届号形 `CHRG-103hhrg83073`）、1993 年 108、1991 年 5，而 1992 / 1990 / 2027 是真 404→`upstream_not_found`。面上不设起止年硬墙（册 801 从 1995 起扫、把扫描起点当成了集合起点）。
- 包号三形：`CHRG-<届>hhrg<序>` / `shrg` / `jhrg`；面上归一到发布形态（`CHRG` 大写、其余小写），该归一在存档五份 sitemap 共 2,943 个包号上恒等；上游对包号大小写不敏感（实测一个包号、两种拼写同答——一个包号不是可依赖的规则）。

#### `us_govinfo_hearing`
- 命令：`agentdata legal us_govinfo_hearing --id CHRG-118hhrg54582`
- 实测（CHRG-118hhrg54582；2024-01-18；众院监督与问责委员会经济增长、能源政策与监管事务小组委员会）：标题 THE NEXT GENERATION: EMPOWERING AMERICAN NUCLEAR ENERGY；第 118 届 / House / 第 2 会期；`heldDate` 2024-01-18、`dateIssued` 2024-01-18；Serial No. 118-86；jacket 54-582；所议法案 HR 1042；三处 URL（详情 / HTML / PDF）。`--full` 加逐字稿全文与委员会名册。
- **MODS 证人律**：MODS 自带 `<extension><witness>`——3 条整串「姓名, 职务, 单位」（Dr. Kathryn Huff / Dan Dorman / Dr. David Ortiz），同一批人再以顶层 `<name>`（roleTerm=witness）出现；**没有单独的单位字段**，筛企业证人只能对这串做文本匹配。
- **名册非出席律**：`congMember` 的 45 人是委员会名册；当日发言者里 Williams 与 Norton 不在任何名单上（前言：「Also present: Representatives LaTurner and Williams of New York」）→角色如实为空，不猜。
- **行首轮次律**：逐字稿是无标记的 `<pre>` 纯文本；发言轮次=缩进≥4 空格的行首「称谓. 姓.」+空格——154 轮 / 12 人（Fallon 42、Huff 24、Dorman 16、Williams 13、Bush 12、Ortiz 10、Donalds 10、Fry 9、Stansbury 8、LaTurner 6、Brown 3、Norton 1）；带句点的「称谓+姓」出现次数是 168，不是轮次。只在一份逐字稿上量过。
- **软 404 律**：未知包号 `/metadata/pkg/<id>/mods.xml` 回 200+Drupal HTML 页→按体内有无 `<mods` 判 `upstream_not_found`，且不再取逐字稿。
- **顶层 extension 律**：听证自身字段在 `<mods>` 的直接子 `<extension>`；`relatedItem` 另带一个 `<congress>`（别包的）——全文搜第一个会读错包。
- 文件形 `<html><title>…</title><body><pre>…`——**无 `<head>`**；`<title>` 连内容剔除后逐字稿 100,735 字符（保留空行）。
- 许可：**未坐实**——MODS 只带 `accessCondition type="GPO scope determination"`=fdlp，未读发布方条款页；登记行不挂许可键，面不主张任何复用权利（首稿把「公有领域」写成了律，已撤）。

## 25. 0.3.117 E51 新面真机用例（批 E51，2026-12-21；ASIC 文书索引一面；册791 在队枚落码；探针 tmp/probe-ukau-03117/）

### `au_asic_documents` — 澳大利亚 ASIC 文书索引（download.asic.gov.au 静态索引；0.3.117 生而平铺）
- 命令：`agentdata legal au_asic_documents --number 26-299MR`
- 参数：`--q`（本地子串：标题+描述+文号）·`--type`（十值闭集：media release/news item/report/consultation paper/regulatory guide/information sheet/instrument/form/speech/article）·`--function`（regulation/enforcement）·`--published-from`/`--published-to`（日历日窗；无日期行落窗外）·`--number`（文号前缀）·`--include-unlicensed`（选入 speech/article 两类未点名类）·`--limit`（1-500）·`--offset`
- 返回：`result={total,count,offset,limit,rows[{id,key,name,document_number,type,licence,functions[],subjects[],audience[],published_date,date_flag,date_modified,created,updated,url,description,robots_nofollow_noindex}],index{items,by_type,by_licence},params}`
- 律：**STATIC-INDEX 律**（站内搜索是 JS 壳；数据是 6,991,360 B 的静态 JSON 数组，9,925 项，一发全取、过滤全本地）·**TEN-TYPE 律**·**LICENCE-CLASS 律**（ASIC 版权页点名十类可 CC BY 4.0 逐字复用，署名句 '© Australian Securities & Investments Commission: Reproduced with permission.'，其余须事先许可——speech/article 未点名=805 行 permission-required 缺省不出；四类新闻室内容皆在 /about-asic/news-centre/ 下，逐行 URL 前缀实测）·**MIN-DATE 律**（785 条立法文书行 0001-01-01 占位、共用一个 id、无文号、779 个 (id,url) 对→日期 null、排末）·**FUTURE-DATE 律**（5 份咨询文件的 publishedDate 是截止日）·**DIRTY-FUNCTION 律**（'enforcement '、'regulation~'、'regulation, enforcement' 归一）·**THIN-DESCRIPTION 律**（9,925 行里 7,247 行无描述）
- 计数（2026-12-18 存档实测）：media release 5,706/report 848/instrument 785/speech 647/news item 559/consultation paper 469/form 277/regulatory guide 276/information sheet 200/article 158；读者在真文件上出 9,919 行（cc-by-4.0 9,114 / permission-required 805）
- 许可：CC BY 4.0（点名类，版权页 verbatim 存档 asic_copyright.html）；robots：asic.gov.au `User-agent: *`+Sitemap 全放行，download.asic.gov.au 404=无规则
