# healthcare 领域 raw 样本包（git 版）

为 **staging 设计 / 字段映射 / qa 门对辩** 提供的眼见为实物料，随仓库走（不依赖 E 盘数据根）。
官方公开数据的切片（2026-10-12/13 批），**15 个文件 / 约 1.2MB**，文件数刻意压住不膨胀。

## 脱敏规则（进 git 的硬前提）

- **个人联系方式零入库**：NPPES 与 CMS 的 person 级数据**只进表头不进行值**；ClinicalTrials 样本中所有 phone/email/fax 字段已置 null；DAC 医生档案、Facility Affiliation 不带数据行。
- 组织/产品级公开数据（FDA 申请人、集采中选企业、医院主档、许可公示要素）原样保留。
- 需要看**带值全量行**时去 raw（E 盘数据根），不在 git 里找。

## 文件清单

| 文件 | 内容 | 设计用途 |
|---|---|---|
| `openfda.samples.json` | 10 端点 × 前 5 条（label 2 条且 >4K 字符字段截断），**合法 JSON** | drugsfda/510k/pma 已发射；ndc/registrationlisting/enforcement 待设计；label/udi 合规裁决 |
| `clinicaltrials.sample.json` | 前 2 个 study 完整结构（phone/email/fax=null） | P1 发射：sponsor 建实体、locations[].facility 建机构候选 |
| `cms.headers.txt` | 16 张 CSV 的表头行（core 8 + quality 8）+ **drugspend 4 CSV 表头**（ptb-annual/ptb-quarterly/ptd-annual，Medicare 药品支出） | 医院主档（CCN）/护理院（FPN）/质量面列清单；drugspend 列形态 |
| `cms.hospital-general.rows.csv` | 医院主档前 3 行（含表头，机构公开数据） | CCN 锚 + 类型/所有权/评级字段实值 |
| `nppes.headers.txt` | 主表**全 329 列清单** + othername/endpoint/pl 三副表列 | 组织行（Entity Type=2）字段映射的唯一依据 |
| `cde.sample.jsonl` | approval + postmarket 各 1 页响应 | approval 无企业字段（暂缓原因）；postmarket companys 结构 |
| `中选结果表-第12批.pdf` | 集采正式中选结果 | pymupdf 行流解析主对象（表头行/页脚/括注剥离） |
| `中选结果表-氨基酸专项.pdf` | 专项排版变体 | staging 的 amino 分支回归样本 |
| `hubei-issue-2026-09-28.shtml` | 8 列 colspan 变体期次页 | 表头驱动解析主变体 |
| `hubei-issue-辅助生殖.shtml` | 9 列年月日子表头变体（2020-05 期） | headerMap 的 ×3 槽位扩展分支样本 |
| `fda-inspections.headers-rows.txt` | FDA 检查 4 CSV 各前 4 行（inspections/citations/published483s/compliance-actions） | §5.6 待发 4 件 raw 的列形态 + 实值锚 |
| `nmpa-quality-batch.docx` | 质量公告 1 份批次明细 docx（§5.6 K 线源文件形态） | docx 表格解析设计输入 |
| `nhsa-nrdl-commercial-insurance-2025.pdf` | 商保创新药目录 2025 整份（267KB，新设目录形态） | NRDL/商保线设计输入 |
| `hubei-mpa-drugprod-13col.xls` | 湖北药品核发 13 列变体 1 份（.xls 二进制） | xls-extract 三件套回归锚 |
| `README.md` | 本索引 | — |

## 缺陷注记（2026-10-14 实查）

- **NIH RePORTER 批 `2026-10-14-reporter` 全空**：FY2015-2025 全部 jsonl **每行字面 `{}`**（836,636 行无一真实记录）——v2 API 参数形状陷阱坐实（错形状静默忽略）。样本无法切，**挂重采**；重采前本包不含 RePORTER 件。

## 维护

- 样本是**设计期快照**：新批落地或字段漂移后重抽。构建脚本 `tmp/probe-samples/build-pack.mjs`（openFDA 合并样本 + CT 脱敏）与 `tmp/probe-samples/build-healthcare-additions.py`（2026-10-14 补件 5 源切片）；PDF/HTML/docx/xls 为直接拷贝或 pymupdf 切页。
- 设计产出（字段映射、rec_type/qtype 归属、幂等键）回写 `docs/domains/healthcare.md` §5，样本只做输入。
- 新增样本先问三件事：**有没有个人数据？能不能并进已有文件？没有它设计是否缺一块？**——三问过不了就不加。
