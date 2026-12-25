# economy 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`）。本册选型/机制/限流/缓存真源由 Python 实现承接。

> domain: economy · 立册 2026-11-02（0.3.23 立轴，第八包）· 姐妹册：`economy.md`（主档）/ `api.md`（对外契约总纲）
> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/economy/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。
> 选型真源：`docs/research/领域数据源调研/api-expansion-roadmap.md`（参考维层六族：WDI/Eurostat/IMF WEO/WHO xMart/ABS/OECD）+ 探针 `sdk/tmp/probe-economy/`（2026-11-02）

## 1. 定位与边界

- economy 域 thirdparty 面=**国家级分母层**（宏观指标、官方统计、参考汇率、贸易镜像）——其他各域归一化的对象：公司面回答「这是谁」，economy 面回答「这个经济体里有多大、值多少、货怎么换」。
- **主体是「国家」不是「企业」**：本域不发任何企业事实、不占 rec_type、不进 company 主档——它是参考维层（reference layer），不是第六个业务域。
- 与 harvest/raw 层的关系（2026-10-13 裁定）：raw/harvest 层仍按「参考维层」归口（不进 db 主档），本册只管 **SDK 实时面**——两者互不替代：raw 收的是可入库的历史面板，SDK 面给的是当下单查。
- keyless-only 裁定（2026-10-19）同守：七家 provider 全部免注册免 key；机制全继承（callProvider/四元不可省/enrich_source/平铺两段式命令）。
- **0.3.0 立轴生而平铺**：无动词层、无糖衣、无冻结别名——`<域> <源>_<数据集>` 两段式 + 上游参数原名镜像。

## 2. 接入模式

十面全 B(b) 实时单查（wrap-first）；批线 bulk 件（WDI 全量 CSV、Eurostat 压缩包、ILO bulk 下载）不占本册卡位——批线走 harvest 既有通道。

## 3. 选型判据（五问）

同 company 册 §3；本域特别问：**分母口径是否可核**（一国一值还是一行一格？单位与频率是否自带？）——决定能否直接当筛选阈值/换算因子用。

## 4. 候选卡片（0.3.23 立轴十卡 + 0.3.24 补员五卡 + 0.3.26 扩容双卡 + 0.3.29 BLS 单卡）

### 4.1 世界银行 WDI——P0：全球发展指标基座（三面）
- `api.worldbank.org/v2`（keyless；`format=json` 默认）。
- 独家面：**跨国可比的发展指标基座**——GDP/人口/通胀/失业/贫困线等，指标码是 WDI 唯一命名（`NY.GDP.MKTP.CD`）；行=国家×年×指标值，与欧盟/美国两家的口径差异由「同一指标码」仲裁。
- 已核坑（2026-11-02 真机）：**一次只能一个指标码**——多码以 `;` 拼接上游回 `120 Invalid value`（不是 HTTP 错误码，是体里的 `message`）；**缺观测=null 不填零**；`source=2` 才是 WDI（不带 source 则全世行 29,544 条指标目录倾倒）；国家点查的多码拼接（`CHN;JPN`）是上游支持的形态。

### 4.2 Eurostat——P0：欧盟官方统计（单面）
- `ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{table}`（keyless；JSON-stat 2.0）。
- 独家面：欧盟 27 国官方统计——GDP/人口/就业/价格指数，`nama_10_a64` 这类表码是欧洲统计的结构骨架；表维度自描述（`id`/`size`/`dimension`），本层把 JSON-stat 网格解成行面（行序=最后维最快）。
- 已核坑（2026-11-02 真机）：**多值过滤必须用重复参数**（`geo=DE&geo=FR`）——`+` 拼接回 400，逗号拼接**静默回零格**（近失面，务必不用）；**表外 geo 回零格且不报错**（合法空≠错误，别把零格读成「该国无数据」）；面侧设 50 万格本地上限（`--geo` 不给时整表倾倒）。

### 4.3 ECB 欧元参考汇率——P0：单一基准币换算（单面）
- `data-api.ecb.europa.eu/service/data/EXR/D.{CCY}.EUR.SP00.A?format=csvdata`（keyless SDMX-ML）。
- 独家面：**欧元的官方日度参考汇率**（每工作日 16:00 CET 公布）——换算任何以 EUR 计价的合同/罚款/补助的基准；行=日期×币种×汇率×变动率。
- 已核坑（2026-11-02 真机）：**历史 CSV（`eurofxref-hist.csv`）是 2010-02-14 截止的僵尸快照**——网上大量教程指向它，本面走活的 SDMX 端点；**值的语义是「1 EUR = X 单位该币」**（不是反向）；响应体是 CSV 不是 JSON（`accept: text` 通道，SDW XML 同端亦可但本面取 CSV）；**SDMX 端点先按 Accept 头协商、再看 `format` 参数**——带 `Accept: application/json` 时 `format=csvdata` 被忽略，回 200 的 SDMX-JSON 信封（6,119 B，`header`/`dataSets`），看着健康却不是 csvdata 契约——本面显式发 `Accept: text/csv`（照 ca_sema 的 XML-accept 写法）。

### 4.4 FRED——P0：美系时间序列（单面）
- `fred.stlouisfed.org/graph/fredgraph.csv?id=`（keyless CSV）。
- 独家面：**美联储经济数据的官方 CSV 出口**——GDP/通胀/失业率/国债收益率（`DGS10`）等美系时间序列，与 Eurostat/世行并列构成三极分母。
- 已核坑（2026-11-02 真机）：**多序列 id 回 ZIP 包**（application/zip）——二进制墙（0.3.22 定案）不可入 JSON 通道，本面本地拦死「一次一序列」；**不存在的序列 id 回 HTML 错误页**（200 + HTML），本层按魔数（表头须含 `observation_date`）判为 not-found；`.` 与空值 → null 不填零。

### 4.5 WHO xMart——P0：健康统计分母（两面）
- `xmart-api-public.who.int/DATA_`（keyless OData v4；`IND_DIRECTORY_WIDE` / `REF_GEO_WIDE` / 各指标实体集）。
- 独家面：**WHO 官方健康指标库**（1,561 条指标目录）——死亡率/覆盖率/人力等卫生分母，是 health 域「地区基线」的权威侧。
- 已核坑（2026-11-02 真机）：**地理键是 M49 码不是 ISO3**（`GEO_CODE_M49`，字符串且带引号）——REF_GEO_WIDE 是**多语表**，须再叠 `TERM_LANG eq 'en'`；**同一指标名可能对应多个实体集**（`IND_URI_API` 尾段不同）——本层**不自动取首位**，候选多于一个即 `usage_error` 并列出候选；**`--search` 是本地扫描不是上游过滤**——只扫当前页（`--search tuberculosis --top 20` 实测 0 行：前 20 条目录里没有该词条），**按词找指标要走 `--filter`**（`startswith(IND_NAME,'TB_')` 实测 40 条、`contains(IND_NAME,'tuberculosis')` 12 条）。

### 4.6 UN Comtrade——P1：双边贸易镜像（单面）
- `comtradeapi.un.org/public/v1/preview/{type}/{freq}/{cl}` + `/files/v1/app/reference/partnerAreas.json`（keyless；公共 preview 面）。
- 独家面：**报告国 × 伙伴国 × 商品 × 流向**的国际贸易镜像——供应链暴露/制裁转口核查的分母侧。
- 已核坑（2026-11-02 真机）：**reporter/partner 必须传数字地区码**（传 ISO3 回 400）——本层经地区参照表翻译；**参照表有历史行与同名重复行**（USA 同时有 840/841/842）——朴素字典映射会取错（取到 841），本层规则=丢弃括号注记的历史行 + 取最短现行名（USA=842、DEU=276、FRA=251、IND=699、PAK=586、VNM=704、NOR=579）；**preview 面单次上限 500 条**。

### 4.7 ILOSTAT——P1：劳动力市场分母（单面）
- `rplumber.ilo.org/data/indicator/`（keyless；`format=json` 是**查询参数**，不是路径后缀）。
- 独家面：就业/工资/工时等劳动力统计指标（`EMP_TEMP_SEX_ECO_NB_A` 族），跨国可比的劳动分母。
- 已核坑（2026-11-02 真机）：**本机 curl 栈回空 200 / TLS 失败，urllib 通道恒 612 行**——是客户端栈问题不是上游问题（ABS node 同族先例），本面保留默认 urllib 通道并记档；`ref_area` 必填——全球口径的体量差几个数量级；**年上界的参数名是 `timeto` 不是 `timeuntil`**——`timeuntil` 被接受但**静默忽略**（实测 `timefrom=2020&timeuntil=2022` 回 612 行 2020–2025＝等于没给上界；`timefrom=2020&timeto=2022` 回 306 行 2020–2022），是「2xx 看着健康、过滤被丢」的静默钳族。

### 4.8 IMF SDMX 2.1——P0：全球宏观正门（单面，0.3.24）
- `api.imf.org/external/sdmx/2.1/data/{flow}/{key}`（keyless；SDMX 2.1 泛型 CSV 通道——Accept 头 `application/vnd.sdmx.data+csv;version=1.0.0`，无 JSON 通道）。
- 独家面：**IMF 正门的宏观序列**——WEO（1980–2031 全精度展望）、GDD（全球债务）、CPI（物价），229 数据流（101 常设+月度 vintage）；`USA.NGDP_RPCH` 一发=美国实际 GDP 增速全史+62 列 WEO 元数据（DOI/全文描述/最近实际值年）。
- 已核坑（2026-11-02 册 87 真机）：**国家-only key 是 MB 级墙**——`/data/WEO/USA` 单发 111,674B 还算小，但 COUNTRY 维单发（多国）直接进 MB 级——本面 **country+indicator 双必填**（单段 key 永不生成）；**键形 `COUNTRY.INDICATOR[.FREQUENCY]` 只适合 WEO/GDD/CPI 族**——UNFCCC 的维序在 INDICATOR 前插 INDUSTRY/GAS_TYPE，错序键上游 404；**DSD codelist 半空/全空**——维值字典不可靠，CSV 列名就是维表（随流而变，本层按「DATAFLOW 与 TIME_PERIOD 之间的列」动态取维）；SCALE 只是显示提示（OBS_VALUE 已是真值）；DataMapper（akamai 头门+参数装饰品+一位小数）=背景板不作源。

### 4.9 BIS——P0：国际清算银行金融统计（单面，0.3.24）
- `stats.bis.org/api/v1/data/{flow}/{key}/all`（keyless；SDMX 2.1 泛型 CSV 通道同 IMF）。
- 独家面：**央行与金融稳定统计**——WS_CBPOL 政策利率（1954-07 起 70 年）、WS_DSR 分部门偿债率（Q.US.N=美国非金融企业 37.8%）、WS_XRU 美元汇率（M.CN.CNY.E=USD/CNY 6.7045），25 流全谱。
- 已核坑（2026-11-02 册 89 真机）：**单段 key=全地区巨墙**（`M` 单发=所有国家全史）——本面 **key≥2 段本地硬拒**；**错 key 是 404+SDMX `<message:Error>`（code 100）**——not-found 语义，不是封锁（勿误判 egress）；**DSD id≠flow id 前缀**（WS_XRU→`BIS_XR`，须从 dataflow Structure Ref 读）+ **DSD `references=children` 的 codelist 为空引用**（维值要单发 `codelist/BIS/CL_XXX/latest`）——本面不依赖 DSD，CSV 列自带维。

### 4.10 UNSD SDG——P1：可持续发展目标库（两面，0.3.24）
- `unstats.un.org/SDGAPI/v1/sdg/`（keyless；Indicator/List + Series/Data 两活端点，GET-only——POST Series/Data 404）。
- 独家面：**17 目标 × 251 指标 × 713 序列**的官方 SDG 库——贫困率（SI_POV_DAY1）、ODA 援助（DC_ODA_POVLG）等 esg 叙事双挂的国别分母。
- 已核坑（2026-11-02 册 90 真机）：**GET Series/Data 的 `area` 参数是装饰品**——带与不带字节全同（areaCodes/geoAreaCode 变体同判）——geo 过滤必须本地做（本层对 geoAreaCode/geoAreaName 本地滤）；**`timePeriod` 是唯一有效的上游过滤**（2020→138 行 vs 无过滤 3,499 行）；**Indicator/Data 单指标=3,198,008 行巨兽**——面层禁用，只走 seriesCode 粒度；Indicator/List 一次整发 251 行（无上游翻页）——分页/搜索全本地。

### 4.11 世行 IDS——P1：国际债务统计目录（单面，0.3.24）
- `api.worldbank.org/v2/indicator?source=6`（keyless；复用 wb provider 的 `wdi_indicators` op）。
- 独家面：**外债统计目录**——577 个 DT.* 指标七族谱（DOD 存量 88/INT 利息 75/AMT 拨付 68/NFL 净流 75/TDS 偿还 69/DIS 69/NTR 67+BoP 镜像），主权债务敞口的官方口径。
- 已核坑（2026-11-02 册 88 真机）：**值面带 `source=6` 必炸 `175 indicator was not found`**——目录用 source=6、**取值去 source**（API 静默回落 sourceid 2，DT.* 值经既有 `wb_wdi_values` 直取）；per_page=600 一页装下整本 577 条（本面缺省即 600）。

### 4.12 Eurostat Comext——P0：欧盟视角年度 HS 贸易镜像（单面，0.3.26）
- `ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/ds-059341`（keyless；JSON-stat 2.0——与 eurostat 同网格契约，解码器同源导入不复制）。
- 独家面：**欧盟口径的年度 HS2-4-6 双边贸易镜像**（2002 起）——「德国 2024 年自中国进口多少 HS85」的分母层（实测 29,698,131,086 EUR；EU27_2020 聚合体同格 161,062,221,373 EUR）；月度 CN8 细目（DS-045409，37,069 商品码）与全史走 raw 侧 7z 整档，本面是点查。
- 已核坑（2026-11-03 真机，tmp/probe-economy-0326/）：**专用 comext 根**——plain dissemination 根对 ds-/DS- 数据集 404 "not available for dissemination"，URL 必须插 `comext/` 段；**零过滤=HTTP 413 "Full extraction forbidden"**（整镜 313 亿格、单查 5M 格上限）——本面至少一维过滤本地硬拒；多值=重复参数（同 eurostat 的 "+"/逗号陷阱族：`+` 是 400、逗号形静默零格）；flow=1 进口/2 出口；reporter 聚合体（EU/EU27_2020/EA/EA21）与国家码并存。

### 4.13 OECD SDMX——P0：OECD 官方统计正门（单面，0.3.26）
- `sdmx.oecd.org/public/rest`（keyless——2026-11-02「需 key」诊断**翻案**，实为请求形态错误；SDMX 3.0 风格 REST）。
- 独家面：**OECD 全谱数据流**——EO 119 经济展望（季度预测，MEASURE FBGSQ in PT_B1GQ）、NAAG 国民账户（B1GQ_R_POP 人均 GDP PPP，DEU 2025=61,900.5 USD_PPP_PS）等；`OECD.ECO.MAD,DSD_EO@DF_EO,1.5`+`DEU..`+2024-2027 一发=238,358B CSV。
- 已核坑（2026-11-03 真机）：**flow 引用必须是目录形 `agency,DSD@DF[,version]`**——裸 DF 码 404 "Could not find Dataflow and/or DSD related with this data request"；**key 段数必须=DSD 维数**（短键 403 "Not enough key values in query, expecting 12 got 6"，空段=通配）——本面先走结构（`/datastructure/{agency}/{DSD}/{version}?references=none`，SDMX-JSON，7 天缓存）取维序本地校验，短键墙永不生成；数据走泛型 CSV 通道（DATAFLOW 与 TIME_PERIOD 之间=维列，属性列随行）。
### 4.14 BLS——P0：美国官方劳动统计序列（单面，0.3.29）
- `api.bls.gov/publicAPI/v2/timeseries/data/`（keyless；POST JSON 体 {seriesid:[], startyear, endyear}，年=四位字符串；v1 GET 面旧勿用——调研册口径）。
- 独家面：**美国官方劳动/物价统计序列**——CPI-U（CUUR0000SA0 2026-09=336.940）、失业率（LNS14000000 4.2%）、非农就业（CES0000000001 159,044 千人）等全谱锚序列；与 fred_series 同型（单源序列观测面），宏基线互补（FRED 重聚合/重发布，BLS 重官方原始口径）。
- 已核坑（2026-11-03 真机四发，tmp/probe-economy-0329/ + 签名文档双证）：**keyless 三帽**=25 序列×10 年窗×500 次/天（无秒级配额）；**倒钳陷阱**——>10 年窗不报错，endyear 被静默钳到 startyear+9 且**保留最早十年**（2010..2026 实测回答 2010..2019，message 仅一行 "Year range has been reduced..."）——本面请求前 usage_error 硬拒并引证据（本地墙族第九处）；**bogus id 非错误**（200/REQUEST_SUCCEEDED+message 行+data 空→series_without_data；全部 invalid 才 not-found）；**catalog/calculations/annualaverage/aspects=key 门控项**（keyless 传 catalog 回 "The catalog has been disabled for this request."）——永不上送；value 字符串→float（"."=null）；`latest` 标记+footnotes（P=preliminary）随行；上游最新在前→SDK 升序排。

## 5. 划转 / 排除 / 暂缓记录（防翻案索引）

- **Comext（2026-11-03 真机；0.3.26 开面）**：**翻 册 84「doc-only 无 API 面」旧判**——该判立于 economy 域立轴之前；专用 API 根 `ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0` 免 key 活体（ds-059341 年度镜像，答案 stamped 2026-10-16）；**0.3.26 已开 `comext_flows`**（至少一维过滤硬拒 413 巨墙；flow 1 进/2 出）。
- **OECD SDMX 翻案（2026-11-03 真机；0.3.26 开面）**：~~OECD 需 key~~——`sdmx.oecd.org/public/rest` 全程免 key，旧诊断是把「裸 DF 码 404 + 短键 403」的请求形态错误误读为门控；**0.3.26 已开 `oecd_sdmx_series`**（flow 目录形+key 段数=DSD 维数，结构先行本地校验）。
- **UN WPP 负面（2026-11-03 探针）**：population.un.org/dataportalapi 目录面免 key（locations 3 页 envelope/indicators 86 条）但 `/data/indicators/{i}/locations/{l}/start/{s}/end/{e}` 一律 **401 零字节**（三种路径形+浏览器头同判；SPA bundle 无 auth 线索）——**keyless-only 裁定下降 watch 勿重探**；人口分母由既有 `wb_wdi_values`（SP.POP.TOTL）承担。
- **IMF node（2026-11-02 册 87 调研；0.3.24 开面）**：正门翻案——不走 OData，走 **SDMX 2.1 `api.imf.org/external/sdmx/2.1/`**（免 key、无头门、229 数据流/101 常设）；CSV-only（Accept 头），无 JSON 通道（text 通道同 ECB 模式）；DataMapper=背景板（Akamai 头门+参数装饰品+一位小数）；旧主机 dataservices.imf.org 本出口死。**0.3.24 已开 `imf_sdmx_series`**（flow+country+indicator[+start/end]，指标维必填——国家-only key=MB 级墙）。
- **世行 IDS（2026-11-02 册 88 调研；0.3.24 开面）**：577 指标七族谱；**值面带 `source=6` 必炸 175**——目录用 source=6、取值去 source（API 回落 sourceid 2）；**0.3.24 已开 `wb_ids_indicators`**（目录面，wb provider 并入）+值并入既有 `wb_wdi_values`。
- **BIS（2026-11-02 册 89 调研；0.3.24 开面）**：`stats.bis.org/api/v1/` SDMX 2.1 免 key 25 流；**DSD id≠flow id 前缀**（WS_XRU→DSD `BIS_XR`，须从 dataflow Structure Ref 读）；DSD `references=children` 的 codelist 为空引用（维值单发 `codelist/BIS/CL_XXX/latest`）；**0.3.24 已开 `bis_sdmx_series`**（key≥2 段硬拒单段巨墙；CBPOL/DSR/XRU 首选三流）。
- **UNSD SDG（2026-11-02 册 90 调研；0.3.24 开面）**：四端点免 key；**GET Series/Data 的 `area` 参数装饰品**（字节全同实证）——geoArea 过滤在本地面层做；`Indicator/Data` 单指标 3.2M 行巨兽（面层禁用，只走 seriesCode 粒度）；**0.3.24 已开 `unsd_sdg_indicators`+`unsd_sdg_series`**（esg 叙事双挂）。
- **FAO / WTO / UNIDO 三负面（2026-11-02 册 90）**：FAO 旧 API 521 退役+bulks/opendata 主机双栈重置（CDP 二期重启触发）；WTO api 网关活但路径未出土+sdmx 主机重置；UNIDO CF 挑战壳+Spring 后端（bundle 逆向重启触发）——**均不开面，勿盲目重探**。
- **ABS node**：走 CSV 文件面非 API（memory 配方）——不开面。（原 OECD 条目「需 key」已于 2026-11-03 翻案，见上。）
- **Eurostat 与世行的重叠表**（人口/GDP）：两套口径并存是事实（Eurostat=欧盟国别官方、WDI=世行可比口径），面层不做合并，交由调用方按口径选——合并=口径污染。
- **IMF/世行「参考维层不建库」裁定（2026-10-13）**：本域进 raw 层仍按参考维层归口，不进 db 主档；本册只立实时面。

## 6. 限流与封装机制

- wb：1 rps / burst 2（未公布配额，保守档）；TTL 24h（指标值）/ 7 天（指标目录、国家参照表、IDS 目录）。
- eurostat：1 rps / burst 2（未公布配额，保守档）；TTL 12h（Eurostat 按季度滚动刷新）。
- ecb：0.5 rps / burst 2（SDMX 公共服务，保守档）；TTL 12h（每工作日一更）。
- fred：1 rps / burst 2（CSV 出口未公布配额，保守档）；TTL 12h。
- who_xmart：0.5 rps / burst 2（未公布配额）；TTL 24h（WHO 日更）。
- un_comtrade：0.5 rps / burst 2（preview 面为公共服务，保守档）；TTL 12h（贸易数据按月更）/ 7 天（地区参照表）。
- ilo_stat：0.5 rps / burst 2（rplumber 公共服务，保守档）；TTL 24h。
- imf_sdmx：0.5 rps / burst 2（SDMX 公共服务，保守档）；TTL 24h（WEO 族按 vintage 滚动）。
- bis：0.5 rps / burst 2（SDMX 公共服务，保守档）；TTL 24h（WS_* 族月/季混更）。
- unsd_sdg：0.5 rps / burst 2（未公布配额，保守档）；TTL 7 天（251 指标目录）/ 24h（序列观测）。
- comext：0.5 rps / burst 2（聚合后端比 plain Eurostat 重，保守档）；TTL 24h（年度镜像月度级刷新，探针答案 stamped 2026-10-16）。
- oecd_sdmx：0.5 rps / burst 2（SDMX 公共服务，保守档）；TTL 7 天（DSD 结构近静态）/ 24h（数据——EO 族季更、NAAG 年更）。
- bls：0.5 rps / burst 2（无公布秒级配额；keyless 档 500 次/天帽）；TTL 12h（月/季刷新、缺省窗随月移）。
- esco：0.3.124 E58 随 training 立本地域迁出本域（行与节见 [training-thirdparty-api-design.md](training-thirdparty-api-design.md)）。
- 六件套继承（429 退避/熔断/UA/缓存/TTL/错误归一）；**本地墙九处**：Eurostat 50 万格/面、FRED 单序列、WHO 实体集候选不自动取、IMF country+indicator 双必填（单段 key 巨墙）、BIS key≥2 段（单段=全地区巨墙）、UNSD 只走 seriesCode 粒度（Indicator/Data 3.2M 行巨兽禁入）、Comext 至少一维过滤（零过滤=413 313 亿格巨墙）、OECD key 段数=DSD 维数（结构先行本地校验，短键 403 永不生成）、BLS >10 年窗（上游倒钳保留最早十年，2010..2026→2010..2019 实钉）——均以 `usage_error` 硬拒并附证据，不静默截顶。
- **二进制墙沿用 0.3.22 定案**：transport 为 JSON-only（lossy utf-8 解码 + json.dumps 缓存不可逆毁二进制）——FRED 多序列 ZIP 即撞此墙，故本地拦死而非放任；IMF/BIS 的 SDMX 泛型 CSV 是文本（utf-8 可解），走 `accept: text` 通道不受此墙。

## 7. 扁平面板（0.3.23 立轴十面生而平铺 + 0.3.24 补员五面 + 0.3.26 扩容双面 + 0.3.29 BLS 单面 + 0.3.91 GDELT + 0.3.95 ESCO + 0.3.98 E35 四门，共二十四面）

| 面 | 命令 | 上游 | 键 |
|---|---|---|---|
| `abs_sdmx` | `agentdata economy abs_sdmx --search "population projection" --limit 5` | ABS SDMX 2.1 structure（allstubs 目录） | dataflow id × 名（本地扫描） |
| `bis_sdmx_series` | `agentdata economy bis_sdmx_series --flow WS_CBPOL --key M.US --start 2026-01-01` | BIS SDMX 泛型 CSV | 流 × 序列键（≥2 段）× 期 |
| `bls_series` | `agentdata economy bls_series --series CUUR0000SA0,LNS14000000,CES0000000001` | BLS v2 POST JSON 体 | 序列（≤25）× 年窗（≤10）× 期 |
| `cbs_odata` | `agentdata economy cbs_odata --table 85948NED --rows 3` | CBS StatLine OData v4 | 表 ×（info 卡｜$top 头切片行） |
| `comext_flows` | `agentdata economy comext_flows --reporter DE --partner CN --product 85 --time 2024` | Comext 专用 dissemination 根 | 报告国 × 伙伴 × HS 码 × 流向 × 年 |
| `ecb_fx_rates` | `agentdata economy ecb_fx_rates --currency USD --start 2026-10-01` | ECB SDMX csvdata | 日期 × 币种（1 EUR = X） |
| `eurostat_table` | `agentdata economy eurostat_table --table nama_10_a64 --geo DE --dim unit=CP_MEUR --dim nace_r2=TOTAL` | Eurostat JSON-stat | 表 × 维度格 |
| `fred_series` | `agentdata economy fred_series --series GDP` | FRED fredgraph.csv | 序列 × 日期 |
| `ilo_stat_indicator` | `agentdata economy ilo_stat_indicator --indicator EMP_TEMP_SEX_ECO_NB_A --ref-area USA` | ILOSTAT rplumber | 指标 × 国家 × 年 |
| `imf_sdmx_series` | `agentdata economy imf_sdmx_series --flow WEO --country USA --indicator NGDP_RPCH` | IMF SDMX 2.1 泛型 CSV | 流 × 国家 × 指标 × 期 |
| `oecd_sdmx_series` | `agentdata economy oecd_sdmx_series --flow OECD.ECO.MAD,DSD_EO@DF_EO,1.5 --key DEU.. --start 2024 --end 2027` | OECD SDMX 泛型 CSV | 流（目录形）× 维数键 × 期 |
| `ons_datasets` | `agentdata economy ons_datasets --search "labour market" --limit 1000` | ONS /v1/datasets 目录 | id 点查 ×（本地词扫描｜整册一页） |
| `un_comtrade_trade` | `agentdata economy un_comtrade_trade --reporter USA --period 2023` | Comtrade preview | 报告国 × 伙伴 × 商品 × 流向 |
| `unsd_sdg_indicators` | `agentdata economy unsd_sdg_indicators --search poverty` | UNSD SDGAPI Indicator/List | 指标 ×（嵌套）series 码 |
| `unsd_sdg_series` | `agentdata economy unsd_sdg_series --series DC_ODA_POVLG --geo China --time 2020` | UNSD SDGAPI Series/Data | series × 地理 × 年 |
| `statcan_tables` | `agentdata economy statcan_tables --table 14100287 --rows 5` | StatCan /n1/tbl/csv/{id}-eng.zip | 产品 id × 束档（meta + 数据头切片） |
| `wb_countries` | `agentdata economy wb_countries` | WB `/v2/country` | ISO3（收入档=买家筛选维） |
| `wb_ids_indicators` | `agentdata economy wb_ids_indicators --search "external debt"` | WB `/v2/indicator?source=6` | DT.* 指标码（七族谱） |
| `wb_wdi_indicators` | `agentdata economy wb_wdi_indicators --search GDP` | WB `/v2/indicator` | 指标码 |
| `wb_wdi_values` | `agentdata economy wb_wdi_values --country CHN --indicator NY.GDP.MKTP.CD` | WB `/v2/country/{c}/indicator/{i}` | 国家 × 年 × 指标码 |
| `who_xmart_indicators` | `agentdata economy who_xmart_indicators --filter "startswith(IND_NAME,'TB_')"` | WHO IND_DIRECTORY_WIDE | 指标码（带 IND_URI_API） |
| `who_xmart_values` | `agentdata economy who_xmart_values --indicator TB_ppm_enrol_tx_prct --geo PAK` | WHO DATA_/{实体集} | 指标 × M49 地理 × 年 |

## 8. 扁平面板真机用例（0.3.23 十面=2026-11-02 准入探针；0.3.24 五面=2026-11-03 准入探针；0.3.26 双面=2026-11-03 准入探针；0.3.29 单面=2026-11-03 准入探针，逐面一发；0.3.98 E35 四门=2026-12-08 准入探针）

#### `wb_wdi_values` — 世行 WDI 指标值（0.3.23 生而平铺）
- 命令：`agentdata economy wb_wdi_values --country CHN --indicator NY.GDP.MKTP.CD --date 2020:2023`
- 参数：`--country`（ISO3，多国以 `;` 拼接）、`--indicator`（**一个** WDI 码）、`--date`（`YYYY` 或 `YYYY:YYYY`）、`--per-page`（默认 100）。
- 返回：`result={total, count, rows:[{country_iso3, country_name, indicator_code, indicator_name, year, value, unit, obs_status, last_updated}]}`；缺观测 `value=null`。
- 坑：**多指标码一次调用上游回 `120 Invalid value`**（体里 `message`，非 HTTP 错误码）——本面一次一码；`source` 参数不在本面（目录面才用）。

#### `wb_wdi_indicators` — 世行指标目录（0.3.23 生而平铺）
- 命令：`agentdata economy wb_wdi_indicators --source 2 --search GDP`
- 参数：`--source`（世行源 id，2=WDI，缺省 2）、`--page`、`--per-page`、`--search`（**本地**关键词扫描，不是上游过滤）。
- 返回：`result={total, count, rows:[{indicator_code, name, unit, source_id, source_name, topics}]}`。
- 坑：**不带 `source` 则目录是全世行 29,544 条**——本面缺省钉 2；`--search` 只扫当前页（不跨页）——页外候选需翻页。

#### `wb_countries` — 世行国家参照表（0.3.23 生而平铺）
- 命令：`agentdata economy wb_countries --per-page 300`
- 参数：`--page`、`--per-page`（默认 100）。
- 返回：`result={total, count, rows:[{iso3, iso2, name, region_id, region_name, income_level, lending_type, capital, longitude, latitude}]}`——**收入档是买家筛选维**（`incomeLevel` 族）；296 条含聚合地区（世界/区域），非纯主权国。
- 坑：聚合地区与主权国同表——按 ISO3 过滤时勿把 `WLD`/`EMU` 当国家。

#### `eurostat_table` — 欧盟官方统计表（0.3.23 生而平铺）
- 命令：`agentdata economy eurostat_table --table nama_10_a64 --geo DE --time 2023 --dim unit=CP_MEUR --dim nace_r2=TOTAL`
- 参数：`--table`（表码，必填）、`--geo`（可重复）、`--time`（可重复）、`--dim`（`k=v` 形式可重复，如 `--dim unit=CP_MEUR`）、`--since`/`--until`（上游 `sinceTimePeriod`/`untilTimePeriod`）、`--lang`（默认 EN）。
- 返回：`result={total, count, rows:[{<维度码>: <码>, value, status}], dimensions:{<维度>: {label, codes, labels}}}`——JSON-stat 网格解成行面（行序=最后维最快）。
- 坑：**多值必须重复参数**——`+` 拼接 400、逗号拼接**静默零格**；表外 geo 回零格且不报错；无过滤时整表倾倒——本面设 50 万格本地上限。
- 坑：**`--dim` 不给就是整张网格**——`nama_10_a64` 配 `--geo DE --time 2023` 实测 17,664 格（8,341 格有值、1.87 MB），钉住 `unit`/`nace_r2` 后同一格只剩 8 行（`na_item` 轴）。

#### `ecb_fx_rates` — 欧元参考汇率（0.3.23 生而平铺）
- 命令：`agentdata economy ecb_fx_rates --currency USD --start 2026-10-01 --end 2026-10-31`
- 参数：`--currency`（ISO 4217 三字母，必填）、`--start`/`--end`（上游 `startPeriod`/`endPeriod`，**至少给一端**）。
- 返回：`result={count, rows:[{currency, base_currency, rate_type, variation, date, rate, status, title}]}`——**值语义=1 EUR = X 单位该币**。
- 坑：**历史 CSV（eurofxref-hist.csv）是 2010 年僵尸快照**——本面走活 SDMX 端点；响应体是 CSV（`accept: text` 通道）非 JSON。
- 坑：**SDMX 端点先看 Accept 头**——默认的 `Accept: application/json` 会让 `format=csvdata` 失效、回 200 的 SDMX-JSON 信封（本面显式发 `Accept: text/csv`）；行序=**日期升序**，`reason` 里的「latest」取最后一行。

#### `fred_series` — 美联储时间序列（0.3.23 生而平铺）
- 命令：`agentdata economy fred_series --series GDP --start 2024-01-01 --end 2026-11-01`
- 参数：`--series`（**一个**序列 id，必填）、`--start`/`--end`（上游 `cosd`/`coed`）。
- 返回：`result={count, rows:[{date, series, value}]}`（长表）；`.`/空 → `value=null`。
- 坑：**多序列 id 回 ZIP**（二进制墙）——本面本地拒；**未知序列 id 回 HTML 错误页**（200）——本层按表头魔数判 not-found。

#### `who_xmart_indicators` — WHO 指标目录（0.3.23 生而平铺）
- 命令：`agentdata economy who_xmart_indicators --filter "startswith(IND_NAME,'TB_')" --top 20`
- 参数：`--filter`（上游 OData `$filter` 原样）、`--top`（1-5000）、`--skip`、`--search`（**本地**关键词扫描）。
- 返回：`result={total, count, rows:[{IND_NAME, IND_NAME_FULL, IND_UNIT, IND_URI_API, IND_URI_WEB, ...}]}`——**`IND_URI_API` 尾段=该指标的实体集名**（取值面靠它）。
- 坑：目录 1,561 条；`$filter` 形写错上游回 400——本层把 400 映射为 `usage_error` 而非上游故障。
- 坑：**`--search` 只扫当前页**——`--search tuberculosis --top 20` 实测 0 行（前 20 条目录无该词）；按词找指标用 `--filter`（`startswith(IND_NAME,'TB_')` → 40 条命中，本页 20 条）。

#### `who_xmart_values` — WHO 指标观测值（0.3.23 生而平铺）
- 命令：`agentdata economy who_xmart_values --indicator TB_ppm_enrol_tx_prct --geo PAK --year 2023`
- 参数：`--indicator`（指标码，必填）、`--geo`（ISO3 或裸 M49 码）、`--year`（DIM_TIME 字符串值）、`--entity-set`（多候选时必填）、`--top`、`--skip`。
- 返回：`result={count, rows:[{IND_CODE, DIM_TIME, DIM_GEO_CODE_M49, DIM_MEMBER_1_CODE, VALUE_NUMERIC, ...}]}`。
- 坑：**地理键是 M49 字符串**（本层经 REF_GEO_WIDE 翻译 ISO3→M49，REF_GEO_WIDE 是多语表须叠 `TERM_LANG eq 'en'`）；**同指标名多实体集不自动取首位**——候选多于一个即 `usage_error` 并列候选。

#### `un_comtrade_trade` — 联合国贸易镜像（0.3.23 生而平铺）
- 命令：`agentdata economy un_comtrade_trade --reporter USA --period 2023 --partner DEU --cmd TOTAL --flow X`
- 参数：`--reporter`（ISO3 或数字地区码，必填）、`--period`（`2023`/`202301`，必填）、`--partner`（0/W00=世界）、`--cmd`（商品码，逗号列表，TOTAL=全部商品）、`--flow`（X/M/`X,M`）、`--type-code`（C）、`--freq-code`（A）、`--cl-code`（HS）、`--max-records`（1-500）、`--partner2`/`--customs`/`--mot`。
- 返回：`result={count, rows:[{period, reporter_iso3, reporter_code, partner_iso3, partner_code, cmd_code, flow_name, primary_value, net_weight, cifvalue, fobvalue}]}`。
- 坑：**reporter 传 ISO3 直接回 400**——本层经地区参照表翻译；参照表含历史行/同名重复行（USA=842，不是 840/841）——翻译规则=丢弃括号注记历史行 + 取最短现行名；preview 面单次上限 500 条。

#### `ilo_stat_indicator` — ILOSTAT 劳动力指标（0.3.23 生而平铺）
- 命令：`agentdata economy ilo_stat_indicator --indicator EMP_TEMP_SEX_ECO_NB_A --ref-area USA --time-from 2020 --time-until 2024`
- 参数：`--indicator`（ILOSTAT 码，必填）、`--ref-area`（ISO3 国家，**必填**）、`--time-from`/`--time-until`（上游 `timefrom`/**`timeto`**）、`--sex`、`--classif`（上游 `classif1`）、`--source`。
- 返回：`result={count, rows:[{ref_area, indicator, source, sex, classif1, time, obs_value, obs_status, note_indicator, note_source}]}`。
- 坑：**`format=json` 是查询参数不是路径后缀**（写成 `/data/indicator/xxx.json` 回 400/404）；**本机 curl 栈回空 200 / TLS 失败，urllib 通道恒 612 行**——客户端栈问题非上游问题，默认 urllib 通道保留并记档。
- 坑：**年上界参数名是 `timeto`**——`timeuntil` 被接受但静默忽略（上界被丢、答案跑到最新年）；本面把 `--time-until` 映射到 `timeto`，实测 `--time-from 2020 --time-until 2024` 回 510 行 2020–2024（`timeto` 之前的 612 行含 2025）。行序=**年份降序**（最新在前），`reason` 的「latest」取首行。

#### `bis_sdmx_series` — 国际清算银行统计序列（0.3.24 补员）
- 命令：`agentdata economy bis_sdmx_series --flow WS_CBPOL --key M.US --start 2026-01-01`
- 参数：`--flow`（BIS 数据流 id：`WS_CBPOL`/`WS_DSR`/`WS_XRU`）、`--key`（SDMX 序列键，**≥2 段**点分，段序按流定义）、`--start`/`--end`（上游 `startPeriod`/`endPeriod`）。
- 返回：`result={total, count, rows:[{flow, dims:{FREQ, REF_AREA,…}, period, value, unit_mult, decimals, title, obs_status}]}`——`dims` 按流的维序动态（CBPOL 两维、DSR 三维、XRU 四维），`title` 是官方序列名。
- 坑：**单段 key=全地区巨墙**（`M` 单发=所有国家全史），本面 `usage_error` 硬拒；**错 key 回 404+SDMX `<message:Error>`（code 100）**——not-found 语义不是封锁；段序错=404（DSR 传 `M.US` 而非 `Q.US.N` 即 404）。
- 坑：**键形按流而变**——WS_CBPOL=`FREQ.REF_AREA`（M.US）、WS_DSR=`FREQ.BORROWERS_CTY.DSR_BORROWERS`（Q.US.N=美国非金融企业）、WS_XRU=`FREQ.REF_AREA.CURRENCY.COLLECTION`（M.CN.CNY.E=USD/CNY，REF_AREA=币种母国码）。实测 WS_CBPOL/M.US 自 2026-01-01 回 9 行月度（2026-09=3.875）。

#### `imf_sdmx_series` — IMF 宏观序列（0.3.24 补员）
- 命令：`agentdata economy imf_sdmx_series --flow WEO --country USA --indicator NGDP_RPCH --start 2023 --end 2026`
- 参数：`--flow`（IMF 数据流 id：`WEO`/`GDD`/`CPI`）、`--country`+`--indicator`（**双必填**——键=`COUNTRY.INDICATOR[.FREQUENCY]`）、`--frequency`（可选尾维）、`--start`/`--end`（上游 `startPeriod`/`endPeriod`）。
- 返回：`result={total, count, rows:[{flow, dims:{COUNTRY, INDICATOR, FREQUENCY}, period, value, scale, series_name, description, doi}]}`——`value` 全精度（WEO 元数据 62 列随身：DOI/全文描述/序列名）。
- 坑：**国家-only key 是 MB 级墙**——本面 country+indicator 双必填，单段 key 永不生成；**键形只适合 WEO/GDD/CPI 族**——UNFCCC 的维序在 INDICATOR 前插 INDUSTRY/GAS_TYPE，错序键上游 404（文档化限制，不自动纠序）。
- 坑：**SCALE 只是显示提示**——OBS_VALUE 已是真值（实测 WEO USA.NGDP_RPCH 2026=2.327686，DataMapper 同口径只给 2.3——一位小数背景板即此因）；DSD codelist 半空/全空不可靠，维表=CSV 列名（本层按「DATAFLOW 与 TIME_PERIOD 之间」动态取）。

#### `unsd_sdg_indicators` — UN SDG 指标目录（0.3.24 补员）
- 命令：`agentdata economy unsd_sdg_indicators --search poverty`
- 参数：`--page`/`--per-page`（**本地切页**——上游一次整发 251 行）、`--search`（本地关键词扫描：指标码/描述/series 码，**扫整本目录**不是当前页）。
- 返回：`result={total, count, rows:[{goal, target, code, description, tier, uri, series_count, series_codes:[…]}]}`——**series 码嵌在指标行里**（取值面靠它）。
- 坑：251 指标/713 series 码；`--search poverty` 实测命中 4 指标（1.1.1 贫困线人口占比等）；目录 7 天 TTL（季度滚动发布）。

#### `unsd_sdg_series` — UN SDG 序列观测值（0.3.24 补员）
- 命令：`agentdata economy unsd_sdg_series --series DC_ODA_POVLG --geo China --time 2020`
- 参数：`--series`（series 码，必填——用 `unsd_sdg_indicators` 列候选）、`--geo`（**本地滤**：geoAreaCode 或 geoAreaName 不分大小写）、`--time`（上游 `timePeriod`）、`--page`/`--page-size`（上游翻页）。
- 返回：`result={total, count, total_pages, page, geo_filtered, rows:[{series, series_description, goal, target, indicator, geo_area_code, geo_area_name, period, value, value_type, attributes:{Nature, Units}, dimensions:{Reporting Type}, source, footnotes}]}`。
- 坑：**上游 `area` 参数是装饰品**（带与不带字节全同实证）——geo 过滤必须本地做，且**只滤当前页**（目标地区不在本页就不出现——配 `--time` 收窄或 `--page-size` 拉大再滤）；`timePeriod` 是唯一有效上游过滤（2020→138 行 vs 无过滤 3,499 行）。
- 坑：**`Indicator/Data` 整指标端点=3,198,008 行巨兽**——本面永不调用（seriesCode 粒度唯一活面）；实测 DC_ODA_POVLG+China+2020 → 138 行总量的第 1 页本地滤得 1 行（China=156，2020=0.000165%GNI）。

#### `wb_ids_indicators` — 世行外债统计目录（0.3.24 补员）
- 命令：`agentdata economy wb_ids_indicators --search "external debt"`
- 参数：`--page`、`--per-page`（默认 **600**——整本 IDS 目录一页装下）、`--search`（本地关键词扫描当前页）。
- 返回：`result={total, count, rows:[{indicator_code, name, unit, source_id, source_name, topics}]}`——577 个 DT.* 指标七族谱（DOD 存量 88/INT 利息 75/AMT 拨付 68/NFL 净流 75/TDS 偿还 69/DIS 69/NTR 67+BoP 镜像）。
- 坑：**source=6 是目录面专用**——值面带 `source=6` 必炸 `175 indicator was not found`（API 静默回落 sourceid 2）；**DT.* 取值走既有 `wb_wdi_values` 不带 source**（实测 DT.DOD.DECT.CD=66 行 1976–2025，末年 null≠0）；`--search "external debt"` 实测命中 121/577。

#### `comext_flows` — Comext 年度 HS 贸易镜像（0.3.26 扩容）
- 命令：`agentdata economy comext_flows --reporter DE --partner CN --product 85 --time 2024`
- 参数：`--reporter`/`--partner`（Eurostat geo 码，可重复；聚合体 EU/EU27_2020/EA/EA21 合法）、`--product`（HS 2/4/6 码）、`--flow`（1 进口/2 出口）、`--indicators`（默认 VALUE_EUR，另 QUANTITY_IN_100KG）、`--time`（年，可重复）、`--since`/`--until`（upstream sinceTimePeriod/untilTimePeriod）；**至少一维过滤**。
- 返回：`result={total, count, rows:[{freq, reporter, partner, product, flow, indicators, time, value, status, labels}]}`（行序=最后维最快）+ `dimensions`（维值标签）；实测 DE×CN×HS85×2024 进口=**29,698,131,086 EUR**（EU27_2020 聚合同格 161,062,221,373 EUR；45/48 报告体非空，答案 stamped 2026-10-16）。
- 坑：**零过滤=413 "Full extraction forbidden"**（313 亿格整镜，本地硬拒并附证据）；多值=重复参数（`+` 400、逗号形静默零格）；单值形上游收标量（本层自动收拢）；50 万格本地上限同 eurostat。

#### `oecd_sdmx_series` — OECD SDMX 序列（0.3.26 扩容）
- 命令：`agentdata economy oecd_sdmx_series --flow OECD.ECO.MAD,DSD_EO@DF_EO,1.5 --key DEU.. --start 2024 --end 2027`
- 参数：`--flow`（**必填目录形** `agency,DSD@DF[,version]`——agency 带点合法，OECD.ECO.MAD 即正形）、`--key`（点分、**段数=DSD 维数**、空段=通配）、`--start`/`--end`（upstream startPeriod/endPeriod）。
- 返回：`result={total, count, rows:[{flow, dims:{维:值}, period, value, unit_measure, obs_status, unit_mult, currency, price_base, adjustment}], dimensions}`（行按期升序）；实测 EO 119 `DEU..` 2024-2027=**238,358B CSV**（MEASURE FBGSQ in PT_B1GQ）；NAAG_I `A.DEU...` 2023+=28 行（B1GQ_R_POP，DEU 2025=61,900.5 USD_PPP_PS）。
- 坑：**裸 DF 码=404**（"Could not find Dataflow and/or DSD related with this data request"→not-found 语义）；**短键=403**（"Not enough key values in query, expecting 12 got 6"）——本面先取结构（7 天缓存）本地校验段数，两墙永不生成；DSD 维数 3-12 不等，键形随流而变（结构先行是唯一可靠形态）。

#### `bls_series` — BLS v2 序列（0.3.29 生而平铺）
- 命令：`agentdata economy bls_series --series CUUR0000SA0,LNS14000000,CES0000000001`（缺省窗=最近 ~3 个日历年）。
- 参数：`--series`（逗号分隔 ≤25，小写本地归一大写）、`--start-year`/`--end-year`（上游 startyear/endyear，四位字符串，成对双给或双缺）。
- 返回：`result={total, count, rows:[{series, year, period, period_name, value, latest, footnotes}], series, series_without_data, messages, params}`（行按 series/year/period 升序）；实测三锚序列缺省窗一发=99 观测（33×3；CPI-U 2024-01=308.417→2026-09=336.940 latest、失业率 3.7→4.2 latest、非农 157,032→159,044 latest 且 P=preliminary）。
- 坑：**>10 年窗本地拒**（上游倒钳保留最早十年：2010..2026 实测回答 2010..2019，message 仅 "Year range has been reduced to the system-allowed limit of 10 years." 一行）；**bogus id 非错误**（200/REQUEST_SUCCEEDED+"Invalid Series for Series X"+data 空→series_without_data）；**catalog=key 门控项**（keyless 传 catalog 回 "The catalog has been disabled for this request."）——永不上送；年份半窗（只给一个）=usage_error（上游行为未钉不发货）。

#### `abs_sdmx` — 澳大利亚统计局 SDMX 数据流目录（0.3.98 E35）
- 命令：`agentdata economy abs_sdmx --search "population projection" --limit 5`
- 参数：`--search`（**本地**词扫描：id/名，不跨上游）、`--limit`（1-1000 本地切片，默认 50）、`--offset`（本地）。
- 返回：`result={total, count, rows:[{id, name, url, agency, version, is_final}]}`——目录=1,229 dataflow 全册（detail=allstubs 449KB SDMX-ML 一发，本地扫描）；`url`=structureURL 或构造。
- 坑：**HOST 律**——活主机 `data.api.abs.gov.au`；`api.data.abs.gov.au` 是死 vhost（WinError 10054）——面板只组活主机；**STUB 律**——`detail=allstubs` 烤进每呼（全结构态目录一呼即答）；**无名 flow 跳过**（目录里存在无 `<com:Name>` 的 flow——跳过不编造名）；robots 403=RFC 9309 无禁则；许可 cc-by-4.0（ABS 条款页逐字——浏览器 UA 巷，诚实 UA 404）。
- 坑：search/limit/offset 全本地——上游目录面无查询参数。

#### `cbs_odata` — 荷兰 CBS StatLine OData 表（0.3.98 E35）
- 命令：`agentdata economy cbs_odata --table 85948NED --rows 3`
- 参数：`--table`（表 id，如 85948NED）、`--rows`（0=目录卡（TableInfos+root），>0=$top 头切片，帽 1000）。
- 返回：`rows=0`→`result={table, info:{id, title, …}, navigation, params}`；`rows>0`→`result={table, info, columns, rows:[…原键行], rows_returned}`——维键逐字（T001038/2007SJ00 绝不拼接翻译）。
- 坑：**SKIP-ONLY 律**——`$skip` 上游 500「$skip is not supported on the ODataApi. This functionality is available only on the ODataFeed endpoint」（逐字；字面与 `%24skip` 编码双拒——编码无关）——行巷=$top 头切片，**无偏移参数**；深翻页=收割线义务。
- 坑：**CASE 律**——robots 只禁大写变体 `/ODataAPI/OData/*`；活巷 `/ODataApi/odata/` 大小写相异——RFC 9309 匹配大小写敏感，清白；**$-PARAMS 律**复证——`%24format`/`%24top` 编码上收（who_xmart 先例）；维键逐字（T001038/2007SJ00 绝不拼接翻译）；许可 cc-by-4.0（portal.html「Licentie (CC BY 4.0)」逐字）。

#### `ons_datasets` — 英国 ONS 数据集目录（0.3.98 E35）
- 命令：`agentdata economy ons_datasets --search "labour market" --limit 1000`
- 参数：`--id`（点查单数据集：全卡含 links.latest_version）、`--search`（**本地**词扫描：title/description/id/keywords）、`--limit`（本地帽 1000）、`--offset`（本地）；id XOR search 本地墙。
- 返回：目录巷 `result={total (339), count, rows:[…裁边卡], page_count, params}`；点查巷 `result={id, title, description, …全卡}`。
- 坑：**DEAD-SEARCH 律**——上游 `?search=` 是装饰品（带与不带字节全同实证）——参数永不上送、过滤全本地；**ONE-PAGE 律**——339 数据集 `limit=1000` 一页达底（5000→400）——本地帽 1000；假 id（臆测 id）=真 404（探针先失后正）；robots 404=RFC 9309 无禁则；许可 free-with-attribution（OGL 逐字）。

#### `statcan_tables` — 加拿大统计局产品束档（0.3.98 E35）
- 命令：`agentdata economy statcan_tables --table 14100287 --rows 5`
- 参数：`--table`（产品 id：8 位数字或 2-2-4-2 连字形式）、`--rows`（数据头切片，帽 200）。
- 返回：`result={table, zip_bytes, data:{member, uncompressed_bytes, columns, rows, rows_returned}, meta:{cube_title, dimensions, members, symbol_legend, survey_code, subject_codes, notes_head}, params}`——**流式**：数据成员 zipfile.open+csv 流过 TextIOWrapper，行总数永不宣称（14100287 解包 1.18GB/550 万行——头切片即面）。
- 坑：**ZIP-ONLY 律**——robots `*` 组禁 `/*.csv$` `/*.txt$` 而非 .zip——文件巷只组 `{id}-eng.zip`；**CRAWL-DELAY 律**——robots `*` 组 `Crawl-delay: 2`→0.5 rps/burst 2/并发 1（robots 钉死档）；**522 律**——Cloudflare origin-timeout 探针日两中、重试即 200——522 入 transport RETRYABLE；**VALUE 三巷**——""→null、".."逐字、可 float 者 float、其余逐字；许可 free-with-attribution **known-declared with gap**（open-licence 页 503 challenge 双栈——册762 §4.2 基线，缺口记入 evidence 绝不粉饰）。

## 9. 上游参数对账表（0.3.23 验收批立 2026-11-03；0.3.24 三上游合并时补册 §9.8-9.10，共十上游；0.3.26/0.3.29 三上游于 !187 合并期补册 §9.11-9.13，共十三上游；0.3.98 E35 四上游补册 §9.16-9.19，共十九上游）

面验收标准第二维（上游功能完整、负空间显式）的载体：每上游一表，已知上游查询参数 → 收编/不收编 + 证据 + 日期。证据分级沿用 rate-limits §6：A=官方文档页、B=一手实测、C=推断/未探（点名未探不冒充实测）。机器侧对应：镜像钉六则钉在 `tests/test_flat_economy.py`（45 钉）。

### 9.1 World Bank（wdi_values / wdi_indicators / countries / ids_indicators）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `format` | ✅烤 `json` | B（2026-11-02 实测） |
| `date` | ✅ `--date`（YYYY / YYYY:YYYY） | B |
| `per_page` / `page` | ✅（本地墙 1-1000 / ≥1） | B |
| `source` | ✅ 目录面烤默认 2（WDI）；**values 面禁带**（带上=上游 error 175） | B |
| 路径段 `country`/`indicator` | ✅（`;` join，URL 编码 `%3B`） | B |
| `prefix`（jsonp 回调） | ❌ JSON 传输面无此通道 | A（[Basic Call Structures](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581)） |
| `downloadformat`（zip 导出） | ❌ 二进制墙（0.3.22 裁定同族） | A |
| `mrv`/`mrnev`/`gapfill`/`frequency`（最近 N 期族） | ❌ `date=YYYY:YYYY` 已覆盖窗口语义；mrv 族与 date 互斥口径，糖衣不加 | A |
| `footnote`（注记开关） | ❌ 未收列注记字段，如需后续补 | A |
| `incomeLevel`（属性过滤示例） | ❌ countries 面可后补（当前按页全量） | A |
| 一发多 indicator | ❌ **本地墙一次一码**：官方称上限 60/发（A），但实测 `;` join 即回 `120 Invalid value`（B，2026-11-02）——preview 网关执行口径严于文档，本层取实测口径 |

**限流定谳（2026-11-03）**：官方帮助台无任何 per-window 请求数字（[Terms of Use](https://datahelpdesk.worldbank.org/knowledgebase/articles/898590)、[Best Practices](https://datahelpdesk.worldbank.org/knowledgebase/articles/902064) 均只劝缓存）；官方仅载**结构性上限**——60 indicators/发、斜杠间 1500 字、URL 4000 字、SDMX 面 15000 数据点/发（[Basic Call Structures](https://datahelpdesk.worldbank.org/knowledgebase/articles/898581)、[SDMX Queries](https://datahelpdesk.worldbank.org/knowledgebase/articles/1886701)）。账本 wb 行升 B 级记「none published」（rate-limits v1.12，合并时 0.3.24 的 ids 面并入同一行/同一主机）；「500 req/5min」为无源第三方近似，**不入账**。

### 9.2 Eurostat（table）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `format` | ✅烤 `JSON`（JSON-stat 2.0） | B（2026-11-02） |
| `lang` | ✅ `--lang` 默认 EN | B |
| 维度过滤（`geo`/`time`/任意维度 id） | ✅ `--geo`/`--time`/`--dim k=v`，**重复参形** | B |
| `sinceTimePeriod` / `untilTimePeriod` | ✅ `--since` / `--until` | B（DE 2022-2023=2 格实测） |
| `+` 连值形 | ❌ 上游 400（死形） | B |
| 逗号连值形 | ❌ 上游**静默 0 格**（silent-empty 族）——本层拆成重复参形发出 | B |
| bulk 下载面（TSV 全表） | ❌ 批量下载是另一产品；本面是查询面（本地 50 万格帽自护） | C |

### 9.3 ECB（fx_rates）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `startPeriod` / `endPeriod` | ✅ `--start` / `--end`（至少一端，本地墙） | B（2026-11-02） |
| `format` | ✅烤 `csvdata`（Accept 头优先协商下的兜底） | B |
| `Accept` 头 | ✅ 烤 `text/csv`（内容协商真源：默认 json 头换来的是 SDMX-JSON 信封≠csvdata 契约） | B |
| SDMX REST 通用参族（`updatedAfter` 增量、`detail`、`firstNObs`/`lastNObs`、`c[...]` 维度过滤） | ❌ 面语义=整窗取数；序列键已定死单币日频。增量与观测维拆分如需再立 | C（SDMX 2.1 REST 规范参数，未逐一探） |
| eurofxref-hist.zip / hist.csv | ❌ zip=二进制墙；csv=2010 停更的陈旧快照（2,801 行止于 2010-02-14） | B |
| eurofxref-hist.xml（gesmes/SDMX Envelope） | ❌ 需另立解析器；csvdata 面已覆盖 | B |

### 9.4 FRED（series）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `id` | ✅ `--series`（本地墙一次一序列） | B（2026-11-02） |
| `cosd` / `coed` | ✅ `--start` / `--end`（GDP 2020-01-01..2021-01-01 实测） | B |
| 一发多序列 id | ❌ 上游回 ZIP（二进制墙），本地拒 | B |
| 图形变换参族（`fq`/`units`/`aggregation` 等） | ❌ 观测原样透传，变换属下游；未探针，如需再启 | C |
| api.stlouisfed.org JSON 面 | ❌ 要 key（keyless-only 裁定出局）；本面走 fredgraph.csv 免 key 出口——**两是两口径，勿混引该面的限流页** | B |

### 9.5 WHO xMart（indicators / values）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `$top` / `$skip` | ✅（本地墙 `$top` 1-5000） | B（2026-11-02） |
| `$filter` | ✅ 原文透传；values 面自拼（Edm.String 值**带引号**） | B |
| `$count` | ✅烤 `true`（total=目录总数非页数） | B |
| `$select` | ❌ 行面全列返回后层内 `_pick` 白名单收窄（IND_URI_API 等目录列必须随行） | C |
| `$orderby` | ❌ 本层自定行序（最新在前） | C |
| `$expand`/`$apply`（聚合）等其余 OData 参 | ❌ 未探，聚合语义如需再立 | C |
| 不带引号的年份/地区码 | ❌ 上游 400 类型错（DIM_TIME/DIM_GEO_CODE_M49 均为 Edm.String）——层内恒带引号 | B |
| REF_GEO_WIDE 地理参照 | ✅ 内部翻译步（ISO3→M49；**表内属性名是 `GEO_CODE_M49` 而值表是 `DIM_GEO_CODE_M49`**） | B |

### 9.6 UN Comtrade（trade）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `reporterCode`/`period`/`partnerCode`/`cmdCode`/`flowCode`/`maxRecords`/`partner2Code`/`customsCode`/`motCode` | ✅ 全收（ISO3 经 partnerAreas.json 翻译成数字码） | B（2026-11-02） |
| `includeDesc` | ✅烤 `true`（行面带描述列） | B |
| 路径段 `type`/`freq`/`cl` | ✅ `--type-code`/`--freq-code`/`--cl-code`（不进 r.params 回显） | B |
| reporter 传 ISO3 字符串 | ❌ 上游 400「reporterCode is invalid」——数字码强制，翻译步必须 | B |
| 参照表历史行/重复行 | ❌ 不进映射——丢弃 `(...YYYY)` 历史行+取最短现行名（USA=842 非 840/841，DEU=276 非 280） | B |
| 订阅面全参族（`/public/v1/preview` 之外） | ❌ 要 key（keyless-only 出局）；preview 面单发 500 条帽 | B |

### 9.7 ILOSTAT（indicator）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `id`/`ref_area`/`sex`/`classif1`/`source`/`format=json`（查询参） | ✅（ref_area 本地必填墙） | B（2026-11-02） |
| `timefrom` | ✅ `--time-from` | B |
| **`timeto`** | ✅ `--time-until` 映射到此——**生效拼写** | B（timefrom=2020&timeto=2022=306 行实测） |
| `timeuntil` | ❌ **documented-but-dead**：被上游接受但静默忽略（612 行=无上界同集；2026-11-02 行数交叉验证法抓出） | B |
| `.jsondata` / `.json` 路径后缀形 | ❌ 400「Unsupported format」/ 404「wrong query」——format 只认查询参 | B |
| 其余维度（classif2+ 若有） | ❌ 未探 | C |

### 9.8 IMF SDMX 2.1（sdmx_series，0.3.24 补员入册）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| dataflow/key 路径段 | ✅ `--flow` + `--country`+`--indicator`（+`--frequency` 尾维）——**country 与 indicator 双必填**（单段 key=全国家全史 MB 级墙，本地硬拒） | B（2026-11-03 实测，tmp/probe-economy-0324/） |
| `startPeriod` / `endPeriod` | ✅ `--start` / `--end` | B |
| Accept 头 | ✅烤 `application/vnd.sdmx.data+csv;version=1.0.0`——**JSON Accept 被静默答成 XML**（内容协商陷阱），CSV mime 钉死 | B |
| 维度列 | ✅动态取「DATAFLOW 与 TIME_PERIOD 之间」的列（按流而变，不调 DSD） | B |
| DSD/codelist 路径（`/datastructure/…`） | ❌ DSD id ≠ flow-id 前缀且 codelist 半空/全空不可靠——CSV 列名即维表真源 | B |
| `dimensionAtObservation`/`detail`/`includeHistory` 等 SDMX 2.1 标准查询参 | ❌ 泛型 CSV 一发即全史所需；未探不冒充 | C |
| 旧主机 dataservices.imf.org | ❌ 已死——活主机 api.imf.org（URL 真源随此勘定） | B |

### 9.9 BIS（sdmx_series，0.3.24 补员入册）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| dataflow/key 路径段 | ✅ `--flow` + `--key`（**≥2 段**点分，段序按流定义：CBPOL=`FREQ.REF_AREA`、DSR 三维、XRU 四维）——单段 key=全地区巨墙，本地硬拒 | B（2026-11-03 实测） |
| `startPeriod` / `endPeriod` | ✅ `--start` / `--end` | B |
| 错 key/错段序 | ❌ 不收编但**语义钉死**：404+SDMX code-100 错误体→`not_found`（不是封锁）；段序错（DSR 传 `M.US`）同 404 | B |
| DSD 查找 | ❌ 不需要——CSV 列自带维度；**DSD id ≠ flow-id 前缀**（WS_XRU→BIS_XR），按前缀猜必错 | B |
| `format`/其他 SDMX 标准查询参 | ❌ stats.bis.org/api/v1 面未探其他形 | C |

### 9.10 UN SDGAPI（indicators / series，0.3.24 补员入册）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `Indicator/List`（整目录一发 251 行） | ✅ `unsd_sdg_indicators`，翻页本地切 | B（2026-11-03 实测） |
| `seriesCode` 路径 + `Series/Data` | ✅ `unsd_sdg_series --series`（seriesCode 粒度唯一活面） | B |
| `timePeriod` | ✅ `--time`——**唯一生效的上游过滤**（2020→138 行 vs 无滤 3,499 行） | B |
| `area` | ❌ **装饰品参数**：带与不带字节全同（silent-noop 族实证）——geo 过滤本地做，且只滤当前页 | B |
| `Indicator/Data` 整指标端点 | ❌ **本地禁入**：3,198,008 行巨兽，永不调用 | B |
| pageSize 上限形 | ✅ `--page-size`（1-2000 是页大小非限流行） | B |

### 9.11 Eurostat Comext（flows，0.3.26 补员入册）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `format` | ✅烤 `JSON`（JSON-stat 2.0，网格契约与 eurostat_table 同源，解码器同一份） | B（2026-11-03 实测） |
| `reporter` / `partner` | ✅ `--reporter` / `--partner`（Eurostat geo 码；聚合体 EU / EU27_2020 / EA / EA21 与国码并存合法） | B |
| `product` | ✅ `--product`（HS 2/4/6 码，如 85=机电） | B |
| `flow` | ✅ `--flow`（1 进口 / 2 出口；双向流不拆两面） | B |
| `indicators` | ✅ `--indicators`（缺省 VALUE_EUR；另 QUANTITY_IN_100KG） | B |
| `time` | ✅ `--time`（年度，重复参形） | B |
| `sinceTimePeriod` / `untilTimePeriod` | ✅ `--since` / `--until` | B |
| 多值形态 | ✅ **重复参形**（`+` 连值形上游 400、逗号形静默零格——eurostat 同族坑，本层拆开发出） | B（参数形态） + C（连值形态在本数据集未单探，族内先例） |
| 零过滤（bare call） | ❌ **本地墙至少一维过滤**：上游 413 "Full extraction forbidden"（31.3B 格整镜，单查 5M 上限） | B（2026-11-03 实测） |
| `frequency` | ❌ ds-059341 是年度数据集（freq 恒 A）；月度 CN8 明细属另一数据集 DS-045409（37,069 码），走 raw 侧批线 | B（数据集形态）+ C（DS-045409 未立面） |
| `lang` | ❌ 不收列——本面只出数值与维标签，无语言化文本字段 | C（点名未探：上游 dissemination 面 lang 语义未单探） |
| full_v2 7z 整档 / TSV 导出 | ❌ 二进制墙 + bulk 导出产品，本面是查询面 | A（数据集发布形态） |

### 9.12 OECD SDMX（sdmx_series，0.3.26 补员入册）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| dataflow 引用 | ✅ `--flow`（**目录形** `agency,DSD@DF[,version]`；裸 DF 码 404 "Could not find Dataflow and/or DSD"） | B（2026-11-03 实测） |
| key 段 | ✅ `--key`（点分；段数须=DSD 维数；空段=通配） | B |
| `startPeriod` / `endPeriod` | ✅ `--start` / `--end` | B |
| `references=none`（结构一跳） | ✅ 内部一跳（`/datastructure/{agency}/{DSD}/{version}`，SDMX-JSON，7 天缓存）——只用于本地校验段数，不外露为参数 | B |
| `format`（Accept 协商） | ✅ 数据面烤 `application/vnd.sdmx.data+csv;version=1.0.0`；结构面烤 `application/vnd.sdmx.structure+json;version=1.0`（JSON Accept 被静默答成 SDMX-XML，SDMX 泛型 CSV 族同坑） | B |
| 短键（段数不足） | ❌ **本地墙在结构一跳之后**：上游 403 "Not enough key values in query, expecting 12 got 6"——本地先校段数，该墙永不生成 | B |
| 未知流 | ✅ 收编为 not-found 语义（上游 404 携带错误体，不当 outage） | B |
| `dimensionAtObservation` | ❌ 未收列——各流 DSD 不同，本面固定 AllDimensions 语义；固定死反而不真 | C（点名未探：各流变体未逐一实测） |
| `detail`（full / serieskey / complete） | ❌ 未收列——三档详情口径差异未实测，不臆造参数 | C（点名未探） |
| `updatedAfter` | ❌ 未收列——增量刷新语义未实测 | C（点名未探） |
| API key | ❌ **不需要**——翻「OECD 需 key」旧判：旧诊断把请求形态错误误读为门控；全程免 key 实测 | B（2026-11-03） |

### 9.13 BLS v2（series，0.3.29 补员入册）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `seriesid`（POST 体） | ✅ `--series`（逗号分隔 ≤25，本地归一大写） | B（2026-11-03 实测 + 官方 v2 签名档） |
| `startyear` / `endyear` | ✅ `--start-year` / `--end-year`（四位字符串；成对双给或双缺） | B |
| 单序列 id（bogus） | ✅ 收编——200/REQUEST_SUCCEEDED + "Invalid Series for Series X" + data 空 → `series_without_data`；**全部** id 显式 invalid 才升级为 not-found | B |
| `catalog` | ❌ **key 门控项**：keyless 传 catalog 回 "The catalog has been disabled for this request."——永不上送 | B（实测） |
| `calculations` / `annualaverage` / `aspects` | ❌ 同族 key 门控项，永不上送 | A（官方 v2 签名档列其为 gated）+ B（catalog 一族实测） |
| `registrationkey` | ❌ 需 key，永不上送 | A |
| GET `/timeseries/data/{seriesid}`（v1 单序列） | ❌ v1 形态已废；POST 体多序列面覆盖同一数据 | A |
| >10 年窗 | ❌ **本地墙**：上游倒钳——endyear 静默钳到 startyear+9 且保留**最早十年**（2010..2026 → 2010..2019，message 一行） | B（2026-11-03 实测） |
| 半窗（只给一个年份） | ❌ 上游行为未钉（不发货）——本层成对校验，缺一即 usage_error | C（点名未探） |

### 9.14 GDELT（`gdelt_lastupdate`，0.3.91 wrap 批 E29 补员入册）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| 无参数（面即清单） | ✅ `GET http://data.gdeltproject.org/gdeltv2/lastupdate.txt` 三行即整个滚动窗状态 | B（2026-12-04 实测） |
| 每行 `<bytes> <md5> <url>` | ✅ **MANIFEST-IS-THE-CONTRACT 律**：字节数=先验完整性检查（HEAD Content-Length 与清单不符=撕裂窗）、md5=下载后校验——两道都解出才落行 | B（实测 export 69,171B+md5 解析） |
| URL 形 | ✅ http:// **逐字照录**——https 锚定正则会把三行全丢（本批近失，改锚定后三行全绿） | B（实测） |
| 三件套 export/mentions/gkg | ✅ 缺 kind=trio 错；坏行=shape drift→upstream_unavailable，绝不部分作答 | B（实测三行齐） |
| 窗口戳 | ✅ YYYYMMDDHHMMSS→ISO（windowstamp_iso + result.window 双形） | B（实测 20261204111500→2026-12-04T11:15:00Z） |
| 大文件本体（CSV.zip） | ❌ 指针面——本体走收割线（册753 分界律：manifest 常答、archive 常收） | C（分界律裁定） |
| TTL | ✅ 300s（15 分钟滚动窗） | C（上游节奏实测推定） |

- 真机用例（2026-12-04）：`agentdata economy gdelt_lastupdate`
### 9.15 ESCO（`esco_search`，0.3.95 批 E32 入册）

> 0.3.124 E58：本节参数对账表与真机用例随 `esco_search` 迁 [training-thirdparty-api-design.md](training-thirdparty-api-design.md) §3.1（表体逐字随迁）。

### 9.16 ABS SDMX（`abs_sdmx`，0.3.98 批 E35 入册）

| 上游参数 | 收编 | 证据 |
| --- | --- | --- |
| detail=allstubs | ✅ 烤进每呼——全结构态目录一呼即答（449KB SDMX-ML，1,229 dataflow） | B（2026-12-08 实测） |
| 无查询参数 | ✅ 目录面无 search 服务端参数——search/limit/offset 全本地 | B（上游结构面只有路径参数） |
| 无名 flow | ✅ 目录里存在无 `<com:Name>` 的 flow——跳过不编造名，is_final/version/agency 逐字 | B（XML 实证） |
| HOST 律 | ✅ data.api.abs.gov.au 活；api.data.abs.gov.au 死 vhost（WinError 10054 连接重置） | B（双主机对照实测） |
| Accept 头 | ✅ `application/vnd.sdmx.structure+xml; version=2.1` op 级声明（默认 JSON Accept 不收） | B（实测） |
| robots | ✅ 403=RFC 9309 无禁则（无声明≠禁）；许可页浏览器 UA 巷——诚实 UA 404 | B（实测） |
| TTL | ✅ 7d（结构登记册缓释） | C（上游节奏推定） |

- 真机用例（2026-12-08）：`agentdata economy abs_sdmx --search "population projection" --limit 5`

### 9.17 CBS StatLine OData（`cbs_odata`，0.3.98 批 E35 入册）

| 上游参数 | 收编 | 证据 |
| --- | --- | --- |
| $format=json | ✅ 烤进每呼（%24 编码上收——**$-PARAMS 律**复证，who_xmart 先例） | B（实测） |
| $top | ✅ 行巷头切片（1-1000 本地帽） | B（实测） |
| $skip | ❌ **SKIP-ONLY 律**：上游 500「$skip is not supported on the ODataApi. This functionality is available only on the ODataFeed endpoint」逐字——字面与 %24 编码双拒，编码无关；行巷无偏移参数，深翻页=收割线义务 | B（双形 500 矩阵实测） |
| TableInfos / TypedDataSet | ✅ 目录卡与数据巷分立（rows=0→info 卡；rows>0→typed 行） | B（实测 85948NED 双巷） |
| CASE 律 | ✅ robots 只禁大写变体 `/ODataAPI/OData/*`；活巷 `/ODataApi/odata/` 大小写相异——RFC 9309 大小写敏感=清白 | B（robots + 活巷对照） |
| 维键 | ✅ 逐字（T001038/2007SJ00）绝不拼接翻译 | B（实测） |
| TTL | ✅ 24h（表信息与数据同档） | C（上游节奏推定） |

- 真机用例（2026-12-08）：`agentdata economy cbs_odata --table 85948NED --rows 3`

### 9.18 ONS datasets（`ons_datasets`，0.3.98 批 E35 入册）

| 上游参数 | 收编 | 证据 |
| --- | --- | --- |
| limit / offset | ✅ 上送（本地帽 1000——**ONE-PAGE 律**：339 数据集一页达底；5000→400） | B（实测两档） |
| search | ❌ **DEAD-SEARCH 律**：上游 `?search=` 装饰性——带与不带字节全同实证；参数永不上送，过滤全本地（title/description/id/keywords） | B（字节对照实证） |
| {id} 点查 | ✅ 路径参数（links.latest_version 全卡）；假 id=真 404 | B（臆测 id 404→真 id 正例） |
| robots | ✅ robots.txt 404=RFC 9309 无禁则 | B（实测） |
| TTL | ✅ 24h（数据集元数据缓释） | C（上游节奏推定） |

- 真机用例（2026-12-08）：`agentdata economy ons_datasets --search "labour market" --limit 1000`

### 9.19 StatCan 束档（`statcan_tables`，0.3.98 批 E35 入册）

| 上游参数 | 收编 | 证据 |
| --- | --- | --- |
| {id}-eng.zip | ✅ **ZIP-ONLY 律**：robots `*` 组禁 /*.csv$ /*.txt$ 而非 .zip——文件巷只组 -eng.zip；bare CSV 永不触 | B（robots + zip 60,748,256B 实测） |
| Crawl-delay: 2 | ✅ **CRAWL-DELAY 律**：robots `*` 组→0.5 rps/burst 2/并发 1（robots 钉死档） | B（robots 逐字） |
| （无查询参数） | ✅ 面单参数全本地：--table 定 id、--rows 头切片（帽 200）；束内 MetaData 状态机走读（Cube Title/Dimension/Member/Symbol Legend/Survey/Subject/Note ID 七节） | B（14100287 全束解析） |
| VALUE 语义 | ✅ 三巷：""→null、".."逐字、可 float 者 float、其余逐字——数据成员流式（zipfile.open+csv），1.18GB/550 万行不整载、行总数永不宣称 | B（实测） |
| 522 | ✅ **522 律**：Cloudflare origin-timeout 探针日两中、重试即 200——522 入 transport RETRYABLE（Cloudflare 拼法的 504 族；520/521/523/524 不进） | B（两中两愈实测） |
| TTL | ✅ 24h（束档缓释；许可页 503 challenge 双栈——free-with-attribution known-declared with gap，册762 §4.2 基线） | B+C（challenge HTML 874KB 实证） |

- 真机用例（2026-12-08）：`agentdata economy statcan_tables --table 14100287 --rows 5`

## 10. 0.3.104 新面真机用例（批 E38，2026-12-09/10 四面一发；册 769 energy 纵深；探针 tmp/probe-energy-03104/）

四面四源（au_aemo / au_nemweb / elexon_bmrs ×2 面）：Elexon 为 GB 电力 balancing 市场运营方
（Elexon Insights BMRs API），AEMO/NEMweb 为澳 NEM 市场运营方（AEMO Material）。RRP 与
Elexon system 数据均为**市场运营方事后结算统计**，非交易所行情品。许可三面逐字：BSC Open Data
Licence（Wayback 2026-10-19——活站全路径 403；「exploit the Information commercially and
non-commercially」+署名语句逐字）、AEMO Copyright Permissions（Wayback 2026-11-24——活页
Cloudflare JS 挑战；「general permission for anyone to use AEMO Material for any purpose, but
only with accurate and appropriate attribution … You do not need to obtain specific
permission」）。

#### `au_aemo_price_demand`
- 命令：`agentdata economy au_aemo_price_demand --month 202611 --region NSW1 --limit 5`
- 实测：202611 NSW1=8,640 行（5 分钟）；200001=1,488 行（30 分钟、「00:30」无秒、带引号）；
  1998-01/未来月/错区=干净 404 WebContentNotFound。
- 律：**25 年档律**（2000-01 起）；**年代漂移律**（粒度与时间戳格式跨年代漂移——settlement_date
  逐字+settlement_time 派生朴素 ISO、时区不断言）；RRP 五列照载（含负价实测 -12.34）。

#### `au_nemweb_current`
- 命令：`agentdata economy au_nemweb_current --folder TradingIS_Reports --limit 5`
- 实测：CURRENT 根 106 报告族；TradingIS_Reports 4,033 条目（5 分钟 .zip ~700B + DUPLICATE 子目录）。
- 律：**IIS 目录页律**（大写 HREF、绝对路径、行=date/size|<dir>/href/name）；册 769「无扩展名」翻正；
  robots 403=无禁则注记；本体批管线、本面坐标。

#### `elexon_bmrs_datasets`
- 命令：`agentdata economy elexon_bmrs_datasets --search fuel`
- 实测：84 键（FUEL 搜索 4 中=键 2+摘要 2）；零网络（上游 OpenAPI 规格冻结入包，快照 2026-12-10）。
- 律：**规格即契约律**——键与参数枚举自 /swagger/v1/swagger.json（326 路径=84×{plain,stream}+164
  主题端点）；dataset 根 404。

#### `elexon_bmrs_dataset`
- 命令：`agentdata economy elexon_bmrs_dataset --dataset FUELHH --settlement-date-from 2026-12-08 --settlement-date-to 2026-12-08 --limit 5`
- 实测：FUELHH 结算日 960 行（48 SP×20 燃料）；FUELINST 日 5,760 行；INDGEN 无 boundary 一发布日
  8.9MB/49,824 行；FREQ 测量窗 10 分钟 41 行（15 秒粒度）；CDN 一年窗 1 行（稀有事件）。
- 律：**死参陷阱律**（未知参数名静默忽略——from/to 于 FUELHH 回默认窗逐字节同；已知键按规格声明集
  本地墙、未知键放行干净 404）；**发布时间窗律**（窗参=publishDateTimeFrom/To·settlementDateFrom/To
  成对必填；发布窗按发布时刻计）；**逐数据集上限律**（7 天/1 天/12 小时，ProblemDetails.errors 自述
  ——transport 补 `errors` 展平）；**静默枚举陷阱**（错 fuelType/boundary 回 200 data:[]→本地墙）；
  **结算日时区律**（settlementDate=伦敦本地日、startTime=UTC，BST 日 23:00Z 起）；**NO-STORE 律**
  （永不缓存）。

命令面（四巷速查）：

```bash
agentdata economy au_aemo_price_demand --month 202611 --region NSW1 --limit 5
agentdata economy au_nemweb_current --folder TradingIS_Reports --limit 5
agentdata economy elexon_bmrs_datasets --search fuel
agentdata economy elexon_bmrs_dataset --dataset FUELHH --settlement-date-from 2026-12-08 --settlement-date-to 2026-12-08 --limit 5
```

## 11. 0.3.108 新面真机用例（批 E42，2026-12-11/14 目录三面；册 784 去重后落地；探针 tmp/probe-economy-03108/）

册 784 的两门去重：其「Eurostat JSON-stat 门」=既有 `eurostat_table`（/statistics/1.0/data/{table}）、「OECD
SDMX 门」=既有 `oecd_sdmx_series`（/public/rest/data/{flow}/{key}/all）——同门不重开；新增的是**目录层**：
Eurostat 数据流目录 + 单流元数据卡（既有 provider `eurostat`）与 OECD 数据流目录（既有 provider
`oecd_sdmx`），零新 provider id（253 守恒，economy 28→31）。

律（随模块 docstring 与 test_flat_03108 钉）：

- **LANE 律**：Eurostat 结构元数据走 SDMX 2.1 巷（同主机另一 base）→绝对 URL op。
- **ACCEPT 律**（实弹检出，curl 探针掩盖——curl 默认 `*/*` 拿到 SDMX-ML，SDK transport 默认
  `application/json`）：Eurostat 端点转 JSON-stat 格式器答 400 `ERR_NO_LANGUAGE: ALL_DATAFLOWS (ALL,ALL) in
  format JSONSTAT must have a language specified`；OECD 主机对普通 `application/json` 答 SDMX-XML（741,978B）
  →三个目录 op 各自自带 SDMX Accept（Eurostat `application/vnd.sdmx.structure+xml; version=2.1`、OECD
  `application/vnd.sdmx.structure+json;version=1.0`），线上请求头由测试走真 urllib 通道钉住。
- **NO-LANG 律**：Eurostat 该巷 lang=EN 答 400 `ERR_LANGUAGE: Language EN is not supported for
  ALL_DATAFLOWS`——JSON-stat 巷的语言参数在此是墙，不上送。
- **STUB 律**：detail=allstubs=全目录一包 SDMX-ML stub（7,116,156B / 8,200 流 2026-12-11；8,201 流
  2026-12-14）；全量形 39,164,612B 不成形；JSON Accept 答 406、format=sdmx-json 答 406 UNSUPPORTED_FORMAT。
- **CARD 律**：references=none 单流 4,551B；未知码 404 SOAP fault `ERR_NOT_FOUND_4`。
- **FIXED-WINDOW 律**：两目录面各固定一个 URL（无查询参数、单缓存条目），search / agency / limit / offset
  全本地，信封 `query.assembled_from` 点名本地滤。
- **TWO-BACKEND 律**（OECD，2026-12-14 实测，上游迁移中）：all 档由 schema 2.0.0 生成器作答（无 isFinal、
  `NonFinalArtefact` 注释 text "false"=终局、links rel=self、1,738,434B；12-11 尚是 575,911B 的 schema
  1.0.0），agency 档仍 schema 1.0.0（isFinal、rel=external）——两种行形都读。
- **COMPOUND-ID 律**：OECD 自家 id 皆 `DSD@DF`，行携 `flow_ref`=oecd_sdmx_series --flow 的目录形；旁列外部
  引用（ESTAT / IAEG-SDGs，1,557 行中 3 行）是裸 id——序列面本地墙拒收，仅目录条目。
- **DEAD-CATALOGUE 律**：册 784 的 `/api/dissemination/catalogue/datasets` 各变体皆 404 "Not Found"——非门。

robots（先于任何调用、按体判读）：ec.europa.eu 星号组 203 条只禁旧树 `/eurostat/SDMX/diss-web/rest/`、
`/eurostat/tgm/` 与站内检索路径，不及 `/eurostat/api/`；sdmx.oecd.org robots.txt 404=无规则。

许可：Eurostat 三面（两面新 + `eurostat_table` 回填）挂 Eurostat 自有复用声明逐字（「…free re-use of its
data, both for non-commercial and commercial purposes… provided that: the source is indicated as Eurostat; when
re-use involves modifications to the data or text, this must be stated clearly to the end user」+商用除外条款：
第三方材料与标识、EU/EFTA/加入与候选国以外国家的数据、列支敦士登与瑞士 1995 年起申报的 HS/SITC/BEC/NSTR
贸易数据、奥地利 CN8 细度贸易数据）；该页对直连 urllib 巷跳 ECAS 登录、经 web reader 巷取得（2026-12-14，
存档 eurostat_copyright_verbatim.txt）。OECD 条款页 www.oecd.org 对本出口全程 Cloudflare 挑战（403
"Just a moment…"，浏览器 UA 同）——条款正文读不到，`oecd_sdmx_dataflows` 不挂许可键=诚实不覆盖（与
`oecd_sdmx_series` 同判）。

#### `eurostat_dataflows`
- 命令：`agentdata economy eurostat_dataflows --search "unemployment" --limit 5`
- 实测：8,201 流（2026-12-14）；search "unemploy"→129；首取约 16 s（7.1MB），缓存命中 0.15 s。
- 律：行形同 `abs_sdmx`（id / agency / version / name / is_final / url，按 id 排）；无英文名回落首名、
  无名行保留 name null；total=过滤后、catalogue_count=全目录。

#### `eurostat_dataflow`
- 命令：`agentdata economy eurostat_dataflow --dataflow demo_pjan`
- 实测：DEMO_PJAN——Population on 1 January by age and sex；DOI 10.2908/DEMO_PJAN；744,005 观测、1960–2025；
  数据更新 2026-12-10T23:00:00+0100、结构更新 2026-11-26T11:00:00+0100；DSD DEMO_PJAN v76.0；ESMS 链接
  两条；注释类型 14 种。
- 律：码大小写不敏（demo_pjan 同答、卡回正典 id）；未知码 NOPE_XYZ42=upstream_not_found。

#### `oecd_sdmx_dataflows`
- 命令：`agentdata economy oecd_sdmx_dataflows --agency OECD.SDD.NAD --limit 5`
- 实测：1,557 流 / 52 agency（OECD.CTP.TPS 213 · SDD.NAD 187 · CFE.EDS 130 · EDU.IMEP 127 · SDD.TPS 117 …
  + ESTAT 1 / IAEG-SDGs 2）；agency 大小写不敏精确滤；search 扫 id+名。
- 律：`flow_ref` 直接喂 `oecd_sdmx_series --flow`（如 `OECD.SDD.TPS,DSD_ALFS@DF_ALFS_EMP,1.1`）。

命令面（三巷速查）：

```bash
agentdata economy eurostat_dataflows --search "unemployment" --limit 5
agentdata economy eurostat_dataflow --dataflow demo_pjan
agentdata economy oecd_sdmx_dataflows --agency OECD.SDD.NAD --limit 5
```


## E46 追记（0.3.112）：`ca_jobbank_postings_bulk`——加拿大 Job Bank 月档（劳动力市场面）

- 命令：`agentdata economy ca_jobbank_postings_bulk --month 2026-11 --limit 3`
- **无雇主列律**：65 列无公司列（第 0 列=快照 id）——「公开职位库」≠「按公司找岗位」，归 economy 不归 company（册788 §3 律 1）。
- **整档律**：62,184,232 B UTF-16LE+Tab（Content-Range 活体），ext-10/9 整取+24h 缓存、流式窗口投影；**NA 标记律**（NA/*No data→null）；**原样律**（行键=发布方表头折 snake、值逐字）。
- 带内许可 ca-ogl-lgo；Crawl-delay 20→0.05 rps 与 ca_opencanada/ca_osb 共桶。探针 tmp/probe-jobs-03112/（probe1/4/5）。

## E50 追记（0.3.116）：央行/财政部/Statbel 九面——ECB Data API +3、Norges Bank SDMX、U.S. Treasury Fiscal Data、Statbel DCAT（册775/778/768 的门落码；比利时=第 40 辖）

九面（既有 ecb provider +3、三新 provider be_statbel/no_norges_bank/us_treasury），keyless。可跑命令：

- 命令：`agentdata economy be_statbel_datasets --search population --format xlsx --limit 5`
- 命令：`agentdata economy ecb_data EST B.EU000A2QQF08.CI --start 2026-11-01`
- 命令：`agentdata economy ecb_dataflow EXR --codes CURRENCY --values-limit 5`
- 命令：`agentdata economy ecb_dataflows --search exchange`
- 命令：`agentdata economy no_norges_bank_data EXR B.EUR.NOK.SP --last-n 5`
- 命令：`agentdata economy no_norges_bank_dataflow EXR --codes TENOR --values-limit 5`
- 命令：`agentdata economy no_norges_bank_dataflows --search rate`
- 命令：`agentdata economy us_treasury_data debt_to_penny --sort=-record_date --page-size 3 --fields record_date,tot_pub_debt_out_amt`
- 命令：`agentdata economy us_treasury_tables --search debt --limit 5`

律与实测口径（一手实测 2026-12-17，tmp/probe-centralbanks-03116/）：见 mapping/economy.md 九卡与各 provider 模块 docstring。ECB：**ACCEPT 律·结构侧**（目录/结构/码表只答 SDMX-ML XML——format=sdmx-json 被无视、规范 JSON Accept 答 406）·**FLOW-ONLY WALL**（无 key 的 /data/{flow} 上游合法但无界：EXR 带 lastNObservations=1 跑 121 秒超时、三维的 EST 带近期 startPeriod 9 秒答 352 行——事前无从分辨→ecb_data 强制 --key）·**EMPTY-200 律**（无匹配答 200 零字节）·**DESCENDANTS 律**（references=descendants：RIR 514KB 而 EST/YC/CISS 22–23MB、10.5 万+码→只取 children、码表按维逐取）。Norges Bank：**FORMAT-PARAM 律**（format= 决定、Accept 被无视）·**STUB-CODELIST 律**·**VERSION 律**·**EMPTY-404 律**（空结果与未知流同 404→经目录分辨）。Treasury：**ENUMERATE-FIRST 律**（文档页是每页 10 行的客户端分页表，真实浏览器翻 19 页取 184 端点；凭记忆的机读地址全 404）·**ROOT 律**（基址 /services/api/fiscal_service，端点在路径里带版本）·**ONE-WALL 律**（一切无效请求同答 404+9 字节 Not Found）·**PAGE-CAP 律**（10,000）·**FILTER 律**（eq/gt/gte/lt/lte/in 可用；like/ilike/not:in 答 404）·**SILENT-BAD-DATE 律**（不可能日期答 200 零行）·**STRING-VALUE 律**。Statbel：**CATALOGUE-IS-THE-LINK 律**·**REGULAR-TURTLE 律**（标准库读取器+正则交叉核对）·**出口律**（连接重置骑出口不骑钟——直连 200 / 本机环境代理出口 0:6 同秒交错实测 2026-12-18，推翻 2026-12-17 草稿的「按时间窗」读法；详见 be_statbel.py docstring 与 tmp/so-03116/p7、p8）。**CALENDAR 律**（ECB/NB：期间校验须验日历——只验形状时 2026-13-40 直接上网，离线钉抓出）。`--sort=-record_date` 须连写。许可四家一手（ECB 免费复用附条件并回填 ecb_fx_rates / Norges Bank 注明来源不得改动 / Treasury 免费无限制可商用 / Statbel CC BY 4.0）。robots：ECB 通配符组只禁 Drupal 内部、/service/ 不禁（封禁的是具名爬虫 UA 组）；Norges Bank 通配符组 Allow: /；Treasury 与 doc.statbel.be 无 robots；statbel.fgov.be 为 Drupal 内部禁则。

### E50 面小节（0.3.116）：`be_statbel_datasets` / `ecb_data` / `ecb_dataflow` / `ecb_dataflows` / `no_norges_bank_data` / `no_norges_bank_dataflow` / `no_norges_bank_dataflows` / `us_treasury_data` / `us_treasury_tables`

九面各一小节的要点与可跑命令见上一节（E50 追记）与 mapping/economy.md 九卡；每面名即本节标题所列。

## E49 追记（0.3.115）：丹麦/爱尔兰统计局九面——DK StatBank API v1 + IE CSO PxStat（册772/778 的统计局门落码）

九面两个新 provider，keyless，两辖均在册（DK/IE 深化、39 辖守恒）。可跑命令：

- 命令：`agentdata economy dk_dst_data FOLK1A --value-codes OMRÅDE=000 --value-codes KØN=TOT --value-codes ALDER=IALT --value-codes CIVILSTAND=TOT --value-codes Tid=(-n+3)`
- 命令：`agentdata economy dk_dst_subjects --lang en --subject 3401`
- 命令：`agentdata economy dk_dst_tableinfo FOLK1A --lang en`
- 命令：`agentdata economy dk_dst_tables --lang en --subject 1`
- 命令：`agentdata economy ie_cso_collections 2026-12-01`
- 命令：`agentdata economy ie_cso_data --subject 79 --product FSA --table PFSA01 --query STATISTIC=PFSA01C01 --query "TLIST(A1)=2023,2024"`
- 命令：`agentdata economy ie_cso_metadata PFSA01`
- 命令：`agentdata economy ie_cso_subjects`
- 命令：`agentdata economy ie_cso_tables --subject 79 --product FSA`

律与实测口径（一手实测 2026-12-17，tmp/probe-statoffices-03115/）：见 mapping/economy.md 九卡与两 provider 模块
docstring。DK 侧：FLAT-VALUES（PxWebApi 嵌套 selection 形被逐键静默忽略按「未选值」拒 400）、EXPRESSION
（* (1) (-n+3) '>=A<=B' '*K1' sum(a;b)；from(1900) 答 EXTRACT-NOTFOUND 实测）、FORMAT VOCABULARY（合法集大小写
不敏感而 'JSON' 非法=400 REQUEST-MISSING；AREMOS 文档有探日 400 诚实记录）、CELL-CEILING（非流式 1,000,000 格、
FOLK1A 全通配 91,211,400 实测、超额 400 REQUEST-LIMIT 指名 bulk 流式出路）、SUPPRESSED-AS-LITERAL（无 status
通道、保密值=suppressedDataValue 字面 '0' 永不改读）、无单表 GET（/tables/{id} 段被忽略整目录回）、
PERIOD-SPELLING（目录 Q/K 按 lang、立方 Tid 码恒上游自形 2026K4）、DEFAULT-LANGUAGE DK 侧（无 lang 答丹麦语）、
坏 lang=上游 500 SYSTEM-100 面本地墙、tableinfo POST-only、contacts 联系人 PII 永不投影。IE 侧：JSON-RPC 错误走
HTTP 200（-32601/-32099 体携）、NAVIGATION-FILTER-IGNORED（ThmCode 被无视 2 vs 7 逐字节同答 sha 405e8236a9b0、
非数字 -32099）、COLLECTION-IS-DATED（ReadCollection/{since} 增量 12-01→263、12-16→28 vs 空参全量 13,329 立方
24.8MB；坏日期上游 500 'InternalServerError' 19B→--since 本地墙）、SILENT-EMPTY（坏值码 200 空抽取→面升 not_found）、
TWO-SHAPE（json-stat=1.x 包装 {"dataset":…}、json-stat2=2.0 array index——手册称 json-stat 是 2.0 实测翻案）、
格式令牌 CASE-SENSITIVE（'CSV' 400 'csv' 200——与丹麦相反；'jsonstat'/'json-stat-2' 非法）、GET≡POST 逐字节同答
恒 POST、CONTACT-STRIPPING（ReadMetadata extension.contact 携真人姓名邮箱电话 PFSA01 实测，永不投影）、未知
subject/product/表 404 'NotFound'（8 字节；12-16 的「解析失败」实为此 404）。许可：CC BY 4.0 双局 verbatim——
丹麦声明在 API 手册本页（api.statbank.dk，2026-12-17 起手册迁至 API 宿主自身；dst.dk 旧页 404，英文句存档
12-16）、爱尔兰在 Copyright Policy 页。robots：api.statbank.dk robots=API 自身 JSON 404 形（无 robots 文件）、
statbank.dk/www=HTML 壳；ws.cso.ie/www.cso.ie robots=HTML 错误页（无 robots）、data.cso.ie robots='User-agent: *
Allow: /' 明文全开。速率：两局都无公布上限——各 1 rps / burst 2（DK 抽取实测 2-13 秒、一次 34 秒；CSO 呼 1-5 秒）。

### E49 面小节（0.3.115）：`dk_dst_data` / `dk_dst_subjects` / `dk_dst_tableinfo` / `dk_dst_tables` / `ie_cso_collections` / `ie_cso_data` / `ie_cso_metadata` / `ie_cso_subjects` / `ie_cso_tables`

九面各一小节的要点与可跑命令见上一节（E49 追记）与 mapping/economy.md 九卡；每面名即本节标题所列。

## E48 追记（0.3.114）：PxWebApi v2 对——Statbank Norway + SCB Statistical Database（册771/772 的统计局四门，v2 lane）

八面两个新 provider，两家同一软件（PxTools/PxWebApi，apiVersion 2.3.2 双端实测 2026-12-17）。可跑命令：

- 命令：`agentdata economy no_ssb_tables --query "consumer price index" --page-size 5`
- 命令：`agentdata economy no_ssb_tables_metadata --id 14710 --values-limit 5`
- 命令：`agentdata economy no_ssb_tables_data --id 14710 --value-codes "ContentsCode=KpiIndMnd" --value-codes "Tid=top(12)"`
- 命令：`agentdata economy no_ssb_code_lists --id agg_KommFylker`
- 命令：`agentdata economy se_scb_tables --query "consumer price index" --page-size 5`
- 命令：`agentdata economy se_scb_tables_metadata --id TAB6596 --values-limit 5`
- 命令：`agentdata economy se_scb_tables_data --id TAB6596 --value-codes "ContentsCode=00000808,00000804" --value-codes "Tid=top(12)"`
- 命令：`agentdata economy se_scb_code_lists --id "vs_RegionLän07EjAggr"`

律与实测口径：见 mapping/economy.md 八卡与两 provider 模块 docstring（V2/HOST/ENGLISH-SUBSET/DEFAULT-LANGUAGE/MANDATORY-VARIABLE/EXPRESSION/LONG-URL/CELL-CEILING/400-NOT-FOUND/500-NOT-FOUND/STATUS-NOT-VALUE/CONTACT-STRIPPING/NON-ASCII-LIST-ID）。许可双 CC BY 4.0。探针 tmp/probe-statoffices-03114/（2026-12-17）。

### E48 面小节（0.3.114）：`no_ssb_code_lists` / `no_ssb_tables` / `no_ssb_tables_data` / `no_ssb_tables_metadata` / `se_scb_code_lists` / `se_scb_tables` / `se_scb_tables_data` / `se_scb_tables_metadata`

八面各一小节的要点与可跑命令见上一节（E48 追记）与 mapping/economy.md 八卡；每面名即本节标题所列。

> 0.3.124 E58（2026-12-25）：O*NET 职业库单面（`us_onet_database`，0.3.120）、ESCO 批量五面（`eu_esco_bundle` / `eu_esco_occupations` / `eu_esco_skills` / `eu_esco_occupation_skills` / `eu_esco_table`，0.3.122）与 France compétences 认证名录双面（`fr_rncp_certifications` / `fr_rs_records`，0.3.123）随 **training 立本地域**迁出 economy（66→57 面）——面节逐字迁 [training-thirdparty-api-design.md](training-thirdparty-api-design.md) §3–§4，命令前缀 `economy` → `training`，面名/参数/jurisdiction 零改。
