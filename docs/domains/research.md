# research — 研发·论文·科研机构域

> domain: research
> 立轴：2026-10-26（用户亲提「grants+论文并 research 域」+codex 两轮对辩+10 活面探针实锚；
> 0.2.2 曾以 grants 立轴，0.2.4 改主名 research——旧名冻结弃用别名至 0.3.0）
> 定位：**资金流入 × 产出流出 × 机构画像 × 影响力**四支柱的企业研发尽调证据边：
> 谁拿了公共资助（NIH/NSF/UKRI）→ 产出了什么论文（OpenAlex/Crossref/bioRxiv）→
> 在哪些机构（ROR/OpenAlex institutions）→ 学术影响多大（iCite/OpenCitations）。
> 竞品参照：1stAuthor Grants 域 1.31M 条（NIH+NSF+CORDIS）+ Papers 域（arXiv/bioRxiv/medRxiv
> 全文+RAG 问答）——其卖「读」（credits 计价的 LLM 服务），我们卖「边」（keyless 元数据层）。
> 0.3.88 E28 增两柱：**全文读取**（ar5iv/epmc 段图——arXiv 本体 robots 出局由 arXiv 基金会
> 自家 ar5iv 接管）× **OA 获取**（unpaywall 副本卡）——11→19 面、212 源；
> 0.3.90 修复批（0 新面）：实测演练 tmp/probe-research-0289/ 复现三症后落四律——
> select 别名+69 键上游封闭集本地拒、pdf_url/relevance_score 投影、SEARCH×SORT 律、
> 传输 4xx 上游原话透传；
> join 脊柱=ISSN-L（openalex_sources↔unpaywall↔doaj）+DOI（crossref/opencitations/datacite/
> unpaywall/ar5iv↔arxiv_id↔hf）。

## §1 源地图（2026-10-26 探针实锚，tmp/probe-openalex/ + tmp/probe-research/）

| 源 | 辖区 | 面 | keyless | 状态 |
|---|---|---|---|---|
| NIH RePORTER v2 | US | POST /v2/projects/search | ✅ | **SDK 0.2.2 上线**（research nih_reporter_projects）；raw 批线 harvest/us/nih-reporter 8.1GB 现役 |
| NIH RePORTER v2 | US | POST /v2/publications/search（资助↔论文桥） | ✅ | **SDK 0.2.4 上线**（research nih_reporter_publications）；criteria 只认 pmids/appl_ids 唯二键 |
| NSF Awards API v1 | US | GET /services/v1/awards.json | ✅ | **SDK 0.2.2 上线**（research nsf_awards）；raw 批线未启动 |
| OpenAlex | 全球 | GET /works + /institutions | ✅ | **SDK 0.2.4 上线**（research openalex_works / openalex_institutions）；raw 批线未启动；0.3.86 DX2：works 补 abstract（inverted-index 重建）+ venue 投影、from/to_publication_date + work_type（25 型封闭集）+ sort 参数；0.3.90 修复批：select 收友好名作别名+69 键封闭集本地拒（逐字取自 select-400 报错原文）、行补 pdf_url（best_oa_location.pdf_url）+ relevance_score（仅随 search）、SEARCH×SORT 律（--search 单用=相关性排序；叠 cited_by_count 在全文池翻巨引无关文——EHT 黑洞论文金融查询 #3 实证；经典文=--title-search×cited_by_count） |
| Crossref | 全球 | GET /works（funder/award 过滤桥） | ✅ | **SDK 0.2.4 上线**（research crossref_works） |
| UKRI GtR | UK | GET /gtr/api/projects | ✅ | **SDK 0.2.4 上线**（research gb_gtr_projects）；机构边在 detail 二跳（LEAD_ORG）未封装 |
| NIH iCite | US | GET /api/pubs?pmids=（真径；文档径 /ihdb/pubs/v3 404） | ✅ | **SDK 0.2.4 上线**（research icite_pubs）；cited_by/cited_by_clin 是 pmid 数组降维计数 |
| bioRxiv API | 全球 | GET /details/biorxiv/{from}/{to}/{cursor} | ✅ | **SDK 0.2.4 上线**（research biorxiv_details）；全文走行内 jatsxml_url 链接 |
| OpenCitations COCI | 全球 | GET /index/v1/citations/{doi} | ✅ | **SDK 0.2.4 上线**（research opencitations_citations）；已迁新主机 api.opencitations.net |
| Europe PMC | 全球 | GET /search（research 域主题文献面） | ✅ | **SDK 0.3.86 上线**（research epmc_literature——resultType=core 默认带摘要；与 healthcare epmc_search 同 id 跨域复用=dk-ft 先例）；probe tmp/probe-dx2-research/ |
| Europe PMC | 全球 | GET /{src}/{ext_id}/citations + /{pmcid}/fullTextXML | ✅ | **SDK 0.3.88 上线**（research epmc_citations——被引清单 ID-FORM 律；epmc_fulltext——JATS 全文段图 NON-OA 500 律）；probe tmp/probe-research-e28/ |
| ar5iv | 全球 | GET /html/{arxiv_id}（LaTeXML HTML） | ✅ | **SDK 0.3.88 上线**（research ar5iv_fulltext_html——段图即载荷；arXiv 本体 robots 出局的合规替身，arXiv 基金会自家转换服务）；probe tmp/probe-research-e28/ |
| Unpaywall | 全球 | GET /v2/{doi}?email= | ✅ | **SDK 0.3.88 上线**（research unpaywall_doi——OA 副本卡 EMAIL 律）；probe tmp/probe-research-e28/ |
| DataCite | 全球 | GET /dois（bracket 分页） | ✅ | **SDK 0.3.88 上线**（research datacite_dois——非 Crossref 研究输出注册局 datasets/software/preprints）；probe tmp/probe-research-e28/ |
| DOAJ | 全球 | GET /api/search/articles/{q} | ✅ | **SDK 0.3.88 上线**（research doaj_articles——OA 期刊文献 CLAMP 律 1-50）；probe tmp/probe-research-e28/ |
| Hugging Face | 全球 | GET /api/papers | ✅ | **SDK 0.3.88 上线**（research hf_papers_daily——两日窗律社区 upvotes 信号）；probe tmp/probe-research-e28/ |
| arXiv | 全球 | export.arxiv.org API（Atom） | ❌ robots | **三翻定谳出局**（0.3.86；0.3.88 复扫再确认）：API 活 200 但 robots 钉死（export 全站 Disallow:/；arxiv.org Disallow: /api,/search,/oai2）——合规带不进；全文读取改道 ar5iv（上行）、预印本检索改道 openalex_works --work-type preprint |
| PubMed / eutils | 全球 | eutils E-utilities | ❌ robots | **0.3.88 新负**（册748 robots 读 bug 曾漏判）：eutils.ncbi.nlm.nih.gov 全站 Disallow:/——pubmed_search 候选撤销；文献检索改道 epmc（同库镜像） |
| CORDIS | EU | 无 API（404 SPA 壳） | — | raw zip 走批线（调研册在册）；无 SDK 面 |
| EU FTS | EU | 逐年 CSV 2007→2025 | ✅ | 配方在册（esg 域 eu_fts 已有 SDK 面邻接）；未落本域 |
| Semantic Scholar | 全球 | graph API | ⚠️ | 首探即 429（keyless 共享池慢性挤）——GDELT 同型降级，不封装 |

## §2 SDK 面（真源：research-thirdparty-api-design.md；参数级对照=sdk/python/mapping/research.md 分册；0.3.88 起 19 面）

- 资金流入：`research nih_reporter_projects` / `research nsf_awards` / `research gb_gtr_projects`
- 产出流出：`research openalex_works` / `research crossref_works` / `research biorxiv_details`（0.3.88 +--server biorxiv|medrxiv）/ `research epmc_literature`（0.3.86——主题文献带摘要；论文/文献/学术/预印本别名首排 openalex_works，见 _aliases.json rank 律）/ `research datacite_dois`（0.3.88——非 Crossref 研究输出）/ `research doaj_articles`（0.3.88——OA 期刊文献）/ `research hf_papers_daily`（0.3.88——社区信号当日窗）
- **全文读取（0.3.88 新柱）**：`research ar5iv_fulltext_html`（arXiv 合规替身段图）/ `research epmc_fulltext`（JATS 段图）；OpenAlex 期刊册 `research openalex_sources`（0.3.88——ISSN-L 三键）
- **OA 获取（0.3.88 新柱）**：`research unpaywall_doi`（按 DOI OA 副本卡，EMAIL 律）
- 机构画像：`research openalex_institutions`（候选列表不自动取首位——codex 约束一）
- 影响力：`research icite_pubs` / `research opencitations_citations` / `research epmc_citations`（0.3.88——被引清单 ID-FORM 律）
- 桥：`research nih_reporter_publications`（applid↔pmid，资助→论文直连边）

## §3 raw 批线

- `us/nih-reporter`（现役 8.1GB）：按 org 全量分批走 API；manifest 账本续跑。
- 候补：NSF 全量（awards.json offset walk）、CORDIS xlsx.zip、OpenAlex snapshot（官方全量件）。

## §4 与其他域的边（邻接面不迁移）

- `company`：org_uei/org_duns → UEI/DUNS 收窄键（USAspending 同键族）；
  **ror_organizations 留 company 域**（ROR=机构身份邻接法人面）。
- `healthcare`：**epmc_search 留 healthcare 域**（欧洲文献库=医药文献面）；NIH 资助≈生物医学研发线。
- `esg`：EU FTS 资助面邻接（补贴=资助的监管披露口径）。
- `legal`：无直接边。

## §5 立项档案

- codex 两轮对辩简报/答卷：`tmp/probe-interface/research-domain-{brief,codex}-r{1,2}.txt`
- 探针证据：`tmp/probe-openalex/`、`tmp/probe-research/`（含 NIH publications 唯二键闭环、
  Crossref award.number 收缩、COCI limit 静默忽略、bioRxiv 字符串计数等形状事实）
