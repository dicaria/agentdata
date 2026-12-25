# company 领域 raw 样本包（git 版）

为 **staging 设计 / 字段映射 / 解析器预研** 提供的眼见为实物料，随仓库走（不依赖 E 盘数据根）。
官方公开数据的切片（2026-09-21 ~ 09-24 批），**9 个文件 / 约 2MB**（hkexnews PDF 占 1.85MB）。
与 healthcare 包同规（`docs/domains/samples/healthcare/README.md`）：样本只做设计输入，设计产出回写 `docs/domains/company.md`。

## 脱敏规则（进 git 的硬前提）

- **个体工商户数据不进行值**：山东枣庄批内仅个体户文件，只留分节注记；菏泽/日照等地市优先选企业级文件。
- **officers 等 person 级字段保键形、值置空**：OpenRegister 样本的 officers 数组保留完整 schema 但 name/firstname/lastname/city 全部 null。
- 组织/产品级公开数据（LEI 记录、法人番号、GSXT 许可、处罚决定书、年报页）原样保留。
- 需要看**带值全量行**时去 raw（E 盘数据根），不在 git 里找。

## 文件清单

| 文件 | 内容 | 设计用途 |
|---|---|---|
| `gleif-lei-page.sample.json` | cursor API 一页：meta + links + 前 2 条 LEI 记录（含 PREVIOUS_LEGAL_NAME 嵌套） | GLEIF staging 已发，字段回查锚 |
| `offeneregister.sample.jsonl` | 前 3 条 `all_attributes` 全字段（officers 已脱敏） | DE 登记层 531 万主体解析设计 |
| `firds-fulins-c.sample.xml` | FULINS_C 关系全量 XML 前 32KB（ISO 20022 BizData） | LEI 关系面 staging 设计 |
| `nta-zenkoku.headers-rows.txt` | 全国全量 CSV 表头 + 前 3 行（日英双语列） | JP 583 万法人番号解析设计 |
| `gsxt-ekeyareas.sample.json` | rows 最多的一页（12 行：license/name/orderTs/uscc） | CN 资质核验接口形态锚 |
| `sd-opendata-10cities.sample.txt` | 山东 10 地市批内首个企业级文件头 20 行并档（RDF/XML 与 CSV 双形态） | 地市开放数据字段漂移实证 |
| `gxt-hebei-tzgg-notice.docx` | 河北工信通知公告 1 份整档 | 政府公示 docx 表格解析锚 |
| `csrc-penalty-decision.sample.html` | 证监会处罚决定 1 份整档 | CSRC 处罚线（P0 未开）形态预研 |
| `hkexnews-annual-report.first-pages.pdf` | HK 年报前 4 页（pymupdf 切页） | 披露层 PDF 抽样形态 |

## 缺陷注记（2026-10-14 实查）

- **KBO（be/kbo）raw 损坏**：`download_cbe.zip` 解开是 **HTML meta-refresh 跳转页**（非数据），重试批 `2026-09-22-cbe-full-v2/` 为空——样本无法切，**挂重采**（需带 cookie/session 的真下载通道）。
- **GSXT ekeyareas 稀疏**：125 个分区文件合计仅 2,686 行、且 1 件为 list 形状离群——接口只回部分区段，覆盖面待另开通道。
- **山东青岛（qddata）空批**：批内仅 manifest 无数据文件（下载未遂）；枣庄仅个体户数据（脱敏不进行值）。

## 维护

- 样本是**设计期快照**：新批落地或字段漂移后重抽。构建脚本 `tmp/probe-samples/build-company-pack.py`（zip/bz2 流式切片 + PDF 切页 + officers 脱敏）。
- 新增样本先问三件事：**有没有个人数据？能不能并进已有文件？没有它设计是否缺一块？**——三问过不了就不加。
