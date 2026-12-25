# healthcare 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`；消费方盘点=自引用闭环无外部用户、0.1.6 行为 / 0.2.1 命名两次分叉）。本文 Node `service/` 双栈表述自此为历史记录；选型/机制/限流/缓存真源仍有效，由 Python 实现承接。

> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/healthcare/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。

> 状态：草案 v3（2026-10-16 立项；同日二轮补多法域扫描 §5、三轮端点实测——GUDID v2/DPD/GHO/e-Stat 连通坐实，NHS ODS STU3 退役翻案；待用户审定）
> 立项裁定（2026-10-16）：调研 healthcare 值得集成的第三方 API——要么集成 SDK（不需要 key），要么我们弄一个 key 的池子来查；集成第三方 API 的文档**每个 domain 都不一样，每个 domain 都需要**。
> 文档类：`docs/domains/<domain>-thirdparty-api-design.md`（域文档第 4 类：主档 / 对外版 api / 主题设计稿，本文属主题设计稿，见 §9）。

## 1. 定位与边界

**管什么**：数据服务层（healthcare-api.md 的 P1 CLI → P2 HTTP → MCP 三工具）背后的第三方**实时查询与归一层**——对外工具回答不了的增量问题，现场打第三方 API，配上我们的 join 逻辑。

**不管什么**：
- 批量收割。US 侧 10 源已入仓（`harvest/us/`：clinicaltrials / cms / drugspend / fda-inspections / nih-reporter / nppes / openfda / openpayments / orangebook / purplebook），走 harvest 批通道，见 healthcare.md §4。
- CN 侧第三方 API：**诚实结论 = 不存在 keyless 的**。全量盾/CAPTCHA（这正是我们爬的原因）；商业聚合（药智/Insight 类）是付费档问题，留 M4 评估，不在本版范围。

**BYOK 本地 SDK 否决案（2026-10-16，存档防翻案）**：提议「把 PubMed 等包成本地 SDK 让用户装、限流各归各」被用户驳回——「如果我们让用户自己申请 pubmed 的 key，我们封装就没有意义了」。算术支撑驳回：10 req/s = 86.4 万/天；典型富集 5k 企业 × 5 查询 = 2.5 万 = 3%；PMID/RxCUI 不可变、缓存全吃重复；语料级需求走 FTP baseline（T1 老路）。BYOK 仅三条件**全满足**才重启：① key 中心侧拿不到或贵 ② 用户侧用量真大 ③ 增值在契约归一化；若满足，形态 = 用户 key 打到我们端点、我们跑难逻辑（配额归用户、逻辑归我们），**不是本地 SDK**。

## 2. 接入模式（四型）

| 模式 | 形态 | 当前归属 |
|---|---|---|
| M1 keyless 直查（SDK 式） | 无凭证，礼貌并发 + 缓存 | RxNav、Europe PMC、DailyMed、GUDID v2（2026-10-16 实测 200）、加拿大 DPD（同）、WHO GHO（同）（+已入仓的 NPI/CT.gov/RePORTER） |
| M2 中心单 key + 缓存 | 一枚免费 key，配额天花板已超需求 | openFDA、e-Stat、data.go.kr/HIRA；GUDID 可选注册 key 提额（基础查询已实测免鉴权） —— **healthcare 现阶段主形态** |
| M3 key 池 | 多 key 轮换 + 预算账本 | **当前无一家需要且无一家 ToS 过审**（spec 见 §7，备用件） |
| M4 协商扩容 / 付费档 | 邮件提额、商业许可、商业数据采购 | openFDA 协商档、Semantic Scholar 商用许可、CN 商业聚合（远期） |

## 3. 选型判据（五问，每卡照此填）

① **join 价值**：与我们语料哪个字段拼得上（拼不上 = 不做）；② **key 负担**：要不要凭证、要不要审批；③ **限流算术**：预测需求 / 配额天花板（<50% 才算从容）；④ **许可**：商用是否被默认条款排除；⑤ **缓存性**：主键是否不可变、有无版本化全量可本地化。

## 4. 新候选卡片

### 4.1 RxNorm / RxNav（NLM）——P0 药名归一粘合剂
- **用途**：任意写法药名 → RxCUI 规范 ID。这是 CN 集采/医保/批件药品名与 US Orange Book 互拼的**公共键**——两盘药名数据没有它就各说各话。
- **端点**：`rxnav.nlm.nih.gov/REST/*`（findRxcuiByDrugName 模糊名、`/rxcui.json?ids=` 批量、属性/交互接口全开放）。
- **key**：无。**限流**：无官方硬配额，fair-use 治理；社区实测顶 ~10-20 rps，安全档 1-5 rps。**已核**（2026-10-16）。
- **缓存**：月更发布 → 全量文件可下载本地化，名称→RxCUI 映射落缓存表，热查询命中率趋近全量。
- **join**：`cn/nhsa`+`cn/smpaa`+`cn/ccgp` 药品名 ↔ `us/orangebook` active ingredient → 统一 RxCUI。
- **ATC 属性面（Wave 1 落地，2026-10-16）**：`/rxcui/{id}/property.json?propName=ATC` → `propConceptGroup.propConcept[].propValue`（**单数 property**——复数 `properties.json` 是另一 op，勿混）；暴露为 `resolve kind=atc`（§5.2「ATC 跨法域键」设计注意点的落地首件，RxCUI(US)+ATC(global) 双键成型）；TTL 永久（ATC 分级不可变）；空 ATC 概念诚实回「无 ATC（该概念未标 ATC 级）」。
- **负结果（interaction API 已下线）**：`/REST/interaction/list.json` 与 `/interaction.json` 全 404（多组 RxCUI、ONCHigh 源、warfarin+aspirin 全试，2026-10-16）——不接入、不留卡，两侧 docstring 存档。
- **值域审计定谳（批 D #14/#15，2026-10-22 实探 lipitor/zoloft/aspirin/atorvastatin/生僻名五路）**：① `properties.synonym` 常为**空串非 null**（Lipitor 153165 synonym:""）——映射须空串归 null（`?? null` 保不住空串，与批 C #11 EDGAR 同病）；② `tty` 是**概念级别键**：BN=商品名 / IN=成分名，已入 drug_name 卡（`suppress` 质量旗同入）；③ **ATC 只挂成分名级（IN）**——Lipitor 153165(BN) 查 ATC 回 `{}`（整个 propConceptGroup 缺席），atorvastatin 83367(IN) 得 C10AA05；商品名命中走 `resolve kind=atc` 空结果时 reason 提示「降到成分名级再查」，不裸空；④ 零命中= `idGroup:{}` 空对象非 404 → `upstream_not_found` 诚实路径（既有，复核在位）。
- **模式 M1**。

### 4.2 Europe PMC（EBI）——P0 文献证据层
- **用途**：3,300 万+ 文献（**含 PubMed 全量** + 专利 + 指南）REST 检索；annotations API 出文本挖掘标注（化学品/疾病/基因）= 药名×文献证据直连。
- **端点**：`www.ebi.ac.uk/europepmc/webservices/rest/search?query=&format=json&resultType=lite|core|idlist`。
- **key**：无。**限流**：未公布配额，EBI fair use。验证度：文档已核（2026-10-16）；API 端点连通性接入时首验（europepmc.org 文档页对爬虫 403 是站点策略，非 API 门）。
- **join**：企业名 affiliation 检索 → 证据四元（企业+理由+证据+出处）补文献线；annotations 化学品名经 RxNorm 归一后与我们的药名键拼。
- **值域审计定谳（批 D #16，2026-10-22 三源差分实探 AZ/Pfizer + core fullTextUrlList 自描述对账）**：① **`url` 旧只认 pmid → PMC-only 行（pmcid 有值、pmid null；AZ 有 187 行）与 PPR 预印本行（仅 id+doi）全 null，证据链出处断**——官方自描述 URL 形：pmcid 行=`europepmc.org/articles/{pmcid}`（MED/PMC 同形）、PPR=`article/PPR/{id}`、**PAT 专利无 EPMC 页**（fullTextUrlList 只给 SureChembl/EPO 外链）→ 诚实 null（P2-10 已修）；② `source` 多值枚举（MED/PMC/PPR/PAT/…），非 MED 行 `pmid` 可 null、PPR 行 `journalTitle` null——非缺失是结构性；③ PMC-only 新记录 `pubYear` 可 null 而 `firstPublicationDate` 有值（'2026-10-16'）→ 年份兜底（P3-21）；④ **pageSize 真限 1-1000**（1001 → `{"errCode":404,"errMsg":"Invalid page size provided"}`）——我方礼貌档 50，截断可见走 hitCount；⑤ 零命中=`hitCount:0`+`result:[]` → ok+空集（既有诚实路径复核在位）。
- **模式 M1**。含 PubMed 全量 ⇒ 文献检索主通道定它；MeSH 标引 core 记录自带（`meshHeadingList`，2026-10-16 实测，见验证记录），E-utilities 仅留备用（4.3）。
- **0.3.93 lite→core 裁定翻案**：面默认 resultType 由 lite 翻为 core（sdk 侧三层：engine
  search_raw/search_evidence、face、CLI 同步），row_from_upstream 补 `abstract` 键逐字照录
  abstractText（lite/idlist 行诚实 None）——起因=医药课程团队反馈「任何模式都不带摘要，主要终点
  数值查不到只能靠工作手册绕行」；0.3.86 裁定「healthcare 只要 AFF 证据行保 lite」废止（research
  孪生同日统一，一行一律经 row_from_upstream 单源）。react 文本挖掘层不受影响。

### 4.3 PubMed E-utilities（NLM）——备用通道（不接入）
- **结论：不接**。Europe PMC 已含 PubMed 全量，且**实测连 MeSH 标引都自带**（2026-10-16：core 记录带 `meshHeadingList`，MED 已标引记录即有；未标引新记录无——与 MEDLINE 索引节奏相符，PubMed 侧同样没有）——原设想「留做 MeSH 补充」的用途不成立。
- **限流（备案）**：3 rps 无 key / 10 rps 免费单 key；PMID 不可变，缓存全吃。
- **重启触发（三条任一才接）**：① 日零时滞需求——Europe PMC 同步有天级滞后，我们做证据富集不做新闻监测，现无此需求；② 需要 PubMed 原生 XML 做再发行——不做；③ Europe PMC 停服/降级——fallback，届时接 E-utilities 只是换 base URL 的量级。
- 本 API 是 BYOK 否决案当事 API，形态见 §1。

### 4.4 AccessGUDID（FDA/NLM）——P1 器械线
- **用途**：US 器械 UDI 主档（厂商/品牌/型号）↔ CN 器械注册证（nmpa-approval 器械子线 P1）做出海映射。
- **实测（2026-10-16）**：`/api/v1/*` 已废弃（404 `{"error":"Deprecated API version"}`）；现行 **v3** `accessgudid.nlm.nih.gov/api/v3/devices/lookup.json?di=<DI>` **免鉴权 200**。错误契约干净：缺参 400「DI, UDI, or Device Record Key missing」、无此 DI 404「No device found for DI …」——可放心做结构化错误处理。返回体 `{gudid:{device:{…}}, productCodes:[…]}`，productCodes 携带 deviceClass / regulationNumber / medicalSpecialty（监管分级直出）。
- **批 D #19 对账定谳（2026-10-22）**：①**迁 v2→v3**——v2 页面挂上游 2021-07 弃用告示（称 2022-12-31 后移除、至今未执行仍 200，属逾期空炮），v3 家族已上线（`/resources/developers/v3/device_lookup_api`）；同 DI（10198459305313）双版逐字段 diff **值全同、v3 仅增** gmdnTerms.gmdn 的 gmdnCode/implantable/gmdnCodeStatus 三键，404 形状/WAF 行为均同 → 双栈 URL+文案迁 v3（P2-12）。v3 另收 `udi=`/`record_key=` 参数（parse-udi 联动，未用记档）。②字段映射 0.1.7 修复再验证：MRISafetyStatus/deviceRecordStatus 与官方文档例体+双真记录实探三向吻合；顶层 `productCodes` 裸数组五字段（productCode/deviceName/deviceClass/regulationNumber/medicalSpecialty）与文档例体一致——注意 `gudid.device.productCodes.fdaProductCode` 是另一处弱形状（仅 code+name），勿混读。③值域：MRISafetyStatus 为句式域（文档例体「MR Conditional」，实探两记录均「Labeling does not contain MRI Safety Information」）；deviceRecordStatus 实探恒 Published（lookup 面只回公开记录）；deviceClass 字符串「1」/「2」；publicVersionStatus New/Update（未入卡）。④趣闻：DI `00000000000000` 是 Leica Biosystems 真实在册记录，勿当 404 测试桩。
- **DI 来源联动**：openFDA `device/udi.json`（已在 §6 M2 家族）的 `identifiers[type=Primary].id` 即 DI——两家本就是同一盘数据的查询面 vs 批量面，接入时直接拿 openFDA 喂 DI、GUDID 出单条新鲜度，互为校验。
- **模式 M1**（基础查询 keyless 实测通过；另有免费注册 key 提额通道，文档口径，接入时按需升 M2）。

### 4.5 Semantic Scholar（AI2）——watch（许可阻塞，不接入）
- **价值**：引用图谱、influentialCitationCount、TLDR = 文献影响力信号。
- **限流**：免费 key 1 rps 专享（无 key = 全球共享池，高峰被无关流量挤）；更高需项目评审。**已核**（2026-10-16）。
- **许可**：默认条款**仅限内部非商用研究/教育，商用须联系 AI2 谈扩展许可** → 商业产品直接阻塞。
- **处置**：watch；真需要影响力信号时先谈许可再接入，不先斩后奏。

### 4.6 DailyMed（NLM）——P2 说明书全文层（Wave 1 已落地）
- **用途**：SPL 结构化说明书全文，setid ↔ NDC 可拼 openfda/orangebook。
- **key**：无，NLM fair use。**模式 M1**。优先级 P2（证据原文层，靠后）——**Wave 1（2026-10-16）提前落地**：op `spls` = `/services/v2/spls.json?drug_name=&pagesize=` → `data[]{setid,title,spl_version,published_date}`，暴露为 `label` 动词；行 URL 落 `drugInfo.cfm?setid=` 人读面；SPL XML 全文不解析（agent 顺 URL 自取）；TTL 7 天（列表含版本/发布日期可变——卡内原判「setid 永久」留作单记录面预案，搜索面取一周担保）。
- **值域审计定谳（批 D #17，2026-10-22 实探）**：① **metadata.total_elements=全量计数**（atorvastatin 406）旧面全丢——reason「命中 N 份」拿页内行数冒充总数（P1-3 同形措辞病）→ `total` 浮出 + reason「命中 T 份，返回前 N 份」（P2-11 已修）；② **pagesize 真限 100**（1000 → elements_per_page 仍 100 静默钳；我方礼貌档 50）；③ `published_date` 'MMM dd, yyyy'（'Oct 19, 2026'）非 ISO → 归一（批 C #10 MDY 同族，P3-22）；④ title 自带 `[labeler]` 括号段（上游即此形，原样透传）；⑤ 零命中=`total_elements:0`+`data:[]` → ok+空集；⑥ metadata 分页空值是**字符串 'null' 非 JSON null**（next_page/previous_page）——未消费，若将来接分页须防。

### 4.7 ClinicalTrials.gov v2（NIH）——Wave 1 临床试验查询面
- **用途**：企业主办/在招临床试验现场检索——出海尽调「这家药企在跑什么临床试验/在招几期」直答层；与 §6 已入仓 `us/clinicaltrials` 批量线**同源不同面**（批线吃全量快照，本面吃增量问题）。
- **端点**：`clinicaltrials.gov/api/v2/studies?query.term=…&pageSize=&countTotal=true`——结构化检索语法 `AREA[LeadSponsorName]("X")` / `AREA[OverallStatus](RECRUITING)` / 自由词，AND 连接；响应 `totalCount + studies[].protocolSection.{identificationModule,statusModule,sponsorCollaboratorsModule,designModule.phases}`；行 URL 落 `clinicaltrials.gov/study/{nct}`。
- **key**：无，官方配额宽松（自设礼貌档 2 rps）。**已实测（2026-10-16）**：AstraZeneca LeadSponsor+RECRUITING totalCount 247。
- **暴露**：`trials` 动词（company/query/status/limit，至少一项准则否则 usage exit 2；TTL 7 天——状态可变）。**模式 M1**。
- **值域审计定谳（批 D #18，2026-10-22 实探 AZ 3,494/OBS 960/状态小写 2,694）**：**无映射缺陷（全绿面）**。四定谳：① `countTotal=true` → `totalCount` 全量在位（截断可见既有）；② `AREA[OverallStatus]` **大小写不敏感**（`completed` 与 `COMPLETED` 同命中）；③ `designModule.phases` 键**非分期研究整个缺席**（observational 960 行/部分 interventional）→ phase null 诚实非缺失；④ pageSize 真限 1000（1001 仍 200 静默钳 + `nextPageToken` 游标可用未消费）；另 `startDateStruct.type` {ACTUAL, ESTIMATED} 与部分日期（'2012-11'）原样透传——记档不映射。

### 4.8 EUDAMED（EC）——Wave 2 EU 器械主档面（resolve kind=device_eu）
- **用途**：EU 市售器械 UDI-DI → EUDAMED 公共器械目录主档——**GUDID 的 EU 对位**（AccessGUDID 出口间歇被 TLS 指纹门控的背景下 EU 面独立成边）：行带 `manufacturerSrn`（`XX-MF-…`）+ `authorisedRepresentativeSrn`（`XX-AR-…`）双边、风险等级、上市状态——EU 警戒/登记拼表的厂商锚。
- **端点（2026-10-17 配方册探针出土 + 2026-10-20 复核，两点稳定）**：`ec.europa.eu/tools/eudamed/api/devices/udiDiData`——**SPA 同源 REST，端点表在 main bundle `api:{…}` 明文，非官方文档面**；Spring 分页 `{content[], totalElements}`；过滤 `primaryDi=`（精确，**未建索引**：冷 50.8s/热 11.2s 实测）与 `tradeName=`（LIKE 快面）；分页三参同设 `page&pageSize&size` + `iso2Code=en`（配方册口径）。`totalElements===0` = 结构化 not_found。**模式 M1**（keyless）。
- **暴露（2026-10-20 落地）**：`resolve kind=device_eu` value=DI（精确归一，忠实 2026-10-20 对辩终裁「唯一 live 候选」）；tradeName 快面属检索非归一**不进本 kind**（自有准入路）；op 超时 90s、retries 0（慢路径不烧重试）；TTL 7 天。真机：DI `00889024163300` → `CLS®, MIS`（Zimmer Switzerland Manufacturing `CH-MF-000008793`；欧代 Biomet `NL-AR-000000422`；class-iia，on-the-market）。
- **空页不作缓存权威（2026-10-20 实害修复）**：未建索引面偶发整页空返（200 + `totalElements:0`，服务端漏检）——首次实测即毒化 Python 侧 7 天 TTL 缓存账（同 DI Node 命中/Python 0 命中，根因追至 LOCALAPPDATA 缓存账本）。修法双栈落地：provider 判空即 `cacheDelete` 弃账（含缓存命中的旧空账）→ `noCache` 重取一次 → 仍空才判 `upstream_not_found`——空集是「不可信答案」非「权威答案」，真空集代价=下次重扫（对 typo DI 可接受），毒化代价=7 天假阴性（不可接受）。
- **批 D #20 对账定谳（2026-10-22）**：①**P1-2 已修（0.1.11 收编）**：`manufacturerStatus` 上游是 `{code:"refdata.actor-status.active"}` 对象（Corin GB-MF / Boston Scientific US-MF 两真行皆此形），双栈 `tail(…)` 裸读回 null——0.1.11 统一 tail 收两态（{code} 对象/裸串），`manufacturer.status` 现出 `active`；fixture 同步真机化（旧罐头把对象写成串致测试全绿盲区，tail 两态入离线双测）。②**活体例 DI 漂移（P3-23）**：册载例 DI `00889024163300`（Zimmer CLS® MIS）**已从目录下架**（primaryDi 两取皆空 + tradeName 面旁证目录活 + 他 DI 正常回行）——SDK 行为正确（结构化 not_found 诚实），实害在活体针与快起例：verify.py 两针 + 双 README 已换耐久 DI `00191506004682`（WATCHMAN FLX™，Boston Scientific `US-MF-000004702`，class-iii，on-the-market，欧代 `IE-AR-000003840`）。③值域：deviceStatusType 实见 `on-the-market`；riskClass 实见 class-i/iia/iii；manufacturerStatus 实见 `actor-status.active`。④**空页信封退行形**：空页 `size:0`+`pageable:"INSTANCE"`（Spring 退化序列化）vs 非空 `size:5`+真 pageable——判空走 totalElements/content 两键（现实现）对此免疫。⑤未映射记档：`reference`（目录参考号）/`latestVersion`/`ulid`/`versionState`/`applicableLegislation`/`multiComponent`/`mfOrPrSrn`。⑥时延复核：冷 53.5-54.6s / 热 ~11.5s / tradeName 面 6-15s——90s 超时声明成立；空页弃账机械（0.1.8）复核在位。
- **SPA 端点准入门（治理，本案立规）**：非官方文档面端点接入须**三达标**——①配方册探针出土（端点/参数/形状记档）；②隔日复核稳定（≥两点观测）；③单查询语义干净（错误结构化可归一）。**一票否决**：需要会话态/token/JS 挑战才可达（那是 harvest CDP 线的活，不进 SDK）。**退出机制**：任一观测点发现端点漂移（路径/参数语义/行形状变化）→ 先摘 kind（`resolve_kind_unknown` 闭集收窄）再评估，不裸奔挂坏数据。

### 4.9 openFDA Drug Shortages（FDA）——Wave 5 药品短缺面（related kind=drug_shortages）
- **用途**：厂商/药名/状态 → FDA 药品短缺记录行——**供应风险事件流**（管线 ctgov × 安全 FAERS/MAUDE(本地) × 供应 shortages 三面收口的那块空边）。行带 status（Current/Resolved/To Be Discontinued）/availability（逐 presentation）/shortage_reason/first_posted——供应尽调与厂商监控的现成键。
- **端点（2026-10-23 探针一手，tmp/probe-wave5/ds-*.json）**：`api.fda.gov/drug/shortages.json?search=&limit=&skip=&sort=update_date:desc`——官方 openFDA 家族，keyless（无 key 240/min，礼貌档 2 rps）。检索面三段可 AND 组合：厂商 `openfda.manufacturer_name.exact:"…"`（**归一层 exact 短语——裸 token 会散**）/ 药名 `generic_name:"…"`（短语检索，多词成分名整匹配）/ `status:`（实测枚举三值）。limit 上限 100；`sort=update_date:desc` 实测有效（10/15/2026 行回首位）。**模式 M1**（keyless）。
- **暴露（2026-10-23 落地，双栈同日）**：`related kind=drug_shortages`（manufacturer/drug/status 至少其一——裸查=全库枚举拒发；limit≤100、skip 翻页）。公司边**两列都留**：`company_name`（短缺单登记厂商，主列）+ `manufacturers`（openFDA 归一厂商 `openfda.manufacturer_name`，对照列——两列可不一致，归一层会把集团内多厂归一）；落库前以 `package_ndc`/`applications` 收窄。TTL 24h（meta.last_updated 实测日更级）。真机：Fresenius Kabi USA, LLC + Current → 146 条（全量 179，状态分布 83/1/16 抽百行样）。
- **零命中=404 惯例（openFDA 家族语义）**：`{"error":{"code":"NOT_FOUND","message":"No matches found!"}}` HTTP 404——**合法答案非错误**；op `notFound:[404]` → `upstream_not_found` → 本层转空集信封（notFound 不缓存，`_meta` 现场铸保 `from_cache:false` 语义——同 gleif 空集 idiom）。
- **与 2026-10-16 openFDA 暂缓裁定的关系（非翻案）**：该裁定（§6 对照表 openFDA 行、§8 Wave 1 行）只覆盖**已本地收割入库的 FAERS/MAUDE 面**（「查询优先吃本地语料」）；`drug/shortages.json` 本地未入库（harvest/us/openfda 核心集不含），属「增量问题触及再开」的正例——Wave 5 供应面问题触及即开，不动 FAERS/MAUDE 暂缓。

### 4.10 澳 TGA eBS 公共面（Domino .nsf）——Wave 6 ARTG 注册册 + MIS 执照册（related kind=artg_register / mis_manufacturers）
- **用途**：Sponsor/产品词 → **ARTG 澳洲药械注册册**（97,988 行：产品名×ARTG 号×PI/CMI×Type×**Sponsor**=澳洲上市责任主体，行带 OpenDocument 明细链）+ **MIS 澳制造商执照册**（444 张：Licence Number×Manufacturer ID 双键+地址/州/发照日）——澳洲监管资格面（与 4.9 供应面同轴的「市场在场」面）。
- **端点（2026-10-23 探针一手，tmp/probe-wave5/tga/）**：`www.ebs.tga.gov.au/ebs/ANZTPAR/PublicWeb.nsf`——Domino .nsf 站群 keyless。检索面 `luPortalRegisterPublic?SearchView=&Query=&Count=&Start=&charset=utf-8` 是 **HTML 表面**（SearchView 不认 outputformat=json）；**core `accept:'text'` 通道首例**（2xx HTML=预期载荷非 WAF 挑战，双栈 fetch/urllib 全量 text 回带 provider 自解析）。Query 语义：**引号短语=精确**（Sun Pharma ANZ Pty Ltd 实测 100/100 全中）、裸词=AND 全字段；字段级检索（`[Sponsor] CONTAINS …`）被退回搜索表单——不做，靠短语+行内 Sponsor 列自证。Count=100/页、Start=跳行数（skip 语义）。枚举/raw 批量线：同 view `?ReadViewEntries&outputformat=json&Count≤15000&Start=N`（count=100000 → 500 OOM 实测）。MIS 面 `luPortalManufacturers?ReadViewEntries&outputformat=json&count=500` 一发全量 JSON——**州列真名 SiteState**（门户 JS 配置 ColTitles 写 State 是假面，列名以 viewentry `@name` 为准）。**模式 M1**（keyless）。
- **暴露（2026-10-23 落地，双栈同日）**：`related kind=artg_register`（sponsor/query 至少其一——裸查=9.8 万行全册枚举拒发；limit≤100、skip 续页；has_more=满页启发式——Domino 不吐命中总数）+ `related kind=mis_manufacturers`（444 张一发全量+state 州筛，limit≤500）。公司边=Sponsor/Manufacturer **名称列**（无注册号 ID——跨源 join 须名称归一，同 shortages name-only 边）。TTL 24h。真机：Sun Pharma ANZ → 100+/页全中；QLD → Alphapharm MI-26112004-LI-000238-1（1991-10-21 发照）。
- **门控谱系（主机分家）**：ebs.tga.gov.au 全通（curl/undici/urllib 三栈）；www.tga.gov.au 本出口 TCP 通后 HTTP 挂死（连接后无响应）——门控按主机不按域，勿探主站。HTML 行解析坑：行首**排序图标 td**（`/icons/vwicnsr3.gif`）非数据列不剥则全列错位；实体 `&amp;` 还原。
### 4.11 openFDA 查询面扩展——Wave 10（2026-10-28 用户裁定：查询面补齐 openFDA 家族）

- **裁定语境**：2026-10-16 暂缓裁定只覆盖 FAERS/MAUDE 两事件面（先吃本地语料；events5y 语料 2026-10-28 因分片同名塌缩事故重拉中，批 2026-10-28-events5y）；2026-10-28 用户两连裁——**bulk 17 端点全补**（supp 批已收官 899.6MB/177 片全唯一）+ **查询面补齐**。label/udi 查询面不建（DailyMed `dailymed_label`/GUDID `gudid_device` 等价面已开，§63 互为校验语义）。
- **同族契约**：全部走 `api.fda.gov/<ep>.json?search=&limit=&skip=&sort=`——shortages（4.9）已立同款三段检索/零命中 HTTP 404=空集信封（`notFound:[404]`）/limit≤100 语义，provider 家族直接复用；M2 家走既有 FDA key（240/min+12 万/天），keyless 回落 40/min+1,000/天。零命中=404 惯例四面同款（4.9 已验）。
- **首批四面（公司键，Wave 10 首发，0.2.10 落地；生而平铺——只 search/limit/skip/sort 上游原名，零糖衣零弃用债）**：

#### `fda_drug_recalls` — 药品召回（drug/enforcement，18,010 行周更）

`recalling_firm.exact` 检索 + classification/status/三日期 + event_id 稳定键（连批量 events 语料线）——**drug 线没有独立 recall 端点，enforcement 即召回面**。TTL 24h。探针锚 tmp/probe-wave10/drug2.json（SV Labs 2 中）。

```
agentdata healthcare fda_drug_recalls --search 'recalling_firm.exact:"SV Labs Toronto Corporation"'
```

#### `fda_device_recalls` — 器械召回（device/recall RES 系统，59,618 行）

`recalling_firm`（短语，.exact 未验）+ `firm_fei_number` + `k_numbers` 三键直连器械线——**与已批量入库的 device/enforcement（新闻稿面）是两套系统**，RES 为新准（含 Ongoing 状态+生命周期三日期）。行映射丢 additional_info_contact（联系人 PII 红线）。TTL 24h。探针锚 tmp/probe-wave10/dev.json（Sedecal 62 中）。

```
agentdata healthcare fda_device_recalls --search 'recalling_firm:"Sedecal"' --limit 5
```

#### `fda_food_recalls` — 食品召回（food/enforcement，29,485 行）

recalling_firm.exact + classification/status + 全址 + distribution_pattern；与 drug 面同 schema 同函数。TTL 24h。探针锚 tmp/probe-wave10/food.json（6 中）。

```
agentdata healthcare fda_food_recalls --search 'classification:"Class I" AND status:Ongoing' --limit 5
```

#### `fda_crl_letters` — 完结审评函 CRL（transparency/crl，458 行准静态）

`company_name` 检索——**CRL=药品审批负面事件线**（company_name+company_address+application_number+approval_status 函后结局）。行映射丢 company_rep（收函人代表）与 approver_name（签发官）两个人名槽+text（OCR 垃圾）——PII 红线对齐 PhilGEPS Contact Person 先例。TTL 30d。探针锚 tmp/probe-wave10/crl.json（InnoPharma 3 中）。

```
agentdata healthcare fda_crl_letters --search 'company_name:"InnoPharma"'
```

- **次批七面（产品资质/目录，Wave 10b，0.3.1 落地；行键全部 2026-10-29 探针实测锚定 tmp/probe-wave10b/，研究期推断的键名三处翻案）**：

#### `fda_drug_approvals` — 药品申请档（drug/drugsfda，29,420 申请）

公司检索 `sponsor_name:"TEVA"`——**研究期写 applicant_name 是错觉**（`_exists_:applicant_name`→404 零中 vs `_exists_:sponsor_name`→200 全行，2026-10-29 `_exists_` 直探定谳）；且 **sponsor_name 是 keyword 字段大小写敏感**（`"Teva"`/`"teva"` 零中、存档全大写 `"TEVA"` 才中、`.exact` 后缀反而死，2026-10-29 活验）——检索值须抄行内原值形态；行=application_number×products[]×submissions[]；缺省排序 `submissions.submission_status_date:desc`（嵌套键实测可排）。TTL 24h。

```
agentdata healthcare fda_drug_approvals --search 'sponsor_name:"TEVA"' --limit 5
```

#### `fda_drug_catalog` — NDC 目录（drug/ndc，138,153+ 行日更）

`labeler_name`（标签商）+product_ndc 枢纽+marketing_start/end_date+marketing_category+listing_expiration_date——**NSDE 独立端点已死（`/drug/nsde.json` 回 `Cannot GET` HTML，2026-10-29 实测；药族活端点枚举 drug 7 个无 nsde），其营销起止内容已并入本面**（原 `fda_nsde` 面由此并档销案）。openfda 子对象整保留（manufacturer_name/rxcui/spl_set_id/unii，无 PII）。缺省排序 `marketing_start_date:desc`。TTL 24h。

```
agentdata healthcare fda_drug_catalog --search 'labeler_name:"pfizer"' --limit 5
```

#### `fda_orangebook` — 橙皮书已批药品（drug/orangebook，48,865 行；Wave 10b 第 7 面=顶替死 nsde）

**原批暂缓（待 staging 落位）的 orangebook 查询面因 nsde 死径提前转正**——keyless 查询面就绪即建，批量线不受影响。公司键在 `products[].application_name/_full_name` 内层（**applicant/applicant_holder/holder 等顶字段 `_exists_` 全 404——2026-10-29 实测**）；approval_date×application_type×RLD/reference_standard 旗标；缺省排序 `approval_date:desc`。TTL 24h。

```
agentdata healthcare fda_orangebook --search 'products.application_full_name:"Teva"' --limit 5
```

#### `fda_device_510k` — 器械上市前通告（device/510k，176,466 行）

公司检索 `applicant:"Medtronic"`——**研究期写 applicant_name 同是错觉**（与 pma 同名为 applicant）。行映射丢 `contact`（申请人联系人，探针实见人名——PII 红线）与 `openfda`（registration_number 列表单行可 100+ 条膨胀槽）+街道地址。缺省排序 `decision_date:desc`。TTL 24h。

```
agentdata healthcare fda_device_510k --search 'applicant:"Medtronic"' --limit 5
```

#### `fda_device_pma` — 器械上市前批准（device/pma，12,896 行）

`applicant`+pma_number+supplement 三段族；ao_statement（批准声明长文）与街道地址不回（行瘦身同 CRL text 先例）。缺省排序 `decision_date:desc`。TTL 24h。

```
agentdata healthcare fda_device_pma --search 'applicant:"Medtronic"' --limit 5
```

#### `fda_device_registrations` — 器械设施登记册（device/registrationlisting，336,946 行季更）

公司检索 `registration.name:"Firm Name"`——**研究期写 firm_name/fei_number 顶字段全是错觉：一切可检索字段在 `registration.*` 名字空间内**（顶字段 `_exists_` 九连 404 vs `registration.name/fei_number/registration_number` 三连 200，2026-10-29 定谳）；FEI/注册号/owner_operator_number 三键+`registration.owner_operator.firm_name` 母体名。行映射丢 `registration.us_agent`（US 代理人名+电话+邮箱+住址）与 `owner_operator.official_correspondent`（个人联系人）——**本批最重 PII 红线**；街道地址不回。缺省排序 `registration.reg_expiry_date_year:desc`（嵌套键实测可排）。TTL 7 天（季更）。

```
agentdata healthcare fda_device_registrations --search 'registration.name:"PLANET (ANHUI) INTERNATIONAL"' --limit 5
```

#### `fda_device_classification` — 器械产品码分类（device/classification，词典面）

device_name/product_code/device_class+21 CFR regulation_number+开放旗标族；无日期字段无缺省排序；product_code 连 510k/pma/召回三面。TTL 30 天（分类学近静态）。

```
agentdata healthcare fda_device_classification --search 'device_name:"syringe"' --limit 5
```

- **不建**：drug/event+device/event 查询面（2026-10-16 暂缓维持——语料重建在途，且 keyless 1,000/天日额撑不起事件面查询）；unii/substance/historicaldocument 等词典（无公司键无调用方）；av/cosmetic/food event、research/tobacco（键弱或域外）。
- **登记**：六处清单照旧（wave-batch-registration-checklist）；**0.3.1 批（原 0.2.12 批版本重归属）另补 tests/healthcare.md（Wave 10 四面行当时漏更）+本批七行**。

### 4.12 UK MHRA 药械安全警示（gov.uk search/content API 双面）——P0：UK 药械警示线首源（0.3.16，2026-10-30）
- 端点：`GET www.gov.uk/api/search.json?filter_format=medical_safety_alert`（列表/搜索）+ `GET www.gov.uk/api/content/drug-device-alerts/{slug}`（单警示全档）——keyless；**1,462 条存量**（2026-10-30 实测）；一流混装 drug alerts（Class 1-4 国标药品召回）/MDA（器械通告）/FSN（现场安全通告周报 digest）。探针 2026-10-30（tmp/probe-uk-mhra/）。
- 列表参：`filter_format` 固定参 + `q`/`count`（1-100 礼貌档）/`start` 原名；`total` 回显=命中总数。**坑钉①**：带 `q=` 的搜索行**丢 `link` 字段**——base_path 只在 `_id`（link≡_id≡base_path，行映射 link 优先回落 _id；_id 不冒充 content_id）；q= 是公司名穿透通道（Abbott→160 条 2019-2026，跨药品召回+器械 MDA+FSN 周报）。
- 单档参：`slug`（列表行直出；粘贴整条 base_path/绝对 URL 自动剥前缀+剥尾）。**坑钉②**：content API **无 .json 变体**——带尾 `.json` 返 gov.uk 404 HTML 页（静默近失败）；op 路径无后缀。`content_id` UUID 稳定键**只在单档面**；`alert_type`（medicines-recall-notification/device-field-safety-notice 等 MHRA 专有字段）与 `issued_date` 出自 `details.metadata`；`change_history` 上游序=新→旧（gb_cma 同读序）；attachments 四字段窄化（PDF 通告单是正文之外的正式文件）。
- 机制注记：**mode M1**（keyless）；辖域 **GB**；TTL alerts 1d / alert 7d；限流 1/2 礼貌档（gov.uk 未公布 search API 配额——gb_cma 同 host 同档先例）。


## 5. 其他法域候选（二轮调研 2026-10-16）

定位：我们的 healthcare 语料目前 CN+US 两侧；其他法域的第三方 API 是**扩法域时的现成弹药**与跨法域键。集成纪律：**触发式接入**——买家问题/域问题触及该法域才接，不预先铺。每法域接入物与 §8 同形（harvest/shared 客户端 + 缓存 + 域工具暴露）。

### 5.1 UK——二轮看好的两条，三轮实测一死一疑（翻案记录）
- **NHS ODS STU3 已退役（2026-10-16 实测 403）**：`directory.spineservices.nhs.uk/STU3/Organization` 返回 `{"Error":"The STU3 api has now been retired. Please contact ssd.nationalservicedesk@nhs.net"}`——二轮「keyless 可用」结论**收回**。接班者 Organisation Data Terminology FHIR R4 的两条猜测路径均未命中（`api.service.nhs.uk/organisation-data-terminology/FHIR/R4/…` → Apigee ApplicationNotFound；`directory.spineservices.nhs.uk/FHIR/R4/…` → 404），免鉴权面未找到，正路是 NHS API 平台免费注册 key → 届时 **M2**。UK 机构目录的价值判断不变（CN 医院线 shandong/jiangsu-wjw 的 UK 对位），仅通道重估。
- **OpenPrescribing**（`api.openprescribing.net/api/1.0/*`）：文档口径仍是无 key 公平使用，NHS England 处方量/花费 by BNF code + org 检索 = UK **需求侧**证据（处方=市场）。但 2026-10-16 **三通道实测全败**：本地 curl 连接重置 ×2（含浏览器 UA + HTTP/1.1）、WebFetch 重置、webReader 服务端出口拿到的却是服务器 **403**——服务活着、挡数据中心/爬虫出口。**待实测**：需浏览器态或住宅出口首验；若确认挡机器流量，降级 watch。
- 注记：UK 药名词典 dm+d（RxNorm 对位）走 TRUD 免费注册**下载件**→ 归 harvest 批线，不入本册。

### 5.2 EU——EMA 待实测 + ATC 键
- **EMA medicines API**（`api.ema.europa.eu`）：公开 REST 域名存在（人类/兽药/草药数据），但 key 政策官方口径含糊（部分端点或需 key），且 2026-10-16 **三通道均网络级不可达**（本地 curl 重置、WebFetch ECONNRESET、webReader 出口网络错）——疑似地区/数据中心门控，非 API 下线定论。**待实测**：欧洲出口或代理首验。价值：EU 药审批盘 = orangebook 的 EU 对位，跨国药企映射。CTIS（EU 临床试验）数据线同源待深挖。模式 M1/M2 待证。
- **ATC 作跨法域药名键**（设计注意点，非独立 API）：RxNorm 是 US 键；EU/日韩盘拼药名走 WHO ATC 分类（RxNav 属性接口对部分概念出 ATC）。扩法域时统一「RxCUI(US) + ATC(global)」双键。

### 5.3 加拿大——官方 JSON API 现成
- **Health Canada DPD API**（`health-products.canada.ca/api/drug/*`）：无 key JSON，多端点（activeingredient/product/status…）。**已实测（2026-10-16）**：`activeingredient` 端点 HTTP 200，schema 确认（`drug_code / ingredient_name / strength / strength_unit / dosage_*`）；注意**裸端点回全量 16MB**（20s 仅收 2.2MB 即超时）——生产必须按 `drug_code` 过滤或分页拉，别裸打。社区礼节 ~5 rps。CA 药审批盘。**模式 M1**。

### 5.4 日本——e-Stat 一枚免费 key；PMDA 归批线
- **e-Stat API v3.0**：免费 appId 即发（40 位 hex）；10 万记录/请求，JSON/CSV；医療施設調査（MHLW）等医疗统计在库。**条款：appId 禁止转予第三方**——我们中心侧自用一枚即可（这不是 BYOK，是 M2）。**已核 + 端点实测（2026-10-16）**：`rest/3.0/app/getStatsList` 对占位 appId 回结构化 403 XML（`認証に失敗しました。アプリケーションIDを確認して下さい`）——端点活、认证门与文档一致。
- PMDA/JADER：无公开 REST，数据走下载件（CSV）→ harvest 批线，不入本册。J-STAGE OAI-PMH（JP 文献元数据，keyless）watch 待实测。

### 5.5 韩国——免费 key 门户
- **data.go.kr / HIRA 开放 API**：免费인증키注册即用；의약품 제품정보/낱알식별/병원·약국 기본정보等成套接口。KR 机构面 + 药品盘。模式 M2（免费 key，韩文）。口径已核（2026-10-16，具体端点接入时选型）。

### 5.6 澳洲/台湾——诚实负结果
- **TGA ARTG 无公开 REST API**：官方途径 = 全量 CSV 下载（data.gov.au/TGA 站）→ 归 harvest 批线。已核（2026-10-16）。**2026-10-23 翻案（Wave 6，4.10）**：eBS 公共网 `ebs.tga.gov.au/…/PublicWeb.nsf` 是免 key 无盾的 Domino 查询面（ReadViewEntries JSON+SearchView HTML 双面）——「无 REST」负的是主站 www.tga.gov.au（本出口 HTTP 挂起），数据面一直活；全量 CSV 批线仍是 raw 层首选。
- 台湾 data.gov.tw：CKAN 元数据 API keyless 但实体多为 CSV 下载件 → 批线为主。

### 5.7 宏观辅助层（watch，按需）
- **WHO GHO OData**（`ghoapi.azureedge.net/api/`）：keyless，~2,000 健康指标按国家过滤（OData）。**已实测（2026-10-16）**：`/api/Indicator?$top=3` HTTP 200，OData JSON（`@odata.context` + `value[].IndicatorCode`）。市场规模分母。**模式 M1**。OECD/世界银行健康统计同层，不单独立卡。

## 6. 已入仓 API 的服务层复用（对照表）

批量已通，服务层缺的只是查询客户端 + 缓存，不是新源。限流/坑位实测口径：

| 源 | key | 限流与坑 |
|---|---|---|
| us/clinicaltrials（CT.gov v2） | 无 | 配额宽松（细则接入时实测）；v2 现代分页 |
| us/nppes（NPI Registry） | 无 | 官方无公布配额但有**无预警隐性 throttle（无 Retry-After）**；200 条/请求；社区安全档 ~3 rps。已核（2026-10-16） |
| us/openfda | 免费单 key | **无 key = 40/min 且仅 1,000/天（真实短板是日额）**；key = 240/min + 12 万/天；再高邮件协商（伙伴已谈至 1,000/min）。已核（2026-10-16）。**FAERS/MAUDE 查询面用户裁定暂缓（2026-10-16 Wave 1）**：已本地收割入库，增量问题先吃本地语料；**`drug/shortages.json` 面 Wave 5 已开（4.9，本地未入库的增量面）**；**2026-10-28 用户裁定查询面补齐（Wave 10，4.11）**：召回三面+CRL 首发四+目录七面次批，event 双面暂缓维持 |
| us/nih-reporter | 无 | ~1 rps；500/页 + 15,000 offset 墙**静默截断**；未知条件字段**静默忽略**（HTTP 200 全量返回）——客户端必须严格 allowlist 校验。已核（2026-10-16，同 memory nih-reporter-api-shape-traps） |

## 7. key 池机制 spec（备用件，现阶段不启用）

**触发条件（三条全满足才建池）**：① 单 key 天花板 < 预测需求 × 2；② 协商扩容（M4）不可行或贵到不合理；③ provider 条款明确允许多 key。**当前对表：零家过审**——NLM key 按应用发放（多 key 规避限流不合规）；openFDA 明示协商通道（池不是正路）；S2 是评审制提额。

若未来触发（最可能在 CN 商业源），共享件放 `harvest/shared/`：
- **注册表**：`PROVIDER_KEYS__<提供方>=k1,k2,k3`——凭证只进 `.env`（全层级 gitignore），不散落 tmp/、不硬编码、不进 git。
- **预算账本**：per-key 滚动窗口计数（Redis/SQLite 均可起步），发号前查余量。
- **轮换**：最少余量优先，非朴素轮询。
- **健康检查**：429/403 即摘除 + 冷却回归；池尽则排队降级到缓存兜底，不硬冲。

## 8. 优先级与路线

| 级 | 动作 | 模式 |
|---|---|---|
| P0 ✅ | RxNav 归一层 + Europe PMC 文献层 | M1（**直接回答「集成 SDK（不需要 key）」——两家都零凭证**；落地见验证记录四轮） |
| P1 ✅ | GUDID v2 接入（keyless 已实测 200，v1 废弃别踩） | M1（可选注册 key 提额；落地见验证记录四轮） |
| P2 ✅ | DailyMed 说明书层 | M1（**Wave 1 提前落地**，见 4.6） |
| Wave 1 ✅（2026-10-16） | CT.gov 查询面（`trials`，4.7）+ RxNav ATC 面（`resolve kind=atc`，4.1）+ DailyMed（`label`，4.6）——**范围用户裁定：openFDA 查询面暂缓**（FAERS/MAUDE 已本地入库，先吃本地语料；其余全收） | M1，双栈（Python 权威 + Node 基线）实测 |
| Wave 2 ✅（2026-10-20） | EUDAMED EU 器械主档面（`resolve kind=device_eu`，4.8）——**2026-10-20 对辩终裁「唯一 live 候选」**；SPA 端点准入门（三达标+一票否决+退出机制）随案立规；空页弃账修复（缓存原语 `cacheDelete`/`cacheKeyFor` 双栈） | M1，双栈实测（含毒账投毒演练自愈） |
| Wave 5 ✅（2026-10-23） | openFDA 药品短缺面（`related kind=drug_shortages`，4.9）——供应风险事件流（管线×安全×供应三面收口）；**增量触及即开的正例**（FAERS/MAUDE 暂缓不适用，见 4.9 末条） | M1，双栈实测 |
| Wave 6 ✅（2026-10-23） | 澳 TGA eBS 公共面（`related kind=artg_register` + `mis_manufacturers`，4.10）——ARTG 97,988 行注册册×Sponsor 公司边 + MIS 444 张执照册；**core `accept:'text'` HTML 通道首例**（Domino SearchView 面）；§5.6 澳洲「诚实负结果」条翻案（负的是 TGA 主站可达性，eBS 公共面一直活） | M1，双栈实测 |
| Wave 10 ✅（2026-10-28 裁定；首发四 0.2.10 落地） | openFDA 查询面扩展（4.11）——**首批公司键四面已落地**：`fda_drug_recalls`/`fda_device_recalls`/`fda_food_recalls`/`fda_crl_letters`（生而平铺）；**次批目录七面待批**：approvals/ndc/510k/pma/registrations/classification/nsde；event 双面维持 2026-10-16 暂缓（events5y 塌缩重建批在途）；label/udi 由 DailyMed/GUDID 等价覆盖不重建 | M1 落地（M2 家 key 复用） |
| 扩法域 | DPD(实测✓) / e-Stat(实测✓，M2) / HIRA(M2) / WHO GHO(实测✓) / NHS ODS(STU3 退役→R4 走注册) / OpenPrescribing(待实测) / EMA(不可达待证)——**触发式**，问题触及该法域才接，见 §5 | 多数 M1 |
| watch | Semantic Scholar（先谈商用许可）；J-STAGE OAI-PMH；WHO GHO | — |

落地形态：shared 引擎 + 域通道适配器 + 对外暴露为域工具（详规 §8.1）。**文档先行：本设计定稿前不动代码**（既有约束）。

### 8.1 SDK 落地设计（怎么做——目录/契约/缓存/限流/滚动）

**根目录裁定（2026-10-16 用户裁定）**：立**新顶层 `service/`**，服务层**按 domain 区分**——`harvest/` 回归纯批量采集语义（raw 批 + manifest），实时查询/对外服务（SDK、后续 P2 HTTP、MCP）一律进 `service/`。

```
service/                                   # 新顶层（按 domain 第一轴）
  README.md                                #   边界声明：实时查询/对外服务进，批量采集不进（那是 harvest/）
  cli.mjs                                  # ③ 服务层 CLI 入口（2026-10-26 撤：CLI 统一 agentdata，见册首裁定注）
  shared/thirdparty/                       # ① SDK core（跨域引擎：company/esg/legal 各册同用；2026-10-26 撤）
    core.mjs    # fetchCore：UA 常量、20s 超时、重试仅幂等 GET（≤2 次指数退避）、
                # 429/503 尊重 Retry-After、每 provider 令牌桶（rate:{rps,burst}）、错误归一
    cache.mjs   # 缓存表（SQLite，DATA_ROOT 下独立 thirdparty.db——2026-10-19 与 leads.db 解耦）：get/set/delete 三入口（delete=判空弃账，Wave 2）+ TTL 策略查表
  healthcare/thirdparty/                   # ② healthcare 域 provider 适配器（README + > domain: 行，同域通道纪律）
    index.mjs   # 域路由：resolve/evidence → provider 接线——cli.mjs 因此不认得任何具体域
    rxnav.mjs / epmc.mjs / gudid.mjs / ctgov.mjs / dailymed.mjs   # 首发五家（Wave 1 全落地）
    eudamed.mjs # Wave 2：EU 器械主档（4.8；空页弃账首用户）
    # （触发式追加：dpd / gho / estat——各自法域问题触及才建，不预铺）
  # company/ / esg/ / legal/ / procurement/ —— 各域 thirdparty 册落地时同形进 service/<domain>/
```

**配套治理动作**（P0 交付物清单内一并做）：根级白名单+钩子放行 `service/`；CLAUDE.md 代码放置节补一行（service/ 规则）；既有 `harvest/shared/domain-export.mjs`（search/read 的 P1 CLI）**择机迁移**进 service/ 统一入口——不在本次，避免一次动两处。

**provider 适配器契约**（每家一个模块，core 不认得任何具体 API）：

```js
export default {
  id: 'gudid', baseUrl: 'https://accessgudid.nlm.nih.gov',
  rate: { rps: 2, burst: 4 },                          // 令牌桶参数
  ttl: (op) => ({ lookup: 7*86400 }[op] ?? 86400),     // 秒；null = 永久
  ops: { lookup: { path: '/api/v3/devices/lookup.json', params: ['di','udi','device_record_key'] } },
}
```

core 统一返回 `{ok, data, from_cache, fetched_at, provider}`；错误归一三码（CLI 出线带 `thirdparty_` 前缀）：`upstream_unavailable`（网络/5xx）/ `upstream_rate_limited`（429 或桶空）/ `upstream_not_found`（GUDID 404「No device found」；RxNav 无 RxCUI；**EPMC 0 命中返回 ok+空集不报错**——空结果是合法答案）。**通道注记（2026-10-16 实测）**：AccessGUDID 按 TLS 指纹挡 undici（node fetch 任何头都 202 空 HTML，系统 curl 恒 200）→ op 声明 `transport:'curl'` 走子进程 curl 通道（core 内建，fetch 默认）。

**契约升级（2026-10-16 codex 两轮对辩收敛，机制真源升 [api.md](api.md) §9）**：
- **对外行形态换轴**——enrichment 行 `source = {provider, execution:"local", from_cache, observed_at 穿透时刻 | fetched_at 缓存时刻}`；**废 `backend:"cache"`**（cache 不是 backend——`backend` 保留给语料行 `db|staging`，两根轴不同行不同字段）。
- **新增 `execution:"local"|"hosted"|"auto"` 请求轴**（默认 auto）：本 SDK 仅内置 local（三家全 keyless），请求 hosted 报 `capability_unavailable` 不静默改道；hosted 通道待 P2 HTTP（keyed 工具走我方中心 key，永不下发 SDK）。
- **错误码三码外扩第四码** `capability_unavailable`（503，auto 两头不可达——可用性问题不归 400）；HTTP 映射：`thirdparty_upstream_unavailable`→502、`thirdparty_rate_limited`→**503 非 429**（429 恒为我方 `rate_limited` 桶专用，状态码先于 body 被网关/监控消费）、`resolve_kind_unknown`→400；CLI 上游族 exit 1、用法族 exit 2。
- **`request_id` 进契约**：不透明关联 ID（local 执行 SDK 侧生成），随成功/错误出线；`latency_ms` 仅诊断可选。
- **限流档锁定语义**：SDK 锁默认=最高礼貌档（provider 声明进 core 令牌桶），用户只可下调——CLI 未暴露调参旗标，天然锁定。
- **实现权威唯一**（对辩裁定）：Phase 1 = 本 Node 实现（内部基线）；Phase 2 = Python（stdlib-only）为对外权威完整本地实现——达标门槛 = 各 provider 能力/错误/缓存向量 + **真实传输验证**（GUDID TLS 教训：golden 向量不能替代真机传输验证）。

**缓存 TTL 表**（不可变主键永久，可变修订短期）：

| provider | 键 | TTL | 依据 |
|---|---|---|---|
| rxnav | 药名→RxCUI 映射 | 永久 | 概念不可变；月更全量发布可兜底重放 |
| epmc | PMID 单记录 | 永久 | PMID 不可变；search 结果页 24h |
| gudid | DI | 7 天 | 记录可版本化修订（public_version_number） |
| ctgov | 检索页 | 7 天 | 试验状态/招募可变（Wave 1 口径；无不可变单记录面需求） |
| dailymed | spls 检索页 | 7 天 | 列表含 spl_version/published_date 可变；「setid 永久」留作单记录面预案（未接） |
| eudamed | primaryDi 查询页 | 7 天 | 主档缓变；**空页不落账**（provider 判空即弃——未建索引面偶发漏检空集非权威，4.8） |

**限流表**（礼貌档，全部低于社区实测天花板）：rxnav 10 rps｜epmc 2 rps（无公布配额，自设）｜gudid 2 rps｜ctgov 2 rps（官方宽松，自设）｜dailymed 10 rps｜mesh 10 rps｜eudamed 1 rps（burst 2——慢面重查询，压并发即压超时）｜shortages 2 rps（keyless 档 240/min，Wave 5）｜tga 1 rps（无公布配额，礼貌档，Wave 6）；M2 家：openfda 走既有 key（240/min）、estat 2 rps（凭证 `.env ESTAT_APP_ID`，keyless 家零配置）。**NLM 家族提速（0.2.8）**：rxnav/dailymed/mesh 2→10 rps（官方家族政策 20/s per IP，RxNav ToS 甲级），族内叠超由 transport **nlm 组桶**（10+10=20 贴线官方上限）兜底——三源共享组额，gudid 无官方数字不入组维持 2/4。

**对外暴露**：CLI 子命令（`agentdata healthcare resolve|evidence|trials|label`——2026-10-26 撤 Node 孪生后单栈，原 `node service/cli.mjs` 历史表述；契约见 healthcare-api.md §6.1 + [api.md](api.md) §9）→ P2 HTTP → MCP 同语义三工具（届时以薄壳包 client.py 实现）；enrichment 行出处 `source = {provider, execution, from_cache, observed_at 穿透时刻 | fetched_at 缓存时刻}`（api.md §9.3），`request_id` 随成功/错误出线。

**滚动**（每步对辩验收：缓存命中 / 限流退避 / 错误归一 / 四元出处）：
1. **P0**：core + cache + rxnav + epmc + `resolve`/`evidence` 两子命令——零凭证首发可用，直接回答立项裁定；
2. **P1**：gudid（器械线；DI 可借 openFDA `device/udi.json` 喂，互为校验）；
3. **P2**：dailymed；触发式家（dpd/gho/estat）各自法域问题触及再建，**不预铺**。

**状态（2026-10-20）**：P0 + P1(gudid) 已落地 `service/` 并全链实测通过（见文末验证记录四、五轮）；**跨域复用首例同日落地**——company 域 `service/company/thirdparty/`（GLEIF resolve kind=lei，机制共享 core）实测通过（验证记录六轮）；**Wave 1 三能力（atc/trials/label）Python 对外权威 + Node 基线双栈落地实测**（验证记录九轮）；**Wave 2 EUDAMED（resolve kind=device_eu）双栈落地实测 + 空页毒账修复 + SPA 端点准入门立规**（验证记录十轮，4.8）；openFDA 查询面用户裁定暂缓（§6 表注）；触发式家未建。

**0.2.0 扁平面板（2026-10-26 Node twin 平移完成；Python agentdata 0.2.0 MR !90 已合）**：本域 11 平铺命令进 `index.mjs` 的 `commands` 表，cli.mjs 先查 commands 后查 verbs；provider op/TTL/限流零变动（同 provider 改命令面）。**命令名现行形（0.2.1 命名规范 v1.0 落地后）**：`rxnav_rxcui_by_name`/`rxnav_rxcui_atc`/`mesh_descriptor`/`gudid_devices`/`eudamed_devices_udi_di_data`/`epmc_search`/`ctgov_studies`/`dailymed_spls`/`fda_drug_shortages`/`au_tga_artg`/`au_tga_manufacturers`（0.2.0 初版名 `rxnav_drug_name`/`rxnav_atc`/`mesh_term`/`gudid_device`/`eudamed_device`/`epmc_evidence`/`ctgov_trials`/`dailymed_label`/`au_tga_artg_register`/`tga_mis_manufacturers` 已改名，真源 `sdk/python/mapping/healthcare.md` 分册迁移表）。机制三件随批立规：
- **四件套 `query={source: raw|assembled, search?, upstream, assembled_from?}`**——`upstream` 真源=core.callProvider **回显的 `_meta.params`**（core 0.2.0 扩：cache 命中与穿透两路都带 params，勿手拼防漂移）；零命中路径同样可重放（openFDA 404→空集的 hand-built meta 须带 params）。糖衣参数命中回 `deprecations[]`（0.3.0 移除）；原名通道×糖衣 XOR 在命令层门。
- **实参镜像语义**：`eudamed PARAMS(v,page,pageSize,iso2Code)`、`epmc searchEvidenceRaw`、`ctgov searchTrialsRaw`、`dailymed splsRaw`、`shortages search 原名直发+sort`、`gudid lookupDevice 三键任一`——上游参数原名+我们的默认，翻页参数由此解锁（旧动词面锁死）。
- **离线测试配缓存三律**（mock fetch + `no-cache`；2026-10-26 实害教训）：①夹具全假值**含假主键**（真 RxCUI 的 rxnav ttl=null 永久键曾被 mock 载荷毒化，活面恒回假名）；②每 fetch 测试 finally `cacheDelete` 本测写入键（callProvider 成功即 cacheSet，noCache 只免读不免写）；③常数键（tga_mis 全量参数）测后必清。gudid 是 curl 通道 fetch 不可拦→只测用法门+纯映射。



### 8.2 扁平面板真机用例（2026-10-27，11 面逐面一发）

> 口径：每面一发（各面当次调用一次即录），命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值，非手写转述。缓存默认开（TTL 见 §8.1 表），复跑命中缓存零网络；`--no-cache` 强制重取。
> 命令名按 0.2.1 命名规范 v1.0 现行形（0.2.0 初版名如 `rxnav_drug_name`/`gudid_device`/`ctgov_trials` 已于 0.2.1 改名，见 `sdk/python/mapping/healthcare.md` 分册尾部迁移表）。

#### `rxnav_rxcui_by_name` — 药名 → RxCUI 归一卡
- 命令：`agentdata healthcare rxnav_rxcui_by_name --name atorvastatin`
- 参数：`--name` 唯一必填=药名原文（上游 `name` 原名直传，无默认）。
- 返回：`result={rxcui:"83367", normalized_name:"atorvastatin", synonym:null, tty:"IN", suppress:"N"}`；`evidence[0]={quote:"RxCUI 83367 = atorvastatin", url:"…/REST/rxcui/83367/properties.json"}`。
- 坑：`tty` 是**概念级**键（`IN`=成分名 / `BN`=商品名）——商品名级查 ATC 常空，要成分名级；`synonym` 空串归 null；中文药名上游词典不收（诚实 `upstream_not_found`），跨语归一走 ATC/别名桥。

#### `rxnav_rxcui_atc` — RxCUI → ATC 分类码
- 命令：`agentdata healthcare rxnav_rxcui_atc --rxcui 83367`
- 参数：`--rxcui` 须数字串（路径段注入防护），`propName=ATC` 由本面钉死。
- 返回：`result={rxcui:"83367", atc:["C10AA05"]}`。
- 坑：ATC 只挂**成分名级（IN）**概念——Lipitor 153165(BN) 回空数组是合法答案非缺失；**两步组合**（`rxnav_rxcui_by_name` → `rxnav_rxcui_atc`）优于糖衣一步。

#### `mesh_descriptor` — 词 → MeSH 受控描述词
- 命令：`agentdata healthcare mesh_descriptor --label aspirin`
- 参数：`--label` 检索形参（传 term/descriptor 上游报 400 "must not be empty"）；`--match` 闭集 contains|exact|startswith（默认 contains）；`--limit` 默认 10、封顶 50。
- 返回：`result={candidates:[{mesh_ui:"D001241", descriptor_uri:"http://id.nlm.nih.gov/mesh/D001241", label:"Aspirin"}×3], limit_applied:10, top_descriptor:{preferred_term, synonyms, qualifiers, seealso…}}`；reason「MeSH 归一：「aspirin」→ D001241 Aspirin（同义词 17 条，权威名 Aspirin）」。
- 坑：`top_descriptor.synonyms` 是权威同义词集（17 条），候选 3 条是检索面候选——两者别混。

#### `gudid_devices` — US 器械主档（AccessGUDID v3）
- 命令：`agentdata healthcare gudid_devices --di 10198459305313`
- 参数：`--di`/`--udi`/`--record-key` 三选一互斥（单记录端点语义），无默认。
- 返回：`result={by:"di", di:"10198459305313", brand_name:"Medline Industries, Inc.", company_name:"MEDLINE INDUSTRIES, INC.", device_description:"SPINE MINOR", model:"DYNJ911253", mr_safety:"Labeling does not contain MRI Safety Information", record_status:"Published", public_version:1, product_codes:[{code:"OJH", name:"Orthopedic Tray", device_class:"1", regulation_number:"878.4800", medical_specialty:"SU"}]}`。
- 坑：**无此 DI = 404 `upstream_not_found` 是诚实答案**（不是 WAF）；WAF 门控按客户端栈×出口 IP 双维（AWS WAF，批 D #19），被挡先换出口 IP；失败信封带同源备选指引（openFDA `device/udi.json`，0.2.8）；DI 取自 openFDA `device/udi.json` 的 `identifiers[type=Primary].id`。

#### `eudamed_devices_udi_di_data` — EU 器械主档（EUDAMED）
- 命令：`agentdata healthcare eudamed_devices_udi_di_data --primary-di 00191506004682`
- 参数：`--primary-di` 主键；`--page`（默认 0）/`--page-size`（默认 5）/`--iso2-code`（默认 en）。
- 返回：`result={primary_di:"00191506004682", basic_udi:"01915060000000000000569NV", trade_name:"WATCHMAN FLX™", risk_class:"class-iii", device_status:"on-the-market", manufacturer:{name:"Boston Scientific Corporation", srn:"US-MF-000004702", status:{code:"refdata.actor-status.active"}}, authorised_representative:{name:"…", srn:"IE-AR-000003840"}, total_elements:1, page:0, page_size:5}`。
- 坑：`primaryDi` **未建索引**——冷 ~50s（op 超时 90s、retries 0、host 并发钉 1）；**空页不作缓存权威**（判空弃账→重取一次→仍空才 not_found，见 4.8 空页毒账）；册载例 DI `00889024163300` 已下架，别用旧例当活体针。

#### `epmc_search` — Europe PMC 文献证据面
- 命令：`agentdata healthcare epmc_search --search 'AFF:"AstraZeneca"' --page-size 3`
- 参数：`--search`（原名通道，值=上游 `query`——机构检索写 `AFF:"…"`、收窄用 ` AND "…"`）、`--result-type` lite|core|full|idlist、`--page-size`（墙 1-1000）、`--cursor-mark`、`--sort`。0.3.0 起唯一通道：`--company`/`--focus` 糖衣与 `--query` 旧别名已移除，等价写法即上式。
- 返回：`result={hitCount:37211, count:3, rows:[{id/pmid:"42853038", source:"MED", title:"The Future of all-Comers Trials in the Era of Precision Oncology.", journal:"Clin Pharmacol Ther", pub_year:"2026", cited_by:0, url:…}×3], next_cursor_mark:"AoIIQC3DxCg1NjY3NjI0Mg==", page_size:3}`。
- 坑：**`AFF`=作者机构，不是 `AUTH`（作者姓名）**——用 AUTH 命中骤减（外部评审实证 2 vs 37,108）；`source` 多值（MED/PMC/PPR/PAT），PMC-only 行 `pmid` 可 null、PPR 行无 EPMC 页（url 诚实 null）、PAT 行 evidence 条目**省 url 键**（row 层 null、信封层不落 `"url": null`，0.2.8）；续页带 `--cursor-mark`。

#### `ctgov_studies` — ClinicalTrials.gov v2 试验面
- 命令：`agentdata healthcare ctgov_studies --query.term 'AREA[LeadSponsorName]("Pfizer")' --filter.advanced 'AREA[OverallStatus](RECRUITING)' --page-size 3`
- 参数：`--query.term`（原名通道，`AREA[…]` 语法——主办者即 `AREA[LeadSponsorName]("…")`）、`--query.cond`、`--filter.advanced`（`AREA[OverallStatus](…)` 等）、`--query.titles`/`--query.intr`（标题域/干预域检索，0.2.8 实探开面：aspirin 全文 2983 → 标题域 967；insulin 全文 21109 → 干预域 8229）、`--agg-filters`（facet 过滤，0.2.8：`phase:3` 583 命中）、`--fields`（返回行瘦身，0.2.8：`NCTId,BriefTitle` 行只剩这两键）、`--page-size`（默认 20）、`--page-token`、`--sort`、`--count-total`。0.3.0 起纯原名通道（`--company`/`--status` 糖衣已移除，等价写法即上式）；结构化参可与任一通道组合（上游 AND 语义）。
- 新参用例：`agentdata healthcare ctgov_studies --query.titles aspirin --agg-filters phase:3 --page-size 3`
- 返回：`result={total:124, count:3, rows:[{nct_id:"NCT04557449", title:"Study to Test the Safety and Tolerability of PF-07220060…", status:"RECRUITING", phase:"PHASE1 + PHASE2", sponsor:"Pfizer", start_date:"2020-09-23", url:…}×3], next_page_token:"ZVNj7o2…", page_size:3}`。
- 坑：`AREA[OverallStatus]` **大小写不敏感**；非分期研究 `designModule.phases` **整个缺席**→phase=null 是结构性非缺失；续页带 `--page-token`；pageSize 上游不强制（1001 仍 200 全量返）；**`--agg-filters` 值域是数值枚举**（`phase:3` 对、拼写 `PHASE3` → 0 命中非错误——2026-10-28 实探）；`--fields` 瘦身后行键只剩所选（上游行解析仍出全形状键，缺键=null 是结构性的）。

#### `dailymed_spls` — DailyMed 说明书元数据面 + SPL 全文节投影（0.3.92 E30 节投影轴）
- 命令：`agentdata healthcare dailymed_spls --search atorvastatin`（列表）；`agentdata healthcare dailymed_spls --setid 73b8e5ab-… --sections default`（节投影）
- 参数：列表面 `--search`→上游 `drug_name`（0.3.0 起唯一入口）；`--manufacturer`、`--setid`、`--page`、`--pagesize`、`--sort` 原名透传；全空 = 全量枚举（合法）。**节投影轴（0.3.92 E30，册750 ticket）**：`--setid`+`--sections` → `/spls/{setid}.xml` 全文节的本地投影——`--sections` 逗号列表（"DRUG INTERACTIONS,GERIATRIC USE"）或字面量 `default`（标准三联 DRUG INTERACTIONS / DOSAGE AND ADMINISTRATION / GERIATRIC USE——RxNav interaction API 全下线后医生「药物相互作用」问的 SPL 落地）。
- 返回：列表面 `result={total:407, count:100, rows:[{setid:"52f99e39-…", title:"ATORVASTATIN CALCIUM TABLET, FILM COATED [NUCARE PHARMACEUTICALS, INC.]", spl_version:2, published_date:"2026-10-26", url:"…/drugInfo.cfm?setid=…"}×100], page:1, elements_per_page:100}`；节投影 `result={setid, title, sections:[{title:"7 DRUG INTERACTIONS", code:"34073-7", display_name:"DRUG INTERACTIONS SECTION", chars, truncated, text}…], matched_count, requested[3]}`——text=扁平化叙述文本**并入嵌套子节**（7 DRUG INTERACTIONS 连 7.1-7.5 一起带）。
- 坑：**pagesize 静默钳 100**（传 1000 仍回 100，不报错——钳制走 `elements_per_page` 回显可见）；`total` 是全量计数（别用页内行数冒充）；`title` 自带 `[labeler]` 括号段原样透传。**NUMBERING-STRIP 律**——节标题匹配剥编号后大小写不敏感（"7 DRUG INTERACTIONS"/"2 DOSAGE AND ADMINISTRATION"/"8.5 Geriatric Use"——labeler 自由编号，LOINC displayName 才是稳定标识，code/displayName 双照录）；零匹配=诚实零（非每张说明书都带每节）不报错；测量跨度 geriatric 1.8KB…dosage 27.7KB（warfarin）→ text_cap 24k 截断带 truncated 旗；setid 本地 UUID 校验；TTL 7 天（setid 不可变）。

#### `fda_drug_shortages` — FDA 药品短缺面
- 命令：`agentdata healthcare fda_drug_shortages --search 'openfda.manufacturer_name.exact:"Fresenius Kabi USA, LLC" AND status:Current' --limit 3`
- 参数：`--search` 原名通道（厂商=`openfda.manufacturer_name.exact:"…"`、通用名=`generic_name:"…"`、状态=`status:…` 闭集 Current|Resolved|To Be Discontinued，AND 组合）；`--limit`（墙 1-1000）、`--skip`、`--sort`（默认 `update_date:desc`=我们的缺省）。0.3.0 起纯原名通道（`--manufacturer`/`--drug`/`--status` 糖衣已移除，等价写法即上式）。
- 返回：`result={rows:[{generic_name:"Lidocaine Hydrochloride Injection", company_name:"Fresenius Kabi USA, LLC", availability:"Unavailable", status:"Current", update_type:"Reverified", update_date:"10/15/2026", first_posted:"02/22/2012", package_ndc:"63323-496-97", presentation:"Xylocaine, Injection, 20 mg/1 mL (NDC 63323-496-97)", dosage_form:"Injection", shortage_reason:"Demand increase for the drug", applications:["NDA006488"]}×3], total:146, count:3, skip:0, limit_applied:3, has_more:true, search:"openfda.manufacturer_name.exact:\"Fresenius Kabi USA, LLC\" AND status:Current", sort:"update_date:desc"}`。
- 坑：**厂商名是 openFDA 归一层的 exact 短语**——`"Fresenius Kabi"`（截断）零命中、`"Fresenius Kabi USA, LLC"` 146 命中，**零命中是合法答案**（不是故障）；母子集团不合并（`company_name` 登记厂商 vs `manufacturers` 归一层两列都留）；落库前以 `package_ndc`/`applications` 收窄；`update_date` 是 MDY 非 ISO；翻深=`--skip` 即完备（全库 ~1604 行、limit 1000 两页达底；上游 `search_after` 2026-10-28 实探定谳**半残不收**：带 sort → 400 值数错、默认排序 → 200 但静默忽略）。

#### `au_tga_artg` — 澳 ARTG 注册册
- 命令：`agentdata healthcare au_tga_artg --query '"Sun Pharma ANZ Pty Ltd"' --limit 5`
- 参数：`--query`（裸词 AND 全字段；**引号短语=精确匹配 Sponsor 列**——原 `--sponsor` 糖衣的等价写法，0.3.0 verbatim 纪律：引号原样透传不剥）、`--limit`（≤100）、`--skip`（跳行数）；全空拒发（裸查=9.8 万行全册）。
- 返回：`result={rows:[{product_name:"OZOLE fluconazole 50 mg capsule blister pack", artg_id:"122901", pi_cmi:"PI:CP-2009-PI-00607-3 CMI:CP-2011-CMI-03280-3", product_type:"Medicine", sponsor:"Sun Pharma ANZ Pty Ltd", doc_url:…}×5], count:5, skip:0, limit_applied:5, has_more:true}`。
- 坑：Domino **不吐命中总数**——`has_more` 是满页启发式；`--skip` 续页；HTML 行首排序图标 td 不剥则全列错位（4.10）；公司边只有名称列无注册号（跨源 join 须名称归一）。

#### `au_tga_manufacturers` — 澳制造商执照册（TGA MIS）
- 命令：`agentdata healthcare au_tga_manufacturers --state QLD`
- 参数：`--state` = **本地州筛**（列名真名 `SiteState`），`--limit` 本地截断（默认 100，墙 ≤500）；上游 count=500 一发全量。
- 返回：`result={rows:[{issue_date:"1991-10-21", licence_number:"MI-26112004-LI-000238-1", manufacturer_id:"18", address:"100 & 102 Antimony & 11 & 15-25 Garnet Street, CAROLE PARK, QLD, 4300", state:"QLD", manufacturer:"Alphapharm Pty Ltd"}×85], total:445, count:85, limit_applied:100}`。
- 坑：州筛在本地面做（`total`=全册 445、`count`=筛后 85——两个数含义不同，别混）；门户 JS 配置写 State 是假面，列名以 viewentry `@name` 为准；执照册**只筛不搜**。

#### `gb_mhra_alerts` — UK MHRA 药械安全警示检索（0.3.16 生而平铺）
- 命令：`agentdata healthcare gb_mhra_alerts --q Abbott --count 3`
- 参数：`--q`（公司名/产品词穿透通道）/`--count`（1-100 礼貌档）/`--start`（偏移）——上游原名；`filter_format=medical_safety_alert` 固定参不占位。
- 返回（2026-10-30 实回）：`result={rows:[{slug:"abbott-trifecta-…-svd-mda-2020-019", title:"Abbott Trifecta / Trifecta GT bioprosthetic aortic heart valves: cases of structural valve deterioration (SVD) (MDA/2020/019)", public_timestamp:"2020-07-06T09:45:36Z", organisations:["Medicines and Healthcare products Regulatory Agency"], url}×3], count:3, limit_applied:3, total:160, params:{filter_format, count:3, start:0, q:"Abbott"}}`。
- 坑：**q= 模式行丢 `link`**——slug 从 `_id` 回落取（本发实测全中：三行 slug/url 均完整）；行无 content_id（UUID 只在单档面）；FSN 周报 digest 行也含公司名（q= Abbott 命中 2026-10 周报）——命中≠全部是该公司专属警示，reason 已按 register 口径表述。

#### `gb_mhra_alert` — UK MHRA 单警示全档（0.3.16 生而平铺）
- 命令：`agentdata healthcare gb_mhra_alert --slug class-2-medicines-recall-xeal-pharma-clopidogrel-oral-liquids-all-strengths-el-26-a-slash-43`
- 参数：`--slug`（alerts 行直出；粘贴整条 base_path/URL 自动剥前缀，带尾 `.json` 也剥——content API 无 .json 变体，带尾即 404 HTML）。
- 返回（2026-10-30 实回）：`result={slug, content_id:"6078e707-d0d7-41cf-a01b-52180b509cf1", title:"Class 2 Medicines Recall: Xeal Pharma, Clopidogrel Oral Liquids (all strengths), EL(26)A/43", alert_type:"medicines-recall-notification", issued_date:"2026-10-26", first_published_at, updated_at, withdrawn:false, change_history:[{note:"First published.", public_timestamp}×1], attachments:[{title, url(assets.publishing.service.gov.uk PDF), content_type:"application/pdf", content_id}×1], body_html(MHRA=Marketing Authorisation Holder/批次号/建议三段式全文), organisations, url}`；quartet `{"path":"/api/content/drug-device-alerts/{slug}"}`。
- 坑：`alert_type`/`issued_date` 在 `details.metadata` 非 details 本体；`change_history[0]`=最近演变（新→旧，与 gb_cma 同读序——单条目时 [0] 即 "First published."）；body_html 含 MAH 联系邮箱/电话——公开警示通告本体非 PII 剔除对象，但对外话术按「通告正文」表述。

#### `ca_dpd_companies` — CA DPD 公司册（0.3.19 生而平铺）
- 命令：`agentdata healthcare ca_dpd_companies --limit 5`
- 参数：`--limit`/`--skip`（本地后切片——上游无分页面，单发全量 5,253 行入缓存后切；`lang=en&type=json` 固定参不占位）。
- 返回（2026-11-02 探针实形）：`result={rows:[{company_code:3951, company_name:"COLGATE-PALMOLIVE CANADA INC", company_type:"DIN OWNER", address:{street_name:"895 Don Mills Road; Suite 5th Floor, Building #2", city_name:"Toronto", province_name:"Ontario", country_name:"Canada", postal_code:"M3C 1W3"}}×N], count, total:5253, params}`——`company_code` 是 DPD join 键；册子跨国（Ireland 的 CROSS VETPHARM 也在册）。
- 坑：该主机 Read Me 页（`GET /api/drug/` 的 HTML 索引）是唯一枚举文档；想当然的「状态码端点」`/api/drug/status/` 返的是逐药状态**史表**（10.3MB）非枚举。

#### `ca_dpd_drug_products` — CA DPD 药品按上市状态（0.3.19 生而平铺）
- 命令：`agentdata healthcare ca_dpd_drug_products --status 3 --limit 5`
- 参数：`--status` **必填**且闭集校验 `1|2|3|4|6`（Read Me 官方族：1=Approved 2=Marketed 3=Cancelled Pre-Market 4=Cancelled Post-Market 6=Dormant，**无 5**）；未知值被上游**静默忽略**并倾倒全量 15MB（静默过滤坑族）——SDK 侧闭集硬拦。`--limit/--skip` 本地后切片。
- 返回（2026-11-02 探针实形）：`result={rows:[{drug_code:45666, din:"00654493", brand_name:"PMS-AMITRIPTYLINE", class_name:"Human", company_name:"PHARMASCIENCE INC", number_of_ais:"1", ai_group_no:"0101524004", last_update_date:"2026-08-04"}×N], count, total, status:3, status_label:"Cancelled Pre-Market"}`——行内 `company_name` 直出但**不回显 company_code**、也不回显 status（join 走 company_name）。
- 坑：DIN 猜名过滤（`drug_din=`）同样被静默忽略——15MB 全量倾倒是本面 status 必填的根源。

#### `ca_mdall_companies` — CA MDALL 器械公司册（0.3.19 生而平铺）
- 命令：`agentdata healthcare ca_mdall_companies --limit 5`
- 参数：`--limit/--skip` 本地后切片（同 DPD：单发全量 7,682 行入缓存）。
- 返回（2026-11-02 探针实形）：`result={rows:[{company_id:106130, company_name:"LIFE SENSING INSTRUMEMT CO. INC.", company_status:"A", address:{addr_line_1:"329 W. Lincoln Street", city:"Tullahoma", region_cd:"TN", postal_code:"37388-3370", country_cd:"US"}}×N], count, total:7682}`——`company_id` 是 MDALL join 键；**双国册**（US 制造商占大头，country_cd 直出）；A=active/I=inactive。
- 坑：同主机 `/api/medical-devices/device/` **无可用服务端过滤**（licence_no 过滤被忽略→22.8MB 全量）——器械明细不做列表面，走 limh 执照点查（下一面）。

#### `ca_mdall_licence` — CA MDALL 单执照档（LIMH 点查，0.3.19 生而平铺）
- 命令：`agentdata healthcare ca_mdall_licence --licence-id 111577`
- 参数：`--licence-id`（数字执照号，upstream `licenceId`）/`--licence-type active|archived`（**两个独立索引**——失效执照须 archived 查）/`--lang eng|fra`；全部上游原名。
- 返回（2026-11-02 探针实形）：`result={licence_no:"111577", licence_name:"6 MIL NITRILE GLOVES", licence_type:"Device Family", device_class:"2", first_issue_date:"2024-07-24", manufacturer:{name:"K2 HEALTH PRODUCTS LLC", address:["5377 Kings Highway","Brooklyn, NY, US, 11203"], company_id:"184839"}, device_identifiers:[{device_name, device_identifier:"INSBKNGV2-CS10-L"}×40], device_names×4}`。
- 坑：搜索 POST（prepareSearch→option=4）是 PRG 舞步要 CSRF，但重定向目标的 information GET **免会话免 CSRF 直查**——点查面跳过舞步；200 无 Licence No. 块=该 type 下无此执照（非错误）；Device details 表的 identifier 行按 `headers="datedevN namedevN idname"` 属性归属器械组（regex 组索引 join，naive 平铺会丢设备名归属）。

#### `rasff_notifications` — EU RASFF 食品安全警示检索（0.3.19 生而平铺）
- 命令：`agentdata healthcare rasff_notifications --subject aflatoxin --items-per-page 5`
- 参数：三个**已验**过滤器原名透传——`--subject`（主题自由文本，aflatoxin→2,919）/`--notification-reference`（点查，2026.9701→1）/`--ec-valid-date-from`/`--ec-valid-date-to`（**dd-MM-yyyy** 格式，ISO 被 400 拒——SPA formatDate 铁证 `dd-MM-yyyy 00:00:00`）/`--page-number`（1 基）/`--items-per-page`（浏览器默认 25、礼貌档 200）。
- 返回（2026-11-02 探针实形）：`result={rows:[{notif_id:883928, reference:"2026.9701", ec_validation_date:"30-10-2026 18:59:15", subject:"Shiga toxin-producing Escherichia coli (STEC) in frozen goat meat from the Netherlands", notifying_country:"Germany", notifying_country_iso:"DE", origin_countries:[{name:"Netherlands", iso:"NL"}], product_category:"meat and meat products (other than poultry)", classification:"alert notification", risk_decision:"serious", published:false}×N], count, total_elements:33256, total_pages:11086}`。
- 坑：**路径尾斜杠+语言段缺一即 404**；**Origin/Referer 必带**（窗口壳 GET 先铸 JSESSIONID，两步会话）；枚举形过滤器（国别/类别/风险决策）**形状未破**——六连试全 400 泛错误 `[ERR-1003]` 无字段细节，v1 只 ship 已验三滤+分页，枚举形记档为止损（探针纪律：不烧请求猜形状）。

#### `safety_gate_alerts` — EU Safety Gate 周报总目（0.3.19 生而平铺）
- 命令：`agentdata healthcare safety_gate_alerts --year 2026 --limit 5`
- 参数：`--year`（**本地后滤**，非上游参——总目一发永远全量）/`--limit/--skip` 本地后切片。
- 返回（2026-11-02 探针实形）：`result={rows:[{report_id:"10000329", reference:"Report-2026-43", publication_date:"30/10/2026", year:"2026", week:"43", url(内嵌 reportId 与 detail 全模板)}×N], count, total:1122}`——`report_id` 只藏在 URL 元素里，SDK 侧剥出为 join 键；1,122 份 2005-01→今。
- 坑：总目 391KB 一发全量（无分页）；条目无独立 reportId 字段——从 URL `/detail/xml/(\d+)` 剥。

#### `safety_gate_report` — EU Safety Gate 单周报明细（0.3.19 生而平铺）
- 命令：`agentdata healthcare safety_gate_report --report-id 10000329 --limit 5`
- 参数：`--report-id`（总目行直出；粘贴整条 detail URL 也剥得出）；`language=en&search=WEB_REPORT|:|<id>,` 固定参**按探针原样烤进路径**（ukec 先例——重编码是静默近失风险）。
- 返回（2026-11-02 探针实形）：`result={report_date:"30/10/2026", report_year:"2026", report_week:"43", rows:[{order:"1", case_number:"SR/03023/26", alert_id:"10099437", alert_url(→alertDetail/10099437), category:"Lighting chains", product, brand, name:"Guirlande lumineuse d'extérieur", type_number_of_model:"HJ-15L", batch_number, barcode, risk_type:"Electric shock, Fire", danger(风险叙事全文), measures(运营方/措施/生效日连块), url_recall, description, notifying_country:"France", country_of_origin:"People's Republic of China", type:"Consumer", level:"Serious risk", online_trader:"Other(Shein Identification number …)", company_recall_code, production_dates}×67], count:67}`。
- 坑：明细行的 `reference` 是 **alertDetail 路径形**（`/screen/webReport/alertDetail/(\d+)`）非总目的 `/detail/xml/` 形——两形态两种 regex；`<alert>` 标签名不存在（条目元素名就叫 `notifications`，与信封语义相撞）；measures 是拼接文本块（多措施连排）非结构化数组。

#### `us_npi_organizations` — 美国 NPPES 机构医疗提供者册检索（NPI-2；0.3.53 生而平铺）
- 命令：`agentdata healthcare us_npi_organizations --organization-name 'Mayo Clinic' --state MN --limit 3`
- 参数：`--number`（10 位 NPI 精确——确定性查）、`--organization-name/--taxonomy-description/--city/--postal-code`（五准则之四）、`--state`（**只细化不立准则**——state 单发上游 error 07）、`--limit/--skip`（enumeration 走 walk-to-empty——上游无 total 回显）；`version=2.1&enumerationType=Organizational` 烤进参。
- 返回（2026-11-10 真机）：`result={result_count:3, count:3, rows:[{number:"1881018208", enumeration_type:"NPI-2", basic:{organization_name:"MAYO CLINIC", authorized_official_first_name/last_name/title_or_position/telephone_number, organizational_subpart, status:"A", enumeration_date, last_updated}, taxonomies:[{code, desc, primary, state, license}], addresses:[LOCATION/MAILING 双块], identifiers}]}`——**result_count（上游页计数）与 count（NPI-2 滤后）诚实并载不互算**；证据 URL=官方记录页 `npiregistry.cms.hhs.gov/registry/provider-record/<number>`。
- 坑：organization_name=**精确短语匹配**（"Mayo" 单词 0 行、"Mayo Clinic" 2 行——实测；空格须 URL 编码行）；**limit>200 上游静默钳 200 无报错**（实测 250→result_count=200）——本地 1-200 墙；**NPI-1 混流**——enumerationType=Organizational 下仍混 NPI-1 行（实测），客户端滤 `enumeration_type=="NPI-2"`；bulk 月件主机（download.npi.nppes/ndhdata）本 egress 网络死（roadmap §七）——全量走 raw 收割线非本面；TTL 24h。

#### `jp_navii_facilities` — 日本医療機能情報平台 NAVII 施設検索（厚労省；0.3.56 生而平铺）
- 命令：`agentdata healthcare jp_navii_facilities --q 内科`
- 参数：`--q`（关键词必填）、`--keyword-type`（1=自由語/2=施設名/**3=診療科目（默认——内科 59,281 实测=枚举通道）**/4=所在地）、`--pharmacy`（药局库切换——initializeYakk/yakkyokuSearch/iyakuKbn=2，行 kikanKbn=5，~60,634 药局，VERIFIED 共享 S2400 结果页）、`--page`（**0 基**——上游 S2400 自家语义；真 20 行分页，page0∩page1 kikanCd 交=0 实测非游标）。
- 返回（2026-11-12 真机）：`rows=[{pref_cd, kikan_cd, kikan_kbn, name, detail_url, address, tel_day, tel_night, website, notes, details_text}]`+`total/shown_from/shown_to`（`59,281 件中 1 〜 20 件を表示` 行拆）——**三键粒度 prefCd×kikanCd（9-10 位保険医療機関コード）×kikanKbn**（1/2=医療機関、5=薬局）=详情 URL 参数组（S2430/initialize?prefCd=&kikanCd=&kikanKbn= 原样）；details_text=dl-rows 全文 verbatim（診療科目/時間带/特記事項——(昼)(夜) 共行拆分、Googleマップで見る 剥）。
- 坑：**三跳会话链**——S2300 initialize 铸 AWSALB+SESSION jar（缓存 20min）→iryoSearch 须 `ajaxFlag: true`+`X-Requested-With: XMLHttpRequest` 双头换検索ID（无头 form POST=伪 404——每按钮 type=button，真路是 JS ajax）→S2400 initialize?id=；**検索ID 会话绑定永不缓存**（会话过期 S2400 回无项页=upstream_unavailable，重试自动重搜）；热页正则锚 `<div class="dl-row…"` 组以 readmore/注释界——末块 terminator 必须在；S2430 详情页（732KB/1,375 字段）=第二面非本面（行已带详情 URL）；TTL 20min（会话对）/搜索与结果永不缓存。

#### `br_cnes_facilities` — 巴西 CNES 全国医疗机构册面（卫生部 api dados abertos；0.3.58 生而平铺——healthcare 域首个 BR 面）
- 命令：`agentdata healthcare br_cnes_facilities --codigo-uf 26 --limit 2`
- 参数：`--codigo-cnes`（给出=单卡通道，与名册过滤 XOR；坏码 404 `{"message": "Estabelecimento not found."}`）、`--codigo-uf`（**IBGE 州码 int——SP=35/PE=26；uf=SP 双字母被上游静默无视实测**）、`--codigo-municipio`/`--codigo-tipo-unidade`/`--status`（1=在营/0=停）、`--centro-cirurgico`/`--centro-obstetrico`（estabelecimento_possui_* 0/1 旗标）、`--data-atualizacao`（YYYY-MM-DD 自该日有更新——刷新通道）、`--limit`/`--offset`（**行基**——swagger 谬称页号，offset=1 实测少一行）。
- 返回（2026-11-13 真机）：`rows=[…37 字段 verbatim…]`——codigo_cnes（册键）/**numero_cnpj_entidade=维护主体 14 位 CNPJ——公司 join**/numero_cnpj（机构自有 CNPJ，非独立纳税人 null）/nome_razao_social/nome_fantasia/codigo_tipo_unidade+六能力旗标（手术/产科/新生儿/住院/门诊/支持服务）/坐标/codigo_motivo_desabilitacao（停用原因码——null=在营）/data_atualizacao；单卡与名册行**同 37 字段键集合同实测**。
- 坑：**limit 上游硬帽 20 且静默夹**（1000 答 20 实测）——本地 1-20 墙不静默钳（us_npi 静默钳家族的诚实版）；**无 total 回显**——短页=数据尽信号绝不伪造（reason 明示）；TTL 7d（data_atualizacao 实测 2025-09——月更节奏）。
- 边界：leitos 床位面板（/assistencia-a-saude/cnes-leitos）=邻面后批；**professionals 面板=PII 红线不立面**（具名自然人）。

#### `ema_epar` — EU EPAR 药品身份卡（EMA 官网 SSR；0.3.91 wrap 批 E29 生而平铺；0.3.92 E30 universe 轴）
- 命令：`agentdata healthcare ema_epar --slug comirnaty`（身份卡）；`agentdata healthcare ema_epar`（universe 索引）
- 参数：`--slug`（EPAR 页 slug 原名——`/en/medicines/human/EPAR/{slug}` 路径段）；**缺省=universe 索引**（0.3.92 E30：2,365 个 human-EPAR slug 的离线快照随轮分发，零请求——索引调用不发网）。
- 返回（2026-12-04 真机）：`result={found, slug, title, card{…EMA 小写原键…}, mah{name, address[3]}, overview, indications[4], overview_pdf, pdf_urls[20], pdf_count:149}`——card 键=页面 dt/dd 逐字（"name of medicine"/"active substance"/"therapeutic area (mesh)"/"marketing authorisation holder"…）；MAH 名+地址一起抬（`<br/>`→换行，BioNTech Manufacturing GmbH + An der Goldgrube 12 + 55131 Mainz + Germany 三行址）。universe 形：`result={count:2365, slugs[2365], first:"abasaglar", last:"zytiga", swept:"2026-12-04", verified_drift_free:"2026-12-07", sync_hint}`。
- 坑：**DT/DD 卡律**——身份卡骑 `<dt><div>KEY</div></dt><dd><div>VALUE</div></dd>` 对（div 包裹让朴素文本节点正则全空）；PDF 账本门 `href="/…"` startswith("/") 只收相对 href（149 计数 vs 前 20 行逐字）；EN overview 路径**合成** `/overview/{slug}-epar-medicine-overview_en.pdf`（合成探测零成本，缺=缺）；未知 slug=EMA 诚实 404 形；TTL 24h。**BLOCK-CONCENTRATION 律**（册754）——sitemap 分页索引里 EPAR 块聚在 155/156 页两页（快照源=sweep 2026-12-04、2026-12-07 复核零漂移）；再同步=重走 `sitemap.xml?page=155/156` 两发或下次 harvest sweep（新药月度级进、除名罕见）；slug 直接喂回 `--slug`。enrich_source 首见空 metas（离线面 observed_at=None——快照日期骑 query.source）。

#### `merck_labtest` — 默克手册专业版实验室参考范围矩阵（0.3.91 wrap 批 E29 生而平铺）
- 命令：`agentdata healthcare merck_labtest`
- 参数：无（单页静态矩阵——/professional/resources/normal-laboratory-values/laboratory-reference-ranges）。
- 返回（2026-12-04 真机）：`result={found, title, url, full_review:"May 2026", published:"2026-05-01", modified:"2026-05-07", authors[1], panels[23], tdm[8], panels_count, tdm_count, scope_note}`——panels 行=分析物×七个 panel 短码（test/cmp/rfp/bmp/elec/hfpa/lpp/ahp）Y/N 矩阵；tdm 行=药物×四范围列。
- 坑：**DRUG-SPAN 律**——单元格文本骑 topicText **与** topicDrugText/resolvedDrug 双 span：收割=先剥 React 注释 `<!--.*?-->` 再全 td 剥标签（只读 topicText 把药物列全读空——Carbazepine TDM 行实证本批近失）；Full Review 日期藏嵌套 span 后（跳跃正则 `(?:<[^>]+>\s*)*`）；TDM 表头**小写逐字**（"therapeutic drug"/"low reference ranges"/"high reference ranges"/"critical high values"）；**逐分析物 Blood/Urine/CSF 参考范围 tab 是客户端懒加载——诚实范围**（scope_note 注明，静态 23 panel/8 TDM 矩阵即面）；TTL 24h。

#### `nice_guidance` — UK NICE 指南章节图（0.3.91 wrap 批 E29 生而平铺）
- 命令：`agentdata healthcare nice_guidance --slug ng12`
- 参数：`--slug`（指南代号原名——`/guidance/{slug}` 路径段）。
- 返回（2026-12-04 真机）：`result={found, slug, title:"Suspected cancer: recognition and referral", published:"2015-06-23", last_updated:"2026-04-15", chapters[8], chapters_count, url, index_note}`——章节图=页内 `/guidance/ng12/chapter/{Chapter-slug}` 锚（重复章节名收敛）。
- 坑：**TAG-HOP DATE 律**——双日期骑 `<time datetime="YYYY-MM-DD">`，标签与日期间隔着 `&nbsp;`+**开**标签：正则锚 datetime 属性+有界窗 `Last updated:.{0,200}?`（_re.S）——只跳闭标签的旧形全读空（本批近失，null 日期暴露）；**honest-index**——NICE 无 keyless 指南枚举（分页 403），index_note 注明 by-slug 点查；未知 slug=NICE 诚实 404 形；TTL 24h。

#### `uspstf_recommendation` — US USPSTF 预防服务分级推荐卡（0.3.91 wrap 批 E29 生而平铺）
- 命令：`agentdata healthcare uspstf_recommendation --slug breast-cancer-screening`
- 参数：`--slug`（推荐 slug 原名——`/uspstf/recommendation/{slug}` 路径段）。
- 返回（2026-12-04 真机）：`result={found, slug, title:"Breast Cancer: Screening", page_title, date_published:"2024-04-30", summary[3], grades[2], url, index_note}`——grades 行=人群×grade×建议原文。
- 坑：**LAST-TOKEN GRADE 律**——grade=分级格的**末 token 逐字**（"Grade I"→"I"；"B"→"B"），绝不重打分；title 取 `<title>` 按 " | " 拆+剥 "Recommendation: " 前缀；datePublished 骑页内 ld+json（无第二跳）；**honest-index**——USPSTF sitemap 双 404，by-slug 点查（index_note 注明）；TTL 24h。

## 9. 每域一册约定（文档类规则）

- **命名**：`docs/domains/<domain>-thirdparty-api-design.md`；结构照本文 §1-§8 裁剪（定位与边界 / 模式 / 判据 / 卡片 / 多法域扫描 / 池 spec / 路线）。
- **待建**：company / esg / legal / procurement 四册（各自盘点本域值得集成的第三方 API，含已入仓源的服务层复用）。
- **登记口径**：registry.json 只管域与源映射、不登记文档；各域主档下次同步时加一行指针到本册（healthcare.md 当前由并行会话在垦，不代改，留待同步）。
- 命名约定四类定案：主档 `<domain>.md` / 对外版 `<domain>-api.md` / 主题设计 `<domain>-<topic>-design.md`（含本类）/ 对外总览 `api.md`。

---
验证记录（2026-10-16）：
- 一轮：RxNav、openFDA、NPI、Semantic Scholar、RePORTER 经官方文档/社区实测口径核对；Europe PMC 官方文档页核对 + **API 直连实测**（search 端点连通；PMID 25609525 MED 已标引记录 core 带 `meshHeadingList`，另一 2022 年记录无——MeSH 随 MEDLINE 标引走，非 Europe PMC 缺失）；GUDID key 政策待实测；CT.gov v2 细则复用已入仓 README。
- 二轮（多法域）：NHS ODS（官方 developer 目录+FHIR ODS 文档）、OpenPrescribing（官方 API 文档）、加拿大 DPD（官方文档+三个第三方 wrapper 交叉）、WHO GHO（官方 OData 文档）、e-Stat（API 仕様+appId 条款）、HIRA/data.go.kr（门户口径）已核；TGA 无公开 REST 为官方途径佐证的诚实负结果；EMA api.ema.europa.eu 直连被重置——key 政策与连通性待实测首验。
- 三轮（端点实测，2026-10-16）：**GUDID v2 直查 200**（v1 废弃 404 `Deprecated API version`；实测 DI 借自 openFDA `device/udi.json` 的 `identifiers[type=Primary].id`）；**加拿大 DPD 200**（16MB 全量裸端点，生产须带过滤）；**WHO GHO 200**（OData）；**e-Stat 403 结构化认证错**（端点活、认证门与文档一致）；**NHS ODS STU3 403 已退役**（二轮「keyless 可用」结论收回，接班 R4 两条猜测路径均 404/ApplicationNotFound）；**OpenPrescribing 三通道全败**（本地 curl ×2 与 WebFetch 均重置、webReader 出口被服务器 403——活着但挡机器出口）；**EMA 三通道网络级不可达**。方法注记：bash 循环里 `curl -o` 失败不落盘、`head` 显示的是上一轮残文件——判读前先对 `http_code`，勿把残文件当响应体。
- 四轮（SDK P0 落地实测，2026-10-16）：`service/` 新顶层按域落地（core/cache/cli + rxnav/epmc/gudid + 域路由 index）。全链通过：GUDID DI→主档 200（**curl 通道**——undici 被 TLS 指纹挡成 202 空 HTML，任何 UA 头都一样，系统 curl 恒过，op 级 `transport:'curl'`）；RxNav atorvastatin→RxCUI 83367、aspirin→1191；EPMC AUTH 机构检索命中、focus 收窄、0 命中诚实空集（AUTH:"Novartis" 直连亦 0，非我方层损）；缓存命中（from_cache/fetched_at）、TTL 过期重穿透（8 天陈龄行实测）、`--no-cache`；错误族与退出码全对（not_found→1、kind/usage/domain→2）；中文药名 RxNav 诚实 not_found（英文词典；跨语归一走 ATC/别名桥，不在 P0）。实现修两处：`await` 三元优先级坑、`new URL` 相对路径丢 `/REST` 前缀。
- 五轮（契约升级实测，2026-10-16 同日）：信封切 §9 新形 `{provider, execution, from_cache, observed_at|fetched_at}`——RxNav metformin→RxCUI 6809 穿透（observed_at）→ 复跑缓存命中（fetched_at）双向验证，GUDID 缓存行同形（provider:gudid/execution:local）；`--execution hosted` → `capability_unavailable` exit 1（不静默改道）、`--execution bogus` → usage_error exit 2、未识 kind → exit 2；`request_id` 成功/错误出线一致（randomUUID，CLI 侧生成）。
- 六轮（跨域复用首例实测，2026-10-16 同日）：company 域 `service/company/thirdparty/` 新立（gleif.mjs + index.mjs + README `> domain:` 行），execution/src 组装升 core 共享（resolveExecution/enrichSource 导出，healthcare 路由同切换，回归 0）。GLEIF 实测：undici 直连 200 **无 TLS 指纹门控**（与 GUDID 反例，transport 默认 fetch 不用 curl 通道）；LEI 5493001KJTIIGC8Y1R12→Bloomberg Finance L.P.（ACTIVE，US-DE，legalAddress.country=US）穿透→缓存双向；LEI 形状预校验（ISO 17442 20 位）不合法 exit 2、未识 kind exit 2；限流档 1 rps/burst 2（无公布配额自设礼貌档）。
- 七轮（Phase 2 对外交付实测，2026-10-16）：**Python 权威实现 + 公网网关落地**（codex impl 两轮审阅收敛后实施）。① SDK 定名 `agentdata`（用户裁定；`sdk/python/`，stdlib-only floor 3.10，包+CLI 同名）——四 provider 全移植、离线 golden 向量 12/12（信封四元/source 形状/缓存 TTL 注入时钟/错误族退出码/hosted 429 Retry-After 透传）、**真机传输验证 5/5：GUDID 对 Python urllib 无 TLS 门控**（与 undici 反例——指纹门控按客户端栈成立，urllib 保持默认通道不钉 curl）；wheel 装干净 venv 零配置即用（GLEIF→Bloomberg Finance L.P.、RxNav→83367 atorvastatin）。② 公网网关 `service/http.mjs`：Bearer PAT（`MEGAVIEW_PATS` 单 var JSON 严格 schema）、每 key 桶（烟测 rpm=3→3×200 后 429 `retry-after: 20`）、服务端 request_id+`client_request_id` 透传、自描述含 enrichment 能力摘要（TTL 从 provider 声明 import 不手抄）、resolve/evidence 404 指路 SDK、语料动词经桥零分叉（CLI 文本→契约码过渡映射表受回归保护；read 未命中 500「不存在」→404 `unknown_target` 实证）。③ 桥契约测试保护三消费者共缝（domain-api/domain-mcp/http）。遗留：引擎侧细分码升级（届时网关映射表退役）、 Retry-After 千倍 bug 烟测中抓到已修、库空期语料形状断言 skip（bridge 测试）。
- 八轮（外部 AI 独立评审 4 缺陷修复实测，2026-10-16）：用户将 wheel 交外部 AI 在隔离 venv 独立验证，报 4 缺陷全数确认并修复（v0.1.1）：**P0-1 env 前缀残留**——改名 agentdata 时 sed 只替换了小写，client/cache 里 `MEGAVIEW_BASE_URL/API_KEY/CACHE_DIR` 残留致 README 承诺的 `AGENTDATA_*` 全不生效（已换净+回归：设 MEGAVIEW_* 必须不被读取）；**P0-2 CLI 全局项只收前置形态**——README 示例 `agentdata company search … --api-key x` 后置形态 argparse 不识别（leaf verb parser 挂独立 dest（sub_*）parents + main 合并，后置优先/前置兜底/后置胜出，3 回归）；**P1-3 EPMC 机构检索字段错**——公司名误用 `AUTH:`（作者姓名）命中骤减，改 `AFF:`（作者机构 affiliation）后 AstraZeneca **2 → 37,108** 条真机对照实证（SDK/Node 双侧+reason 文案同修+AFF 断言回归）；**P1-4 GUDID WAF 误诊**——评审者出口全栈（含 curl）202 + `x-amzn-waf-action: challenge`，证明门控**按客户端栈且按出口 IP 双维成立**，「curl 恒过」仅本机出口有效（gudid 注记/test_live 提示改正；transport 双语言对 2xx 非 JSON 归一为带 body 头 + 出口排查提示的报错、挑战不重试，错误码保持 upstream_unavailable 不扩闭集；数据备选 openFDA UDI 记档）。回归 25/25（Python）+ 5/5（Node，库空 skip 2 不计）；wheel 0.1.1 干净 venv 四能力重验全过（lei/drug_name/evidence AFF 37,108/device_di Medline）。
- 九轮（Wave 1 扩容实测，2026-10-16）：**范围用户裁定**（openFDA 查询面暂缓——本地已有 FAERS/MAUDE 语料；其余全收）。三能力双栈一次落地：① `resolve kind=atc`（rxnav property 面，单数 `property.json` 勿混复数）——RxCUI 83367（atorvastatin）→ `["C10AA05"]` 真机直取；药名入参三连发（归一×2+属性×1）；空 ATC 概念诚实回「无 ATC」。② `trials`（ctgov v2 `AREA[LeadSponsorName]("AstraZeneca")+AREA[OverallStatus](RECRUITING)`）——totalCount 247 真机；至少一项准则否则 usage exit 2；TTL 7 天（状态可变）。③ `label`（dailymed v2 spls.json）——atorvastatin→NUCARE setid 5d5977a5 真机；TTL 7 天（版本可变）。**负结果**：RxNav interaction API 全下线（`/interaction/list.json`、`/interaction.json` 多组 RxCUI/ONCHigh/warfarin+aspirin 全 404）——不接入、docstring 存档。Python 32/32 离线（+7 向量：URL 片段区分 property/properties、trials 准则闸门、healthcare-only 动词）+ 真机 8/8；Node `--check` 全过 + CLI 真机三探针绿；网关 `/v1/domains` 能力表机器值 import provider 声明（TTL 不手抄）自动带三家。SDK 0.1.2（usage/能力清单/changelog 同步）。
- 十轮（Wave 2 EUDAMED 实测 + 毒账事故修复，2026-10-20）：**`resolve kind=device_eu` 双栈落地**——真机 DI `00889024163300` → `CLS®, MIS`（Zimmer Switzerland Manufacturing `CH-MF-000008793`；欧代 Biomet `NL-AR-000000422`；class-iia，on-the-market；双栈同卡同 reason）。**事故与修复**：首验 Python 侧同 DI 0 命中（Node 正常）——逐层排查（裸 urllib 直查命中→transport 建链一致→缓存账本定位）坐实 LOCALAPPDATA 缓存被上游偶发「200 整页空返」毒化（7 天 TTL 假阴性）；修法=**空页不作缓存权威**：provider 判空即弃账（`cacheDelete`/`cacheKeyFor` 原语双栈新增，键构造导出防漂移）→ noCache 重取一次 → 仍空才 not_found；Python 毒账自愈实测 + Node 投毒演练（手改好账为空账→CLI 调用即愈→账本复写好账）。**SPA 端点准入门随案立规**（4.8：三达标+一票否决+退出机制）；稳定性证据=两点观测（2026-10-17 配方册 + 2026-10-20 复核）。Python CLI 错误信封 `request_id:null` 补真值（对位 Node 双态出线）。测试：Node 离线 16/16（+cik 归一/缓存原语/闭集）+ Python 离线 50/50（+cik 三测/EUDAMED 三测含弃账重取向量）+ 真机 live 16/16（+cik/device_eu/真空集）。SDK 0.1.7（0.1.6 已被 esg/legal twin MR !69 先行合入占用，跳档）。
