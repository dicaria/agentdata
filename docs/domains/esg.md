# 环保·安全域（esg）——E+S 子线

> **定位**：设施级**环境合规与职业安全**数据——排放/排污许可/碳市场（E 子线）+ 工伤/劳动安全（S 子线）。
> **G（治理）不归本域**：治理=披露/股权/董监高，是 `company` 域的主场（并列裁定 2026-10-13）。
> **用例与对外接口自含于本文**（§5/§6，2026-10-13 用户裁定：接口和 use case 一个文档）；跨域契约（三动词/T 层/匹配语义）见 [api.md](api.md)。
> 第三方实时查询设计：[esg-thirdparty-api-design.md](esg-thirdparty-api-design.md)（域文档第 4 类；EITI 采掘业支付面 keyless，Wave 1 2026-10-20）。
> 立：2026-10-13（吸收原 `environment` 建域计划；用户裁定 E+S 同域、不另立 safety 域、暂不扩充领域）。

## 1. 定位、边界与覆盖声明

| 项 | 值 |
|---|---|
| 领域码 | `esg`（E+S；与 company/legal/healthcare 并列） |
| 覆盖 | 设施主档、周期量化指标、环境执法（US 已收；CN 排污许可待通道） |
| 状态 | raw 已入账（US 5 源 ~1.4GB）；staging 五源全发射：ECHO（设施 320.8 万 + 季度合规 2,877 万 + 执法案 16.3 万）+ TRI（设施 6.5 万，FRS 桥 100%）+ GHGRP（设施 8,778 + 年排放 metric 50.9 万，FRS 桥 96%）+ JRC ETS-FIRMS（企业标识映射 3.2 万行，validated 73%）+ OSHA ITA（设施 107.5 万 + 年度计数 metric 1,124.5 万），2026-10-14；下一步 domain-spec + domain-export（§8 路线图 3） |
| 最后更新 | 2026-10-14 |
| 关联调研 | `docs/research/海外数据首批收割计划.md` §6、`docs/research/垂直行业高价值数据规划.md` §七 |

**结论先行**：
1. 本域价值在**设施级强锚**：FRS/Registry ID 把 ECHO/TRI/GHGRP 三源汇到同一设施，再经母公司字段/LEI 归到企业——比名字匹配稳得多。
2. 数据已齐（raw 满账），瓶颈是 rec_type 注册与 parse→staging 发射。
3. 买家场景明确：供应链 ESG 尽调（CSRD/LkSG 类需求）问的正是「某供应商的设施排放/违规史」。
4. **覆盖声明**：当前仅 US 全线 + EU 映射层可交付；出口一律附「未覆盖 ≠ 无风险」提示，**不做黑箱 ESG 风险分**——只给可解释信号。

| 边界 | 内容 |
|---|---|
| 含 | E 子线：排放（TRI/GHGRP）、环境合规与执法（ECHO）、碳市场（JRC EU ETS）；S 子线：职业安全（OSHA ITA） |
| 不含 | **G 治理**（归 company 域）；**证券执法**（归 legal 域，按事实粒度非「都涉法律」）；评级层数据（MSCI 等付费，不做——规划 §七） |
| 主体级红线 | **设施绝不进 company 表**（地点/运营单元≠法人）；不采个人数据（OSHA 行为机构级申报） |

## 2. 源、国家与数据可用性

| 源 | 子线 | 覆盖 | 接口形态 | raw 批 / 体积 | 状态 |
|---|---|---|---|---|---|
| ECHO | E | 设施合规+执法案件+排放（6 zip） | 批量 zip | 2026-10-12-echodownloads / 1.2G | staging ✅（v21 两批 31.7GB：facility 320.8万 + facility_metric 2,877万 + enforcement_action 16.3万） |
| TRI | E | 设施毒物排放+化学品字典 | efservice XML | 2026-10-12-efservice-fulltable / 147M | staging ✅（facility 64,990，FRS 桥 100%；排放量事实表已被 efservice 下线，量级线改走 ECHO POLL_RPT/Basic Plus） |
| GHGRP | E | 设施温室气体年报 RY2010-2023 | xlsx zip | 2026-10-12-ghgrp-data-sets / 28M | staging ✅（facility 8,778 + facility_metric 509,249 = 总量/12 气体/37 subpart 维，§3.2） |
| JRC EU ETS-FIRMS | E | EUTL 账户→企业映射（LEI/VAT/BVD+校验元数据） | xlsx | 2026-10-12-euets-firms-v2 / 5.4M | staging ✅（company_identifier_assertion 32,112 行：validated 73% 可升强键、LEI 5,271、BVD 90%；person/政府类账户红线筛弃 7,248） |
| OSHA ITA | S | 设施工伤申报 2016-2023（2024 待另发文件） | zip（UA 过 Akamai） | 2026-10-12-ita-injury-data / 8 zip | staging ✅（facility 1,075,108 + facility_metric 11,245,252 = 14 指标/设施年零值稀疏 + 双分母，§3.3） |
| 排污许可（CN） | E | 许可证+年度执行报告 | HTML | — | 探针已验证，通道受阻待采 |

样本：`docs/domains/samples/esg-legal/`（表头/行样/XML/xlsx 表头切片）。

**国家覆盖矩阵（esg 侧）**：

| 区域 | E（排放/许可/碳） | S（职业安全） | 现状 | 区域键 |
|---|---|---|---|---|
| **US** | ECHO+TRI+GHGRP ✅ staged（E 三源排放+合规齐） | OSHA ITA ✅ staged（S 支柱 1,075,108 设施 + 1,124.5 万年度计数） | 设施主档多源汇流中（FRS 桥：ECHO 100% / TRI 100% / GHGRP 96%；OSHA 键=establishment_id 独立轴，挂接走 company_name+EIN 弱键后置线） | FRS/Registry + CIK/LEI |
| **EU** | ETS FIRMS ✅ staged（企业映射层 3.2 万行，validated 73%） | — | EU 侧设施登记库（EEA/EUTL 设施粒）排队 | EUTL→LEI/VAT |
| **CN** | 排污许可（通道受阻） | 随排污许可线 | 二档 | **USCC + 排污许可证号**（最强键） |
| JP/KR | PRTR（通道受阻） | — | 三档 | — |

覆盖策略：**逐国开设施登记库**（US 满 → CN 通道恢复即开，主战场 → JP/KR/EEA 排队）；**先有键再发射**——一国数据没有设施/企业键就先不发，发不出可查询的东西，宁可等。

## 3. 主体与事实模型

| 主体类型 | 例 | 是否建 entity | 强键 | 说明 |
|---|---|---|---|---|
| 设施 | ECHO/TRI/GHGRP 工厂 | 是（**facility 共享主档**，非 company 表） | FRS/Registry ID、TRI Facility ID、GHGRP Facility ID、排污许可证号 | environment/safety 共用（对辩裁定）；绝不作企业合并键 |
| 企业 | 母公司/运营方 | 是（company 域主体） | uscc/lei/cik… | 经 identifier 注册表解析 |
| 化学品 | TRI 字典条目 | 否（维度表） | CAS 号 | 参考维度，不作合并键 |

事实模型（2026-10-13 与 Codex 对辩收敛）：

| 事实 | rec_type（v2.1.6 已注册） | 说明 |
|---|---|---|
| 设施主档 | `facility`（**共享**，非本域私有） | 标识挂设施侧：FRS/TRI/GHGRP ID、许可证号 |
| 周期量化指标 | `facility_metric` | 长表原子指标：`设施+期间+metric_code+值+单位+dimensions`；dimensions 承载 CAS/介质/subpart；幂等键**含期间与维度** |
| 环境执法 | `enforcement_action`（`action_domain=environment`） | 与 SEC 执法共用字段契约；EPA 案件**不伪造**成披露文档 |

设施↔企业挂接两阶段：PARENT 名字等弱键先落 `relationship_assertion`（原值+角色+解析等级+证据），强键命中或达可审计阈值才升 `facility ─operated_by/owned_by→ company` edge。汇流键：CN=USCC+许可证号；US=FRS/Registry+PARENT 弱键；EU=EUTL→LEI/VAT。

管道：raw 已按 v2 契约入账（manifest 账本+due 标记，5 源 weekly/quarterly 在册，`node harvest/shared/due.mjs --due` 巡检）；发射走五段 parse→emit-staging→qa→promote（唯一写入口）。

### 3.1 ECHO 宽表长表化发射契约（v2.1.7）

ECHO exporter 导出**单设施单行**（宽表，~150 列），**全部 5+ 程序**横铺：CAA / CWA / RCRA / SDWA / TRI / GHGRP + 案件表独立。原始一设施一行无法直接入 `facility`/`facility_metric`/`enforcement_action` 三型长表——必须经一次**宽→长**规整。规整规则（ECHO 发射器、ECHO case 发射器两份都依此）：

**3.1.1 宽表列分类（`echo.exporter-rows.csv` 实测 150 列）**

| 列族 | 字段 | 落型 | 字段名规整 |
|---|---|---|---|
| 设施主档 | `FAC_NAME`/`FAC_STREET`/`FAC_CITY`/`FAC_STATE`/`FAC_ZIP`/`FAC_COUNTY`/`FAC_LAT`/`FAC_LON`/`FAC_NAICS_CODES`/`FAC_SIC_CODES` | `facility` | `subject.name.address.{street,city,state,zip,county,lat,lon,region,country=US}`（lat/lon 为 WGS84 数值，不为字符串）；`subject.classification[]`（NAICS+SIC）。**country 例外**：`FAC_STATE` 为美属领地码（PR/GU/VI/MP/AS）时 country=领地独立 ISO 3166-1 alpha-2 非 "US"（设施物理所在国，staging-schema §3.1；同款见 §3.2 GHGRP） |
| 设施注册号（每程序一列） | `AIR_IDS` / `NPDES_IDS` / `RCRA_IDS` / `SDWA_IDS` / `TRI_IDS` / `GHG_IDS` | `facility` | `fact.program_ids: {air, npdes, rcra, sdwa, tri, ghg}`（key=程序域 snake_case，value=逗号分隔的程序 ID 串；空列不落键） |
| 程序合规状态/计数 | `CAA_QTRS_IN_COMPLIANCE`/`CAA_QTRS_IN_NONCOMPL` / `CWA_*` / `RCRA_*`（**SDWA 无 QTRS 计数/史列**，只有 `SDWA_COMPLIANCE_STATUS`/`SDWA_SNC_FLAG`/动作计数） | `facility_metric` | 详见 §3.1.2（季度史解） + §3.1.3（metric vs action 边界） |
| 罚金/最近处罚 | `*_PENALTIES` / `*_LAST_PENALTY_AMT` / `*_DATE_LAST_PENALTY` / `*_LAST_PENALTY_ACTIVITY_ID` | `enforcement_action`（候选，ECHO case 表作权威） | 落**候选**而非主源：ECHO case 表（`echo.case-rows.csv`）有 `CASE_NUMBER`+`HQ_DIVISION`+`TOTAL_PENALTY_ASSESSED_AMT`+`ENF_SUMMARY_TEXT` 是主入口；exporter 行**只补全/核对**，不二次开案 |
| 季度合规史字符串 | `CAA_3YR_COMPL_QTRS_HISTORY` / `RCRA_3YR_COMPL_QTRS_HISTORY`（12 字符）/ `CWA_13QTRS_COMPL_HISTORY`（13 字符） | `facility_metric` × N | 详见 §3.1.2；**SDWA 无史列**（实测 133 列无 SDWA history） |

**3.1.2 季度合规史字符串解（2026-10-14 对 2026-10-12 批 30k 行实测钉死，取代 v2.1.7 初版 Y/N 假设）**

史列共 3 根（`CAA_3YR_COMPL_QTRS_HISTORY`、`RCRA_3YR_COMPL_QTRS_HISTORY`、`CWA_13QTRS_COMPL_HISTORY`）；字符串**每字符=一个季度**，方向**最旧在前、末字符=抓取日所在进行中季**（ECHO DFR data dictionary 官方："earliest to latest, the last column being current"）。窗口：12 字符 = 11 已完成季 + 当季；CWA 13 字符 = 12 已完成季 + 当季。

字符语义（实测字符集**只有** `_`/空格/V/S/U——Y/N 不存在）：

| 字符 | 含义 | 落 `metric_value` + 维 | 实证 |
|---|---|---|---|
| `_` / 空格 | 该季**无违规**（in_compliance） | `metric_value=1`，`dimensions.compliance_status=in_compliance` | "No Violation Identified" 设施史串全 `_`；计入合规分母 |
| `V` | 该季**违规**（non_compliance） | `metric_value=0`，`dimensions.compliance_status=non_compliance` | 计入 `*_QTRS_WITH_NC`（20,938/20,938 行 `bad===nc`） |
| `S` | 该季**重大违规**（SNC） | `metric_value=0`，`dimensions.compliance_status=significant_non_compliance` | 同上计入 NC 口径 |
| `U` | 该季**未定**（undetermined） | `metric_value=0`，`dimensions.compliance_status=undetermined` | EPA **不计**入 QTRS_WITH_NC（319/319 行 `bad−nU===nc`）——不是违规 |
| 其他字符 | 未知 | **跳行**并计 `unknownChars`（不猜） | 实测未出现，防御性保留 |

索引映射：`qtr_index=i`（i=0 最旧）⇒ 端日 `qtr_end = (抓取日所在季) − (len−1−i) 个季度`；末位 `in_progress=true`，其 `period_end` 在未来（当季未完），发射器落行级 `qa.flags=["qtr_in_progress"]`（**不进 dimensions**——进 dimensions 会分裂 promote 幂等键，同季在下一批补完后新旧两行并存双计；qa 旗标不影响键，后批 upsert 自然覆盖）。`metric_code` 模板 `{PROGRAM}_QTR_COMPLIANCE_HISTORY`（例 `CAA_QTR_COMPLIANCE_HISTORY`）；`metric_unit=count`；期间走 `period_type=quarter` + `period_start`/`period_end`（ISO）+ `reporting_period` 标签 `YYYY-Qn`；`dimensions.program={PROGRAM}` + `dimensions.compliance_status=...`。CWA 史串实测**变长 1-13**（新纳管设施窗口短），末位锚定天然兼容。**幂等键**（含期间+程序+合规等级）保证重跑同批覆盖。解算统一走 `harvest/shared/lib/wide-long.mjs` 的 `resolveQtrHistory()`。

**3.1.3 metric vs action 边界**

| 判据 | 落型 | 理由 |
|---|---|---|
| 累计计数 / 状态值 / 季度合规字符 | `facility_metric` | 时间序列原子指标；不指向具体案件 |
| 单次事件（带 `CASE_NUMBER`/`ACTIVITY_ID`） | `enforcement_action` | 案件级；走 ECHO case 表（`echo.case-rows.csv`）作主源——`TOTAL_PENALTY_ASSESSED_AMT`+`HQ_DIVISION`+`ENF_SUMMARY_TEXT` 三件套是事实载荷。**country_code=链上设施物理所在国**（CASE_FACILITIES `STATE_CODE` 领地码 PR/GU/VI/MP/AS → 独立 alpha-2，同 §3.1.1 例外；案≠设施链的不发射，无设施国别无关行） |
| exporter 行的 `*_LAST_PENALTY_*` | `enforcement_action` 候选（**非权威**） | 仅作 exporer 宽表→case 表的**核对键**（`ACTIVITY_ID` 关联到 case 表的 `ACTIVITY_ID`/`CASE_NUMBER`）；不直接开案，QA 阻断"宽表造案" |

**3.1.4 不发射字段（防杜撰）**

- `PARENT_COMPANY_NAME`（exporter 有但非全）：**不**升 `facility.operators`，只作弱键走 `relationship_assertion`（§3 两阶段）；ECHO FRS 关联表才是企业强键源。
- `FAC_DERIVED_PLACE_CODE`/`FAC_DERIVED_TRIBAL_LAND` 等派生字段：仅作 `fact.facility_attributes` 留底，不参与企业匹配/合规判定。
- 程序列未取（`AIR_IDS` 为空）：不落空键；发射器输出**空 hash** 的 `program_ids`，调用方可据此判断该程序是否进过 ECHO。

### 3.2 GHGRP 年度汇总表发射契约（v2.1.7，2026-10-14）

GHGRP 数据汇总表 = **zip 内 14 个年度 xlsx**（`ghgp_data_2010.xlsx`…`_2023.xlsx`，单文件=单申报年 RY，一设施一行），非单一宽表。表头行 = col0 `'Facility Id'`（前有 banner 行，内含 `"as of M/D/YYYY"` 数据刃口=该年文件的发布快照日）；列集**跨年漂移**（2010=53 列，2016+=66 列——后期新增 subpart 列）；2018-2022 批文件把整数列存成浮点串（`'1004377.0'`），发射前须 `intStr` 归一。

| 内容 | 落型 | 规则 |
|---|---|---|
| 设施主档 | `facility` | **只从最新申报年文件发射**（文件按年降序扫，首见即发）——同键 `ghgrp:<Facility Id>` 批内不重复；`as_of_date`=该年文件 banner 刃口；`ghgrp_facility_id` 主锚 + FRS Id 桥（96%，缺桥=源 None 非解析缺失）；`program_ids {ghg}`；subparts/sectors 串与 Y/N 三问（CO2 捕集/离场转运、CEMS）留 `facility_attributes`；country_code 按州/领地 ISO（PR/GU/VI/MP/AS，47 领地设施） |
| 设施总排放 | `facility_metric` | `metric_code=ghg_tons_co2e` + `metric_unit=tCO2e`（全表 AR4 GWP 口径），`dimensions={}`（无维度=总），RY 全 14 年 |
| 气体分解 | `facility_metric` ×12 | `dimensions.gas` ∈ co2_non_biogenic/ch4/n2o/hfc/pfc/sf6/nf3/other_fully_fluorinated/hfe/very_short_lived/other/biogenic_co2；**biogenic 列单位是 tCO2**（GWP=1 数值等价 tCO2e）——不换算不杜撰 |
| 分过程（subpart）| `facility_metric` ×N | `dimensions.subpart`=EPA 子部码（C/D/E…/HH/II/KK/TT，37 列名→码固定映射）；W 六列（Offshore/Processing/Transmission/Underground/LNG×2）同属 subpart W，`dimensions.segment` 细分——**不细分则同设施同年 W 多段撞幂等键**；发射码与设施 `Industry Type (subparts)` 串交叉核对，不符记 `qa.flags=["subpart_not_declared"]`（0.11%—— EPA 自身口径差，不丢行） |
| 期间 | — | `period_type=annual` + `period_start/end`=RY 年界 + `reporting_period=YYYY`；幂等键含年 |
| ORIS 电厂交叉表 | 不发射 | 维度映射件，留 raw（电力设施身份对齐后续专项） |

验证记录（2026-10-14 批）：300 设施×（总+12 气体+2 过程）对 openpyxl 地真 **0 偏差**；RY2020 全设施总排放合计 **2,402,676,374 tCO2e 与地真逐吨相等**；509,249 metric 键 0 重复；气体分解和=总量（抽查）。**基建修复**：`harvest/shared/xlsx.mjs` 自闭合单元格 `<c r="R278" s="18"/>` 吞 `/` 致整行错位（GHGRP 首触发，HKEX 未触发过）——单遍标签扫描重写，全仓 xlsx 读取受益。

### 3.3 OSHA ITA 300A 年度申报发射契约（v2.1.9，2026-10-14）

ITA（Injury Tracking Application）= 高危行业雇主年度电子申报的 **300A 汇总表**（一 establishment × 申报年一行；8 zip 2016-2023 各一 CSV）。**2023/2024 合批文件实测仅含 CY2023 行**——CY2024 待 OSHA 另发文件（yearly due）。数据陷阱：`created_timestamp` 三格式（`M/D/YYYY[ H:MM:SS]` 与 SAS `DDMMMYY:HH:MM:SS`）；2019 批 `year_filing_for` 存浮点串 `'2019.00'`；2016-2022 列序 31 列 vs 2023+ 32 列（重排+`naics_year`）——按表头名索引；state 大小写漂移统一大写。

| 面 | 去向 | 契约 |
|---|---|---|
| 设施主档 | `facility` | 键 `osha_establishment_id`（v2.1.9 核验入册：跨年稳定，2021 批抽样 id 在 2016 批全命中）；**最新申报年首见即发**（文件年降序扫），as_of=胜出行 created 日期部；EIN/company_name **不入 facility 行**（企业合并键红线——挂接后置线按 company_name+EIN 弱键重读 raw，同 §3.1.4 PARENT 惯例） |
| 同年重报 | 行内去重 | 同 (establishment_id, year) 多次申报（2021 批 2,042 组 change_reason）按 `created_timestamp` 新者胜，**输家整行弃不混拼**；跨文件同年撞行防重 |
| 14 计数指标 | `facility_metric` | cases 族（dafw/djtr/other/injuries/poisonings/respiratory/skin/hearing/other_illnesses→`case_count`）、deaths→`count`、dafw/djtr 天数→`day_away_from_work`/`job_restricted_days`、**双分母** hours/persons（§4 率公式输入，0 也发射）；**其余零值不发射**（查询 COALESCE 兜 0，同 GHGRP 气体列稀疏惯例）；`dimensions={}` |
| 率指标 | 不发射 | dart/trir/severity/ltifr §4 查询期按需算（分子 200k/分母固化公式），raw 原子量在此 |

## 4. 受控筛选字段（filters / facets，进 domain-spec.json）

| filter | 类型 | 说明 |
|---|---|---|
| `company_registration_country` | keyword | 企业主体注册国 |
| `facility_country` / `facility_state_or_region` | keyword | 设施物理所在国/州省 |
| `facility_id` | keyword | FRS/Registry、TRI、GHGRP 设施 ID |
| `facility_match_status` | keyword | 设施→企业挂接状态（edge / assertion / unlinked） |
| `company_link_confidence` | keyword | 挂接依据强度（strong_key / parent_name） |
| `subline` | keyword | E / S 子线 |
| `metric_code` | keyword | 指标码（ghg_tons_co2e / tri_release_lbs / osha_* …） |
| `metric_value` | range | 指标值（须配 metric_code） |
| `reporting_period` / `reporting_year` | keyword / range | 申报期间 |
| `chemical_cas` | keyword | TRI 化学品维度 |
| `ghgrp_subpart` | keyword | GHGRP 分行业子部 |
| `industry_naics` | keyword | 行业切分 |
| `action_program` | keyword | CAA/RCRA/CWA/…（ECHO 程序面；旧名 violation_program） |
| `action_status` | keyword | 开放/结案 |
| `action_date` | range | 执法日期 |
| `penalty_amount_usd` | range | 罚金 |
| `source` / `source_observed_at` | keyword / range | 源与观测时间 |

facets 建议首发：`metric_code`、`action_program`、`facility_country`、`industry_naics`、`reporting_period`。

**派生 metric（不预存、按需算）**——OSHA ITA raw 计数入 `facility_metric`（**发射实码** v2.1.9：`osha_dafw_cases`/`osha_djtr_cases`/`osha_other_cases`/`osha_deaths`/`osha_dafw_days`/`osha_djtr_days`/`osha_injuries` + 病类四计数 + 双分母 `osha_hours_worked`/`osha_avg_employees`；§3.3 契约表），率指标**不预存**为 fact 行，而是 domain-spec 写明派生公式（公式引用 metric 实码），按需在 T2 服务端或客户端算：

| 派生指标 | 公式（引用 metric 实码） | 备注 |
|---|---|---|
| `osha_dart_rate` | `osha_dafw_cases × 200000 / osha_hours_worked` | 伤病天数率（DART） |
| `osha_trir` | `(osha_dafw_cases + osha_djtr_cases + osha_other_cases) × 200000 / osha_hours_worked` | 总可记录工伤率（TRIR=1 公式中三件套：含 day-away-from-work + job-transfer-or-restriction + other recordable） |
| `osha_severity_rate` | `(osha_dafw_days + osha_djtr_days) × 200000 / osha_hours_worked` | 严重度（天数×密度） |
| `osha_ltifr` | `osha_deaths × 200000 / osha_hours_worked` | 致命伤害率（极端少用） |

**同业对比必带 `industry_naics` + `establishment_size_band`（10-249 / 250+ / <10 工人）**——size 不带则拒出（OSHA 公开数据年企业级元数据含 size_band；usecase E-04 默认按 NAICS 6 位 + size 双轴分位）。**raw count 入库、公式进 domain-spec** 是 v2.1.7 原则——避免预存行反复刷新、避免率/计数口径不一致、避免分母缺失时的"0/0"假象（按需算时同 input 必出同 output）。

## 5. 用例矩阵与验收条件

用例编号只代表**用户要完成的任务**——数据缺口进 §2 覆盖矩阵、交付格式进 §6 T 层契约，都不占用例编号（对辩裁定）。CN 排污许可核查是覆盖项不是用例。

| # | 用例 | 验收要点 | 阶段 |
|---|---|---|---|
| E-01 | 供应商/投资标的**批量设施 ESG 信号尽调**（附覆盖边界） | `mode=screen`；逐行返回+coverage_assertion；措辞「已入库源无信号」非「无风险」 | P1 |
| E-02 | **环境执法、罚金与重复违规筛选** | action_program/penalty/date 组合筛选；T2 逐案件证据引文 | P1 |
| E-03 | **排放、化学品危害与变化趋势比较** | metric 时间序列+chemical_cas 维度+行业分位 | P1 |
| E-04 | **OSHA 工作场所安全指标与同行筛选** | S 子线独立用例（伤病率/严重事件计数/同业对比） | P1 |
| E-05 | 强键验证后的**跨区设施排放证据聚合**（EU ETS+GHGRP） | 口径归一与强键覆盖完成前只卖「已验证设施覆盖+排放证据」，不卖集团碳盘查 | P2 |
| E-06 | **供应链披露真实性核验** | 企业自报值 vs 设施实测交叉对照，逐差异给证据锚点 | P2 |

商业分层：L1 全部免费公开流（本域现状）；L2 不涉；评级层不做（§1 边界）。

## 6. 对外接口（本域）

跨域契约（三动词/T 层四元/Filter DSL/匹配六态）见 [api.md](api.md)，此处只写 esg 专有部分：

```
POST /esg/search      filters=§4；facets/facets_only；mode:"screen"
                      （输入 {name, identifiers[], facility_country}）
                      record_kind = facility | facility_metric | enforcement_action
POST /esg/read        target:{type:"company"|"facility", id} + level=tier1|2|3
                      （设施未挂接企业仍可直读——P1 必需，否则 ESG 首批数据不可交付）
POST /esg/ask         P1 未启用
```

T 层内容（企业主键聚合；T1 也带证据短锚点）：

| 层 | esg 内容 |
|---|---|
| T1 | 匹配等级+覆盖设施 n/已解析 n、最新期间指标摘要（如 `2023 GHGRP: 12,300 tCO2e`）、近三年 ECHO 案件数与罚金、OSHA 摘要、来源覆盖+「未覆盖≠无风险」 |
| T2 | 纳入/排除设施清单+挂接依据（edge/断言等级）；facility_metric 明细（设施/期间/metric_code/值/单位/维度/源行键）；enforcement_action 摘要（机关/案件号/日期/罚金/状态/案件页锚点） |
| T3 | 证据包：raw_path+官方 URL+sha256+批次+表/行/XML 路径；指标行 evidence_tokens，不伪造 doc_tokens |

## 7. domain-spec 与 CLI（P1 ✅ 2026-10-14）

受控字段表由本文 §4/§5 生成或反向校验（本文为唯一真源）。落位：spec=`harvest/domains/esg/domain-spec.json`，适配器=`harvest/domains/esg/export.mjs`（staging 直扫：manifest 账本发现 domain_code=esg 的 complete 批，逐 源域×rec_type 取 batch_id 最新；promote/db 层后置不阻塞出口），CLI 基座=`harvest/shared/domain-export.mjs`（api.md §5）。

```text
node harvest/shared/domain-export.mjs esg search --filter 'action_program=AIR' \
  --filter 'penalty_amount_usd>=500000' --facets action_program --fmt csv -o cases.csv
node harvest/shared/domain-export.mjs esg search --filter record_kind=facility_metric \
  --filter metric_code=osha_trir --filter facility_state_or_region=OH --fmt jsonl   # 派生率实算
node harvest/shared/domain-export.mjs esg read --id 1065594 --level tier2          # 设施标识值任一型命中
node harvest/shared/domain-export.mjs esg search --mode screen --input suppliers.jsonl --fmt jsonl
```

实装要点：record_kind 四值（facility / facility_metric / enforcement_action / company_identifier_assertion）；派生率查询期实算不预存（分母缺失/0 不出行）；行级 includes 预筛门只开在 JSON 字符串值字段（facility_id/metric_code/reporting_period/source 等）；screen 双粒（cia 企业面优先、facility 设施面），设施行按标识值重叠聚类——FRS 共享=多源互证非歧义，标识无交集同名=ambiguous；无国别不做名称面（api.md §8 双要素）。

## 8. 质量门、负面语义与路线图

| 门 | 判定 | 处置 |
|---|---|---|
| 设施冒充企业 | facility 行带 company 合并键 | 阻断 |
| 指标维度缺失 | 幂等键缺期间/化学品维度 | 阻断（会撞键） |
| 母公司名字解析 | 无强键命中即升 edge | 阻断——只能停在 assertion |
| 黑箱风险分 | 输出无证据链的 ESG 评分 | 阻断——只给可解释信号 |

负面语义：screen 模式未命中=`no_match_in_coverage` + coverage_assertion（api.md §4），esg 侧措辞再弱一档（「已入库源+当前设施匹配下无信号」）。

路线图（绑定发射顺序）：
1. ~~rec_type 注册 v2.1.x~~ ✅ v2.1.6 已注册（2026-10-13，staging-schema §2）；
2. ~~发射：ECHO（设施+案件）→ TRI → GHGRP → JRC 映射 → OSHA~~ ✅ 五源全发射（2026-10-14，§1 状态行）；
3. ~~`esg.domain-spec.json` + domain-export esg 子命令（P1 出口闭环）~~ ✅ 2026-10-14 落地（§7：harvest/domains/esg/ 适配器 + spec；五源 45M 行直扫可查）→ ~~P2 HTTP/MCP~~ ✅（2026-10-15，跨域传输壳开箱即用：harvest/shared/domain-api.mjs 七端点 + domain-mcp.mjs stdio 三工具，registry 闭集自动纳入 esg——esg 面验证：自描述四 record_kinds/enforcement_action 157,053 行 facets 精确/facility 池 794,251 source 分布对账；facility_metric 直扫 1,124 万行 >120s 超时为 adapter 性能特性，非传输面契约问题）→ ask（设计已档 api.md §9，P2a 模板问答零 LLM，实现待审）；
4. CN 排污许可通道恢复即接入（cn 线单独立源，不混海外线）；JP/KR PRTR 排队。**2026-10-15 收尾记档**：permit.mee.gov.cn 整站持续不可达（两轮低频复探 12 连 000，非分页问题非本项目侧——10-12 探针曾在晚间成功，疑源站限流/出口波动），不再挂监视空转；重探动作留给下一批 due 扫描或人工，恢复通过后按 tmp/probe-permit-mee/FINDINGS.md 下一步（浏览器翻页抓真实 XHR → 立 harvest/cn/mee-permit/）。

## 变更日志

- 2026-10-20：**立第三方 API 集成册 `esg-thirdparty-api-design.md` + Wave 1 落地**（wrap-first 裁定：keyless API 先封装不下载数据）——EITI Datasette 采掘业支付面（resolve kind=`eiti_name` / related kind=`eiti_payments`；104,484 支付行 × 451 政府机构 × IMF GFS 税类）provider 落 `service/esg/thirdparty/`，live 全链路真机过（Equinor ~$353M 三国支付）。已核坑：SQL 面 `?sql=` 对 view 不可用 → 视图路径 `__like`/`__exact` 魔参；`eiti_id_company` 值带前缀（adapter 归一化）。EUTL/THETIS/慈善三柱=批线 A 下载不占本册卡位（§5）。
- 2026-10-15（二）：**域收尾**（用户裁定：ESG 与法律两域尽快收尾）。§8 路线图收拢——ask 转设计已档态（api.md §9 P2a 模板问答零 LLM/P2b LLM 仅改写层，实现待审）；CN 排污许可记档「整站持续不可达 12 连 000，停监视空转，恢复后按 FINDINGS 立线」；JP/KR PRTR 维持三档排队。本域发射/适配器/双传输面（HTTP+MCP）全绿，无未档挂账。
- 2026-10-13：立文。吸收原 `environment` 建域计划；E+S 同域、G 归 company、safety 不单立（用户裁定：暂不扩充领域）。事实模型采 Codex 对辩收敛方案。
- 2026-10-13：接口与用例并入主档（用户裁定：接口和 use case 一个文档），采 codex/agy 两轮对辩收敛；原线级设计文档废止、内容并入本文与 [api.md](api.md)。用例重排：CN 阻塞项移覆盖矩阵、T3 交付移 T 层契约、新增 E-04（OSHA）/E-06（披露核验）、碳画像改名跨区证据聚合（P2）。read 支持 facility 直读。
- 2026-10-13：v2.1.7 立文——**ECHO 宽表长表化发射契约**（§3.1，`echo.exporter-rows.csv` 150 列实测分类：设施主档/program_ids/12 字符季度解/metric vs action 边界/不发射字段防杜撰）；**OSHA 率派生**（§4：`dart_rate`/`trir`/`severity_rate`/`ltifr` 按需算 + 同业 NAICS+size 双轴）。
- 2026-10-14：**§3.1.2 季度史语义对实测数据钉死纠错**——字符集只有 `_`/空格/V/S/U（Y/N 不存在）；`_`=无违规非"数据不足"；方向最旧在前、末字符=当季（DFR 字典官方）；CWA 史列实名 `CWA_13QTRS_COMPL_HISTORY`（13 字符）；SDWA 无史列。解算统一走 `harvest/shared/lib/wide-long.mjs` `resolveQtrHistory()`。
- 2026-10-14：**§3.2 GHGRP 发射契约立文**——14 年度 xlsx（列集跨年漂移 53→66、2018-2022 整数存浮点串）；主档最新年首见、metric 全年（总/12 气体/37 subpart 维，W 六段 segment 细分防撞键）；300 设施×15 格地真 0 偏差 + RY2020 合计逐吨相等；**基建修复 shared/xlsx.mjs 自闭合单元格错位**。TRI 排放量线纠正：efservice 年度事实表已下线，量级改走 ECHO POLL_RPT/Basic Plus。源目录治理：us/epa-* 双目录并入 us/echo/us/tri/us/ghgrp（registry 59 源对齐）。
- 2026-10-14：**JRC EU ETS-FIRMS 发射**——`company_identifier_assertion` 行型正名入册（staging-schema §2 v2.1.9；qa-gates 旧型行白名单对齐，存量批语义一致不重发）。32,112 行（企业 5 类账户；**红线筛**：person 类 6,398 整类弃——源无自然人/法人标记且 national_id_number 敏感；政府/基础设施类 850 弃）；validated 23,424 行是 promote 升强键/edge 的「受信映射（EUTL→LEI 等）」入口（§70 两阶段挂接）；LEI 强键 5,271 + BVD 软标识 28,974 走 fact。快照刃口 2022-01-28（README 序列日期 44592）。
- 2026-10-14：**OSHA ITA 发射（§8 路线图 2 收官——五源全发射）**——§3.3 契约立文。facility 1,075,108（`osha_establishment_id` v2.1.9 核验入册：跨年稳定）+ facility_metric 11,245,252（14 指标零值稀疏 + hours/persons 双分母例外；§4 率公式输入）。同年重报按 created_timestamp 新者胜（4,703 组，输家整行弃）；EIN/company_name 留 raw（企业合并键红线）。同批注册：api.md §3.1 单位白名单 +`hours`/`persons`；§3 设施标识表补 `echo_facility_registry_id` 漏行。**§4 率派生公式对齐 metric 实码**（`osha_dafw_cases × 200000 / osha_hours_worked` 形态，v2.1.7 草拟的 `osha_*_raw` 命名废止）。2023/2024 合批实测仅含 CY2023——CY2024 待另发文件。地真：est 1065594 双申报取 2/27/2024 胜出行逐字段一致；11.25M metric 0 孤儿、0 重复键。
- 2026-10-14：**§7 P1 出口闭环（§8 路线图 3 ✅）**——`harvest/domains/esg/{domain-spec.json,export.mjs}` 落地（CLI 基座 api.md §5，company/healthcare 同批由并行线建立）。esg 适配器=staging 直扫（manifest 账本驱动 9 批 45M 行；行级 includes 门只开字符串值字段）；派生率（trir/dart/severity/ltifr）查询期实算，行内可求值过滤前压扫描期（州/国/设施/期），分母缺失/0 不出行；screen 六态双粒（cia 企业面/facility 设施面，标识重叠聚类防「多源互证误判歧义」），无国别不做名称面。手验：OH TRIR 928764=75.95/(1+2+9)×200000÷31600、750827=15.26；DE validated cia 3,958 行精确计数；osha_deaths 2023=804 行；游标翻页无重叠。facility_match_status/company_link_confidence 不入 spec（挂接层未建不占位，400 挡）。
- 2026-10-14：**ECHO country_code 领地修正**——§3.1/§3.1.3 补钉：exporter `FAC_STATE` 与 CASE_FACILITIES `STATE_CODE` 对美属领地仍填领地码（PR/GU/VI/MP/AS），country_code 按设施物理所在国独立映射 ISO 3166-1 alpha-2（不再一律 "US"；对齐 §3.2 GHGRP 同款先例）。两批发射器补 `ccForState()` 重发：facility 3,207,998（PR 10,122/VI 1,495/GU 794/MP 394/AS 231）+ facility_metric 28,773,424（PR 87,423/VI 9,011/GU 7,587/MP 1,866/AS 474）+ enforcement_action 163,359（PR 5,009/VI 932/GU 219/MP 76/AS 70），manifest predicate 补记。
- 2026-10-15：**esg 面接入 P2 传输壳**（§8 路线图 3 P2 段 ✅）。legal 线落地的跨域传输件（harvest/shared/domain-api.mjs HTTP 七端点 + domain-mcp.mjs stdio 三工具 + domain-bridge.mjs CLI 桥）registry 驱动开箱纳入 esg——零域代码新增，仅验证：HTTP 自描述（四 record_kinds + 20 filters 闭集枚举）、enforcement_action search 157,053 行 facets 精确（WAT 18,822/TOX 13,793/AIR 8,378）、MCP facility 池 794,251 唯一设施 source 分布对账（echo 676,259/osha-ita 112,322/tri 5,110）。已知边界：facility_metric 直扫 11.24M 行超 120s 传输超时（adapter 全表扫无索引，P1 直扫特性——流式/索引化留 P3 性能面，不属传输契约）。
