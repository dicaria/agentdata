# security — 安全漏洞情报域

> domain: security
> 立轴：2026-10-26（长程探索批，registry.json v2）
> 定位：软件资产 × 在野利用 = 企业风险面。企业公开技术栈（招聘 JD/官网/采购记录）里出现的
> 开源包与产品，查其在野利用状态（KEV）是 CVSS 分数之外的优先级真锚。竞品参照：1stAuthor
> Vulnerabilities 域 390k 条（源=CVE+CISA KEV+EPSS）。红线：本域不做联系人/个人数据。

## §1 源地图

| 源 | 面 | keyless | 状态 |
|---|---|---|---|
| OSV.dev | POST /v1/query 包×版本漏洞查询 | ✅ | **SDK 0.2.2 上线**（security osv_vulns）；单漏洞明细 GET /v1/vulns/{id} 未封 |
| CISA KEV | 静态 feed JSON（~1.8MB 全册） | ✅ | **SDK 0.2.2 上线**（security cisa_kev_catalog）；raw 批线可作周快照 |
| ENISA EUVD | /api/enisaid 点查 + /api/exploitedvulnerabilities 滚动窗（真 API 宿主 euvdservices.enisa.europa.eu 藏在 SPA 壳后） | ✅ | **SDK 0.3.25 上线**（security euvd_vulnerability / euvd_exploited，册 91）；399,311 行 euvd↔cve 映射 dump 留 raw 侧 |
| CVE (NVD/AWG) | REST 2.0 / AWG 官方 JSON | ✅ | 配方在册（调研册 security-vulns.md）；NVD 同义替代已记录，未封 |
| EPSS | FIRST API 概率分 | ✅ | 配方在册；未封 |

## §2 SDK 面（真源：security-thirdparty-api-design.md）

- `security cisa_kev_catalog` — cve 点查 / ransomware 过滤（本地后筛）；全册 ~1,756 条
- `security euvd_exploited` — EU KEV 滚动窗（ENISA 在野利用追踪）；`--limit` 本地切片；映像 dump 不走此面
- `security euvd_vulnerability` — CVE/EUVD 码点查全档（CVSS 向量+版本 / EPSS / exploitedSince / 厂商×产品×版本区间 / 成员国 CSAF 通告）；Java 日期本地 ISO 化；未知码 404 → not-found
- `security osv_vulns` — package/ecosystem 必填，version 可省；ecosystem 闭集本地校验（上游静默回空=假阴）

## §3 raw 批线（未启动）

- KEV 周快照（feed 1.8MB 单发全量，catalogVersion 账本去重）；OSV 全量走 bulk 下载面（zip 分生态）。

## §4 与其他域的边

- `company`：供应商产品名 → KEV vendorProject/product 筛查（名称口径非键）；未来 join 企业技术栈画像。
- `legal`：无直接边（漏洞≠执法）。

## 变更日志

- 2026-11-03：**0.3.25 EUVD 双面上线**——euvd_vulnerability / euvd_exploited（2→4 面；+1 provider euvd，
  真宿主 euvdservices.enisa.europa.eu 自 SPA main.61fcf30f.js 挖出，公开域 /api/v1/* 只回壳 HTML）；
  验收语料 tmp/probe-euvd-0325/；**并正 册 91「registry 未立项不开面」的误判**——security 早已立轴
  （2026-10-26，registry.json 真源，0.2.2 生而平铺），EUVD 属既有域扩容而非立域批。
