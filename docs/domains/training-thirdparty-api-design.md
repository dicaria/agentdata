# training 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`）。本文自立册即 Python 单栈口径，无 Node 历史层。

> domain: training · 立册 2026-12-25（0.3.124 E58 立本地域批——第十域本地面；用户裁定「这几个新增的更符合 training 这个 domain，为啥免费的 API 不能有 training 的 domain，又不冲突」）· 姐妹册：[training.md](training.md)（域主档：Hub 资料面 RFC-004 + 本地参考数据面）/ [api.md](api.md)（对外契约总纲）
> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/training/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。

## 1. 定位与边界

- 本域本地面 = **教育与技能资格的公开参考数据层**：职业分类（ESCO 检索 + ESCO 批量包 + O*NET）、资格与认证登记册（France compétences RNCP/RS + Ofqual）、院校与专业结果（IPEDS + College Scorecard）、学徒制赞助方（DOL Registered Apprenticeship）。
- 同一域码的 Hub 侧是**培训资料语料**（`training.*` 九件 MCP 工具，RFC-004）：两边同域不同面——本地面是公开登记册与统计（keyless、本机执行），Hub 面是带许可分级的语料（PAT 授权、服务端执行）。域主档见 [training.md](training.md) §1。
- 域归属律（0.3.124）：回答「有什么职业/技能/资格、谁颁证、哪个院校培养了谁、谁办学徒制」的面归本域；**招聘启事**（ATS 工作板 / Job Bank / 工作板）留 company / economy——那是岗位流量，不是资格标准。
- 选型判据沿用 company 册五问 + keyless-only 硬门（2026-10-19 裁定：要注册账号/key 的源不进路线）。
- **PII 红线**（随 us_ra_sponsors 入域）：个人联系信息永不投影，结果以 `withheld_columns` 如实列出。

## 2. 立域迁移记录（0.3.124，十七面零改名）

| 面 | 原域/上线批次 | 迁域依据 |
|---|---|---|
| `esco_search` | economy 0.3.95 | 职业分类（技能/职业标准词表） |
| `eu_esco_bundle` | economy 0.3.122 | 职业分类（技能/职业标准词表） |
| `eu_esco_occupation_skills` | economy 0.3.122 | 职业分类（技能/职业标准词表） |
| `eu_esco_occupations` | economy 0.3.122 | 职业分类（技能/职业标准词表） |
| `eu_esco_skills` | economy 0.3.122 | 职业分类（技能/职业标准词表） |
| `eu_esco_table` | economy 0.3.122 | 职业分类（技能/职业标准词表） |
| `fr_rncp_certifications` | economy 0.3.123 | 资格与认证登记册（谁颁什么证） |
| `fr_rs_records` | economy 0.3.123 | 资格与认证登记册（谁颁什么证） |
| `gb_ofqual_organisations` | company 0.3.123 | 资格与认证登记册（谁颁什么证） |
| `gb_ofqual_qualifications` | company 0.3.123 | 资格与认证登记册（谁颁什么证） |
| `us_ipeds_cip` | company 0.3.122 | 院校、专业结果与学徒制（谁办教育/谁办学徒制） |
| `us_ipeds_cip_soc` | company 0.3.122 | 院校、专业结果与学徒制（谁办教育/谁办学徒制） |
| `us_ipeds_completions` | company 0.3.122 | 院校、专业结果与学徒制（谁办教育/谁办学徒制） |
| `us_ipeds_institutions` | company 0.3.122 | 院校、专业结果与学徒制（谁办教育/谁办学徒制） |
| `us_onet_database` | economy 0.3.120 | 职业分类（技能/职业标准词表） |
| `us_ra_sponsors` | company 0.3.123 | 院校、专业结果与学徒制（谁办教育/谁办学徒制） |
| `us_scorecard_field_of_study` | company 0.3.122 | 院校、专业结果与学徒制（谁办教育/谁办学徒制） |

> 命令前缀随域改（`company us_ipeds_institutions` → `training us_ipeds_institutions`，`agentdata` 头不动），面名/参数/jurisdiction 零改动；company 218→210、economy 66→57、training 0→17（总面数 536、provider 293、许可键 120、辖域 40 全守恒——这是**迁域不是增面**）。域守卫在**调用时**触发（MRO 把所有 Faces 类混入每个域对象——错域调用 usage_error 点名正确域）。
>
> **已发布命令的破坏性变更**：`esco_search`（0.3.95 起发布）与 `us_onet_database`（0.3.120 起发布）两条已发布命令随域改前缀——旧前缀 `economy esco_search` / `economy us_onet_database`（`agentdata` 头照旧）自 0.3.124 起 usage_error（面不在 economy 域）；其余十五面在 0.3.123 及以前的发布版里不存在或尚未发版，对装轮者无破坏。先例：0.3.54 `us_fmcsa_carriers` company→transportation。

## 3. 职业分类：ESCO 检索 / O*NET / ESCO 批量包

### 3.1 `esco_search` — ESCO 职业技能分类法检索（0.3.95 批 E32 入册；0.3.124 随 training 立本地域迁入）

| 参数 | 裁定 | 证据级 |
| --- | --- | --- |
| text | ✅ 必填自由词（标签语言=language 匹配；复词如 project management 有效） | B（实测 887/1631 计数） |
| type | ✅ **单数闭集** occupation\|skill\|competence（复数 400 且 body 只说 Illegal/Unknown 不报枚举；competence 受理恒空 total=None；多值重复键 ?type=a&type=b 可用但**不立面**——一命令一形） | B（实测 400+2201 多值） |
| language | ✅ 默认 en（preferredLabel 多语字典全量回、title=请求语言标签） | B（实测） |
| limit/offset | ✅ 分页（5 与 20 实测受兑；echo 回传） | B（实测） |
| HOST 律 | ✅ 真主机 ec.europa.eu/esco/api——esco.ec.europa.eu（新门户域）/api/* 答 UA 协商 HTML 404（探针陷阱非死 API） | B（实测双主机对照） |
| type 回显 | ✅ 列表形（上游多值词汇）——面侧归一单值 | B（实测） |
| 行两态 | ✅ occupation 行带 code+broaderOccupation；skill 行**无 code**、走 broaderHierarchyConcept（ISCED-F）+hasSkillType/hasReuseLevel；preferred_label 多语字典 verbatim | B（实测双型） |
| TTL | ✅ 30 天（分类法缓释） | C（上游节奏推定） |

- 真机用例（2026-12-07）：`agentdata training esco_search --text "sales manager" --limit 3`（887 计数、首行 code 1221.3.2.1）
### 3.2 `us_onet_database` — O*NET 职业库整包（db_31_1_csv.zip；0.3.120 生而平铺；0.3.124 迁域）
- 命令：`agentdata training us_onet_database --table occupation_data --limit 5`
- 律：**CSV-VARIANT**（十变体钉 csv）· **VERSION-IS-ON-THE-PAGE**（版本从页面链接解析，缓存键带版本）· 表头保留发布方混写大小写逐字；许可 cc-by-4.0 带内双证（**更正 tier-draft T1 误判**）
### 3.3 `eu_esco_bundle` / `eu_esco_occupations` / `eu_esco_skills` / `eu_esco_occupation_skills` / `eu_esco_table` — ESCO 分类英文批量包（0.3.122 生而平铺；0.3.124 迁域）
- 命令：`agentdata training eu_esco_bundle` · `agentdata training eu_esco_occupations --q "data analyst" --limit 5` · `agentdata training eu_esco_skills --skill-type knowledge --q statistic --limit 5` · `agentdata training eu_esco_occupation_skills --occupation "data analyst" --limit 5` · `agentdata training eu_esco_table --table skillGroups_en --limit 5`
- 律：**BUNDLE-NAME**（版本读门户下载页「Current version: ESCO v1.2.1」并进缓存键；门户令牌链接不可复现→用 ec.europa.eu/esco/download/ 可预测直链名）· **WHOLE-BUNDLE**（英文包 10.0MB×19 表 181,562 行，7d 缓存，标准库 zipfile+csv，字段上限调大）· **HOST**（ec.europa.eu 共享宿主 0.5 rps/burst 1，门户连打出 429）
- 许可：**free-with-attribution**（ESCO FAQ 实文：依 Commission Decision 2011/833/EU 可免费下载、使用、复制与再用于任何目的，条件=刊载署名声明）

## 4. 资格与认证登记册：France compétences / Ofqual

### 4.1 `fr_rncp_certifications` / `fr_rs_records` — RNCP 与 Répertoire spécifique（0.3.123 生而平铺；0.3.124 迁域）
- 命令：`agentdata training fr_rncp_certifications --level NIV6 --q qualité --limit 3` · `agentdata training fr_rs_records --q CACES --limit 3`
- 律：**DATASET-IS-THE-INDEX**（data.gouv.fr 数据集 5eebbc067a14b6fecc9c9976，日更）· **LATEST-EXPORT**（数据集记录按 last_modified 取最新 export-fiches-*.zip，导出日期随结果）· **STREAMING**（487MB XML 用 iterparse 逐元素流读）· **TEXT-HEAVY**（长文本字段只随 --text）· **PARTENAIRES**（单条记录可带数千合作机构——只带计数与前五；均为机构）
- 许可：lov2=Licence Ouverte 2.0=free-with-attribution
### 4.2 `gb_ofqual_organisations` / `gb_ofqual_qualifications` — Ofqual 资格登记册（0.3.123 生而平铺；0.3.124 迁域）
- 命令：`agentdata training gb_ofqual_organisations --status Recognised --limit 3` · `agentdata training gb_ofqual_qualifications --apprenticeship --limit 3`
- 律：**DOWNLOADS-ARE-THE-REGISTER**（GOV.UK find-a-regulated-qualification 页公开的平铺件）· **BLOB-IS-NOT-A-SITE**（下载主机是 Azure Blob，robots.txt 回存储层 400，非 robots 政策）· **PROJECTION**（资格表默认 20 列核心；学徒制过滤在开窗前）
- 许可：OGL v3.0=free-with-attribution（GOV.UK 页脚带内声明）
## 5. 院校、专业结果与学徒制：IPEDS / College Scorecard / DOL RA

### 5.1 `us_ipeds_institutions` / `us_ipeds_completions` / `us_ipeds_cip` / `us_ipeds_cip_soc` — NCES IPEDS（0.3.122 生而平铺；0.3.124 迁域）
- 命令：`agentdata training us_ipeds_institutions --state AL --limit 3` · `agentdata training us_ipeds_completions --q 01.0999 --limit 5` · `agentdata training us_ipeds_cip --q "data science" --limit 5` · `agentdata training us_ipeds_cip_soc --q 11-3021 --limit 5`
- 律：**TWO-PATH**（新路径 complete-data-files 先、旧路径 datacenter/data 404 回退——旧路径 2005-2023 有效）· **WHOLE-FILE**（整件 24h 缓存、标准库 zipfile+csv）· **COMPLETIONS-PROJECTION**（14 列核心，族裔×性别块不进）· **CODE-LABEL**（awlevel_label 随码）· **CIP-QUOTED-CSV**（剥 ="…" 包壳）· CIP→SOC 对照 xlsx 标准库解析；清单页是 ASP.NET 会话页不依赖
- 许可：无声明（NCES 页面与数据字典无许可表述；ED notices 页 Azure WAF 403）→ 不钉键

### 5.2 `us_scorecard_field_of_study` — College Scorecard 按专业最新队列（0.3.122 生而平铺；0.3.124 迁域）
- 命令：`agentdata training us_scorecard_field_of_study --unitid 100654 --cipcode 0109`
- 律：**VERSION-IS-IN-THE-NAME**（zip 名带日期，从 collegescorecard.ed.gov/data 读当前链接，24h 缓存）· **FIELD-OF-STUDY PROJECTION**（默认 23 列核心）· **WHOLE-FILE**（流式逐行，197.7MB 解压不整表进内存）· **VERBATIM PS**（隐私抑制码 `PS` 逐字保留）
- 许可：无声明 → 不钉键
### 5.3 `us_ra_sponsors` — 注册学徒制赞助方册（DOL Office of Apprenticeship；0.3.123 生而平铺；0.3.124 迁域）
- 命令：`agentdata training us_ra_sponsors --state TX --limit 3`
- 律：**PAGE-IS-THE-INDEX**（Partner Finder 页直链的单一 CSV，55,676 行日更）· **PII 红线**（CONTACT PERSON/EMAIL/PHONE 三列永不投影，结果以 withheld_columns 如实列出——wa_doh birthyear 先例）· **WHOLE-FILE**（主机 ConnectionReset → op retries 4）
- 许可：public-domain（DOL 版权页实文，us_oflc 存档复用）
## 6. 许可与辖域一览

| provider | 面 | 辖域 | 许可键 |
|---|---|---|---|
| esco | `esco_search` | EU | 未钉键（与 eu_esco 同出 ESCO，检索面未在 0.3.122 钉键范围内——如实留空，不外推） |
| eu_esco | `eu_esco_bundle` / `eu_esco_occupations` / `eu_esco_skills` / `eu_esco_occupation_skills` / `eu_esco_table` | EU | free-with-attribution（ESCO FAQ，Commission Decision 2011/833/EU） |
| us_onet | `us_onet_database` | US | cc-by-4.0（许可页 + 数据库页 JSON-LD 双证） |
| fr_rncp | `fr_rncp_certifications` / `fr_rs_records` | FR | free-with-attribution（Licence Ouverte 2.0） |
| gb_ofqual | `gb_ofqual_organisations` / `gb_ofqual_qualifications` | GB | free-with-attribution（Open Government Licence v3.0） |
| us_ipeds | `us_ipeds_institutions` / `us_ipeds_completions` / `us_ipeds_cip` / `us_ipeds_cip_soc` | US | 未钉键（无许可声明：NCES 页面与数据字典无表述，ED notices 页 Azure WAF 403） |
| us_scorecard | `us_scorecard_field_of_study` | US | 未钉键（无声明） |
| us_ra | `us_ra_sponsors` | US | public-domain（DOL 版权页实文） |

## 7. 限流要点

| 源 | rps/burst | 要点 |
|---|---|---|
| esco | 0.5/1 | 无公布配额；TTL 30d |
| eu_esco | 0.5/1 | 无公布配额；共享宿主连打出 429；整包缓存 7d |
| us_onet | 1/1 | 无公布配额；整包取一次 |
| fr_rncp | 0.5/2 | 无公布配额；导出缓存 7d；robots 禁批量 CSV 不禁 /api/1/datasets/<id> |
| gb_ofqual | 0.5/2 | 无公布配额；夜间重建件缓存 7d |
| us_ipeds | 1/2 | 无公布配额；整件 24h 缓存 |
| us_scorecard | 0.5/2 | 无公布配额；zip 24h 缓存 |
| us_ra | 0.5/2 | 无公布配额；日更件 24h 缓存；主机中途断连 op retries 4 |

事实真源 = `docs/domains/rate-limits.md` §三 training 节；离线钉见 `tests/training.md`。
