# transportation 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`）。本文自立册即 Python 单栈口径，无 Node 历史层。

> domain: transportation · 立册 2026-11-11（0.3.54 立域批——第九域，用户裁定 A「随 0.3.54 立轴+搬迁+CCAR 入新域，一次切干净」）· 姐妹册：[transportation.md](transportation.md)（域主档/立轴对辩/覆盖矩阵）/ [api.md](api.md)（对外契约总纲）
> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/transportation/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。

## 1. 定位与边界

- 本域=**运输器物与运营人的安全/合规事实层**（航空/公路/铁路/海事四子线）——完整定位、门槛对辩、覆盖矩阵与 raw 批线规划见 [transportation.md](transportation.md) §0-§3，此处不重复。
- 域归属律（0.3.54 立轴裁定）：海事安全监督（Paris MoU）、运输合规名单（EUASL）、承运人/器物册（FMCSA/CCAR）归本域；**机主/运营人是属性边不是合并键**（器物标识绝不作企业合并键）。排放叙事（MRV 碳强度）由 esg 引用本域面——thetis_mrv 的**面**在本域（数据集坐标），叙事引用留 esg。
- 选型判据沿用 company 册五问+keyless-only 硬门（2026-10-19 裁定：要注册账号/key 的源不进路线）。

## 2. 立域迁移记录（0.3.54，七面零改名）

| 面 | 原域/上线批次 | 迁域依据 |
|---|---|---|
| `thetis_mrv_datasets` | esg 0.3.5 | 船舶排放申报件目录=运输器物册坐标面；版本账 0.3.22 行已自认 "transport compliance" |
| `paris_mou_detentions` / `paris_mou_bans` / `paris_mou_low_performance_companies` / `paris_mou_inspections` | esg 0.3.5 | 港国安全监督=器物安全事实层，本就不是环境 |
| `euasl_datasets` | esg 0.3.22 | EU 航空安全禁飞名单——立面上线时即标注 "transport compliance euasl_datasets" |
| `us_fmcsa_carriers` | company 0.3.51 | USDOT 号语义=运营人册，随域走（company 55→54） |

> 命令前缀随域改（`esg paris_mou_bans` → `transportation paris_mou_bans`，`agentdata` 头不动），面名/参数/jurisdiction 零改动；esg 13→7（回归 E+S 本义）、company 55→54。域守卫在**调用时**触发（MRO 把所有 Faces 类混入每个域对象——错域调用 usage_error 点名正确域）。

## 3. 迁入面真机用例（原发记录随面迁册，实测日期戳保留；命令前缀已改 transportation）

### 3.1 0.3.5 五面（原 esg 册 §11，2026-10-29 逐面一发）

> 口径：每面一发即录，命令可直接复制；`result` 与 `query.upstream` 均为当次实发/实回值。
> 港国排放/监督轴：THETIS-MRV（EU 法定航运排放申报）+ Paris MoU（大西洋港监）——东京 MoU 走批线（SaveDetList 慢服务器+bulk 件形），域面不立。〔0.3.22 更正：非慢服务器——**字节墙**，三预算流停一律 ~48.8KB，SDK 面定谳出局见 esg 册 §5；批线亦未解。〕

#### `thetis_mrv_datasets` — THETIS-MRV 排放申报批量件目录
- 命令：`agentdata transportation thetis_mrv_datasets`
- 参数：**无**（上游零参——reporting-periods×downloadable-files 两发合成，客户端自筛 rows）。
- 返回（2026-10-29 实测）：`result={rows:[{reporting_period:2025, version:76, generation_date:"29-10-2026 05:27:07", file_name:"2025-v76-29102026-EU MRV Publication of information", download_path:"/api/public-emission-report/reporting-period-document/binary/2025/76"}…×8 按 reporting_period 倒序], count:8, reporting_periods:[2025…2018]}`。
- 坑：**版本账本滚动跳变**（2025 件 10-20 探针 v76、2024 件已 v254——收割按 downloadable-files 清单对账勿猜文件名）；ExtJS 壳 app.json→9.5MB app.js 逆向出土 19 端点；XLSX 下载径 Range 被无视（200 全量）；schema 逐年级进（2024 前无 CH₄/N₂O 列）；**下载坐标面——文件本体走批线**。

#### `paris_mou_detentions` — Paris MoU 当前滞留船快照
- 命令：`agentdata transportation paris_mou_detentions`
- 参数：**无**（当日快照整发）。
- 返回（2026-10-29 实测）：`result={rows:[{id:7589901219, imo_number:"9404431", ship_name:"SANTOS TRADER", ship_type:"Bulk carrier", flag_code:"MH", detention_date:"29/10/2026", detention_port:"Brake", detention_country_code:"DE", reporting_authority:"Germany"}…×53], count:53}`。
- 坑：数据正门=EMSA portlet `portal.emsa.europa.eu/o/portlet-public/rest/*`（parismou.org 本站 iframe 壳勿探）；现行态当日滚动（10-20 探针 48 行→10-29 53 行）；历史滞留走 inspections 窗检索。

#### `paris_mou_bans` — Paris MoU 禁令船名单
- 命令：`agentdata transportation paris_mou_bans`
- 参数：**无**（禁令名单整发）。
- 返回（2026-10-29 实测）：`result={rows:[{imo_number:"9418286", ship_name:"SELAM", flag_code:"KN", ban_date:"10/09/2026", ban_occurrence:"…", ban_order_status:"…", ban_reason:"…", minimum_duration:…, banning_authority:"Italy", company_imo_number:"5322090", company_name:"Unimarin Denizcilik", company_country_code:"TR", …}…×486], count:486}`——310/486 行带公司 IMO 号。
- 坑：~1MB 整发默认 20s **读超时**（op 钉 timeout 45s）；**ismCompany 内嵌拍扁=船×管理公司官方边**——公司键可比对航运公司档（比 Tokyo MoU 仅公司名强）。

#### `paris_mou_low_performance_companies` — Paris MoU 低表现 ISM 公司名单
- 命令：`agentdata transportation paris_mou_low_performance_companies`
- 参数：**无**（滚动 6 月窗名单整发）。
- 返回（2026-10-29 实测）：`result={rows:[{imo_number:"0052193", name:"Apeejay Shipping Ltd", address:"Apeejay House, 15, Park Street", city:"Kolkata", country_code:"IN", performance:"LOW", effect_date:"08/10/2012", status:"ACTIVE"}…×65], count:65}`——25 国/地区。
- 坑：**100% 带 IMO 公司号**（零填充 7 位串原样保——别 int 化丢前导零）；performance LOW 为主混少量 MEDIUM；公司风险属性名单非公司主档。

#### `paris_mou_inspections` — Paris MoU 历史检查流窗检索
- 命令：`agentdata transportation paris_mou_inspections --period-min 01/12/2025 --period-max 31/12/2025 --ism-company-imo-number 0052193`
- 参数：`--period-min`/`--period-max`（**dd/mm/yyyy 严格日/月/年序**，必填；窗≤3 年本地墙）/ `--psc-inspection-regime`（默认 1=PSC；**0.3.20 实测唯一活值——非 1 本地墙拒**：0→200 毒空 total=0、2→HTTP 500）/ `--page`/`--start`/`--limit`（翻页；limit 礼貌档 500——**0.3.20 翻案：上游 1000 全量兑现**，500 是本地礼貌档非上游墙）/ `--ism-company-name`/`--ism-company-imo-number`（按公司直查；IMO 号零填充/非填充两形均收——0052193/52193 皆 total=1，透传不规范化）。
- 返回（2026-10-29 实测）：`result={rows:[{id:…, imo_number:"9361196", ship_name:"APJ PRIYA 2", inspection_date:"22/12/2025", member_state:"Croatia", port_name:"Ploce", ndeficiencies:0, …}×1], count:1, total:1, resume:{ships:1, inspections:1, detentions:0, ism_deficiencies:0, …}, paging:{page:1, start:0, limit:50}}`——窗 10 月+同公司过滤实测 0 行（检查在 12 月）=合法空两态齐验。
- 坑：**form-encoded 体——JSON 体被上游静默丢弃=200 整窗 0 行毒账**（transport 扩⑦ `urlencoded` 通道首用）；**page 是翻页开关**——不带则上游无视 limit 整窗倾倒（实测 limit=25 回 1,202 行），面层恒发 page；dd/mm/yyyy 错序/超 3 年窗上游静默空回（本地先拒）；`id` 键接 `getInspectionDetail?inspectionId=` 逐检全档（含 shipCharterers/证书族——二期候选面）。

### 3.2 0.3.22 一面（原 esg 册 §12，2026-11-02 一发）

#### `euasl_datasets` — EU 航空安全禁飞名单官方下载目录
- 命令：`agentdata transportation euasl_datasets`
- 参数：**无**（上游零参——下载目录整发 25 件，客户端取 `master` 机读主件）。
- 返回（2026-11-02 真机 `--no-cache`，observed_at 2026-11-02T07:44:03.071Z）：`result={rows:[{document_id:"67b75752-d144-4366-9f4a-c04157840211", language:"en", file_name:"air-safety-list.xlsx", format:"xlsx", download_path:"/document/download/67b75752-d144-4366-9f4a-c04157840211_en?filename=air-safety-list.xlsx"}, {document_id:"3195fabb-7575-4db9-85b9-ec5a77b481aa", language:"bg", file_name:"air-safety-list_bg.pdf", format:"pdf", download_path:"…_bg?filename=air-safety-list_bg.pdf"}…×25 按 xlsx 先、语言码升序], count:25, master:{file_name:"air-safety-list.xlsx", download_path:"…67b75752…_en?filename=air-safety-list.xlsx"}}`——1 件 XLSX 主件（uuid 67b75752…）+ 24 语言 PDF（uuid 3195fabb…，含 en；hr 版文件名带 `_2`）。
- 坑：**uuid 随每次再公布轮换**（发布时内容 id 非稳定键——收割按本面清单对账勿猜文件名）；href tail 带 `?filename=…` query——解析须先拆 query 再拆语言（否则 en 行 language 吞 query、hr 行被 `_2` 毒化拆出 "2.pdf"）；语言 token=路径尾段 ISO-639-1 码；**二进制墙——xlsx 本体走批线**（SDK JSON-only transport 会毁体）；零链接回=异常态非合法空（页结构变即上游病，faces 层 abnormal 处理）。

### 3.3 0.3.51 一面（原 company 册 §4.33，2026-11-09 上线）

#### `us_fmcsa_carriers` — FMCSA Company Census 全史册（辖域 US；data.transportation.gov az4n-8mr2，**4,528,322 行全史**（2026-11-09 $select=count(\*) 活算），TTL 7d）

| 判读点 | 裁定 | 证据级 |
|---|---|---|
| 册性质 | ✅ **全史册非在册**——4,528,322 行（研究探针 2026-10 计 4,526,044，月增 ~2.3k）；审计 ~400k 估计是 active 面，差一个量级 | B（count 活算） |
| 行键 | ✅ dot_number=**硬键**（CSA/SMS join 键，'963305' 精确活证）；**dun_bradstreet_no=稀有官方 DUNS 跨键**（"0" 哨兵值在案——行 verbatim 照录、证据引语抑制） | B（活行实测） |
| null 省略 | ✅ **53 键逐行变形**——catalog 自称 ~58 视图列，Socrata 逐行省 null 字段；未评级行缺 safety_rating/safety_rating_date（view 里有、set 才现）；勿按固定列集断言 | B（全行实测） |
| 双址块 | ✅ phy_\*（CO 街址 338 OAK ST SALIDA）vs carrier_mailing_\*（OH 邮址 3110 KETTERING BLVD DAYTON）——实体地址与邮件地址分立 | B（活行实测） |
| 人员列 | ✅ company_officer_1/2 verbatim 照录（公共登记先例——nzco 董事同法；无生日/证件号列） | B |
| 车队谱 | ✅ truck_units/power_units/bus_units 三件+mcs150_mileage(year)+hm_ind 危险品旗+crgo_\* 货类旗族（crgo_cargoothr 双 o 拼写照录）+classdef（PRIVATE PROPERTY）+fleetsize | B |
| walk-away | ✅ 兄弟集 **4a2k-zf79（Motor Carrier Registrations-Census Files）=403 死单集勿走**——az4n 才是活集；SMS Input kjg3-diqy（2,132,868×41 同 DOT 键）是输入面另案不立面 | B（探针实证） |
| 通道 | ✅ 无基滤——$where 给则原文发、不给则参缺席（tx_tdlr 契约）；确定性形式 dot_number='963305' 精确+upper(legal_name) like '%SCHNEIDER%' 3 行活证；1/2 保守匿名档 | B |

命令面：

```bash
agentdata transportation us_fmcsa_carriers --where "dot_number='963305'" --limit 5
```

## 4. 0.3.54 新面真机用例（2026-11-11，CA TC CCAR 双面一发）

> CA Transport Canada 民用航空器登记册（Canadian Civil Aircraft Register，门户自家代号 CCARCS-RIACC），wwwapps.tc.gc.ca WebForms 应用，keyless 无门无 WAF；探针 tmp/probe-ca-ccar/（2026-11-10）。辖域 CA（jurisdiction 章每发盖）。

#### `ca_ccar_search` — CCAR 册内检索（辖域 CA；五槽 contains；TTL 6h）
- 命令：`agentdata transportation ca_ccar_search --owner "AIR CANADA" --limit 3`
- 参数：`--common-name`/`--model-name`/`--serial-number`/`--owner`/`--mark` 五槽全可选（**至少一槽本地墙**——空查询会拖整册）/ `--limit`（1-500 本地礼貌帽，默认 200）。
- 返回（2026-11-11 真机 `--no-cache`，observed_at 2026-11-11T03:03:16.704Z）：`result={rows:[{adet_id:"538042", mark:"C-FCEU", common_name:"Airbus", model_name:"A321-211", serial_number:"5808", owner:"Air Canada", owner_registered_since:"2023-10-23"}, …×3], total_matched:269, limit_applied:3, params:{owner:"AIR CANADA"}, upstream_params:{cn:"||", mn:"||", sn:"||", on:"|AIR CANADA|", m:"||", rfr:"RchSimp.aspx", print:"y"}}`——`query.upstream` 挂 pipe-wrapped 线真形（重放直用）；`params` 为逻辑条件回显（snake 键、未管道化）。
- 坑：**POST 表单 302 到无状态 GET**（RchSimpRes.aspx 管道包裹五槽——ViewState/cookie 全不需要，探针三跳实测后定谳裸 GET 直发）；**print=y 一页全量**（269 行/365KB AIR CANADA 实测；交互页 10/页无翻页链——无翻页协议，total_matched 恒真值，行由本地 limit 帽截）；**contains 匹配大小写敏感**（2026-11-11 真机双发定谳：owner="Air Canada" 0 行 / "AIR CANADA" 269 行——册存显示形原样子串匹配，查询用大写形）；adet_id 是接 aircraft 面的 join 键（来自结果行，勿猜——~50 万 id 空间有洞）。

#### `ca_ccar_aircraft` — CCAR 单机档案四块展平（辖域 CA；ADet.aspx?id=；TTL 6h）
- 命令：`agentdata transportation ca_ccar_aircraft --id 538042`
- 参数：`--id`（ADet 数字 id，必填——**非数字本地墙拒**；id 来自 search 行 adet_id，非 mark）。
- 返回（2026-11-11 真机 `--no-cache`，observed_at 2026-11-11T03:03:28.033Z）：`result={aircraft:{mark:"C-FCEU", common_name:"Airbus", model_name:"A321-211", serial_number:"5808", eligibility_basis:"CAR Standard 507.02, 507.03 - Type Certificate - A166", category:"Aeroplane", engine:"2, Turbo Fan", max_take_off_weight:"93000 kg", address_24bit:"Bin=110000000000010111000101, Octal=60002705, Hex=C005C5", regional_office:"Dorval", year_imported:"2023", base_of_operations:"CYUL, Quebec, CANADA", manufacturer:"AIRBUS S.A.S.", country_of_manufacture:"FRANCE", year_of_manufacture:"2013", type_of_registration:"Commercial", owner_registered_since:"2023-10-23", latest_certificate_issued:"2025-02-12", owner_name:"Air Canada", owner_address:"7373 de la Côte-Vertu Blvd.", owner_city:"Saint-Laurent", owner_postal_code:"H4S 1Z3", owner_country:"CANADA", extra_fields:{province_territory_state:"Quebec", region:"Quebec", mail_recipient:"Yes"}}, params:{adet_id:"538042"}}`。
- 坑：**四块合一**（aircraft/manufacturer/registration/registered owner 四 `<h2>` 块展平一 dict）；**未映射标签不丢**——snake_case 挂 `extra_fields`（Mail Recipient→mail_recipient 实证）；**owner_registered_since 是 ISO 形**（2023-10-23——与 search 行同源）；自然人机主名/址 verbatim 照录（us_fmcsa company_officer_1/2 公开册先例；raw 批线入批时另剥联系方式=域红线）；not-found=**legal empty**（aircraft None + reason "legal empty"——id 空间有洞，never guess）。

## 5. 0.3.103 新面真机用例（批 E37，2026-12-09 十三面一发；探针 tmp/probe-transport-03101/）

道路基础设施轴七源十三面（tfl ×3 + fi_digitraffic 三 vhost ×5 + nl_ndw + ca_drivebc ×2 + us_dot ×2；
409→422 面、236→243 源、transportation 9→22；39 辖不动——FI 深化 2→7、NL 7→8）。
**本批最重裁定=许可门控 HOLD 出局第一例**：OpenSky states REST 探针全绿（keyless/bbox 参/17 字段
位形行）但归档条款逐字「营利实体（含政府与军工承包商）任何用途需书面许可」（opensky-network.org/
about/terms-of-use，Wayback 2026-11-10 快照；活 HTML 面本出口全 403 而 API 本体 200——**Wayback
快照=条款取证正门**）——商业 SDK 不可包商用受限面：无模块、无面、无登记行（册 766「非商用边界落
前核」悬置落锤为负）。**transport 扩⑬=gzip 响应解码**：tie/meri/rata `Accept-Encoding: identity`
→406 全站（70B 挡板实测）——gzip 是唯一被收契约；请求侧 ext 8b op 头（`Accept-Encoding: gzip` +
`Digitraffic-User: agentdata` 自报配额律——该头抬匿名 60/min/IP 基线；weathercam 门拒 Authorization
400 → keyless 亦唯一模式），响应侧按 `Content-Encoding` 头 + `1f 8b` 魔数解压（明文逐字节直过）。
**SUNSET 律**：weather v1 全族（stations、stations/data、forecast-sections 43.7MB）每答带
`deprecation: true` + `sunset: Tue, 13 Apr 2027` 且无后继文档——fi_digitraffic_road_weather 随
ext 11 resp_headers 把双键投影进信封自文档退役（**HTTP/1.1 头 Title-Case 实锤**——`Deprecation`/
`Sunset` 大写起、探针存档小写系 HTTP/2 形→小写化查）；复探触发=sunset 日或后继公告；roadworks 不带。

### 5.1 tfl ×3（api.tfl.gov.uk，keyless 匿名；OGL v2.0——TfL 自家 policy 页链接 nationalarchives OGL 逐字，活页对非浏览器 agent 是 JS 壳、证据走 Wayback 2026-09-24 全渲染）

#### `tfl_line_routes`
- 命令：`agentdata transportation tfl_line_routes --modes tube,dlr`
- 实测（2026-12-09）：12 线（tube 9 + dlr 8 交集去重后 12 对象）；Bakerloo 2 区段（Harrow & Wealdstone — Elephant & Castle inbound）；bus 单模式 ~0.9MB（op 钉 timeout 120s）。
- 律：**模式词表律**——/Line/Meta/Modes 18 值闭集本地墙（bus/cable-car/coach/cycle/cycle-hire/dlr/elizabeth-line/interchange-keep-sitting/interchange-secure/national-rail/overground/replacement-bus/river-bus/river-tour/taxi/tram/tube/walking；未知 token 上游静默零行，本地墙点名词表；大小写归一）；**$TYPE 多态律**——每行 `$type` 自报 `Tfl.Api.Presentation.Entities.Line`；TTL 12h=上游 cache-control max-age=43200。

#### `tfl_road_status`
- 命令：`agentdata transportation tfl_road_status`
- 实测：24 路廊（A1 [Good: No Exceptional Delays]…）；零参一发。
- 律：TTL 5min=上游 max-age=150（最短 TTL 档——2.5 分钟新鲜度契约）；$type 自报 RoadCorridor。

#### `tfl_stop_point_search`
- 命令：`agentdata transportation tfl_stop_point_search --query Waterloo`
- 实测：total=10（Waterloo Underground Station icsId 1000254 首）；**零命中=合法空**（Bourton total=0——非每个英国地名都是 TfL 站）。
- 律：上游 max-age=302400=3.5d、SDK TTL 12h 从保守。

### 5.2 fi_digitraffic ×5（tie/meri/rata.digitraffic.fi 三 vhost；CC BY 4.0——tie 条款页逐字 "license CC 4.0 BY"）

#### `fi_digitraffic_roadworks`
- 命令：`agentdata transportation fi_digitraffic_roadworks --limit 5`
- 实测：323 features/3.9MB（GUID50474565 v1 [ROADWORK] 首）；`dataUpdatedTime` 随信封。
- 律：**本地切片**——limit/offset 永不上送（上游零翻页参，一发全量信封帽 500）；无 deprecation 头。

#### `fi_digitraffic_road_weather`
- 命令：`agentdata transportation fi_digitraffic_road_weather --limit 5`
- 实测：533 站/7.1MB；station 1001 sensorValues ILMA=-2.9°C/TIE1 路温；sunset/deprecation 双键随信封（见 §5 SUNSET 律）。
- 律：sensorValues[] name=芬语传感器词表（ILMA 气温/TIE1 路温…）value/unit/measuredTime 照录。

#### `fi_digitraffic_marine_vessels`
- 命令：`agentdata transportation fi_digitraffic_marine_vessels --limit 5`
- 实测：790 艘/256KB（SKIF mmsi 273319230 imo 9365271 dest USTLUGA 首）。
- 律：mmsi 硬键 + **imo 跨键**（船册宇宙 join 键，可空——首 50 仅 5 带）；referencePointA-D 船形参照点照录；TTL 7d。

#### `fi_digitraffic_marine_locations`
- 命令：`agentdata transportation fi_digitraffic_marine_locations --limit 5`
- 实测：845 features/351KB。
- 律：**mmsi 在 feature 级**（非 properties 内）；properties sog/cog/navStat/heading；join 船册走 mmsi；活态 TTL 5min。

#### `fi_digitraffic_rail_locations`
- 命令：`agentdata transportation fi_digitraffic_rail_locations --limit 5`
- 实测：154 列/30KB（train 1 dep 2026-12-09 @ [28.896, 61.255] 133 km/h 首）。
- 律：**日期路径律**——rata 日期走 PATH（`/api/v1/trains/{departure_date}`=17.7MB/日批线域不立面）、`?format=json`→400 UNKNOWN_PARAMETER 上游自述→裸调=契约；trainNumber+departureDate 复合键；TTL 5min。

### 5.3 nl_ndw ×1（opendata.ndw.nu；CC0 1.0 最强档——docs.ndw.nu gebruiksvoorwaarden 逐字 2026-10-23 版）

#### `nl_ndw_opendata_index`
- 命令：`agentdata transportation nl_ndw_opendata_index --limit 5`
- 实测：31 数据集文件（actueel_beeld.xml.gz 首；18KB autoindex）。
- 律：**autoindex 律**——文件行=相对 href；绝对链=页面导航滤除；`?C=N;O=D` 排序头滤除；accept:'text' op 文本过 channel、模块侧正则解析；本体（DATEX II/geojson.gz）=批管线域本面给坐标（euasl_datasets 姿）。

### 5.4 ca_drivebc ×2（api.open511.gov.bc.ca；OGL-BC——/help 自报逐字+licence_url 字段=最强证据档）

#### `ca_drivebc_events`
- 命令：`agentdata transportation ca_drivebc_events --limit 5`
- 实测：CONSTRUCTION [ACTIVE] severity MAJOR roads Highway 3 首；offset=50&limit=50 → 50 行+`pagination.previous_url`。
- 律：**上游翻页律**——limit/offset 上送（/help 逐字「maximum request limit of 500」）与 digitraffic 本地切片互为镜像；**无 .json 后缀律**（`/events.json`→404）；`+linear_reference_km`/`+ivr_message` `+` 前缀扩展键照录；roads[] 是 dict 数组（name 取 name 键）；TTL 30min。

#### `ca_drivebc_areas`
- 命令：`agentdata transportation ca_drivebc_areas`
- 实测：11 区域（Lower Mainland District id drivebc.ca/1 首）。
- 律：id=events `--area` 滤值词表；TTL 7d。

### 5.5 us_dot ×2（data.transportation.gov Socrata；robots Crawl-delay: 1→0.5 rps 严档；**逐数据集许可位**——登记行不设统一 license 键，证据随 catalog 行照录）

#### `us_dot_catalog`
- 命令：`agentdata transportation us_dot_catalog --q railroads --limit 5`
- 实测：resultSetSize=488；首行=Railroads [d7wd-g9jm] @ **datahub.austintexas.gov**。
- 律：**联邦目录律**——检索横跨全 Socrata 网络（首行=Austin 数据集实证）、`domains` 参=死参恒 0 行→域过滤只能本地后滤 metadata.domain 永不上送；resource.id=4x4 接 us_dot_resource_rows、resource.attribution=逐数据集许可证据位；q 必填、帽 100=行重。

#### `us_dot_resource_rows`
- 命令：`agentdata transportation us_dot_resource_rows --id az4n-8mr2 --where "dot_number='963305'"`
- 实测：1 行（WINSUPPLY SALIDA CO，53 键 null 省略形）。
- 律：4x4 走路径段；`$where` 原文 SoQL verbatim（us_fmcsa 同契约泛化）；无 total 回显不伪造（计数走 `$select=count(*)` 同门）；**外域 4x4=合法空**（各 host 只伺自家集）。

命令面（五巷速查）：

```bash
agentdata transportation tfl_road_status
agentdata transportation fi_digitraffic_road_weather --limit 3
agentdata transportation nl_ndw_opendata_index --limit 5
agentdata transportation ca_drivebc_events --limit 5
agentdata transportation us_dot_catalog --q railroads --limit 5
```

## 6. 0.3.107 新面真机用例（批 E41，2026-12-11 双面；册 785 NDW API 族纵深；探针 tmp/probe-transport-03107/）

两枚都挂在既有 provider `nl_ndw` 上——三个 ndw.nu 主机（opendata/data/dexter）一个运营方一个礼貌桶（gb-lse 三主机先例）；新 op 用绝对路径。

**人用 API 例外律第二例（排放区）**：data.ndw.nu/robots.txt 逐字 `User-agent: *` / `Disallow: /`（26B；
probe1 先读存档 robots_data_ndw_nu.body——该主机 301 到 Azure static app，两处 robots 同文）。收录三件套：
①robots 原文；②文档化 REST=docs.ndw.nu/data-uitwisseling/interface-beschrijvingen/emissiezones-api/
（122,452B 存档）逐字给出 data.ndw.nu/api/rest/static-road-data/emission-zones/v1/map；③许可=NDW
gebruiksvoorwaarden 逐字「…aangeboden onder de Creative Commons Zero (CC0 1.0) licentie」。SDK 只调
文档化端点、不做网页遍历。

**同域双层许可律（自行车 GIS）**：域级 CC0 之外，licenseCategory 逐行自带——'pddl' 8,192 行 + 'PDDL'
4,114 行（大小写上游不一）+ 自由文本 'Open teldata fiets' 1 行：非闭集，`--license-category` 是大小写
不敏精确匹配；两层都写进登记行与信封（复用前看该行 license_category）。

**翻正册子的实测**：①册 785 记排放区 112KB、自行车 514KB——12-11 活取为 361,688B 与 5,392,832B（路权
方持续接入，自行车十倍）；②Dexter 的 robots.txt 回 Angular 应用壳（29,511B HTML，title「NDW Dexter」）
=无 robots 文件——robots 判定看回体不是状态码；③自行车 spec 顶层 `security: BearerAuth`，但
`/gis/bicycle-data/complete/v1` 实测 keyless 200、兄弟 explore/prefix/geo 401——快照按公开态收，被门
查询族不碰（keyless-only）；④两门 ?bogus=1 均逐字节同答=上游零滤，全部筛选本地做。

#### `nl_ndw_emission_zones`
- 命令：`agentdata transportation nl_ndw_emission_zones --county almere`
- 实测：42 区（零排放 29 / 环境区 13；DEFINITIVE 38 / PLANNED 4——PLANNED validFrom 到 2030）；
  county=almere→3（Almere Haven/Buiten/Stad，regulation gmb-2026-306319）；`--status PLANNED`→4；
  行带 county 卡 {code,gmCode,name,localName}、EURO 豁免 [{vehicleType,classification}]、
  taxiMaxRegistrationYear（1 行 1970）、urlForInformation（市政信息页）与 Polygon/MultiPolygon 几何
  （单区至 43K 字符）；validTo 2999-01-01 = 开放期哨兵。

#### `nl_ndw_fiets_gis`
- 命令：`agentdata transportation nl_ndw_fiets_gis --authority PGL08 --limit 3`
- 实测：12,307 个 Point（id PGL08_EDE_182 形全库唯一；authority 32 名 / 55 id；PERMANENT 7,291 /
  PERIODIC 5,016；equipmentType 荷兰词 lus/Drukknop/Koplus/telslang/radar/lidar…；bearing 0-359）；
  authority=PGL08→1,142；q=Bennekom→31；license_category 全库计数 pddl 8,192 / PDDL 4,114 /
  Open teldata fiets 1（大小写原样保留）。

命令面（两巷速查）：

```bash
agentdata transportation nl_ndw_emission_zones --county almere
agentdata transportation nl_ndw_fiets_gis --authority PGL08 --limit 3
```

## 7. 0.3.118 E52 NHTSA vPIC 四面（2026-12-18 首探 / 12-21 复测；E51 短名单幸存者；探针 tmp/probe-us-03118/）

新 provider `us_nhtsa`（vpic.nhtsa.dot.gov/api/vehicles；keyless；1 rps / burst 2 / 并发 1；U.S. Department of Transportation）。
transportation 24 → 28。许可 `public-domain`：NHTSA Terms of Use `www.nhtsa.gov/node/32151`（`www.nhtsa.gov/terms` 是 404 页——
条款页在 Web Policies & Notices 链到的 /node/32151；存档 arch/p3_nhtsa_terms_of_use.bin）OWNERSHIP 节 verbatim：
"Information presented on this web site is considered public information and may be distributed or copied."

### 7.1 `us_nhtsa_vin_decode` — 单 VIN 154 变量解码卡（0.3.118 生而平铺）
- 命令：`agentdata transportation us_nhtsa_vin_decode --vin 1FTFW1ET5DFC10212`
- 参数：`--vin`（必填；本地墙 11-17 字符、无 I/O/Q、大写归一——上游对 `abc` 也答 200 卡，形状先拦）；`--extended`（换 DecodeVinValuesExtended 巷）
- 返回：`result={id, vin, decoded_clean, note, row{vin, decoded_clean, error_text, additional_error_text, error_codes, make, model, model_year, card{154 键}}, params}`
- 律：**DECODE-NEVER-FAILS 律**（HTTP 200 不等于 clean：Tesla `5YJ3E1EA7MF123456` 校验位错 → ErrorCode `1`、clean 的 Ford `1FTFW1ET5DFC10212` → `0`、形状合法字符非法的 `AAAAAAAAAAAAA` → `6,7,400`；判定在 `ErrorText` 以 `0 -` 开头，`error_codes` 照录上游 `ErrorCode`）·**MISSING-IS-UNKNOWN 律**（上游 Message 原文：missing value 应解为 NHTSA 无此变量数据、NOT 无此配置——随信封 `note`）·**154-VARIABLE 律**（两巷皆 154 键，空串→null；Tesla 69 非空、Ford 41 非空）·**THREE-FIELD 律**（`--extended` 同 154 键、只多填 `NCSABodyType`/`NCSAMake`/`NCSAModel`：Ford「Light Pickup / Ford / F-Series pickup」41→44，Tesla「4-door sedan, hardtop / Other Domestic Manufacturers / Tesla」69→72；同车对比实测——首稿的「多 72 个 ADAS 变量」是拿两辆不同车对比的假象，已废）·**FORMAT-REQUIRED 律**（无 `format=json` 答 `application/xml`，4,396 / 4,459 B）·clean 不等于无保留（两辆 clean 车都带 AdditionalErrorText「The Model Year decoded for this VIN may be incorrect…」——面 reason 以 `caveat:` 照带）

### 7.2 `us_nhtsa_makes` — 品牌注册簿（0.3.118 生而平铺）
- 命令：`agentdata transportation us_nhtsa_makes`
- 参数：`--vehicle-type`（可选；上游词表如 `car`=Passenger Car → 195 个 make；省略=GetAllMakes 全册 12,491）
- 返回：`result={total, count, vehicle_type, rows[{make_id, make_name[, vehicle_type_id, vehicle_type_name]}], params}`
- 律：**TWO-SHAPE 律**（GetAllMakes 答 `Make_ID`/`Make_Name`，GetMakesForVehicleType 答 `MakeId`/`MakeName`/`VehicleTypeId`/`VehicleTypeName` → 统一归一到 `make_id`/`make_name`，其余照录 snake_case）·**ZERO-IS-200 律**（`GetMakesForVehicleType/zzqqxxbogus` → 200 `{"Count":0,…,"Results":[]}` 合法空答；车型词表没有应答的枚举巷）·**CONTAINS-MATCH 律**（车型巷是子串匹配，非精确）

### 7.3 `us_nhtsa_models` — 按品牌名查车型（0.3.118 生而平铺）
- 命令：`agentdata transportation us_nhtsa_models --make Honda`
- 参数：`--make`（必填；名称子串、大小写不敏感——`honda` 与 `HONDA` 的 Results 逐项相同）
- 返回：`result={total, count, make_names[], rows[{make_id, make_name, model_id, model_name}], params}`
- 律：**CONTAINS-MATCH 律**（不是精确查：Honda 答 362 行横跨两个在册 make——`Honda`（Make_ID 474，361 行）+ `Sundiro  Honda Motorcycle Co. Ltd`（Make_ID 7351，1 行 `A1`）；Toyota 58 行；`make_names` 回报命中的 make 集）·**ZERO-IS-200 律**

### 7.4 `us_nhtsa_manufacturer_details` — 制造商检索（0.3.118 生而平铺）
- 命令：`agentdata transportation us_nhtsa_manufacturer_details --name TOYOTA`
- 参数：`--name`（必填；名称片段——**CONTAINS-MATCH 律**：`TOYOTA` 答 15 行含 `MAZDA TOYOTA MANUFACTURING, USA, INC.`）
- 返回：`result={total, count, rows[{mfr_id, mfr_common_name, mfr_name, dbas, address, country, contact_email, contact_phone, contact_fax, principal, principal_position, manufacturer_types[], vehicle_types[], equipment_items[], other_details, primary_product, last_updated}], params}`
- 口径：在册联系方式与负责人**照录**（公开册先例：us_fmcsa 的 company_officer_1/2 与 email_address 同属运输部企业登记册）；**不投影** `SubmittedName`/`SubmittedOn`/`SubmittedPosition`（提交记录者）；`address` 以**单空格**拼（Address2 缺失不开口——首稿拼出双空格，已修）

### 7.5 全 provider 律与端点枚举
- **DOCS-PAGE-GONE 律**：`/docs` 302 死循环（真 Chrome 也打不开）——18 个候选拼写活体枚举（arch/p3_enum_*.bin）：13 应答、5 个 404（404 体点名后端 `backend-vpic-api.nhtsa.dot.gov`，架构名不触）
- **应答而未包的七巷（后续深化批候选）**：`DecodeVin/{vin}`（长格式 141 行 Value/Variable）、`DecodeWMI/{wmi}`、`GetWMIsForManufacturer/{name}`（34 行）、`GetMakeForManufacturer/{name}`（21 行，厂商→品牌连接巷）、`GetModelsForMakeId/{id}`、`GetVehicleVariableList`（145 变量词典）、`GetVehicleVariableValuesList/{name}`（本探针给 `Engine%20Model` 答 0 行——词表可能要大写/精确名，未探）
- **robots**：vpic.nhtsa.dot.gov/robots.txt 404 零字节=无规则（RFC 9309）；api.nhtsa.gov 403 `Missing Authentication Token` 42 B 不触
- **限流**：无公布数字；实测 0.6–6.6 s（GetAllMakes 617,921 B 2.3 s）；1 rps / burst 2；TTL 解码 7d / 注册簿 30d

命令面（四面速查）：

```bash
agentdata transportation us_nhtsa_vin_decode --vin 1FTFW1ET5DFC10212
agentdata transportation us_nhtsa_makes
agentdata transportation us_nhtsa_models --make Honda
agentdata transportation us_nhtsa_manufacturer_details --name TOYOTA
```

## 8. 0.3.119 E53 vPIC 纵深六面（2026-12-22；同 provider `us_nhtsa`、零新 provider；探针 tmp/probe-us-03119/）

E52 的四面之上再开六条**已实测应答**的巷（E52 端点枚举 18 候选 13 应答里未包的那批）。宿主契约不变（robots vpic 404 零字节=无规则、
1 rps / burst 2 / 并发 1、FORMAT-REQUIRED、ZERO-IS-200、NHTSA Terms of Use 公有域授权）。transportation 24→28→**34**。

### 8.1 `us_nhtsa_vin_decode_long` — 长格式解码（DecodeVin / DecodeVinExtended；0.3.119 生而平铺）
- 命令：`agentdata transportation us_nhtsa_vin_decode_long --vin 1FTFW1ET5DFC10212`
- 参数：`--vin`（必填；同 us_nhtsa_vin_decode 的本地墙：11-17 字符、无 I/O/Q、大写归一）；`--extended`（换 **DecodeVinExtended**——巷名**单数**；平铺卡的扩展巷是 DecodeVinValuesExtended）
- 返回：`result={vin, decoded_clean, error_text, error_codes, suggested_vin, note, row_count, rows[{variable, variable_id, value, value_id}], params}`
- 律：**LONG-FORM 律**（DecodeVin 答 141 个变量行 `{Value, ValueId, Variable, VariableId}`，行数是常数——clean Ford `1FTFW1ET5DFC10212`/旗标 Tesla `5YJ3E1EA7MF123456`/垃圾 `AAAAAAAAAAAAA` 三车同数；每个 VariableId 落在词典 ID 区间内（三车 141/141）→ 可与 us_nhtsa_variables 直接 join；Ford 37 行有值、25 行带 ValueId）·**扩展长格式**（`DecodeVinExtended/{vin}` 答 145 行=同 141 行逐值相同+四个 NCSA 行：96 NCSA Body Type「Light Pickup」/97 NCSA Make「Ford」/98 NCSA Model「F-Series pickup」/186 NCSA Note（null）——**THREE-FIELD 律**的行版）·**SUGGESTED-VIN 律**（垃圾 VIN 的 142 行「Suggested VIN」带解码器自己的纠正：`AAAAAAAAAAAAA`→`AAAAAAAA!AAAA`）·DECODE-NEVER-FAILS 照旧（判定在「Error Text」行，`0 -` 开头才算 clean；旗标车 ErrorCode `1`、垃圾车 `6,7,400`）·**MISSING-IS-UNKNOWN 律**照旧（Message 原文随 `note`）·**VALUE-ID JOIN 律**（lookup 型行的 `value_id`=取值表的 `id`）

### 8.2 `us_nhtsa_wmi_decode` — WMI 卡（DecodeWMI；0.3.119 生而平铺）
- 命令：`agentdata transportation us_nhtsa_wmi_decode --wmi 1FT`
- 参数：`--wmi`（必填；WMI=世界制造商识别码，VIN 的前三字符；本地墙：恰三字符、无 I/O/Q、大写归一——`1ft`→`1FT`）
- 返回：`result={wmi, found, card{common_name, make, manufacturer_name, parent_company_name, vehicle_type, url, created_on, updated_on, date_available_to_public}, params}`
- 律：**WMI 律**（`1FT`→FORD MOTOR COMPANY（Ford，Make FORD，VehicleType Truck，2015-03-23 建、2015-01-01 公开，ParentCompanyName 空）·**ZERO-IS-200 律**（`ZZZ` 答 200 `Count 0`→`found=False`/`card=None`）

### 8.3 `us_nhtsa_wmis_for_manufacturer` — 厂商持有的 WMI（GetWMIsForManufacturer；0.3.119 生而平铺）
- 命令：`agentdata transportation us_nhtsa_wmis_for_manufacturer --name TOYOTA`
- 参数：`--name`（必填；**CONTAINS-MATCH 律**——厂商名片段）
- 返回：`result={total, count, rows[{wmi, id, name, country, vehicle_type, created_on, updated_on, date_available_to_public}], params}`
- 律：**WMI 律**（TOYOTA 34 行一行一码；**登记 id 重复**（1057 TOYOTA MOTOR CORPORATION 对 JTH/JTD 两码）、WMI 唯一——行键取 `wmi` 勿取 `id`）；未知片段 200 `Count 0` 合法空答

### 8.4 `us_nhtsa_makes_for_manufacturer` — 厂商→品牌 join（GetMakeForManufacturer；0.3.119 生而平铺）
- 命令：`agentdata transportation us_nhtsa_makes_for_manufacturer --name TOYOTA`
- 参数：`--name`（必填；**CONTAINS-MATCH 律**）
- 返回：`result={total, count, rows[{make_id, make_name, mfr_name}], params}`
- 律：**JOIN 律**——TOYOTA 答 21 行跨**四个品牌**：TOYOTA 14 / LEXUS 5 / MAZDA 1（经合资 MAZDA TOYOTA MANUFACTURING, USA, INC.）/ SUBARU 1（挂 TOYOTA MOTOR CORPORATION）；14 个不同厂商名。一行=一个「厂商登记 × 品牌」对。（首稿文案写「含 SUBARU」出自「只有两个品牌」的假设——夹具生成器按存档拒绝后改为四品牌。）

### 8.5 `us_nhtsa_variables` — 解码变量词典（GetVehicleVariableList；0.3.119 生而平铺）
- 命令：`agentdata transportation us_nhtsa_variables`
- 参数：无（零参一发，145 行全量）
- 返回：`result={total, count, rows[{id, name, data_type, group_name, description}], params}`
- 律：**DICTIONARY 律**——145 变量；DataType 闭集 string 25 / lookup 81 / int 26 / decimal 13；GroupName 26 个命名组（Engine 20、General 18、Mechanical/Battery 12、Active Safety System 11…），六个判定/元行无组（142 Suggested VIN、143 Error Code、144 Possible Values、156 Additional Error Text、191 Error Text、196 Vehicle Descriptor）；Description 混 HTML（`<p>` 136、`<ul>` 3、`<li>` 3、`<br>` 1；139 个有组行里 131 个以 `<p>` 开头、8 个纯文本）——面剥标签成可读文本（块/列表边界转空格）；2026-12-21↔12-22 **字节稳定**；长格式解码的 `variable_id` 全落本词典 `id`

### 8.6 `us_nhtsa_variable_values` — 变量取值表（GetVehicleVariableValuesList；0.3.119 生而平铺）
- 命令：`agentdata transportation us_nhtsa_variable_values --variable "Body Class"`
- 参数：`--variable`（必填；词典变量名，空格转 %20；**大小写不敏感律**——`body class`/`BODY CLASS`/`Body Class` 三种拼写答逐项相同的行，回显的 SearchCriteria 保留输入拼写）
- 返回：`result={total, count, variable, rows[{id, element_name, name}], params}`
- 律：**VALUES 律**——lookup 型变量的合法取值（81/145 个词典变量是 lookup）：Body Class 71 个（1 Convertible/Cabriolet … 131 Motorcycle - Three Wheeled…）、Battery Type 9 个；string 型或未知名字答 200 `Count 0` 合法空答（`Engine Model` 实测 0 行——reason 指向词典面）·**VALUE-ID JOIN 律**——解码行的 `value_id` 等于本面的 `id`（Body Class `60`=Pickup）

### 8.7 量通未包与出口注记
- **GetModelsForMakeId/{id}**：`448` 答 58 行，行与 `GetModelsForMake/{make}` 同构（只换键）——与已发布的 `us_nhtsa_models` 冗余，**记档不包**。
- **出口双道律**：2026-12-22 探针窗口本机环境代理（`HTTPS_PROXY=http://127.0.0.1:9910`）对 vPIC 每发都拒连（10061），直连道全净——`tmp/probe-us-03119/arch/p1_log.json` 逐发记道。活体门照此带 `NO_PROXY=vpic.nhtsa.dot.gov`。

命令面（六面速查）：

```bash
agentdata transportation us_nhtsa_vin_decode_long --vin 1FTFW1ET5DFC10212
agentdata transportation us_nhtsa_wmi_decode --wmi 1FT
agentdata transportation us_nhtsa_wmis_for_manufacturer --name TOYOTA
agentdata transportation us_nhtsa_makes_for_manufacturer --name TOYOTA
agentdata transportation us_nhtsa_variables
agentdata transportation us_nhtsa_variable_values --variable "Body Class"
```
