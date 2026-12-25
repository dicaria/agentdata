# transportation — 交通运输域

> domain: transportation
> 立轴：2026-11-10（0.3.54，registry.json v2 第九域；用户裁定 A「随 0.3.54 立轴+搬迁+CCAR 入新域，一次切干净」）
> 定位：**运输器物与运营人的安全/合规事实层**——四子线（航空/公路/铁路/海事）的器物册
> （航空器/承运人/机车/船舶）+ 事件流（事故/检查/滞留/召回）。公司仍是主档主体：本域发
> 「谁在运营什么、出了什么事」，机主/运营人是**属性边不是合并键**（产品/器物标识绝不作企业
> 合并键——批准文号同理，总契约跨领域硬约束 §1 在此同样生效）。

## §0 立轴对辩记录（门槛+对辩，2026-10-26 翻案后新域规程）

- **门槛①（≥1 源进 raw）不满足**：85 个 raw 域无一运输轴。**门槛②（明确买单方）软证据**：
  FMCSA 行自立项起即标注「供应链/交通公司主档」；Paris MoU low_performance_companies
  本身就是承运人筛查面（screen 契约现役）。
- **先例援引**：economy（0.3.23 第八域）立轴时同样 raw 未启动——SDK 面随轴上线、raw 后补，
  registry note 明载「raw 批线未启动」。security 立轴时仅 2 面。
- **归拢论（主论点）**：本轴**事实上已存在**——7 个现役 SDK 面散落在 esg（6：euasl +
  paris_mou 四面 + thetis_mrv）与 company（1：us_fmcsa_carriers）；cli.py 版本账 0.3.22
  那条原文即写 **"transport compliance euasl_datasets"**——euasl 当年发版已被定性为运输合规。
  立轴是归拢既有生产面，不是造新轴。
- **覆盖矩阵支撑**（2026-11-10 盘）：四模式均有实证配方——海事（Paris MoU/Tokyo MoU/
  THETIS，全球）、公路（FMCSA/NHTSA，US）、航空（EASA/EUASL/CA TC/NTSB）、铁路（ERA
  RINF+ERATV，EU）；registry pending 的 `auto-parts`（工信部公告/召回）= CN 公路线归宿。
  主要国未探缺口：US FAA N-Number、UK CAA G-INFO、AU CASA/ATSB、JP MLIT/JTSB。
- **反方与回应**：①「esg 会变薄（13→7）」——esg 回归 E+S 本义（排放/设施/食安），海事
  安全监督本就不是环境；②「等 raw 落批再立」——违背 economy 先例且 7 面已在生产，域归属
  撕裂每多拖一批成本越高；③「FMCSA 留 company」——USDOT 号的语义是运营人册，随域走。

## §1 源地图（SDK 面）

| 源 | 面 | keyless | 状态 |
|---|---|---|---|
| Paris MoU THETIS | inspections / detentions / bans / low_performance_companies | ✅ | **0.3.5 上线（时归 esg），0.3.54 迁入本域** |
| THETIS MRV | thetis_mrv_datasets | ✅ | 同上 |
| EU 委员会 EUASL | euasl_datasets（EU 航空安全禁飞名单） | ✅ | **0.3.22 上线（时标 "transport compliance"），0.3.54 迁入** |
| US FMCSA | us_fmcsa_carriers | ✅ | **0.3.51 上线（时归 company），0.3.54 迁入** |
| CA Transport Canada CCAR | ca_ccar_search + ca_ccar_aircraft | ✅ | **0.3.54 上线（册 292；RchSimpRes 裸 GET 管道参数 + print=y 一页全量，免 ViewState 免翻页；ADet 逐机四块）** |

## §2 四子线与配方（未立面）

| 子线 | 配方在册（harvest 册） | 辖区 | 形 |
|---|---|---|---|
| 海事 | Tokyo MoU（psc-mou-thetis 族） | 全球 | 同 Paris MoU 骨架 |
| 公路 | NHTSA 四平面（召回/调查/厂家/投诉） | US | bulk flat，查询面未探 |
| 航空 | EASA 批次面、NTSB avdata（四模式调查） | EU/US | 批次/下载窗 |
| 铁路 | ERA 双册（RINF 设施 + ERATV 车型） | EU | bulk/查询待探 |
| （公路 CN） | 工信部公告/召回 = pending `auto-parts` | CN | 立项时归本域子线 |

## §3 raw 批线（未启动）

CCAR id 枚举（~50 万档案页）、CADORS 五 CSV（256MB 日更，cadorsnumber 星型）、FMCSA
普查 bulk、NHTSA flat、ERA/EASA 批次——收批时 `domain_code=transportation`，通道
`harvest/domains/transportation/` 随首批建立（research/security/economy 同姿势）。
CADORS `aircraftregistration` → CCAR mark → 机主名址 = **公司×机队×安全事件三元边**
（本域旗舰查询，出口四元：企业+理由+证据+出处）。

## §4 与其他域的边

- `company`：器物册机主/运营人属性边指向公司主档；FMCSA USDOT 是运营人册键可被 company 引用。
- `legal`：禁飞/禁入（bans/EUASL）是行政措施不是执法处罚——极性仍标，叙事归本域。
- `esg`：排放（MRV 碳强度）与安全监督分家后，thetis_mrv 的排放叙事由 esg 引用本域面。
- `economy`：运输量/货运分母（日后 Comext/运输统计）归 economy，本域只发主体事实。

## 合规红线（领域专属）

- **出口四元不可省**：器物/事件不指向企业时不出口；低表现/禁入名单必须带证据链。
- **极性必须标**：检查通过 vs 滞留 vs 禁入；注册有效 vs 注销——不共用一个 status。
- **个人机主信息**：CCAR 含自然人机主名址——SDK 面照录公开册原文（us_fmcsa
  company_officer_1/2 公开册先例：owner 名/地址/城市/邮编 verbatim，零增补）；采集端
  （raw 批线）另剥个人联系方式（PRD 红线，入批时验）。

## 变更日志

- 2026-11-10：立册（0.3.54，第九域）——7 现役面迁入（esg 6 + company 1）+ CA TC CCAR
  双面上线；registry.json v2 增 `transportation`；README 领域清单同步（顺修 grants→research
  陈旧行）。
