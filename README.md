# 招商漏斗原型：阶段转化率、层级下钻与周期对比（全部虚构）

本包为「招商漏斗原型」交付物：单文件 HTML（零外链、断网可开、内容服务端渲染）+ 13 帧真实浏览器截图（漏斗主视图、对比上一周期、本季度与自定义区间、三种维度分组、下钻抽屉、线索详情占位页、空态/样本不足/报错/加载中）+ 交互说明 Markdown + 验收判据表。层间转化率用整数 half-up 到 0.1%（不碰 float）；基准日固定 2026-03-02 以保产物可复现。全部数据为**虚构**。

## 一条命令复跑

```
python tools/gen.py             # 重新生成 docs/ 下全部交付物
python tools/verify.py          # 逐条断言 AC（35 条），任何一条失败即非零退出
python -m pytest tests -q       # 用例逐条比对 CSV 期望值
python tools/mutate.py          # 变异测试：改坏引擎 15 处，每处都必须让 verify 变红
python tools/build_docs.py      # 由实跑结果重生成 README / DATA_PROVENANCE / ACCEPTANCE
python tools/make_zip.py        # 打包 + SHA256SUMS
```

## 环境依赖

- Python 3.11+（仅标准库；无第三方依赖）
- 重新生成截图需要本机有 Chromium/Edge（Windows 自带 Edge 即可）；无浏览器时截图步骤会明确报 UNAVAILABLE，不会用绘图冒充

## 目录

| 路径 | 内容 |
| --- | --- |
| `pkg/engine.py` | 业务规则引擎 + 示例定义 + 情形编号 |
| `pkg/render.py` | 逐例 Markdown 渲染 |
| `docs/index.html` | 漏斗主视图（单文件 HTML，零外链） |
| `docs/shots/` | 13 帧真实浏览器截图 |
| `docs/INTERACTION.md` | 6 个交互点 + 层口径 |
| `docs/VERIFICATION_MATRIX.md` | 验收判据表 + 15 处注入清单 + 不通过处置 |
| `docs/funnel_expected.csv` | 6 层逐层期望值 |
| `docs/funnel_stages.md` | 逐层口径与数值说明 |
| `docs/coverage.csv` | 3 类漏斗层覆盖对照 |
| `pkg/engine.py` | 业务规则与虚构数据（唯一真源） |
| `tools/verify.py` | AC 断言器（非零退出可接 CI） |
| `tools/mutate.py` | 变异测试（15 处） |
| `tools/inject.py` | 缺陷注入器（临时副本，交付树只读） |
| `tests/` | pytest 用例 |
| `tools/verify.py` | AC 断言器（35 条，非零退出可接 CI） |
| `tools/mutate.py` | 变异测试（15 处） |
| `tools/pii_scan.py` | PII 扫描（手机 / 邮箱 / 身份证 / 银行卡） |
| `report/` | 本次双平台实跑日志（打包时快照，不参与校验和） |

## 口径说明

- 漏斗 6 层：线索 → 有效线索 → 已联系 → 已带看 → 报价中 → 已签约
- 层间转化率 = 本层数量 ÷ 上层数量，保留 1 位小数（整数 half-up，不用 float、不用 round()）
- 首层「线索」无上层，以自身为分母，恒 100.0%
- 数量逐层不增（相等允许），作为硬约束由断言 V03 守住
- 平均停留天数 = 该层全部线索从进入该层到离开该层（未离开则到基准日）的自然日均值
- 基准日固定 2026-03-02（虚构固定值，便于复现；接真实站点时只换此常量）
- 样本少于 10 条时提示「样本不足 10 条，转化率仅供参考」
- 对比上一周期：差值 = 本月 − 上一周期，正值标 ▲、负值标 ▼、零标 —
- 维度切换三种：按来源渠道（5 组）/ 按意向空间类型（4 组）/ 按业务员（4 组）

## 复跑的两种模式

- 严格模式：`CLAWHUNT_REQUIRE_BROWSER=1 python tools/verify.py` 缺截图即判 FAIL（交付方自验用）
- 买家模式：`python tools/verify.py` 缺截图记 FAIL（截图是本单 AC2/AC3 的证据）
- 变异测试：`python tools/mutate.py` 自动设 AGENT_SKIP_SHOTS=1 并摘掉 REQUIRE_BROWSER，避免两者互毒化
