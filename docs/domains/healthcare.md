# 医药与医疗器械领域数据方案

> 领域码 `healthcare` ｜ 覆盖：药品 + 医疗器械 + 医疗机构（中美两侧监管与企业名录；医院=终端买家子线，2026-10-13 用户裁定并入）
> 状态：**raw 已批量落地、staging 五源发射（医疗主档 90% 已 staging）、db 尚未入库**（2026-10-13 盘点）
> 模板：`docs/domains/_TEMPLATE.md` ｜ 调研上游：`docs/research/垂直行业高价值数据规划.md`、`docs/research/金融与医疗垂直数据深研.md`
> 合规：本文档只处理**监管事实与企业名录**；一旦涉及说明书/标签文本，先读 `docs/drug-kb-data-compliance.md`
> 字段设计参照：`docs/research/1stauthor-接口范式对标.md`（同源码的官方字段表可借用，含我们缺的 `unii`/`pharm_class_*`/`product_type`/`is_rx` 与 MeSH 规范词）
> 立：2026-10-13。

## 1. 结论先行

1. **这个领域的数据是一条时间线，不是一张名单**。临床 → 受理/审评 → 批准 → 集采/医保准入 → 商业化/召回，每个节点对应不同买家的时机窗口。我们的价值不是"药品数据库"，是**把每个节点落成可溯源的企业线索**。
2. **美国侧几乎零逆向成本**（openFDA 批量下载 + ClinicalTrials API 直出结构化），中国侧要分档硬啃（CDE 瑞数已破、NMPA 批准文号 RS6 未破、器械经营许可属 gsxt 同款模板）。**先吃透美国侧，中国侧按档位排队。**
3. **当前最大阻塞不是采集，是入库通道**：四批 staging 已发射共 64.0 万行，但 `db/leads.db` 里医疗行数仍为 0（v2.1 promote 通道只有 cninfo 一家，qualification/procurement 无 v2.1 落库分支，§12.2）。
4. **器械与医药合并为一个领域，医院线并入作终端买家子线（2026-10-13 用户裁定）**：openFDA 两侧同构、监管逻辑同构（注册/备案/召回）、买家重叠（器械经销商 = 药企渠道的镜像）；医院是药械终端买家且源重叠（CMS/卫健委两侧都出医院数据）。领域是顶层，其下分药品/器械/医院/试验/风险/关联子线（§2）——分开建领域是重复劳动。
5. **红线在此领域格外具体**：医生/患者个人数据不入库；说明书文本入库即触发备案义务（§11）。
6. **多法域分区型域（api.md §7）**：CN / US / cross 三 side 的 record_kind 集、字段集、合规框架、用户主要问题差异显著——`side` 在 search 必填，跨 side 不绕对齐天花板（FDA 行无 uscc）。详见 §2.1 法域与合规边界 + §9 对外 API 参考（healthcare-api.md）。

## 2. 领域边界与红线

| 项 | 内容 |
|---|---|
| 含 | 药品（化药/生物制品/中药的注册与批准事实）、医疗器械（510(k)/PMA/注册登记/分类）、临床试验登记、集采与准入、医疗机构与器械经营许可名录、召回与违规等负面事件 |
| 不含 | 说明书/标签正文（合规另议，见 §11）、不良事件明细（FAERS 110GB / device event 18GB，信号线非主体线，明确不收）、医生个人执业信息（红线）、患者数据 |
| 主体级红线 | 不采、不推断、不存储个人联系方式（PRD 红线，FDA/CMS/NPPES 源里都带，采集端必须剥）；不绕验证码与反爬；不采受限商业数据 |

领域是顶层概念，其下按**子线**分区。子线是归属视图，不是目录划分——采集代码仍按 `harvest/<国家>/<源>/` 落位（机制是源属性），两轴靠 qtype 前缀与源 README 领域行连接：

| 子线 | 数据 | 主要源 | 服务用例 |
|---|---|---|---|
| 药品线 | 上市批准 / 受理审评 / 集采中选 / 目录准入 | openFDA drugsfda、CDE、SMPAA | UC-H1/H2/H4 |
| 器械线 | 510(k) / PMA / 注册登记 / 经营许可 | openFDA device、市监局器械经营公示（待开垦） | UC-H1/H3 |
| 医院线（终端买家） | 执业登记许可 / 质量面 / 机构主档 | 湖北卫健委、CMS PDC | UC-H5 |
| 试验与审评线 | 临床登记 / 默示许可 / 优先审评 | ClinicalTrials.gov、CDE getCliniCalList | UC-H6 |
| 风险线（负面） | 召回 / 违规 / 取消中选资格 | openFDA enforcement、集采违规公告 | UC-H8 |
| 关联线（跨子线） | 医生↔设施边、产业链关系 | CMS affiliation、SEC EDGAR | UC-H7 |

### 2.1 法域与合规边界（多法域分区型域）

本域是 api.md §7 定义的"多法域分区型"——CN / US / cross 三 side 的 record_kind 集、字段集、合规框架、用户主要问题差异显著，URL 顶层分枝 + `side` 必填。子线（药品/器械/医院/试验/风险/关联）是**内容轴**（管什么数据），side 是**监管轴**（管什么法规下采集与出口）——两轴正交。

| side | 监管口径 | 强键 | 合规框架 | 主要用户问题 |
|---|---|---|---|---|
| `cn` | NMPA / CDE / SMPAA / 卫健委 / 药监 | uscc（中国医院无 USCC 现状如实标） | PIPL + 数据出境安全评估办法 + 说明书备案义务（不入库） | 集采准入 / 医保目录 / 国产化替代 / 出海 |
| `us` | FDA / CMS / OIG / DOJ | cik / lei / npi / ccn（无 uscc） | HIPAA + Open Payments Sunshine Act + FDA off-label 限制 | KOL 投入（OpenPayments）/ 专利排他（Orange Book）/ 510k 渠道 |
| `cross` | 跨 side 聚合推断 | — | 对齐天花板如实声明（FDA 行无 uscc 自动对齐无解） | 中国药企出海（UC-H2，**P2 不承诺自动解**） / 双信号叠加（UC-H7） |

跨 side 数据无强键互通的，**不允许通过合并键强行对齐**——`name_match_log.method` 留 `cross_jurisdiction_candidate` 候选态，供人工复核。

## 3. 主体类型与实体化规则

这个领域有五类主体，**实体化规则不同**——这张表是后面所有存储决策的前提。

| 主体 | 例 | 建 entity？ | 强键 | 说明 |
|---|---|---|---|---|
| 药械企业（MAH / 申请人 / 生产厂） | 恒瑞医药、Pfizer、BARR | **是** | `uscc`（中）/ `cik`、`lei`（美） | MAH 制度下持有人 = 责任主体，是 B2B 目标主体 |
| 器械经营/经销商 | 各市市监局公示的经营企业 | **是** | `uscc` | 与 gsxt 获证线同构，可复用模板，零新方法 |
| 医疗机构（医院/诊所/护理院） | 宜昌市传染病医院、CMS CCN 医院 | **是，但标 `subject_institution_not_company`** | `fda`/——：美国 `ccn`；中国医院**无 USCC** | 机构不是公司，不冒充企业、不写 industry=医疗了事；它是药械的**终端买家** |
| 产品 / 批件 | ANDA076191、K 号、国药准字 | **否** | — | 产品标识是事实键，**绝不作企业合并键**（同一批件可换持有人） |
| 医生 / 患者 | NPPES 个人行 | **否** | — | 红线，不入库 |

> 中国医院无 USCC、`identifiers=[]` 是**预期行为**，不是数据缺陷（湖北 1,973 行即如此）。它们靠名称 + 地址 + 许可编号对齐，L3 候选不自动合并。

## 4. 数据源清单

状态四档：未开始 / raw ✅ / staging 已发 / 已入库。分区：4.1 美国 / 4.2 中国 / 4.3-4.5 盘点·缺口·节奏 / **4.6 欧洲与英国 + 4.7 加拿大（2026-10-20 扩展，编号后置以免重排既有节——外部文档 7 处引用 §4.3-4.5）**。

### 4.1 美国侧

| 源 | 域 | 覆盖 | 接口形态 | 档位 | raw 批 / 体积 | staging | 状态 |
|---|---|---|---|---|---|---|---|
| **openFDA core** | `open.fda.gov` | drug/drugsfda（NDA/ANDA/BLA）、drug/ndc、device/510k、device/pma、device/registrationlisting | 批量 `.json.zip` | 自动档 | `2026-10-12-core` / 474MB（9 分片） | **770,198 行 qualification**（`fda_drug_approval` 25,394 · `fda_drug_ndc` 138,339 · `fda_device_510k` 176,299 · `fda_device_pma` 848 · `fda_device_listing` 429,318） | **staging 已发** |
| **openFDA UDI** | `open.fda.gov`（device/udi bulk） | **美国器械注册主档全宇宙 5,182,695 条**（GUDID 镜像：DI/品牌/GMDN/企业/premarket 关联——GUDID TLS 盾的干净替代） | 批量 `.json.zip`（52 分片） | 自动档（2026-10-16 `--set=udi` 拆单集） | `2026-10-16-udi` / 1.9GB（52 分片缺 0，D 盘临时根） | — | raw ✅ · 发射形状（518 万行 qualification vs 主档富化）**待对辩**；premarket submissions 与 510k/PMA 撞键可联 |
| **openFDA extra** | 同上 | drug/label（说明书）、device/udi | 同上 | 自动档 | `2026-10-12-extra` / 3,670.9MB（66 分片） | — | raw ✅ · **staging 待裁决**（§11） |
| **openFDA events5y** | 同上 | drug/event（FAERS）+ device/event（MAUDE）近 5 年窗口（2021Q1→，全史 110GB/18GB 的窗切；2026-10-16 用户改裁收录，原 2026-10-12 全史跳过裁定由窗口版替代） | 同上 | 自动档（`--set=events5y`，分片名自带季度过滤 + all_other 无日期尾照收） | `2026-10-16-events5y` / 82.6GB（864 片缺 0：药品 685 + 器械 179，CDN ~40 分钟收齐；D 盘临时根，E 盘回归后合并） | — | 药物警戒负面线 raw ✅ · staging 待排（§11 量级裁决后） |
| **ClinicalTrials.gov** | `clinicaltrials.gov` | 全球试验登记（含 contactsLocations 全量） | API v2 REST | 自动档 | `2026-10-12-full` / 2.8GB（606,601 studies） | — | raw ✅ |
| **CMS Provider Data Catalog** | `data.cms.gov` | 医院主档（CCN）、医生医保档案、医生↔设施关联、护理院 | DCAT 目录 CSV | 自动档 | `2026-10-12-pdc-core` 938MB + `-pdc-quality` 214MB | **5,419 行 qualification**（`us_hospital_medicare_cert`） | **staging 已发** |
| **CMS 主站 POS+HCRIS** | `data.cms.gov`（主目录，与 PDC 目录互不包含） | ①POS 设施全宇宙（QIES Hospital_and_other **44,707 家** 2026Q2 + iQIES 77,564 + CLIA 实验室 **681,059**）②医院财务成本报告 HCRIS 2011→2024 十四财年（6,109 家/年：收入/成本/Medicare-Medicaid 床日/FTE） | 主目录 DCAT → CSV（distribution 半数无 downloadURL 须过滤） | 自动档（`harvest/us/cms/harvest-main.mjs`，2026-10-16 探针验通 tmp/probe-cms-main/） | `2026-10-16-cms-main` / 462MB（17 文件缺 0，D 盘临时根） | **803,330 行 qualification**（`us_facility_medicare_enrollment` 122,271 两系 + `us_lab_clia_certification` 681,059，设施粒度） | raw ✅ staging 已发 · **美国医院线数据面就此到齐**（主档+设施+质量）；HCRIS→facility_metric/attribute_fact 待对辩 |
| **NPPES** | `download.cms.gov` | NPI 全量登记（个人 + 组织） | 月度 zip | 自动档 | `2026-10-12-nppes-v2` / 1.1GB | **1,982,130 行 qualification**（`us_npi_org_enrollment`，Entity Type=2 过滤） | **staging 已发** |
| **CMS OpenPayments** | `download.cms.gov` | 药企→医生付款 + **所有权权益**（阳光法案，近 3 项目年 + 医生档案） | 门户 bundle 挖清单 → 静态 zip | 自动档 | `2026-10-13-openpayments` / 3.30GB（4 件） | **8,358 行 qualification**（3 年×3 file_type：`us_openpayments_general_annual` 6,257 + `us_openpayments_research_annual` 1,758 + `us_openpayments_ownership_annual` 343） | **staging 已发**（公司侧聚合，个人明细留 raw） |
| **FDA Orange Book** | `www.fda.gov` | 批准药品 + 专利 + 排他期（月度数据件） | 页面 → /media/ zip | 自动档 | `2026-10-13-ob` / 1.0MB | **73,464 行 qualification**（`us_ob_product` 48,761 + `us_ob_patent` 22,303 + `us_ob_exclusivity` 2,400） | **staging 已发** |
| **Medicare 药品支出** | `data.cms.gov` | Part B/D 单药年支出/均价/用量（年度 + 季度） | 主目录 DCAT → CSV | 自动档 | `2026-10-13-drugspend` / 35MB（4 CSV） | — | raw ✅ |
| **FDA 检查+执法** | `datadashboard.fda.gov` | 检查分类（33 万行 FY09-27）/ 检查引证 28 万 / 483 索引 / 警告信等执法 17.8 万 | **Qlik 引擎 WS 导出**（无静态件） | 自动档 | `2026-10-13-inspections` / 141MB（4 CSV） | — | raw ✅ · risk 面对辩前置 |
| **SEC EDGAR** | `www.sec.gov` | 药企 10-K/招股书管线与合作方点名 | 已有管道 | 自动档 | 已建 | 已入库 | ✅ 复用 |

### 4.2 中国侧

| 源 | 域 | 覆盖 | 接口形态 | 档位 | raw 批 / 体积 | staging | 状态 |
|---|---|---|---|---|---|---|---|
| **SMPAA 国家集采** | `www.smpaa.cn` | 国家组织药品集中带量采购中选结果 | 静态列表 + 附件 PDF | 自动档 | `2026-10-12-gjsdcg` / 4.5MB（3 频道 40 公告 + 17 附件） | **1,055 行 procurement** | **staging 已发** |
| **湖北卫健委** | `wjw.hubei.gov.cn` | 医疗机构设置审批与执业登记公示（487 期全历史） | 静态 HTML 表格 | 自动档 | `2026-10-12-spgs` / 28MB | **1,973 行 qualification**（`cn_hospital_practice_license`） | **staging 已发** |
 |  **CDE 药审中心**  |  `www.cde.org.cn`  |  受理品种、临床默示许可、上市药品、优先审评、突破性治疗、附条件批准  |  页内 XHR（瑞数 RS，CDP 过盾）  |  **CDP 档**  | `2026-10-12-cde`（approval 线 **6,869,042 条 / 252,450 页，2026-10-16 用户暂停**——E 盘取走备份，账本在断点处、重跑自动续传；postmarket 已齐） | **26,767 行 qualification**（clinical-mosl 24,667 + priority-1 13 + priority-2 1,910 + ftjpz 177） | raw ✅ · **staging 4 端点已发**（approval/postmarket 暂缓，§5.6-B） | 
| **国家医保局药品目录** | `www.nhsa.gov.cn` | NRDL 2025（3,253 种+饮片 892）+ 商保创新药目录 + 2000-2025 汇编 | art 页附件（链接文字映射名） | 自动档 | `2026-10-13-nrdl` / 2.8MB（3 PDF） | — | raw ✅ · 目录解析待 pymupdf |
| **NMPA 药品质量公告** | `www.nmpa.gov.cn` | 国家抽检不符合规定批次通告（161 期全档，2005→2026） | 静态列表 + docx 明细 | 自动档 | `2026-10-13-quality` / 12MB（161 期 190 附件） | — | raw ✅ · risk 面对辩前置 |
| **NMPA 器械抽检通告** | `www.nmpa.gov.cn` | 国家医疗器械监督抽检结果（155 期） | 静态列表 + doc 明细 | 自动档 | `2026-10-13-quality-dev` / 24MB（155 期 190 附件） | — | raw ✅ · 与药品线同采集器 `--kind=device` |
| **湖北省局生产许可** | `mpa.hubei.gov.cn` | 《药品生产许可证》核发/变更/注销（68 期，2024-01 起） | JSON 全量账本 + xlsx | 自动档 | `2026-10-13-drugprod-hubei` / 7.9MB | **1,505 行 qualification**（`cn_drug_production_license`，有效 130/变更 1,372/注销 3，USCC 100%） | **staging 已发**（§5.6-J） |
| **湖北省局器械生产许可** | `mpa.hubei.gov.cn` | 医疗器械生产许可信息/注销公告（59 期） | 同上 `--kind=device` | 自动档 | `2026-10-13-devprod-hubei` / 6.6MB | **1,296 行 qualification**（`cn_device_production_license`，有效 1,257/注销 39） | **staging 已发**（器械表无 USCC 列，promote 按名称对齐） |
| **NMPA 批件发布** | `www.nmpa.gov.cn`（zwfw 政务服务区） | 药品批准证明文件送达事件流（受理号+申请人+**批准文号**+批准日期，2007→2026 全档 ~3,207 篇）+ 器械同构（注册证编号，目标 11,081 篇）+ 通知件/终止注册等负信号 | 静态列表 + 文章内嵌表 | 自动档（**零盾**，2026-10-15 探针发现，`harvest/cn/nmpa-approval/`） | 药品 `2026-10-15-approval` / 176MB（3,207 篇缺 0）✅；器械 `2026-10-15-approval-dev` / 3,428 篇入账、**暂停待续**（阿里 WAF 限流：批量 ~200 请求/5min 触发→403/412 挑战，收割器已加 403 退避+200 桩验尸+列表账本跳过；剩 ~7,653 篇解封后续传） | — | raw ✅（药品）· staging 待排（批准级 facts——受理号/批准文号键，§5 词表待立 qtype） |
| **CDR-ADR 信息通报** | `www.cdr-adr.org.cn` | 《药品不良反应信息通报》第 1→77 期全档 43 篇（2001 起，每期点名药品+风险+病例统计表内嵌） | 静态列表 + 文章内嵌表 | 自动档（零盾，2026-10-16 探针验通，`harvest/cn/cdr-adr/`） | `2026-10-16-bulletin` / 43 篇缺 0（D 盘临时根） | **45 行 qualification**（`cn_drug_adr_bulletin`，product 粒度负面信号） | raw ✅ staging 已发 · 药物警戒策展负面线 · 期 1-16/18-35 老期不在站内列表 |
| **卫健委医政司** | `www.nhc.gov.cn/yzygj` | 政策文件 + 工作动态全量公告（**名单类主产地**：重点专科/评审名单/指导组成员——医院名录附件 PDF/Excel） | 栏目 `/search/<channelId>` JSON 页内 XHR + 文章页**导航**（瑞数 token 分家）；附件 `/files/*` 不设防走 curl | **CDP 档**（2026-10-16 用户立项，`harvest/cn/nhc-yzygj/`，CDE 模板） | `2026-10-16-nhc-yzygj`：**政策文件 1,378/1,380 + 工作动态 911/913（99.8%）**，附件 1,100+（~1GB 真 PDF/Excel），manifest 1,114 条（D 盘临时根） | **12,739 行 qualification**（两 qtype：`cn_hospital_national_program` 6,062（17 件国家级名单/试点成员）+ `cn_hospital_county_support` 6,677（5 件帮扶关系 2016→十五五，fact.partner_hospital=支援方；十五五坐标重建 2,126 对=线性法 2×）；省份闭集规范化；机构主体无强键按名称+省份对齐） | **staging 已发**（`2026-10-16-nhc-yzygj-rosters-v21`）；正文内嵌表名单（器官移植/集团试点城市/疼痛试点）须 CDP 回补全文后再发；zgcx 全国医疗机构查询=点选验证码门控（creditchina 同判，非批量） |
| **NMPA 批准文号库（app1）** | `app1.nmpa.gov.cn` | 可检索批准文号快照目录（存量全库） | XHR（签名） | **RS6 盾（P2）** | — | — | 裁决更新（2026-10-15）：零盾批件事件流已覆盖**事件面**；app1 只剩「快照目录」价值，破盾降级为可选项，采购比价（摩熵等）仍开放 |
| **器械/药品经营许可公示（苏州单点）** | `yahgs.scjgj.suzhou.gov.cn`（市监局查询平台） | 六类目全量：三类器械经营许可 + 二类备案 + 一类生产/产品备案 + 网络销售告知 + **药品经营许可证**（许可证号/企业名/法定代表人/经营方式/经营范围/发证日期/状态/有效期） | 列表翻页 + 详情 label-value 表格，**零盾** | 自动档（2026-10-16 探针验通 `tmp/probe-device-dist/`，`harvest/cn/suzhou-scjgj/`） | `2026-10-19-suzhou-scjgj`：**37,334 条全收零失败**（去重企业 15,201 家；51 类 13,826 + 52 类 4,923 + 55 类 12,163 + 56 类 4,520 + 62 类 1,076 + 71 类 826），manifest 11 条（D 盘临时根） | **37,334 行 qualification**（六 qtype：trade_filing 13,826 · trade_license 4,923 · product_filing 12,163 · ecomm_filing 4,520 · prod_filing 1,076 · drug_trade 826；56 类 4,520 行带 USCC 强键，余 uscc_missing=真实缺失 promote 按名称对齐） | **staging 已发**（`2026-10-19-suzhou-scjgj-v21`）；**不逐省复制**（2026-10-19 用户裁定：每省一源代价过大，苏州作单点样本，同省级医院线裁法） |
| **药物临床试验登记平台** | `chinadrugtrials.org.cn` | 中国临床试验登记 | 待测 | 待测 | — | — | 未开始 |
| **基药目录** | 卫健委 | 目录与准入（医保目录已由 nhsa 源覆盖） | 页面/文件 | 待测 | — | — | 未开始 |
| **商业 API（摩熵/无码/药智）** | — | 批准文号整合、集采批次、注销状态 | 付费 REST | **付费档（L2）** | — | — | 未启用（定位见 §10） |

> **CDE 4 端点已发、2 端点暂缓**（2026-10-14 落码）：**已发**（qtype 见 §5.2 状态行）：① `getCliniCalList`（临床默示许可，2.5 万行，60 工作日默示许可属批准级事实，带 `companys` + 适应症）→ `cde_clinical_trial_implied_license` 24,667 行；② `getPriorityApprovalList`（优先审评，noticeType 1/2）→ `cde_priority_review` 1,923 行；③ `getFtjpzqdList`（附条件批准）→ `cde_conditional_approval` 177 行。**暂缓**（不是偷懒）：`getApprovalList`（受理品种）**无企业字段**——只有药品名/受理号/日期，是产品级受理而非批准，发出来就是无主事实；`getPostMarketList` 带 `companys` 但行是补充申请/再注册的受理，当资质发会虚增；`getBreakthroughCureList`（突破性治疗）raw 端点 0 条。

### 4.3 raw 数据集盘点（数据集粒度，2026-10-13 实测）

上两表是**源接入视图**；本表降到**数据集粒度**——staging 设计以本表为底稿。眼见为实：每个数据集都有切片样本在 **`docs/domains/samples/healthcare/`（git 版，15 件约 1.2MB，随仓库走；company / esg-legal 两域同款样本包见同目录）**——个人联系方式零入库（NPPES/CMS person 级只进表头、CT 样本 phone/email/fax 置 null），带值全量行在 raw（E 盘数据根）。索引与脱敏规则见包内 README。

**美国侧**

| 数据集 | 记录数 | 键/锚 | staging 归属 |
|---|---|---|---|
| openFDA drug/drugsfda | 约 2.9 万 | `application_number` | 已发 qualification（25,394 行） |
| openFDA drug/ndc | 约 13.8 万 | ndc 产品码 | 已发（138,339 行，labeler 目录） |
| openFDA drug/enforcement | 约 1.8 万 | 召回事件 | 负面线，未发 |
| openFDA device/510k | 约 17.6 万 | `k_number` | 已发（176,299 行） |
| openFDA device/pma | 约 5.7 万 | `pma_number` | 已发（848 行原始 PMA） |
| openFDA device/registrationlisting | 约 33.6 万 | `fei_number`（**设施键**）+ registration_number | 已发（429,318 行，登记×产品拆行） |
| openFDA device/classification | 约 0.7 万 | product_code | 字典 |
| openFDA device/enforcement | 约 4 万 | 召回事件 | 负面线，未发 |
| openFDA drug/event（events5y 窗） | 8,090,105（2021Q1→窗内） | `safety_report_id` + openfda.brand_name/manufacturer | raw ✅（2026-10-16-events5y 缺 0），负面线，未发 |
| openFDA device/event（events5y 窗） | 15,753,270（窗内） | `mdr_report_key` + brand_name/manufacturer_d | 同上 |
| CDR-ADR 信息通报 | 43 篇（第 1→77 期） | 期号 + 药品名 + 风险类型 | raw ✅，负面线，未发 |
| openFDA drug/label（extra 14 分片） | — | setid（openfda 结构挂厂家） | 合规裁决中（§11），不入库 |
| openFDA device/udi（extra 52 分片） | — | di | 待裁决 |
| ClinicalTrials.gov studies | **606,601**（607 页 ×1000） | `nct_id`；sponsor 建企业实体 / locations[].facility 建机构候选 | **P1 待发**（个人联系人列剥除） |
| CMS Hospital General Information | 5,419 | `ccn`（6 位） | 已发 qualification（5,419 行，§5.6-D） |
| CMS DAC_NationalDownloadableFile | 3,388,628 | `npi`（个人地址电话列剥除） | 待发（关联线） |
| CMS Facility Affiliation | 2,254,034 | npi × ccn + 起止期 | 关系边，待发 |
| CMS NH_ProviderInfo（护理院） | 14,690 | federal_provider_number | 待发 |
| CMS Hospice / IRF / LTCH / Birthing | 6,669 / 1,222 / 311 / 2,263 | ccn | 机构面补全 |
| CMS quality 面 8 文件 | 约 83.1 万 | ccn × 度量 | 与主档联查，暂不单独发射 |
| NPPES 主表 npidata | 9,852,181 行（解压 11.8GB） | `npi`；Entity Type=2 组织行 | 已发（1,982,130 行，§5.6-E） |
| NPPES 副表 othername / endpoint / pl | 50 / 127 / 122 MB | npi | 补充面 |

**中国侧**

| 数据集 | 记录数 | 键/锚 | staging 归属 |
|---|---|---|---|
| SMPAA 公告页 43 + 附件 PDF 17 | — | 采购编号 GY-YD2026-N | 已发 procurement（1,055 行） |
| 湖北卫健委期次页 487 期 | — | 期次号 | 已发 qualification（1,973 行） |
| CDE getApprovalList（受理品种） | 25,000+ 页 ×36 条 ≈ **90 万**（续采中） | acceptid；**无企业字段** | 暂缓（无主事实） |
| CDE getPostMarketList（上市药品） | 21 页 | companys（行=补充/再注册受理） | 暂缓（当资质发会虚增） |
| CDE getCliniCalList（临床默示许可） | 约 2.5 万 | companys + 适应症（按 `/;` 拆行） | **P1 首选发射** |

**欧洲与英国侧（2026-10-20 起）**

| 数据集 | 记录数 | 键/锚 | staging 归属 |
|---|---|---|---|
| EMA medicines-output 主件 | 2,754 品种 | medicine/product 号；MAH 持证人企业 | 待发（品种×MAH qualification，三法域批准面补欧） |
| EMA 12 辅件族（post-auth/孤儿药/PIP/PSUSA/EPAR/DHPC 等） | 各件 meta.total_records 自证 | 同上 | 待发 |
| CQC directory zip | 57,110 地点 × 37,144 provider | location/provider ID（24,800 Limited 可联 Companies House 公司号） | 待发（机构 qualification + 注册状态） |
| NHS ODS organisations | ~70,000（Active+Inactive 双态） | OrgId（ORD 主键） | 待发（机构 qualification；Rels 沿革边须逐 OrgId 详情，未采） |

**加拿大侧（2026-10-20 起）**

| 数据集 | 记录数 | 键/锚 | staging 归属 |
|---|---|---|---|
| DPD allfiles（drug/comp/status…） | DIN 级全量+5,253 公司 | DRUG_DIN 8 位强产品键；COMPANY_CODE 源内键（zip 内闭环） | 待发（`ca_dpd_din_owner` qualification 候选，qtype 扩批随发射对辩） |
| MDALL company/device/deviceidentifier | 7,677 公司+156,408 行（35,909 执照） | company_id 源内键；original_licence_no 强执照键 | 待发（`ca_mdall_device_licence` qualification 候选） |
| MDALL licence-link（limh 挂接） | 35,909 边 | licence_no × Company ID（直 join company 主档） | 关系边（licence→company），随两 qtype 批同发 |

### 4.4 高价值缺口清单（中美，2026-10-13 评）

§4.1-4.3 是**已收/已列**的；本节回答「还有什么值钱的没收」。四判据打分（可采 / 强标识 / 长链路 / 买单方），分 Tier：**Tier 1 = 建议下一批就开垦**（自动档零盾或模板可复用），Tier 2 = 探针验证后定，Tier 3 = 记录在案暂缓。

**美国侧缺口**

| 数据集 | 源 / 形态 | 回答什么（判据亮点） | Tier |
|---|---|---|---|
| **CMS OpenPayments**（阳光法案） | `data.cms.gov` 年度 CSV（约 1,300 万行/年，GB 级） | 医生收付款 + **所有权/投资权益申报** → 药企 KOL 投入强度、合规风险信号。**公司侧聚合发射**（subject=付款企业），个人明细留 raw——红线内可做。四判据全满 | **1** |
| **FDA Orange Book 数据文件** | `fda.gov` 月度下载件（MB 级） | 专利到期 + 排他期 + Paragraph IV 挑战 → 仿制药入场时机（专利悬崖日历）。强标识（专利号/use code）、长链路 | **1** |
| **CMS Part B/D Drug Spending** | `data.cms.gov` 年度 CSV（小） | 单药 Medicare 年支出/均价/用量 → 市场规模分层，直接喂 UC-H1 排序 | **1** |
| **FDA 检查分类 + 警告信** | Datamart 导出 CSV / fda.gov 页面 | 设施检查 OAI/VAI/NAI、483 与警告信 → 美国风险线（UC-H8 美国半边），量小易收 | **1** |
| HRSA 340B 覆盖机构名录 | web 列表 | 340B 折扣采购机构 → 医院终端买家子集——**2026-10-16 二次裁决（终）：CDP 通道实测被拒。curl 200/35KB 可过，但真 Chrome（含改 UA）被 Akamai 边缘 Access Denied（errors.edgesuite.net 引用号坐实），Blazor UI 驱动无从谈起；且美国医院线已由 POS+HCRIS 到齐，340B 只是「折扣计划参与」子集状态标记，边际价值低**。放弃（RS 340bpvp 死、HRSA DW 零数据集维持旧证） | 2→**放弃**（探针 tmp/probe-nhc-hospital/） |
| FDA Purple Book | 数据文件/页面 | 生物制品排他期 → 生物类似药时机 | 2 · **raw ✅**（2026-10-14 批 `purplebooksearch.fda.gov/2026-10-14-pb`：2026-09 月度全库 476KB，通道=downloads 目录页挖 accessdata CSV） |
| NIH RePORTER | 免费 API | 研发资金流（企业↔高校↔PI）→ 关联线美国半边 | 2 · **raw ✅ 重采收官**（批 `api.reporter.nih.gov/2026-10-15-reporter` 8.1GB：FY2015-2025 836,641 行含 abstract，首行断言+账本+行数三面终验全绿；10-14 批全 `{}` 空壳作废留档；`include_fields` 服务端坏死为根因，撤参修复 3fc075c；SBIR/STTR 是企业实体富矿，待发射期切分） |
| Medicaid 药品利用 | `medicaid.gov` CSV | 州级药量/回扣——与 Medicare B/D 重叠 | 3 |
| DEA ARCOS（管制药品流通） | 诉讼披露件，非 L1 | 阿片类分销——**公开通道不存在，放弃并记录** | — |

**中国侧缺口**

| 数据集 | 源 / 形态 | 回答什么（判据亮点） | Tier |
|---|---|---|---|
| **省局药品生产许可公示（B/C 证）** | 各省药监局静态公示页 | MAH 制度下 B 证=持有人、C 证=**受托生产企业** → CDMO 客户名单与代工关系（关联线/UC-H7）。公示多带 USCC，湖北 wjw 同款模板可复用 | **1** |
| **医保目录（NRDL）+ 基药目录** | 医保局/卫健委年度文件（极小） | 目录内外 → 准入分层与销量天花板，与 CDE/集采数据按通用名联查。性价比最高的一个 | **1** |
| **NMPA 质量公告 / 召回公告 / 行政处罚公示** | NMPA + 省局公示页 | 不合格品种与企业 → 中国负面线（UC-H8 中国半边）。当前负面线在中国侧完全空白 | **1** |
| 省际联盟集采（广东联盟等） | 各联盟平台 | 国采之外的采购量覆盖（约半数品种走联盟/省级） | 2 |
| 定点医药机构名单 | 各级医保局 | 医保定点终端买家名录补全（湖北执业许可之外的第二机构源）——**2026-10-16 探针裁决：无批量口**。`fuwu.nhsa.gov.cn` 为 SPA 壳（410B 重定向 nationalHallSt/#/home，hash 路由+会话查询 API），按地区/名称逐个查询；国家级医院名录公开批量通道不存在，医院线实际路线=省级执业许可公示（2026-10-15 省级暂停裁定下挂起） | 2→挂起 |
| 国家卫健委医院质量名单（临床重点专科/三级医院国考/区域医疗中心/全国医疗机构名录） | `www.nhc.gov.cn` | UC-H5 医院质量面国家级名单——**2026-10-16 探针裁决（两段）：①本站瑞数盾 412（3723B 挑战页实测），gov.cn 政策库不收录名单类文件（`zhengcelibrary_bm` 全文/标题双查 0 实质命中）；②同日用户批准 CDP 立项，三通道复探——文章/列表页确系瑞数 412，但文章附件 `/files/*.pdf` 不设防（curl 200 实测）、栏目列表有 `/search/<channelId>` JSON 接口（页内 XHR 可走）、zgcx.nhc.gov.cn 全国医疗机构查询是**点选验证码门控**（省份+名称≥4字+顺序点字，creditchina 同判非批量通道）**。收割器已立（`harvest/cn/nhc-yzygj/`，医政司两栏目全量公告+名单附件，见 §4 行）；国考成绩官方本就不公布完整名单（分级下达+聚合统计公开）；医院线全量名录仍以省级路线为唯一口径（挂起中） | 2→**CDP 已立项落地**（名单面）/ zgcx 非批量（探针 tmp/probe-nhc-hospital/） |
| 各省药械挂网价 | 省采购平台 | 价格情报——多平台带盾，碎片化 | 3 |
| NMPA 批准文号 | 已列 §4.2（2026-10-15 裁决更新：**零盾批件发布事件流已开垦**，覆盖批准级事件面；app1 RS6 库降级为快照目录可选项） | 批准级 facts 缺口已由 `cn/nmpa-approval` 补上 | — |
| chinadrugtrials.org.cn | 已列 §4.2 | CDE `getCliniCalList` 已覆盖主体，除非发现字段缺口**不再单开** | 3 |

**Tier 1 汇总（7 件）**：美国 4 件全是 `data.cms.gov`/`fda.gov` 自动档零盾（OpenPayments 是体积大头，预计新增 raw 2-4GB）；中国 3 件里 2 件是公示页爬虫（生产许可、质量公告——模板复用湖北 wjw），1 件是目录文件直下。全部 L1 免费，无一需要破盾。**2026-10-13 用户裁定：Tier-1 七件定为 raw 层下一批目标，逐个开垦（P2-11）**，逐源更新频率见 §4.5。
> **进展（2026-10-13 当日）：7/7 全收**——OpenPayments（3.30GB，近 3 年+档案，用户裁定年窗口 3）、Orange Book、Medicare 药品支出、医保目录、**FDA 检查+执法（Qlik 引擎通道破壳：app.txt 挖 GUID → WS 匿名会话 → `ExportData` CSV_C 导出，四件 141MB）**、**NMPA 质量公告**（161 期全档 2005→2026，12MB）、**湖北省局生产许可**（68 期 xlsx 含 USCC+分类码，B 证=CDMO 关联，7.9MB）。七源 due 标记全部接入 `due.mjs` 巡检（医疗线 24 行）。

### 4.5 更新节奏（逐源刷新策略，due 巡检已接）

raw 不是收一次就完——每个源登记**刷新形态 + 频率**，README 埋 `<!-- due: … -->` 标记，`node harvest/shared/due.mjs --due` 一条命令巡检到期源。三种刷新形态：**滚动全量**（源全量替换，开新日期批名，跨批 diff 得增量）、**追加流**（页/期递增，同批续采）、**快照登记**（年度目录/名单，出一版收一版）。

| 源（域） | 形态 | 频率 | 新批名 | due 标记 |
|---|---|---|---|---|
| openFDA core（`open.fda.gov`） | 滚动全量 | **weekly**（官方周五更） | `<日期>-core` | ✅ 已埋 |
| openFDA extra（label/udi） | 滚动全量 | **monthly**（3.7GB，周拉不划算） | `<日期>-extra` | ✅ 已埋 |
| ClinicalTrials.gov | 滚动全量 | **monthly**（API 近实时，全量 2.8GB 月拉够用） | `<日期>-full` | ✅ 已埋 |
| CMS PDC core（`data.cms.gov`） | 滚动全量 | **monthly** | `<日期>-pdc-core` | ✅ 已埋 |
| CMS PDC quality | 滚动全量 | **quarterly** | `<日期>-pdc-quality` | ✅ 已埋 |
| NPPES（`download.cms.gov`） | 滚动全量 | **monthly**（官方月度分发件） | `<日期>-nppes-v2` | ✅ 已埋 |
| CDE（`www.cde.org.cn`） | 追加流 | **monthly**（CDP 过盾成本高，月频增量续采） | `<日期>-cde` 续 | ✅ 已埋 |
| SMPAA 集采（`www.smpaa.cn`） | 追加流 | **weekly**（扫列表页极便宜，新批次不定期） | `<日期>-gjsdcg` | ✅ 已埋 |
| 湖北卫健委 | 追加流 | **weekly**（公示期次滚动） | `<日期>-spgs` | ✅ 已埋 |
| OpenPayments（Tier-1 新） | 滚动全量 | **quarterly**（官方月刷全年文件，GB 级季拉平衡） | `<日期>-openpayments` | ✅ 已埋 |
| Orange Book（Tier-1 新） | 快照登记 | **monthly** | `<日期>-ob` | ✅ 已埋 |
| Medicare B/D 药品支出（Tier-1 新） | 快照登记 | **yearly**（年度文件，季查修订） | `<日期>-drugspend` | ✅ 已埋 |
| FDA 检查/警告信（Tier-1 新） | 快照登记 | **quarterly** | `<日期>-inspections` | ✅ 已埋 |
| 医保目录/基药目录（Tier-1 新） | 快照登记 | **yearly**（NRDL 年度谈判调整） | `<日期>-nrdl` | ✅ 已埋（基药目录源未开） |
| NMPA 质量公告（Tier-1 新） | 追加流 | **monthly**（不定期出期） | `<日期>-quality` | ✅ 已埋 |
| NMPA 器械抽检（同源 --kind） | 追加流 | **monthly** | `<日期>-quality-dev` | ✅ 已埋 |
| 省局药品生产许可（Tier-1 新） | 追加流 | **monthly**（试点省=湖北已通，扩省再议） | `<日期>-drugprod-<省>` | ✅ 已埋（hubei） |
| 省局器械生产许可（同源 --kind） | 追加流 | **monthly** | `<日期>-devprod-<省>` | ✅ 已埋（hubei） |
| EMA 件族（§4.6 欧英新） | 滚动全量 | **weekly**（官方日双更，周拉足够） | `<日期>-ema-json` | ✅ 已埋 |
| CQC directory（§4.6 欧英新） | 滚动全量 | **monthly**（官方月更 zip） | `<日期>-cqc-directory` | ✅ 已埋 |
| NHS ODS 枚举（§4.6 欧英新） | 滚动全量 | **monthly**（组织登记变更缓，月镜像够用） | `<日期>-nhs-ods-enum` | ✅ 已埋 |
| HC DPD zip+面（§4.7 加新） | 滚动全量 | **quarterly**（件族低频更，CKAN LM 2025-05） | `<日期>-dpd` | ✅ 已埋 |
| MDALL 三面（§4.7 加新） | 滚动全量 | **quarterly** | `<日期>-mdall-faces` | ✅ 已埋 |

> 频率是**重拉下限**不是承诺：`due.mjs` 只提醒到期，跑不跑看 P0/P1 优先级。调整频率改 README 标记一行即可，§4.5 表随动。

### 4.6 欧洲与英国侧（2026-10-20 扩展）

域扩展第一批（H1）。立场=**下载数据主运动**（2026-10-20 对辩裁定：bulk/API 镜像入 raw，live 封装是例外须三达标）；三源全 keyless 自动档零盾。EUDAMED（EU 器械，唯一 live 候选）未开垦，H3 候选。

| 源 | 域 | 覆盖 | 接口形态 | 档位 | raw 批 / 体积 | staging | 状态 |
|---|---|---|---|---|---|---|---|
| **EMA 审批面** | `www.ema.europa.eu` | 欧盟集中审评药品全量（主件 2,754 品种 × MAH）+ 上市后授权/孤儿药/PIP/PSUSA/EPAR 文档/DHPC/转介 13 件族 | 静态 JSON 报告件族（日双更原地更新；data.ema API 双出口 reset 死勿走） | 自动档 | `<日期>-ema-json` / 112MB（13 件；documents 三件族占 92MB） | — | raw ✅（2026-10-20 首收） |
| **CQC 目录** | `www.cqc.org.uk` | 英格兰社会照护/独立医院注册全目录（57,110 地点 × 37,144 provider，24,800 Limited 可联 Companies House） | 发现页 → 月更 zip 直链（公共 API 已退役 403，zip 是唯一正门） | 自动档 | `<日期>-cqc-directory` / 4.4MB | — | raw ✅（2026-10-20 首收） |
| **NHS ODS** | `directory.spineservices.nhs.uk` | NHS 组织登记全档（~7 万组织，Active+Inactive；trust/ICB/GP practice 等） | ORD 2.0 REST 枚举（Limit 1000 硬顶，Offset 翻页；**API 全量镜像**） | 自动档 | `<日期>-nhs-ods-enum` / ~20MB（~74 页） | — | raw ✅（2026-10-20 首收）；逐 OrgId 详情（沿革边）未采 |

后续候选（未开垦）：EUDAMED 器械全量镜像 + `resolve kind=device_eu` live 候选（须过 SPA 端点稳定性验收门）、FAERS bulk 换出口（H3）。

### 4.7 加拿大侧（2026-10-20 扩展）

域扩展第二批（H2）。同裁定：下载数据主运动；DPD zip 全关系件+MDALL API 全量镜像归 raw，mdall-limh 查询面**只作收割期挂接批处理**（一次性），绝不做 live provider（爬页面=一票否决）。

| 源 | 域 | 覆盖 | 接口形态 | 档位 | raw 批 / 体积 | staging | 状态 |
|---|---|---|---|---|---|---|---|
| **HC DPD** | `open.canada.ca` + `health-products.canada.ca` | 加拿大药品全关系件（11 成员 quoted-CSV：DIN 级 drug+公司主档 comp **5,253 家** DIN_OWNER+status 状态史 1951 起+码表族；**DIN→公司 zip 内一次闭环**） | CKAN 静态 zip 直链 + 免 key API 双面（company/drugproduct 裸数组） | 自动档 | `<日期>-dpd-zip` / 1.4MB + `<日期>-dpd-faces` | — | raw ✅（2026-10-20 首收）；CKAN package_show 二连问触 F5 WAF——采集器只走静态 URL 免疫 |
| **HC MDALL** | `health-products.canada.ca` | 加拿大器械面：company **7,677 家**（**CN 533 家在册**——出海画像独占面）+ device active **156,408 行 / 35,909 张执照**（生命周期全列）+ archived 22.8MB + DI 码 423MB 逐型号 | 免 key API 三面+DI 面裸数组一发全量 | 自动档 | `<日期>-mdall-faces` / 448.5MB（4 件） | — | raw ✅（2026-10-20 首收）；三面无公司列→挂接走 limh 查询面 |
| **MDALL 执照挂接** | 同上（mdall-limh 查询面） | 35,909 张执照→Company ID 关系边（结果页 Manufacturer 块） | prepareSearch 铸 `_csrf`→POST option=4 逐执照（**收割期一次性批处理，非 live**） | 批处理档 | `<日期>-mdall-licence-link` / 35,909 件 | — | 2026-10-20 全量批处理**跑中**（36/min，token 复用生效，断点续跑兜底） |

## 5. 事实模型（怎么存）

### 5.1 rec_type 归属

| 事实 | rec_type | 现状 |
|---|---|---|
| FDA 药品批准 / 器械 510(k) / PMA | `qualification`（复用） | **已跑通**，零 schema 变更 |
| FDA NDC 目录 / 器械注册与上市登记 / Medicare 医院主档 / NPPES 组织登记 / **OpenPayments 公司年度聚合** | `qualification`（复用） | **已跑通**（770,198 + 5,419 + 1,982,130 + 8,358 = 2,766,105 行） |
| 集采中选 | `procurement`（复用） | **已跑通** |
| 医院执业登记许可 | `qualification`（复用） | **已跑通** |
| 器械注册与上市登记（device/registrationlisting，33.6 万行） | `qualification`（复用） | **已发**（429,318 行，登记×产品拆行） |
| 召回 / 违规 / 取消中选资格（负面） | **待裁决**：`risk_event`（新）或用 `qualification` + `status` 区分 | **不要用默认 status='有效'** |
| 临床试验 | **待立** `clinical_trial`（新 rec_type，走对辩） | 未发 |
| 审评里程碑（优先审评/突破性治疗/附条件批准） | `qualification` 可承载；产品级批准事实待立 `product_registration` | 未发 |

> 起步口径已裁决：全部复用既有 `qualification`/`procurement`，**不擅立新 rec_type**。新 rec_type 属 closed vocabulary 变更，须走对辩。

### 5.2 受控词表（领域命名空间）

领域 `qtype` 一律带前缀，防与通用资质（专精特新/小巨人）串味。**极性列是关键**。

| qtype | 语义 | 极性 | 状态 |
|---|---|---|---|
| `fda_drug_approval` | FDA 药品上市批准（NDA/ANDA/BLA） | 正面 | 已用（25,394） |
| `fda_drug_ndc` | FDA NDC 目录（labeler 申报产品） | 正面 | 已用（138,339） |
| `fda_device_510k` | 器械上市前通告清决 | 正面 | 已用（176,299） |
| `fda_device_pma` | 器械上市前批准（III 类） | 正面 | 已用（848） |
| `fda_device_listing` | 器械企业注册与上市登记 | 正面 | 已用（429,318） |
| `fda_drug_recall` / `fda_device_recall` | 召回 | **负面** | 待立 |
| `cde_clinical_trial_implied_license` | 临床默示许可 | 正面 | 已用（24,667） |
| `cde_priority_review` | 优先审评（拟公示/正式公示，noticeType 1/2） | 正面 | 已用（1,923） |
| `cde_conditional_approval` | 附条件批准（getFtjpzqdList） | 正面 | 已用（177） |
| `cde_breakthrough` | 突破性治疗 | 正面 | 待立（raw 端点 0 行） |
| `us_hospital_medicare_cert` | 美国 Medicare 认证医院主档（CMS PDC） | 正面（机构） | 已用（5,419，§5.6-D） |
| `us_facility_medicare_enrollment` | Medicare 登记设施全宇宙（CMS POS：QIES H&O + iQIES，hospice/HHA 面互补） | 正面（**设施**） | 已用（122,271） |
| `us_lab_clia_certification` | CLIA 实验室认证（含挂靠医院 CCN 联结边 264,456） | 正面（**设施**） | 已用（681,059） |
| `cn_drug_adr_bulletin` | CDR《药品不良反应信息通报》药品级负面信号（期号+药品+风险类别+病例三计数） | **负面**（**药品**） | 已用（45，期 17+36→77） |
| `ct_study` | ClinicalTrials.gov 试验发起（起步复用 qualification） | 正面 | 待立（§5.6-C，随 clinical_trial 对辩） |
| `cn_hospital_practice_license` | 医疗机构执业登记许可 | 正面（机构） | 已用（2,272） |
| `cn_hospital_grade` | 医院等级评审等次资质 | 正面（机构） | 已用（export.mjs 机构轴在列；行数待盘点批核对） |
| `cn_hospital_national_program` | 国家级医院名单/试点成员资格（医政司公告附件：日间手术/分娩镇痛/千县工程/监测点/旗舰等） | 正面（机构） | 已用（6,062，17 件名单） |
| `cn_hospital_county_support` | 三级医院对口帮扶县级医院受援资格（fact.partner_hospital=支援方+partner_province） | 正面（机构关系） | 已用（6,677，5 件关系表 2016→十五五） |
| `cn_drug_production_license` | 药品生产许可证（省局核发/变更/注销） | 正面 | 已用（1,505，§5.6-J） |
| `cn_device_production_license` | 医疗器械生产许可（省局信息公告/注销） | 正面 | 已用（1,296，§5.6-J） |
| `cn_medical_device_trade_license` | 医疗器械经营许可 | 正面 | 已用（4,923，苏州 52 类） |
| `cn_medical_device_trade_filing` | 二类医疗器械经营备案 | 正面 | 已用（13,826，苏州 51 类） |
| `cn_medical_device_product_filing` | 一类医疗器械产品备案（产品级入 fact.product_*） | 正面 | 已用（12,163，苏州 55 类） |
| `cn_medical_device_ecommerce_filing` | 医疗器械网络销售告知 | 正面 | 已用（4,520，苏州 56 类，USCC 强键） |
| `cn_device_production_filing` | 一类医疗器械生产备案 | 正面 | 已用（1,076，苏州 62 类） |
| `cn_drug_trade_license` | 药品经营许可证 | 正面 | 已用（826，苏州 71 类） |
| `us_npi_org_enrollment` | 美国 NPI 实体登记（CMS NPPES 组织行） | 正面（mixed：机构+企业） | 已用（1,982,130，§5.6-E） |
| `us_npi_ind_enrollment` | 美国 NPI 个人执业登记（NPPES entity_type=1 个人行） | 正面（**person**） | 立行（export.mjs PERSON 轴；批发射以 facets 现值为准） |
| `us_ob_product` | FDA Orange Book 产品登记（applicant+trade_name+te_code） | 正面 | 已用（48,761） |
| `us_ob_patent` | FDA Orange Book 专利使用声明（patent_no+use_code+expire_date） | 正面 | 已用（22,303） |
| `us_ob_exclusivity` | FDA Orange Book 排他期授予（exclusivity_code+date） | 正面 | 已用（2,400） |
| `us_openpayments_general_annual` | 美国 OpenPayments 药企→医生年度一般付款合计 | 正面（合规披露） | 已用（6,257，3 年合计） |
| `us_openpayments_research_annual` | 美国 OpenPayments 药企→研究资助年度合计 | 正面（合规披露） | 已用（1,758，3 年合计） |
| `us_openpayments_ownership_annual` | 美国 OpenPayments 药企→医生所有权/投资权益年度合计 | 正面（合规披露） | 已用（343，3 年合计） |
| `cn_drug_approval_number` | 药品批准文号（NMPA） | 正面 | 待立（依赖 RS6） |

> **极性规则**：`qualification.status` 默认 `'有效'`。负面事实（召回/违规/资格取消）**必须**显式写 `status='负面事件'`（或走独立 `risk_event`），否则"这家有资质"会变成谎言。

### 5.3 标识三类

| 类 | 值 | 作企业合并键？ | 说明 |
|---|---|---|---|
| 企业强键 | `uscc`、`cik`、`lei` | 能 | L1 撞键即合并，可跨国 |
| 机构号 | 美国 `ccn`（医院 6 位）、`npi`（10 位）、中国医院**无号** | **否** | 机构非企业 |
| 设施号 | `fda_fei`（FEI Number） | **否** | FEI 是**设施级**标识，一家企业可有多设施；作企业键会误拆/误并 |
| 产品/事实键 | `application_number`（NDA/ANDA/BLA）、`k_number`、`pma_number`、`ndc`、`nct_id`、`unii`、`acceptid`（CDE）、`国药准字` | **否** | 与现有 §3「证券标识是属性不是企业键」同理 |

> **openFDA 行当前 `subject.identifiers=[]`**——申请人/申请人名是纯名称，无强键。这意味着美国药企实体只能靠 L2/L3 名称对齐，**跨国对齐（中国药企出海）现阶段不能自动化**（见 UC-H2）。这是本领域的对齐天花板，不要假装能解。
>
> **NPPES EIN 提名 100% 复测失败（2026-10-13 实测）**：前测报「EIN 填充率 100%」是列非空判定（`<UNAVAIL>` 占位算非空），**真 9 位数字填充率 = 0%**——15,174 组织行全部写 `<UNAVAIL>` 字面占位。这是 CMS 对**未公开 EIN** 的统一占位口径（个人行同样占位但 entity_type=1 已过滤）。`ein` 强键提名**撤回**——美国线 L1 撞键仍无源，UC-H2 短期无解。**对齐路径重置为**：① SEC EDGAR 上市公司 CIK→子公司英文名别名（已有 47,362 关系）；② NPPES `Provider Other Organization Name` 副表（othername_pfile_20050523-20261011.csv，50MB）拉 DBA/former 名单叠到 `Provider Organization Name` 作别名表；③ NDC `openfda.spl_set_id` 串到 drugsfda 同源 join。③ 已有、①② 待扩。

### 5.4 字段映射

**openFDA（已落地，可直接照抄）**

| 源字段 | 落点 | 备注 |
|---|---|---|
| `sponsor_name` / `applicant` | `subject.name` | 企业锚；英文名不走中文名字门 |
| `application_number` / `k_number` / `pma_number` | `fact.license_no` | 产品键，不合并企业 |
| 产品名 / 剂型 / 给药途径 | `fact.product_name` / `dosage_form` / `route` | 检索维度 |
| `approval_date` | `fact.approval_date` + `as_of_date` | `period_type=snapshot` |
| 分片文件名 + 行号 | `source_row_key` | 如 `drug-drugsfda-0001-of-0001.json.zip:0` |
| — | `country_code: null` + flag `country_code_unresolved` | 源不给注册国，**不得按域名推断**（openFDA 申请人含大量境外企业） |

**SMPAA 集采（已落地）**

| 源字段 | 落点 | 备注 |
|---|---|---|
| 中选企业（括注内受托/分包装方剥离） | `subject.name` | 中选主体 = MAH |
| 批次 / 采购编号 | `fact.project`（含「第N批」） | 批次是最重要筛选维度 |
| 品种 + 规格 | `fact.product_name` / `spec_note` | 品种级检索 |
| 联合申报 | `fact.joint_filing=true` | 尾注剥离后保留语义 |
| 公布月 | `fact.plan_month`（借用） + flag `procurement_winning_notice` | **语义借用**：政采 `plan_month` 是「预计采购时间」，此处是公布月，出口层必须区分（§9） |

**湖北卫健委（已落地）**

| 源字段 | 落点 | 备注 |
|---|---|---|
| 机构名称 | `subject.name` + flag `subject_institution_not_company` | 医院不是公司 |
| 许可内容 / 地址 / 法代 / 负责人 | `fact.permit_content` / `address` / `legal_representative` / `person_in_charge` | 法代姓名是公示的许可要素（非个人联系方式红线范畴） |
| 有效期起止 | `fact.valid_from` / `valid_to` | **过期后不得继续当有效线索** |
| 期次号 | `fact.issue_no` | 溯源 |

### 5.5 幂等键与时间语义

| 事实 | 幂等键 | 时间语义 |
|---|---|---|
| FDA 批准（qualification） | 现行 promote 用 `(company_id, qtype, batch)`；**建议改为 `(company_id, qtype, license_no)`** | **快照**：源周更，批=快照；跨批比较才得增量 |
| FDA NDC 目录 | `(company_id, qtype, license_no=ndc)` | **快照**：NDC 码 = 产品级，跨批比较得增量（产品上市/退市）|
| 集采中选（procurement） | `(url, project, item)` | **事件**：批次 + 公布日；中选有执行周期，过期中选 ≠ 当前供应 |
| 器械企业登记（registrationlisting） | `(company_id, qtype, license_no, product_code)` | **快照**：设施×产品级登记，FEI 是设施键（§5.3 不作合并键）|
| NPPES 组织登记 | `(company_id, qtype, npi)` | **快照**：月更 NPI 注册状态，停用/重激活走同批 diff |
| 医院执业许可 | `(company_id, qtype, batch)` | **有效期区间**：`valid_from`/`valid_to`，过期须标 `expired` |
| OpenPayments 公司年度聚合 | `(company_id, qtype, license_no=openpayments_mfr_id, period_end)` | **快照**：年频官方披露，3 年窗口（2026-10-13 用户裁定）；跨年比较得 KOL 投入强度增量 |
| 召回 / 违规 | 待定 | **事件**：公布日，永不"过期"（历史负面也是负面） |

> **必须改的坑**：现行 `promote.mjs` 的 qualification 幂等键是 `(company_id, qtype, batch)`，而 openFDA 行**没有 `fact.batch`**——同一家药企的 20 个 ANDA 会被幂等键吞到只剩 1 行。入库前必须把幂等键换成带 `license_no` 的键，否则 20 万行入库存不下多少。

### 5.6 P1 发射设计（逐数据集，样本为据）

§5.4 只覆盖已发三源；本节把 raw 已到、staging 未发的主要数据集逐一给出发射规格，**全部以 `docs/domains/samples/healthcare/` 的样本结构为底稿**（字段名眼见为实，不凭 API 文档想象）。状态分两档：**可发**（无词表/契约阻塞，写 emitter 即可）与**对辩阻塞**（动了 closed vocabulary 或红线推导，须裁决后动）。

**A. openFDA `device/registrationlisting` → qualification（33.6 万行 → 42.9 万行发射，UC-H3）——已发**

发射单位：**一行 = 登记 × 一个产品**（记录级 `registration` 是主体，`products[]` 拆行；不拆则 license_no 无产品维度）。

| 源字段（样本实见） | 落点 | 备注 |
|---|---|---|
| `registration.name` | `subject.name` | 登记主体（样本即有 `HEFEI MLUSH SANITARY PRODUCTS CO.,LTD` 类中国制造商——跨国线索） |
| `registration.registration_number` | `fact.license_no` | 登记号 |
| `registration.fei_number` | `fact.fei` | 设施键（§5.3：不作合并键） |
| `registration.iso_country_code` / `city` / `state_code` | `fact.address_country` / `address_city` / `address_state` | **地址国≠企业注册国**，照旧不写 `country_code` |
| `establishment_type[]` | `fact.establishment_type` | Manufacture/Import 筛选维度 |
| `registration.reg_expiry_date_year` + `status_code` | `fact.reg_expiry_year` + status 映射 | 过期登记≠在营 |
| `products[].product_code` + `openfda.{device_name,device_class,medical_specialty_description,regulation_number}` | `fact.product_code` / `device_name` / `device_class` / `panel` / `regulation_number` | 器械线检索主维度 |
| `registration.us_agent.name` | `fact.us_agent_name` | 美国代理人=独立服务市场名单（暂存 fact，不建边） |

幂等键：`(company_id, qtype, license_no, product_code)`（比 §5.5 通用键多一位产品码，登记号本身不区分产品行）。qa：v2.1 英文名门。

**B. CDE 4 端点 → qualification（26,767 行，UC-H6 时机线核心）——已发**

发射单位：**一行 = 一受理/审评/批准事件**（clinical-mosl 1 受理号 1 行；priority 1 条公示 1 行；ftjpz 1 品种 1 list[] 子项 1 行）。

| 源字段（按端点） | 落点 | 备注 |
|---|---|---|
| clinical-mosl `acceptid` | `fact.license_no=acceptid` | 受理号键；`yearOf(acceptid.slice(4,6))` 派生年（2010-2049） |
| clinical-mosl `drgnamecn` | `fact.product_name` / `drug_name` | 药品名 |
| clinical-mosl `companys`（`;` `；` 分隔多家） | `subject.name=companys[0]`，`fact.aliases=余者`（多申请人时） | **无 USCC，强键空**；`co_applicants_in_fact_aliases` 旗标 |
| clinical-mosl `lcmsxkRegisterkind` / `lcmsxkIndication` | `fact.register_kind` / `indications`（≤600 字） | 临床默示许可核心字段 |
| priority-1/2 `acceptid` / `drgnamecn` / `company` | `subject.name=company`，`fact.license_no=acceptid` | 强键空（同 clinical-mosl 口径） |
| priority `applyDate` / `noticeDate` / `endNoticeDate` | `fact.apply_date` / `notice_date` / `end_notice_date` | 期间语义：拟公示/正式公示 |
| priority `noticeType` | `fact.notice_type`（1/2） + `notice_phase`（proposed/final） | 区分公示阶段 |
| priority `rareDiseaseDrug`（"是"） | `fact.rare_disease_drug=true` | 罕见病药标记 |
| ftjpz `ypmc` / `ssxkcyr` | `subject.name=ssxkcyr`（上市许可持有人），`fact.product_name=ypmc` | 强键空 |
| ftjpz `list[].instruction` / `bcftjpzDate` / `state` / `ftjpzLimit` | `fact.indication`（≤600 字）/ `approval_date` / `approval_state` / `ftjpz_limit` | 展开 list[]，每子项 1 行（145 品种→177 行） |

**实施要点**：
- **subject=MAH 企业**（companys/ssxkcyr/company），**无 CDE 强标识**（CN 药审中心无 USCC 字段）→ `identifiers=[]`，同 openFDA fda_drug_approval 口径（§5.3「美线近空」），UC-H2 跨国对齐天花板同理适用
- qtype 3 个（`cde_clinical_trial_implied_license` / `cde_priority_review` / `cde_conditional_approval`，§5.2 状态行），3 qtype + 1 端点（breakthrough 0 行）= 实际发射 4 端点
- 幂等键：clinical-mosl 用 `${endpoint}:${acceptid}`，priority/ftjpz 用 `${endpoint}:${n}` 行号（acceptidCODE 是页级哈希不能作键，已避）
- 阶段状态：clinical-mosl 24,667 行（一批秒完 2 分钟，CDP PORT/PROFILE env 覆盖允许多实例并行）+ priority-1 13 + priority-2 1,910 + ftjpz 177 = **26,767 行**（2026-10-14-cde-clin-v21 + 2026-10-14-cde-extra-v21）
- period_type=snapshot，as_of_date=批日
- 端点暂缓：approval（无企业字段）、postmarket（补充申请非批准）、breakthrough（raw 0 行）—— 见 §4.2 注
- subject.identifiers=[] 全量：`subject_institution_or_company_unverified` 旗标（无 CDE 强标识）

**C. ClinicalTrials.gov → 试验线主行（606,601 studies，UC-H6/H7）——对辩阻塞（rec_type）**

字段表**直接借用** `docs/research/1stauthor-接口范式对标.md` §5：`nctId→license_no`、`leadSponsor.name→subject.name`、`leadSponsor.class→fact.sponsor_class`、`designModule.phases→fact.phase`、`statusModule.overallStatus→fact.status`、`conditionsModule（MeSH 优先）→fact.condition_mesh`、`startDateStruct→fact.start_year`、地点国聚合计数→`fact.countries`。样本实见结构：`protocolSection` 九模块齐整（identification/status/sponsorCollaborators/conditions/design/…），发射只碰 protocolSection，不碰 results。

阻塞项与红线推导：

- `clinical_trial` 不在 rec_type 闭集（§12.3-1）——起步口径**复用 qualification + qtype `ct_study`**（试验=发起人的资质性事实，说得通），对辩后再决定是否独立；
- `locations[].facility` → 机构候选（flag `subject_institution_not_company`，同湖北医院口径），**不建医生实体**：`contacts[].name` 是个人，一律剥除（样本已演示 null 化位置）；
- `sponsor_of` 关系值（v2.1.3）语义是"counterparty 的保荐人"，**不得**挪用于试验发起人。

**D. CMS Hospital_General → 医院机构主档（5,419 行，UC-H5）——主档面已发，质量面对辩**

| 源列（样本实见） | 落点 | 备注 |
|---|---|---|
| `Facility Name` | `subject.name` + flag `subject_institution_not_company` | 同湖北口径 |
| `Facility ID`（CCN） | `identifiers[]`{type:ccn} + `fact.license_no` | 机构号不作合并键（§5.3），但作幂等锚 |
| `Hospital Type` / `Hospital Ownership` / `Emergency Services` | `fact.hospital_type` / `ownership` / `emergency` | 终端买家画像主维度 |
| `Hospital overall rating` | `fact.overall_rating` | 快照语义，`as_of_date`=批日 |
| MORT/Safety/READM/Pt Exp/TE 计数列 | **暂不发射** | 质量面走 `attribute_fact` 白名单（对辩后另立，值多且列随年漂移） |
| `Telephone Number` | **不采** | 出口不需要；红线纪律从紧执行 |

幂等键：`(company_id, qtype, license_no=ccn)`，快照型（年更批=快照，跨批比较得增量）。qtype `us_hospital_medicare_cert`（§5.2 新增待立行）。

**E. NPPES 组织行 → 美国医疗机构/企业名录（org 行约 20%，UC-H5 + 对齐基建）——已发，EIN 强键复测失败**

过滤：`Entity Type Code=2` 才发（个人行 80% 全弃，红线+无买家价值）。**实测（2026-10-13，15,174 组织行采样）**：EIN 列 100% 是 `<UNAVAIL>` 字面占位（CMS 对未公开 EIN 的统一口径），**真实 9 位 EIN 填充率 = 0%**——前测报「100%」是列非空判定，**测量错误**。`ein` 强键提名**撤回**（§5.3、§12.3-1 同步修订）。

| 源列 | 落点 | 备注 |
|---|---|---|
| `Provider Organization Name (Legal Business Name)` | `subject.name` | 法定名，L2 对齐底子；`othername` 副表可叠 DBA/former 名 |
| `Employer Identification Number (EIN)` | `identifiers[]`{type:ein} | **暂不入**——100% `<UNAVAIL>` 占位，无效税号；保留字段以备源修订或副表 join |
| `NPI` | `identifiers[]`{type:npi} | 机构号，不作合并键 |
| practice 地址列（city/state/postal/country） | `fact.address_*` + `country_code='US'`（country_code 空=美国境内，NPPES 字段定义） |
| `Healthcare Provider Taxonomy Code_1` | `fact.taxonomy_code` | 机构类型规范码（医院/护理/药房…），CMS 同码表，跨源可比 |
| `Is Organization Subpart` + `Parent Organization LBN/TIN` | `fact.is_organization_subpart` + `parent_organization_lbn/tin` | 父-子组织关系（医院系统=父，科室=子），暂存 fact 不建边（关系线对辩后再立） |

**对齐联动重置**：EIN 路径关。替代三路径（§5.3 同步）：
- ① SEC EDGAR 上市公司 CIK→子公司英文名别名（已有 47,362 关系，重叠度高）
- ② NPPES `othername` 副表叠别名到 subject.name
- ③ NDC `openfda.spl_set_id` 串到 drugsfda 同源 join（已有 13.8 万 → 2.5 万连接通道）

**F. openFDA enforcement（drug+device）→ 风险线（UC-H8）——对辩阻塞（§12.3-2）**

裁决前**不发射**：`risk_event` 立不立、还是 `qualification.status='负面事件'` 承载，先辩后动（负面事实永不"过期"，与资质快照语义互斥，混装会污染极性）。裁决后字段无悬念：`recalling_firm→subject`、`classification→fact.class`、`recall_initiation_date→事件日`。**FDA 检查+执法源（§4.1 `2026-10-13-inspections`）同此口径**：FEI Number 与 openFDA 注册线同键，检查分类（NAI/VAI/OAI）/警告信/483 同属 risk 面，随同一次对辩定夺——两源合并出「检查史×警告信×召回」合规时间线。

**G. CMS Facility_Affiliation → 关联线（225 万医生-设施边）——红线推导：不可建边**

`relationship_assertion` 两端必须是实体；医生端按红线不实体化（§12.3-4 裁定），**故此数据集不能按边发射**。仅有的合规形态：机构侧聚合属性（如 `affiliated_physician_count`、执业角色分布，挂医院主档 attribute）——是否值得，待医院线有出口需求再议。**这不是待办，是结论**：别再把它排进发射队列。

**H. CMS OpenPayments → qualification（公司侧聚合，Tier-1，UC-H6/H7/H8 相邻）——已发**

3 项目年（2023/2024/2025）共 8,358 行（公司×年×file_type），3 个 qtype 区分：General Payments 6,257 / Research Payments 1,758 / Ownership Interest 343。**关键架构选择：只发公司侧（subject=Applicable_Manufacturer/GPO），个人明细全留 raw**——这是 L1 法定公开数据，但本仓是公司侧产品，对医生端按 §11.4 红线处理。

| 源字段（按 file_type） | 落点 | 备注 |
|---|---|---|
| `Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_ID` | `identifiers[]`{type:openpayments_mfr_id} | CMS 内部 ID，**非强键**（无 SEC CIK/EIN）——靠 L2 名称对齐 |
| `Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name` | `subject.name` | 走 L2 对齐底子 |
| `Making_Payment_State/Country` | `fact.mfr_state` / `mfr_country_raw` + flag `country_unresolved`（源端是全名如「United States」非 2 字母 ISO） | |
| `Total_Amount_of_Payment_USDollars`（GNRL/RSRCH） / `Total_Amount_Invested_USDollars`（OWNRSHP） | `fact.total_amount_usd`（OWNRSHP 还存 `total_value_of_interest_usd`） | 核心聚合量 |
| `Covered_Recipient_NPI` | 唯一计数 → `fact.unique_recipient_count`（**NPI 不入 payload**） | 计数工具非主体数据 |
| `Nature_of_Payment_or_Transfer_of_value` / `Form_of_Payment` | `fact.breakdown_by_nature`（top-25）/ `breakdown_by_form`（top-10） | KOL 投入结构主维度 |
| `Recipient_State` | `fact.top_recipient_states`（top-10） | 接收方地理分布 |
| `Program_Year` | `fact.program_year` + `period_start/end` = `<YYYY>-01-01/12-31` | 期间型（annual），3 年窗口是用户裁定 |

**实施要点**：
- 3 个 staging 批（`<raw批>-<YYYY>-v21`），每批覆盖 1 年；**staging 批名带年份**——3 个批互不覆盖，跨年比较得 KOL 投入强度增量。
- `country_code` 全 null + `country_unresolved` 旗标：源端 mfr_country 是「United States」全名非 2 字母 ISO；下游 L2 段按 mfr_name 解析到企业主档后再回填国别。
- OWNRSHP 全表无 mfr_id（CMS 官方字段设计如此）：退化按 mfr_name 聚合，**与 GNRL/RSRCH 跨 qtype 关联靠 L2 对齐**，不靠强键。
- RSRCH mfr_id 缺失率 2025: 38%：退化用 `name:<mfr_name>` 兜底 key + `mfr_id_missing` 旗标。
- 4.3M 行（2023）+ 16.3M 行（2023 GNRL）+ 0.9M 行（2023 RSRCH）→ 2,844 行（2023 终态）。压缩比 5800:1。
- 跑一份 staging 2025: 1.5 分钟（GNRL 9GB 是瓶颈，2024/2023 类似）。
- **个人医生数据（NPI/姓名/地址/州）全留 raw 不入 staging payload**——这是 L1 法定公开，但本仓公司侧产品按 §11.4 红线处理。PHPRFL 档案表+ NPPES 是医生端数据线（红线内），与本发射器无关。

> 本节落位后，§4.3 盘点表的「staging 归属」列即全部有规格可依；emitter 实现顺序建议 A→B→D→E→H（**A/D/E/H 已发：42.9 万 + 0.54 万 + 198.2 万 + 0.84 万 = 242.5 万行；B 待发：~2.5 万行（爬取收官后）**），C/F 待对辩，G 关闭。

**I. FDA Orange Book → qualification（产品/专利/排他期三面，Tier-1，UC-H7 仿制入场时机核心）——已发**

1 月度 OB 件 = 1 批，含 3 个 ~ 分隔的 .txt 文件，3 个 qtype 区分。2026-10-13-ob-v21 = 73,464 行（产品 48,761 + 专利 22,303 + 排他期 2,400）。

| 源字段（按文件） | 落点 | 备注 |
|---|---|---|
| products.txt `Ingredient~DF;Route~Trade_Name~Applicant~Strength~Appl_Type~Appl_No~Product_No~TE_Code~Approval_Date~RLD~RS~Type~Applicant_Full_Name` | `subject.name=Applicant_Full_Name` + `identifiers[]`{type:fda_application_number, id:`<Appl_Type><Appl_No>`}（如 `N020610`），fact={qtype=us_ob_product, application_number, product_no, te_code, approval_date, rld, rs, product_type=RX/OTC/DISCN, trade_name, ingredient, dosage_form（DF;Route 拆 `;` 取前半）, route（拆 `;` 取后半）} | 14 字段 `~` 分隔——split('~') 即可，DOSAGE_FORM 字段内 `;` 是子分隔 |
| patent.txt `Appl_Type~Appl_No~Product_No~Patent_No~Patent_Expire_Date_Text~Drug_Substance_Flag~Drug_Product_Flag~Patent_Use_Code~Delist_Flag~Submission_Date` | subject 反查 products.txt 的 applicant（applKey → lookup）；fact={qtype=us_ob_patent, application_number, product_no, patent_no, patent_use_code, patent_expire_date, drug_substance_flag, drug_product_flag, delist_flag, submission_date} | **关键字段：`patent_expire_date`**（专利悬崖日历）；`Patent_Use_Code` 标 use 范围（U-NNN） |
| exclusivity.txt `Appl_Type~Appl_No~Product_No~Exclusivity_Code~Exclusivity_Date` | subject 同上反查；fact={qtype=us_ob_exclusivity, application_number, product_no, exclusivity_code, exclusivity_date} | 关键码：NCE（新化学实体独占）、ODE / ODE*（孤儿药独占，* = 罕见儿科）、M-（其他独占）；exclusivity_date 是失效日，**前**这段时间=独占保护 |

**实施要点**：
- 1 批 1 raw 批（OB 月度件），批名 `<YYYY-MM-DD>-ob-v21`（与 openfda 同款 `-v21` 模式）。
- **源数据去重**：2026-10-13 批 exclusivity.txt 实测 74 行原档重复（同 appl+product+code+date 多次出现）——后行 source_row_key 加 `#N` 后缀区分 + `source_row_dup` 旗标；不在 staging 阶段去重，因源重复可能是 delist+add 历史轨迹。
- 主体登记国无源字段——country_code 全 null（与 openFDA 同模式，靠 L2 名称对齐解析国别）。
- period_type=snapshot，as_of_date=批日（OB 月度快照，跨批比较得专利到期/排他期滚入）。
- subject 锚 `fda_application_number`（如 `N020610`）——可与 openFDA drugsfda.application_number **跨源 join**（已有 25,394 批准号 ↔ 48,761 OB 产品的 1:N 联查通道；同批准号下 OB 给出 patent/use_code/exclusivity 全谱，drugsfda 给出申请日/活性成分/剂型）。
- 跑一份 staging 2026-10-13: ~30 秒（OB 月度件 8.8MB 解压流式，3 个 txt 串行扫 2 遍（products 攒 lookup + patent/exclusivity 反查））。

**J. 湖北省局生产许可（药品+器械）→ qualification（1,505 + 1,296 行，UC-H7 CDMO 关联相邻）——已发**

发射单位：**一行 = 一期一企业一证**（xls 每行一证）。期次类型按 `<meta ArticleTitle>` 标题关键词：药品 核发→`有效`/变更→`变更`/注销→`注销`；器械 信息公告→`有效`/注销公告→`注销`；通知类标题（流程优化/换发通知）跳过。

| 面 | 设计 |
|---|---|
| qtype | `cn_drug_production_license`（1,505：有效 130/变更 1,372/注销 3）· `cn_device_production_license`（1,296：有效 1,257/注销 39）——§5.2 立行 |
| 键 | subject=企业名称 + identifiers=[uscc]（药品表 100% USCC；**器械表无社会信用代码列**，`uscc_missing` 全量旗标=真实缺失，promote 侧按名称对齐） |
| status 语义 | `有效`=当期持证 · `变更`=流水动作非终态（before/after 数组拆列）· `注销`=终态覆盖核发（cancel_date） |
| 日期归一 | Excel 序列号（46268→2026-09-03）与中文日期（2024.01.18）双格式 → ISO；as_of_date=公告 PubDate 截日期 |
| 列名漂移 | 药品三型 13/9/11 列、器械两型 11/9 列（有效期起/许可证有效截止日期/有效截止日期 三种拼法）逐型归位；xls 解析走 `harvest/shared/xls-extract.py`（xlrd 1.2.0 吃 BIFF8 中文 + encoding_override，表头探 3 行防首行大标题） |
| 个人红线 | 法定代表人/企业负责人/质量负责人姓名=公示项入 fact；不实体化人员（§11 红线） |
| 后手 | **B 证=受托生产（CDMO/代工）→ relationship_assertion 候选对辩**；扩省（江苏/广东）同款账本通道 |

## 6. 存储布局

| 层 | 路径 | 现状 |
|---|---|---|
| raw | `data/raw/open.fda.gov/{2026-10-12-core,2026-10-12-extra}/`、`data/raw/clinicaltrials.gov/2026-10-12-full/`、`data/raw/www.cde.org.cn/2026-10-12-cde/`、`data/raw/www.smpaa.cn/2026-10-12-gjsdcg/`、`data/raw/wjw.hubei.gov.cn/2026-10-12-spgs/`、`data/raw/data.cms.gov/…`、`data/raw/download.cms.gov/2026-10-12-nppes-v2/` | 合计约 9.2GB |
| staging | `data/staging/open.fda.gov/2026-10-12-core-v21/qualification/part-*.jsonl`（202,541 行）、`data/staging/www.smpaa.cn/2026-10-12-gjsdcg-v21/procurement/`、`data/staging/wjw.hubei.gov.cn/2026-10-12-spgs-v21/qualification/` | 共三批 |
| db | `db/leads.db`（路径由 `DATA_ROOT` 决定） | **医疗行 0**（§12.1） |

批命名沿用 `<YYYY-MM-DD>-<语义>`；**同批名重跑 = 账本续传，要拿新周期数据就开新批名**（openFDA 周更、集采逐批、医院周增量，都是这个节奏）。

## 7. 管道命令

```bash
# —— 美国侧
node harvest/us/openfda/harvest.mjs  --batch 2026-10-12-core          # raw + manifest（账本续跑）
node harvest/us/openfda/staging.mjs  --raw 2026-10-12-core            # → staging/open.fda.gov/<批>-v21（202,541 行）
node harvest/us/clinicaltrials/harvest.mjs --batch 2026-10-12-full    # 全库 606,601 studies
node harvest/us/cms/harvest.mjs        --batch 2026-10-12-pdc-core
node harvest/us/nppes/harvest.mjs      --batch 2026-10-12-nppes-v2

# —— 中国侧
node harvest/cn/smpaa/harvest.mjs      --batch 2026-10-12-gjsdcg
node harvest/cn/smpaa/staging.mjs      --raw 2026-10-12-gjsdcg        # → 1,055 行 procurement
node harvest/cn/hubei-wjw/harvest.mjs                                  # → 487 期
node harvest/cn/hubei-wjw/staging.mjs  --raw 2026-10-12-spgs          # → 2,272 行 qualification
node harvest/cn/cde/harvest.mjs        --batch 2026-10-12-cde          # CDP 过盾（需真 Chrome 直连）

# —— 欧洲与英国侧（2026-10-20 扩展，§4.6）
node harvest/global/ema/harvest.mjs      --batch 2026-10-20-ema-json        # 13 件族静态清单
node harvest/uk/cqc/harvest.mjs          --batch 2026-10-20-cqc-directory   # 发现页→月更 zip
node harvest/uk/nhs-ods/harvest.mjs      --batch 2026-10-20-nhs-ods-enum    # 双态枚举 ~74 页

# —— 加拿大侧（2026-10-20 扩展，§4.7）
node harvest/ca/hc-dpd/harvest.mjs                                          # zip 全关系件+API 双面
node harvest/ca/mdall/harvest.mjs                                           # 三面+DI 面
node harvest/ca/mdall/link.mjs          --limit=5                           # 执照挂接冒烟
node harvest/ca/mdall/link.mjs                                              # 挂接全量 35,909（~16h 后台）

# —— 入库（当前缺口，见 §12.2）
node <源目录>/qa-staging-v2.mjs      <域/批>
node <源目录>/promote-staging-v2.mjs <域/批>
```

> CDE 收割需真 Chrome（`--no-proxy-server` 直连）过瑞数挑战，离线重放不可行——每次跑都是实时过盾，别指望缓存 cookie 复用。

## 8. 质量门（领域专属）

通用门见 `qa.mjs`（v1）/ `qa-staging-v2.mjs`（v2.1）。本节是本领域的差异项：

| 门 | 判定 | 处理 |
|---|---|---|
| **英文名** | FDA 申请人多为英文（如 `BARR`、`WATSON LABS`） | **不得走 v1 `qa.mjs` 的中文名字门**——它要求长度 6-40 且匹配中文后缀词表（`QUAL_NAME_SUFFIX`），英文主体会被 100% 误拒。走 v2.1 门（只查纯数字/空值） |
| **机构非公司** | 医院/诊所/护理院 | flag `subject_institution_not_company`，**不阻断**（它是合法线索主体，只是不是公司） |
| **政府/事业单位黑名单** | 卫健委、疾控中心等发布的**主体本身**是机构不是监管方 | 医院**不在** v1 `GOV_BLACKLIST` 拦截逻辑之外——黑名单拦的是「人民政府/管理局」类，含「医院」二字但带公司后缀的是合法企业。逐例看，别一刀切 |
| **禁载品种** | 麻醉/精神/医疗用毒性/放射性/戒毒药品、医疗机构制剂 | 若未来收说明书或品种主数据，**建库层硬拦截**（`regulatory_banned`），采集端就拦，不依赖前端过滤 |
| **说明书文本** | openFDA `drug/label` | **未裁决前不进 staging**（§11） |
| **个人联系方式** | NPPES/NDF/ClinicalTrials 的 contacts | 剥除，不入 payload；raw 保留官方原文即可 |
| **PDF 表格抽取** | 集采中选结果表（pymupdf 纯文本行流，无表格线） | flag `pdf_table_extract`，允许人工抽检；括注拆离（受托生产/分包装）必须剥离到 `entrusted_note` |

## 9. 对外 API 参考（指向 [healthcare-api.md](healthcare-api.md)）

受控筛选字段（filters / facets）/ 用例矩阵（UC-H1~H9）/ 对外接口（端点 + T 层契约）/ 错误码 / 数据时效与诚实声明——**均已迁出至 [healthcare-api.md](healthcare-api.md)**，本主档仅保边界/源/事实模型/合规/现状盘点。

```text
# 消费方：直接读 healthcare-api.md（外单页 API 参考）
node harvest/shared/domain-export.mjs healthcare search --side cn --filter 'qtype=cn_drug_production_license' --limit 100
node harvest/shared/domain-export.mjs healthcare read --target company:<id> --level tier2
node harvest/shared/domain-export.mjs healthcare search --mode screen --input targets.jsonl
```

主档（healthcare.md）当前剩余结构：§10 商业分层 / §11 合规与红线 / §12 现状盘点与待办。

## 10. 商业分层

| 层 | 任务 | 工具 | 边界 |
|---|---|---|---|
| **L1** | 免费公开披露流灌库 | openFDA / ClinicalTrials / CMS / CDE / SMPAA / 卫健委 / 市监局器械经营许可 | **绝不动付费 API**（积分天花板决定不可行，也不合规） |
| **L2** | 按需补全单家深度字段 | 医药魔方（`open.pharmcube.com`，如 `CNApprovalBasicInfo`：持证商/原批准文号/集采批次/isCancelled，预约制无自助开通）、摩熵（`open.bcpmdata.com`，原药融云，**表文件同步式 API**：返回 OSS 整表地址）、无码、药智——API 形态逐家对照见 `docs/research/竞品API对标.md` | 对标企查查定位：**按条补重点实体**，绝不灌库 |
| **L3** | 单家综合研判 | Agent + L1/L2 | 仍后置 |

**买单方**（实证，见 `docs/research/金融与医疗垂直数据深研.md`）：药智网年费 4,800 → 29.8 万元；摩熵 1,000+ 企业付费客户；医药魔方 300+ 行业客户。**正面战场（又一个全量医药库）不打**，壁垒是专业标注 + 全链路；我们的楔子是中美双线 + 证据可溯源 + 跨源关联。

## 11. 合规与红线（落到数据层）

全量论证见 `docs/drug-kb-data-compliance.md`。落到本领域的动作只有四条：

1. **当前阶段风险低**：我们收的是监管事实（申请号、企业名、批准日期）与机构名录，**不是说明书内容**。事实本身不受著作权保护，这是最稳固的地基。
2. **openFDA `extra` 集的 `drug/label` 是说明书**（3.6GB 中的大头）。一旦进 staging 并向外提供药品信息，大概率触发《互联网药品医疗器械信息服务备案管理规定》（2025 年第 123 号）的备案义务，硬门槛是 2 名药学技术人员 + 1 名合规管理人员——**这是工程绕不开的条件**。**裁决前：label 不进 staging，raw 保留即可。**
3. **禁载品种建库层排除**：麻/精/毒/放/戒毒/医疗机构制剂，若未来做品种主数据，采集端硬拦截 + 每批回归测试，不通过不许 promote。
4. **个人数据**：NPPES/NDF/ClinicalTrials 的联系人姓名、电话、邮箱**不入 payload**；组织行的公开商务地址可用。药代/医生名录这条线**不做**（PRD 红线）。

## 12. 现状盘点与待办

### 12.1 盘点（2026-10-13）

| 指标 | 值 |
|---|---|
| raw（医疗相关） | 约 **12.5GB**（openFDA 4.1G · ClinicalTrials 2.8G · CMS 1.2G · NPPES 1.1G · OpenPayments 3.3G · OB 1M · CDE 270M+（续采中） · 医院 28M · 集采 4.5M） |
| staging | **2,874,240 行**（openFDA 770,198 qualification 5 端点 + 集采 1,055 procurement + 医院 1,973 qualification + CMS 医院 5,419 + NPPES 1,982,130 + Orange Book 73,464（product/patent/exclusivity 3 面） + OpenPayments 8,358（3 年×3 file_type 公司侧聚合） + 湖北省局 2,801（药品 1,505 + 器械 1,296，§5.6-J） + **CDE 26,767（clinical-mosl 24,667 + priority-1 13 + priority-2 1,910 + ftjpz 177，§5.6-B）** + FDA 检查 4 件 raw 待发） |
| `db/leads.db` 医疗行 | **0**（库中 qtype 无 `fda_*` / `cn_hospital_*`） |
| **omnihub 侧在线库（v2.3）** | **Σ≈2,146 行真实数据，测试代际已清零**（2026-10-16）——存储八表 + HTTP v1 读面/导入面 + MCP 29 工具已上线（端点 mcp.dicaria.com/agentdata/mcp）；数据链=湖源抽取→omnihub 导入面（`d215:N` 迁移代 + `d216rd-*` 湖源代），**与本仓 staging→leads.db promote 链并行**；DDL 与接口契约登记在 [healthcare-api.md](healthcare-api.md) §9 |
| 库总体（背景） | company 245,361 · qualification 475,298 · procurement 144 · company_relationship 47,362 · identifier（cik 8,031 / us_ticker 7,638 / uscc 6,309 / stock_code 5,557） |

### 12.2 待办（按阻塞排序）

**P0 — 打通入库（不解决，20 万行躺在 staging 里零价值）**

1. **promote 通道缺口**：v2.1 的 `promote-staging-v2.mjs` 只有 cninfo 一家，无 `qualification` / `procurement` 落库分支；v1 `promote.mjs` 又只读 `r.payload`（v1 行形），且 qualification 分支把 `country` 写死 `'中国'`——FDA 企业会被标成中国。**需为 v2.1 加通用 qualification/procurement 分支，并把 country 改读 `country_code`。**
2. **幂等键修改**：`(company_id, qtype, batch)` → `(company_id, qtype, license_no)`，否则同一药企多批件只留一行（§5.5）。
3. **qa 门选路**：医疗三批走 v2.1 门，不得走 v1 中文名字门（§8）。
4. **集采语义**：`plan_month` 借用需标注；中选企业映射到 `winner_id`（UC-H4）。

**P1 — 扩量（入库打通后；逐数据集发射规格见 §5.6）**

5. **CDE 4 端点已发 26,767 行**（clinical-mosl 24,667 + priority-1 13 + priority-2 1,910 + ftjpz 177，§5.6-B）。
6. openFDA `device/registrationlisting`（33.6 万行器械企业登记）发射——§5.6-A。
7. **器械经营许可公示**（各市市监局，带 USCC）——gsxt 同款模板，零逆向，最高性价比。
8. ClinicalTrials.gov 发射（606,601 studies；`sponsor` 建实体、`locations[].facility` 建机构候选）。**字段表直接借用** `docs/research/1stauthor-接口范式对标.md` §5（phase / overall_status / sponsor_class / condition_mesh / intervention_mesh / enrollment / start_year / has_results）；适应症**必须存 MeSH 规范词**，只存自由文本 `conditions` 则筛选不成立。

**P2 — 评估**

9. NMPA 批准文号（RS6 破盾）vs 医药魔方/摩熵 API 采购（形态与报价制见 `docs/research/竞品API对标.md` §3），**取低成本者**。
10. CMS/NPPES 医院与机构线：机构主档可入，个人行不入库（§3）。
11. **§4.4 Tier-1 缺口开垦队列（7 件，全 L1 零盾）**：美 OpenPayments / Orange Book / Part B·D 支出 / FDA 检查；中 药品生产许可公示 / 医保目录 / NMPA 质量公告。

**P3 — 出口**

12. `lead-export.mjs` 增 `pharma` 子命令（或 qual 复用 + `--qtype`），支持按产品名/适应症/批次/有效期筛选，输出四元 + T1/T2/T3 分级。
13. **API 审计行动项**（`docs/research/healthcare-增值与API审计.md` §三）：**F1（P0）** `domain-export.mjs` 引擎合并 main（§12 与 api.md §5 均引用，现不在库）；F3 NPPES taxonomy→subject_kind 闭集映射；F4 api.md §3 补名称类字段匹配语义（`product_name` eq 必失真）；F5 集采行跨域双暴露条款；F6 本节盘点加 staging→主档对齐率指标；F7 screen `identifiers[]` 词表扩 npi/ccn/fei——F3/F4/F5/F7 合并一个 api.md v2.1.10 批次解决。

### 12.3 开放问题

1. **新 rec_type 是否立项**：`clinical_trial`、`product_registration`、`risk_event` 属 closed vocabulary 变更，需对辩 + 版本号。现状是全部复用 `qualification`/`procurement` 跑通。**同场待辩**：`ein` 强键提名**已撤回**（2026-10-13 复测，EIN 列 100% 是 `<UNAVAIL>` 字面占位，0% 真实税号，§5.3/§5.6-E）；`sponsor_of` 关系值禁挪用于试验发起人（§5.6-C）。
2. **负面事实的归宿**：`qualification.status='负面事件'` 够用，还是必须立 `risk_event` 表？
3. **label / udi 是否入库**：合规成本（备案硬门槛）vs 数据价值（说明书是销售话术来源）——**倾向不入库**，除非拿到授权运营通道。
4. **医生/医院线是否并入本领域**——已裁决（2026-10-13 用户裁定）：**医院线并入 healthcare**，作为终端买家子线（§2 子线表）；医生不立线（个人数据红线），医生↔设施关联边仅作机构关系数据（关联线）。
5. **跨国对齐投入**：UC-H2 目前无解，是否值得为它建中英文名别名词表？

---

## 变更日志
- **2026-11-10（三十七）**：**MCP 对外安装面公开——「安装 https://dicaria.com/」一句话装上**（spec: [2026-11-10-site-mcp-agent-install-design.md](../superpowers/specs/2026-11-10-site-mcp-agent-install-design.md)）。官网首页 MCP 发现区（`data-mcp-install`，含「Agent 注意」页面契约：端点/传输/鉴权/禁占位符代填）+ llms.txt `## MCP` 节 + docs 快速开始「MCP 接入」小节（zh/en 双树）同批落地；命令/端点单一真源 `site/src/sdk-release.mjs`（`MCP_ENDPOINT`/`MCP_INSTALL_CMD`），check 四闸门锁定。服务侧零改动——`mcp.dicaria.com/agentdata/mcp` 已上线（401 PAT 门实测），本条只为收口三十六的待办挂账口径。
- **2026-11-10（三十六）**：**旧品牌域名全仓清退（用户裁定：dicaria 品牌收口，全仓零旧域名痕迹）**——①§12.1 omnihub 侧在线库行的 MCP 端点改记现役唯一入口（`mcp.dicaria.com/agentdata/mcp`，无 test 子域）；②对外契约版 [healthcare-api.md](healthcare-api.md) §10 生产基址全套（头部通道注/§9.3 指路/基址声明/六条 curl/对照表/changelog 2026-10-21(3) 行）→ `hub.dicaria.com`，纯主机名换标、零参数/鉴权/契约变更（DNS 反代切换属服务侧待办）；③采集 UA 联系身份 → `dev@dicaria.invalid`（lib.mjs/fetch-files.mjs/jp-nta harvest.mjs，保留 `.invalid` 占位语义，下批收割生效）；④收割简报/在库 HTML 品牌串 → 「Dicaria 寻客」（build-db-html.mjs/build-sales-html.mjs）；⑤RFC-002/pipeline-v2 散文中的旧品牌名改写（OmniHub OAuth / 旧项目双库覆辙）。站点 docs 两树 + openapi.yaml 由 gen 重建同步（`PYTHON=python3` 本机要求）。无代码行为变更；**待办收口（2026-11-10 实测）：`/agentdata/mcp` 面已上线（无凭证 → 401 missing_agentdata_api_key，401 PAT 门为契约预期），对外入口即为 `https://mcp.dicaria.com/agentdata/mcp`；官网首页 MCP 发现区 + llms.txt MCP 节 + docs MCP 接入小节同批落地**。
- **2026-10-20（三十五）**：**域扩展第二批落地——加拿大侧双库 raw + 执照挂接批处理（H2）**。新增 §4.7：**HC DPD**（`harvest/ca/hc-dpd/`，allfiles.zip 全关系件 11 成员 1.4MB——DIN→DIN OWNER 公司 zip 内一次闭环 + API 双面 company 5,253 家/drugproduct 裸数组；CKAN package_show 二连问触 F5 WAF 教训编码：采集器只走静态 URL 免疫）；**HC MDALL**（`harvest/ca/mdall/harvest.mjs`，company 7,677 家——CN 533 家出海画像独占面 + device active 156,369 行/35,906 执照 + archived + DI 码四件一发）；**执照→公司挂接**（`link.mjs`，mdall-limh 查询面 prepareSearch 铸 `_csrf`→POST option=4 逐执照→结果页 Manufacturer 块 Company ID 直 join 主档；_csrf 复用+回弹重铸+断点续跑+每 25 条落账本——**收割期一次性批处理**，2026-10-20 对辩裁定爬页面绝不做 live）。registry +2 源（ca/hc-dpd、ca/mdall）；§4.3 盘点/§4.5 节奏（双库 quarterly）/§7 命令同步。staging 候选 qtype ×2（`ca_dpd_din_owner`、`ca_mdall_device_licence`）随发射对辩（调研册 §四）。
- **2026-10-20（三十四）**：**域扩展第一批落地——欧洲与英国侧三源 raw 收割（H1）**。新增 §4.6（编号后置不重排既有节——外部文档 7 处引用 §4.3-4.5）：**EMA**（`harvest/global/ema/`，13 件族静态 JSON 清单，主件 2,754 品种 × MAH，meta.timestamp 日双更自证；jsondocs 18 件族中收审批面 13，站务面 5 件不收）、**CQC**（`harvest/uk/cqc/`，发现页解析月更 zip 直链 4.4MB，57,110 地点 × 37,144 provider；公共 API 已退役 403，zip 是唯一正门；内容闸 PK 魔数防 kbo 式假 zip）、**NHS ODS**（`harvest/uk/nhs-ods/`，ORD 2.0 双态枚举 ~7 万组织，Limit=1000 硬顶 Offset 翻页无 total 按页行数判底，logical_key 账本续跑；「API 全量镜像」术语随 2026-10-20 对辩裁定立）。三源全 keyless 零盾自动档，README due 标记已埋（EMA weekly / CQC·ODS monthly），§4.3 盘点/§4.5 节奏/§7 命令同步，registry +3 源（global/ema、uk/cqc、uk/nhs-ods）bump updated_at。定位裁定：下载数据主运动（bulk 与 API 镜像归 raw，live 封装是例外）；EUDAMED 为唯一 live 候选待验收门，未开垦。staging 发射（EMA 品种×MAH / CQC 机构 / ODS 机构）待 H2 设计。
- **2026-10-19（三十三）**：**CDE staging 4 端点 26,767 行落码（drug-kb-legal 侧 2026-10-14 落码，两次让号：二十三→三十二→三十三）**——CDE 4 端点已发：`getCliniCalList`（临床默示许可，2.5 万行 60 工作日默示许可属批准级事实）→ `cde_clinical_trial_implied_license` **24,667 行**；`getPriorityApprovalList` noticeType=1/2 → `cde_priority_review` **1,923 行**（13+1,910）；`getFtjpzqdList`（附条件批准，list[] 展开）→ `cde_conditional_approval` **177 行**。**`breakthrough` 待立（0 行）**、approval/postmarket 暂缓（理由保留在 §4.2 注）。subject=MAH 企业（companys/ssxkcyr/company），**无 CDE 强标识**（CN 药审中心无 USCC 字段）→ `identifiers=[]`，同 openFDA fda_drug_approval 口径（§5.3「美线近空」），`subject_institution_or_company_unverified` 旗标；clinical-mosl 多申请人 `companys` 按 `;；` 拆，subject=第 1 家、`fact.aliases`=余者、`co_applicants_in_fact_aliases` 旗标。**幂等键**：clinical-mosl 用 `${endpoint}:${acceptid}`（acceptid 是产品级受理号，跨页唯一），priority/ftjpz 用 `${endpoint}:${n}` 行号（acceptidCODE 是页级哈希不能作键，已避）。**环境覆盖**：`CDE_PORT=9779`、`CDE_PROFILE_DIR=cde-chrome-profile`（多实例并行不冲突，profile 留守 `tmp/`）。批命名：clinical-mosl `2026-10-14-cde-clin-v21`、priority/ftjpz `2026-10-14-cde-extra-v21`。§4.2 暂缓裁决文改、§4.1 CDE 行 staging 列填、§5.2 状态行填（3 已用 + 1 待立）、§5.6-B 改已发并写实测设计、§15.1 staging 总行 2,847,473 → **2,874,240**、§15.2 P1 行动项 5 改"已发"。CDE README 同步加 staging 段（4 端点表 + 强键空口径 + 环境覆盖 + 暂缓说明），planning doc §5.1 CDE 行 staging 列同步。3 个新 qtype 增立：cde_clinical_trial_implied_license / cde_priority_review / cde_conditional_approval。
- **2026-10-19（三十二）**：**domain-spec v2——扩充轮 qtype 闭集对账 + 主体五轴登记收口**。扩充轮各发射 commit 只同步了 export.mjs 轴集合与 §5.2 词表，spec 落后一拍，本批收口：①**qtype desc 重写**——弃内联样本清单（stale-prone，旧清单混有改名前值 `cn_drugprod_license_hubei`/`cn_devprod_license_hubei`），改为指真源：§5.2 受控词表（本批后已用 29 值 + 待立 9 值）+ export.mjs QTYPES 轴映射 + facets 看全集；**province desc** 同步（湖北线→湖北/苏州线 + 医政名单 34 省级闭集）。②**§5.2 补 2 缺行**：`cn_hospital_grade`（机构轴活值，export.mjs 在列而词表漏登）、`us_npi_ind_enrollment`（person 轴立行，批发射以 facets 为准）。③**对外版 §4.1 对齐**：subject_kind 行三轴→五轴、qtype 行 25+ 值→已用 29+待立 9。④version 1→2、updated_at 2026-10-19。**范围裁定**：`clinical_trial` record_kind 维持不进 spec（启用=对辩项 §12.3-1，不随本批）；早期「spec mojibake」判断经复测撤销（origin/main blob 干净，前次 UnicodeEncodeError 系读取方式误报）。staging 行数不变（3,627,457）。
- **2026-10-19（三十一）**：**CDR-ADR 通报 staging 发射——药物警戒负面线落账 + product 主体粒度立轴**——`2026-10-16-bulletin-v21`：**45 行 qualification（product 主体）**，qtype `cn_drug_adr_bulletin`（负面极性），一行 = 一（期×药品）信号，覆盖期 17 + 36→77（一期一文件 43 篇，双药期拆行）。**药品名两级抽取**：通用正则（动词→风险触发词截断 + `和` 拆双药 + 剥「中西药复方制剂」前缀/「严重/反复使用」尾缀）+ EXCEPTIONS 精修 7 期类级别怪题（他汀/质子泵/曲美他嗪/珍菊降压片等）；「及」不可拆实证（何首乌**及**其成方制剂）。**风险词表闭集 31 词→15 类**，risk_category 零 null。**病例统计按句归药**：句内药名内联（「有关喜炎平注射液的病例报告共计1476例」）→ report/serious/death 三计数；句形双形 + 负向后顾防「严重病例报告」误吞（第 59 期实证）+ 儿童子集句 max() 吸收（第 43 期 8146/893）；20 行带计数、9 行旗标（8 curated + 1 partial）全可解释。**product 粒度立轴**：export.mjs PRODUCT_QTYPES 分支（subject_kind=product 单列，domain-spec 同步——facility/product 两轴同日立）；status 不发射（信号无证照生命周期）、identifiers 空（L2 名称对齐）。staging 总行 3,627,412 → **3,627,457**。README/§4/§5.2 同步。
- **2026-10-19（三十）**：**CMS 主站 POS/CLIA staging 发射——美国医疗设施全宇宙落账（staging 域史上最大单批）**——`2026-10-16-cms-main-v21`：**803,330 行 qualification（facility 主体粒度首立）**（§5.2 立行 2 qtype：`us_facility_medicare_enrollment` 122,271 = POS 双系 QIES Hospital_and_other 44,707（`source_system=qies`）+ iQIES 77,564（`source_system=iqies`，**非 H&O 子集**——hospice/HHA 面互补，重叠设施双行保留 L2 按 CCN 合并）；`us_lab_clia_certification` 681,059 = CLIA 实验室全宇宙含终止史，identifiers 挂靠医院 CCN 联结边 264,456（AFFILIATED 1..8 + CROSS_REF）→ 实验室↔医院关系候选）。**码值语义三实证**：①`PGM_TRMNTN_CD` 00/空/Not Available=在营、其余码=终止（H&O 00:26,391 ↔ 空终止日 26,392 互证；初版「非空即终止」全错——00 是主流在营码）；②`TRMNTN_EXPRTN_DT` **双语义**：配终止码=终止生效日、无码有值=**认证有效期至**（CLIA 68 万行全员有值、top=未来日 2026-08-31 坐实——初版按终止日解致全批误判 terminated）；③日期双形 MM/DD/YYYY（iQIES）+ YYYYMMDD（CLIA/H&O）+ `Not Available` 哨兵。状态精确对账：POS active 81,985（26,391+55,594）/ terminated 40,286（18,316+21,970）；CLIA active 301,760 / terminated 379,299。**设施粒度立轴**：export.mjs `FACILITY_QTYPES` 分支首立（subject_kind=facility 单列，domain-spec 同步）；红线纪律：电话/传真不采 + 源 CITY_NAME 粘接电话 1 例剥净（Athens 706-229-6944）；POS 服务码 400+ 列不发射（属性面对辩另立）；**HCRIS 14 财年成本报告不在本批**（attribute_fact 白名单对辩前置，同质量面先例）。staging 总行 2,824,082 → **3,627,412**。README/§4/§5.2 同步。
- **2026-10-19（二十九）**：**医政司名单 staging 发射——中国医院线国家级名单/帮扶关系批落账**——`2026-10-16-nhc-yzygj-rosters-v21`：**12,739 行 qualification**（§5.2 立行 2 qtype：`cn_hospital_national_program` 6,062 = 17 件国家级名单/试点成员附件（日间手术/达标县医院/千县工程/分娩镇痛/血液病/恶性肿瘤协作组/满意度/旗舰/监测点/介入基地/航空等）；`cn_hospital_county_support` 6,677 = 5 件帮扶关系表（2016 表 800 · 2017 调整 209 · 2019 再调整 1,599 · 十四五 1,943 · 十五五 2,126），fact 带 partner_hospital/partner_province）；staging 总行 2,811,343 → **2,824,082**。**四格式抽取器落地**：pdf 线性流 chunkBySeq / **pdf 坐标重建 `pdf-table.py`**（序号=县组 y 锚 + 医院/支援词最近锚归组 + 组内 y 邻近配对 + 换行续片粘接；十五五 2,126 对 vs 线性法 1,041——**线性法换行丢失近半被坐实翻倍**，1,093 序号组全中）/ docx zipfile w:tr 表头驱动 / doc Word COM（`doc2txt.ps1`，\x07 胞标剥离）。**省份 34 省级闭集枚举**（含兵团简称别名）规范化 + 表头词黑名单防页码毒化；qa province_missing 62（61=旗舰公示无省份列，真实缺失）；export.mjs INSTITUTION_QTYPES 同步 +2。**backlog**：正文内嵌表名单（器官移植/紧密型集团试点城市/疼痛试点）0 附件仅 text_head，须 CDP 回补全文后再发；帮扶对端（支援三级医院 2,000+ 家）可从关系表反查主体化，随 L2 对齐排期。
- **2026-10-19（二十八）**：**中国经营流通侧立源收官 + 医政司/UDI 双补齐**——①**苏州 scjgj 单点全收**（`yahgs.scjgj.suzhou.gov.cn:8040` 六类目 37,334 条零失败，去重企业 15,201 家；二类经营备案 13,826 + 三类经营许可 4,923 + 一类产品备案 12,163 + 网售告知 4,520 + 一类生产备案 1,076 + 药品经营许可证 826）+ **staging 发射** `2026-10-19-suzhou-scjgj-v21`：37,334 行 qualification，§5.2 立行 6 qtype（trade_license 待立槽位转正 + 5 新 qtype，hubei 先例路径）；56 类 4,520 行带 USCC 强键，余类目源表无此列=真实缺失（promote 名称对齐，同 hubei 器械表）；查询平台快照型 period_type=snapshot；55 类产品级字段入 fact.product_*（产品行不另立 subject）；staging 总行 2,774,009 → **2,811,343**。**单点裁定**（2026-10-19 用户：「省级的没必要现在做，不然每个省代价太大了」）——苏州即止不逐省复制，同省级医院线裁法，memory `province-replication-cost-ruling`。②**医政司公告收官**（1f43a49）：政策文件 1,378/1,380 + 工作动态 911/913（99.8%），附件 1,100+（~1GB 真 PDF/Excel 含帮扶关系表 3,783 医院边）——**毒页登记+页签复活机制**入库（确定性崩溃页跳过+≤8 次复活，memory `nhc-ruidao-cdp-recipe` 3b）。③**openFDA UDI raw 收官**（f1e339d）：5,182,695 条 / 52 分片 / 1.9GB（GUDID TLS 盾的干净替代），发射形状（518 万行 qualification vs 主档富化）待对辩。④修复：harvester manifest 条目漏 sha256（v2 契约违约，staging 拒收定位）→ 收割器补流式 sha256 + 存量批 11 条回填。

- **2026-10-16（二十七）**：**omnihub 在线服务层现状同步登记**——[healthcare-api.md](healthcare-api.md) 新增 §9（存储八表 DDL 摘要 / HTTP v1 读面七端点 / 导入契约十四源路由 / MCP 29 工具面 / 数据现状口径），本档 §12.1 加 omnihub 侧在线库一行（Σ≈2,146 行真实数据、测试代际清零、`d215:N`+`d216rd-*` 两代键、与 staging→leads.db 链并行）。口径声明：两轨数据同源、接口范式分轨（lead-discovery 检索契约 vs 资源型服务轨），合流后议。同日湖源五件 550 行入库（nhsa/neml/smpaa/nmpa-approval/orangebook 各 110，10-16 CN 真实数据入库+测试数据清理的下游登记）。
- **2026-10-15（二十六）**：**NIH RePORTER 重采收官（「挂重采」翻案闭环）**——根因二分实证坐实非 criteria 形状而是 **`include_fields` 参数服务端坏死**（传完整 35 字段表/前 8 字段/单字段/空数组一律返回行数对字段全无的空壳；**不传=默认全字段**）→ 修复 commit 3fc075c 撤 include_fields，重采批 `api.reporter.nih.gov/2026-10-15-reporter`（8.1GB）跑毕。终验三面全绿：①账本 1,042/1,042 齐（每条 file+url+params+records+bytes+sha256+logical_key 完整溯源）；②逐 FY 首行非 `{}` 断言 0 坏（1,042 文件全有 appl_id）；③总行数 **836,641** 与旧批正确行数口径 836,636 对账（快照间源端 +5），FY2015-2025 分布均匀（6.9万-8.2万/FY）。含 abstract 全文。教训归档：**任何 include_fields-式投影参数首次接入必须做「带 vs 不带」对照探针**（行数对账拦不住空壳——这正是上批 QA 失守原因），memory `nih-reporter-api-shape-traps` §7。SBIR/STTR（R43/R44/U43/U44 企业实体富矿）待发射期切分。
- **2026-10-15（二十五）**：**交叉引用节号对齐拆分后结构**——healthcare-api.md 14 处旧号修正（`§13-§15`→`§10-§12`、`§14.4`→`§11-4`、`§15.x`→`§12.x`）；本主档 §1.6 漏网 1 处（「§11 对外接口」→「§9 对外 API 参考」，拆分时同步遗漏）。changelog 历史条目保留旧号。
- **2026-10-14（二十四）**：**重建多法域分区 + 拆 healthcare-api.md**——d55c79a 内容（api.md §7 域结构与法域分区三型判据 + healthcare §1.6 多法域分区声明 + §2.1 法域与合规边界 CN/US/cross + §11 search `side=cn|us|cross` 必填 + 多法域独有子资源 `/healthcare/cn/holder/procurement` UC-H4 与 `/healthcare/us/holder/payment` UC-H9——不对称有意为之）此前被并行 reset 丢失，本次**重做并合并拆分**。**拆分**（与 company 主档+company-api 对外版对称）：原 §9-§12 抽至 [`healthcare-api.md`](./healthcare-api.md)（覆盖声明/快速开始/记录类型/筛选字段参考/用例矩阵/对外接口与 T 层契约/错误/数据时效），主档 §9 留指针；原 §13-§15 顺移 §10-§12（商业分层 / 合规与红线 / 现状盘点与待办）。body 内 cross-ref 同步（§15.x → §12.x 等；changelog 历史保留旧号）。
- **2026-10-14（二十三）**：**api.md §5 P1 CLI 本域落地（staging-scan 形态）**——`harvest/domains/healthcare/{export.mjs,domain-spec.json}`；db 医疗行 0 期间直查 staging 14 批 ≈222 万行（openfda 药品/orangebook/湖北药监三线/CMS 医院/NPPES org/OpenPayments/smpaa 集采），P0 入库后同命令切 db；screen 输入 identifiers 与 staging subject.identifiers 原样匹配，名称命中一律候选态（无合并层不给确证态）。
- **2026-10-14（二十二）**：**数据价值评估 + 下游 API 审计立文**（`docs/research/healthcare-增值与API审计.md`）——增值三级十件（A 级纯派生：**专利悬崖日历** OB×drugsfda×NDC 为零阻塞首发候选 / OpenPayments 跨年增量 / 产品全谱联查；B 级随发射：FDA 检查风险评分（FEI 设施键）、试验竞争谱（MeSH 前置）、药企-医院支付网络（个人红线内机构聚合）、CDMO 受托图、医院买家图；C 级：集采竞争链 / NRDL 生命周期 / 质量事件流 / 中美对齐）+ **审计 8 findings**（F1 P0：§12 与 api.md §5 引用的 `domain-export.mjs` 不在 main；F3 NPPES mixed 行 subject_kind 规则缺；F4 `product_name` 匹配语义未定义；F5 集采行跨域双暴露无条款；F6 对齐率指标缺；F7 screen 强键词表缺 npi/ccn/fei；F8 负面维度未启用=与路线一致）。**站点 data 页升级**：源矩阵每源「干什么·怎么用·raw 样本直链」（28 源挂 31 件样本，`SOURCE_PURPOSE`/`SOURCE_SAMPLES` 立表，构建期断链校验），新增「眼见为实·raw 样本包」节，build.mjs 拷 `docs/domains/samples → dist/samples`；inventory 快照随 quantdata 退役刷新（58 源）。§4.3 样本包计数同步（11→15 件）、§15.2 加行动项 13。
- **2026-10-14（二十一）**：**样本包补件 5 源 + 1 缺陷坐实**——FDA 检查（4 CSV 各前 4 行并档 `fda-inspections.headers-rows.txt`）、NMPA 质量公告（1 份批次明细 `nmpa-quality-batch.docx`）、NRDL 商保创新药目录（2025 新设目录形态整份 267KB）、drugspend（4 CSV 表头并入 `cms.headers.txt`）、湖北药品核发（13 列 .xls 变体回归锚）——样本包 11→15 件。**NIH RePORTER 批 `2026-10-14-reporter` 实查全空**：FY2015-2025 全部 jsonl 每行字面 `{}`（836,636 行无一真实记录），v2 API 形状陷阱坐实（错形状静默忽略）——样本无法切，**挂重采**，缺陷注记入样本包 README。
- **2026-10-14（二十）**：**美国 Tier-2 开垦 2/3 + 1 归档**（用户裁定补做）——**FDA Purple Book** raw ✅（批 `purplebooksearch.fda.gov/2026-10-14-pb`：downloads 目录页→accessdata 月度 CSV，2026-09 全库 476KB，只收最新月=全库快照，80 个月历史可回溯未收；xlsx 同构不收）+ **NIH RePORTER** raw ✅（批 `api.reporter.nih.gov/2026-10-14-reporter`：v2 API 免 key，`offset≤14,999` 限制下按 **FY×org_states/org_countries 分区**流式拉 FY2015-2025 全量 ~85 万项目（含 abstract 全文），limit=500+sort appl_id 稳定翻页，1rps 礼貌限速，逐 FY QA 对账 qa-summary.json；ExPORTER 批量 zip 旧址 TLS 死不走；SBIR/STTR（R43/R44/U43/U44）是企业实体富矿）+ **HRSA 340B 归档 parked**（opais Blazor/SignalR 真浏览器（CDP）也 Access Denied + azureedge CDN TLS 重置=本机出口被 HRSA 封锁，换出口环境再开垦；探针 tmp/probe-hrsa-340b/）。§4.4 三行状态落账。美国 raw 面 Tier-1+2 至此除网络封锁件外全收。
- **2026-10-14（十九）**：**§5.6-J 湖北省局生产许可 staging 双发**——药品 `drugprod-hubei-v21` **1,505 行**（有效 130/变更 1,372/注销 3；USCC 100% 作 identifiers 强键）+ 器械 `devprod-hubei-v21` **1,296 行**（有效 1,257/注销 39；**源表无社会信用代码列**，uscc_missing 全量旗标=真实缺失，promote 侧名称对齐）。qtype 立行 `cn_drug_production_license`/`cn_device_production_license`（§5.2）；期次类型按标题关键词（核发/变更/注销/信息公告），通知类跳过；Excel 序列号+中文日期双格式归一；药品三型 13/9/11 列、器械两型 11/9 列逐型归位。配套 **`harvest/shared/xls-extract.py`** 立文（.xls=xlrd 1.2.0+encoding_override 吃 BIFF8 中文 / .xlsx=openpyxl，表头探 3 行防首行大标题，datetime→ISO——旧 .xls 中文解析三件套记忆已存）。staging 总行 2,771,208 → **2,774,009**。B 证=受托生产 CDMO 关联 → relationship_assertion 对辩候选。
- **2026-10-14（十八）**：**§13 L2 归属纠错**——`open.pharmcube.com` 实为**医药魔方**（`CNApprovalBasicInfo` 是其接口，此前误记摩熵）；摩熵开放平台实为 `open.bcpmdata.com`（原药融云），且其 API 是**表文件同步式**（返回 OSS 整表地址，非逐记录 REST）。L2 行与 P2-9 已改；全量竞品 API 形态对照立文 `docs/research/竞品API对标.md`（企业线：企查查/天眼查/启信宝/Apollo/ZoomInfo；医药线：医药魔方/摩熵/药智/Citeline）。
- **2026-10-14（十七）**：**§9-§12 对外接口四节立文（api.md 总纲照抄，company/esg/legal 同构）**——§9 受控筛选字段（record_kind=`qualification`/`procurement` 已启用，clinical_trial 与负面维度立名未启用不进 spec；`subject_kind` 机构/企业出口闸门；`payment_amount_usd` 值必伴 unit:USD；`company_registration_country` 美线近空如实声明）；§10 用例矩阵（UC-H1~H8 沿用编号收编 + 新增 UC-H9 OpenPayments KOL 投入，阶段列如实标 P0 阻塞）；§11 对外接口（`/healthcare/search|read`，机构主体可直读，`GET /company/{id}/facts` 委托）；§12 domain-spec 与 CLI 五例。旧 §9 SQL 用法节撤并（语义警告收编进矩阵验收要点），原 §10-§12 顺移 §13-§15。
- **2026-10-13（十六）**：**§5.6 P1 发射 I 收——FDA Orange Book 73,464 行 qualification（产品/专利/排他期三面）**——1 月度 OB 件 = 1 批，3 个 `~` 分隔 .txt 文件 3 个 qtype 区分：products.txt 48,761 行（`us_ob_product`，14 字段含 Applicant/Ingredient/DF;Route/Trade_Name/Strength/Appl_Type/Appl_No/Product_No/TE_Code/Approval_Date/RLD/RS/Type/Applicant_Full_Name，DF;Route 字段内 `;` 拆 dosage_form + route）+ patent.txt 22,303 行（`us_ob_patent`，10 字段含 Patent_No/Patent_Expire_Date_Text/Patent_Use_Code/Delist_Flag）+ exclusivity.txt 2,400 行（`us_ob_exclusivity`，5 字段含 Exclusivity_Code/Exclusivity_Date，码系 NCE/ODE/ODE*/M-/RTO 等）。实施：products.txt 1 遍扫攒 applKey → applicant 查找表 → patent.txt + exclusivity.txt 反查 subject.name = 申请人法定名（27,376 个 applKey → 1,911 个 Applicant 法定名）。**实测：2026-10-13 批 exclusivity.txt 有 74 行原档重复**（同 appl+product+code+date 多次出现，疑似 delist+add 历史轨迹）——后行 source_row_key 加 `#N` 后缀区分 + `source_row_dup` 旗标，staging 阶段不去重（保留源结构）。**关键产出：patent_expire_date 是专利悬崖日历主维度**（仿制药入场时机信号，UC-H7 相邻）。**跨源 join 通道：applKey（Appl_Type+Appl_No 如 N020610）↔ openFDA drugsfda.application_number**——同批准号下 OB 给出 patent/use_code/exclusivity 全谱，drugsfda 给出申请日/活性成分/剂型，1:N 联查（25,394 批准号 ↔ 48,761 OB 产品）。country_code 全 null（无源字段，靠 L2 名称对齐）。period_type=snapshot，as_of_date=批日（OB 月度快照，跨批比较得专利/排他期滚入）。§4.1/§5.2/§5.6-I 同步（3 个新 qtype 加 §5.2 表），staging 总行 640,306 → 713,770。Orange Book README 同步加 staging 段（3 文件表 + 源行重复实测 + 跨源 join 通道）。
- **2026-10-13（十五）**：**§5.6 P1 发射 H 收 + Tier-1 首开垦**——**CMS OpenPayments 公司侧聚合 8,358 行 qualification**（3 年×3 file_type）：General Payments 6,257 行（`us_openpayments_general_annual`，3 年 14.7M/15.5M/16.1M raw → 各 ~2,100 mfrs 聚合）+ Research Payments 1,758 行（`us_openpayments_research_annual`）+ Ownership Interest 343 行（`us_openpayments_ownership_annual`，按 mfr_name 聚合因 CMS 无 mfr_id 列）。**架构关键选择：只发公司侧，subject=Applicable_Manufacturer/GPO，个人明细（医生 NPI/姓名/地址/州）全留 raw**——L1 法定公开数据，但本仓是公司侧产品按 §11.4 红线处理。流式读：3 个 unzip -p 子进程 + 内存按 mfr_id 聚合（~2,500 mfrs × ~10 字段 = <1MB 内存），压缩比 ~6,000:1（16M GNRL → 2,026 staging 行）。字段：subject.identifiers=`openpayments_mfr_id`（CMS 内部 ID 非强键，靠 L2 名称对齐），fact={qtype, program_year, file_type, total_amount_usd, record_count, unique_recipient_count（NPI 唯一计数不入 payload）, breakdown_by_nature top-25, breakdown_by_form top-10, top_recipient_states top-10, mfr_state, mfr_country_raw}，`country_code` 全 null（源端 mfr_country 是「United States」全名非 2 字母 ISO）+ `country_unresolved` 旗标，下游 L2 段按 mfr_name 解析到企业主档后再回填国别；`period_type=annual` period_start/end=`<YYYY>-01-01/12-31`；3 年 = 3 个 staging 批（`<raw批>-<YYYY>-v21`）互不覆盖，跨年比较得 KOL 投入强度增量。OpenPayments 整批合计 $38.3B（2023: $12.2B / 2024: $12.5B / 2025: $13.6B）。§4.1/§5.2/§5.5/§5.6-H 同步（3 个新 qtype 加 §5.2 表 + OpenPayments 公司年度聚合幂等键 `(company_id, qtype, license_no=openpayments_mfr_id, period_end)`），staging 总行 2,762,850 → 2,771,208。OpenPayments README 同步加 staging 段（3 端点表 + 设计口径 + 缺失/退化注）。
- **2026-10-13（十四）**：**§5.6 P1 发射 E/NDC 收 + EIN 强键复测失败**——**NPPES 1,982,130 行 qualification**（`us_npi_org_enrollment`）首跑：双 zip 流式（`splitResultsToJsonl` 同款机制 + 11.7GB CSV → 9.85M 行 → Entity Type=2 过滤 1.98M 行 → 1 错 31 去重 → 1,982,130 发射）。字段：subject.identifiers={npi,ein?}，fact={qtype, license_no=npi, enum/last_update dates, deactivation, taxonomy_code_1, license_number_1, license_state_1, is_organization_subpart, parent_organization_lbn/tin, other_org_name + type, address_line/city/state/postal/country}，`country_code='US'`（practice location country code 空=美国境内），entity_grain=mixed（机构+企业），period_type=snapshot，as_of_date=批日。**关键发现：EIN 强键复测失败**——前测报「EIN 填充率 100%」是列非空判定（`<UNAVAIL>` 占位算非空），实测 15,178 组织行 = 0% 真实 9 位 EIN，**100% 是 `<UNAVAIL>` 字面占位**（CMS 对未公开 EIN 的统一口径）。`ein` 强键提名**撤回**，§5.3/§5.6-E/§12.3-1 同步修订——**美国线 L1 撞键仍无源**，UC-H2 短期无解，开放三替代路径：① SEC CIK 子公司英文名别名（已有 47,362 关系）；② NPPES othername 副表叠 DBA；③ NDC `spl_set_id` 串到 drugsfda 同源 join（已有 13.8 万→2.5 万通道）。**NDC 138,339 行 qualification**（`fda_drug_ndc`）同期收：drug-ndc zip 流式切 jsonl（138K 行），labeler 目录型——subject=labeler_name，fact.license_no=product_ndc，字段={brand_name/generic_name/brand_name_base, active_ingredients 拼接字符串, unii, pharm_class_epc, dosage_form, route, product_type, marketing_category, marketing_start_date, dea_schedule, application_number→drugsfda 同源 join, finished}。**跨源 join 通道：NDC.application_number ↔ drugsfda.application_number**——同批准号下所有 NDC 上市状态可联查（13.8 万产品-成分-Unii-EPC 落到 2.5 万批准号）。§4.1/§4.3/§5.1/§5.2/§5.5/§5.6-E 同步（`fda_drug_ndc` 待立→已用 138,339，`us_npi_org_enrollment` 待立→已用 1,982,130，加 NDC 幂等键 `(company_id,qtype,license_no=ndc)`、NPPES 幂等键 `(company_id,qtype,npi)`），staging 总行 640,306 → 2,762,850。两 README 同步加 staging 段（openfda 5 端点表 + nppes 唯一数据集表 + EIN 复测失败注）。
- **2026-10-13（十三）**：**§5.6 P1 发射 A/D 双收**——按 §5.6 排序首推 A 落地：**openFDA `device/registrationlisting` 429,318 行 qualification**（`fda_device_listing`），双 zip 流式切 jsonl（250K + 86.25K 行），登记×产品拆行（avg 1.28，max 78，7 行空 products 跳），字段表按 §5.6-A 实发：`registration.{name,registration_number,fei_number,iso_country_code,city,state_code,zip_code,postcode,address_line_*,us_agent.name}` + `establishment_type[0]` + `products[].{product_code,openfda.{device_name,device_class,medical_specialty_description,regulation_number},exempt}` + `reg_expiry_date_year` + `status_code→active` + `owner_operator.{firm_name,owner_operator_number}`，address_country 照例不写 country_code（属机构地址非 FDA 国别，跨国器械企业来美销售一律 null + `country_code_unresolved`），`us_agent` 缺失仅对外国企业 flag `no_us_agent_foreign`（US 国内企业本就无 us_agent）。D 同步收：**CMS Hospital_General 5,419 行 qualification**（`us_hospital_medicare_cert`），CSV 引号感知切行，CCN 入 `identifiers[]`+ `fact.license_no`，`period_type=snapshot`、`as_of_date`=批日，quality 计数列暂不发射走 attribute 白名单对辩，Telephone Number 不采。§4.1/§4.3/§5.1/§5.2/§5.5 同步（`fda_device_listing` 待立→已用 429,318、`us_hospital_medicare_cert` 待立→已用 5,419、加注册类幂等键 `(company_id,qtype,license_no,product_code)`），staging 总行 205,569 → 640,306。两 README 同步加 staging 段。

- **2026-10-13（十二）**：**医疗器械线 raw 补全（CN 侧生产+抽检双面）**——两采集器加 `--kind=device` 开关同域双批：NMPA 器械抽检 `2026-10-13-quality-dev`（155 期 24MB 190 附件，国家医疗器械监督抽检结果+临床试验监督抽查，列 `ylqxggtg/ylqxzhlgg`）+ 湖北省局器械生产许可 `2026-10-13-devprod-hubei`（59 期 6.6MB，信息公告/注销两型，与药品线共享 `qtzdgkwj.json` 账本锚）。due 标记双埋（医疗线巡检 28 行 ok）。美侧器械 raw 已有 openFDA 66 分片 + FDA 检查（product type 含 Devices）覆盖，中美器械线 raw 至此对称。§4.2 两行新增、§4.5 两行新增。

- **2026-10-13（十一）**：**Tier-1 七件全收**（当日 7/7）。中国侧两件收官：**NMPA 药品质量公告** `2026-10-13-quality`（161 期 12MB，档案回溯至 2005 年第 67 期——比列表首页所见 2016 更深；190 个 docx 批次明细；静态翻页零盾）+ **湖北省局《药品生产许可证》公告** `2026-10-13-drugprod-hubei`（68 期 7.9MB；通道=JS 装载栏目背后的静态 JSON 全量账本 `qtzdgkwj.json` 1,001 行筛 68 期；xlsx 明细实测字段：证书号码/企业名称/**统一社会信用代码**/法定代表人/分类码/生产范围——B 证=受托生产 CDMO 关联信号）。国家局 datasearch 聚合门户有 JS 盾（412）弃走，试点省=湖北。§4.2 两行新增 + 基药目录行改单列、§4.4 进展 7/7、§4.5 两行 ✅、§5.6-F 口径贯通（risk 面对辩前置，中美负面线对称）。

- **2026-10-13（十）**：Tier-1 开垦 5/7——**FDA 检查+执法**落地。通道非平凡：datadashboard.fda.gov 无静态下载件（页内 xlsx 兜底链接已 404），实为 **Qlik Sense 引擎导出**——`/content/Apps/app.txt` 挖 app GUID → 两个 .htm 页锚点挖表对象 ID → `wss://…/hdr/app/<guid>` 匿名会话 `OpenDoc→GetObject→ExportData`（**qFileType 枚举必须 `CSV_C`**）→ tempcontent 一次性 URL 浏览器 UA 下载。四件套 `2026-10-13-inspections`（141MB）：检查分类 333,333 行（FY2009-2027）、检查引证 282,185 行、483 索引 2,136 行、执法行动 177,885 行（警告信 177,559 + 禁令 244 + 查扣 82）。manifest 以 `qlik://` logical url 幂等记账；due 标记 quarterly 已埋（§4.5）。剩余：NMPA 质量公告、省局药品生产许可。

- **2026-10-13（九）**：Tier-1 开垦 4/7 落地——新增三源采集器并首批收官：**Orange Book**（`2026-10-13-ob`，月度 zip 1MB）/ **Medicare 药品支出**（`2026-10-13-drugspend`，主目录 DCAT 4 CSV 35MB）/ **医保目录 NRDL**（`2026-10-13-nrdl`，3 PDF 含 2025 新设商保创新药目录）；连同 OpenPayments（3.30GB）当日 4/7。各源 README 带 due 标记，§4.1/§4.2/§4.5 状态同步。剩余：FDA 检查/警告信、NMPA 质量公告、省局药品生产许可。

- **2026-10-13（八）**：新增 **§4.5 更新节奏表**（16 源 × 刷新形态/频率/批名/due 标记），医疗 7 存量源 README 全部埋 `<!-- due: -->` 标记接入 `due.mjs` 巡检（此前只有 ESG/法律线 9 源在巡检网内）；§4.4 Tier-1 七件经用户裁定定为 **raw 层下一批目标**（P2-11 开垦队列），逐个开垦从 OpenPayments 起。

- **2026-10-13（七）**：新增 **§4.4 高价值缺口清单（中美）**——美国 9 项 / 中国 8 项按四判据分级：Tier 1 共 7 件（OpenPayments 医生付款+持股、Orange Book 专利悬崖、Medicare 单药支出、FDA 检查=美负面线；省局药品生产许可 B/C 证=CDMO 关联、医保/基药目录准入分层、NMPA 质量公告=中负面线），全 L1 零盾，挂 P2-11；DEA ARCOS 判非 L1 放弃，chinadrugtrials 降 Tier 3（CDE 线已覆盖主体）。MR !2（§5.6+ESG 样本）已合并入远端 main。

- **2026-10-13**：立文。按 `docs/domains/_TEMPLATE.md` 骨架填写；盘点 raw 9.2GB / staging 205,868 行 / db 0 行；识别四项入库阻塞（promote 通道、幂等键、qa 门选路、集采语义）；定义 qtype 受控词表与标识三类。
- **2026-10-13（四）**：新增 **§4.3 raw 数据集盘点**（数据集粒度 × 记录数 × 键锚 × staging 归属，实测 CSV 行数与 CT 页数）；建 **raw 样本包 `data/samples/healthcare/`**（1.8MB：openFDA 10 端点切片 + ClinicalTrials 前 3 studies 全结构 + CMS 16 张 CSV 表头行 + NPPES 4 副表头与主表全列清单 + CDE 页响应 + 集采 PDF/公示页样本）——staging 设计与对辩以样本为底稿。
- **2026-10-13（五）**：样本包**迁入 git** 并脱敏压编：`data/samples/healthcare/`（37 件，E 盘）→ `docs/domains/samples/healthcare/`（**11 件 865KB**，用户裁定提交 git 且严控文件数）。合并规则：openFDA 十端点并一个合法 JSON、CMS/NPPES 表头各并一个清单文件、PDF 留 2、湖北布局变体留 2；NPPES/CMS person 级数据只进表头，CT 样本 phone/email/fax 置 null。E 盘旧包删除，git 版为唯一家园。
- **2026-10-13（六）**：新增 **§5.6 P1 发射设计（逐数据集）**——7 个待发数据集按样本实见字段给出发射单位/落位/幂等/qa 规格：registrationlisting（登记×产品拆行）、CDE clinical（等爬取收官）、ClinicalTrials（借 1stAuthor 字段表，`ct_study` 起步口径）、CMS 医院主档（质量面走 attribute 白名单）、NPPES 组织行、enforcement（对辩前置）、affiliation（**红线推导不可建边，关闭**）。**实测 NPPES 组织行 EIN 填充率 100%**，`ein` 提名入强键注册表（对辩）——美国线对齐天花板松动；§5.2 增 `us_hospital_medicare_cert`/`ct_study` 待立行。
- **2026-10-13（三）**：对标 1stAuthor 数据接口（`docs/research/1stauthor-接口范式对标.md`）——确认我们的"域=垂直、主键=企业"与它"域=语料、主键=文档"是两种架构，不能照抄；引入字段级模型标记 `_enrich`、facets、未声明字段报错三项待办；ClinicalTrials 与 openFDA 补字段清单挂到 P1-8。
- **2026-10-13（二）**：用户裁定**医院线并入 healthcare**（领域=顶层，其下分药品/器械/医院/试验/风险/关联子线，§2 新增子线表，§12.3-4 结案）；修正湖北 staging 实数 **1,973 行**（td 型表头行混入剔除，原记 2,272）；CDE 批次归一（误开的 `2026-10-13-cde` 并回 `2026-10-12-cde` 续采）；staging 总数改 205,569。
