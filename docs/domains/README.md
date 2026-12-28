# 领域数据方案（domain playbook）

> 一个垂直领域一份，回答**数据怎么存、怎么用**。
> 模板：[`_TEMPLATE.md`](_TEMPLATE.md)（新建领域时复制它，逐节填写，不留占位符）
> 立：2026-10-13。

## 为什么每个领域都要一份

通用契约（管道、行契约、存储、主数据）只定义"事实长什么样"，不回答**这个领域的事实该怎么归类、谁能用、能卖什么**。缺了这层，会出现三类反复发生的浪费：

1. **同一类事实在不同会话里被塞进不同 rec_type**——下游查询对不上；
2. **采集与出口脱节**——收了 20 万行，没人说得清它能回答什么问题，也没有出口命令；
3. **合规红线重复踩**——每个垂直的禁区不同（医药是说明书与禁载品种，半导体是出口管制，招聘是个人信息），不落成文字就会有人再收一遍。

领域文档是**领域增量**，不重复总契约：

| 关心什么 | 去哪 |
|---|---|
| 管道五段、promote 是唯一写入口 | `pipeline-v2-design.md` |
| staging 行契约、rec_type / identifier 注册表 | `staging-schema.md` |
| 存储布局、多会话竞写 | `data-storage.md` |
| 实体/标识/属性/上市层主数据 | `company-master-data-design.md` |
| 对外接口总纲（三动词/T 层/匹配六态/CLI 基座） | [`api.md`](api.md) |
| 销售用例与验收 | `sales-use-cases.md` |
| 选哪些垂直、源调研 | `docs/research/` |

**冲突时以总契约为准**；领域文档记录分歧并提开放问题。`rec_type` 与 identifier 注册表是 closed vocabulary，新增必须走对辩 + 版本号。

## 领域清单

**并列领域，互相引用、互不隶属**（2026-10-13 用户裁定：取消底座/垂直两档）。
主数据契约（company 表 / identifier 注册表 / 合并规则 / edge 模型）是**总契约不是领域**，见
`company-master-data-design.md` 与 `staging-schema.md`——所有领域引用。

| 领域码 | 名称 | 状态 | 文档 |
|---|---|---|---|
| `company` | **企业登记与披露**：各国登记库（企业目录）+ 上市披露（年报/招股书/问询/8-K/执法发布）+ 资质名单 | 主体 24.5 万已入库；披露层缺口与设计见文内 §4.2 | [company.md](company.md) |
| `healthcare` | **医药·器械·医院**（顶层领域分六子线；中美药监、集采、器械、医院终端买家） | raw 9.2GB / staging 20.6 万行 / 待打通入库 | [healthcare.md](healthcare.md) |
| `esg` | **环保·安全（E+S 子线）**：排放/排污许可/碳市场（E）+ 职业安全（S）；G（治理）归 `company` 域 | US 线 raw 已入账 5 源 ~1.4GB（ECHO/TRI/GHGRP/OSHA-ITA/JRC-EUETS）；CN 排污许可探针已验证；样本包 [`samples/esg-legal/`](samples/esg-legal/) | [esg.md](esg.md) |
| `legal` | **法律风险**：制裁名单 / 执法处罚 / 公示事件流——企业风险字段与筛查视图 | US CSL + EU FSD + SEC 执法 12,828 案 + UK Gazette 索引 raw 已入账（同一样本包） | [legal.md](legal.md) |
| `semiconductor` | 半导体与出口管制（BIS 实体清单、设备招投标） | 未立项 | 待建 |
| `finance` | 金融（**买家垂直**：机构名录 + 关系层做厚） | 未立项 | 待建 |
| `procurement` | 招投标 / 政府采购情报 | 种子已入库（144 行意向，鄂/津）；v2.1 化待补 | [procurement.md](procurement.md) |
| `research` | **创新资助信号**（0.2.2 曾名 grants，0.2.4 改名）：NIH RePORTER / NSF Awards / EU FTS / CORDIS——企业获资助=研发活跃硬信号 | SDK 十面现役；raw 批线 us/nih-reporter 8.1GB 现役 | [research.md](research.md) |
| `security` | **安全漏洞情报**：CVE / OSV / CISA KEV——软件资产×在野利用=企业风险面 | SDK 四面批（0.2.2）：osv_vulns + cisa_kev_catalog 已上线；raw 批线未启动 | [security.md](security.md) |
| `economy` | **宏观与国别统计**：WDI / Eurostat / ECB / FRED / WHO xMart / Comtrade / ILOSTAT——**国家级分母层**（主体是国家不是公司；不发企业事实、不占 rec_type、不进 db 主档） | SDK 十面批（0.3.23）已上线；raw 批线未启动（参考维层归口） | [economy.md](economy.md) |
| `transportation` | **交通运输**：航空/公路/铁路/海事四子线——器物册（航空器/承运人/机车/船舶）+ 安全事件流（检查/滞留/禁入/事故/召回） | SDK 九面现役（0.3.54 归拢：Paris MoU 四面+THETIS MRV+EUASL+FMCSA 迁入，CA TC CCAR 双面新上）；raw 批线未启动；CN 公路线并入 pending `auto-parts` 讨论项 | [transportation.md](transportation.md) |
| `training` | **培训资料 + 教育技能资格**（第十域）：Hub 面（RFC-004）——国家职业技能标准/规章条文/行业规范/开放教材的只读查询面（OmniHub `/v1/training` 九个 GET，entitlement `training_hub`）；本地面（0.3.124 E58 立域，0.3.125 / 0.3.126 / 0.3.127 同域扩充）——教育与技能资格的公开参考数据 27 面（ESCO 检索 + 批量包、O*NET、France compétences RNCP/RS、Ofqual 资格登记册四面——机构 / 资格 / 单元 / 资格↔单元联结、IPEDS 八面——院校目录 / 完成数 / CIP 码表 / CIP→SOC 桥 / 招生 / 院校特征 / 学生资助 / 毕业率、College Scorecard、DOL 注册学徒制赞助方、美国教育部 DAPIP 认证注册册四面——院校校区 / 认证记录 / 认证行动 / 认证机构） | SDK 二十七面（0.3.124 十七面自 company/economy 零改名迁入；0.3.125 +2 Ofqual 单元表对；0.3.126 +4 IPEDS 纵深四面；0.3.127 +4 DAPIP 认证注册册四面，PII 红线同守）；Hub 面 omnihub !231 + mcpserver !198 已并；raw 批线未启动（Hub 数据经 train-corpus 管线灌线上库） | [training.md](training.md) |
| `auto-parts` | 汽车零部件（工信部公告 / 召回） | 未立项 | 待建 |

> hub_only 域（registry 条目带 `"hub_only": true`）只有 Hub 授权面、没有语料采集面：
> 无 harvest 目录、无 staging、无 SDK face，`gen-free-snapshot.mjs --all` 会跳过它们；
> 授权侧照常生效（PAT `domains` 可含该域，经 `_DOMAIN_ENTITLEMENTS` 映射 entitlement）。
> 2026-12-25 更新：training 原是首个 hub_only 域；0.3.124 E58 起有本地 SDK 面，标记撤销（registry v4）——该段规则现无在册域适用，留给后续纯 Hub 域。

> 暂不扩充新领域（2026-10-13 用户裁定）；每领域内区分用**子线**（README 节 + 词表前缀），不增 rec_type 不拆目录。
> **2026-10-26 局部翻案**：长程探索批裁定放开域扩容（用户指令「不要局限我们这四个」），当日立 `grants`/`security` 两轴——新域仍走门槛+对辩，但不再是全域冻结。

> 排序依据见 `docs/research/垂直行业高价值数据规划.md` 的四判据评分（可采 / 强标识 / 长链路 / 买单方）。**金融不是数据垂直而是买家垂直**，列在这里是为了避免误当"金融行业数据"来做。

## 新建一份的门槛

满足任一即可建：**① 该领域已有 ≥1 个源进入 raw；② 已有 ≥1 个明确买单方**。建了就要维护：新源接入、受控词表变更、出口变更、阻塞项解除，都要回写并在变更日志留一行。

## 跨领域硬约束（写在模板里，此处复述以免漏读）

1. **产品/事实标识绝不作企业合并键**（批准文号、NCT、证券代码同理）——同一产品号可换持有人。
2. **出口四元不可省**：企业 + 理由 + 证据 + 出处，不允许裸名单。
3. **极性必须标**：正面（批准/资质/中选）与负面（召回/处罚/取消资格）不能共用一个 `status='有效'`。
4. **L1 只走免费公开披露流**，商业 API 只做 L2 按需补全，绝不灌库。
5. **不采个人联系方式**（PRD 红线），领域内遇到带个人信息的源，采集端剥除。
6. **模型生成的字段必须标出来**（行级 `extract_mode` 不够，要字段级 `_enrich`）——来源自 1stAuthor 对标，详见 `docs/research/1stauthor-接口范式对标.md` §3.1。

> 我们的领域文档与 1stAuthor 的 per-domain skill 是同一种东西：**agent/人调用前先读的一份自描述**。差别是它的主键是文档、我们的主键是企业，架构不能照抄（同上 §四）。
