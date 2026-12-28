# 培训域（training）——培训资料语料面（Hub）+ 教育技能资格参考数据面（本地 SDK）

> 领域码 `training`（2026-12-22 立域，RFC-004，第十域；2026-12-25 起 0.3.124 E58 **兼有本地 SDK 面**——hub_only 标记撤销）。内部库名是
> trainlib（`D:/trainlib/`），对外域名、工具名前缀与 entitlement 词干统一为 `training`；
> 表名前缀 `trainlib_*` 是数据集名，先于域定名，保持不变。

## 1. 元信息与结论先行

| 项 | 值 |
|---|---|
| 领域码 | `training` |
| 覆盖 | **Hub 面**：销售培训一手资料——国家职业技能标准、规章与法律条文、行业自律规范、开放教材、考试大纲、企业手册、胜任力框架（中文为主、含英文开放教材）；**本地 SDK 面（0.3.124）**：教育与技能资格的公开参考数据——职业分类（ESCO / O*NET）、资格与认证登记册（RNCP·RS / Ofqual）、院校与专业结果（IPEDS / College Scorecard）、学徒制赞助方（DOL RA）、院校认证注册册（美国教育部 DAPIP，0.3.127） |
| 状态 | 已上线（omnihub `/v1/training` 九个 GET + mcpserver `training.*` 工具组；目录登记与 PAT 域生效见 §12） |
| 最后更新 | 2026-12-28 |
| 关联调研 | `docs/research/领域数据源调研/trainlib-*-82[5-9].md`、`trainlist-*-83[0-9].md` 系列（册825–839）；RFC-004 |

**结论先行**：
1. 这是 AI 销售陪练（建课）的**内容底座**：按「该做什么（方法层）/ 不该做什么（红线层）/ 按什么标准评（要点层）」组织，别的域没有这类内容。
2. 立域时它是**第一个 hub-only 域**（只有 Hub 授权面，没有 harvest/raw/staging/SDK 语料面——数据不走本仓采集管道）；**2026-12-25（0.3.124 E58）起兼有本地 SDK 面**——十七个教育与技能资格的公开参考面自 company/economy 零改名迁入（见 §13），hub_only 标记撤销。两面同域不冲突：Hub 面是带许可分级的语料，本地面是公开登记册与统计。
3. 对外面**只出许可档位 `public` 的资料**；门开在 OmniHub 仓储层，逐源商业化分级后置（2026-12-22 用户裁定：当前免费额度使用、风险可控，先跑通流程）。
4. 当前最大阻塞不在代码：OmniHub/mcpserver 两侧已并（!231 / !198），剩目录登记（mgvadmin 九行）与 auth 服务重启让 `training` 域生效。

## 2. 领域边界与红线

| 项 | 内容 |
|---|---|
| 含 | 职业技能标准、部门规章与法律、行业自律规范、开放教材（公有领域/CC）、考试大纲、企业手册、胜任力框架、数据集与基准 |
| 不含 | 话术录音/转写（归 talklib 话术库，本域只有文字培训资料）；企业事实（归各自语料域） |
| 红线 | 对外面只出 `licence_class='public'`；`internal`（CC 非商用、公开版权行业规范、版权书）的原文连节带要点一律不出（404，与不存在同形）——门在 OmniHub 仓储层 `src/training/repositories/training_repository.py` |

## 3. 主体类型与实体化规则

本域**不发企业事实**：内容是资料与要点，不是企业风险信号。不建 entity、不进 `company` 主档、
不占 rec_type、不进 staging。资料/节/要点的主键（`item_key` / `point_key`）是内容键，
不是企业合并键。

## 4. 数据源清单

数据不来自本仓采集管道；「源」即入库的资料本体，由 train-corpus 构建管线（`D:/trainlib/`，
构建真源 = 本地 SQLite `trainlib.db` + manifest）管理：

| 源类 | 权威 | 形态 | 许可档位 | 状态 |
|---|---|---|---|---|
| 国家职业技能标准 / 教育部教学标准 | 人力资源社会保障部 / 教育部 | 结构化条文 | public | 已入库 |
| 部门规章与法律（保险销售行为管理办法、特种设备安全法等） | 主管部门 | 条文 | public | 已入库 |
| 公有领域教材（Project Gutenberg 1915–1922 年出版物等） | 上游扫描件 | 章 | public | 已入库 |
| GitLab Handbook（CC BY-SA 4.0）等开放企业手册 | 上游页面 | 章 | public（须署名） | 已入库 |
| 考试大纲（基金/证券/银行业协会、州保险考试机构） | 行业协会/考试机构 | 条目+要点 | public（「可引用」，再分发条款待核） | 已入库 |
| 医药行业自律规范（IFPMA/PhRMA/AdvaMed/MedTech Europe/NAR） | 行业协会 | 条文 | **internal**（仅内部） | 已入库、对外不出 |
| CC 非商用教材（Power of Selling、OpenStax B2B 等） | 上游 | 章+要点 | **internal** | 已入库、对外不出 |

入库通道：构建管线导出 INSERT 语句 → Gatehouse 变更工单 → `coach_ro.omnihub_db`
五张 `trainlib_*` 表（见 §6）。**没有 harvest 目录、没有 raw/staging 批。**

## 5. 事实模型（怎么存）

### 5.1 rec_type 归属

无。hub-only 域不进 staging/db 主档；内容行存在于 `omnihub_db` 的五张表：
`trainlib_item`（条目，业务键 `item_key`）/ `trainlib_section`（节，ngram 全文索引）/
`trainlib_rubric_point`（要点，业务键 `point_key`）/ `trainlib_scenario`（37 个场景口径）/
`trainlib_meta`（导入版本戳：built_at、manifest_sha、行数）。DDL 归档在 omnihub 仓
`db_migration/20261221_001_create_trainlib.sql`。

### 5.2 受控词表

不新增本仓词表。域内自有口径：37 个场景（8 大类）、行业树（大类连细分）、岗位表（43 规范
岗位），随 `trainlib_scenario` 表与构建管线维护；对外经 `training.inventory.describe` 自描述。

### 5.3 标识三类

| 类 | 例 | 说明 |
|---|---|---|
| 内容键 | `item_key`（如 cn-reg-baoxian-xiaoshou）/ `point_key` | 资料寻址键，非企业键 |
| 无企业强键 | — | 资料可能**关于**某行业，但不锚定企业 |
| 产品/事实键 | `sec_no`（条目内节号） | 条目内唯一，跨条目不复用 |

### 5.4 字段映射 / 5.5 幂等键

导入幂等锚 = `item_key` / `point_key` UNIQUE + `trainlib_meta.manifest_sha`（内容哈希变了才重灌）。
更新语义 = 按构建批全量对账（行数 + manifest sha），不走本仓 promote。

## 6. 存储布局

| 层 | 位置 | 约定 |
|---|---|---|
| 构建真源 | `D:/trainlib/trainlib.db`（SQLite）+ `manifest.json` | 单写者（构建管线） |
| 线上库 | `coach_ro.omnihub_db` 五张 `trainlib_*` 表 | 经 Gatehouse 工单灌入，只读消费 |
| 服务 | omnihub `/v1/training`（仓 `omnihub`，包 `src/training`） | 只读 REST，许可门在仓储层 |

## 7. 管道命令

不适用（无 harvest 五段）。更新流程（册836 §2 五步）：构建 → `gen_import` 生成工单语句 →
≤4MB/工单 → 审批执行 → COUNT + manifest sha 对账。更新批次用 `ON DUPLICATE KEY UPDATE`。

## 8. 质量门

| 门 | 判定 | 阻断/标记 |
|---|---|---|
| 导入对账 | COUNT(items/sections/rubric_points) 与构建库一致 + `manifest_sha` 吻合 | 阻断（不对账不认版本） |
| 许可门回归 | 12 个仅内部 `item_key` 在详情/节目录/读节一律 404 且与不存在同形 | 阻断（omnihub 靶场 e2e 常备） |
| 归因透传 | 带正文的回答随行 `licence` + `source_url` | 断言锁定（须署名许可合规） |
| 检索诚实性 | 三词以上问法凑不够保留线回空并说明，不拿宽松档充数 | 服务层测试锁定 |

## 9. 用法：场景 → 查询

### 9.1 出口契约

经 AgentData Hub（PAT → subject JWT → OmniHub GET）：`uvx agentdata` 装上即在
`tools/list` 里看到 9 个 `training.*` 工具（entitlement 含 `training_hub`）。查询入口是
**清单不是句子**：`q` 只收关键词；检索命中给定位片段，`with_text` 才给窗口；单节全文用
`training.sections.read` 分页读（每页约 5000 字，`next_offset` 续读）。

### 9.2 用例

| # | 问题 | 调用序列 | 备注 |
|---|---|---|---|
| UC-01 | 给保险销售建一节「退保合规」课 | `inventory` → `items.list?industry=保险` → `items/{key}/sections` → `sections/{n}/text` | 列→选→读 |
| UC-02 | 按场景一次取齐建课素材 | `scenario-pack?scenario=异议处理&industry=软件/B2B` | 红线+要点+方法段落各带总数 |
| UC-03 | 找某话题的红线条文 | `redlines?industry=医疗器械&q=回扣` | 命中带版本与出处 |
| UC-04 | 只出要点不读原文 | `rubric?industry=药店&scenario=客户接待与咨询` | 要点带 `weight` 与原文章节 |

## 10. 商业分层

本域不走 L1/L2/L3 语料分层（无采集）。出口即 Hub 面；计量与定价未定（RFC-002 未决 3 延伸）。
当前按免费额度使用。

## 11. 合规与红线

- 本域内容**不是采集所得**，风险形态是「我们经 Hub 再分发资料全文」（合规册形态 B）。
- 逐源商业化分级（🟢/🟡/🔴 gating 表）**后置**：2026-12-22 用户裁定「当前免费用、风险可控，
  先跑通流程」；分级重启时从 `licence` 描述逐机构核条款原文，核不出的改
  `licence_class='internal'` 重灌（数据改动，代码不动）。
- 已落地的硬控制：仅内部资料不出（仓储层）；带正文回答随行 `licence` + `source_url`
  （须署名的许可引用时标来源）；GitLab Handbook 为 CC BY-SA——**改写产物须同许可共享**，
  建课产物若含其改写内容需在课程侧声明。

## 12. 现状盘点与待办

### 12.1 盘点（2026-12-22，三来源一致：构建库现算 / 线上库直查 / 服务层）

| 指标 | 全量 | 对外面（只出 public） | 查法 |
|---|---:|---:|---|
| 条目 | 88 | **76** | `training.inventory.describe` totals |
| 节 | 3,446 | **2,915** | 同上 |
| 评分要点 | 8,891 | **8,665** | 同上 |
| 仅内部条目 | 12 | 0（一律 404） | 逐 key 探测 |

### 12.2 待办（按阻塞排序）

1. **目录登记**：mgvadmin 九行 `training.*` 工具（groups_json 含 agentdata，描述声明数据
   来源 = OmniHub 生产库培训资料库）+ reload + tools/list 快照核对。
2. **auth 服务重启**：registry.json 在服务启动时读取，`training` 域要重启生效。
3. **存量 PAT 域回填**（可选）：新建自助 key 自带全域含 `training`；存量 key 需按 RFC-004
   D4 的 SQL 回填（幂等，只动 v1 全域形态）或让用户重发。
4. 端到端验收：真实 PAT 经 `uvx agentdata` 列出并调通 9 个工具；带 `training_hub` 读
   `ifpma-code` 404。

### 12.3 开放问题

1. 考试/协会大纲（13 条，6.6%）的再分发条款逐机构核验（后置，见 §11）。
2. 医药行业规范的事实性要点摘录（带引注、原文不出）是否立项。
3. `training.*` 的 credits 计量与定价。

## 13. 本地 SDK 面（0.3.124 E58 立本地域，2026-12-25）

用户裁定「这几个新增的更符合 training 这个 domain，为啥免费的 API 不能有 training 的 domain，又不冲突」。十七面自 company（8）与 economy（9）零改名迁入，只换命令前缀（0.3.54 us_fmcsa_carriers 先例）；逐面设计卡、参数对账与许可辖域见 [training-thirdparty-api-design.md](training-thirdparty-api-design.md)，离线钉见 `sdk/python/tests/training.md`。

立域后同域继续扩充（下表按面名字典序，与 SDK 面序一致）：**0.3.125 E59** 增 Ofqual 单元表对（`gb_ofqual_units` + `gb_ofqual_qualification_units`，17→19 面，许可键 120→122）；**0.3.126 E60** 增 IPEDS 纵深四面（招生 / 院校特征 / 学生资助 / 毕业率，19→23 面）；**0.3.127 E61** 增美国教育部 DAPIP 认证注册册四面（院校校区 / 认证记录 / 认证行动 / 认证机构，23→27 面；US 辖域面数 112→116）。现 **27 面**。

| 面 | 是什么 | provider | 辖域 | 许可键 |
|---|---|---|---|---|
| `esco_search` | ESCO 职业技能分类法检索 | esco | EU | — |
| `eu_esco_bundle` | ESCO 分类英文批量包清单（19 表 / 181,562 行） | eu_esco | EU | free-with-attribution |
| `eu_esco_occupation_skills` | ESCO 职业→技能关系表（126,051 行） | eu_esco | EU | free-with-attribution |
| `eu_esco_occupations` | ESCO 职业表（3,043 行） | eu_esco | EU | free-with-attribution |
| `eu_esco_skills` | ESCO 技能表（13,960 行） | eu_esco | EU | free-with-attribution |
| `eu_esco_table` | ESCO 整包任意表 | eu_esco | EU | free-with-attribution |
| `fr_rncp_certifications` | 法国 RNCP 国家职业认证名录（26,048 项） | fr_rncp | FR | free-with-attribution |
| `fr_rs_records` | 法国 Répertoire spécifique 短期培训证书录（5,109 项） | fr_rncp | FR | free-with-attribution |
| `gb_ofqual_organisations` | 英国 Ofqual 资格登记册·颁证机构（352 家） | gb_ofqual | GB | free-with-attribution |
| `gb_ofqual_qualification_units` | 英国 Ofqual 资格↔单元联结表（816,544 行；0.3.125 E59） | gb_ofqual | GB | free-with-attribution |
| `gb_ofqual_qualifications` | 英国 Ofqual 受监管资格表（53,448 项） | gb_ofqual | GB | free-with-attribution |
| `gb_ofqual_units` | 英国 Ofqual 单元表（305,132 单元 × 13 列，111MB 夜更件；0.3.125 E59） | gb_ofqual | GB | free-with-attribution |
| `us_dapip_accreditation_actions` | 美国认证行动件 AccreditationActions.csv（91,542 行 × 11 列；`--action` 词组匹配；0.3.127 E61） | us_dapip | US | — |
| `us_dapip_accreditation_records` | 美国认证记录件 AccreditationRecords.csv（65,889 行 × 13 列；0.3.127 E61） | us_dapip | US | — |
| `us_dapip_agencies` | 美国教育部认可认证机构册（77 家：机构类 30 / 专业类 47；0.3.127 E61） | us_dapip | US | — |
| `us_dapip_institutions` | 美国受认证院校·校区册 InstitutionCampus.csv（45,971 行 × 14 列，`state` 自地址派生；**PII 红线**；0.3.127 E61） | us_dapip | US | — |
| `us_ipeds_admissions` | IPEDS 招生件 ADM<年>（1,973 行 × 101 列，2023；0.3.126 E60） | us_ipeds | US | — |
| `us_ipeds_characteristics` | IPEDS 院校特征件 IC<年>（5,963 行 × 111 列，2024；0.3.126 E60） | us_ipeds | US | — |
| `us_ipeds_cip` | CIP 2020 专业分类码表（2,848 码） | us_ipeds | US | — |
| `us_ipeds_cip_soc` | CIP 2020→SOC 2018 对照（6,097 行） | us_ipeds | US | — |
| `us_ipeds_completions` | IPEDS 完成件 C<年>_A（313,566 行 × 64 列，2025） | us_ipeds | US | — |
| `us_ipeds_financial_aid` | IPEDS 学生资助件 SFA<学年>（5,575 行 × 183 列，2023-24；0.3.126 E60） | us_ipeds | US | — |
| `us_ipeds_graduation_rates` | IPEDS 毕业率件 GR<年>（长表 51,011 行 × 66 列，2024；码逐字、不派生比率；0.3.126 E60） | us_ipeds | US | — |
| `us_ipeds_institutions` | IPEDS 院校目录头件 HD<年>（5,985 校 × 70 列，2025） | us_ipeds | US | — |
| `us_onet_database` | O*NET 职业库整包（47 表；31.1） | us_onet | US | cc-by-4.0 |
| `us_ra_sponsors` | 美国注册学徒制赞助方册（55,676 家；**PII 红线**） | us_ra | US | public-domain |
| `us_scorecard_field_of_study` | College Scorecard 按专业最新队列（223,587 行 × 230 列） | us_scorecard | US | — |

**已发布命令的破坏性变更**：`economy esco_search`（0.3.95 起）与 `economy us_onet_database`（0.3.120 起）自 0.3.124 起 usage_error——改用 `training` 前缀。**PII 红线**随 `us_ra_sponsors` 入域（0.3.127 起 `us_dapip_*` 四面同守：校区管理员姓名/电话/邮箱永不投影）：个人联系信息永不投影。

---

## 变更日志

- 2026-12-28：本地 SDK 面扩充补记——0.3.125 E59 Ofqual 单元表对（17→19 面，许可键 120→122）、0.3.126 E60 IPEDS 纵深四面（19→23 面）、0.3.127 E61 美国教育部 DAPIP 认证注册册四面（23→27 面，新 provider us_dapip；PII 红线同守）；§13 表补齐六行（两批漏登）。

- 2026-12-25：立本地域（0.3.124 E58；registry v4 撤 hub_only）——十七面自 company/economy 零改名迁入，536 面守恒。

- 2026-12-22：立域（RFC-004；registry v3）。omnihub !231、mcpserver !198 已并；目录登记待做。
