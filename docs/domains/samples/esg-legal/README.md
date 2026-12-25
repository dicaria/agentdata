# ESG / 法律线 raw 样本包（git 版）

为 **staging 层 / 应用层存储设计** 提供的眼见为实物料，随仓库走（不依赖 E 盘数据根）。
全部为 2026-10-12/13 批官方公开数据的切片，**14 个文件 / 约 428KB**，文件数刻意压住不膨胀。

## 领域归属（设计前先读）

- **ESG 半边**（echo/tri/ghgrp/osha/euets）→ `esg` 域（[../esg.md](../esg.md)，E+S 子线；
  EPA 执法按事实粒度归 esg 不归 legal）
- **法律半边**（csl/eufsd/sec/gazette）→ `legal` 域（[../legal.md](../legal.md)，制裁/执法/公示
  三子线；SEC 执法文档载荷由 company 域发射、本域发事实行）
- 领域并列结构与事实模型：`docs/domains/README.md`（2026-10-13 并列裁定 + Codex 对辩收敛）
- 源与通道细节：`docs/research/海外数据首批收割计划.md` §6；样本只做设计输入，
  设计产出（rec_type 归属、幂等键、字段映射）回写领域文档

## 数据性质与红线

- 主体是**设施/机构级**公开合规与执法数据（政府发布），组织级原样保留
- 制裁名单（CSL / EU FSD）含**个人条目**——官方公开执法名单本身，出生日期/证件号是
  名单要素而非联系方式（PRD 红线是**不采个人联系方式**，制裁名单不触线）；样本仅取
  设计所需最少行数
- SEC 执法页与宪报公告含受处罚个人/董事姓名——官方公示原文，同理保留
- 需要看**带值全量行**时去 raw（E 盘数据根），不在 git 里找

## 文件清单

| 文件 | 内容 | 设计用途 |
|---|---|---|
| `echo.headers.txt` | ECHO 8 张关键 CSV 表头：exporter 设施主档、FRS 设施+程序挂接、执法案件+罚金、ICIS-AIR 设施、RCRA 设施、合并排放 | 设施主档与程序面的字段总清单；设施锚（Registry ID）选型 |
| `echo.exporter-rows.csv` | ECHO_EXPORTER 表头+3 行 | 设施→**母公司字段**（PARENT_*）实值；合规计分列面 |
| `echo.case-rows.csv` | CASE_ENFORCEMENTS 表头+3 行 | 执法案件事实行：极性/罚金额/结案状态列 |
| `tri.sample.xml` | TRI 设施主档首条完整记录 | 设施级 XML 结构；PARENT_CO_DB_NUM/NAME 母公司字段；FRS_ID 挂接位 |
| `tri.chem-sample.xml` | TRI 化学字典首条 | 化学品维度（CAS 号/PBT/致癌标志） |
| `ghgrp.headers.txt` | GHGRP 2023 两 xlsx（单年/跨年）各 sheet 前 5 行 | 真表头在 R4：Facility Id↔FRS Id、分行业（subparts/sectors）排放列面 |
| `osha-ita.headers.txt` | ITA 2016 旧版 + 300A v2（2023-24）新版表头 | 两代列布局漂移对照（S 支柱工时/伤病计数） |
| `osha-ita.rows.csv` | ITA 2016 表头+3 行 | 设施级申报行实值（establishment 粒度） |
| `euets-firms.headers.txt` | JRC EU ETS-FIRMS V2 各 sheet 前 5 行 | **欧洲设施→企业桥**：EUTL 账户/LEI/VAT/母公司组字段 |
| `csl.rows.csv` | CSL 表头 + 实体 2 / 个人 3 / 船舶 1 行 | 三种主体形态列面；alt_names/ids 等**数组字段**的序列化结构 |
| `eufsd.rows.csv` | EU FSD 表头+5 行 | 分号宽表；person 条目标识结构；与 CSL 成对（欧/美双源） |
| `sec.lr-sample.html` | LR 详情页（lr-26672，当前版式） | 正文抽取对象：charges/respondents/处罚细节 |
| `sec.ap-sample.html` | AP 详情页（ap-34-100615-s，文件号 slug 版式） | AP 族版式对照（两族 slug 见 us/sec-enforcement README） |
| `gazette.sample.json` | 宪报索引第 1 页完整 JSON（100 条，最新在前） | entry 结构：category/公司名/content 正文（含公司注册号）/geo |

## 维护

- 样本是**设计期快照**：新批落地或字段漂移后重抽。构建脚本
  `tmp/probe-samples/build-esg-legal-pack.sh`（bash + unzip + openpyxl；从 zip 内直读切片，
  不落中间文件）。README 手维护，脚本不覆盖本文件。
- 新增样本先问三件事（沿 healthcare 例）：**有没有超红线的个人数据？能不能并进已有文件？
  没有它设计是否缺一块？**——三问过不了就不加。
