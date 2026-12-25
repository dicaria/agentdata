# 医疗域存储与接口设计（healthcare storage & API design）

> 状态：提案（2026-10-14，待 svc-reviewer 复核 + 用户拍板 §6 清单）
> 上游事实源：`docs/domains/healthcare.md`（领域边界/五类主体/六条子线/合规红线，2026-10-13）
> 范式对齐：`docs/company-master-data-design.md`（主数据模型）、`docs/data-storage.md`（写者矩阵/竞写规则）、
> `docs/staging-schema.md`（v2.1 行契约）、`docs/import-view.md`（导入包契约）、`docs/pipeline-v2-design.md`（五段管道）、
> `docs/research/ESG法律线-使用场景与接口设计.md`（对外接口先例：三动词/filters/domain-spec，2026-10-13 已裁决范式）
> 立日：2026-10-14。只读调研产出，未动仓内任何既有文件与 data/staging/db。

## 0. 结论先行

1. **单库扩展，不开新库**：医疗数据全部落 `db/leads.db`（复用 company/identifier/qualification/procurement 实体与事实层），零新表。拆库=自毁 UC-H7 跨域双信号（本域唯一别人做不到的用例），且要复制整套实体对齐管道。容量无虞：全部待发数据集合计 <200 万行，同库 UK 线已验证 4,200 万行。
2. **入库通道是唯一 P0**：三批 staging 共 205,569 行已发射，`db/leads.db` 医疗行 0——v2.1 promote 只有 cninfo 一家（`harvest/cn/cninfo/promote-staging-v2.mjs` 无 qualification/procurement 分支），v1 `promote.mjs` 有分支但不认 v2.1 行形、country 写死「中国」、幂等键吞批件（§1.3）。修法：promote-staging-v2 从 cninfo 目录提升到 `harvest/shared/`，新增通用 qualification/procurement 分支（§3.1）。
3. **P1 零新表、八列扩展（qualification 六列+procurement 一列+company 一列）+ 产品批件全字段落库（用户裁定 2026-10-14）**：产品与批件是本域主要入库内容，样本字段除敏感清单外**全量落库**（§2.9 逐源清单）——载体=事实行 `detail_json` 全字段保真 + 受控列查询锚。qualification 加 `product_name/product_no/valid_from/valid_to/source_row_key/detail_json` 六列，procurement 加 `detail_json` 一列，company 加 `subject_kind` 一列——每列过极简三问且有 UC 锚定（§2.2/§2.5）。时间线与产品批件**不立新表**：时间线=事实行按事件日排序的查询投影，批件×产品=一行事实（license_no 批件键 + product_no 产品键，多产品批件拆行，§2.6）。
4. **幂等双键**：同批重跑=按 (batch, source_row_key) 清场重插；跨批事实去重=部分唯一索引 `(company_id, qtype, license_no, COALESCE(product_no,''))`（**批件×产品粒度**）——这是域文档 §5.5 警告的「20 个 ANDA 被吞成 1 行」坑的正面解（§2.4）。
5. **查询接口 P1 用既有 CLI**：`lead-export.mjs qual` 子命令在医疗行入库当天即零改造可用；对外 HTTP/MCP（三动词+domain-spec）与 ESG/legal 同批走 P2，不提前（§3.2）。
6. **分期**：P1 发射器全字段修订+产品拆行重发 → 打通 promote → 三批入库（中 3,028 原样 + 美 openFDA 拆行后行数）→ P2 扩量（registrationlisting / ndc / CDE / CT / NPPES / CMS / enforcement）→ P3 出口增强。每期验收判据见 §4。

## 1. 数据画像（2026-10-14 实测盘点）

### 1.1 三层现状

| 层 | 实测 | 来源 |
|---|---|---|
| raw（医疗相关） | 约 **12.7GB**：9.2GB 存量（openFDA 4.1G · ClinicalTrials 2.8G · CMS 1.2G · NPPES 1.1G · CDE 116M+ 续采 · 医院 28M · 集采 4.5M）+ Tier-1 七件 3.5GB（OpenPayments 3.30G · inspections 141M · drugspend 35M · quality 12M · drugprod-hubei 7.9M · nrdl 2.8M · ob 1M） | 域文档 §4/§12.1（2026-10-13 盘点）+ 各源 README |
| staging | **205,569 行 / 三批**：openFDA 202,541 qualification（`fda_drug_approval` 25,394 · `fda_device_510k` 176,299 · `fda_device_pma` 848）+ SMPAA 1,055 procurement + 湖北卫健 1,973 qualification（`cn_hospital_practice_license`） | 同上；行形经发射器代码复核（§1.2） |
| db | **医疗行 0**（库内 qtype 无 `fda_*`/`cn_hospital_*`）。库背景：company 245,361 · qualification 475,298 · procurement 144 · company_relationship 47,362 | 域文档 §12.1；DDL 真源 `harvest/shared/db.mjs` |

> **实测环境注记**：数据根 `E:\AIProjects\company-mining` 在本次设计会话机器上未挂载（2026-10-14 实测：E 盘不存在，`.env` 缺失，lib.mjs 回落仓根），staging/db 行数无法当场 SQL 复核。上表以域文档 2026-10-13 实测盘点为基准，**git 内可见物（发射器/DDL/promote 代码、样本包 11 件 865KB）已逐一复核且口径一致**；落库前重跑 §4 的对账门即可终验。这不影响本设计——路径经 `harvest/shared/lib.mjs` 的 `DATA`/`DB_PATH` 解析正是为数据根可迁移而设（data-storage.md §1）。

### 1.2 staging 行形实况（三源发射器代码复核）

三批全部走 `harvest/shared/staging-write.mjs`（v2.1.2 行契约 14 字段），写手闸已强制：拆行键批内唯一 / quote≤300 / sha 64hex / period_type 与期间字段齐备性。

| 源 | rec_type | subject | fact 要点 | qa flags |
|---|---|---|---|---|
| openFDA core | qualification | `{name: 申请人英文名, identifiers: []}`（**无强键**） | qtype/license_no=申请号·K号·PMA号/year/product_name/dosage_form/route/device_class/authority='US FDA'/approval_date/period_type=snapshot/as_of_date（**子集——P1 修订为全字段+产品拆行，§2.9**） | `country_code_unresolved`（drugsfda/pma 全量；510k 有 2 字母国别才填）+ `company_name_suffix_unverified` |
| SMPAA 集采 | procurement | `{name: 中选企业, identifiers: []}` | project=「第N批…（GY-…）」/item=「品种｜企业」/plan_month=公布月/buyer=联合采购办公室/policy/product_name/spec_note/entrusted_note/alt_name/joint_filing/lot_no/purchase_file_no | `procurement_winning_notice` · `pdf_table_extract` · `entrusted_production` · `joint_filing` |
| 湖北卫健 | qualification | `{name: 机构名, identifiers: []}`（**医院无 USCC，预期**） | qtype/license_no=null/year/province='湖北'/permit_content/address/legal_representative/person_in_charge/approved_at/valid_from/valid_to/issue_no/authority | `subject_institution_not_company` |

样本包（`docs/domains/samples/healthcare/`）复核两个关键判断：CDE `getApprovalList` 响应确无企业字段（受理号/药名/类型/日期四元，发出来即无主事实）；`getPostMarketList` 的 `companys` 以 `;` 分隔多主体且常见 `/`、`无`、`-`、`----`、`不适用` 占位前缀（发射时须剥）。

### 1.3 通道缺口（代码级证据，设计靶点）

| # | 缺口 | 证据 | 后果 |
|---|---|---|---|
| 1 | v2.1 promote 无医疗分支 | `promote-staging-v2.mjs` 仅 cninfo 六种 rec_type（listing_fact/attribute_fact/concentration_fact/relationship_assertion/contact_point/company_text_fact），实体解析写死 stock_code | 205,569 行零入库路径 |
| 2 | v1 promote 不认 v2.1 行形 | `promote.mjs:44` 读 `r.payload`（v1 扁平），v2.1 行是 `subject`/`fact` 嵌套 | 即使跑也全行报错或空转 |
| 3 | v1 country 写死 | `promote.mjs:47` `country: '中国'` 硬编码 | FDA 申请人被标成中国公司 |
| 4 | v1 幂等键吞批件 | `promote.mjs:49` 查重 `(company_id, qtype, batch)`，openFDA 行 fact 无 batch（=null） | 同一药企 N 个 ANDA 只入 1 行（域文档 §5.5 坑） |
| 5 | 集采主体未映射 | v1 procurement 分支 `winner_id` 恒 NULL，中选企业混进 item 文本 | UC-H4「谁中选」查不出 |
| 6 | 机构极性无载体 | company 表无「机构非公司」字段；qa flag 只在 staging 行内 | 出口层会把医院混进企业名录 |

## 2. 存储设计

### 2.1 选型：leads.db 单库扩展，不开新库

| 维度 | 单库扩展（采纳） | 独立 healthcare.db（否决） |
|---|---|---|
| UC-H7 双信号 | `qualification × company_relationship` 一条 join（域文档 §9.2 SQL 直接成立） | 跨库 join 不可用，杀手锏用例需应用层拼装 |
| 实体对齐 | 复用 `upsertCompany` L1/L2/L3 与 identifier 注册表（db.mjs:339） | 整管道复制，双份 name_match_log/entity_match_case，对齐状态分裂 |
| 写入通道 | promote 唯一写入口不变（data-storage.md §2 写者矩阵） | 第二写入口，竞写规则重谈 |
| 容量 | 全部待发集合（三批 20.6 万 + registrationlisting 33.6 万 + CT 60.7 万 + CDE 2.5 万 + NPPES org + enforcement 约 24 万）≈ **<200 万行** | 同库 UK 线已实证 42,135,886 行/843 片量级（import-view.md §8.9），余量两个数量级 |
| 检索 | FTS sidecar、投影视图沿用 | 全套重建 |

否决新库。与既有裁决一致性：data-storage.md「`db/leads.db` 是唯一正式查询库」、company-master-data-design §2「promote 是唯一写入口」、staging-schema §8 迁移项也只谈 company.country 清洗不谈分库。

### 2.2 表结构：复用 qualification/procurement，八列扩展（qualification 六列+procurement 一列+company 一列）

rec_type 与表同名对齐（staging `qualification`→表 `qualification`、`procurement`→`procurement`），域文档 §5.1 已裁决「全部复用既有 rec_type，不擅立新类型」，本设计在表侧维持同口径。

**全字段落库原则（用户裁定 2026-10-14）**：产品与批件是本域主要入库内容——源端点样本里的字段，除 §2.9 尾部敏感排除清单外**一律落库**：高频查询维度提升为受控列（本节三问表），其余全部进 `detail_json`（嵌套数组原样保真）。「全字段」纪律落在**发射器**（fact 收全，§2.9 逐源清单），不靠 promote 补数——staging 是真源，promote 只透传。与 company-master-data §7.4「qualification 迁入 company_membership」的关系：**那是全库整体迁移议程（先来源后事实再切读视图），不为本域单独提前**——医疗 P1 行写 qualification，届时随全库迁移；`detail_json` 列设计与 company_membership.detail_json（"原始载荷，筛选走受控列"）同构，迁移是平移不是重构。

每列过三问（必要/可合并/可 JSON 承载）：

| 新列 | 必要性（UC 锚定） | 为何不留在 detail_json |
|---|---|---|
| `qualification.product_name` | UC-H1 按产品名筛、UC-H6 按品种筛——两用例的第一筛选维度 | 高频筛选列，json_extract 不可索引不可直观 ORDER BY；company_membership「筛选走受控列」先例 |
| `qualification.product_no` | 批件×产品拆行的行内区分键（drugsfda `product_number`、registrationlisting `product_code`、ndc `package_ndc`）——多产品批件（多规格/多包装）并存的前提 | 幂等事实键组成部（§2.4）：唯一表达式索引需要真实列，JSON 内字段做不了 UNIQUE |
| `qualification.valid_from/valid_to` | UC-H5「有效期过期不得出现在当前结果」；gsxt 获证线（跨域）同需 | 有效期过滤是医院线主查询路径，受控列才能建索引 |
| `qualification.source_row_key` | 行级溯源锚（主数据 §3.3.1「每条事实行级溯源」）+ 同批幂等键组成部（§2.4） | 幂等必须唯一索引，JSON 内字段做不了 UNIQUE |
| `qualification.detail_json` | fact 全载荷保真（route/dosage_form/authority/permit_content/address/legal_representative/device_class…），staging 是真源但库内自足查询避免回读 JSONL | ——它就是 JSON 承载本体 |
| `procurement.detail_json` | spec_note/entrusted_note（CDMO 信号）/alt_name/joint_filing/lot_no/purchase_file_no——UC-H4 出口与受托生产关联线载荷 | 同上；受控筛选用既有 project/item/plan_month/winner_id 列 |
| `company.subject_kind` | 五类主体规则的第一条落地（机构≠公司），出口分层与 L2 对齐例外（§2.3）都依赖它 | 单枚举列，无 JSON 必要 |

不加的列（显式记录，防反复）：`authority`（低基数，detail_json 承载+qtype 前缀已可推断国别监管方）；`approval_date`（与 year 重复度高，精确日在 detail_json）；`country`（在 company 主体层，事实行不重复）。

### 2.3 实体化规则落地（域文档 §3 五类主体 → promote 行为表）

| 主体 | promote 行为 | 落库形态 |
|---|---|---|
| 药械企业（FDA 申请人 / MAH / 中选企业） | 强键撞 identifier→L1 合并；否则归一名+country L2 合并（跨批同名同国合并）。**⚠ 现状批内不必然命中（复核 D1）**：L2 探针绑 `r.country ?? ''`（db.mjs:352）而 insertCompany 写 `r.country ?? null`（db.mjs:311）——SQLite 空串≠NULL，country 未解析行（openFDA drugsfda/pma 全量 `country_code_unresolved`）同名每行各建新实体；修法二选一见 §6-12 | `company.subject_kind='company'`，qualification 挂边 |
| 器械经营/经销商（未来，带 USCC） | 同 gsxt 线：uscc 走 L1 | 同上 |
| 医疗机构（医院/护理院） | **L2 例外**：qa flags 含 `subject_institution_not_company` 的行，库内同名不自动合并——建新实体 + `entity_match_case`（kind=name_mention，候选=同名机构）；**批内**同名同国仍合并（同一分片内同名机构视为同实体的概率压倒性，且拆行键已保唯一） | `company.subject_kind='institution'`；中国医院 identifiers=[] 是预期行为（域文档 §3 注） |
| 产品/批件 | 不建实体 | qualification 行本身：license_no=批件键，product_name=产品维度 |
| 医生/患者 | 不入库（红线） | 无载体；发射端已剥（样本包 README 脱敏规则） |

country 映射：行级 `country_code`（ISO）→ company.country 中文（'CN'→'中国'，'US'→'美国'，null→null 不写）。**⚠ null/空串口径分裂（复核 D1，推翻本稿原表述）**：L2 探针绑空串（`r.country ?? ''`，db.mjs:352）而 insertCompany 写 NULL（`r.country ?? null`，db.mjs:311）——SQLite `country=''` 不命中 `country IS NULL` 行，「null 与库内 NULL 实体按空串口径匹配」**不成立**：country 未解析的同名行批内/对存量 NULL 实体都匹配不上，各自新建实体；修法二选一（L2 对齐改 IFNULL 双侧 vs promote 侧 null 统一传空串）见 §6-12。staging-schema §8 的 company.country→ISO 清洗是全库议程，不在本域先行。

`ein` 未入 identifier 注册表（域文档 §12.3-1 对辩中）——promote 强键白名单只认注册表现有八类（uscc/cik/uk_company_number/dart_corp_code/tw_uscc/kr_brn/kr_jurir_no/lei），`ein` 通过后加一行即可。

### 2.4 幂等双键（「同批清场 + 跨批事实去重」）

- **同批重跑**（writeBatch 覆盖写后 re-promote，cninfo 先例语义）：promote 开事务先 `DELETE FROM qualification WHERE batch=<batch_id>`（procurement 同理按 url 前缀清场，见 §3.1），再整批插入。行级保险：`UNIQUE(batch, source_row_key)`。
- **跨批事实去重**（openFDA 周更滚动全量，历史批件每批重现）：部分唯一索引 `(company_id, qtype, license_no, COALESCE(product_no,'')) WHERE license_no 非空`——**批件×产品粒度**：同一企业同一批件跨批重投只留一行，多产品批件（drugsfda 一号多品、registrationlisting 一登记多产品码、ndc 一品多包装）按 product_no 并存不互吞；`INSERT OR IGNORE` + 计数。批件换持有人（域文档 §3：同一批件可换持有人）时 company_id 不同→新行并存，正确。
- **医院行**（license_no=null）：不参与事实键（部分索引排除），同批键兜底；跨批同名医院本就不许自动合并（§2.3），新实体+候选是预期。
- **procurement**：`(url, project, item, COALESCE(winner_id,0))` 表达式唯一——政采行（v1，winner NULL）与集采行（winner 必有）共用一索引，item 语义差异（集采 item=品种|规格，见 §3.1 的 item 重定义）由 kind 列区分。

### 2.5 DDL 候选（完整语句，落 `harvest/shared/db.mjs` DDL 常量 + 老库 ALTER 补列，沿 openDb 现行模式）

```sql
-- ① 主体层：机构不是公司（域文档 §3 规则一的库载体；存量行默认 company 不动）
ALTER TABLE company ADD COLUMN subject_kind TEXT NOT NULL DEFAULT 'company';
-- 值域：company / institution（医院·护理院·诊所；promote 读 qa flag subject_institution_not_company 置位）

-- ② 资质事实层：六个受控/溯源列（§2.2 三问表）
ALTER TABLE qualification ADD COLUMN product_name   TEXT;    -- UC-H1/H6 产品筛选主维度
ALTER TABLE qualification ADD COLUMN product_no     TEXT;    -- 批件内产品号（drugsfda product_number / registrationlisting product_code / ndc package_ndc），拆行区分键
ALTER TABLE qualification ADD COLUMN valid_from     TEXT;    -- UC-H5 当前有效过滤（YYYY-MM-DD，源不给则 NULL）
ALTER TABLE qualification ADD COLUMN valid_to       TEXT;
ALTER TABLE qualification ADD COLUMN source_row_key TEXT;    -- = staging source_row_key（文件:行号[:机构序号]），行级溯源锚
ALTER TABLE qualification ADD COLUMN detail_json    TEXT;    -- fact 载荷 JSON（保真，不覆盖不查询不索引）

-- ③ 集采载荷
ALTER TABLE procurement ADD COLUMN detail_json      TEXT;    -- spec_note/entrusted_note/alt_name/joint_filing/lot_no/purchase_file_no

-- ④ 幂等双键（§2.4）
CREATE UNIQUE INDEX IF NOT EXISTS idx_qual_batch_row
  ON qualification(batch, source_row_key);                       -- 同批行键
CREATE UNIQUE INDEX IF NOT EXISTS idx_qual_fact
  ON qualification(company_id, qtype, license_no, COALESCE(product_no, ''))
  WHERE license_no IS NOT NULL AND license_no != '';             -- 跨批事实键（批件×产品级，§2.6 拆行）
CREATE UNIQUE INDEX IF NOT EXISTS idx_proc_fact
  ON procurement(url, project, item, COALESCE(winner_id, 0));    -- 政采/集采共用

-- ⑤ 查询索引（逐条锚定 UC，无一条冗余）
CREATE INDEX IF NOT EXISTS idx_qual_qtype_year ON qualification(qtype, year);   -- UC-H1 按类目+年份
CREATE INDEX IF NOT EXISTS idx_qual_license    ON qualification(license_no);    -- 批件反查企业
CREATE INDEX IF NOT EXISTS idx_proc_project    ON procurement(project);         -- UC-H4 按批次
CREATE INDEX IF NOT EXISTS idx_proc_winner     ON procurement(winner_id);       -- UC-H4 按中选企业反查
```

> 不建：`company(subject_kind)` 索引（低基数，全表扫过滤即可）；`qualification(year)` 单列（已被 ⑤ 复合索引左前缀覆盖）；`qualification(license_no)` 与 idx_qual_fact 部分索引的关系——后者是部分索引，全值反查需独立索引，故两者并存合法且各司其职。

### 2.6 时间线与产品批件的承载（P1 零新表论证）

领域是时间线（临床→受理→批准→集采→商业化/召回），但**每个节点本身就是一个「企业×监管事实×日期」行**——qualification/procurement 已是此形。拆「主体表+时间线事件表+产品批件表」三表=把一行事实劈成三处，join 成本与一致性负担换不来任何新查询能力：

- **时间线视图**（建议随 P1 落一个 VIEW，非新表）：

```sql
CREATE VIEW IF NOT EXISTS healthcare_timeline AS
SELECT q.company_id, c.name, c.subject_kind, q.qtype, q.license_no, q.product_name,
       COALESCE(json_extract(q.detail_json,'$.approval_date'), q.batch) AS event_date,
       q.status, q.year, q.source_url
FROM qualification q JOIN company c ON c.id = q.company_id
WHERE q.qtype LIKE 'fda\_%' ESCAPE '\' OR q.qtype LIKE 'cde\_%' ESCAPE '\'
   OR q.qtype LIKE 'cn\_%' ESCAPE '\'
UNION ALL
SELECT p.winner_id, c.name, 'company', 'procurement_' || p.kind, NULL,
       json_extract(p.detail_json,'$.product_name'), p.plan_month, '有效', NULL, p.url
FROM procurement p JOIN company c ON c.id = p.winner_id
WHERE p.kind = '中选';
-- 排序键 event_date；节点语义由 qtype 受控词表承载（域文档 §5.2）
```

- **产品批件**：一行=一个「批件×产品」事实——license_no 批件键 + product_no 产品键 + product_name 筛选维度 + status 极性 + detail_json 全字段（active_ingredients/route/dosage_form/marketing_status/device_class/regulation_number…§2.9）。多产品批件**拆行**：drugsfda 一申请多产品（products[]）、registrationlisting 一登记多产品码（products[]）、ndc 一产品多包装（packaging[]）。「产品注册主数据」独立表（药智形态）仍不立——产品维度已按全字段落进事实行，独立表只是把行内容再抄一遍。
- **负面事件（召回/违规）**：维持域文档 §12.3-2 开放问题，本设计给建议——**起步 `qualification.status='负面事件'`**（零新表，qtype 用 `fda_drug_recall` 等待立词表行），量全部落地约 24 万行后再评估独立 `risk_event`；负面行幂等键=`(company_id, qtype, license_no=事件号)`，与 §2.4 部分索引天然兼容。裁决前 enforcement 源不发射（域文档 §5.6-F 口径不变）。

### 2.7 与 company 主档的边界与复用

| 复用（不动） | 本域新增（§2.5） | 明确不碰 |
|---|---|---|
| company/identifier/company_alias/entity_match_case/name_match_log | company.subject_kind | company 固定画像列（行业等）——医疗行不写 industry，主体画像走主数据议程 |
| source_batch 状态机 | qualification 六列+procurement 一列 | company_attribute_fact——监管批准是资质事实不是画像属性不进 EAV；**例外**：CMS 质量面 8 表按域文档 §5.6-D 走 attribute 白名单（§2.9） |
| 四个 current 视图 + lead-export 出口 | healthcare_timeline 视图 | company_membership——迁移是全库议程（§2.2） |

### 2.8 竞写与并发（沿 data-storage.md 既有规则）

promote 医疗分支与 cninfo v2.1 同模式：整批单事务（busy_timeout 120s 已在 openDb 统一）、不同批跨进程安全（UNIQUE 幂等兜底）、只读查询走 `openDb(path,{readonly:true})`。医疗批量大（openFDA 单批 20 万行）——**分片事务**：每 5 万行一事务提交（pipeline-v2 §8 工程教训「大事务后台跑必死」），source_batch 状态在批尾写 promoted_v2。

### 2.9 产品与批件全字段落库清单（用户裁定 2026-10-14，样本包实测）

**裁定**：产品与批件是医疗域主要入库内容；样本实见字段除敏感清单外**全量落库**。三层载体：受控列（§2.2 三问幸存者）/ `detail_json`（全字段保真，嵌套数组原样）/ 敏感排除（本节尾）。全字段纪律落在**发射器**（fact 收全），promote 只透传——staging 是真源。

#### 已发射源修订（P1 步 2，同批覆盖重发）

| 端点 | 现行 fact（子集） | P1 补全（样本骨架实见字段，全进 fact→detail_json） |
|---|---|---|
| drug-drugsfda | license_no/year/product_name·dosage_form·route（均取 p0）/authority/approval_date | **products[] 逐产品拆行**（product_number/brand_name/active_ingredients[]（name+strength）/reference_drug/reference_standard/marketing_status 升行内字段）；submissions[] 全量随行；openfda 嵌套（manufacturer_name 等） |
| device-510k | license_no/year/product_name/device_class/product_code/specialty | third_party_flag/expedited_review_flag/clearance_type/decision_description/statement_or_summary/date_received/address_1·2/city/state/postal_code/contact；openfda 嵌套（registration_number/fei_number/regulation_number） |
| device-pma | license_no/year/product_name·device_generic/product_code/specialty | street_1·2/city/state/zip·zip_ext/supplement_type/supplement_reason/docket_number/ao_statement/expedited_review_flag/date_received；openfda 嵌套同上 |

SMPAA/湖北发射器已是全载荷（fact=源表全列+括注拆离），不需修订。

#### 待发射源映射（P2；记录数=域文档 §4.1-§4.3 实测；qtype 命名待 §5.2 词表立行）

| 源（记录数） | 主体 | 落位 | 事实键（license_no / product_no） | 敏感排除 |
|---|---|---|---|---|
| drug-ndc（13.8 万） | labeler_name | qualification `fda_ndc_directory`（§6-8） | product_ndc / packaging[].package_ndc 拆行 | — |
| device-registrationlisting（33.6 万） | registration.name + owner_operator | qualification `fda_device_registration`（域文档 §5.6-A 已裁拆行） | registration_number / products[].product_code | us_agent（个人代理联系人）剥 |
| drug·device-enforcement（1.8+4 万） | recalling_firm | qualification `fda_drug_recall`·`fda_device_recall`，status='负面事件'（§6-4 对辩前置） | recall_number（event_id 兜底） | — |
| CDE postmarket（爬采收官后） | companys（`/;` 拆、`无`/`-`/`----`/`不适用` 占位剥） | qualification `cde_postmarket` | acceptid | — |
| CDE approval | **无企业字段**（样本实证） | 暂缓——无主体不构成线索行；acceptid 供 postmarket/clinical 关联 | acceptid | — |
| ClinicalTrials（60.7 万） | lead_sponsor+collaborators（org）；locations[].facility 机构候选 | qualification `ct_study`（rec_type 对辩 §12.3-1）；字段表借 1stAuthor §5，适应症**必须 MeSH 规范词**（域文档 §12.1-8） | nct_id | centralContacts/overallOfficials/locations[].contacts **人名+联系方式全剥** |
| NPPES（org 行） | Entity Type=2 组织（taxonomy 初判 kind） | company+identifier（npi 记录不作合并键；ein 待 §12.3-1 对辩）+ qualification `npi_registration` | npi | Type=1 个人行整表不发；Authorized Official（姓名/职务/电话）剥；org 电话只进 detail 不建 contact_point |
| CMS 16 张 | 医院/临终关怀/康复/长期急性/护理院机构 | 主档→company(institution)+qualification `us_hospital_medicare_cert`（**license_no=CCN，医院行从此有事实键**）；质量面 8 表→company_attribute_fact 白名单（域文档 §5.6-D） | CCN/FPN | DAC_NationalDownloadableFile 与 Facility_Affiliation 两表 person 级**整表不发**（样本即只表头） |
| FDA 检查+执法（`2026-10-13-inspections`，检查分类 33.3 万/引证 28.2 万/483 索引 2 千/执法 17.8 万，141MB） | 被检企业/设施（FEI 持有方） | risk 面候选：qualification 负面事件行（同 enforcement 线口径），与召回合并「检查史×警告信×召回」合规时间线——**§6-4 拍板前置，终态待用户定**（域文档 §4.1/§5.6-F） | FEI Number（设施键，与 openFDA 注册线同键联查）+ 检查/执法行编号 | —（机构侧无个人数据；483 只留索引，不动 PDF 正文） |
| NMPA 质量公告（`2026-10-13-quality`，161 期 12MB，2005→2026） | 涉事生产企业（名称锚，无强键） | risk 面：抽检不符合批次——同 §6-4 前置（「抽检不符合×检查史×召回」负面时间线，域文档 §4.2/§5.6-F） | 批号/通用名 | —（企业+产品级） |
| CMS OpenPayments（`2026-10-13-openpayments`，3.30GB 近 3 项目年+医生档案） | 付款/申报企业（Applicable Manufacturer） | **公司侧聚合发射**（域文档 §4.1 裁「staging 只做公司侧聚合」）：fact=年度付款总额/笔数/接收方数/类别分布+权益申报条数——KOL 投入强度/合规风险信号；聚合表归属随发射设计定 | 企业×项目年（聚合行，无批件键） | 医生侧明细+医生档案（PHPRFL）**整层留 raw**，个人明细永不入 staging payload（红线） |
| FDA Orange Book（`2026-10-13-ob`，月度 zip 1MB） | 申请人（products.txt Appl_Holder） | 快照登记（域文档 §4.5 monthly）：批准药品+专利+排他期——qualification 附面（专利到期日/排他期挂 application）或独立 patent 面，随发射设计定 | Appl_No+Product_No（与 drugsfda application_number 可联）+ 专利号/use code | — |
| Medicare B/D 药品支出（`2026-10-13-drugspend`，4 CSV 35MB） | 无企业主体（药品聚合级，经通用名桥挂品种） | 快照登记（域文档 §4.5 yearly）：单药年支出/均价/用量/参保人数——attribute_fact（市场面）或独立 spending 面，随发射设计对辩（UC-H1 排序维度） | Gnrc_Name/Brnd_Name×年（名称桥是工作项） | —（药品聚合级，无个人数据） |
| 医保目录 NRDL（`2026-10-13-nrdl`，3 PDF 2.8MB，2025 版 3,253 种+饮片 892，含商保创新药目录） | 无企业主体（药品目录，经通用名桥挂品种或企业） | **暂只存 raw**——目录解析待 pymupdf（现状注记，域文档 §4.2）；候选方向 attribute_fact 药品级 `nrdl_included`/甲乙类/谈判协议期，药品主数据归属未定 | 药品名/甲乙类（目录行） | — |
| 湖北省局生产许可（`2026-10-13-drugprod-hubei`，68 期 7.9MB） | 药品生产企业——xlsx 含**统一社会信用代码强键**/法定代表人/分类码/生产范围 | qualification（许可证核发/变更/注销状态流水；qtype 待 §5.2 立行）；B 证=受托生产（CDMO 信号，与集采 entrusted_note 呼应），B/C 证委托关系→relationship_assertion 候选（对辩）；试点省=湖北，扩省待议（域文档 §4.2） | 证书号码（license_no）+ USCC（identifier 强键） | 法定代表人/质量负责人姓名=公示项 raw 全存，staging 不实体化人员、只挂企业侧 |
| device-classification（产品代码字典） | 无企业主体 | **不独立入库**（§6-9）：字段经 510k/pma/registrationlisting 的 openfda 嵌套随行落 detail；raw 留作 join 参考 | product_code | — |
| drug-label / device-udi（extra 批） | — | **不入库**：属禁载合规（说明书备案门槛，域文档 §11 裁决中）非敏感数据——与「除敏感外全落库」不冲突，翻案需域文档层裁决 | setid / DI | udi 的 customer_contacts（phone/email）若未来入库必剥 |

#### 敏感排除总清单（红线机械执行）

1. **人名+联系方式**：CT 三处（centralContacts/overallOfficials/locations[].contacts）、NPPES Authorized Official、udi customer_contacts——发射端剥除；qa 门机械复核：detail_json 含 email/phone 正则→flag（§5）。
2. **person 级整表/整行**：NPPES Entity Type=1（个人行）、CMS DAC + Facility_Affiliation（医生档案）。
3. **affiliation 边**：域文档 §5.6-G 裁决关闭，不翻案。

## 3. 接口设计

### 3.1 管道接口：promote-staging-v2 通用化（P1 唯一新代码，本设计给规格不落码）

**落位**：从 `harvest/cn/cninfo/promote-staging-v2.mjs` 抽共享骨架到 `harvest/shared/promote-staging-v2.mjs`（目录治理 §3：shared 放跨源工具），cninfo 目录留薄封装或改引共享件（改动属实施会话，遵循多会话竞写规则先看 git status）。

**CLI 契约**：

```
node harvest/shared/promote-staging-v2.mjs <域/批> [db路径]      # db 缺省 'db/leads.db'（按 DATA_ROOT 解析）
```

| 门（按序） | 失败行为 |
|---|---|
| 0 staging manifest 存在且有 `qa` 块 | exit 1，stderr 提示先跑 qa |
| 1 raw manifest 存在（溯源锚，缺=批不许进下游） | exit 1 |
| 2 rec_type 在分支白名单内（qualification/procurement + cninfo 六种） | exit 1（未支持类型列名报错） |
| 3 行 qa.errors 非空 | 该行跳过计数（blocked_by_qa），不入库不报错 |

**qualification 分支规格**（伪码级）：

```
对每通过行 r：
  对齐（§2.3 规则表）→ company_id（institutions 走例外通道）
  INSERT OR IGNORE INTO qualification
    (company_id, qtype, batch=r.batch_id, year=fact.year, license_no=fact.license_no ?? null,
     product_name=fact.product_name ?? null, product_no=fact.product_no ?? null,
     valid_from=fact.valid_from ?? null,
     valid_to=fact.valid_to ?? null, status=fact.status ?? '有效', province=fact.province ?? null,
     source_url=rawManifest[r.evidence.raw_path 文件名]?.url ?? null, fetched_at=r.fetched_at,
     source_row_key=r.source_row_key, detail_json=JSON(fact))
  IGNORE 命中=跨批重复，计数 skipped
```

**procurement 分支规格**（修 §1.3-5 集采语义）：

```
对每通过行 r：
  winner = 对齐(subject)                       ← 中选企业=MAH，映射 winner_id（政采 v1 行无 subject 则 winner 通道空转）
  kind = qa.flags 含 procurement_winning_notice ? '中选' : (fact.kind ?? '意向')
  item = fact.product_name + (fact.spec_note ? '|' + spec_note : '')   ← item 重定义为品种|规格（企业出 item）
  INSERT OR IGNORE (kind, purchaser=fact.buyer/fact.purchaser, purchaser_id=NULL（政府主体不建实体）,
    project, item, winner, winner_id, plan_month, region, publish_date=fact.as_of_date,
    url=r.evidence.raw_path 对应官方 URL, fetched_at, detail_json=JSON(fact))
```

> `plan_month` 语义借用（公布月≠预计采购月）由 kind='中选' + 行内 flag 双重标记，出口层按 kind 区分——入库时不改列名不改语义，借用留痕可审计。

**输出契约**（stdout，对齐 cninfo 现行格式）：`promote v2 <KEY>: <pass>/<rows> 行入库 {"qual":n,"qual_skip":n,"proc":n,"proc_skip":n,"inst":n,"cand":n} blocked_by_qa=<n>`。

**幂等语义**：同批重跑=先 `DELETE WHERE batch=?`（qualification）/按本批 source_row_key 集合清场（procurement 无 batch 列，按 url∈本批官方 URL 集合）再插；重跑零副作用。

### 3.2 查询接口形态：内部 CLI 先行，对外暴露后置（论证）

| 阶段 | 形态 | 论据 |
|---|---|---|
| **P1** | 既有 `lead-export.mjs qual/proc` 子命令（零改造可用：`--qtype=fda_device_510k --year=2025`）+ SQL 直查（域文档 §9.2 八个 UC 全部是现成 SQL） | 单机单库阶段，CLI→CSV 即交付；ESG/legal 先例同裁（P1 CLI / P2 HTTP+MCP） |
| **P2** | `domain-export.mjs healthcare` 子命令族（对齐 ESG/legal P1 形态：filters DSL + facets + domain-spec.json 自描述） | 医疗 filters 维度多（qtype×产品×适应症×批次×有效期），值得受控化 |
| **P3** | HTTP 三动词 `POST /healthcare/search` · `GET /healthcare/read/{company_id}?level=t1|t2|t3` · `GET /company/{id}/facts?domain=healthcare`（统一企业档案入口，跨域聚合）+ MCP server | 与 ESG/legal P2 同批共建一个 server 暴露全域（herdr KG 先例 d086：company 域对外 MCP 暴露与测试验证）；医疗单独先行无独立价值 |

**对外暴露的前置条件**（不满足不上 P3）：①UC-H7 跨域 join 在库内跑通（单库价值实证）；②出口合规过 §5 红线复核（无说明书文本、无个人数据、机构不混企业名录）；③domain-spec.json 受控字段表冻结。

**import-view 对齐**（对外数据交付形态）：医疗 P1/P2 不需要导入包（单机库直查）；若未来向外部数据库交付（对标 UK/US 导出线），按 import-view v1.1 契约：staging 批 manifest 增 `import_view_compatible: true` 声明 → REGISTRY 登记 scope（建议 scope_id 形如 `US-openfda-drug-device-full`，滚动全量、快照完整）→ build/verify 七门。本设计只预留该路径，不排期。

### 3.3 出口契约（P1 起强制，沿 company 域 §9 范式）

- **四元不可省**：企业 + 理由（qtype+产品+时间）+ 证据（引文）+ 出处（官方 URL 或 raw 路径+locator）。
- **T1**：企业/理由(qtype·product_name·year)/地区 —— qual 子命令现列即达（license_no 已在列）。
- **T2**：+证据引文——quote 在 staging 行 **evidence 块、不入 fact**（staging-write.mjs:83；detail_json=JSON(fact)，故其中亦无 quote），**可经 source_row_key 回查 staging 原行**取 evidence.quote。⚠ **P2 前修正注记**：本稿原表述「quote 已随 detail_json 可回取」不成立（复核点名）——domain-export 实现 T2 须按 source_row_key→staging JSONL 行的回查通道设计，勿沿用旧口径—— P2 domain-export 实现。
- **T3**：+原文（raw_path + document_sha256 + locator + 官方 URL）。
- **分层排除**：`subject_kind='institution'` 的行默认不进「企业名录」出口（UC-H5 单独机构视图）；`valid_to < today` 的资质行不进「当前有效」筛选（三态：有效/过期/未知 valid_to IS NULL）。

### 3.4 接口契约汇总（输入/输出/错误码）

| 接口 | 输入 | 输出 | 错误/退出码 |
|---|---|---|---|
| promote-staging-v2（CLI） | `<域/批> [db路径]` | stdout 统计行 + source_batch.status=promoted_v2 | 缺 manifest/qa 块/白名单外 rec_type→exit 1；行级 qa 拒绝不致退出 |
| lead-export qual（CLI，现状） | `--province/--qtype/--year/--company/--fmt/--db/-o` | CSV/JSONL/表格（四元列） | 无匹配→空结果+计数 0；参数拼错→usage exit 1 |
| lead-export proc（CLI，现状） | `--region/--month/--kw/--purchaser/--fmt` | 同上 | 同上 |
| domain-export healthcare（P2） | `--filter 'k=v,k>v'` DSL（eq/any/range/_not/_or）+ `--facet field` + `--fmt` | T1/T2/T3 分级行 | **未声明 filter 字段→400 同义错误**（ESG/legal 已裁决：防拼错词表静默返空）；DSL 语法错→exit 1 列出错位 |
| /healthcare/search（P3 HTTP） | JSON body：filters+level+page | T1/T2/T3 行集+facets | 400 未声明字段 / 404 company_id / 422 期间格式 |
| /healthcare/read/{id}（P3 HTTP） | company_id + level | 单企业医疗档案卡（时间线+批件+集采） | 404 / 400 level 词表外 |

## 4. 分期路线与验收判据

### P1 — 打通入库（美国侧 + 已在架三批，本周粒度）

| 步 | 内容 | 验收判据（全部机械可判） |
|---|---|---|
| 1 | db.mjs DDL 增量（§2.5 八列、7 索引=4 查询+3 唯一）+ openDb 老库补列 | 新老库 openDb 均无错；存量行 subject_kind 全 'company' |
| 2 | openFDA 发射器**全字段修订+产品拆行重发**（§2.9 已发射源修订表；同批覆盖写，零新增批名） | 样本骨架字段清单 diff 零缺失；drugsfda 行数=Σproducts 数（多产品申请拆行）；manifest rec_types 对账 |
| 3 | promote-staging-v2 通用化（§3.1 双分支+实体规则） | 单测：v2.1 行样例（样本包/openFDA 发射器产物）过分支无异常 |
| 4 | openFDA 批 promote | `SELECT count(*) FROM qualification WHERE qtype LIKE 'fda\_%'` = 重发后 staging manifest 数（≥202,541，拆行只多不少）；**同批重跑行数不变**；批件反查 `WHERE license_no=<某申请号>` 命中该企业全部产品行 |
| 5 | SMPAA 批 promote | 1,055 行；**winner_id 非空率 100%**；kind='中选' 率 100%；`(url,project,item,winner)` 无重复 |
| 6 | 湖北批 promote | 1,973 行；**subject_kind='institution' 率 100%**；同名机构跨批产生 entity_match_case（候选不自动合并） |
| 7 | 联查验收 | 域文档 §9.2 UC-H1 SQL 返回非空；UC-H4 按批次查询返回四元；抽检 100 行 country 与行级 country_code 映射一致（FDA 行无一被标「中国」，510k country_code=CN 行除外——那本就该是中国）；抽检 100 行 detail_json 字段数 ≥ 样本骨架字段数 |

### P2 — 中国侧扩量（发射→入库滚动）

| 步 | 内容 | 验收判据 |
|---|---|---|
| 1 | CDE `getCliniCalList` 发射（域文档 §5.6-B 规格：companys 按 `/;` 拆行、占位符剥除）→ promote | ~2.5 万行；多主体行拆分后 subject 唯一；UC-H6「近 90 天默示许可」查询非空 |
| 2 | openFDA `device/registrationlisting`（§5.6-A 登记×产品拆行；product_code 落 product_no——§2.5 事实键已含，键设计无需再改） | 33.6 万行；同登记多产品多行并存（反查 registration_number 命中其全部产品码） |
| 3 | openFDA `drug/ndc` 目录发射（§2.9；qtype 建议 `fda_ndc_directory`，§6-8） | 13.8 万行起（packaging 拆行后更多）；application_number 非空的行可与 drugsfda 批件行按 license_no 联查 |
| 4 | openFDA enforcement（drug+device；对辩前置 §12.3-2；status='负面事件'，§6-4） | 1.8+4 万行；UC-H8 负面查询非空；classification/reason_for_recall/termination_date 在 detail 抽检齐备 |
| 5 | ClinicalTrials.gov（对辩前置 §12.3-1；字段表借 1stAuthor §5+MeSH 必存；§2.9 敏感剥除） | 60.7 万 studies；payload 无任何人名/电话/邮箱（机械正则复核） |
| 6 | NPPES org 行（Entity Type=2；ein 对辩若通过则入强键）+ CMS 16 表（主档→机构主体+`us_hospital_medicare_cert`；质量面→attribute 白名单；DAC/Affiliation 两表不发） | org 行 npi/ein 入 identifier（不作合并键）；医院行 license_no=CCN 非空；质量面 attribute 行数对账 CSV 行数 |
| 7 | 器械经营许可公示（gsxt 同款模板，带 USCC） | uscc L1 撞键率报告（与既有 6,309 uscc 实体求交）；UC-H3 SQL 非空 |

### P3 — 出口增强

`domain-export healthcare`（filters/facets/domain-spec）→ HTTP/MCP 三动词（与 ESG/legal 共建）；UC-H7 双信号视图（qualification × company_relationship）作为对外演示主打。

## 5. 合规红线落点（域文档 §2/§11 → 存储与接口层）

| 红线 | 本设计落点 |
|---|---|
| 说明书/标签不入库 | label/udi 源维持 raw-only；promote 白名单按 rec_type 不按源，即使误发射 label 行也无 qualification 载荷可落——双保险仍在 |
| 医生/患者个人数据 | 实体化规则表第 5 行「不入库」；affiliation 边维持关闭（域文档 §5.6-G 不翻案）；**§2.9 敏感清单机械执行**：CT 三处联系人/PI 剥、NPPES 只发 org 行且剥 Authorized Official、CMS DAC/Facility_Affiliation 整表不发 |
| 个人联系方式 | promote 不写 contact_point 类列（医疗分支无此通道）；detail_json=payload 保真但发射端已剥（qa 门可加机械复核：detail_json 含 email/phone 正则→flag） |
| 禁载品种 | 建库层硬拦截暂缓（说明书线未开）；P2 若接品种维度，promote 前置 `regulatory_banned` 校验 |
| 政府主体 | procurement.purchaser_id 恒 NULL（文本列保留）；GOV 黑名单 qa flag 沿用 |
| 出口 | T1-T3 四元强制；机构/企业分层；负面事件带日期（§3.3） |

## 6. 待用户拍板清单

| # | 决策点 | 本设计建议 | 备选 |
|---|---|---|---|
| 1 | P1 写 qualification 还是直接写 company_membership（主数据 §7「新增来源直接写这里」与域文档「复用 qualification」两口径的取齐） | **qualification + detail_json**（与 staging rec_type 同名、v1 通道兼容、随全库迁移平移） | 直接 company_membership（提前对齐主数据终态，但 qualification 47 万存量未迁，双表并存期更长） |
| 2 | `company.subject_kind` 列 vs 仅靠 qa flag | **加列**（出口分层与对齐例外需要库内载体） | 不加列，出口层回读 staging qa（跨层耦合，库不自足） |
| 3 | 医院跨批同名：候选（本设计）vs L2 自动合并 | **候选**（医院重名率高、无 USCC，误并不可逆） | L2+地址相似度（工程复杂度前置，P1 不值） |
| 4 | 负面事件归宿（域文档 §12.3-2） | **status='负面事件' 起步**（零新表），≥24 万行后重估 risk_event | 直接立 risk_event（极性清晰但提前分表） |
| 5 | registrationlisting 幂等键含 product_code | **已并入 §2.5**（product_no 进事实键——2026-10-14 全字段裁定随批落地），待确认口径 | 不拆产品行（损失产品维度，不可取） |
| 8 | ndc 目录是否发射入库（域文档 §4.3「目录类待裁决」） | **发**：qualification `fda_ndc_directory`，license_no=product_ndc、packaging 拆行进 product_no | 不发（丢 13.8 万产品目录——与「产品是主要内容」裁定冲突） |
| 9 | device/classification（产品代码字典，无企业主体）落库方式 | **不独立入库**：字段经 510k/pma/registrationlisting 的 openfda 嵌套随行落 detail；raw 留作 join 参考 | 独立字典表（违反零新表纪律） |
| 10 | label/udi 维持不入库 | **维持**（域文档 §11 合规裁决中——属禁载/备案合规而非敏感数据，与「除敏感外全落库」不冲突；翻案需域文档层裁决） | 入库（触发互联网药品信息服务备案义务，需授权运营通道） |
| 11 | 产品拆行粒度：批件×产品 | **拆**（drugsfda products[] / registrationlisting products[] / ndc packaging[]） | 一行一批件、产品进数组（损失产品级筛选与幂等区分） |
| 6 | P1 范围：是否含中国侧两批（SMPAA/湖北已在架） | **含**（发射已完成，入库顺手，验收判据独立） | 严格先美后中（三批分两次会话） |
| 7 | promote 通用件落位 harvest/shared（cninfo 目录改薄封装） | **shared**（目录治理 §3 跨源工具条） | 各源目录各放一份分支（复制对齐逻辑，否决） |
| 12 | L2 country 空串/NULL 口径分裂（复核 D1，§2.3 现状注记）：L2 探针绑 `r.country ?? ''`（db.mjs:352）、insertCompany 写 `r.country ?? null`（db.mjs:311），SQLite 空串≠NULL——country 未解析行（openFDA drugsfda/pma 全量）同名每行各建新实体，「批内必然命中」待此修复后方成立 | **L2 对齐改 IFNULL 双侧**：L2 判定改 `IFNULL(country,'') = IFNULL(?,'')`——存量 `country IS NULL` 实体恢复可匹配、批内/跨批命中在库层重新成立；改动集中共享匹配器一处，上线前回归既有源对齐基线 | promote 侧 null 统一传空串：不动共享 db.mjs、爆炸半径限医疗新分支；代价=新行写 ''、与存量 NULL 实体永不互并，口径分裂永久化 |

## 变更日志

- **2026-10-14**：立文。数据画像（E 盘未挂载注记 + git 内物复核）、单库扩展裁决、六列 DDL 候选、幂等双键、promote-staging-v2 通用化规格、查询接口三段式（CLI→domain-export→HTTP/MCP）、P1-P3 分期与验收判据、七项待拍板清单。
- **2026-10-14（二）**：用户裁定「产品与批件是主要入库内容，样本除敏感外全量落库」——新增 §2.9 逐源字段清单（openFDA 10 端点/CDE/CT/NPPES/CMS 样本实测骨架+敏感排除）；事实粒度细化**批件×产品**（qualification 增 `product_no`，事实键扩 `COALESCE(product_no,'')`）；已发射 openFDA 三端点列入 P1 全字段修订+拆行重发；P2 扩 ndc/enforcement/CT/NPPES/CMS；待拍板清单增至 11 项。
- **2026-10-14（三）**：独立复核修订+Tier-1 补齐。§2.9 待发射源映射表新增 **Tier-1 七件**落位行（FDA 检查+执法/NMPA 质量公告 risk 两件标 §6-4 前置、OpenPayments 公司侧聚合、Orange Book/drugspend 快照登记、NRDL 暂存 raw、湖北省局生产许可 USCC 强键——全部锚定域文档 §4.1-§4.5 既有裁决，不立新裁决）；修复复核四处瑕疵：①「七列」口径统一为**八列**（§0/§2.2 标题/§2.7/§4-P1，qualification 六+procurement 一+company 一）②CMS 质量面白名单引证 §5.6-E→**§5.6-D**（§2.7/§2.9 两处；D=CMS 医院主档、E=NPPES EIN）③§3.3 T2 quote 表述纠正——quote 在 evidence 不入 fact（staging-write.mjs:83）、detail_json 无 quote，改「经 source_row_key 回查 staging 原行」+P2 前修正注记 ④§2.3「批内必然命中」按代码现状改写（L2 绑 `r.country ?? ''`/insert 写 `r.country ?? null`，db.mjs:352/311，SQLite 空串≠NULL）+§6 新增**第 12 项**拍板（D1 修法二选一：建议 L2 对齐 IFNULL 双侧，备选 promote 侧统一传空串）。待拍板清单 11→12 项。
