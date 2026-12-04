# agentdata 参数普查账（param census）

> 起因（2026-12-04）：用户在文章作业中实测 `ctgov_studies` 两处参数缺陷——默认行
> status/start_date 恒 null；`--fields` 空格与逗号两形态都上游 400，在招状态无法确证。
> 374 个面的参数真值此前只在新面开批时顺带验一次（happy path），没有任何机制保证
> 「文档里的每个参数今天仍然 behaving」。本账是系统答案：分批轮转、每批一小片、
> 缺陷上报面插队。

## 规则

1. **一参数一探针**：对面的每个 CLI 参数，在已知好查询上单独变值一发（其余走缺省），
   外加一发全缺省调（查 null 率与默认投影健康）。探针语义=最小可用问，不为普查加大批量。
2. **配速尊 rate-limits.md**：探针间距按该 provider 的 rps/burst（keyless 礼貌档同尊）；
   一面一轮 ≈ 参数数+1 发。绝不为普查新开并行。
3. **判语五种**（逐参数入账）：
   - `OK` — 参数上 wire 且生效（响应随值变化或上游回显可见）
   - `HONEST-ZERO` — 参数生效、上游答合法零命中（0 命中非错误）
   - `DEAD-PARAM` — 上游收参但静默忽略（E25 META-LIE/DEAD-PARAM 律）——面须摘除或注明
   - `UPSTREAM-ERR` — 参数语法/值域与上游真值不符（400/500 带 upstream 原句）——面须
     本地前置归一或校验，修后复测转 OK
   - `PROJECTION-NULL` — wire 生效但我们的行整形把值丢了（ctgov statusModule 本尊）——修投影
4. **队列与配额**：每 SDK 批强制带 K=6 面的普查切片（该批所属域的 provider 轮转优先）；
   **缺陷上报面插队**（当批或紧邻修复批修掉并全额入账）；高价值面（premium 值轴、hosted
   面、真实使用热面）先于长尾。
5. **账随批走**：每行记 日期/面/逐参数判语/探针目录/结论与修复指针（fixed-in 版本）。
   修复进批 = mapping 卡 + cli help + faces 闸门 + gen-meta-faces 同 MR 更新（镜像纪律）。
6. **静态三层闸不替代普查**：闸门（pytest 反射/`--check`/OSS check_catalog）保证「面与
   文档与目录互相一致」（离线），普查保证「上游今天真这样回答」（在线）——两层互补。

## 账（newest first）

| 日期 | 面 | 逐参数判语 | 探针 | 结论 / fixed-in |
|---|---|---|---|---|
| 2026-12-04 | healthcare `ctgov_studies` | --query.term OK · --query.titles OK · --query.intr OK · --query.cond OK · --filter.advanced OK · --agg-filters OK（数值枚举 phase:3） · **--fields UPSTREAM-ERR→OK**（空格/SDK 列名两形态 400 实证；本地三分隔归一+六同义词翻译后全 200——含 v1 短 ID 与 dotted 路径两形） · --page-size OK · --page-token OK · --sort OK · --count-total OK · **默认投影 PROJECTION-NULL→OK**（statusModule 顶层误读→嵌套读；status/start_date 落位） | tmp/probe-ctgov/ | **0.3.89 三层修**：投影嵌套读；fields 归一+翻译+行原样回；evidence 双形兼容 |

## 待办队列（provider 轮转；缺陷上报面插队）

- （首批已消费 ctgov_studies；下一片随 0.3.89+ 批走——每批 K=6，382 面 ≈ 64 批走完一轮，
  高价值面先行意味着首轮不必走满）
