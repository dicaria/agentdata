# esg 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`；消费方盘点=自引用闭环无外部用户、0.1.6 行为 / 0.2.1 命名两次分叉）。本文 Node `service/` 双栈表述自此为历史记录；选型/机制/限流/缓存真源仍有效，由 Python 实现承接。

> domain: esg · 立册 2026-10-20 · 姐妹册：`esg.md`（主档）/ `api.md`（对外契约总纲）
> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/esg/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。
> 选型真源：`docs/research/领域数据源调研/_meta/raw层启动规划-2026-10-20.md` §8（四型接入模式）§9（wrap-first 裁定）

## 1. 定位与边界

- esg 域 thirdparty 面=**环境/支付/治理披露的实时单查**（采掘业支付面先行），批线快照（EUTL bulk 件等）互补不互替。
- keyless-only 裁定（2026-10-19）同守；机制全继承（core callProvider/四元不可省/enrichSource）。

## 2. 接入模式

Wave 1 全 B(b) 实时单查（wrap-first）；批线下载件（EUTL 15 件=碳排放面）独立排期——**EUTL 批量面是文件下载型（A），无点查 API 面**，不占本册卡位。

## 3. 选型判据（五问）

同 company 册 §3。

## 4. 候选卡片（Wave 1 落地，2026-10-20）

### 4.1 EITI 采掘业透明度库（Datasette）——P0：公司→政府支付面独家
- `eiti-database.eiti.org/eiti_database/view_{companies,payments_detailed}.json`（keyless）；104,484 支付行×4,717 公司×451 政府机构×IMF GFS 27 税类码。
- 独家面：公司→政府**逐笔**支付（税/权利金/分红），gov_entity 具名到局级，GFS 码跨国可比——「谁在哪儿交了多少」无商业平替。
- 已核坑（2026-10-20 真机）：**SQL 面 `?sql=` 对 view 报错不可用**（view 非 table）——过滤走视图路径 Datasette 魔参 `__like`/`__exact`；`eiti_id_company` 值带 `eiti_id_company:` 前缀（adapter 归一化补齐）；无本地注册号（UUID 稳定键）；USD 折算口径跨批不一。
- resolve kind=eiti_name（候选非权威归一）+ related kind=eiti_payments（UUID 权威锚/名称兜底）。
- **审计批 B 对账（2026-10-21，Datasette 官方魔参文档=自描述 + 实探；两面同过六步）**：
  - **①传输**：`_extra=count` 官方支持——回不限页总行数，但 **count 自身 10,001 截顶**（`count_truncated=true` 即「≥10,001」）；我方信封落 `total_matches`/`total_rows`（+`_capped` 位），reason 显示「本页 N / 上游共 T」。
  - **②值域**：`__like`=SQL LIKE（ASCII 大小写不敏感实测；**% 与 _ 元字符用户输入原样生效**——Equin_r 命中 22 家=含下划线通配）；`__exact`=全等（"Equinor ASA" payments 面 0 命中=名称口径差异，全等只用于 UUID 锚）。**`_size` 无 100 上限**（0.1.8 注「上游真限 100」系误记——实测 11,000 行/发照发）；0.1.9 起我方礼貌档 1,000、`limit_applied` 回显。
  - **③字段映射**（Equinor 切片 358 行实测）：`gov_entity_name` 100% 非空 / `gfs_code` 92.5% / `payment_value_usd` 88.3%（实物支付等无 USD）/ `project_name` 50.6%（**前册记「23% 行有项目级」过期**）；companies 面 `hq_country_name` 填充率仅 **62/10,201**（`hq_country` 大多 null）；`estma_id` 90 家=ESTMA（加透明度法）申报号，**申报方含外资在加经营企业（AngloGold Ghana 等）非「仅加拿大企业」**。
  - **④缺陷处置**：**P1-3 已修（0.1.9）**——reason 的「USD 折算合计」实为页内小计（Equinor 全量 358 行≈$128.7B，50 行页只盖 14%，limit 缩放最大 4,820 倍），修为「本页小计非全量」+ 上游总数分列（双栈+离线双测+verify 活体针）；附带修 Python esg resolve 不透传 `--limit`（Node 本就通）。
  - **⑤⑥**：本节重写 + docs 站 zh/en 双页重摘（P1-3 修复后形态）；verify 语义针「eiti reason 本页/上游双数」「resolve 总数回显」。

### 4.2 Climate TRACE v7——P0：全球设施级排放面（Wave 3，2026-10-23）
- `api.climatetrace.org/v7/{owners,sources}`（keyless、纯 JSON、无盾）；两跳链：`owners?name=` → `[{id:"E…", name}]` 裸数组候选（E 前缀稳定键）→ `sources?ownerIds=<E>&year=` → 设施/聚合源行（19 列：emissionsQuantity(tCO2e)/sector/subsector/sourceType/centroid/容量/活动量）。
- 独家面：**全球点源**覆盖（油气/采矿/重工业/电力——Gazprom 2024 12 源 46.1M tCO2e 实测）；与 EUTL（批线 A，欧盟法定登记）互补非替代；v7 已砍 v6 assets 端点（/v6/assets 仅向后兼容活）。
- 已核坑（2026-10-23 真机）：**`/v7/docs/openapi.json` 吐的是 YAML 非 JSON**（json.load 直接炸）；owners 响应无总数回显（截断列表）；year 窗 2021–当年、gas 默认 co2e_100yr；多 owner 拼接形未实测——本面单 owner 传参。
- resolve kind=trace_owner（候选非权威归一）+ related kind=trace_sources（E 键权威锚/名称兜底先解 id）；TTL 双 30 天（年度数据滚动慢）。

### 4.3 EUTL 官方批量下载目录（data-download）——P1：下载坐标查询面（0.3.2，2026-10-29）
- `union-registry-data.ec.europa.eu/api/data-download`（keyless、零参、一发回全量）：JSON 数组 15 件 `{name, pane_index, group_index, sort_index, url, action}`。
- **翻案注**：本册 §5 旧口径「EUTL 无点查 API 面（目录 API 只列文件）」——目录 API 本身即有价值的查询面（下载坐标/节奏/直链枚举），0.3.2 收编为 `eutl_datasets` 扁平面；**文件本体（csv.gz/年度件）仍走批线**，SDK 不代理大文件下载——A 型接入边界不变。
- 已核坑（2026-10-29 真机，探针 tmp/probe-sdk-faces/eutl_dd.json）：真主机 union-registry-data.ec.europa.eu（euetsdata.europa.eu ENOTFOUND 勿再探）；15 件三档（实测 4+10+1）=4 件 Azure 日更提取（dlsclimabi.blob.core.windows.net…csv.gz：Accounts/Operators/Operators Yearly Activity/Registry Holdings Daily）+10 件 climate.ec.europa.eu 年度件（Compliance 2021-2025 + Verified Emissions 2021-2025 各五，URL=document/download/<uuid> 直链无后缀）+1 件 Transactions 册（同挂气候门户域、按名分流 static 档）；action 字段是门户前端钩子名（d_accounts_daily 等）非稳定契约——透传不解释。
- 独家面：EU 法定碳登记的**官方整库出口坐标**（对位 Climate TRACE §4.2 的全球点源面——EUTL=欧盟法定配额/履约口径）。

### 4.4 EPA FRS 设施主档（Envirofacts efservice）——P1：设施主档点查面（0.3.2，2026-10-29）
- `data.epa.gov/efservice/frs_facility_site/…`（keyless；frs_facility_site 5,602,878 行 52 列）：registry_id/primary_name/state_code/city_name 四过滤列 `=` 精确（可并用 AND）+ `ROWS/{start}:{end}` 闭区间分页 + `COUNT` 总数。
- 独家面：FRS Registry ID 是 esg 域设施共享主档的**权威汇流键**（ECHO 100%/TRI 100%/GHGRP 96% 桥，esg.md §1）——本面把「设施名/州/市 → registry_id」的点查位补上，批量线（national_single.zip 354MB 月更）与点查面互补。
- **efservice 五坑（2026-10-29 真机，探针 tmp/probe-sdk-faces/）**：①算子三段分离 `/COL/=/VALUE/`（单段形静默空回）；②表名必须小写（大写=静默空回非报错）；③**ROWS 闭区间且 end<start 时上游静默降级为 offset 无限倾倒**（ROWS/3:2 实测回 18,791 行=DE 18,794−3）——SDK 本地恒算 end=start+size−1、ROWS 段永不省略；④`~`/`!~`/LIKE 算子静默回 0——primary_name 为**精确匹配**（含空格 URL 编码实测过；模糊设施名走 ECHO 面）；⑤值含 `%` 触 nginx 403（WAF，无通配）；另：真主机 data.epa.gov（enviro.epa.gov 同径 301；ofmpub.epa.gov 404 退役）。
- 本表无坐标列（经纬度在 FRS 其他表）；state_name 上游脏（空串/缩写态混存）；parent_registry_id=设施母设施键（非企业母公司）；52 列投影 18 列（std_* USPS 标准化地址族保留）。

### 4.5 EU 航空安全禁飞名单（EU Air Safety List）——P1：下载坐标目录面（0.3.22，2026-11-02）
- `transport.ec.europa.eu/transport-themes/eu-air-safety-list_en`（keyless、零参、一发回全量；**旧径 /aviation-policy 404 已退役勿再探**）：Liferay 页 25 条下载链=1 件机读 XLSX 主件（附件 A=运营禁令承运人 ~188 家；附件 B=限制条件运营——AIR KORYO / IRAN AIR）+ 24 种官方语言 PDF rendition。
- **uuid 轮换**：链接形 `/document/download/<uuid>_<lang>?filename=…`，文档 UUID 是发布时内容 id 非稳定键——**每次再公布即轮换**（hr 版文件名带 `_2` 后缀、语言 token 仍是路径段），收割按本面清单对账勿猜文件名。
- **二进制墙定案**：SDK transport JSON-only（lossy utf-8 解码+json.dumps 缓存都会不可逆毁掉 xlsx 本体；Python-only bytes 通道破坏 Node 对齐纪律不做）——面型=下载坐标目录（同 eutl_datasets/thetis_mrv_datasets 姿态），**名册本体走批线**；表内 ~71 个自闭合 `<c/>` 单元格，批线解析须按单元格引用 r="A<n>" 非位置猜。
- 独家面：EU 法定航空安全制裁名单的**官方出口坐标**（承运人风险属性——对位 Paris MoU 船舶禁令、EU/UN 制裁面；AOC/ICAO 双键可挂航运/公司法族）。



## 5. 划转 / 排除 / 暂缓记录（防翻案索引）

| 源 | 处置 | 依据 |
|---|---|---|
| EUTL（EU 碳市场） | 批线 A 下载（15 件 bulk）+ **目录查询面已上（§4.3，0.3.2 翻案）** | 文件本体=批线 A（SDK 不代理大文件下载）；**目录 API 本身已收编为 `eutl_datasets` 点查面**（旧注「目录 API 只列文件」就此翻案）；排放点查面由 Climate TRACE（§4.2）补——EUTL=欧盟法定、TRACE=全球点源 |
| EUASL（EU 航空安全禁飞名单） | **坐标目录面上（§4.5，0.3.22）**+名册本体批线 A；**面 0.3.54 迁 transportation 域** | xlsx 二进制过不了 SDK JSON-only transport（lossy 解码+缓存毁体）——目录面给 uuid 对账坐标，文件走批线；uuid 随再公布轮换 |
| Tokyo MoU APCIS（亚太港监检查） | **出局（0.3.22 定谳，勿再探 SDK 面）** | **字节墙**：90s/180s/590s 三独立预算、两个不同月份，流停一律 ~48.8KB（48,760-48,870B）连接挂起静默；无分页；活页过滤下拉（authSel/flagSel）仅占位 option、过滤码不可发现——任何 ≥40 行月份都收不全，SDK 面会静默吐截断行；调研册 workplace-safety.md 旧口径「慢服务器 10 分钟」按此更正为字节墙 |
| THETIS-MRV | 批线 A 下载 | XLSX 版本件面为主（19 端点 API 仅列清单用）；**点查面 0.3.54 迁 transportation 域（批线归属不变）** |
| 慈善三柱（IRS EO BMF/CRA T3010/ACNC） | 批线 A 下载 | bulk CSV 族，无点查面 |
| GUDID/EPA 等 | 归 company/healthcare 域 | 域归属非本册 |

## 6. 优先级与路线

- **Wave 1（本册，2026-10-20）**：EITI 单家落地（resolve+related），live 全链路真机过（Equinor $353M/3 行样本）。
- Python twin 已随 agentdata 0.1.6 落地（2026-10-20，eiti provider 双动词）；view_soeList（486 国企年面板）按需再开 op。
- Wave 2 候选：EIA/BOEM 资产件查询面（批线先行）、CDP 披露面（许可未核）——按需立卡再评。
- **Wave 3（2026-10-23）**：Climate TRACE v7 落地（§4.2，resolve+related 双面；竞品域盘点驱动——1stauthor 无此面，我方独家补强）；Python twin 随 agentdata 0.1.12。

## 7. 限流与封装机制

| provider | rate | TTL | 通道 | 备注 |
|---|---|---|---|---|
| eiti | 0.5/2 | companies·payments 7d | fetch | Datasette `_size` 上游实测无 100 硬限（2026-10-21 审计批 B，≥11,000/发照发）；我方礼貌档 1,000；last_updated 滚动慢 |
| climatetrace | 1/3 | owners·sources 30d | fetch | v7 年度数据；openapi.json 端点吐 YAML 勿 json.load |
| eutl | 0.5/2 | datasets 1d | fetch | 目录面零参一发；件集滚动慢（0.3.2） |
| epa_frs | 1/2 | facilities·count 1d | fetch | 每调用两发（rows+COUNT 并入 total_matches）；size 礼貌档 500；ROWS 倒挂=上游无限倾倒陷阱（本地恒算闭区间右端；0.3.2） |
| euasl | 0.5/2 | datasets 1d | fetch | 目录面零参一发；页随每次再公布重渲染、件间链接稳定（0.3.22）；**0.3.54 迁 transportation 域（限流行随迁 rate-limits §3 transportation 节）** |
| copernicus_cdse | 0.5/2 | products 1h | fetch | CDSE 目录 OData v1 keyless；$top 帽 100（$top=100 实测 200/183KB）、$skip 翻页、`$orderby=PublicationDate desc` 钉死；collection 走导航属性 `Collection/Name eq`（裸 CollectionName 400 自报）；robots 404=RFC 9309 无禁则；目录面≠下载面（S3Path=对象坐标，文件本体走批线）（0.3.100 E36） |
| gb_environment_agency | 0.5/2 | stations 7d | fetch | **JOIN-BUDGET 律**：上游 `_limit`/`_offset` 的计量单位=站×计量行而非站数（_limit=100→73/5,559）→limit/offset 全本地切片、每过滤集一发取全（全册 4.74MB/~3.3s）、一个缓存载荷供所有切片、`total`=精确匹配站数；**readings 墙**（/data/readings 站/计量 URI 滤全死→不设面）；三名滤逐字精确；robots `Disallow: /data/` 前缀律不罩 /flood-monitoring/（0.3.100 E36） |
| met_no | 0.5/2 | locationforecast 1h·sunrise 24h | fetch | 条款双要求：可识别 User-Agent（SDK 默认 UA 天然满足、禁浏览器 UA）+缓存（TTL 即条款）；sunrise 3.0 只在 `Accept: application/json` 下说 JSON（op 级头声明）；lat/lon 本地 4 位舍入；**nowcast=文档页影子不设面**（数据路径逐字节回文档页 30,209B text/html）；robots `User-agent: *` 空 Disallow=全放行（0.3.100 E36） |

## 8. 0.2.0 扁平面板（esg 批，2026-10-26 Node twin 落地）

全域裁定（api.md §9）在本域落地：主面=4 平铺命令；Python agentdata 0.2.0（client.py）是 per-key parity 真源，Node twin（service/esg/thirdparty/index.mjs commands 表）对位平移。

| 命令 | provider/op | 通道 | 墙/语义 |
|---|---|---|---|
| `eiti_companies` | eiti companies | `companiesRaw` **新** | company_name__like 原名（%/ _ 元字符自管）× name 糖衣（%contains%）同槽 XOR；_size 礼貌档 1,000（上游实测无 100 硬限）；_extra=count 10,001 截顶显示 >10000 |
| `eiti_payments` | eiti payments | `paymentsRaw` **新** | id 通道 eiti_id_company__exact 原名 × eiti_id 糖衣（补 eiti_id_company: 前缀）+ name 通道 company_name__like 原名 × name 糖衣——两通道可并用、各槽内 XOR；至少其一=本地安全墙（全库 104,484 行裸扫由批线服务） |
| `climatetrace_owners` | climatetrace owners | `ownersRaw` **新** | name/limit/offset 上游原名直达；零命中=404 JSON 已声明 notFound 映射合法空（2026-10-23 实测）；排序跨 limit 不稳定，翻页建议一次取足 |
| `climatetrace_sources` | climatetrace sources | `sourcesRaw` **新** | owner_ids→ownerIds 原名（逗号多主=并集去重）× owner_name 糖衣（先解首选候选）XOR；year 窗外不设墙（上游回 null 非报错，实测 year=2020→200 null）；gas 原名直达——显式非 co2e 气体行键换 emissions_quantity（键名撒谎比换键更糟） |

四件套 upstream=provider raw 通道回显的 params（eiti 三魔参 _size/_shape/_extra 齐全）。存量动词面 resolve/related 0.2.x 兼容保留、0.3.0 移除；顺带修复动词面 trace_owner 零命中此前会炸 upstream_not_found（现在同 Python 返回合法空候选）。

离线 mock 13 例（tests/node-flat-esg.test.mjs）+ 真机六连验（2026-10-26）：eiti_companies Equinor 糖衣 22 匹配 / eiti_payments 原名 UUID 通道（Equinor NGA/IRQ 353M USD 小计注记）/ climatetrace_owners 3 候选 / climatetrace_sources E100000000766×2023 = 73.37M tCO2e / owners 404 合法空 / owner_name 糖衣零命中短路。全仓回归 158/156 pass/0 fail（2 既存 skip）。

## 9. 扁平面板真机用例（2026-10-27，4 面逐面一发）

> 口径：每面一发（各面当次调用一次即录），命令可直接复制；`result` 字段与 `query.upstream` 均为当次实发/实回值。缓存默认开（TTL 见 §7），复跑命中缓存零网络；`--no-cache` 强制重取。

#### `eiti_companies` — 采掘业公司名 → EITI 主体候选
- 命令：`agentdata esg eiti_companies --name Equinor`
- 参数：`--company-name__like` 上游原名（Datasette 视图魔参）/ `--name` 糖衣（包 `%…%`）——同槽 XOR；`--size` 页大小（礼貌档 1,000，上游实测无 100 硬限）。
- 返回：`result={candidates:[{eiti_id_company:"eiti_id_company:01800525-17dc-5854-aaab-3e1b719d2f52", company_name:"Equinor Angola Block 31 AS ", hq_country:null, sectors:null, countries_of_operation:null, estma_id:null, first_year_reported:null, last_year_reported:null}×10], limit_applied:10, total_matches:22, total_matches_capped:false}`。
- 坑：**`__like` 是 SQL LIKE——`%` 与 `_` 元字符原样生效**（`Equin_r` 会命中 22 家）；`eiti_id_company` 值带 `eiti_id_company:` 前缀（归一化补齐）；`hq_country` 填充率仅 62/10,201（**大多 null 是常态**）；`total_matches_capped=true` = count 自身 10,001 截顶（显示 ≥10,001）；候选**非权威归一**。

#### `eiti_payments` — EITI 逐笔支付（公司→政府）
- 命令：`agentdata esg eiti_payments --name Equinor`
- 参数：两条独立通道可并用、各槽内 XOR——① 名称通道 `--company-name__like`（原名）/ `--name`（糖衣）；② 主体通道 `--eiti-id-company__exact`（原名，全等）/ `--eiti-id`（糖衣，自动补 `eiti_id_company:` 前缀）；`--size` 页大小。
- 返回：`result={rows:[{eiti_id_company:"eiti_id_company:4053644f-f074-5a3f-af9a-a5e7b024476b", company_name:"EQUINOR TANZANIA AS", year:2017, country_iso3:"TZA", project_name:null, gov_entity:"Tanzania Revenue Authority", revenue_stream:"Corporation tax", gfs_code:"1112E1", …}×50], count:50, limit_applied:50, total_rows:358, total_rows_capped:false}`。
- 坑：**reason 里的 USD 合计是页内小计、非全量**（50 行页只盖 358 行的 14%，limit 缩放最大 4,820 倍）——全量口径以 `total_rows` 为准；`gfs_code`（IMF GFS 27 税类）**跨国可比**是本面最大价值；`project_name` 约 50% 有值；`gov_entity_name` 100% 非空（具名到局级）。

#### `climatetrace_owners` — 排放主体名 → Climate TRACE owner id
- 命令：`agentdata esg climatetrace_owners --name Gazprom`
- 参数：`--name` 上游原名直传；`--limit`（默认 10）；`--offset` 翻页。
- 返回：`result={candidates:[{trace_owner_id:"E100000001492", owner_name:"Gazprom PJSC"}×5], limit_applied:10}`。
- 坑：**候选非权威归一**——行面以 `owner_ids` 为准（拿 id 再打 `climatetrace_sources`）；**排序跨 limit 不稳定**（2026-10-23 实测）→ 翻页建议一次取足；零命中=上游 404 JSON，已声明 notFound → **合法空候选非错误**。

#### `climatetrace_sources` — 设施级排放源（两跳链第二跳）
- 命令：`agentdata esg climatetrace_sources --owner-ids E100000001492 --year 2023`
- 参数：`--owner-ids`（→上游 `ownerIds`，逗号多主=并集去重）/ `--owner-name`（糖衣，先解首选候选 id）同槽 XOR；`--year`；`--gas`（默认 co2e_100yr）；`--limit`；**0.2.9 审计扩参七件**：`--offset` 翻页 / `--sectors`（10 值闭集+特殊值 `all_no_forest`，本地枚举墙）/ `--subsectors`（透传）/ `--gadm-id` `--city-id` `--country-group` `--continent`（地点四参）。
- 返回：`result={rows:[{source_id:"53058864", name:"Iraq_Zagros Foldbelt_Conventional onshore", sector:"fossil-fuel-operations", subsector:"oil-and-gas-production", source_type:"point-source", country:"IRQ", year:2023, gas:"co2e_100yr", emissions_tco2e:27009950.456373725, capacity:…, capacity_factor:0.53, emissions_factor:0.4, emissions_factor_units:"kgCO2e/bbl", location:{lat:34.7, lon:44.76, srid:4326}}×12], count:12, emissions_tco2e_sum:44782041.39, resolved_owner:{trace_owner_ids:["E100000001492"]}, year:2023, gas:"co2e_100yr"}`。
- 坑：**year 窗外不设墙**（上游回 null 非报错——year=2020 → 200 + null 行）；`emissions_tco2e_sum` 是**本页合计**（`count`=页内行数，两者相乘看漏页）；`gas` 显式非 co2e 口径时**行键换成 `emissions_quantity`**（键名撒谎比换键更糟）；`resolved_owner.trace_owner_ids` 回显实际生效的主体集（糖衣解析后此处是解出的 id）。
- 0.2.9 审计锚（2026-10-28 实探，探针 tmp/sdk020/esg-audit/）：**sectors 闭集墙**——上游对非法 sector 静默回全库行集（假阴陷阱同 osv ecosystem），本地拦 11 值全枚举（agriculture/buildings/fluorinated-gases/forestry-and-land-use/fossil-fuel-operations/manufacturing/mineral-extraction/power/transportation/waste + all_no_forest）；**subsectors 透传不设墙**——上游 400 自描述「invalid subsector provided」（自校验参勿双墙）；**地点四参互斥上游自证**（「choose no more than one of: gadmId, countryGroup, continent, cityId」400）；**软墙**——owner_ids × sectors/subsectors × 地点参至少其一，裸查全宇宙走批线；行整形收编 `capacity_factor`/`emissions_factor`/`emissions_factor_units`/`location.srid` 四键。

## 10. 0.3.2 新面真机用例（2026-10-29，2 面逐面一发）

> 口径同 §9：每面一发即录，命令可直接复制；`result` 与 `query.upstream` 均为当次实发/实回值。

#### `eutl_datasets` — EU 碳登记库官方批量下载目录
- 命令：`agentdata esg eutl_datasets`
- 参数：**无**（上游零参——目录整发 15 件，客户端自筛 rows）。
- 返回：`result={rows:[{name:"Accounts Daily", url:"https://dlsclimabi.blob.core.windows.net/public-data/eutlpublic_prod/extracts/_all_extracts/account/accounts_daily.csv.gz", cadence:"daily", group_index:0, pane_index:0, sort_index:0, action:"d_accounts_daily"}…×15], count:15}`——4 件 Azure 日更提取（Accounts/Operators/Operators Yearly Activity/Registry Holdings Daily）+ 10 件 climate.ec.europa.eu 年度件（Compliance 2021-2025 + Verified Emissions 2021-2025）+ 1 件 Transactions 册（cadence=static）。
- 坑：真主机 union-registry-data.ec.europa.eu（euetsdata.europa.eu ENOTFOUND 勿再探）；年度件 URL=document/download/<uuid> 直链无后缀；`action` 是门户前端钩子名非稳定契约；**下载坐标面——文件本体走批线**。

#### `epa_frs_facilities` — EPA FRS 设施主档点查
- 命令：`agentdata esg epa_frs_facilities --state-code DE --city-name MILTON --size 3`
- 参数：`--registry-id`（FRS 权威设施键，ECHO/TRI/GHGRP 汇流锚）/ `--primary-name`（**精确匹配**——上游 contains/~ 算子静默回 0）/ `--state-code`（两字母，容小写）/ `--city-name` + **0.3.20 审计新增三列** `--country-name`（**解锁非美设施切片**——GERMANY=110 行实测，FRS 非纯美库）/ `--site-type-name`（如 STATIONARY）/ `--epa-region-code`（零填充两位串 '03' 形），七过滤可并用=AND、至少其一（5.6M 裸扫墙）；state/country/site-type/region 四列容小写本地转大写；`--start`/`--size` 分页（默认 0/50，礼貌档 500）。
- 返回（2026-10-29 实测）：`result={rows:[{registry_id:"110028181009", primary_name:"PINTAIL POINTE", std_full_address:"14876 HUDSON RD, MILTON, DE  19968 US", …18 列投影…}×3], count:3, limit_applied:3, offset:0, total_matches:253}`——`total_matches` 来自并发的 `/COUNT/JSON` 第二发（三向差分证 AND：DE 18,794 × 全国 MILTON 2,641 → 交集 253）；`std_full_address` 是 USPS 标准化全址。
- 坑：**efservice 全路径段零 query 参**——算子三段分离 `/STATE_CODE/=/DE/`（单段形静默空回）；表名必须小写；**ROWS 闭区间且倒挂时上游静默无限倾倒**（SDK 本地恒算 end）；值含 `%` 触 nginx 403；本表无坐标列；`parent_registry_id` 是设施母设施键非企业母公司。
- 0.3.20 审计（2026-11-02，tmp/probe-esg-audit/）：COUNTRY_NAME/SITE_TYPE_NAME/EPA_REGION_CODE 三列全活（GERMANY=110 / STATIONARY=4,725,914 / region 10=214,197 计数实测）；`interest_status_code`/`operating_status` 主档表恒 null（活在 interest 子表）不透出；端点偶发首字节 30-60s 停顿、重发 1.6-2.2s 即 200=环境类瞬断非列病。

## 11. 0.3.5 新面真机用例（2026-10-29，5 面逐面一发——**0.3.54 已随 transportation 立轴迁册**）

> 五面（`thetis_mrv_datasets` + `paris_mou_detentions`/`paris_mou_bans`/`paris_mou_low_performance_companies`/`paris_mou_inspections`）属运输器物安全事实层，2026-11-10 用户裁定 A 随第九域迁出——原发实测记录（含东京 MoU 字节墙更正注）整段迁 [transportation-thirdparty-api-design.md](transportation-thirdparty-api-design.md) §3.1，命令前缀改 `agentdata transportation …`，面名/参数零改动。esg 13→7 面。

## 12. 0.3.22 新面真机用例（2026-11-02，1 面一发——**0.3.54 已随 transportation 立轴迁册**）

> `euasl_datasets`（EU 航空安全禁飞名单）立面上线时版本账即自标 "transport compliance"——名归实主，2026-11-10 随第九域迁出；原发实测记录（uuid 轮换/二进制墙/语言拆解坑全档）整段迁 [transportation-thirdparty-api-design.md](transportation-thirdparty-api-design.md) §3.2。东京 MoU 字节墙定谳注仍有效，见 §5。

## 13. 0.3.53 新面真机用例（2026-11-10，1 面一发）

> 口径同 §9-§12：每面一发即录，命令可直接复制；`result` 与 `query.upstream` 均为当次实发/实回值。
> UK 食品安全轴：FHRS/FHIS 合册实时检索——esg 域首个 GB 面。

#### `uk_fhrs_establishments` — UK FSA 食品卫生评级册实时检索
- 命令：`agentdata esg uk_fhrs_establishments --name 'pret a manger' --address london --pagesize 3`
- 参数：`--name/--address`（子串通道）、`--rating-key`（册自家键如 fhrs_5_en-gb）、`--local-authority-id`（FSA 数字机关 id）、`--page/--pagesize`（上游名 verbatim——pagesize 全小写）。
- 返回（2026-11-10 真机，total_count 258 命中）：`result={total_count:258, total_pages, page:1, page_size:3, rows:[{FHRSID, BusinessName:"Pret A Manger", RatingValue:"4", PostCode:"E16 2PX", AddressLine1-4, geocode{lat,long}, scores{Hygiene,Structural,ConfidenceInManagement}, RatingKey, RatingDate, RightToReply, SchemeType:"FHRS"|"FHIS", NewRatingPending, BusinessType, LocalAuthority* 块}×N]}`——meta 从 ElasticSearch 元照录；证据 URL=官方行页 `ratings.food.gov.uk/business/<FHRSID>`。
- 坑：**x-api-version: 2 门头**（缺头即拒）；**postcode 不是查询参**——本端点 postcode= 任何值形 403（%20/%2B/裸形三编码实测）而 name/address/ratingKey/localAuthorityId 全 200，PostCode 字段随行自带（本地过滤）；走**全量 /establishments 端点**（ElasticSearch 背书 ~1s）不走 legacy `/establishments/basic/<page>/<size>`（45-50s/页、仅 7 字段——同一 host 两代 API 并存）；公司 join 是 BusinessName+PostCode **弱键**（册不带 CH 号）；~615,098 机构活数（2026-11-10 无过滤 totalCount）；TTL 12h（日更册）。

## 14. 0.3.55 新面真机用例（2026-11-12，1 面一发即录；**esg 域首个 MX 面**）

> 口径同 §13：每面一发即录，命令可直接复制；`result` 与 `query.upstream` 均为当次实发/实回值。
> MX 采矿权地籍轴：SGM CartoMinMex ArcGIS FeatureServer——esg 域第二个国别矿权面（CL/CO LatAm 簇的 MX 补位）。

#### `mx_sgm_concesiones` — 墨西哥采矿特许权地籍实时检索
- 命令：`agentdata esg mx_sgm_concesiones --titulo 214536`
- 参数：`--titular/--estado/--municipio`（UPPER LIKE 大小写不敏 contains，可 AND 并用）/ `--titulo`（特许号**精确**键，如 214536=Saucito 卡）/ `--limit`（1-2000=服务 maxRecordCount 顶）`--offset` 翻页 / `--geometry`（回 SHAPE 多边形，默认关——重）。**至少一滤本地墙**（裸扫 19,840 行=批管线事务，epa_frs 先例）。
- 返回（2026-11-12 真机，titular=MINERA SAUCITO）：`result={total:466, rows:[{fid, titulo:"214536", ctithomolo:"MINERA SAUCITO, S.A. DE C.V.", municipio:"Guanajuato", estado:"Guanajuato", lote_1:"ALEJANDRA", superfic_2:10.4124(公顷), inicio_de_:1001980800000, inicio_fecha:"1931-10-01"(派生), SHAPE__Length, SHAPE__Area}×N], limit_applied, offset, where, exceeded_transfer_limit:true}`——`total` 来自同 where 的 `returnCountOnly` 第二发（24h 单独缓存）；`exceededTransferLimit`=还有行的翻页信号；`orderByFields=fid` 钉走查。
- 坑：**`inicio_de_` 是 1899-12-30 Excel 基准 epoch-ms 且负值合法**（titulo 76659→-2209161600000→1829-12-28，册至 1820 年代；`inicio_fecha` 本地派生 ISO 日期）；attributes 10 列**上游列名 verbatim**（下划线尾巴照载）；SQL 单引号 `''` 转义本地做（`%`/`_` 元字符调用方自管——eiti company_name__like 先例）；产权链卡片面（tarjetarpm.economia.gob.mx 每 titulo CSV/PDF）与名查 POST 面（500/503）**不是本面**——FeatureServer 是地籍+持有人册，卡片=批管线事务（19,840×GET 4-5s 配速 ≈23h）；同站兄弟图层 reservas /12 /13 /14、ANP /0=后续面。
- 公司 join：`ctithomolo` 持有人名（6,117 家去重）——MX 无公开 RFC 册键，**名字 join**（CL RUT/CO NIT 族的弱键族）。
- 辖域 **MX**；限流 0.5/2；TTL 页 1h（地籍月更）/计数 24h。

## 15. 0.3.100 新面真机用例（2026-12-08/09，4 面逐面一发；册 765 发达 esg 纵深三源）

> 口径同 §9-§14：每面一发即录，命令可直接复制；`result` 与 `query.upstream` 均为当次实发/实回值。
> **版本**：本批立项 0.3.99，首次提交前让位 **0.3.100**——healthcare 普查修批（!414）先在 main 落 0.3.99，版本重钉律（main 的号赢），本队列第四次撞号。
> **命名正名**（command-naming.md §一/§二.1/§三.1）：册 765 的 provider 标签是调研期绰号——uk_env_agency→**gb_environment_agency**（uk 非 ISO 3166-1 alpha-2、§三.1 禁新 uk_* 主名；environment_agency=上游 `meta.publisher`「Environment Agency」逐字，「env」系我方缩写）；met_no_weather→**met_no** + 路径族 **weatherapi**（`/weatherapi/` 多段资源路径全保=上游自家服务名「WeatherAPI」，「weather」非上游 token）。首形由布局闸门（模块文件名=provider id）查出。
> **册 765 翻正两枚**：① nowcast「30,209B OK」实为文档页影子（§15.3）→不设面；② EA `_limit=1000→708` 非「上游软帽」而是 **JOIN-BUDGET 律**（§15.2）。

#### `copernicus_cdse_products` — 哥白尼数据空间产品目录检索（0.3.100 E36）
- 命令：`agentdata esg copernicus_cdse_products --collection SENTINEL-2 --since 2026-12-07T00:00:00.000Z --limit 3`
- 参数：`--collection`（导航属性值 verbatim，如 SENTINEL-1/2/3/5P——无效值上游 400 自描述「Invalid value: …」，不设本地闭集）、`--since`/`--until`（ContentDate/Start 上下界，ISO 时间）、`--limit`（→`$top`，1-100）、`--offset`（→`$skip`，>0 才发）。
- 返回（2026-12-09 真机）：`result={count:3, limit_applied:3, offset:0, rows:[{Name:"S2B_MSIL2A_20261208T234139_N0513_R030_T60UVD_20261209T012730.SAFE", ContentLength:34772577, PublicationDate:"2026-12-09T01:44:58.945796Z", S3Path:"/eodata/Sentinel-2/MSI/L2A/2026/12/08/S2B_MSIL2A_20261208T234139_N0513_R030_T60UVD_20261209T012730.SAFE", Id:"38b16f73-9a3d-4bff-a307-1af60ac7d181", Checksum, Footprint, GeoFootprint, Online, EvictionDate}×3], next_page:"https://catalogue.dataspace.copernicus.eu/odata/v1/Products?%24filter=…", params:{$filter:"Collection/Name eq 'SENTINEL-2' and ContentDate/Start gt 2026-12-07T00:00:00.000Z", $top:3, $orderby:"PublicationDate desc"}}`——`next_page`=上游 `@odata.nextLink` 原样（还有行的信号，翻页走 `--offset`）。
- 坑：**NAVIGATION-PROPERTY 律**——collection 滤走 OData 导航属性 `Collection/Name eq '…'`；裸 `CollectionName`→上游 400「Parameters should start with $」；**目录面≠下载面**——`S3Path` 是直连对象路径（下载坐标），产品文件本体走批线；`$orderby=PublicationDate desc` 钉死（新鲜度用例）；robots 404=RFC 9309 无禁则；许可=Delegated Regulation (EU) 2023/2491 制（free-full-open+来源署名；条款页本出口软 404 SPA 壳——known-declared with gap，册 762 §4.2 基线）。
- 辖域 **GLOBAL**（EU 计划、覆盖全球现象）；限流 0.5/2；TTL 1h。

#### `gb_environment_agency_stations` — 英国环境署洪水监测站册检索（0.3.100 E36）
- 命令：`agentdata esg gb_environment_agency_stations --search Bourton --limit 2`
- 参数：`--search`（上游文搜巷）/ `--catchment-name` / `--river-name` / `--town`（三名滤**逐字精确**——riverName「River Dikler」命中、「Dikler」零行；「River 」前缀常见非普适，真值「Twin」无前缀）、`--limit`（本地切片 1-500，默认 20）、`--offset`（本地切片偏移，默认 0）——**`limit`/`offset` 不上送**。
- 返回（2026-12-09 真机）：`result={total:3, count:2, offset:0, limit_applied:2, licence:"http://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/", rows:[{stationReference:"1029TH", label:"Bourton Dickler", riverName:"River Dikler", catchmentName:"Cotswolds", town:"Little Rissington", lat:51.874767, long:-1.740083, RLOIid:"7041", status:"http://environment.data.gov.uk/flood-monitoring/def/core/statusActive", measures:[{parameter:"level", parameterName:"Water Level", qualifier:"Downstream Stage", unitName:"mASD", period:900},{parameter:"level", qualifier:"Stage", unitName:"mASD", period:900}]}, {stationReference:"E24806", label:"Bourton Grounds", riverName:"Twin", catchmentName:"Upper and Bedford Ouse", status:"…/statusSuspended", measures:[1 条]}], params:{search:"Bourton"}}`——`total`=精确匹配站数（3；上游 `_limit` 给不出）。
- 切片示例：`agentdata esg gb_environment_agency_stations --catchment-name Cotswolds --limit 500`（Cotswolds 36 站一片取全）；`agentdata esg gb_environment_agency_stations --limit 500 --offset 500`（全册走查第二片）。
- 坑：**JOIN-BUDGET 律**（实测 2026-12-09，翻正 12-08 的「上游软帽 ~708」误读）——上游 `_limit` 与 `_offset` 的计量单位=**站×计量行**而非站数：k 条计量的站占 k。册真数 5,559 站/6,844 计量行（均值 1.23、最多 12）：`_limit=2`→1 站、3→2、5→4、8→7、20→16、100→73、1000→708；Cotswolds（36 站）`_limit=20`→10。限答恒为全量序前缀、`_offset=2` 恰跳首站两条计量行→故两参全本地切片：每过滤集一发取全（全册 4.74MB/~3.3s，序同日稳定），TTL 7d，一个缓存载荷供所有切片；越尾=空切片（reason 分述「空切片非空册」）。
- 坑：**READINGS 墙**（实测 2026-12-08）——`/data/readings` 裸 `latest`/`parameter` 活，但 station/measure URI 滤全死（裸 notation→500 HTML、全 URI→200 `items:[]` 静默空、csv 镜像→200 零字节、`_since`→500）→不设 readings 面（假阴性陷阱），读数语料走批管线；本面给实体键（stationReference/RLOIid/measures[]）。单站详情 `items` 为单个对象→归一为列表。
- robots：`Disallow: /data/` 是前缀匹配、**不罩** `/flood-monitoring/`（RFC 9309）；`meta.licence` 每答自报 OGL v3（最强许可证据类）；`meta.comment`「Status: Beta service」。
- 辖域 **GB**（英格兰站册；England 无 ISO 码——ca_osc 安大略先例盖国码）；限流 0.5/2；TTL 7d。

#### `met_no_weatherapi_locationforecast` — MET Norway 全球点位预报（0.3.100 E36）
- 命令：`agentdata esg met_no_weatherapi_locationforecast --lat 51.5074 --lon -0.1278`
- 参数：`--lat`/`--lon`（必填；本地 4 位小数舍入=上游格点律；墙 lat -90..90、lon ±179.9999）。
- 返回（2026-12-09 真机，伦敦）：`result={lat:51.5074, lon:-0.1278, units:{air_pressure_at_sea_level:"hPa", air_temperature:"celsius", cloud_area_fraction:"%", precipitation_amount:"mm", relative_humidity:"%", wind_from_direction:"degrees", wind_speed:"m/s"}, timeseries:[{time:"2026-12-09T01:00:00Z", data:{instant:{details:{air_pressure_at_sea_level:1028.5, air_temperature:9.9, cloud_area_fraction:97.7, relative_humidity:94.6, wind_from_direction:256.8, wind_speed:4.1}}, next_1_hours:{summary:{symbol_code:"cloudy"}, details:{…}}, next_6_hours:{…}}} …共 93 时步至 2026-12-18T12:00:00Z], params:{lat:51.5074, lon:-0.1278}}`——单位字典自带（`properties.meta.units`），行逐字照载。
- 坑：**DOC-PAGE SHADOW 律**（实测 2026-12-08）——nowcast 2.0 的数据路径逐字节回它自己的文档页（30,209B `text/html`，任意点·任意 Accept 通道，与 `/weatherapi/nowcast/2.0/documentation` 字节等同），3.0=404「not supported by this product」→**nowcast 不设面**；册 765 的「nowcast 30,209B OK」即此页误读，本探针翻正。文档页影子比 sunrise 2.0 的诚实 404 更坏——朴素客户端把 200-OK 的 HTML 当 JSON 解析即死。
- 坑：**IDENTIFIABLE-UA 律**——met.no 条款要求例行用户自报身份（文档首页「Are you getting 403 Forbidden errors? Read the FAQ and check your User-Agent header!」）：SDK 默认 UA `agentdata/<ver> (+AGENTDATA_CONTACT)` 天然满足，禁浏览器 UA；条款同时要求缓存→TTL 1h。robots：`User-agent: *` 组空 Disallow=全放行（`/weatherapi/*` 禁只绑 Googlebot/AdsBot 组）。
- 辖域 **GLOBAL**（发证机关挪威、覆盖全球现象——GLEIF/EITI 同类）；限流 0.5/2；TTL 1h。

#### `met_no_weatherapi_sunrise` — MET Norway 逐日日出日落（0.3.100 E36）
- 命令：`agentdata esg met_no_weatherapi_sunrise --lat 59.91 --lon 10.75 --date 2026-12-08`
- 参数：`--lat`/`--lon`（必填，同上）、`--date`（`YYYY-MM-DD` 必填）、`--offset`（`+HH:MM`/`-HH:MM` UTC 偏移，可选——实测不带 200）。
- 返回（2026-12-09 真机，奥斯陆 2026-12-08）：`result={lat:59.91, lon:10.75, date:"2026-12-08", copyright:"MET Norway", licenseURL:"https://api.met.no/license_data.html", sun:{body:"Sun", sunrise:{time:"2026-12-08T08:03+00:00", azimuth:138.21}, sunset:{time:"2026-12-08T14:13+00:00", azimuth:221.72}, solarnoon:{time:"2026-12-08T11:08+00:00", disc_centre_elevation:7.35, visible:true}, solarmidnight:{time:"2026-12-07T23:08+00:00", disc_centre_elevation:-52.78, visible:false}}, params:{lat:59.91, lon:10.75, date:"2026-12-08"}}`。
- 坑：**ACCEPT-NEGOTIATION 律**——sunrise 3.0 只在 `Accept: application/json` 下说 JSON（op 级 headers 声明，E28 扩展）；2.0=诚实 404「The specified version number is end-of-lifed for this product」。许可自带：`licenseURL`=NLOD 2.0+CC BY 4.0（署名 MET Norway）。逐日不可变→TTL 24h；极夜/极昼点由上游自述（`visible:false`），不本地推断。
- 辖域 **GLOBAL**；限流 0.5/2；TTL 24h。

## 16. 0.3.104 新面真机用例（批 E38，2026-12-09/10 三面一发；册 769 energy 纵深；探针 tmp/probe-energy-03104/）

NESO（National Energy System Operator）Carbon Intensity API 三面（api.carbonintensity.org.uk，
keyless；CC BY 4.0——docs 首页逐字「Our API is licensed under the CC BY 4.0 license」+ 条款页
terms.carbonintensity.org.uk「License: CC BY 4.0」附三条件：不售卖/转授权 API 访问、不实质替代
NESO 核心用户体验、不暗示背书——SDK 消费形态天然合规）。**分通道窗限律**（实测 2026-12-10，翻正
文档/册 769 的「48 小时」）：/intensity 30 天跨度 OK、31 天 400「The date range you have specified
is greater than 31 days」；/regional/intensity 13 天 OK、14 天 400「greater than 14 days」；
/generation 32 天跨度仍 200（未触顶）。**未部署路由律**：/generation/date/{date}、/intensity/factor、
/intensity/statistics、区域 /ww 与 /{postcode} 变体回 400「Missing Authentication Token」=API 网关
无此路由（非鉴权墙）。**路由形**=/intensity/{from}/{to}——两值段、无字面 to 段（臆造字面 /to/ 段即
踩中上者；本批 SDK 实装时踩过一次、探针对照翻正）。答案以含 from 的半点开（00:00Z 起的窗自前日
23:30Z 开）、to 开区间；预报视界 ~48h 滚动、超出静默缺席。robots：api 主机 200 零规则。

#### `gb_carbon_intensity_intensity`
- 命令：`agentdata esg gb_carbon_intensity_intensity`
- 命令：`agentdata esg gb_carbon_intensity_intensity --from 2026-12-08T00:00Z --to 2026-12-09T00:00Z --limit 3`
- 实测：当前半点 2026-12-10T02:30Z→03:00Z forecast 60 / actual 54 / index low；窗 49 半点行。
- 行整形：{from, to, intensity: {forecast, actual, index}} verbatim——actual 半点结算后回填。

#### `gb_carbon_intensity_generation`
- 命令：`agentdata esg gb_carbon_intensity_generation`
- 命令：`agentdata esg gb_carbon_intensity_generation --from 2026-12-08T00:00Z --to 2026-12-09T00:00Z --limit 2`
- 实测：当前半点单对象（面归一单行）；窗 49 行×9 燃料 {fuel, perc}；`fuels` 清单随信封。

#### `gb_carbon_intensity_regional_intensity`
- 命令：`agentdata esg gb_carbon_intensity_regional_intensity --from 2026-12-08T00:00Z --to 2026-12-08T23:30Z --limit 2`
- 实测：3 半点行×18 区（14 DNO+England/Scotland/Wales+GB）；**区域通道无 actual**；**零预报是
  真数据**（苏格兰深夜 100% 风电 generationmix 合 100 → 0 gCO2/kWh），非哨兵；13 天跨度 OK、
  14 天 400 自述；单行 ~7KB。

命令面（三巷速查）：

```bash
agentdata esg gb_carbon_intensity_intensity
agentdata esg gb_carbon_intensity_generation
agentdata esg gb_carbon_intensity_regional_intensity --from 2026-12-08T00:00Z --to 2026-12-08T23:30Z --limit 2
```

## 17. 0.3.105 新面真机用例（批 E39，2026-12-10 九面一发；册 783 esg 补位；探针 tmp/probe-esg-03105/）

三源九面：US NWS ×4（**人用 API 例外律首例**——你册 770 的裁定第一次落进代码）、GBIF ×3、DE DWD ×2。

**人用 API 例外律（NWS）**：api.weather.gov/robots.txt 逐字 `User-agent: *` / `Disallow: /`（26B；探针
第一行先读、存 robots_api_weather_gov.body，之后才有任何 API 调用）。收录三件套——①robots 原文如上；
②文档化 REST：服务自发 OpenAPI 3.1 规格 api.weather.gov/openapi.json（122,897B）+ 文档页
weather.gov/documentation/services-web-api（逐字「…free for use for any purpose. As a public service of
the United States Government, we do not charge any fees for the usage of this service, although there
are reasonable rate limits in place to prevent abuse…」）；③许可：weather.gov/disclaimer 逐字「The
information on National Weather Service (NWS) Web pages are in the public domain, unless specifically
noted otherwise, and may be used without charge for any lawful purpose so long as you do not: 1) claim
it is your own…, 2) use it in a manner that implies an endorsement or affiliation with NOAA/NWS, or
3) modify its content and then present it as official government material.」。SDK 只调文档化端点、不做网页
遍历；API 契约强制要求可识别 User-Agent（OpenAPI securitySchemes.userAgent：「We require that all
consumers of the API include a User-Agent header… include contact information」——SDK 默认 UA
`agentdata/<版本> (+AGENTDATA_CONTACT)` 满足，建议设 AGENTDATA_CONTACT）。

**翻正册子的实测**：①GBIF 出现记录含 NC——册留的「全集许可分布审位」答案是「含」：Quercus robur
（taxonKey 2878688）1,743,637 条 = CC BY 4.0 864,762 + CC0 452,629 + **CC BY-NC 4.0 426,246（24%）**；
数据集 125,951 = CC0 66,549 / CC BY 49,873 / NC 9,475 / 未定 54——故出现记录面**默认只放开放许可**并在
信封报告无限制查询的许可分布与排除数；②GBIF 页帽=300（301/1000/1001 全回 300 行逐字节同）、
offset+limit≤100001；③册记「species/search count 53,200」是全清单（含重复/异名），骨干册为 10,230；
骨干分类册许可是 **CC BY 4.0**（非 CC0）；④DWD 的「Python urllib CERTIFICATE_VERIFY_FAILED」是
调研环境 CA 束陈旧的假墙——SDK 运行时（Python 3.14 默认上下文）链可验、curl 不带 -k 同判，永不钉
relaxed-SSL；⑤NWS 的 `/points/{point}/forecast` 未部署（404「is not a valid resource path」），预报是
points→gridpoints 两跳；⑥NWS 的 limit 参数已撤（400）、未知参数 400 点名——与 Elexon 的静默忽略相反。

#### `us_nws_alerts`
- 命令：`agentdata esg us_nws_alerts --severity Severe --limit 5`
- 实测：526 条单页（severity Extreme 1 / Severe 86 / Moderate 191 / Minor 247 / Unknown 1；含一条
  Test Message）；`--status actual` 滤掉 Test Message；`--param bogus=1` → 400「Query parameter
  "bogus" is not recognized」；`severity= extreme` → 400 自报枚举。

#### `us_nws_alert_counts`
- 命令：`agentdata esg us_nws_alert_counts`
- 实测：total 526 = land 100 + marine 426；regions AL 305/AT 45/GM 12…；areas PK 305/PZ 50/AM 31。

#### `us_nws_forecast`
- 命令：`agentdata esg us_nws_forecast --lat 38.8894 --lon -77.0352 --units si`
- 实测：grid LWX 97,71（radar KLWX；Washington, DC；America/New_York）→ 14 时段；纽约 OKX 33,42
  units si「Overnight: 7°C」；柏林（美国以外）=干净 404→会说话的 not_found。

#### `us_nws_station_observation`
- 命令：`agentdata esg us_nws_station_observation --station KIAD`
- 实测：Washington/Dulles 2026-12-10T09:30Z「Cloudy」；temperature 5 wmoUnit:degC、dewpoint 1
  wmoUnit:degC、windSpeed 0 wmoUnit:km_h-1（15 项展平）。

#### `gbif_species_search`
- 命令：`agentdata esg gbif_species_search --q "quercus robur" --rank SPECIES --status ACCEPTED --limit 3`
- 实测：骨干册 225 命中；首行 Quercus robur L. — SPECIES / Plantae / ACCEPTED / taxonKey 2878688。

#### `gbif_occurrence_search`
- 命令：`agentdata esg gbif_occurrence_search --taxon-key 2878688 --limit 3`
- 实测：默认开放许可 1,317,391 条；excluded_non_commercial 426,246；无限制 1,743,637 =
  CC_BY_4_0 864,762 + CC0_1_0 452,629 + CC_BY_NC_4_0 426,246；`scientific_name="Puma concolor"`
  = 14,874 开放 / 32,360 无限制（NC 17,486）。

#### `gbif_dataset_search`
- 命令：`agentdata esg gbif_dataset_search --q iNaturalist --limit 3`
- 实测：2,925 命中；页内许可混合（by-nc/4.0 ×2 + by/4.0 ×1）——逐行 license 照录。

#### `de_dwd_opendata_index`
- 命令：`agentdata esg de_dwd_opendata_index --path climate_environment/CDC/regional_averages_DE/monthly`
- 实测：3 目录 air_temperature_mean/ precipitation/ sunshine_duration/；根=README.txt + climate_environment/
  + weather/（14 报告族）。

#### `de_dwd_regional_averages`
- 命令：`agentdata esg de_dwd_regional_averages --resolution monthly --variable air_temperature_mean --period 12`
- 实测：145 年 1881–2025，Deutschland 0.92 → 3.17 °C（17 列）；年降水 1881 693.5 → 2025 642.0 mm；
  夏季日照 1951–2026 653.1 → 783.2 小时。

命令面（九巷速查）：

```bash
agentdata esg us_nws_alerts --severity Severe --limit 5
agentdata esg us_nws_alert_counts
agentdata esg us_nws_forecast --lat 38.8894 --lon -77.0352 --units si
agentdata esg us_nws_station_observation --station KIAD
agentdata esg gbif_species_search --q "quercus robur" --rank SPECIES --status ACCEPTED --limit 3
agentdata esg gbif_occurrence_search --taxon-key 2878688 --limit 3
agentdata esg gbif_dataset_search --q iNaturalist --limit 3
agentdata esg de_dwd_opendata_index --path climate_environment/CDC/regional_averages_DE/monthly
agentdata esg de_dwd_regional_averages --resolution monthly --variable air_temperature_mean --period 12
```

## 18. 0.3.118 E52 NOAA NCEI 日值一面（2026-12-18 首探 / 12-21 复测；E51 短名单幸存者；探针 tmp/probe-us-03118/）

新 provider `us_ncei`（www.ncei.noaa.gov/access/services；keyless；0.5 rps / burst 2 / 并发 1）。esg 24 → 25。
**无许可键**：数据服务无授权声明——首页无、`/access/policies` 404 页、NCEI 隐私页的 public-domain 句只限 Google Maps/Earth 的 KML/KMZ 展示、
NOAA disclaimer 经真浏览器读得只是「Disclaimer for external Web links」（证据存档 license_note/license_evidence 两键）。

### 18.1 `us_ncei_daily_summaries` — GHCN 日值汇总（0.3.118 生而平铺）
- 命令：`agentdata esg us_ncei_daily_summaries --stations USW00023174 --start-date 2026-01-01 --end-date 2026-01-05 --units metric`
- 参数：`--stations`（必填；逗号并多站，大写归一）·`--start-date`/`--end-date`（必填；YYYY-MM-DD 且日历真日本地墙，倒置拒）·`--data-types`（逗号并要素，大写归一）·`--units`（`standard`|`metric` 全词闭集）·`--limit`（1-500，默认 200）·`--offset`（>=0）——limit/offset 是整窗一发后的**本地切片**
- 返回：`result={total, count, offset, limit, columns[], units_applied, rows[{date, station, <要素小写>: 字符串}], params}`
- 律：**ARRAY-BODY 律**（裸 JSON 数组无信封；无行上限实测：单站十年 3,653 行 / 三站十年 10,959 行、按站分块日期升序）·**UNITS 律**（`standard`|`metric` 全词，`std` 上游 400 `Invalid units. Valid units are standard or metric.`；缺省=raw GHCN 十分位串，宽度 5 右对齐如 `"  178"`、`"   80"`、`"    1"`，SDK 去空白后照录、`units_applied`=`raw`）·**SILENT-DATATYPE-DROP 律**（TMAX,XXYY → 只回 TMAX 列，`columns` 即真相；不带 dataTypes 回该站全部要素：AWND/PRCP/TMAX/TMIN/WDF2/WDF5/WSF2/WSF5/WT01/WT08）·**200-EMPTY 律**（未知站答 `[]` 合法空答；**无站点查找面**——search 巷皆 400 Invalid search options，站 id 须取自别处的 GHCN 站表）·**HONEST-DATE 律**（坏日期上游 400 自述 `"Invalid ISO Date Time…"`，本地日历墙先拦）·**DEFAULT-IS-CSV 律**（无 `format=json` 答 `text/csv` 引号 CSV，与 format=csv 逐字节同）
- robots（逐字，arch/ncei_robots.txt）：`User-agent: *` / `Disallow: /data*` / `Disallow: /orders*` + `Allow: /data/oceans/coris/library*` + 6 条 `/access/crn/…` 禁则——`/access/services` 不在禁单；无 Crawl-delay
- 限流：无公布数字；数据巷实测 1.3–7.9 s（三站十年 679 KB 7.9 s），站页最慢 18 s（慢共享前端）；TTL 12h
