# security — 第三方实时查询设计（SDK 面）

> 真源层级：本文=本域 SDK 面**设计真源**；命令↔上游逐参数对照=`sdk/python/mapping/security.md` 分册；
> 命名纪律=`docs/domains/command-naming.md` v1.0；领域主档=[security.md](security.md)。
> Python 0.2.2 落地（sdk/python）；**2026-10-26 起 Node 孪生层撤除**（实时查询收敛 Python 单栈 `sdk/python/agentdata`，CLI=`agentdata`；面名以本文+mapping 分册为准）。

> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/security/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。

## 面 1：`security osv_vulns`（OSV.dev /v1/query）

- 上游：`POST https://api.osv.dev/v1/query`，keyless，body=`{package:{name,ecosystem}, version?}`。
- 参数（上游原名）：`package` 必填；`ecosystem` 必填（闭集 17 枚举，大小写不敏感归一正典形：
  npm/PyPI/Go/Maven/crates.io/RubyGems/NuGet/Packagist/Debian/Alpine/Linux/OSS-Fuzz/Hex/Pub/Conda/Android/GitHub Actions）；
  `version` 可省=该包全部已知漏洞（上游语义）。
- **假阴拦截**（本域设计要点）：上游对未知 ecosystem 静默回空 vulns[]——不报错、看似成功。
  本面闭集校验拦在本地，未知值 usage_error 并列全枚举；新枚举以 OSV 文档为准，入集须探针证真。
- 行整形：id/aliases/summary/published/modified/severity/advisory_url（GHSA id→github advisory 直链）。
- **翻页**（0.2.9 审计收编）：上游 >1000 条或 >20s 即分页（官方文档口径），响应带
  `next_page_token`——原样浮出 result，`--page-token` 原名回传续翻直到缺席；偶发「仅 token
  无行」页也须续翻（文档口径）。2026-10-28 实探：`Linux`/`Kernel` 首页 2719 行带 token
  （`tmp/sdk020/osv-probe-linux.json`）——旧版静默丢 token=截断不可见，已修。
- 记档不收（2026-10-28 审计）：`purl`（备 package{name,ecosystem} 整体，工具链形态）、
  `commit`（版本查法另一键）——筛查验 name+ecosystem 形态已覆盖，暂不立参。
- 明细面：单漏洞 GET /v1/vulns/{id}（keyless）未封——候选后续面，不加承诺。
- 真机用例（2026-10-27）：`agentdata security osv_vulns --package lodash --ecosystem npm`
  → reason「npm 包『lodash』命中 10 条已知漏洞，最高关注 GHSA-29mw-wpgm-hmr9（Regular Expression
  Denial of Service (ReDoS) in lodash）」；rows={id, aliases[CVE-2020-28500], severity{CVSS_V3}}，
  advisory_url 直链。

## 面 2：`security cisa_kev_catalog`（CISA KEV feed）

- 上游：`GET https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json`，
  静态 feed ~1.8MB，keyless，**上游无查询参数**。
- 本地后筛：`cve`（精确点查，大小写归一）/ `ransomware`（knownRansomwareCampaignUse=Known）——
  两者都是客户端过滤：input 回显、query.assembled_from 自报、**upstream 恒空参纯净**（回显不撒谎）。
- `limit` 默认 50：全册 ~1,756 行不做裸倒（信封爆炸防护，可任意放大；全量消费走批线）。
- 目录版本水位：catalogVersion + dateReleased 随 result 回显（周级别更新）。
- 行整形：cve_id/vendor_project/product/vulnerability_name/date_added/due_date/
  known_ransomware_campaign_use/short_description/required_action/notes/cwes。
- 真机用例（2026-10-27）：`agentdata security cisa_kev_catalog --limit 5`
  → reason「CISA KEV 目录 v2026.10.23（2026-10-23T19:30:18.9209Z 发布，全册 1756 条），返回前 5
  条——在野利用（exploited in the wild）实证=CVE 优先级最高档」；首行 CVE-2026-114625
  Arista VeloCloud Orchestrator SQL Injection。

## 面 3：`security euvd_exploited`（ENISA EU KEV 滚动窗）——辖域 EU

- 上游：`GET https://euvdservices.enisa.europa.eu/api/exploitedvulnerabilities`，keyless，**无查询参数**。
  真宿主藏在 SPA 壳后：公开域 euvd.enisa.europa.eu 的 /api/v1/* 只回壳 HTML（死径），base 出自
  main.61fcf30f.js（册 91）。
- 行整形：euvd_id/aliases/description/base_score(+version+vector)/epss/exploited_since/
  date_published/date_updated/assigner/references/vendors——与面 4 同一 `_row` 整形器。
- `limit` 默认 50=本地切片（cisa_kev 姿态）：滚动窗小（2026-11-03 实探 4 行）但持续生长；
  `total`=上游全窗计数，`query.upstream` 恒 `{}`（空参纯净）。
- 真机用例（2026-11-03，tmp/probe-euvd-0325/accept_exploited.json）：滚动窗 4 条在野利用——
  EUVD-2026-102437（Ivanti，CVSS 7.0/EPSS 0.53，since 2026-10-30）、EUVD-2026-98214（GitLab，10.0/27.3）、
  EUVD-2026-112462（Cisco，8.6/0.82）、EUVD-2026-51107（VMware，2.7/0.69）——EPSS 为百分数值
  （0-100），与 CVE-2024-3400 的 100.0 同一量纲。

```
agentdata security euvd_exploited --limit 4
```

## 面 4：`security euvd_vulnerability`（ENISA EUVD 点查全档）——辖域 EU

- 上游：`GET https://euvdservices.enisa.europa.eu/api/enisaid?id={CVE|EUVD}`，keyless，单参。
- `id` 必填（CLI `--id`）：形制本地墙（`^(?:CVE|EUVD)-\d{4}-\d{4,}$` 之外 usage_error，报两种正典形）；
  未知码=HTTP 404 `{"error":"EUVD not found"}`（2026-11-03 探针 tmp/probe-euvd-0325/enisaid_unknown.bin）
  → transport 抛 upstream_not_found，干净浮出。
- **比 NVD 公面富**：CVSS 向量+版本、EPSS 内联、exploitedSince、CVE+GHSA 别名、
  厂商×产品×版本区间（如 `11.1.0 <11.1.2-h3`）、成员国 CSAF 通告（source=枚举字典
  `{"id":8,"name":"csaf_certbund"}`——**通告 URL 统一指回 EUVD 记录页**，不按源猜外链）。
- **上游怪癖两枚**：日期是 Java `MMM d, yyyy, h:mm:ss AM` 形（"Apr 12, 2024, 7:20:00 AM"）——
  本地固定月份表 ISO 化（strptime `%b` 绑 locale，GBK 控制台实炸）；references/aliases 是
  换行拼接单字符串——本地切行去空。
- 真机用例（2026-11-03，tmp/probe-euvd-0325/accept_vuln.json）：`agentdata security euvd_vulnerability
  --id CVE-2024-3400` → EUVD-2024-31989（别名 CVE-2024-3400+GHSA-v475-xhc9-wfxg），CVSS 10.0（3.1，
  向量 CVSS:3.1/AV:N/…/A:H）、EPSS 100.0、in the wild since 2024-04-12、assigner palo_alto；
  产品区间 Palo Alto Networks PAN-OS `11.1.0 <11.1.2-h3`、3 条成员国 CSAF 通告（top
  WID-SEC-W-2024-0878 / csaf_certbund）。

```
agentdata security euvd_vulnerability --id CVE-2024-3400
```

## 面 5：`security attack_stix`（MITRE ATT&CK STIX 快照）——辖域 GLOBAL

- 上游：`GET https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/index.json`
  + `.../master/{matrix}-attack/{matrix}-attack-{version}.json`，keyless（raw CDN）。
  **REPO-DRIFT（2026-12-08 实探）**：调研手册旧名 `mitre-attack/cti` 已 404——组织迁仓
  attack-stix-data（master 分支）；TAXII cti-taxii.mitre.org WinError 10054 出口阻断=记档不采。
- 参数：`matrix`（enterprise/mobile/ics 闭集，默认 enterprise）；`version`（缺省=index 解析的
  **versions[0]=latest**——**INDEX-VERSIONS-DESCENDING** 律：collections[].versions 新者在前，
  versions[-1]=2018 起点；显式版本须在册，外=usage_error 列前 8 候选）；`type` 闭集
  technique|group|software|mitigation|campaign|tactic|matrix|relationship（STIX type 组翻译；
  缺省=六核心内容类，relationship 21,822 缺省排除）；`limit` 本地切片。
- **ONE-SHOT-NO-PAGING**：v20.1 enterprise 单文件 55MB/26,699 对象，上游无页参——本地
  (attack_id) 排序后切片，翻全册靠抬 `--limit`；无后缀 current 文件=滚动别名（记档不采，
  快照语义只认带版本）。
- 行整形：stix_id/attack_id（首个 mitre-* external_id）/type/name/description/url/platforms/
  phases[]/created/modified/mitre_version/revoked/deprecated；relationship 行外加
  relationship_type/source_ref/target_ref；type_counts（全量计数）与 count_total（过滤后）双水位。
- 真机用例（2026-12-08，tmp/probe-sec-0396/）：`agentdata security attack_stix --matrix enterprise
  --type technique --limit 5` → v20.1：26,699 对象（technique 867=attack-pattern/group 193=
  intrusion-set/software 845=malware 750+tool 95/mitigation 268=course-of-action/campaign 57/
  tactic 15+matrix 1——核心六类计 2,230；relationship 21,822 缺省排除；另有 analytic 1,773/
  detection-strategy 708/data-* 147 等 ATT&CK 完备化附件类），top T1001（Data Obfuscation）。

```
agentdata security attack_stix --matrix enterprise --type technique --limit 5
```

## 面 6：`security cve_records`（CVE.org AWG 权威点查）——辖域 GLOBAL

- 上游：`GET https://cveawg.mitre.org/api/cve/{cve_id}`，keyless 点查。
  **CVE-LIST-IS-KEY-GATE（2026-12-08 实探）**：/api/cve 列表/检索端点 403
  CVE-API-ORG→USER→KEY 逐头揭门——**不立面**（keyless-only 律），检索语义走 nvd_cves。
- `id` 必填（CLI `--id`）：形制本地墙 `^CVE-\d{4}-\d{4,}$`（外=usage_error）；
  未知 id=HTTP 404 `{"error":"CVE_RECORD_DNE"}` → notFound 承接干净。
- **CVSS-HETEROGENEITY**：containers.cna+containers.adp 合并扫描，偏好序
  cvssV4_0→cvssV3_1→cvssV3_0→cvssV2_0；"other" metrics 的文本→severity_text（xz 事件
  redhat CNA 即此形：other+cvssV3_1 并存，结构分采 V3.1、文本另存）。
- 行整形：cve_id/state/title/description/severity_text/cvss{…}/cwe/published/updated/date_public/
  assigner/affected[{package,collection_url,default_status,versions[],cpes}]/references[]（跨容器去重）。
- 真机用例（2026-12-08，tmp/probe-sec-0396/cve_CVE-2024-3094.json）：
  `agentdata security cve_records --id CVE-2024-3094` → xz-utils 后门事件：state PUBLISHED、
  CNA=redhat（CVSS 10.0 AV:N）、ADP=CISA（ssvc 富化）、affected Debian/Fedora/openSUSE 等版本区间。

```
agentdata security cve_records --id CVE-2024-3094
```

## 面 7：`security nvd_cves`（NVD CVE API 2.0 三巷道检索）——辖域 US

- 上游：`GET https://services.nvd.nist.gov/rest/json/cves/2.0`，keyless。
  **ANONYMOUS-5-PER-30s**：官方匿名档 5 req/30s（=rps 0.1667/burst 5）引擎钉死；
  apikey 档 50/30s **永不骑**（keyless-only 律——参数面刻意无 key 形槽）。
- 三巷道（可叠但建议单巷）：`cveId` 点查（NVD 视角的同一记录——与 cve_records 权威档互补）；
  `keywordSearch` 关键词；`pubStartDate`+`pubEndDate` 出版窗（**WINDOW-120-DAY**：全 ISO 原样过，
  YYYY-MM-DD 本地扩 UTC 日界 `T00:00:00.000+00:00`/`T23:59:59.999+00:00`，窗>120 天或
  end<start=usage_error 本地拦）。
- 翻页：`resultsPerPage`（≤2000）+`startIndex` 原名直传（CLI `--limit`/`--start-index`）；
  `total_results` 随 result 回显=语料水位计（2026-12-08 实探 keyword=ransomware=22）。
- 信封校验：format!=NVD_CVE=脏响应拒收；cvss Primary 优先 V31→V30→V2（scheme 标注）。
- 真机用例（2026-12-08，tmp/probe-sec-0396/nvd_*.json）：`agentdata security nvd_cves
  --keyword ransomware --limit 5` → 22 条全语料，top CVE-2026-…（勒索软件关键词面）。

```
agentdata security nvd_cves --keyword ransomware --limit 5
```

## 面 8：`security nl_ncscnl_advisories_index`（NCSC-NL 公告索引）——辖域 NL

> 0.3.106 批 E40（册 786 国家 CERT 普查，2026-12-11 活探 tmp/probe-security-03106/）。

- 上游：`GET https://advisories.ncsc.nl/advisories.json`，keyless，**上游无查询参数**。
  **SPA 数据文件律**：advisories.ncsc.nl 是单页应用，只取这一个数据文件（1.87MB、11,356 行，
  id 唯一、最新在前）；它的检索巷是 Azure Search 端点（SDK 够不着）——所以检索全在本地做。
- **元组律**（翻正册 786 的「五元组」）：行是**六元组**，SPA 自家模板点名槽位
  `x-for="[id, revision, title, date, kans, schade] in advisories"`、`LEVELS = ["low", "medium", "high"]`
  ——槽 4=kans（可能性）、槽 5=schade（影响），0/1/2→low/medium/high（RSS 标题的「[H/H]」同证）。
  修订串（"1.00"/"1.0.3"）末段点号后=修订号，SPA 同样切法。
- 本地滤：`q`（标题子串，大小写不敏感）/`since`/`until`（发布日界）/`kans`/`schade`（闭集
  low|medium|high）；`limit` 默认 50、帽 500=本地切片。全部本地——`query.upstream` 恒 `{}`，
  带滤时 `query.assembled_from` 自报。
- 行整形：id/revision/title/published_at/kans/schade/urls{html,text,pdf,csaf}（派生 URL：
  `/{year}/{id}.html`、`/{year}/{id}-{rev}.txt|.pdf`、`/csaf/v2/{year}/{id}-{rev}.json`——
  csaf 仅 2024 起有）；信封另载 `index_total`/`total`/`newest`/`level_counts`
  （**全索引**的 kans×schade 网格，不随筛选变）。
- 真机用例（2026-12-11）：`agentdata security nl_ncscnl_advisories_index --q F5 --limit 3`
  → reason「175 of 11356 advisories match (3 on this slice; newest in the index NCSC-2026-0561
  at 2026-12-10)」；首行 NCSC-2026-0552 [high/high]「Kwetsbaarheid verholpen in F5 Networks
  BIG-IP Access Policy Manager」；`kans=high`+`schade=high`→332 条；网格 medium/high 6,198、
  medium/medium 3,689、high/medium 411、high/high 332、low/high 331、low/medium 308、
  medium/low 74、high/low 13。

```
agentdata security nl_ncscnl_advisories_index --q F5 --limit 3
```

## 面 9：`security nl_ncscnl_advisory`（NCSC-NL 单条公告：CSAF 纪元 + 签名文本）——辖域 NL

- 上游：`GET https://advisories.ncsc.nl/csaf/v2/{year}/{id}-{rev}.json`（CSAF v2.0），
  干净 404 则 `GET https://advisories.ncsc.nl/{year}/{id}-{rev}.txt`（PGP 签名文本）；均 keyless。
  **CSAF 纪元律**（2026-12-11 十三年逐年实测）：CSAF 只存在于 2024 起（2024/2025/2026 全 200；
  2014–2023 全干净 404），签名文本覆盖全史（十三年全 200）；`-{rev}` 的 rev=修订号，
  `-0` 恒答初版。
- 参数：`advisory_id` 必填（CLI `--id`；形制墙 `^NCSC-\d{4}-\d{4}$`，小写归一大写）；
  `revision`（CLI `--revision`；缺省=索引里的当前修订——一次索引读；给定则用公告自家串）；
  `format` auto|csaf|text——auto：2024 起 CSAF、更早直接签名文本（不试 CSAF）；CSAF 干净 404
  回落文本；强制 `csaf` 于旧公告=点名纪元的 upstream_not_found；其他上游错误原样浮出不吞。
- **只读不验签**：签名文本只解析不校验 PGP 签名（信封 reason 自报）。文本解析：armor 与
  签名块剥离→表头字段（Titel / Advisory ID / Versie / Kans / CVE ID / Schade / Uitgiftedatum /
  Toepassing / Versie(s) / Platform(s)；折行 Titel 并成一行）→章节（Beschrijving、
  Mogelijke oplossingen、Vrijwaringsverklaring；早期公告另有 Samenvatting / Gevolgen / Hyperlinks，
  带修订的公告首章是 Update）。13 年 39 份抽样表头字段零缺失。
- 行整形（CSAF）：csaf_version/lang/title/status/initial·current_release_date/revision_history/
  publisher/distribution/references/notes[{category,title,text}]/kans/schade（general 注记
  Kans / Schade）/cve_ids/cwes/cvss[{cve,scheme,vector,base_score,base_severity}]/
  vulnerabilities（逐字）/products[{product_id,name,product_name,branch}]/product_tree（逐字）
  ——叶节点的 product 名是占位符 `vers:unknown/*`，`products[].name` 取所在分支名
  （如「Windows 10 Version 1607」）。
- 静态详情律：每条另有静态页 `/{year}/{id}.html`（Publicatie / Prioriteit / Betreft / Kenmerken /
  Omschrijving + CSAF / PGP 签名 / TXT / PDF 链接）；索引行已给出这四个坐标，本面不取静态页。
- 真机用例（2026-12-11）：`agentdata security nl_ncscnl_advisory --id NCSC-2026-0561`
  → reason「NCSC-2026-0561 revision 1.0.0 (csaf; kans high / schade high): Kwetsbaarheden verholpen
  in Microsoft Internet Information Services (IIS); CSAF v2.0, 2 CVE(s) — CVE-2026-139933 9.1
  (CRITICAL); CVE-2026-105519 8.1 (HIGH); 28 affected product(s)」；
  `--id NCSC-2017-0010`（2023 及更早）→签名文本：CVE-2016-2908，kans medium / schade medium，
  章节 Samenvatting / Gevolgen / Beschrijving / Mogelijke oplossingen / Hyperlinks /
  Vrijwaringsverklaring。

```
agentdata security nl_ncscnl_advisory --id NCSC-2026-0561
```

## 面 10：`security at_certat_feed`（CERT.at feed 窗口）——辖域 AT

- 上游：`GET https://www.cert.at/cert-at.de.{feed}.atom_1.0.xml`，keyless，**上游无查询参数**。
  **FEED-FAMILY 律**：CERT.at 在 feeds 页（https://www.cert.at/de/services/feeds）自述五路 feed，
  每路 RSS 2.0 + Atom 1.0 两种格式——warnings（Warnungen，警告全文）/ blog / daily（Tagesberichte）/
  current（Aktuelles）/ specials（Spezielles）；本面钉 Atom 1.0 一种格式，`feed` 是**闭集**
  （feed 名骑在 PATH 上，未知名本地拦、永不上线）。
- **NO-ID 律**：条目没有 Atom `<id>` 也没有 `<category>`，另有 Dublin Core 子元素
  （dc:creator / dc:date）——按局部名匹配元素，条目的 alternate 链接是稳定键（行 `id`=规范 URL）。
  feed 无 feed 级 `<updated>`（信封 `feed_updated`=null；`span.newest` 是新鲜度计）。
- **窗口律**：每路是定长的最新在前窗口、无翻页——warnings / blog / daily / current 各 50 条、
  specials 12 条（2026-12-11；warnings 回溯到 2023-10-31、daily 到 2026-09-30、specials 到
  2013-07-17）。feed 不收查询参数：`q`/`cve`/`since` 是**本地后滤**，`limit`/`offset` 本地切片
  （带滤时 `query.assembled_from` 自报）。
- **LEAN-DEFAULT 律**：warnings 的 `<summary type="html">` 是整篇公告（Beschreibung /
  Auswirkungen / Betroffene Systeme / Lösung…；50 条里 207 个厂商参考锚点），整窗约 164KB 文本
  +236KB 标记（blog、daily 各约 285KB 文本）——当清单读不动。所以行默认只带 id/title/url/
  published/updated/author/`cve_ids`（派生扫描——feed 不打 CVE 标签）/`excerpt`（导语，派生），
  `--full` 才加 `text`（去标签·实体解码·块级换行，派生）与 `html`（逐字，参考链接在内）。
  信封 `body_hint` 指路。
- 许可：**未声明**。运营方是公司（Impressum 逐字「CERT.at GmbH ist eine Tochterfirma der
  nic.at GmbH.」、页脚「2021 CERT.at GmbH」）；Impressum、Leitbild、Datenschutzerklärung 与
  feeds 页四处均无复用许可（2026-12-11 活读）——登记行**不设 license 键**（不替运营方发明许可），
  信封 `licence` 字段自报 `not stated`，reason 尾注同报。
- robots：`https://www.cert.at/robots.txt` 逐字 `User-agent: *` / `Disallow:`（24B，空=全放行；
  apex cert.at 跳 www）。
- 真机用例（2026-12-11）：`agentdata security at_certat_feed --cve CVE-2026-145717 --full`
  → reason「1 of the 50 entries in the window match …; rows carry the whole text and markup; the
  feed text is German; the operator (CERT.at GmbH) states no reuse licence」；不带滤=50/50、
  窗口内 122 个不同 CVE；`--feed specials --q CVD`→12 条里 1 条；`--feed daily --since 2026-12-10`
  →1 条。

```
agentdata security at_certat_feed --cve CVE-2026-145717 --full
```

## 面 11：`security se_certse_feed`（CERT-SE 公告 feed）——辖域 SE

- 上游：`GET https://www.cert.se/feed/atom.xml`，keyless，**上游无查询参数**。
  **单源律**：这一个 Atom feed 就是全文 feed（20 条，xml:lang="sv-SE"，feed 级 `<updated>`；
  条目带 `<id>`=规范 URL、`<summary type="html">`=导语、`<content type="html">`=全文含
  「Källor」来源链接）。/feed/rss.xml 是 7.5KB 的摘要流；/feed/json 与 /rss.xml 是 404。
  **无英文版**：/en/feed/atom.xml 与 ?lang=en 逐字节答同一份瑞典语文档（105,798B）。
- **导语即正文首段律**：20/20 条的 summary 是 content 的精确前缀——行只载 content。
- **窗口律**：定长最新在前、无翻页（2026-12-11：20 条，2026-11-06→2026-12-10）；`q`/`cve`/
  `since` 是本地后滤，`limit`/`offset` 本地切片。
- **LEAN-DEFAULT 律**：行默认只带 id/title/url/published/updated/author/`cve_ids`（派生扫描）/
  `excerpt`；`--full` 才加 `text`（派生）与 `html`（逐字，Källor 链接在内）。
- 许可：**母机构的条款**——www.cert.se/om-cert-se 逐字（2026-12-11）：「CERT-SE:s verksamhet
  bedrivs vid Nationellt cybersäkerhetscenter (NCSC), som är en del av Försvarets radioanstalt
  (FRA).」「Den 1 juli 2026 övergick cyberverksamheten från Myndigheten för civilt försvar (MCF)
  till Nationellt cybersäkerhetscenter (NCSC) vid Försvarets radioanstalt (FRA).」；FRA 的
  「Om webbplatsen」逐字：「Informationen som finns på FRA:s webbplats är öppen men omfattas av
  lagen om upphovsrätt. Det går bra att använda texter från FRA:s webbplats under förutsättning
  att källan anges.」——即注明来源即可使用。**gap 注明**：许可声明站在 fra.se 上，cert.se 自家
  没有条款页、feed 也没有 `<rights>` 元素。
- robots：`https://www.cert.se/robots.txt` 404=无禁则（RFC 9309）。
- 真机用例（2026-12-11）：`agentdata security se_certse_feed --q Exchange --full`
  → reason「1 of the 20 entries in the window match …; Kritisk sårbarhet i Microsoft Exchange
  (2026-12-08) — CVE-2026-145693 …; the feed text is Swedish; free use with the source stated
  (FRA website terms)」；不带滤=20/20、14 个不同 CVE。

```
agentdata security se_certse_feed --q Exchange --full
```

## 共同语义

- 四件套信封 + query 回显四元组；本域十一 face 无糖衣参数（生而平铺，无旧名债）。
- 限流：OSV 礼貌档 1 rps/burst 5；KEV 0.25 rps/burst 2（1.8MB 单发）；EUVD 0.5 rps/burst 2
  （礼貌档，参考出版径姿势同 ecb/imf）；CVE AWG 1/5（无公布配额，礼貌档）；
  NVD **0.1667/5=官方匿名档精确折算**；ATT&CK 0.25/2（raw CDN 单发快照）；传输卫生六件套全生效。
  0.3.106 E40：NCSC-NL 0.5/2（索引 TTL 1h、CSAF/签名文本 TTL 1d）；CERT.at 0.5/2（feed TTL 15min）；
  CERT-SE 0.5/2（feed TTL 15min）——三者均无公布配额，礼貌档。
- 缓存 ttl 24h（KEV 周更、OSV 日级变化、EUVD 记录日级+通告随发布；ATT&CK index+bundle 24h
  ——版本快照本不可变，24h 只为追新版本入 index；NVD/CVE 记录日级）。
- 公司边纪律：KEV vendorProject/product 是**产品名口径非键**——join 企业面须走供应商资产映射，不许名称直拼。
- **许可三键（0.3.96 E33 立轴·册762 轴 B）**：security 七面 faces.json 全带
  license/license_note/license_evidence——ATT&CK=MITRE 免版税含商用+署名行义务（master/LICENSE.txt
  逐字）、CVE=MITRE 永久全球免版税再分发授权（条款页 JS 壳，授权文本自 Vue bundle 逐字复原）、
  NVD=NIST 联邦公共服役=public domain（17 U.S.C. §105，wayback 2024-12-25 捕获）、CISA=已知宣告
  US 政府作品（cisa.gov Akamai 403，gap 注明）、EUVD=ENISA 已知宣告 EU CC BY 4.0 基线
  （robots Disallow:/ + /legal-page 404，gap 注明）、OSV=混合上游 GHSA CC BY 4.0。
  0.3.106 E40：security 11 面中 10 面带三键——NCSC-NL=CC0（www.ncsc.nl/copyright 逐字
  「…is naamsvermelding niet verplicht」；引用时不得暗示政府为衍生作品背书）、CERT-SE=注明来源
  即可（母机构 FRA 网站条款逐字「under förutsättning att källan anges」，gap 注明）；
  **CERT.at=未声明**——运营方 CERT.at GmbH 四处页面均无复用许可，登记行不设 license 键
  （诚实不覆盖：不替运营方发明许可；信封 `licence` 字段自报 `not stated`）。

## 未封面（候选，不承诺）

- EPSS 概率分独立面（EUVD 点查已内联 EPSS，边际收窄）；OSV bulk 全量批线；KEV 周快照批线；
  EUVD↔CVE 全量映射 dump（12MB CSV / 399,311 行，raw 侧批面料，**不立面**）；
  ATT&CK current 滚动别名文件（记档不采——快照语义只认带版本）；TAXII cti-taxii.mitre.org
  （出口阻断）；CVE AWG 列表/检索端点（CVE-API-ORG→USER→KEY 逐头揭门，keyless-only 不立面）。
  0.3.106 E40 记档：vulnerabilities.ncsc.nl（逐 CVE 的 CSAF 门，见公告 references 的自指链接）
  =另一源，候选未探；NCSC-NL `/rss/advisories`（RSS 2.0·25 条）=索引的小兄弟，不另立面；
  CERT.at 的 RSS 2.0 孪生 feed=与 Atom 同源同文，不另立面；CERT.at 单篇文章 HTML 页
  =feed 已载全文，不取页；CERT-SE `/feed/rss.xml` 摘要流=全文 feed 的子集，不另立面；
  国家 CERT 族的其他成员（册 786 点到的其余 CERT 源；BSI feed 等门前批已记负）不承诺。


## 上游参数对账表（面验收标准维度 2——2026-11-03 补册）

每上游一表：已知上游查询参数 → 收编/不收编 + 证据分级（A=官方文档页 / B=一手实测 / C=推断未探，点名未探不冒充实测）+ 探针日期。

### OSV.dev（osv_vulns）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `package.name` | ✅ `--package` | B（2026-10-27 实测） |
| `package.ecosystem` | ✅ `--ecosystem`（**本地闭集 17 值**——上游对未知 ecosystem 静默回空 vulns[]，假阴拦截在本层） | A（官方文档）+ B |
| `package.version` | ✅ `--version`（省略=该包全部已知漏洞，上游语义） | A |
| `package.purl` | ❌ 记档不收——与 package{name,ecosystem} 整体同义，筛查验 name+ecosystem 形态已覆盖 | B（0.2.9 审计收编） |
| `commit` | ❌ 记档不收——版本查法另一键 | B（同上） |
| 顶层 `version`（v1 遗留拼写） | ❌ v2 形态已废 | A |
| `page_token` | ✅ `--page-token`（原名回传续翻；上游 >1000 条或 >20s 即分页） | A（官方文档口径）+ B |
| `page` / `per_page` | ❌ 上游分页是 token 制，无页码/页长参 | A |
| 未知 ecosystem | ❌ 本地 usage_error 并列全枚举（不冒充实测） | B |

### CISA KEV feed（cisa_kev_catalog）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| （静态 feed，**上游无任何查询参数**） | ❌ 无可收编的上游参数 | A（feed 形态） |
| `cve` | ✅ 本地精确点查（**客户端过滤**——input 回显、upstream 恒空参纯净） | B |
| `ransomware`（knownRansomwareCampaignUse=Known） | ✅ 本地过滤（同样恒空参） | B |
| `limit` | ✅ 本地切片（默认 50，全册 ~1,756 行不做裸倒——信封爆炸防护） | B |

### ENISA EUVD（euvd_vulnerability / euvd_exploited）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `id`（`/api/enisaid?id=`） | ✅ `--id`（形制本地墙 `^(?:CVE|EUVD)-\d{4}-\d{4,}$`，未知码=404→not-found） | B（2026-11-03 实测） |
| 零参滚动窗（`/api/exploitedvulnerabilities`） | ✅ 收编为独立面 `euvd_exploited`——**上游无参**，一发取全窗，`--limit` 本地切片（cisa_kev 姿态），`upstream` 恒 `{}` | B |
| `/api/v1/*`（公开域 euvd.enisa.europa.eu） | ❌ 死径——只回 SPA 壳 HTML；真 API 宿主 euvdservices.enisa.europa.eu（基址出自主域 JS bundle） | B（2026-11-03 实测） |
| `/api/dump/cve-euvd-mapping`（12MB CSV / 399,311 行） | ❌ 二进制墙 + raw 侧批面，**不立查询面** | A（发布形态） |
| 厂商/产品键（产品线聚合） | ❌ 未探——EUVD 只按 id 点查的产品面未验证，不臆造 | C（点名未探） |
| 其他 id 形态（厂商内部码等） | ❌ 未探——形制墙外只认 CVE/EUVD 两种 | C（点名未探） |

### MITRE ATT&CK（attack_stix）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `{matrix}-attack-{version}.json` 路径段 | ✅ `--matrix`（enterprise/mobile/ics 闭集）+ `--version`（缺省=index versions[0]=latest，**新者在前**律；在册外=usage_error 列前 8） | B（2026-12-08 实测 index.json 三集） |
| `index.json` 集合清单 | ✅ 收编为面内第一步（版本解析+`latest_version/version_count` 回显），不独立成面 | B |
| `type` 过滤 | ✅ 本地过滤（STIX type 组翻译闭集 8 值；缺省=六核心内容类）——**上游无此参**，bundle 整文件下发本地筛 | B |
| `limit` | ✅ 本地切片（ONE-SHOT-NO-PAGING：v20.1 enterprise 55MB/26,699 对象单文件无页参） | B |
| 无后缀 current 文件（enterprise-attack.json 滚动别名） | ❌ 记档不采——快照语义只认带版本 | B |
| TAXII cti-taxii.mitre.org | ❌ 出口阻断（WinError 10054），记档不采 | B（2026-12-08 实测） |
| `mitre-attack/cti` 旧仓 | ❌ REPO-DRIFT 已 404——组织迁仓 attack-stix-data | B |

### CVE.org AWG（cve_records）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `{cve_id}` 路径段（/api/cve/{id}） | ✅ `--id`（形制本地墙 `^CVE-\d{4}-\d{4,}$`；未知码=404 CVE_RECORD_DNE→not_found） | B（2026-12-08 实测 CVE-2024-3094） |
| `/api/cve`（列表/检索） | ❌ **CVE-LIST-IS-KEY-GATE**——403 CVE-API-ORG→USER→KEY 逐头揭门，keyless-only 不立面（检索走 nvd_cves） | B（2026-12-08 实测三档门） |
| `/api/cve/{id}/cna` 容器单取 | ❌ 记档不收——cna+adp 合并语义已覆盖（ADP=NVD 富化层） | C（点名未探） |
| CVSS 各容器 metrics | ✅ **CVSS-HETEROGENEITY**——V4→V3.1→V3.0→V2 偏好序扫描，"other" 文本→severity_text | B（redhat CNA other+V3.1 并存实测） |

### NVD（nvd_cves）

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `cveId` | ✅ `--cve`（点查巷，原名直传） | A（官方 2.0 文档）+ B（2026-12-08 实测 CVE-2024-3094） |
| `keywordSearch` | ✅ `--keyword`（关键词巷） | A + B（ransomware=22 实测） |
| `pubStartDate`/`pubEndDate` | ✅ `--pub-start`/`--pub-end`（**WINDOW-120-DAY** 本地校验；YYYY-MM-DD 扩 UTC 日界，全 ISO 原样过） | A + B |
| `resultsPerPage`（1..2000） | ✅ `--limit`（默认 50） | A |
| `startIndex` | ✅ `--start-index`（翻页偏移，默认 0） | A |
| `cvssV3Severity` 等其余过滤参 | ❌ 记档不收——三巷道已覆盖检索语义，余参后批按需 | C（点名未探） |
| `apiKey` 头（50/30s 档） | ❌ **永不骑**——keyless-only 律，参数面刻意无 key 形槽（匿名 5/30s 引擎钉死） | A（官方配额页） |

### NCSC-NL（nl_ncscnl_advisories_index / nl_ncscnl_advisory）——0.3.106 E40 补册

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `/advisories.json`（SPA 数据文件） | ✅ 收编为索引面——一发取全（11,356 行六元组），**上游无参**，检索全本地 | B（2026-12-11 实测；槽位名出自 SPA 自家模板 `x-for="[id, revision, title, date, kans, schade]"`） |
| Azure Search 端点（`/indexes/ncsc_advisories/docs/search`） | ❌ SDK 够不着（相对径探针 404）——检索走本地滤 | B（2026-12-11 实测） |
| `q` / `since` / `until` / `kans` / `schade` | ✅ **本地后滤**（upstream 恒 `{}`，assembled_from 自报）——上游无此参 | B |
| `limit` / `offset` | ✅ 本地切片（默认 50、帽 500） | B |
| `/csaf/v2/{year}/{id}-{rev}.json` | ✅ 单条面的 CSAF 表示（**CSAF 纪元律**：2024 起 200、2014–2023 全 404；干净 404→回落文本） | B（2026-12-11 十三年逐年实测） |
| `/{year}/{id}-{rev}.txt` | ✅ 单条面签名文本表示（全史 200；只读不验签） | B（同上） |
| `revision`（`-N` 后缀） | ✅ 路径段（缺省=索引当前修订；`-0` 恒答初版） | B |
| `/{year}/{id}.html` / `-{rev}.pdf` | ❌ 记档不取——索引行给坐标（静态详情律），面不解析 HTML/PDF | B |
| `/rss/advisories`（RSS 2.0·25 条） | ❌ 不立面——索引已含其全部内容 | B |
| vulnerabilities.ncsc.nl（逐 CVE CSAF） | ❌ 另一源，候选未探 | C（点名未探） |

### CERT.at（at_certat_feed）——0.3.106 E40 补册

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `/cert-at.de.{feed}.atom_1.0.xml` | ✅ 路径段 `feed`（闭集五值，feeds 页自述；未知名本地拦——骑在 PATH 上） | A（feeds 页 https://www.cert.at/de/services/feeds）+ B（2026-12-11 五路实测） |
| `/cert-at.de.{feed}.rss_2.0.xml` | ❌ 不立面——与 Atom 同源同文，一种格式足够 | A |
| （无查询参数） | ✅ `q` / `cve` / `since` 全**本地后滤**（窗口律：定长 50/50/50/50/12 条，无翻页） | B |
| `full` | ✅ 本地投影开关（LEAN-DEFAULT 律：默认只带导语，--full 加全文 text + 逐字 html） | B |
| `limit` / `offset` | ✅ 本地切片（默认 50、帽 100） | B |
| Atom 条目 `<id>` | ❌ 上游不提供（NO-ID 律）——条目 alternate 链接为键 | B |
| 单篇文章 HTML 页（/de/warnungen/…） | ❌ 记档不取——feed 的 `<summary>` 已是全文 | B |

### CERT-SE（se_certse_feed）——0.3.106 E40 补册

| 上游参数 | 收编 | 证据 |
|---|---|---|
| `/feed/atom.xml` | ✅ 收编（**单源律**：全文 feed 20 条，零参一发） | B（2026-12-11 实测） |
| `/feed/rss.xml` | ❌ 不立面——7.5KB 摘要流，是全文 feed 的子集 | B |
| `/feed/json`、`/rss.xml` | ❌ 404 | B |
| `?lang=en`、`/en/feed/atom.xml` | ❌ 无英文版——逐字节同一瑞典语文档（105,798B） | B |
| （无查询参数） | ✅ `q` / `cve` / `since` 全**本地后滤**（窗口律：定长 20 条，无翻页） | B |
| `full` | ✅ 本地投影开关（LEAN-DEFAULT 律；行只载 content——导语即正文首段律 20/20） | B |
| `limit` / `offset` | ✅ 本地切片（默认 50、帽 100） | B |

## 12. 0.3.109 新面真机用例（批 E43，2026-12-14 在队清队六面；册 776/779/768；探针 tmp/probe-security-03109/）

队列清账：册 776 三枚（GitHub Advisories / CERT-FR / CERT-EU）+ 册 779 两枚（CA CCCS / CH BACS）+ 册 768
一枚（CISA Vulnrichment）= security 11→17；五个新 provider（github / cert_fr / cert_eu / cccs / bacs），
其中 **api.github.com 一主机承两面**（`github_advisories` + `cisa_vulnrichment`）——一个运营方一个
60 次/时匿名预算桶。circl_cve 留队不收：与既有 `cve_records`（CVE.org AWG）/`nvd_cves`（NVD）近邻聚合器，
边际待裁。robots 六主机全部**先读后调、按体判读**：api.github.com 404 JSON=无规则；certfr 五条禁不及
/feed/；cert.europa.eu 仅禁静态资源；www.cyber.gc.ca 404 回应用壳；www.bacs.admin.ch 空值 Disallow=
全放行（**按精确主机重读**——apex 同文而 sitemap locs 带 www）；www.cisa.gov 403（Akamai）=不可达
robots=无规则（KEV 同姿态）。

律（随模块 docstring 与 test_flat_03109 钉）：

- **API-IN-BAND 律**（cccs）：SSR HTML 的 Angular TransferState 岛点名站点自调的端点
  `/api/cccs/threats/v1/get`——keyless 18.7MB JSON 一发 6,623 条（AV 6,411/AL 206/IN 4·2016-2026 全史）；
  册 779 记的 22MB SSR 页不再拉取。
- **字符串化空值律**（cccs）：缺字段以字符串 "None" 到达（上游原样序列化 Python null）→SDK 归一 null。
- **类型词表律**（cccs）：alert_type id→运营方 taxonomy 端点的标签（396 Advisory / 397 Alert / 398
  Control system advisory；活取分布 5,042/206/1,345/30 null）——id 映射烤码、--type 按标签滤。
- **双语缝注记**（cccs）：body 先英文后法文，派生文本止于上游自己的 `<!-- … END ADVISORY -English- … -->`
  缝——行里的 excerpt/text 永远是英文通告，不是法文回声。
- **RSS-IS-THE-LANE 律**（certeu）：主机 HTML 页对本出口全程 502（各路径三试）而 RSS 全程 200——feed 是
  唯一巷，不建页面面；feed 无 rights 元素=无许可键。
- **RSS-NOT-ATOM 律**（cert_fr）：/feed/ 是 RSS 2.0 通道——E40 共享 _feed 助手扩 parse_rss 分支，
  select/span/project/cve_counts 与 Atom 族同形；item 链指 cert.cyber.gouv.fr（avis 页新域）而 feed 在
  cert.ssi.gouv.fr，均 ANSSI。
- **RATE 律**（github 两面）：匿名 60 次/时、api.github.com 全主机共享（X-RateLimit-Remaining 活计
  58→42）——SDK 限速器按秒钉 0.25 rps，面设计为检索形（一次一呼）不轮询。
- **SERVER-FILTER 律**（github_advisories）：severity/type/ecosystem/cve_id/affects 是服务端参数
  （活取全 200；?severity=bogus 答 422）——闭集本地墙（severity low|medium|high|critical、type
  reviewed|malware），422 永不成形；per_page(1-100)+page 是服务端分页。
- **CVE-404 律**（github_advisories 卡巷）：/advisories/{ghsa} 只收 GHSA 形，CVE id 上游 404——本地墙
  点名形式、列表用 --cve。
- **BUCKET 律**（cisa_vulnrichment）：仓库按 CVE 序号首位+xxx 分桶，vpath={year}/{digit}xxx/{CVE}.json
  本地组装、contents API 一发 base64 回；缺记录=404 upstream_not_found（CVE-2025-31324 实测）——缺位即报
  不编造。注意：GitHub severity 口径与 NVD 不同（CVE-2024-3400 在 GitHub 是 critical）——列表滤按上游口径给值。

许可三键 3/6：github_advisories=cc-by-4.0（advisory-database LICENSE.md 逐字 'Attribution 4.0
International'+README 'The database is free and open source'）；cisa_vulnrichment=cc0（repo LICENSE
逐字 'CC0 1.0 Universal'——美国政府作品公共域等价）；fr_certfr_feed=free-with-attribution（mentions
légales 逐字指向 Etalab Licence Ouverte v2.0）。三处诚实不覆盖：certeu_advisories（页路径全 502、feed 无
rights 元素）；ch_bacs_warnungen（站点零许可声明、联邦 rechtliches 页无 BACS 条款）；ca_cccs_alerts——
**条款可读但限非商用**（canada.ca 逐字：非商用可任意格式免费复用+尽职/准确/注明出处条件；商用须书面
许可）——以 license_note 记条款**不挂键**（free-with-attribution 会高估非商用条款；slim 投影改为
note-only 行也携带 note）。

#### `ca_cccs_alerts`
- 命令：`agentdata security ca_cccs_alerts --serial AV23-413`
- 实测：6,623 条一发（18.7MB）；AV23-413 精确 1 条（Dell security advisory，2023-07-17）；
  type=Alert 206 条；缓存未中 5.9s → 命中 1.47s。

#### `certeu_advisories`
- 命令：`agentdata security certeu_advisories --limit 5`
- 实测：10 条（2026-027 Citrix NetScaler 题名在窗）；页路径 502 各三试。

#### `ch_bacs_warnungen`
- 命令：`agentdata security ch_bacs_warnungen --slug warnung-java-2-de`
- 实测：de 索引 38 warnung 页（en 7）；Java4Shell 卡（Veröffentlicht am 18. November 2026，8 分节，
  CVE-2026-114938 在 meta description）。

#### `cisa_vulnrichment`
- 命令：`agentdata security cisa_vulnrichment --cve CVE-2024-3400`
- 实测：2024/3xxx/CVE-2024-3400.json——SSVC Exploitation=active / Automatable=yes / Technical
  Impact=total + date-added-to-kev 戳；CVE-2025-31324 → 404 upstream_not_found。

#### `fr_certfr_feed`
- 命令：`agentdata security fr_certfr_feed --limit 5`
- 实测：40 条窗（CERTFR-2026-AVI-1569 Mitel 首条）；--q/--cve/--since 本地滤。

#### `github_advisories`
- 命令：`agentdata security github_advisories --ghsa GHSA-qw8j-4xj7-6f28`
- 实测：卡巷 GHSA-qw8j-4xj7-6f28（high/reviewed，convex DNS rebinding）；列表
  --cve CVE-2024-3400 → critical 1 行；匿名预算 X-RateLimit-Remaining 随答。

命令面（六巷速查）：

```bash
agentdata security ca_cccs_alerts --serial AV23-413
agentdata security certeu_advisories --limit 5
agentdata security ch_bacs_warnungen --slug warnung-java-2-de
agentdata security cisa_vulnrichment --cve CVE-2024-3400
agentdata security fr_certfr_feed --limit 5
agentdata security github_advisories --ghsa GHSA-qw8j-4xj7-6f28
```
