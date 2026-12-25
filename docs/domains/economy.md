# economy — 宏观与国别统计域

> domain: economy
> 立轴：2026-11-02（0.3.23，registry.json v2 第八域）
> 定位：**国家级分母层**——宏观指标、官方统计、参考汇率、贸易镜像。公司面回答「这是谁」，
> 本域回答「这个经济体里有多大、值多少、货怎么换」。红线：本域**不发企业事实**（主体是国家
> 不是公司），不占 rec_type，不进 company 主档；raw 层按 2026-10-13 裁定仍归「参考维层」，
> 不进 db 主档。

## §1 源地图

| 源 | 面 | keyless | 状态 |
|---|---|---|---|
| World Bank WDI | `/v2/country/{c}/indicator/{i}` + `/v2/indicator` + `/v2/country` | ✅ | **SDK 0.3.23 上线**（economy wb_wdi_values / wb_wdi_indicators / wb_countries） |
| Eurostat | JSON-stat `/data/{table}` | ✅ | **SDK 0.3.23 上线**（economy eurostat_table） |
| ECB | SDMX `EXR/D.{CCY}.EUR.SP00.A` csvdata | ✅ | **SDK 0.3.23 上线**（economy ecb_fx_rates） |
| FRED | `fredgraph.csv?id=` | ✅ | **SDK 0.3.23 上线**（economy fred_series） |
| WHO xMart | OData `DATA_/{entity set}` | ✅ | **SDK 0.3.23 上线**（economy who_xmart_indicators / who_xmart_values） |
| UN Comtrade | `/public/v1/preview/...` + areas 参照表 | ✅ | **SDK 0.3.23 上线**（economy un_comtrade_trade） |
| ILOSTAT | `rplumber /data/indicator/` | ✅ | **SDK 0.3.23 上线**（economy ilo_stat_indicator） |
| IMF SDMX 2.1 | `api.imf.org/external/sdmx/2.1/`（dataflow/DSD/data 三层；CSV-only Accept 头） | ✅ | **SDK 0.3.24 上线**（economy imf_sdmx_series）——229 数据流（101 常设）WEO/GDD/CPI 均可达；country×indicator 双必填；旧主机 dataservices.imf.org 死 |
| 世行 IDS | `/v2/indicator?source=6`（目录）+ `/v2/country/{c}/indicator/{i}`（值，**去 source**） | ✅ | **SDK 0.3.24 上线**（economy wb_ids_indicators，并入 wb provider）——577 指标七族谱；值面走 wb_wdi_values 去 --source（source=6 炸 175 的翻案坑） |
| BIS SDMX | `stats.bis.org/api/v1/`（同 SDMX 2.1 骨架；CSV Accept 头） | ✅ | **SDK 0.3.24 上线**（economy bis_sdmx_series）——25 流；CBPOL（1954 起）/DSR（分部门偿债率）/XRU 均可达 |
| BLS v2 API | `api.bls.gov/publicAPI/v2/timeseries/data/`（POST JSON 体） | ✅ | **SDK 0.3.29 上线**（economy bls_series）——锚序列 CUUR0000SA0=CPI-U / LNS14000000=失业率 / CES0000000001=非农就业；keyless 25 序列×10 年窗×500 次/天；**>10 年窗本地拒**（上游倒钳保留最早十年，2010..2026→2010..2019 实钉）；flat files（download.bls.gov/pub/ CP437）=批线不立面 |
| UNSD SDG | `unstats.un.org/SDGAPI/v1/sdg/`（四端点） | ✅ | **SDK 0.3.24 上线**（economy unsd_sdg_indicators / unsd_sdg_series）——251 指标 713 序列；**area 参数装饰品**（geo 客户端切；esg 叙事双挂） |
| Comext | **专用根** `ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/ds-059341`（plain 根对 ds- 数据集 404） | ✅ | **SDK 0.3.26 上线**（economy comext_flows）——年度 HS2-4-6 双边镜像 2002 起；零过滤=413（313 亿格）；flow 1 进/2 出；**翻 册 84「doc-only」旧判**（该判立于立轴前） |
| OECD SDMX | `sdmx.oecd.org/public/rest`（data + datastructure 两层） | ✅ | **SDK 0.3.26 上线**（economy oecd_sdmx_series）——EO 119 展望/NAAG 国民账户等全谱；**「需 key」系误诊翻案**（实为裸 DF 码 404+短键 403 的形态错误）；结构先行校验段数 |
| UN WPP | `population.un.org/dataportalapi`（目录面活，数据面 401 零字节） | ⚠️ | **负面记档（2026-11-03）**：locations/indicators 免 key 但 `/data/...` 一律 401——keyless-only 降 watch；人口分母由 wb_wdi_values（SP.POP.TOTL）承担 |
| FAO / WTO / UNIDO | —— | ✗/⚠️ | **三负面记档（册 90）**：FAO 旧 API 521+bulk/opendata 双栈重置（CDP 二期）；WTO 网关活路径未出土；UNIDO CF 壳+Spring 后端（bundle 逆向）——**均不开面** |
| ABS | —— | ❌ | 走 CSV 文件面非 API（memory 配方）——**不开面**（OECD 条目 0.3.26 翻案后单列） |

## §2 SDK 面（真源：economy-thirdparty-api-design.md）

- `economy wb_wdi_values` — 一次一指标码（多码上游回 120 Invalid value）；缺观测=null
- `economy wb_wdi_indicators` — `source=2` 才是 WDI；`--search` 是本地扫描
- `economy wb_countries` — 296 条含聚合地区；收入档=买家筛选维
- `economy eurostat_table` — 多值须重复参数（`+`=400，逗号=静默零格）；表外 geo 零格不报错
- `economy ecb_fx_rates` — 值=1 EUR = X 单位该币；历史 eurofxref CSV 是 2010 僵尸快照
- `economy fred_series` — 一次一序列（多序列回 ZIP，撞二进制墙）；未知序列回 HTML 错误页
- `economy who_xmart_indicators` — `IND_URI_API` 尾段=实体集名
- `economy who_xmart_values` — 地理键=M49（ISO3 需经 REF_GEO_WIDE 翻译）；多实体集不自动取
- `economy un_comtrade_trade` — reporter/partner 须数字地区码（USA=842 非 840/841）
- `economy ilo_stat_indicator` — `format=json` 是查询参数；curl 栈空 200（客户端栈问题）
- `economy imf_sdmx_series` — country×indicator 双必填（单段键=全国墙）；CSV-only Accept 头（JSON 被上游无视降级 XML）；维度列=DATAFLOW 与 TIME_PERIOD 之间，逐流不同
- `economy wb_ids_indicators` — source=6 目录面（577 个 DT.* 外债指标）；值面走 wb_wdi_values **去 --source**（带 source=6 上游回落 source 2 回 175）
- `economy bis_sdmx_series` — 键≥2 段（一段=全地区 MB 墙）；错键=404+SDMX Error 100（非封锁）；维度序逐流不同故键透传
- `economy unsd_sdg_indicators` — 251 指标目录；--search 本地扫描全目录
- `economy unsd_sdg_series` — seriesCode-only 粒度（Indicator/Data 切法=320 万行巨兽，永不调）；geo 本地滤（上游 area 参数装饰品）；timePeriod 是唯一有效上游滤
- `economy comext_flows` — 专用 comext 根（plain 根 404）；至少一维过滤（零过滤=413）；flow 1 进/2 出；聚合体 EU27_2020 并存；多值=重复参数（同 eurostat 陷阱族）
- `economy oecd_sdmx_series` — flow 必目录形 `agency,DSD@DF[,version]`（裸 DF 码 404）；key 段数=DSD 维数（结构先行本地校验，短键 403 永不生成；空段=通配）；泛型 CSV 通道
- `economy bls_series` — POST JSON 体（年=四位字符串）；25 序列×10 年窗（>10 年本地拒——上游倒钳保留**最早**十年）；bogus id 非错误（series_without_data）；catalog=key 门控项不上送；双缺年=最近 ~3 个日历年

## §3 raw 批线（未启动）

参考维层不入 db 主档（2026-10-13 裁定）。若日后收批线（WDI 全量面板 / Eurostat 压缩包 /
ILO bulk），仍归参考维层通道，不进 company 主档。

## §4 与其他域的边

- `company`：公司所在国的收入档/经济体量=买家分档的输入（wb_countries 的 incomeLevel）。
- `healthcare`：WHO 卫生指标=地区基线（health 域的事件面是「发生了什么」，本域是「基线多少」）。
- `legal`：ECB 汇率=欧盟罚款/合规金额的换算基准。
- `procurement`：Comtrade 贸易镜像=供应链暴露与转口核查的分母侧。
- `esg`：排放/能源强度的国家分母（未来开面时接）。

## 变更日志

- 2026-11-02：立册（0.3.23，第八域）+ SDK 十面上线；registry.json v2 增 `economy`。
- 2026-11-02：补员第一轮调研落地——IMF SDMX 2.1 全库（册 87）+ 世行 IDS 外债（册 88）进源地图；
  调研册 `macro-labor-stats.md`（册 85）自根目录迁入 `economy/`（doc-only 裁定被立轴翻转）。
- 2026-11-02：补员第二轮调研落地——BIS 25 流（册 89）+ UNSD SDG/FAO/WTO/UNIDO 三负面（册 90）进源地图；
  0.3.24 候选面集成形：imf_sdmx_series / wb_ids_indicators / bis_sdmx_series / unsd_sdg_series。
- 2026-11-03：**0.3.24 补员五面上线**——imf_sdmx_series / bis_sdmx_series / unsd_sdg_indicators / unsd_sdg_series /
  wb_ids_indicators（112→117 面；+3 provider：imf_sdmx / bis / unsd_sdg，wb_ids 并入 wb）；
  验收语料 tmp/probe-economy-0324/；SDMX 通用 CSV 通道随 ecb 惯例复用（Accept 头锁 1.0.0 CSV）。
- 2026-11-03：**0.3.26 扩容双面上线**——comext_flows（翻 册 84 doc-only 旧判）/ oecd_sdmx_series（翻「需 key」误诊），
  119→121 面、economy 15→17；+2 provider（comext / oecd_sdmx）；验收语料 tmp/probe-economy-0326/；
  UN WPP 数据面 401 负面记档降 watch；随批补 per-face 离线测试（0.3.23/24 存量面欠账另批）。
- 2026-11-03：**0.3.29 BLS 单面上线**——bls_series（补齐 册 85 macro-labor-stats 的 BLS 半边，世行半边 0.3.23 已落；economy 17→18、SDK 124→125 面；+1 provider bls）；验收语料 tmp/probe-economy-0329/（四发+真机一发）。
