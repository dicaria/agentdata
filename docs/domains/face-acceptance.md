# SDK 增面验收标准 face-acceptance v1.0

> 立轴 2026-11-03（用户裁定：API 每次扩展都按成文验收标准逐批单独验收）。适用对象=**每批 SDK 增面批**；0 新面的机件批（纯重构/纯闸门）免面级项，只跑全量 pytest。首轮适用=0.3.23 economy 十面验收批（本册同批落地，其清账记录见 api-changelog.md entry 56（2026-11-05 changelog 分卷后的归档处））。
>
> 验收流程：**同批执行**——面级五维与批一起做，不留事后债；任一机器闸门红=批未完，不得带红合入。验收记录=api.md changelog 条目（**只保当前批窗**——2026-11-05 分卷：满批旧条目归档 `docs/domains/api-changelog.md`，新批开条时把上批最旧条目挪到归档顶部）+ MR 描述带五维清单结果，**不另立台账**（防并行批写冲突；rate-limits/api.md/command-naming 是共享热点，写前现场重读）。
>
> 面集真源=各域 `agentdata/<域>/cli.py` 的 `FLAT` 分派表（三闸门同源，勿手抄面单）。

## 五维 × 证据物 × 机器闸门

### 维度 1 — 参数

上游参数原名 verbatim 收编（不发明拼写下垂见 ILO `timeto` 教训——文档拼写≠生效拼写，以镜像钉实测为准）；zh+en 双语策展走 `site/src/content.mjs` 的 `_params`（闸门 `check-params.mjs` 已在 `npm run gen` 链首，缺对/漂移即红）；墙（本地先验）必须带上游证据注释（超限实测原文/官方文档句），不立无证据墙；默认值归我方礼貌档（上游缺省不透传责任）；**镜像钉**——参数改名/烤参/透传三类各至少一钉（transport 层 `_send` 捕获 URL 断言，名达上游非我方名）。

机器面：`check-params.mjs`（策展完整性）+ 各域 `test_flat_*.py` 镜像钉（无独立闸门，靠维度 4 的钉锚闸门兜底）。

### 维度 2 — 上游功能完整（负空间显式）

「不缺失」的保证不是抄全上游参数，是**负空间必须成表**：域设计卡新增「上游参数对账表」（样板=economy 册 §9，七上游每家一表）——已知上游查询参数 → 收编/不收编 + 证据分级（A=官方文档页/B=一手实测/C=推断未探，点名未探不冒充实测）+ 探针日期。**documented-but-dead 参数必须点名**（被上游接受但静默忽略/死形——先例体：ILO `timeuntil` 行数交叉验证法 612 vs 306、TED scopes、NIH advanced_text_search）。二进制墙/要 key 面的排除同样记档（FRED 多序列 ZIP、comtrade 订阅面）。

机器面：无（人工表）；钉锚闸门保证对账表配的钉真实存在。

### 维度 3 — 限流

官方证据**先研后写**（rate-limits.md §2 A/B/C 分级；搜索摘要不作 A/B 证据）→ 账本行 + 头计数同步；provider 声明 `rate={rps,burst}` sane（rps>0、burst≥1 整数）；官方族限额（多 provider 共享 host/家族线）必须评估 group 桶（先例：nlm/fda group）；「无公布」要写成定谳结论而非空白（样板=wb 行 2026-11-03 官方帮助台通读定谳：无 per-window 数字，只有结构性上限——第三方近似数字不入账）。

机器面：`test_rate_compliance.py` 四节——声明 sweep（八域全 provider sane）/ **账本覆盖闸门**（rate-limits.md 全部 provider 行键 ≡ 八域内省 provider id，集合相等；无行不合入、孤儿行即红）/ 族桶窗界钉 / 活声明不变量。

### 维度 4 — 测试

每面 ≥1 **离线钉**（零网络零 token；镜像六则择要：名达上游/默认可覆写/墙带证据/枚举墙/upstream 回显/域门）；每面一发**活体**=设计卡 fenced 命令经 L4 回放（`replay_docs_examples.py`，显式 wheel 路径——漏参=假 FAIL；环境类失败记 WARN 不重跑不翻案）；booklet 行（`sdk/python/tests/<域>.md`）。

机器面：`test_face_nail_coverage.py`（面名词边界锚——一面无锚即红，`ch_zefix_firm` 不因 `ch_zefix_firm_search` 误过）+ `test_face_docs_coverage.py::test_every_face_has_card_command`（卡内必有可跑命令=L4 的抽取前提）+ L4 本身（DOMAINS 清单含全八域）。

### 维度 5 — 文档登记（十处清单）

| # | 登记处 | 内容 | 机器闸门 |
|---|---|---|---|
| 1 | `service/shared/gateway/capabilities.mjs` | 面+provider+rate 快照（站点真源） | gen 链对账 |
| 2 | `docs/api.md` | §9.6 面表 + changelog 条目 | — |
| 3 | 域设计卡 `docs/domains/<域>-thirdparty-api-design.md` | 面节（标题含面名）+ fenced 命令 + 对账表 | card-section / card-command 闸门 |
| 4 | `sdk/python/mapping/<域>.md` 分册（2026-11-05 按域八分册；版本行批窗仍在 `MAPPING.md`） | 面卡（上游原参 verbatim）+ 版本行 | mapping-card 闸门 |
| 5 | `sdk/python/README.md` + `README.en.md` | 命令索引（双语） | readme-command 闸门 + parser 闸门 |
| 6 | `docs/domains/command-naming.md` §9 | 表行 + 头/尾面数计数 | — |
| 7 | `docs/domains/rate-limits.md` | provider 行 + 头计数（版本块记增量） | ledger 覆盖闸门 |
| 8 | `sdk/python/tests/<域>.md` + `tests/README.md` | booklet（L4 命令+钉锚+限流要点+坑）+ 册数 | — |
| 9 | site gen 分区 + `_params` | `npm run gen` 产出 + 策展 | check-params.mjs |
| 10 | **新域时**：四闸门 DOMAINS 清单 | L4 `replay_docs_examples.py` + nail/rate/docs 三测试的域元组 + tests/README 册数 | 域漏登=闸门根本不扫该域（静默盲区，economy 批实证） |

（七处登记升级为十处：+command-naming §9、+tests booklet、+新域 DOMAINS——0.3.23 批恰漏这三处，清单本身不齐的实证。）

> 与 SDK 发版**波次登记八处**（changelog/README 徽章/MAPPING 版本行等，第八处=Quick Start tag，见 sdk-process-rulings）分属两轴、不互相替代：十处=每批**新面**落地的登记处；八处=每次**发版波次**的登记处。同批既是新面批又是发版批时，两清单都在 MR 描述里逐项打勾，数字各记各的，勿混用计数。

## 批级流程（合入前全绿）

1. `pytest`（全量，含四类闸门）；2. `npm run gen`（check-params 绿）；3. `node site/build.mjs` + `node site/check.mjs`（0 警告基线）；4. L4 活体每面一发全记录；5. 十处登记逐项打勾入 api.md changelog 条目；6. 侧枝 MR（描述带五维结果），用户审合。
