# procurement 第三方 API 集成设计（thirdparty-api-design）

> **2026-10-26 用户裁定：Node 孪生层撤除，实时查询收敛 Python 单栈**（`sdk/python/agentdata`，CLI=`agentdata`）。本册选型/机制/限流/缓存真源由 Python 实现承接。

> domain: procurement · 立册 2026-10-29（0.3.0 立轴，第七包）· 姐妹册：`procurement.md`（主档）/ `api.md`（对外契约总纲）
> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/procurement/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。
> 选型真源：`docs/research/领域数据源调研/api-expansion-roadmap.md`（P0 procurement 两件全 keyless）· 探针 `tmp/probe-procurement-face/`（2026-10-29）

## 1. 定位与边界

- procurement 域 thirdparty 面=**招投标/政府采购合同双边的实时单查**（公司×政府、供应商×买方），与批线快照（OCP 镜像件、COMPRANET 史料等 harvest 已收）互补不互替。
- keyless-only 裁定（2026-10-19）同守；机制全继承（callProvider/四元不可省/enrich_source/平铺两段式命令）。
- **0.3.0 立轴生而平铺**：无动词层、无糖衣、无冻结别名——`<域> <源>_<数据集>` 两段式 + 上游参数原名镜像（「动词层毫无意义」全域废除裁定，2026-10-23）。

## 2. 接入模式

两面全 B(b) 实时单查（wrap-first）；批线 bulk 件（PNCP 全量 JSON、SECOP 全库 5.66M）不占本册卡位——批线走 harvest 既有通道。

## 3. 选型判据（五问）

同 company 册 §3；本域特别问：**双边键质量**（买方/供应商各自的国家级注册号键：CNPJ/NIT）——决定能否与 company 域名册（RFB/RUES）直 join。

## 4. 候选卡片（0.3.0 落地，2026-10-29）

### 4.1 PNCP 巴西全国采购门户——P0：合同窗双边面（拉美第一源）
- `pncp.gov.br/api/consulta/v1/contratos`（keyless，Serpro 运维；SpringDoc 规格公开 `/v3/api-docs`）。
- 独家面：巴西**联邦+州+市三辖一门户**的合同级流（2026-09 单月窗 175,533 份实测）；行=买方 CNPJ×razaoSocial × 供应商 CNPJ/CPF × 四金额列（Inicial/Parcela/Global/Acumulado）×`numeroControlePNCP` 稳定键——与 RFB CNPJ 名册（company 域 rfb 批线）直 join。
- 已核坑（2026-10-29 真机）：**`tamanhoPagina` 有坑勿自造**（规格虽有该参数，自造值 400——默认 500 即用）；`dataInicial`/`dataFinal`/`pagina` 必填（无窗=400）；日期两形 `YYYYMMDD`/`YYYY-MM-DD` 都收（本层归一送紧凑）；`cnpjOrgao` 买方过滤可选 14 位。
- PII 红线：`tipoPessoa=PF`（个人供应商，含 subcontracted 槽）行的 CPF 与人名不回——置 None + `fornecedorMascarado:true` 明示；PJ（含 MEI）按上游语义照回（CNPJ=公开商业登记键）。

### 4.2 SECOP II 哥伦比亚电子合同——P0：Socrata 双边面（第 19 国三面闭环姊妹源）
- `datos.gov.co/resource/jbjy-vk9h.json`（keyless Socrata/SODA；非 CKAN——co-rues-socrata-recipe 册先例）。
- 独家面：哥伦比亚**全库 5,665,176 份电子合同**（2026-10-29 实测 count）；行=买方 NIT×供应商 NIT/CC × 金额族（contrato/facturado/pagado/pendiente）×`id_contrato` 稳定键——与 RUES 名册（company 域 co_rues_socrata 面）同键直 join。
- 已核坑（2026-10-29 真机）：**Socrata 数组直出无 total 回显**（翻页走 `$offset`；全库 count 另探 `$select=count`）；`$order` 值域=列名[ ASC|DESC]（`… DESC NULL LAST` 形 400——SoQL 不吃 NULLS 语法）；`$where` 裸 SoQL 透传不设本地墙（dgcomp 裸 DSL 同型先例）。
- PII 红线：`tipodocproveedor` 为个人证件型（Cédula de Ciudadanía/Extranjería、Pasaporte、NUIP、Tarjeta de Identidad）行的 `documento_proveedor` 与供应商人名不回；NIT（公司税号）行照回。

### 4.3 世行授标通知流——P1：MDB 买方宇宙通知面（0.3.6 增批）
- `search.worldbank.org/api/v2/procnotices`（keyless；`format=json&notice_type=Contract+Award`）。
- 独家面：**全量 313,071 条授标通知、100+ 国 IBRD/IDA 发展项目**——国别采购面之外的 MDB 买方宇宙（中资承包商中标流=尽调/除名交叉对照场景直连）；供方键=notice_text 内嵌段 `Awarded Firm(s): NAME (SUPP_ID)` regex 抽出（厂商名+**世行供方号**——与世行除名表 SUPP_ID 同键）。
- 已核坑（2026-10-29 真机）：`total` 是**字符串**回显（"313071"）非数——本层转 int、非数形不冒充；过滤参数带引号形（`%22…%22`）**假零命中**——上游怪癖记档不代偿；部分通知无授标段（货物类常缺）——`awarded_firms:[]` 为合法空。
- PII 红线：`notice_text` 本体不回行面（内嵌联系地址/电话不入面）——面值=名+供方号+项目轴。

### 4.4 纽约州开放数据 Socrata 三面——P1：州级 keyless 首验证（0.3.6 双面增批；0.3.12 第三件）
- `data.ny.gov/resource/ehig-g5x3.json`（ABO 州属当局合同 275,763 行）+ `twsw-2mqa.json`（MTA 采购 107,503 行）+ `rb9h-9fit.json`（OGS D&C 付款 69,221 行，0.3.12 增批）；keyless SODA。
- 独家面：**州属当局/交通两买方宇宙**（ABO 全州 authorities 族+MTA）——联邦 USAspending 之外的州级信号流；ABO 行=authority_name 买方 × vendor_name+全址 × 四金额列 × MWBE/NYS 优先采购旗族；MTA 行买方恒 MTA、`vendor_is_nys_or_fbe` 旗。
- 已核坑（2026-10-29 真机）：Socrata 无 total 回显（secop 同契约）；**float 强转陷阱**（transaction_number 无 `$select` 投影时出 `6.00E+14` 科学计数形——行面照上游原样回，精确数值键场景用 where/order 收窄另探）；标识=**name+address walk（无 UEI/DUNS）**——与国别采购面弱一档，档卡记明。
- PII 红线：供方=企业行（公开合同授予记录），无个人证件列——本面无遮蔽槽。
- OGS 第三件（0.3.12 增批，2026-10-30 真机）：`rb9h-9fit` 七列——contractnumber/vendor/typeofservice/paymentamount/fiscalyear（"2014-2015" 财年形）/quarter/county；**无地址列**（name walk 单键，contractnumber+vendor+quarter 组合定位一行付款）；买方恒 OGS——与 ABO/MTA 双面拼齐纽约州三买方宇宙；付款行历史事实 TTL 7 天（合同/采购行 24h 不变）。

### 4.5 UNGM 联合国全球市场授标搜索——P1：UN 机构买方宇宙授标面（0.3.12 增批）
- `www.ungm.org/Public/ContractAward/PublicSearch`（keyless 公共搜索；ASP.NET MVC 站——非 REST，行族藏 HTML）。
- 独家面：**全库 ~50,035 条授标、UN 机构买方宇宙**（UNDP/UNFPA/ILO/UNOPS…）×全球供方——多边机构采购面首件（世行 procnotices 是 MDB 流，UN 系只此一家公共面）；行=`data-contractawardid` 稳定键 + title/vendor/award_date/agency/reference/supplier_country 六槽。
- 已核坑（2026-10-30 真机，探针 `tmp/probe-ungm-nyogs/`）：①**UA 指纹门**——缺省 SDK/curl UA 403（134B 小桩），全浏览器 UA 200（FAA 同族）；②**ASP.NET 反伪造配对**——GET 搜索页收 `Set-Cookie: __RequestVerificationToken`（会话 cookie）+页内 hidden 域 token，POST 须带 Cookie+RequestVerificationToken 双头（裸 POST=400）；③**请求体必须浏览器 `buildOptions()` 全 15 字段形状且 `SortField` 恒非空**——`null` 值服务端 500（浏览器缺省 "AwardDate"）；④响应=HTML 行族+尾 script `#searchTotal` total 回显——行面正则解析（vendor 与 agency 同 class 按槽序区分）。
- PII 红线：供方=企业行（公开授标记录）+供应商国家；无个人证件列——本面无遮蔽槽。
- 会话经济（provider 层内建）：反伪造配对以合成键进磁盘缓存 **15 分钟复用**（二搜零 bootstrap）；400=配对过期→弃缓存重采一次再发。

## 5. 划转 / 排除 / 暂缓记录（防翻案索引）

- **TED v3 / UK FTS+CF / CanadaBuys**：已收 company 域（英欧加面）——本域不重复开面，跨域面归 company 系历史先例（0.1.13/0.1.18）。
- **UNGM 翻案修正（0.3.12）**：0.3.6 曾把 UNGM 记入上行「已收 company 域」系误记——company 域从未有 UNGM 面（harvest 探针册 ungm-contract-award-search-recipe 是采集探针非 SDK 面）；0.3.12 经逆向（UA 门/反伪造/SortField 三关）定谳 keyless 可面化，入本域为 `ungm_contract_awards`（§4.5）。
- **COMPRASMX（墨）**：SPA 壳 2023+ 断档、bulk 史料件已收批线（mx-compranet-bulk-recipe）——实时面暂缓。
- **智 OCDS / 厄 SuperCias / 秘 SUNAT**：批线镜像/下载件已收，无点查 API 面需求——不入册。
- **WB projectsapi procpackage**：三次连接重置（projects 端点正常，疑路径级拦截）——procnotices 面已覆盖授标流，项目级 API 恢复后再议。
- **NY OSC Open Book（wwe2 CFM）**：导出端点 200 但体须 JS checklist 态/浏览器会话（CDP 二期同 KBO 类）——Socrata 双面已覆盖州级采购，全州支出十九年 bulk 件留批线。
- **CanadaBuys 记录修正（0.3.111 E45，2026-12-16）**：上文首条记「TED v3 / UK FTS+CF / CanadaBuys 已收 company 域」——经核 SDK 内并无 CanadaBuys 面（company 域在 open.canada.ca 上只有 `ca_osb` 的 CCAA 档案面）；E45 的 `ca_opencanada_ckan` 是**目录面**（只列文件、不读文件，§9.1）。CanadaBuys CSV 文件巷（canadabuys.canada.ca，robots `*` 组 `Disallow: /`，仅放行两家搜索引擎——源册记「robots 404 无禁」是漏读）是否把人用 API 例外律从「文档化 REST API」扩展到「批量文件」，册770 裁定未覆盖——**待用户裁定**，面止步于 URL。
- **BOAMP 入册（0.3.111 E45）——人用 API 例外律第三例**（E39 NWS、E41 NDW 后）：boamp-datadila.opendatasoft.com 的 robots `*` 组 `Disallow: /api/`（源册记「API 明开」是漏读）。面只调发布方在国家开放数据门户登记为正式 API 的端点（data.gouv.fr「API BOAMP」，id 587ccbcd88ee382c669b81a4，Premier ministre，licence fr-lo；页面 2026-12-16 实测 200，正文含「Licence Ouverte / Etalab」），不做网页遍历；三件证据存档 `tmp/probe-procurement-03111/`（robots 逐字体 `robots_boamp-datadila.opendatasoft.com.body`、门户记录档 `datagouv_search_boamp.json`）。证据缺口如实记：API 自身目录元数据的 license 字段为 null。
- **DOFFIN / Hilma 许可无键（0.3.111 E45）**：两站均为纯 JS 应用，页面与 bundle 内无可读复用声明（Hilma 的正文走须客户端凭证的 CMS 接口，keyless 负不取）——按「无许可声明不挂许可键」先例处理，登记册记证据缺口。

## 6. 限流与封装机制

- pncp：1 rps / burst 2（Serpro 未公布配额，保守档）；TTL 7 天（合同窗历史月稳定、近期窗缓变）。
- secop：1 rps / burst 2（匿名 Socrata 节流保守档）；TTL 24h（合同行随 `ultima_actualizacion` 缓变）。
- wb_proc：1 rps / burst 2（无公布配额保守档）；TTL 7 天（`notice_status=Published` 后不可变）。
- ny_open_data：1 rps / burst 2（匿名 Socrata 保守档）；TTL 24h（ABO/MTA 合同/采购行随状态缓变）、OGS 付款行 7 天（历史事实）。
- ungm：0.5 rps / burst 2（无公布配额保守档+两步流 bootstrap 前置更重）；TTL 7 天（授标为已发生事实；反伪造配对缓存 15 分钟独立于数据缓存）。
- 六件套继承（429 退避/熔断/UA/缓存/TTL/错误归一）；`limit` 礼貌档 1-500（Socrata 匿名档）、`rows` 1-100（procnotices）、`page_size` 1-100（UNGM 站缺省 15）。transport 扩⑧（extra_headers 逐请求头+set_cookie 回捕，0.3.12）为 UNGM 的 UA 门+配对流而立——golden 向量四参签名零扰动。
- **0.3.111 E45 四 provider（2026-12-16，robots 通读后钉）**：
  - `no_doffin`：1 rps / burst 2（api.doffin.no 的 robots.txt 是 404 JSON 壳=无规则，无 Crawl-delay）；TTL search 1h、notice 30d（公告发布即史实）；`--limit` 礼貌档 1-200（上游认 1-1000，200 档答案约 344KB）。
  - `gb_cf`：**0.1 rps / burst 1**，concurrency 1（整站限流无公布数字：Server: awselb，实测见 rate-limits v1.95——匀速跑 26 发通过、第 27 发 429 + Retry-After 120，60 s 后放行、再 9 发又触发；无间隔连发第 28 发被拒；7.8 s/8.2 s 间距两巷净。一次 gb_cf_notices=2–3 发（bootstrap GET + POST + 可选的页 GET）→ 0.1 rps 即一发/10 秒；TTL：检索页 15min（面级显式缓存）、公告详情 1h、OCDS 15min；robots.txt 404 页=无规则；op 级缓存关闭在 bootstrap/POST（单次 token 在体内），检索结果由面按条件+页缓存）。
  - `fr_boamp`：1 rps / burst 2（无 Crawl-delay）；TTL records 1h、counts 6h（日更流）；`--limit` 1-100=上游页顶，`--offset`+`--limit` ≤ 10,000=上游窗口顶，两顶都在线上游答 400、面先拦。
  - `fi_hilma`：1 rps / burst 2（robots.txt 404 JSON 壳）；TTL 1h；timeout 120s；`--limit` 礼貌档 1-500（上游 1,000，超限附内部端点 nextLink，面永不跟随）、`--offset` ≤ 100,000（上游顶）。
  - `ca_opencanada`：**0.05 rps / burst 1**——robots `*` 组 `Crawl-delay: 20`（源册只数了 73 条 Drupal 内部禁则、漏了这一行），全 SDK 最慢档；`hostRate` 与 company 域 `ca_osb`（同一主机，0.3.43 起钉的 0.5 rps 早于这次通读）共用一个主机桶，两个 provider 相加仍是一发/20 秒；TTL 24h；op 级浏览器头套（扩展 8b）应对间歇性连接重置门（§9.1）。

## 7. 扁平面板（0.3.0 立轴 + 0.3.6/0.3.12 增批，生而平铺）

| 面 | 命令 | 上游 | 键 |
|---|---|---|---|
| `br_pncp_contracts` | `agentdata procurement br_pncp_contracts --data-inicial 20260901 --data-final 20260930` | PNCP contratos 窗查 | 买方 CNPJ × 供应商 CNPJ（PF 遮蔽） |
| `co_secop_contracts` | `agentdata procurement co_secop_contracts --limit 5` | SECOP II SODA $-参数 | 买方 NIT × 供应商 NIT/CC（个人证件遮蔽） |
| `wb_procnotices` | `agentdata procurement wb_procnotices --rows 5` | WB procnotices 通知流 | awarded_firms[]{name, supp_id}（×世行除名表同键） |
| `ny_abo_contracts` | `agentdata procurement ny_abo_contracts --limit 5` | NY ABO SODA ehig-g5x3 | authority_name × vendor_name+全址 |
| `ny_mta_procurements` | `agentdata procurement ny_mta_procurements --limit 5` | NY MTA SODA twsw-2mqa | MTA × vendor_name（优先采购旗） |
| `ungm_contract_awards` | `agentdata procurement ungm_contract_awards --supplier DELTA` | UNGM PublicSearch POST | contractawardid × agency × vendor（供应商国家） |
| `ny_ogs_payments` | `agentdata procurement ny_ogs_payments --limit 5` | NY OGS SODA rb9h-9fit | OGS × contractnumber × vendor×paymentamount |
| `ca_opencanada_ckan`（0.3.111） | `agentdata procurement ca_opencanada_ckan --organization pwgsc-tpsgc --limit 3` | open.canada.ca CKAN package_search | 数据集 × 发布方 × 许可 × 资源文件 URL（只列不读） |
| `fi_hilma_notices`（0.3.111） | `agentdata procurement fi_hilma_notices --kind contract_award --limit 5` | Hilma 搜索代理（Azure Search OData 前门） | 买方 Y-tunnus × winners[{name, business_id}] |
| `fr_boamp_ods`（0.3.111） | `agentdata procurement fr_boamp_ods --q pavage --limit 5` | BOAMP OpenDataSoft v2.1 records | 买方名 × titulaire[]（公告 idweb 稳定键） |
| `fr_boamp_counts`（0.3.111） | `agentdata procurement fr_boamp_counts --by departement --published-from 2026-01-01 --limit 10` | 同端点 group_by + count(*) | 分值 × 计数（九个分组字段） |
| `no_doffin_search`（0.3.111） | `agentdata procurement no_doffin_search --search vei --limit 5` | DOFFIN search-api（SPA 自己的请求体） | 买方 organizationId × 公告 id（2024-111295 形稳定键） |
| `no_doffin_notice`（0.3.111） | `agentdata procurement no_doffin_notice --id 2024-111295` | DOFFIN notices-api/notices/{id} | awarded[] × 投标数 × TED id × CPV 码族 |
| `gb_cf_notice`（0.3.117） | `agentdata procurement gb_cf_notice --id 152533cb-d870-4f27-ba44-9882d402bb6f` | v2 get_published_notice/json/{guid} | 公告 × awards[]{supplier, ch_number}（中标方公司号） |
| `gb_cf_notices`（0.3.117） | `agentdata procurement gb_cf_notices --keywords software --limit 5` | 站内检索会话流（GET /Search token+cookie → POST → /Search/Results） | 公告 id GUID × title/buyer/stage/status/value/suppliers[] |
| `gb_cf_ocds_releases`（0.3.117） | `agentdata procurement gb_cf_ocds_releases --published-from 2026-12-18T10:00:00Z --published-to 2026-12-18T11:00:00Z --limit 20` | OCDS 1.1 releases package（窗+游标） | release × buyer × parties/GB-COH 公司号 × awards |

## 8. 扁平面板真机用例（2026-10-29 准入探针 + 2026-10-30 0.3.12 增批，逐面一发）

#### `br_pncp_contracts` — 巴西全国采购合同窗（0.3.0 生而平铺）
- 命令：`agentdata procurement br_pncp_contracts --data-inicial 20260901 --data-final 20260930 --pagina 1`
- 参数：`--data-inicial`/`--data-final`（发布窗两端，YYYYMMDD 或 YYYY-MM-DD 两形都收，必填）、`--pagina`（1 起翻页，每页 500 行=上游默认，默认 1）、`--cnpj-orgao`（买方 14 位 CNPJ 过滤，可选）——全部上游原名镜像（dataInicial/dataFinal/pagina/cnpjOrgao）。
- 返回：`result={total:175533, total_paginas:352, paginas_restantes:351, count:500, rows:[{numeroControlePNCP:"稳定键", anoContrato, categoria, tipoContrato, orgaoEntidade:{cnpj,razaoSocial,esfera,poder}, unidadeOrgao:{uf,municipio}, tipoPessoa:"PJ"|"PF", niFornecedor:"供应商 CNPJ/CPF", nomeRazaoSocialFornecedor, valorInicial/valorParcela/valorGlobal/valorAcumulado, dataAssinatura, dataVigenciaInicio/Fim, objetoContrato:"标的全文", fornecedorMascarado:false}×500]}`。
- 坑：**`tamanhoPagina` 自造值 400**（规格虽有参数——500 默认即用，面不暴露）；日期窗必填（无窗=400）；`pagina` 超界回 0 行 + `empty:true`（合法答案非错误）；PF 供应商行 `niFornecedor`/`nomeRazaoSocialFornecedor` 置 None + `fornecedorMascarado:true`（分包槽 subContratado 同规则）。

#### `co_secop_contracts` — 哥伦比亚 SECOP II 电子合同（0.3.0 生而平铺）
- 命令：`agentdata procurement co_secop_contracts --where "upper(nombre_entidad) like '%MINISTERIO%'" --limit 5`
- 参数：`--where`（裸 SoQL `$where` 原名通道，逐字透传）、`--limit`（1-500 礼貌档，默认 20）、`--offset`（≥0 翻页，默认 0）、`--order`（列名[ ASC|DESC]，默认 ultima_actualizacion 降序无效参省略）。
- 返回：`result={count:5, limit_applied:5, rows:[{nombre_entidad, nit_entidad:"买方 NIT", departamento, ciudad, orden, sector, rama, proceso_de_compra, id_contrato:"稳定键", estado_contrato, tipo_de_contrato, modalidad_de_contratacion, fecha_de_firma/inicio/fin, tipodocproveedor, documento_proveedor:"供应商 NIT/CC", proveedor_adjudicado, es_pyme, valor_del_contrato/facturado/pagado/pendiente_de_pago, proveedorMascarado:false}×5]}`——88 列收窄为双边+金额+状态骨架，上游列名原样。
- 坑：**Socrata 无 total 回显**（本页 count 只表本页；全库 5.66M 须 `$select=count` 另探——本面不冒充总数）；`$order` 不吃 `NULLS` 语法（`DESC NULL LAST` 形 400）；个人证件型供应商行 `documento_proveedor`/`proveedor_adjudicado` 置 None + `proveedorMascarado:true`；`$where` 里 `%`/`_` 元字符用户输入原样生效（LIKE 语义）。

#### `wb_procnotices` — 世行授标通知流（0.3.6 生而平铺）
- 命令：`agentdata procurement wb_procnotices --rows 5`
- 参数：`--notice-type`（上游原名 notice_type，缺省 Contract Award——其他通知型上游自述值域透传）、`--rows`（页大小 1-100 礼貌档，默认 10）、`--os`（offset 原名，≥0，默认 0）。
- 返回：`result={total:313071, count:5, rows:[{id:"OP004xxxxx 稳定键", notice_type, noticedate:"28-Oct-2026 形", notice_status, project_ctry_name, project_id:"P 键", project_name, bid_reference_no, bid_description, procurement_group, procurement_method_code/name, submission_date, awarded_firms:[{name:"厂商名", supp_id:"世行供方号"}]}×5]}`——15 键收窄 13+解析列；notice_text 不回（内嵌联系地址/电话不入面）。
- 坑：`total` 字符串回显本层转 int；过滤参带引号形（`%22…%22`）假零命中记档不代偿；部分通知无授标段——`awarded_firms:[]` 合法空；supp_id 与世行除名表同键=「中标流×除名」交叉对照。

#### `ny_abo_contracts` — 纽约州属当局合同（0.3.6 生而平铺）
- 命令：`agentdata procurement ny_abo_contracts --where "upper(vendor_name) like '%DELTA%'" --limit 5`
- 参数：`--where`（裸 SoQL `$where` 原名通道）、`--limit`（1-500 礼貌档，默认 20）、`--offset`（≥0 翻页，默认 0）、`--order`（列名[ ASC|DESC]）。
- 返回：`result={count:5, limit_applied:5, rows:[{authority_name:"买方当局", vendor_name, vendor_address_1/city/state/postal_code/country, contract_amount, amount_expended_for_fiscal_year, amount_expended_to_date, current_or_outstanding_balance, award_date, begin_date, renewal_date, fiscal_year_end_date, status, type_of_procurement, award_process, number_of_bids_or_proposals_received, solicited_mwbe, vendor_is_a_mwbe, nys_or_foreign_business_enterprise, procurement_description, exempt_from_publishing}×5]}`——上游 25 列照回。
- 坑：**无 UEI/DUNS——name+address walk 标识**（档卡记明，弱于国别采购面强键）；Socrata 无 total 回显；`$order` 不吃 NULLS 语法。

#### `ny_mta_procurements` — 纽约 MTA 采购（0.3.6 生而平铺）
- 命令：`agentdata procurement ny_mta_procurements --where "upper(vendor_name) like '%SKANSKA%'" --limit 5`
- 参数：同 `ny_abo_contracts`（$-参数四件套原名，同一 provider 双 op）。
- 返回：`result={count:5, limit_applied:5, rows:[{vendor_name, address_line_1, city, state, postal_code, zip_code_plus_4, country, contract_amount, amount_expended_for_fiscal_year, amount_expended_to_date, current_or_outstanding_balance, award_date, begin_date, end_date, fiscal_year_end_date, status, type_of_procurement, award_process, transaction_number, number_of_bids_or_proposals_received, number_of_mwbe_proposals, solicited_mwbe, vendor_is_a_mwbe, vendor_is_nys_or_fbe, exempt_from_article_4c}×5]}`——上游 27 列照回；买方恒 MTA（无 authority_name 列是上游形状非缺数）。
- 坑：**transaction_number float 强转科学计数形**（`6.00E+14`）——行面照上游原样回，精确数值键场景用 where/order 收窄另探；其余同 ny_abo。

#### `ungm_contract_awards` — 联合国全球市场授标搜索（0.3.12 生而平铺）
- 命令：`agentdata procurement ungm_contract_awards --supplier DELTA`
- 参数：`--supplier`（供方名过滤，上游原名 Supplier）、`--title`/`--reference`（Title/Reference 文本过滤）、`--award-from`/`--award-to`（AwardFrom/AwardTo 授标日期窗，站选择器 dd-MMM-yyyy 形）、`--countries`/`--agencies`/`--unspscs`（Countries[]/Agencies[]/UNSPSCs[] 列表过滤，nargs +）、`--page-index`（PageIndex，1 起）、`--page-size`（PageSize，1-100 礼貌档，站缺省 15）、`--sort-field`（SortField，缺省 AwardDate）、`--sort-ascending`（SortAscending，缺省 false=最新在前）——15 字段全形状体镜像浏览器 `buildOptions()`。
- 返回：`result={total:50035, count:15, rows:[{id:"160384 授标稳定键", title, vendor:"供方名", award_date:"19-Oct-2026 形", agency:"ILO/UNOPS/UNDP…", reference:"rfx_* 键或 None", supplier_country}×15]}`——HTML 行族正则解析（六槽空=None 不冒充）+尾 script total 回显；实体还原（`&amp;`→`&`）。
- 坑：**UA 指纹门**（缺省 UA 403——provider 层内建浏览器 UA 覆盖）；**反伪造配对**（GET 收 cookie+页内 token → POST 双头——provider 层 15 分钟缓存复用、400 自动重采）；**SortField 恒非空**（null=服务端 500，本层缺省 AwardDate 钉死）；vendor 与 agency 同 class 按槽序区分（第 2 槽=vendor、第 4 槽=agency）。
- 细节：会话配对缓存与数据缓存分键（`("ungm","antiforgery_session")` 合成键 vs op 键）；缺省无过滤一发=全库最新 15 条（total ~50,035 回显）。

#### `ny_ogs_payments` — 纽约州总务署 D&C 付款（0.3.12 生而平铺）
- 命令：`agentdata procurement ny_ogs_payments --where "upper(vendor) like '%HIGHLAND%'" --limit 5`
- 参数：同 `ny_abo_contracts`（$-参数四件套原名，同一 provider 第三 op）。
- 返回：`result={count:5, limit_applied:5, rows:[{contractnumber:"OGS01-D0S1047-1140247 稳定键", vendor:"供方名", typeofservice, paymentamount:"13014.00", fiscalyear:"2014-2015 财年形", quarter, county}×5]}`——上游七列照回；买方恒 OGS（无买方列是上游形状非缺数）。
- 坑：**无地址列——name walk 单键**（弱于 ABO 全址一档；contractnumber+vendor+quarter 组合定位一行付款）；Socrata 无 total 回显；`$order` 不吃 NULLS 语法——均同 NY 双面契约。

## 9. 0.3.111 E45 发达采购线纵深六面（2026-12-16；册777 + 册781 在队四枚落码并深挖）

> 辖域：CA / FI / FR / NO（四国均已持有，辖域数不变）；procurement 7→13、provider 261→265、面 457→463、counts.license 59→62。
> 选型：路线图「消化在队 → 薄域纵深」——采购是校准后最薄域（7 面）；四源均为发达经济体国家门户、全 keyless。
> 探针：`tmp/probe-procurement-03111/`（probe1–19、number_audit/number_audit2、gen_fixtures、sdk_channel2 系——脚本全保留）。

### 9.0 证据纪律成例：源册三处错记 + 首稿十二处错

- **robots 通读翻出源册三处错记**（每台主机调 API 前读全文、按体不按状态码判）：① boamp-datadila.opendatasoft.com `*` 组 `Disallow: /api/`（源册记「API 明开」）→ 人用 API 例外律第三例；② open.canada.ca `Crawl-delay: 20`（源册只数了 73 条 Disallow）→ 0.05 rps；③ canadabuys.canada.ca `*` 组 `Disallow: /`（源册记「robots 404 无禁」）→ CSV 文件巷不取。
- **源册被实测推翻八处**（落码前）：DOFFIN 的 `searchText` 是死键（「bygg 162,530 条」实为全库）、页大小并非恒 10、单件路径未证；BOAMP v1 对非法 where 静默丢弃、日期字面量须单引号；Hilma 的 `$skip`/`$orderby`/`$filter` 实测生效（源册记「被静默忽略」）、全文键是 `search=`。
- **首稿十二处被审计纠出**（落码后——每个数字从指名存档体机算，`number_audit.py`/`number_audit2.py`）：

| 律 | 首稿所写 | 存档所示 | 发现于 |
|---|---|---|---|
| KIND 补集律 | 五种 kind 构成全库 | 前五类相加 165,241，与总数差 200=第六类 `NationalNotices`（type 码 9904） | probe15 补集过滤 |
| 前导零律 | departement「2–3 位」 | 01–09 省只存无前导零形（2026 年 `6` 3,218 / `1` 1,367 条，`08` 全年 1 条对 `8` 877 条），科西嘉存 `20A`/`20B`——墙把发布方自己的拼写拒在门外 | probe16 |
| 展平标段律 | （未见） | 多值字段重复取值（存档行 26-120923 的 titulaire 两见 EUROPE SERVICE SAS） | 夹具生成器 |
| 空中标方律 | （未见） | titulaire 数组可在真名旁混空串（全史 305 条，条条有真中标方、单条最多 49 个空元素），group_by 把空串炸成独立分组 | CLI 门活体跑出「(none) 305」 |
| select 计数律 | 24 / 25 / 74 字段 | 23 / 23 / 57（机算） | 数字审计 |
| 包重律 | 单包约 70KB、资源 29 键 | 联邦六包各 10–40KB（合计 170KB）、资源 28–29 键 | 数字审计 |
| facet 权重律 | 「10 条答案约 120KB」 | 1 条答案即 124KB（bygg 10 条 142KB、未过滤 10 条 219KB） | 数字审计 |
| 间歇门律 | 确定性的「栈×头套」门 | 同一批头在下一个时间窗全过（probe14 干净对照）——门随时窗开合 | probe14 |
| 主机拼写律 | `canadbuys.canada.ca` | `canadabuys.canada.ca` | 数字审计 |
| 信封律 | （未测） | 两个面把传输信封 `_meta` 漏进了 result（字典推导按键/按值笔误） | 测试首跑 |
| 分发律 | （未测） | CLI lambda 传 `notice_id=`，面形参却是 `id`——`no_doffin_notice` 走 CLI 即 TypeError | 测试首跑 |
| 日历律 | （未测） | `2026-02-30` 过了正则；一个模块抛裸 ValueError | 测试首跑 |

- **差点改错的一处（记以自警）**：审计时把 `hilma_full_top2.json`（probe8 的 58 字段 `$select` 档）当成未加 select 的全行，差点把对的「86 字段」改成错的「58」——未加 select 的行确为 86 键（`hilma_top5_full.json`），错的只是它的重量。此后本批每个数字都指名出处档。
- **夹具生成律**：`tests/test_flat_03111.py` 的夹具块由 `gen_fixtures.py` 从存档体生成（带 BEGIN/END 标记可重跑）——手敲过一版，对照存档后错处包括描述长度、不存在的地点码与战略标签、被缩写成缩写的 133 字符买方名、编造的资源 id。

### 9.1 `ca_opencanada_ckan` — 加拿大开放数据目录的采购数据集族（目录面，只列不读）

- 命令：`agentdata procurement ca_opencanada_ckan --organization pwgsc-tpsgc --limit 3`
- 参数：`--q`（目录检索，缺省 `tender notices`）、`--organization`（CKAN 机构名 → `fq=organization:<name>`；`pwgsc-tpsgc`=加拿大公共服务的采购部门 Public Services and Procurement Canada）、`--sort`（relevance / modified_desc / modified_asc / published_desc；relevance 不发 sort 参数）、`--limit`（1-100，缺省 20）、`--offset`。
- 返回：`result={total:6, count:3, offset, limit_applied, rows:[{id, name, title, title_fr, organization, organization_name, license_id, license_title, license_url, published, modified, frequency, jurisdiction, num_resources, ready_to_publish, notes_excerpt, resources_listed, resources:[{id, name, name_fr, format, language, url, date_published, last_modified, size, resource_type, state}]}×3], params}`——每包的资源清单截 40 条（魁北克 SEAO 包列 448 条）。
- **目录即面律**：本面答的是「哪些采购数据集族存在、谁发布、什么许可、含哪些文件（CSV/XML/HTML）与 URL」，不读文件。现行 CanadaBuys 的 9 个 CSV 在 canadabuys.canada.ca，其 robots `*` 组 `Disallow: /`——批量文件是否适用人用 API 例外律待用户裁定，面止步于 URL。
- **Crawl-delay 律**：robots `Crawl-delay: 20` → 0.05 rps/burst 1（全 SDK 最慢档）；与 company 域 `ca_osb` 同主机共用桶。一发 `package_search` 自带资源清单（**一发律**：绝不串联 `package_show`，每请求 20 秒）。
- **间歇门律**：probe10 窗口内 urllib（OpenSSL 栈）带 SDK 两枚标准头被连接重置、同栈带全浏览器头套 200、curl（schannel 栈）两种头都 200；probe14 干净对照里 SDK 头在新旧路径全过——门随时窗开合。op 保留浏览器头套（扩展 8b，唯一在关闭窗内测得通过的形态）；复位穿过来时传输层重试两次后抛 `upstream_unavailable`。
- **带内许可律**：每个包自带 `license_id=ca-ogl-lgo`、`license_title="Open Government Licence - Canada"`、`license_url`；许可页 2026-12-16 实测 200，正文「a non-exclusive licence to use the Information, including for commercial purposes」。
- **发布方律**：`fq=organization:pwgsc-tpsgc` 恰答六族——CanadaBuys 招标公告（12 资源，日更）、授标公告（10，日更）、合同史（24，月更）、两归档族（11 / 18）、GSIN 表（2）；不带 fq 答八条（含魁北克 SEAO，CC BY 4.0）。
- 细节：包重 10–40KB/个（未过滤 8 条应答 572KB，主要是 SEAO 的 448 资源）；错误形状——未知 id 404 JSON、`rows=abc` 409、未知 action 400 文本体（面一律归 `upstream_unavailable`）。

### 9.2 `fi_hilma_notices` — 芬兰 Hilma 国家采购公告（搜索代理）

- 命令：`agentdata procurement fi_hilma_notices --kind contract_award --limit 5`
- 参数：`--search`（全文，上游键 `search=`）、`--kind`（六类闭集：contract_notice / contract_award / prior_information / procurement_plan / modification / national_notice → `mainType eq`）、`--buyer-id`（芬兰 Y-tunnus，`NNNNNNN-N` 形）、`--small`/`--framework`/`--national`/`--eu`（四个布尔过滤）、`--min-value`（estimatedValue 下限）、`--published-from`/`--published-to`（整天窗，止日发 `lt 次日`）/`--deadline-from`、`--sort`（published_desc / published_asc / deadline_asc / value_desc）、`--full`、`--limit`（1-500，缺省 20）、`--offset`（≤100,000）。
- 返回：`result={total:45263, count, offset, limit_applied, full, rows:[{id, document_id, notice_number, eforms_id, kind, type_code, published, deadline, title_fi/sv/en, buyer, buyer_id, procurement_type, procurement_types, cpv_codes, estimated_value, currency, award_amount, award_currency, winners:[{name, business_id}], ted_id, is_eforms, is_cancelled, is_corrigendum, framework_agreement}], params}`；`--full` 加 description_fi/sv/en/other、buyer_address、nuts、13 个战略采购旗、lots（每个标段 21 字段，含自身的 award_amount/tenders_received/winners）。
- **Azure 代理律**：`@odata.context` 自曝后端是 Azure AI Search 索引 `eformnotices-v2`；端点是它的 OData 前门，`$filter`/`$skip`/`$orderby`/`$top`/`$select`/`$count` 均生效（源册记「被静默忽略」）。未知 `$filter` 字段=400。
- **死键律**：不带 `$` 的未知键被无声忽略（`searchText`/`q`/`noticeWord` 答未过滤原页）——面只发实测键。
- **Top 律**：`$top` 上限 1,000，超限附指向内部 search.windows.net 的 `@odata.nextLink`（面永不跟随）；`$skip` 上限 100,000（100,001 答 400）。
- **select 律**：未加 select 的行 86 字段（20 行 156KB、1,000 行 8.9MB）；精简 23 字段约 800B/行（20 行 16KB）；`--full` 57 字段（十标段授标单行 27KB）；`$select` 含未知字段=400——两张清单均经 SDK 通道活体验证（probe18）。
- **中标方串律**：授标行的中标方是一个字符串「名称 (Business ID)//名称 (Business ID)//…」→ 解析成 `winners[{name, business_id}]`；买方 `buyer_id`=Y-tunnus，join 芬兰 BIS 注册档的键。
- **KIND 补集律**：165,441 条=合同公告 98,405 / 授标 45,263 / 预告 19,255 / 采购计划 1,302 / 修改 1,016 / 国家公告 200——第六类是靶补集过滤 `$filter=mainType ne …×5` 量出来的（probe8 猜的 14 个类名里没有它）；采购计划行既无 noticeNumber 也无 eFormsId，`id` 回落文档 id（`PLAN-1433` 形）。
- **墙律**：含脚本片段的检索词被上游 WAF 答 406、semantic queryType 未启用 400——面永不发 `queryType`。
- 细节：robots.txt 404 JSON 壳=无规则；许可无可读声明（登记册不挂键）。

### 9.3 `fr_boamp_ods` — 法国 BOAMP 公告记录（OpenDataSoft v2.1）

- 命令：`agentdata procurement fr_boamp_ods --q pavage --limit 5`
- 参数：`--q`（`search(objet, '…')` 正文检索）、`--buyer`/`--winner`（`nomacheteur`/`titulaire` 子串）、`--departement`（INSEE 省码，见前导零律）、`--famille`（五类）/`--nature`（十一类）、`--published-from`/`--published-to`/`--deadline-from`、`--awards-only`、`--sort`（published_desc / published_asc / deadline_asc / deadline_desc）、`--limit`（1-100）、`--offset`（offset+limit ≤ 10,000）。
- 返回：`result={total, count, offset, limit_applied, rows:[{idweb:"26-120792 稳定键", objet, famille, famille_label, nature, nature_label, notice_types, procedure, buyer, winners[], departements[], published, diffusion_end, deadline, state, scope, contract_types, descriptors, related_notices, contract_folder_id, notice_url}], params}`。
- **人用 API 例外律（第三例）**：主机 robots `*` 组 `Disallow: /api/`——面只调发布方在 data.gouv.fr 登记为正式「API BOAMP」的端点（Licence Ouverte），不做网页遍历。
- **v2.1 独行律**：v1 `/api/records/1.0/search/` 对非法 `where` 静默丢弃、200 答全库；v2.1 明确 400（limit>100、offset+limit>10,000、未知字段、语法错）。
- **引号律**：ODSQL 字面量单引号、内嵌撇号用反斜杠转义（`Ville d\'Argenton` 实测 9 命中、`l\'hôpital` 7,972 命中，均经 SDK 活体复核；SQL 式双写 `''`=400、裸撇号=400）。
- **select 即形状律**：整条记录约 26KB（`donnees` 是双重编码的公告表单 JSON 串，内含买方联系人姓名电话）→ 恒发 23 字段投影约 1.1KB/行，永不取 `donnees`/`gestion`（内嵌联系方式不入面，`notice_url` 指向公告）。
- **无金额律**：数据集无合同金额字段——BOAMP 公告说谁买了什么、谁中的标，从不说多少钱。
- **前导零律**：`code_departement` 不按 INSEE 拼写——01–09 省只存无前导零形（2026 年分组：`6` 3,218 / `2` 1,495 / `1` 1,367 条…`08` 仅 1 条对 `8` 877 条），科西嘉存 `20A`/`20B`，海外领地 971–978/986–988；按官方拼写筛会漏掉九个省的大部分。面按两种拼写同发：`--departement 01` 与 `--departement 1` 都成 `IN ('1','01')`，活体两者同答 19,997 条；`--departement 2A` 答 12,503 条。
- **展平标段律**：多标段展平成一条公告时多值字段重复取值（存档行 26-120923 的 titulaire 两见 EUROPE SERVICE SAS）——面保序去重；空元素同时滤掉。
- 细节：1,736,791 条（2026-12-16，寄存器当日仍在增长——两轮探针之间涨了 24 条）；famille JOUE 852,801 / FNS 663,919 / MAPA 206,274 / DSP 12,063 / DIVERS 1,729；robots 无 Crawl-delay。

### 9.4 `fr_boamp_counts` — BOAMP 分组计数（聚合巷）

- 命令：`agentdata procurement fr_boamp_counts --by departement --published-from 2026-01-01 --limit 10`
- 参数：`--by`（九字段闭集：departement / nature / famille / etat / perimetre / contract_type / procedure / buyer / winner）、`--departement`、`--published-from`/`--published-to`、`--buyer`、`--awards-only`、`--limit`（缺省 100）、`--offset`（按组翻页）。
- 返回：`result={by, field, total, count, offset, limit_applied, groups:[{value, count}], params}`。
- **空中标方律**（probe19，CLI 门活体跑出）：`titulaire` 是数组，可在真名旁混空串（全史 305 条，条条都有真中标方、单条最多 49 个空元素），`group_by` 把空串炸成独立分组。`by=winner` 自动加 `titulaire IS NOT NULL`（不加时 2026 年榜首是「空中标方」组 91,660 条）；空组在面内丢弃并多取一组补页，`total` 按本页保留组数重计——不用服务端 `titulaire != ''`，它会把这 305 条整个错杀（API RESTAURATION 397→396）。
- 细节：同端点走 `group_by` + `count(*)`、`order_by=count(*) desc`；2026 年部门榜首 75→11,280（活体）、买方榜首 Toulouse Métropole 124；中标方榜首全史 API RESTAURATION 397 / ARTELIA 357 / AC ENVIRONNEMENT 235、2026 年 COLAS FRANCE 106 / ARTELIA 72 / IDVERDE 71（活体）；按月分桶不支持（`date_trunc` 在 group_by 里=400）。分组答案的 `total` 为本页组数（上游 `total_count` 对分组即页计数：limit 5 对 109 组回 5）。

### 9.5 `no_doffin_search` — 挪威 DOFFIN 国家采购公告检索

- 命令：`agentdata procurement no_doffin_search --search vei --limit 5`
- 参数：`--search`（上游体键 `searchString`）、`--page`（1 起）、`--limit`（每页行数，1-200 礼貌档；上游认 1-1000）、`--sort`（relevance / published_desc / published_asc / deadline / value_asc / value_desc）、`--status`（4）/`--notice-type`（13）/`--contract-nature`（3）/`--strategic`（3）四轴 facet、`--cpv`（8 位）、`--location`、`--buyer-id`、`--published-from`/`--published-to`、`--full`。
- 返回：`result={total:23371, accessible:1000, page, pages, count, limit_applied, full, rows:[{id:"2024-111295 稳定键", heading, buyer:[{id, organization_id, name}], type, all_types, status, published, issue_date, deadline, value:{currency, amount}|null, location_ids, place_of_performance, sent_to_ted, strategic_labels, excerpt}], facets:{status|type|locations|cpv|contract_nature|strategic_labels:{distinct, top:[{id, total}]}}, params}`——默认行带 200 字符摘录，`--full` 换成整段 `description`。
- **bundle 即契约律**：搜索请求体是 SPA 自己构造的 `{numHitsPerPage, page, searchString, sortBy, facets:{…}}`（POST 读语义，请求即体、无查询串），先读 `doffin.anskaffelser.no` 的 bundle 再发第一发。
- **死键律**：未知体键被无声忽略——源册发的 `searchText` 上游不认，「bygg 162,530 条」实为全库总量（2026-12-16 为 162,832）；真键 `searchString` 过滤：bygg 56,488 / vei 23,371 / `--status ACTIVE` 把 vei 收到 214（活体）。
- **页大小律**：`numHitsPerPage` 1..1000 全部如实返回（源册「恒 10 条」是未知键时的缺省）；`page` 从 1 起。
- **千命中顶律**：page × limit ≤ 1,000（上游可达窗）——page 51 × 20 上游答 HTTP 400 `{"reason":"Unable to access more than the top 1000 hits…"}`，面在线上先拦；`pages` 按可达窗计（vei 缺省档 limit 20 = 50 页；`--status ACTIVE --limit 2` = 107 页，活体）。
- **facet 词表律**：每次应答带全量 facet 词表（未过滤 cpvCode 轴 6,961 项、bygg 档 4,445 项；1 条答案即 124KB、bygg 10 条 142KB）→ 面回摘要（各轴项数 + 至多 12 个首项），永不回 6,961 行 CPV 列表。

### 9.6 `no_doffin_notice` — DOFFIN 单件公告卡

- 命令：`agentdata procurement no_doffin_notice --id 2024-111295`
- 参数：`--id`（取自 `no_doffin_search` 行；`NNNN-NNNNNN` 形，必填）。
- 返回：`result={id, card:{id, heading, description, buyer[], notice_type, cpv:{all, direct, parent}, awarded[], tenders_received[], value, ted_id, lots_number, …}, params}`；`eform` 结构化表单树（买方具名联系点）不回。
- 细节：未知 id 答干净的 404 → `upstream_not_found`（活体验证）；robots.txt 404 JSON 壳=无规则；许可无可读声明。

## 10. 证据纪律记录（E45，2026-12-16）

- **数字审计律**：推送前把 docstring、登记册、CLI 帮助里引用的每个数字，从**指名的存档体**机算一遍（`number_audit.py` / `number_audit2.py`）——§9.0 表里的十二处都由此而来（数字、拼写、未测的接线），并拦下一次差点把对数改错的「修正」。
- **夹具生成律**：测试夹具由 `gen_fixtures.py` 从存档体生成，出处可复现（`tests/test_flat_03111.py` 的 FIXTURES 标记块）。
- **两道活体门**：每个新面既走面方法、也走 CLI 分发（真实子进程 `python -m agentdata`，`--no-cache`）——本批的「分发律」（CLI lambda 传错关键字）与「空中标方律」（`(none) 305` 排第三）都是活体门跑出来的，单测与探针都没碰到。
- 细节：`sdk_channel2.py` / `sdk_channel2b.py` / `sdk_channel2c.py` 及输出全存 `tmp/probe-procurement-03111/`。

## 11. 0.3.117 E51 UK Contracts Finder 三面（2026-12-18/21；册763+册791 在队枚落码；探针 tmp/probe-ukau-03117/）

### 11.1 `gb_cf_notice` — 英国 Contracts Finder 单件公告卡（v2 详情巷；0.3.117）
- 命令：`agentdata procurement gb_cf_notice --id 152533cb-d870-4f27-ba44-9882d402bb6f`
- 参数：`--id`（公告 GUID，8-4-4-4-12 hex；取自 gb_cf_notices 行的 id）
- 返回：`result={id, notice{identifier,title,description,buyer,type,status,published/approach_market/deadline/start/end,value{low,high,currency},nationwide,regions[],postcode,sector,procedure_type,suitable_for_sme/vcse,supply_chain,cpv[],awards[],additional_details[],published_version[],url},params}`
- 律：**V2-IS-THE-LANE 律**（v2 1.1–1.7 s vs v1 14.1 s；文档所列 OCDS Record 巷对任何 id 形皆 NotFound=死巷）·**SUPPLIER-REFERENCE 律**（awards[].referenceType=COMPANIES_HOUSE + reference=中标方公司号）·**ZERO-HIGH 律**（单值公告 valueHigh=0→null）·**GBP 律**·**PII 律**（contactDetails / awards[].contact / createdByUser / lastUpdatedbyUser / withdrawnByUser / publishedVersion[].changedByUser 不投影——最后一处是离线钉首跑抓出的）·未知 GUID=HTTP 400 NotFound 3006（声明 notFound）

### 11.2 `gb_cf_notices` — 英国 Contracts Finder 关键词检索（站内检索会话流；0.3.117）
- 命令：`agentdata procurement gb_cf_notices --keywords software --limit 5`
- 参数：`--keywords`（必填；语法照页面原文：空格=OR、`+`=AND、引号=短语）·`--stage`（early_engagement/future_opportunity/opportunity/awarded；缺省三段预授标）·`--page`（1 基）·`--limit`（1-20 本地切片）
- 返回：`result={total, page, pages, page_size, count, rows[{id,title,buyer,excerpt,stage,status,closing,location,value,suppliers[],published,url,entries}]}`
- 律：**SESSION 律**（条件走 POST：单次 form_token（单引号属性）+ CF_AUTH cookie；结果页链接只带 page=N；面每次重放、跨调用无状态；解析页缓存 15 分钟）·**SINGLE-USE TOKEN 律**（重用弹回表单、错 token 弹 /syserror/fault，皆 HTTP 200——按正文判、重放一次、绝不读成零行）·**GET-IGNORES-CRITERIA 律**·**EMPTY-KEYWORD FAULT 律**·**STAGE FLAG 律**·**ROW-SHAPE 律**（授标行 Awarded suppliers 在带 style 的单元里）·**RATE 律**（0.1 rps / burst 1）

### 11.3 `gb_cf_ocds_releases` — 英国 Contracts Finder OCDS 1.1 发布包（/Published/Notices/OCDS/Search；0.3.117）
- 命令：`agentdata procurement gb_cf_ocds_releases --published-from 2026-12-18T10:00:00Z --published-to 2026-12-18T11:00:00Z --limit 20`
- 参数：`--published-from`/`--published-to`（严格 UTC 时刻 YYYY-MM-DDThh:mm:ssZ）·`--stage`（tender/award/planning）·`--limit`（1-100）·`--cursor`（上一答 next_cursor 逐字回填）
- 返回：`result={rows[{ocid,release_id,date,tags[],initiation_type,tender{...},buyer{id,name},parties[]+ch_number,awards[]+suppliers[]+ch_number}],count,next_cursor}`
- 律：**OCDS WINDOW 律**（严格 UTC 时刻——胡写值被上游静默忽略；limit 1-100 越界 400 自述；最新在前；空窗/周末窗=合法空答；无任何界=零联网拒）·**CURSOR 律**（base64 绑定同窗；手拼/垃圾 400）·**ACCEPT-IGNORED 律**（五种 Accept 皆答 JSON；POST+JSON 体被静默忽略）
