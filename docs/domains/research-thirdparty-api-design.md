# research — 第三方实时查询设计（SDK 面）

> 真源层级：本文=本域 SDK 面**设计真源**；命令↔上游逐参数对照=`sdk/python/mapping/research.md` 分册；
> 命名纪律=`docs/domains/command-naming.md` v1.0；领域主档=[research.md](research.md)。
> 0.2.2 以 grants 立轴上线两面；0.2.4 改主名 research 并扩至 10 面（Python 单栈，
> 2026-10-26 !99 裁撤 Node twin 后无第二实现）；0.3.86 DX2 发现层修复批 +1 面
> （epmc_literature——Europe PMC 主题文献面）+ openalex_works 投影/滤排修复；
> 0.3.88 E28 读层+enrichment 八面（11→19：epmc_citations/epmc_fulltext 孪生 +
> ar5iv_fulltext_html 全文段图 + openalex_sources 期刊册 + unpaywall_doi OA 副本 +
> datacite_dois 研究输出 + doaj_articles OA 期刊 + hf_papers_daily 当日窗；
> +5 provider →212）+ biorxiv_details --server 双服参（零新面）。
> 0.3.91–0.3.95：econstor 双面→crossref_retractions→stackexchange_search_advanced（20→23 面）；
> **0.3.97 E34 research 三角 +3 面（23→26，providers 226→229）**：wikidata_entity（EntityData
> JSON 门——www.wikidata.org 唯一 robots 清白巷）+ pubchem_compound（PUG-View CID 切片——
> /rest/pug_view/ 是 robots 注释划回的可爬巷，/rest/pug/ 含名字→CID 解析器全禁）+
> ebi_proteins（UniProtKB 双巷）；pubmed_eutils 留在门外（eutils blanket robots 禁，E28 负例
> 2026-12-08 复核未触发——复检触发器=robots.txt 变更）；license 三键（册762 轴 B）research 3 面
> 齐备（cc0/public-domain/cc-by-4.0——counts.license 7→10）。


> 0.3.10 起：新增面节须注明辖域（发证机关辖域 ISO alpha-2 大写 / GLOBAL=全球现象机构 / EU）；辖域真源=agentdata/research/cli.py 的 COUNTRY，CLI 成功信封盖 jurisdiction 章。

## 域语义与命名

- 主名 research（0.2.4，用户亲提+codex 两轮对辩定谳，优于 innovation/rd/scholarly/science）；
  旧名 grants 冻结弃用别名至 0.3.0（循 csl_screening_list 先例：CLI 隐藏别名组+Client 属性别名，
  信封 domain 恒回正名）。
- 四支柱：资金流入（NIH/NSF/GtR）× 产出流出（OpenAlex/Crossref/bioRxiv）× 机构画像
  （OpenAlex institutions）× 影响力（iCite/OpenCitations）+桥（RePORTER publications）。

## 面 1：`research nih_reporter_projects`（NIH RePORTER v2 · 0.2.2）

- 上游：`POST https://api.reporter.nih.gov/v2/projects/search`，keyless。
- 参数（上游原名）：`org_name`→criteria.org_names（标量包数组；**精确匹配要全名**——0.2.9 实测
  缩写 "NHLBI"→0 行、"NATIONAL HEART, LUNG, AND BLOOD INSTITUTE"→FY2023 173 行）；
  `fiscal_year`→criteria.fiscal_years；`limit`（默认 25，1-500——
  0.2.9 数行复核 500 真发 500 行无静默钳）；`offset`。
- 本地安全墙：org_name/fiscal_year 至少其一（全库 ~4M 项目裸扫由批线服务）。
- 上游墙：offset+limit ≤15,000（探针实测）；超墙 usage_error 引证据。
- 形状陷阱：criteria 只绑 snake_case，错形状**静默忽略**——不透传裸 criteria。
- **TRIM-KNIFE 律（0.3.93，2026-12-07 实测三态差分）**：上游 `include_fields` 语义=**白名单裁剪**
  （include_fields=["ApplId"] → 46 字段裁成 1 字段；拼错名静默剔除），非附加透传——旧 docstring
  称「透传、拼错返回更多字段」是误读；经固定行投影后按旧文档传参者拿全 null 行=隐性 bug。
  参数已撤除（默认响应本就回全 46 字段），行扩 12→33 键：grant 号三形
  （project_num/core_project_num/project_serial_num）、起止+budget 四日期、direct/indirect
  费用拆分、terms/pref_terms、spending_categories_desc、phr_text、funding_mechanism、
  activity_code、agency_ic_admin、program_officers、project_detail_url、is_active/is_new/
  covid_response。收割线 2026-10 事故（healthcare.md §181：include_fields 服务端坏死致空壳）
  是同一参数语义的另一次演出——对照探针教训同源。
- 0.2.9 审计不收编两键（2026-10-28 实探）：`advanced_text_search` **文档载而行为死**——
  三种内层形（search_text／searchtext／全三键 operator+searchfield+searchtext）单发与组合发
  全被静默忽略（组合发 total=173 与 org+fy 裸发无异、标题无关键词过滤）；
  `core_project_nums` 是 publications 面的键（swagger 分类），打 projects 静默回全库 total=2,983,713。
- 行整形（0.3.93 后）：identity（appl_id/fiscal_year/grant 号三形/project_title）+org 块
  （UEI/DUNS 主键在列）+pis[]+日期四形+费用三形（award/direct/indirect）+主题块
  （terms/pref_terms/spending_categories_desc/phr_text）+行政块（funding_mechanism/
  activity_code/agency_ic_admin/program_officers）+project_detail_url+状态旗
  （is_active/is_new/covid_response）+abstract_text；
  meta.total + search_url（人读检索页）随 result 回显。
- 真机用例（2026-10-27）：`agentdata research nih_reporter_projects --org-name "Stanford University" --fiscal-year 2024 --limit 3`
  → reason「机构『Stanford University』FY2024 共 1381 项，本页 3 项，首选 10780824 3D bioprinting of a bilayered…」；rows 首行 appl_id=10780824、org_uei/org_duns 在列。

## 面 2：`research nsf_awards`（NSF Awards API v1 · 0.2.2）

- 上游：`GET https://api.nsf.gov/services/v1/awards.json`，keyless。
- 参数（上游原名）：`keyword`（全文）× `id`（资助号点查）——同给 usage_error（**本地糖衣分家墙**；
  0.2.9 实测上游实为 AND 组合：keyword=lithium&id=2624369→1 行交集命中，不 400 不 first-wins）；
  `rpp`（默认 25，1-200 上游 API 文档墙——0.2.9 数行复核 rpp=200 真发 200 行）；`offset`。
- 上游无 total：满页（len==rpp）回 has_more=true 提示续页，**不伪造计数**。
- 行整形：id/title/agency/dates/amount/pi/institution/fund_program/cfda/abstract_text/award_notice_url；
  响应双层壳 `{"response":{"award":[…]}}` 在 provider 层剥。
- 真机用例（2026-10-27）：`agentdata research nsf_awards --keyword "rare earth" --rpp 3`
  → reason「『rare earth』本页 3 行（满页，可能还有——--offset 续页），首选 2624343 EPSCoR Research Fellows…」；rows 首行 id=2624343（NSF，2027-09-01 起拨）。

## 面 3：`research openalex_works`（OpenAlex /works · 0.2.4）

- 上游：`GET https://api.openalex.org/works`，keyless（官方 10 req/s + 100,000 次/天；自设 5/5
  贴线——burst 10 时 10+5=15 违例，0.2.4 复核修，证据=rate-limits.md §research）。
- 参数：`search`（全文）× `ror`（裸 15 位或全 URL 都收，归一成全 URL 进
  `filter=institutions.ror:`）× `doi`（`filter=doi:`）× `title_search`（`filter=title.search:`）
  四约束 AND 组合；`per_page`（上游原名 per-page，1-200）；`cursor`；`select`。
- 本地安全墙：至少一约束（cursor 不算约束——全库 2.5 亿 works 裸扫由批线服务）。
- 上游墙：per-page>200 显式 400（探针 w2 实测）——本地前置校验引证据。
- codex 约束二/三内建：select 强制合并核心字段（id/doi/display_name/publication_year/type/
  cited_by_count/open_access/authorships，剥壳=丢机构边）；cursor 只编码翻页不编码条件——
  续接时约束参数必须原样重发（约束必填墙自然满足）。
- 参数（0.3.86 DX2 增三滤，均非约束——四约束墙不变，日期+类型=全库切片仍拒）：
  `from_publication_date`/`to_publication_date`（→filter=from_publication_date:/to_publication_date:，
  ISO YYYY-MM-DD 本地墙——错形状本地拒不上游 400）；`work_type`（→filter=type:，**上游自家 25 型封闭集**
  ——探针 type:bogus 的 400 错误文本即权威：article, book, book-chapter, book-review,
  conference-abstract, conference-paper, data-paper, dataset, dissertation, editorial, erratum, letter,
  other, paratext, peer-review, preprint, reference-entry, report, retraction, review, software,
  software-paper, standard, study-registration, supplementary-materials）；`sort`
  （relevance_score|publication_date|publication_year|cited_by_count，:asc/:desc 默认 desc——
  bogus 字段上游 400「not a valid field」本地前置拒，四字段 2026-12-04 实测活）。
- **CURSOR-CONTINUATION 门**（普查 2026-12-07）：'*' 引导页活且发 token，但 **token 续页恒
  401**——SDK 通道与原样探针（三编码形+mailto）皆 401，非参数死亦非 SDK 缺陷=上游门；
  门立期间 per_page/offset 通道为正门（0.3.94 注记 help）。
- 行整形（0.3.86 DX2 修复——旧投影 8 字段，摘要与期刊永不回，论文找得着读不了）：核心字段+authorships
  瘦身（position/author/institutions[].ror/countries/is_corresponding——机构 ROR 回链在行内）+
  **abstract**（abstract_inverted_index 按位置重建——word→positions 反排还原文本，实测 1,136 字）+
  **venue**（primary_location.source.display_name——实测 'arXiv'/'neural information processing
  systems'）；两字段强制并入 select 核心（select 削不掉）；meta.count + next_cursor 回显。
- 真机用例（2026-12-04）：`agentdata research openalex_works --search "transformer attention" --work-type preprint --sort cited_by_count:desc --per-page 3`
  → filter=type:preprint 命中 121,066 篇、首行 ViT（2020，venue=arXiv，摘要 854 字）——
  **预印本检索的正门**（arXiv robots 禁 API 后 type:preprint 4,023,791 篇池）。
- 真机用例（2026-10-27）：`agentdata research openalex_works --search aspirin --per-page 3`
  → reason「全文『aspirin』命中 445,397 篇，本页 3 行，首选 Aspirin（2000，被引 690）」；meta.count=445397、
  next_cursor 回显（续页把同一约束原样重发+--cursor）。

## 面 4：`research openalex_institutions`（OpenAlex /institutions · 0.2.4）

- 上游：`GET https://api.openalex.org/institutions?search=`，keyless。
- 参数：`search`（必填，本地墙）；`per_page`（上游原名 per-page，1-200）。
- codex 约束一内建：同名多国分身并存（探针 pfizer 24 候选含 US/UK/FR）——候选列表
  **不自动取首位**，用户显式选 ROR 后走 openalex_works --ror 查产出。
- 行整形：id/ror/display_name/country_code/type/works_count/cited_by_count/relevance_score/
  homepage_url。
- 真机用例（2026-10-27）：`agentdata research openalex_institutions --search pfizer --per-page 3`
  → reason「机构候选：pfizer 命中 24 个，本页 3 行，最高相关 Pfizer (United States)
  （ror.org/01xdqrp08，company，产出 41,971 篇…）」；显式选 ror 后走 openalex_works --ror。

## 面 5：`research crossref_works`（Crossref /works · 0.2.4）

- 上游：`GET https://api.crossref.org/works`，keyless（官方 50 req/s 礼貌池带 mailto；自设 5/10，
  0.2.4 自 3/6 归队大容量档，证据=rate-limits.md §research）。
- 参数：`query`（全文）× `funder`（funder DOI→`filter=funder:`，资助方产出桥——
  NSF 10.13039/100000001→462,059 works）× `award_number`（→`filter=award.number:`，与 funder
  组合精确到资助号——OAC-1730655→10 works）× `from_pub_date`/`to_pub_date`（→`filter=from-pub-date:`/
  `until-pub-date:` 裸日期，**0.2.9 审计收编**——2026-10-28 实测 from 过滤生效）；
  `rows`（默认 25，礼貌档 1-100，上游文档上限 1000）；`offset`；`cursor`（**0.2.9 审计收编**：
  deep-pager 深翻页正门——`"*"` 首发、`next_cursor` 续接，与 offset 互斥）。
- 本地安全墙：至少一约束 query/funder/award_number（**日期对不算约束**——from 单发=按日期扫全库）；
  award_number 依赖 funder（单独给 award 无意义）。
- 上游墙：offset+rows ≤10,000（文档口径；cursor 通道不受此墙——深翻页正门）。
- 形状陷阱：award 只在行内 funder[].award[]，select 面取不到（探针 select-not-available）。
- 行整形：doi/title/container_title/type/publisher/year/authors[]/funders[]（doi/name/award[]）/
  is_referenced_by_count/url；message.total-results 回显。
- 真机用例（2026-10-27）：`agentdata research crossref_works --query aspirin --rows 3`
  → reason「全文『aspirin』共 33,509 篇，本页 3 行，首选 Thrombosis and Aspirin: Clinical Aspect…」；
  资助桥形：`--funder 10.13039/100000001 --award-number OAC-1730655` → NSF 名下该资助号 10 篇。

## 面 6：`research gb_gtr_projects`（UKRI GtR · 0.2.4）

- 上游：`GET https://gtr.ukri.org/gtr/api/projects?q=&s=&p=`，keyless。
- 参数（上游原名）：`q`（必填，本地墙）；`s`（页大小，≥10 上游 400 墙「Page size cannot
  be less than 10」探针实测）；`p`（页号 ≥1）。
- 上游无 total：满页回 has_more。
- 行整形：id/title/status/start/end/grant_category/lead_funder/href；
  响应壳 `{"project":[…]}` 在 provider 层剥。
- 机构边=detail 二跳（links.link[] rel=LEAD_ORG/PM_PER 带 href，climatetrace 两跳链同型）——
  本面只做 list，二跳面待需求另立。
- 真机用例（2026-10-27）：`agentdata research gb_gtr_projects --q lithium --s 10`
  → reason「『lithium』本页 10 行（满页，可能还有——--p 续页），首选 Lithium Innovations for Future
  Electric vehicles (LIFE)（Closed，ISCF）」；rows 首行 id=4445C0C9-…（UUID 键）。

## 面 7：`research nih_reporter_publications`（RePORTER 资助↔论文桥 · 0.2.4）

- 上游：`POST https://api.reporter.nih.gov/v2/publications/search`，keyless。
- 参数：`pmids`（数组）/`appl_ids`（数组，来自 nih_reporter_projects 行的 appl_id）；
  `limit`/`offset` 同 projects 面约定。
- 本地安全墙：pmids/appl_ids 至少其一——**两键皆空时上游倾倒 8.3M 全库**。
- 形状陷阱（本面最重）：criteria **只认 pmids/appl_ids 唯二键**——fiscal_years/
  coreprojectnums/org_names 等全部被上游**静默忽略**（不报错不过滤，探针逐键实测；
  memory: upstream-silent-clamp-probe-method 家族）——故本面键集封闭，不透传任何其他 criteria。
- 行整形：{coreproject, pmid, applid} 三键桥表；联链稀疏是真实答案（Yale FY2018 项目
  零联链实测；行内 pmid/applid 回查闭环 3 条）——0 行≠查询失败，reason 明示。
- 真机用例（2026-10-27）：`agentdata research nih_reporter_publications --appl-ids 10491636`
  → reason「appl 10491636 共 3 条联链，本页 3 行，首选 applid 10491636 → pmid 26657764（ZIKDE000726）」；
  rows={coreproject, pmid, applid} 三键行。0 行示例：`--pmids 26017442` → 联链稀疏真答案非失败。

## 面 8：`research icite_pubs`（NIH iCite · 0.2.4）

- 上游：`GET https://icite.od.nih.gov/api/pubs?pmids={pmid}`（查询参数式），keyless，单记录无翻页。
  ⚠️ api.ncbi.nlm.nih.gov/ihdb/pubs/v3/* 文档径实探 404 勿信（2026-10-26 三候选比对定谳）。
- 参数：`pmid`（纯数字，本地校验；查询参 `pmids` 原名镜像）。
- 形状陷阱：外层 `{"data":[…]}` 壳取首行；**cited_by/cited_by_clin 是 pmid 数组**
  （万级信封爆炸源）→降维计数；计数键=citation_count 非 cited_by；
  citations_per_year 是 float 均值非按年字典。
- 行整形：pmid/doi/title/journal/year/authors（fullName 前 20）/relative_citation_ratio/
  field_citation_rate/expected_citations_per_year/cited_by_count/cited_by_clin_count/
  citations_per_year/is_clinical/is_research_article/nih_percentile
  ——nih_reporter_publications 查出 pmid 后的影响力末跳。
- 真机用例（2026-10-27）：`agentdata research icite_pubs --pmid 26017442`
  → reason「pmid 26017442（Nature 2015）被引 18,319，RCR 737.53（含临床被引——cited_by_clin 在案）」。

## 面 9：`research biorxiv_details`（bioRxiv/medRxiv 详情 · 0.2.4；0.3.88 +--server）

- 上游：`GET https://api.biorxiv.org/details/{server}/{from}/{to}/{cursor}`，keyless。
- 参数（上游原名即路径段）：`from_date`/`to_date`（YYYY-MM-DD 区间，必填）；`cursor`——
  **ROW-OFFSET CURSOR 律**（普查 2026-12-07 原样探针：{cursor} 是行首偏移**非页序号**——
  cursor=1 恰移一行（与页 1 重叠 29/30）、cursor=30 跳 30 行入不相交页；翻页用
  cursor += 上页 count，非 +1；0.3.94 修 help 语义）；
  **0.3.88 `server`**（封闭集 biorxiv|medrxiv 本地墙、默认 biorxiv——medRxiv 姊妹路径收编零新面）。
- 形状陷阱：messages 里 count/total 是**字符串**（'30'/'4619'）须 int 归一；authors 是分号串
  非数组；jatsxml 是全文 XML 的 URL 非内嵌——全文批线走 jatsxml_url，本面只做元数据。
- 行整形：doi/title/category/date/version/authors（分号串原样）/author_corresponding/
  author_corresponding_institution/jatsxml_url；has_more 保守判界（非空页=可能未尽）。
- 真机用例（2026-10-27）：`agentdata research biorxiv_details --from-date 2026-10-01 --to-date 2026-10-07`
  → reason「区间共 1,460 篇，cursor 0 页 30 行（非空页=可能未尽，--cursor 续页），首选 The Role of the
  Left Inferior Frontal Gyrus…（neuroscience，University of Pennsylvania）」。

## 面 10：`research opencitations_citations`（OpenCitations COCI · 0.2.4）

- 上游：`GET https://api.opencitations.net/index/v1/citations/{doi}`，keyless
  （**已迁新主机**，旧 opencitations.org 路径 301）。
- 参数：`doi`（被引 DOI；`doi:` 前缀与 doi.org URL 自动归一剥壳——上游 400 墙错误体自报
  「不带前缀」格式）。
- 形状陷阱：上游 `limit` 参数被**静默忽略**（探针 ?limit=3 仍整发 217 行）——不设假分页，
  整列表回传+计数。
- 行整形：上游原样（oci/citing/cited/creation/timespan/journal_sc/author_sc）。
- 真机用例（2026-10-27）：`agentdata research opencitations_citations --doi 10.1038/nature12373`
  → reason「被引 1,806 次（整列表，上游 limit 被静默忽略不设假分页），最新一条 10.1063/5.0251893
  （2025-05-01）」；rows 首行 oci=06010048871-06120344846。

## 面 11：`research epmc_literature`（Europe PMC /search · 0.3.86）

- 上游：`GET https://www.ebi.ac.uk/europepmc/webservices/rest/search`，keyless（provider id `epmc`
  与 healthcare epmc_search **同 id 跨域复用**——dk-ft 先例：一主机一只礼貌桶 2/4；URL 链律
  单源自 healthcare row_from_upstream——0.3.93 起摘要也在该单源行上（一行一律））。
- 参数（上游原名）：`query`（全字段语法，必填本地墙）；`result_type`→resultType（封闭集
  core/lite/full/idlist，**默认 core**）；`page_size`→pageSize（1-1000 上游墙，
  1001→errCode 404 «Invalid page size»）；`cursor_mark`→cursorMark（'*' 首发）；`sort` 原名自由串。
- **lite 无 abstractText 律**（2026-12-04 探针 p3；0.3.93 起 healthcare 孪生默认 core 翻案——
  医药课程团队反馈「摘要即行主体」，原 0.3.86 裁定「healthcare 只要 AFF 证据行保 lite」废止，
  lite 一面旗可达）：resultType=lite 行 abstractText 长 0；
  core 行带全文摘要（实测 1,086-2,063 字）+journalTitle/pubYear/pmid/doi/pubTypeList——
  无摘要的文献检索面正是本批要修的病，故本面默认 core。
- **CORE-SHAPE JOURNAL 律**（同探针）：lite 行带平键 journalTitle；core 行把平键置 None、
  嵌 journalInfo.journal.title（类型同移 pubType→pubTypeList）——journal 取
  journalTitle→journalInfo.journal.title 两形兼容链，单测双形钉。
- abstractText 含内联 HTML 实体（&lt;i&gt; 等）**照录不剥**——SDK 传上游文本不编辑。
- 行整形：healthcare 基座（id/pmid/source/title/authors/journal/pub_year/cited_by/url——
  PPR=article/PPR/{id}、pmcid=articles/{pmcid}、PAT 无页 None）+abstract/doi/pub_type。
- 真机用例（2026-12-04）：`agentdata research epmc_literature --query "transformer attention models" --page-size 3`
  → 44,481 命中；首行 RNA-RNA Interaction Prediction（Methods in molecular biology，2027，
  摘要 1,086 字）；journal 两形兼容链坐实。

## 面 12：`research ar5iv_fulltext_html`（ar5iv LaTeXML HTML 段图 · 0.3.88 · GLOBAL）

- 上游：`GET https://ar5iv.labs.arxiv.org/html/{arxiv_id}`（accept:"text"——HTML 即载荷），
  keyless（provider id `ar5iv` 新桶 1/2；TTL 7d——一篇论文的转换页是冻结史档）。
- **合规带定位**：arXiv 本体 export.arxiv.org robots blanket Disallow:/ 出局（2026-12-04 双复扫
  定案），ar5iv 是 arXiv 基金会自家 LaTeXML 转换服务（robots 只禁 /log/）——同一篇论文的
  合规替身；进的是**段图**不是全文。
- 参数：`arxiv_id`（`arXiv:` 前缀与 abs URL 壳自动剥）；**双 id 形墙本地前置**——新式
  YYMM.NNNNN[vN]（2409.05591v2）或老式 category/NNNNNNN[vN]（cs/0112017），垃圾 id 不花
  1rps 桶；path_safe="/" 载老式 slash id（TNA document_uri 先例）。
- **段图即载荷律**：283KB 全页过大不进信封——stdlib html.parser 解析 title（首个 h1）/
  abstract（ltx_abstract div，自家 "Abstract" 版面词剥）/sections（h2 段头）；html_url 交原页
  给要整页的人；老 LaTeXML 构建无 ltx_section 类——段数如实不补。
- 未知 id 404 → upstream_not_found 清白轮。
- 探针实证（2026-12-04）：2409.05591v2 MemoRAG title/abstract/十段 283KB；cs/0112017 39KB 三段。
- 真机用例（2026-12-04）：`agentdata research ar5iv_fulltext_html --arxiv-id 2409.05591v2`

## 面 13：`research datacite_dois`（DataCite DOI 注册局检索 · 0.3.88 · GLOBAL）

- 上游：`GET https://api.datacite.org/dois`，keyless（provider id `datacite` 新桶 2/4；TTL 24h）。
- **Crossref 之对**：datasets/software/preprints/images 是 DataCite 自铸的研究输出类
  （query=climate→643,893 实证；arXiv preprint 行携 creators[].affiliation + FOS subjects）。
- 参数：`query`（必填——裸 /dois 走=全注册局 bulk 语义本地拒）；`page_size`→**page[size]**、
  `page`→**page[number]**（**bracket 分页律**：%5B%5D 编码活体受纳——links.next 回声
  `page%5Bnumber%5D`；page_size 1-1000 上游文档墙；page ≥1）。
- 形状陷阱：meta.total 诚实计数；has_more 读 links.next；行在 data[].attributes（JSON:API 壳）；
  creators[].affiliation 是对象数组（name 键）。
- 行整形：doi/title/creators[]{name,affiliation[],name_type}/publisher/publication_year/
  resource_type/subjects[]/url/citation_count/view_count/download_count。
- 探针实证（2026-12-04）：climate 643,893 total、links.next 回声页码。
- 真机用例（2026-12-04）：`agentdata research datacite_dois --query climate --page-size 3`

## 面 14：`research doaj_articles`（DOAJ OA 期刊文献检索 · 0.3.88 · GLOBAL）

- 上游：`GET https://doaj.org/api/search/articles/{q}?pageSize=&page=`（query 走 PATH 段全
  URL 编码），keyless（provider id `doaj` 新桶 1/2；TTL 24h）。
- **CLAMP 律**：pageSize=101 请求答 200 pageSize:50 **静默钳**（半数行无警告，2026-12-04
  探针实证）——本地墙 1-50 诚实拒，不做静默钳的帮凶。
- robots 合规：/search 前缀不触 /api/search/（2026-12-04 查证）。
- 形状陷阱：bibjson 壳——identifier 是 typed 列（doi/pissn/eissn 各取 type 匹配）；journal 是
  嵌套块（country/issns/language/number/publisher/title/volume）；全文藏 link[] type=fulltext。
- 行整形：id/doi/title/abstract/year/month/keywords/authors[]{name,affiliation}/journal 块/
  pissn/eissn/fulltext_url/subjects/last_updated。
- 探针实证（2026-12-04）：vaccine 类词 total 101,948、pageSize 钳矩阵。
- 真机用例（2026-12-04）：`agentdata research doaj_articles --query vaccine --page-size 3`

## 面 15：`research epmc_citations`（Europe PMC 被引清单 · 0.3.88 · GLOBAL）

- 上游：`GET https://www.ebi.ac.uk/europepmc/webservices/rest/{src}/{ext_id}/citations`，
  keyless（epmc 桶第三面——一主机一只礼貌桶 2/4；TTL 7d——被引数是慢变量）。
- **ID-FORM 律**（本批最险的静默墙）：`id` 归一两路径段——裸数字→MED/{digits}、PMC\d+→
  PMC/PMC\d+；错形=上游**静默 hitCount=0**（/PMC/8371605→0 vs /PMC/PMC8371605→36,206
  同日实证）；PMC+裸数字本地拒 usage_error（语义含糊不猜）。
- 参数：`page_size`→pageSize、`offset`→**offSet**（camelCase 骑行）。
- **DEAD-OFFSET 律**（普查 2026-12-07）：/citations 上游**忽略一切行首拼写**——offset/
  offSet/start 三拼写 × offSet 0/5/10 原样探针全回显 offSet:0 且行集恒同（MED/26017442）；
  pageSize 活（=5 得 5 行）、深分页在该端点已死——offset 留线待其复活；0.3.94 注记。
- 行整形：id/source/title/pub_year/journal_abbreviation/volume/page_info/author_string/
  citation_type/cited_by_count/url。
- 探针实证（2026-12-04）：PMC8371605 被引 36,206。
- 真机用例（2026-12-04）：`agentdata research epmc_citations --id PMC8371605 --page-size 3`

## 面 16：`research epmc_fulltext`（Europe PMC JATS 全文段图 · 0.3.88 · GLOBAL）

- 上游：`GET https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML`
  （accept:"text"——JATS XML 即载荷），keyless（epmc 桶第四面 2/4；TTL 7d——已发布卷是
  冻结史档）。
- **NON-OA 500 律**：无全文文章答**确定性 500**（PMC11492715 复现）——文章级诚实 miss、
  重试无解（与瞬时 5xx 的分界：同码不同义，本面按 not-retry 处理并在 reason 说明）；
  无 notFound 实路：未知 PMCID 同答 5xx（直探 PMC123/PMC00000001 均 500）→ upstream_unavailable——op 的 notFound:[404] 防御在册不删。
- 形状陷阱：stdlib ElementTree **命名空间盲解析**（tag.rsplit("}")）；journal-title 在
  journal-meta/journal-title-group/journal-title 嵌套；abstract 自家 `<title>Abstract</title>`
  是版面剥；sec 嵌套 sec 克隆排除。
- 行整形：pmcid/found/title/journal/year/abstract/sections[]{heading,text}/n_sections/
  body_chars/html_url。
- 探针实证（2026-12-04）：PMC13227603 二十六段 54,399 字（段文本不含 sec 自身 title——0.3.88 测试钉出后修正）（与 ar5iv 段图对分立：那边
  arXiv 预印本 LaTeXML HTML、这边 PMC 校录版 JATS）。
- 真机用例（2026-12-04）：`agentdata research epmc_fulltext --pmcid PMC13227603`

## 面 17：`research hf_papers_daily`（Hugging Face 当日论文窗 · 0.3.88 · GLOBAL）

- 上游：`GET https://huggingface.co/api/papers`，keyless（provider id `hf` 新桶 2/4；TTL 24h）。
- **两日窗律**：当前 daily-papers 窗 ~50 行固定、无分页无史档（昨日窗上游即失，2026-12-04
  实证）——count 即全答案；要史档得在窗内日收（收割侧义务）。
- social signal=upvotes（社区在读哪些 AI 论文——学术索引不载的面）；ai_summary 是上游自家
  模型 gloss，与作者摘要并列照录。
- 参数：`q` 可选——**DEAD-Q 律**（普查 2026-12-07：上游忽略 q——'attention' 与乱码种子
  皆回同一 50 行日窗；窗即全答案、要子集本地滤）；防御 dict 壳（上游错误页解析成 JSON 时置空）。
  0.3.94 注记（help/docstring/卡片三层同步）。
- 行整形：arxiv_id/title/upvotes/published_at/authors/summary/ai_summary/organization/
  project_page/url（huggingface.co/papers/{id}）。
- 探针实证（2026-12-04）：窗口 50 行 upvotes 有序。
- 真机用例（2026-12-04）：`agentdata research hf_papers_daily`

## 面 18：`research openalex_sources`（OpenAlex 期刊/源清单册 · 0.3.88 · GLOBAL）

- 上游：`GET https://api.openalex.org/sources`，keyless（openalex 主桶 5/5 共享——search
  收窄不扩量；TTL 24h）。
- **ISSN-L 三键律**：issn_l/issn[]/display_name 接 unpaywall（journal_issn_l）与 DOAJ
  （journal.issns）join 脊柱；is_in_doaj 旗即 OA 判定桥。
- 参数：`search`（必填——裸 /sources=全注册册 bulk 语义本地拒）；`per_page`→per-page（1-200
  同 works）。
- 行整形：id/issn_l/issn/display_name/host_organization_name/country_code/type/works_count/
  cited_by_count/is_oa/is_in_doaj/homepage_url/first_publication_year/last_publication_year/
  alternate_titles。
- 探针实证（2026-12-04）：Nature issn_l=0028-0836 **is_in_doaj=false**（闭源刊不在 DOAJ 是真答案）、
  is_oa=false——旗子如实，不因刊名显赫而翻。
- 真机用例（2026-12-04）：`agentdata research openalex_sources --search nature --per-page 3`

## 面 19：`research unpaywall_doi`（Unpaywall OA 副本卡 · 0.3.88 · GLOBAL）

- 上游：`GET https://api.unpaywall.org/v2/{doi}?email=`，keyless（provider id `unpaywall`
  新桶 2/4；TTL 24h——OA 状态慢漂）。
- **EMAIL 律**：email 参数上游必填（缺之 422 «Email address required in API call»，
  2026-12-04 实证）——文档化占位 DEFAULT_EMAIL=agentdata-sdk@example.org 随行，重户 help
  教自报（礼貌池语义，AGENTDATA_CONTACT 同族但不硬编码身份入仓）。
- path_safe="/"：DOI 后缀斜杠原样上线（10.1038/nature12373——TNA 先例；与 opencitations
  的 %2F 形分立，各随上游实态）。
- **OA 副本卡**：best_oa_location 是唯一可解链接（url/url_for_pdf/license/version/evidence/
  host_type 六键投影）；journal_issn_l 即接 openalex_sources（issn_l）与 DOAJ（journal.issns）
  join 键；不在 Unpaywall=真答案（404 → upstream_not_found 清白轮，非重试错误）。
- 行整形：doi/is_oa/oa_status/journal_name/journal_issn_l/genre/published_date/title/
  has_repository_copy/best_oa 六键/n_oa_locations。
- 探针实证（2026-12-04）：10.1038/nature12373 is_oa=true oa_status=green、best=repository
  acceptedVersion license=None、n_oa_locations=6（PMC4221854）。
- 真机用例（2026-12-04）：`agentdata research unpaywall_doi --doi 10.1038/nature12373`

## 面 20：`research econstor_search`（EconStor OAI-PMH 收割游标 · 0.3.91 · GLOBAL）

- 上游：`GET https://oai.econstor.eu/oai?verb=ListIdentifiers&metadataPrefix=oai_dc&…`，keyless
  （provider id `econstor` 新桶 1/2；TTL 24h——册752 分界律：EconStor 直连全链入 SDK）。
- **EXCLUSIVE-TOKEN 律**：resumptionToken 与 verb **独行**——token 在手时 from/until/set 骑行
  即上游 badArgument（2026-12-04 verb 矩阵实证）；本地先拒（token 与窗/set 并给=usage_error、
  token=''同拒）；OAI 200-error 体（`<error code="badArgument">`）→ usage_error 带 verb-独行提示。
- OAI 无关键词查询：datestamp 窗（--from/--until）与 setSpec（--set：open_access / ddc:330 /
  doc-type:workingPaper…）是唯一过滤面；100 ids/页上游钉死；completeListSize 骑 resumptionToken
  节点（分页真源）。
- 行整形：rows{identifier/datestamp/setSpec[]}、resumption_token、complete_list_size、params
  回显；每行 10419/<N> 句柄号即 econstor_pdf 的 identifier。
- 探针实证（2026-12-04）：2026-11 窗 100 行/全窗 completeListSize=3,086。
- 真机用例（2026-12-04）：`agentdata research econstor_search --from 2026-11-01 --until 2026-11-30`

## 面 21：`research econstor_pdf`（EconStor 单篇记录 + PDF 指针 · 0.3.91 · GLOBAL）

- 上游：`GET https://oai.econstor.eu/oai?verb=GetRecord&identifier=oai:econstor.eu:10419/<N>` +
  handle 页 `GET https://www.econstor.eu/handle/10419/<N>`（econstor 桶共担；PDF 指针 TTL 7d——
  存档论文冻结）。
- **双证据 PDF**：handle 页 meta `citation_pdf_url` 与可见 bitstream href 互证后才落 pdf_url；
  robots 只禁 DSpace UI 搜索路径，`/oai/` 与 `/handle/` 开放（2026-12-04 查证）。
- identifier 三形本地归一：`oai:econstor.eu:10419/<N>` | `10419/<N>` | 裸 `<N>`；handle 页 href
  带 `&#x2F;` HTML 实体须解码。
- record.identifier 列**三套标识系统逐字**（gbv-ppn / hdl.handle.net / RePEc——RePEc 句柄接经济
  学引文图）；type 是 doc-type:* 原形。
- 行整形：found/number/record{title/creator[]/subject[]/description/date/type/identifier[]/
  language/rights/publisher}/pdf_url/pdf_title/handle。
- 探针实证（2026-12-04）：10419/344184（'Governing with the Chain'）整卡+PDF 双证据。
- 真机用例（2026-12-04）：`agentdata research econstor_pdf --identifier 10419/344184`

## 面 22：`research crossref_retractions`（DOI 注册库撤稿通道 · 0.3.92 · GLOBAL）

- 上游：`GET https://api.crossref.org/works?filter=update-type:retraction`（通知检索）与
  `GET https://api.crossref.org/works/{doi}`（单篇裁决）——**零新 provider**（crossref 桶第三面：
  works / retractions 共桶，机构=全球现象 GLOBAL 沿用）。
- **双模**：--doi → **DOUBLE-LINK VERDICT**（一跳 /works/{doi} 同时答两向——status retracted
  （updated-by[] 载通知链）/ retraction_notice（该 DOI 本身就是通知）/ not_marked，另附出版方
  'RETRACTED:' 标题章）；--query → 通知检索（query.bibliographic，每行 update_to[] 指向原作）；
  裸调=最新通知浏览。
- **ENUM-FIRST 律**（册756）：type:retraction 与 relation-type:is-retraction-of 双双 400——
  update-type 是唯一门（枚举先问，禁自造过滤器）；select 在 /works/{doi} 单篇径整参被拒
  （parameter-not-allowed）——本地投影替代。
- 通知行 source 逐字两值：`retraction-watch`（携 record-id）| `publisher`——双边标记（RW+出版方
  各一条）是常态不是重复；update-to/updated-by 条目 {DOI, type, label, source, record-id, updated}。
- **path_safe DOI 律**：/works/{doi} 的 DOI 斜杠必须裸骑（%2F 转义即 404——TNA document_uri 律
  第二现）；op 声明 path_safe="/"。
- 10,000 offset 墙同 works：深页走 cursor（next_cursor 回传）；82,421 通知在库（2026-12-07）。
- 行整形：verdict 模 {doi/status/title/retracted_prefix/type/container_title/year/updated_by[]/
  update_to[]}；检索模 {total/count/rows[{doi/title/container_title/year/update_to[]}]/next_cursor}。
- 探针实证（2026-12-07）：10.1177/1758835919874651 retracted 双边（RW record 48846 + publisher）；
  通知页 top 行 update_to 指回原作。tmp/probe-wrap-e30/
- 真机用例（2026-12-07）：`agentdata research crossref_retractions --doi 10.1177/1758835919874651`


## 面 23：`research stackexchange_search_advanced`（SE 实践问答高级检索 · 0.3.95 · GLOBAL）

- 上游：`GET https://api.stackexchange.com/2.3/search/advanced`（keyless；advanced 端点因为
  **sort=relevance 仅此端点有**——裸 /search 无 relevance 排序，端点选择即面语义）。
- **QUOTA 律**：匿名 300/day/IP **共享池**（quota_max=300 每信封可见；探针日 300→288）——
  0.25 rps 配速+24h 缓存（=quota 窗）+绝不扇出、quota_remaining 随信封、backoff 上游节流信号照录；
  仅本地执行（托管烧共享池损人且 CC BY-SA 再分发义务重——不立 hosted/premium 面）。
- **GZIP 律**（册761 翻案）：SE 仅在客户端声明 Accept-Encoding 时才 gzip——宅 transport
  （stdlib urllib 无该头）收**明文 JSON**；「gzip 强制」是探针栈自带头的伪影。
- **LICENSE 律**：每行 content_license verbatim（stackoverflow=CC BY-SA 3.0、workplace=4.0
  ——**逐站点版本**），再分发继承署名/同牌义务归调用方；owner=假名账户载荷
  （display_name/user_id/reputation）非自然人面板——面查问题非查人。
- 默认 filter（无 filter 参数）已含 content_license/accepted_answer_id（有答案时）/last_edit_date
  ——零定制 filter。
- 行整形：question_id/title/link/score/answer_count/view_count/is_answered/accepted_answer_id/
  tags[]/creation_date/last_activity_date/last_edit_date(epoch→ISO)/content_license/owner{四键}。
- 探针实证（2026-12-07）：workplace "urgent laptop replacement" 与 stackoverflow "asset
  management" 双站、quota 300→288。tmp/probe-ats-0394/
- 真机用例（2026-12-07）：`agentdata research stackexchange_search_advanced --q "asset management" --site stackoverflow --pagesize 3`


## 面 24：`research wikidata_entity`（Wikidata EntityData 实体卡 · 0.3.97 · GLOBAL）

- 上游：`GET https://www.wikidata.org/wiki/Special:EntityData/{qid}.json`（keyless）。
- **ENTITYDATA-DOOR 律**：该路径是 www.wikidata.org **唯一 robots 清白门**——通配组里
  `Allow: /wiki/Special:EntityData/*.json`（长 27）压过 Disallow 前缀段（长 25，逐字符
  最长匹配规矩）；REST `/w/` 路由全站禁、永不进。
- **MISSING-ENGLISH-LABEL 律**：Q42（Douglas Adams）有 75 个 label 而无一 `en`——label
  三级回落 exact lang → `lang-*` 区域变体 → `{lang}wiki` sitelink 标题，`label_source`
  记录答路（label / label[lang-X] / sitelink），永不编造。
- claims 紧缩投影：每属性 ≤5 值有序列表，datatype 走形（wikibase-entityid→id、time→ISO 串、
  quantity→amount+unit(id)、globe-coordinate→lat/lon、monolingualtext→text、
  somevalue/novalue→None）；`--prop P569` 钻取换单属性 prop_rows 全行
  （value/rank/qualifiers 紧缩/references 计数）。
- **CC0 BRIDGE 律**：EntityData JSON=结构化数据（Wikidata:Licensing 逐字「released into the
  public domain under Creative Commons Zero」）；命名空间散文 CC BY-SA 永不搭此端点；
  P661（PubChem CID）外部 id 串=名字→CID 桥——接 pubchem_compound（PUG-REST 名字解析器
  被 robots 禁后的合法通路；Q166261→2244 实证）。
- 未知 QID=404 HTML 文体（notFound [404] 清白轮）；限流 0.5/2（无公布数字——礼貌档）、TTL 24h。
- 探针实证（2026-12-08）：Q42 回落链全三巷、P661→2244、robots 两规则逐字比对。
  tmp/probe-research-0397/
- 真机用例（2026-12-08）：`agentdata research wikidata_entity --qid Q42`

## 面 25：`research pubchem_compound`（PubChem PUG-View 化合物切片 · 0.3.97 · US）

- 上游：`GET https://pubchem.ncbi.nlm.nih.gov/rest/pug_view/data/compound/{cid}/JSON?heading=<TOC>`
  （keyless；heading 切单 TOC 子树，默认 Computed Properties）。
- **ROBOTS DOOR 律**：/rest/pug/ 被 robots Disallow——**含名字→CID 解析器**（/rest/pug/ 系
  全谱）；robots 文件自带注释「Keep /rest/pug/ scoped so /rest/pug_view remains crawlable」
  把 /rest/pug_view/ 划回可爬——面骑 pug_view，PUG-REST 永不进。
- **CID-ONLY 律**（上游文档逐字）：PUG-View takes only CID（不收化学名/InChIKey 等）；
  多 CID 不支持；heading 只切一层（索引端点 /rest/pug_view/index/compound/{cid}/JSON 出
  TOC 全谱 21 大节）；未知 CID=404 PUGVIEW.NotFound、已知 CID 配未知 heading=同走 404
  （「not all records carry all headings」——一个清白 miss 通道两用）；503 可能回 HTML 瞬态体。
- 速率（grade A）：USAGE POLICY 逐字「not make more than 5 requests per second」+
  「cannot offer API keys or whitelists」——1/3 贴线留裕度，keyless-only 双重确认；
  TTL 7d（计算块按 PubChem 版次冻结）。
- 值行=叶 Information 行拍平（同行重复串去重保序、**跨行不去重**——多源同值各留一行带归引）；
  ReferenceNumber→Record.Reference SourceName 归并、reference 逐字（"Computed by PubChem …"）。
- 探针实证（2026-12-08）：CID 2244 aspirin 全记录切 Computed Properties 18 叶节、
  名字入参 400 PUGVIEW.BadRequest（CID-only 反证）。tmp/probe-research-0397/
- 真机用例（2026-12-08）：`agentdata research pubchem_compound --cid 2244`

## 面 26：`research ebi_proteins`（UniProtKB 蛋白记录 EBI 双巷 · 0.3.97 · GLOBAL）

- 上游：`GET https://www.ebi.ac.uk/proteins/api/proteins/{accession}`（单条全记录）/
  `GET …/proteins?gene=&taxid=&size=&offset=&format=json`（检索；keyless）。
- **TWO-LANE 律**：accession 巷=一条完整 UniProtKB 记录（Swiss-Prot 级，P38398 实测 313
  features/342 dbReferences）；gene 巷=**按 accession 排序**的检索——正典条目不保首页
  （BRCA1 首页=TrEMBL 碎片 A0A087WTT3_HUMAN 打头）；`info.type` 每行随行当质量信号；
  XOR 本地墙（双给/双缺 usage_error）；has_more=满页信号。
- 缺席语义三分：错形 accession=上游 400 `errorMessage` JSON；形好而缺（P99999）=**真 200
  记录条目**（CYC_HUMAN——缺席不是上游错误）；无意义 gene=200 `[]`。TrEMBL 行是
  submittedName 非 recommendedName；swagger spec 四路全 404（文档页 JS 壳）——参数只收
  探针实证四键，未宣证的 reviewed 滤不收。
- 速率（grade A）：EBI 官方「We limit your requests to 200 requests/second/user」——0.5/2
  远贴线下（闲置保护）；robots 爬侧 Crawl-delay: 10 只管爬通道不随 API 桶；TTL 7d。
- license：cc-by-4.0（UniProt 声明+EBI ToU「expects attribution」「imposes no additional
  restriction … than those provided by the data owner」逐字）。
- 探针实证（2026-12-08）：P38398 全记录、BRCA1 gene 巷序、P99999 三分语义、offset 分页。
  tmp/probe-research-0397/
- 真机用例（2026-12-08）：`agentdata research ebi_proteins --accession P38398`

## 共同语义

- 四件套信封 + query 回显四元组（upstream=实发可重放）；本域二十六面无糖衣参数（生而平铺；
  biorxiv --server 是路径段语义非糖衣；wikidata --lang/--prop 是门语义非糖衣）。
- 限流：礼貌档 1-5 rps 按上游 stated 配额分档；传输卫生六件套全生效。
- 缓存 ttl 24h（0.3.88 起 epmc citations/fulltext 与 ar5iv 读层 **7d**——已发布卷/被引数是
  冻结史档；hf/unpaywall/datacite/doaj 24h；0.3.97 起 pubchem/ebi **7d**（计算块按版次冻结、UniProt 缓释），wikidata 24h（modified 戳日动））。
- 公司边纪律：org_name 拼接**非归一**——落库前以 org_uei/org_duns 收窄；机构边以 ROR 为
  权威锚（OpenAlex institutions 候选人工选 ROR，不自动取首位）。

## 未封面（候选，不承诺）

- **arXiv（三翻定谳出局——robots 负册；0.3.88 合规替身已入册）**：export.arxiv.org API 本
  egress 复活 200（2026-12-04 探针 p2：Atom XML 全字段），但 robots 三门钉死——
  export.arxiv.org/robots.txt 全站 `User-agent: * / Disallow: /`（26 字节）；arxiv.org 与
  www.arxiv.org 显式 `Disallow: /api, /search, /oai2`——robots 合规带下无可进面
  （api2.sgx.com/ES BME 同判），**复检触发器=robots.txt 变更**；全文读取由
  ar5iv_fulltext_html 接管（arXiv 基金会自家 LaTeXML 转换服务，面 12）；预印本检索改道
  openalex_works --work-type preprint（4,023,791 篇池，venue=arXiv，摘要 854-1,022 字实测）。
- **PubMed / eutils（0.3.88 新负——robots 负册）**：eutils.ncbi.nlm.nih.gov/robots.txt 全站
  `User-agent: * / Disallow: /`（2026-12-04 复扫，调研册 748 的 robots 读 bug 曾漏判）——
  pubmed_search 候选撤销（**2026-12-08 E34 复核逐字原样、触发器未触发**——册757 的 pubmed_eutils 候选撤销），PubMed 文献检索改道 epmc（Europe PMC 镜像同库 core 摘要线）、影响力指标走 icite）；
  **复检触发器=robots.txt 变更**。
- **PubChem PUG-REST（0.3.97 新负——path-level robots 负册）**：pubchem robots Disallow
  /rest/pug/ 全谱（含名字→CID 解析器）；/rest/pug_view/ 由 robots 文件自带注释划回可爬——
  CID 面已入册（面 25），PUG-REST 检索/解析巷**不立面**；**复检触发器=robots.txt 变更**。
- GtR detail 二跳机构边面；NSF 历史全量批线；EU FTS/CORDIS SDK 面（raw 先行）；
  ORCID employments（活面但 Talent 红线维持不入门面）；OpenAIRE（形状复杂留批线）；
  Semantic Scholar（keyless 共享池慢性 429，GDELT 同型不封装）；
  Unpaywall bulk 端点（/getKbSubscriptions 等订阅制口=批线候选非面）。
