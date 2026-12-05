# -*- coding: utf-8 -*-
"""附加交付物：13 帧 HTML + 真实浏览器截图 + 交互说明 + 验收判据表。"""
import os

import engine as E
import matrix as MX
import page as P
from kitlib import shot as S_
from kitlib import tables as T

JOBS = [
    ("main",        "01_funnel_main.png",        1440, 1320),
    ("compare",     "02_compare_prev.png",       1440, 1320),
    ("quarter",     "03_range_quarter.png",      1440, 1320),
    ("custom",      "04_range_custom.png",       1440, 1320),
    ("dim1",        "05_dim_source.png",         1440, 1500),
    ("dim2",        "06_dim_space.png",          1440, 1500),
    ("dim3",        "07_dim_owner.png",          1440, 1500),
    ("drill",       "08_drill_drawer.png",       1440, 1320),
    ("placeholder", "09_placeholder_lead.png",   1440, 800),
    ("empty",       "10_state_empty.png",        1440, 760),
    ("small",       "11_state_small_sample.png", 1440, 760),
    ("error",       "12_state_error.png",        1440, 760),
    ("loading",     "13_state_loading.png",      1440, 700),
]


def write_extras(docs):
    out = []
    idx = os.path.join(docs, "index.html")
    with open(idx, "w", encoding="utf-8", newline="\n") as f:
        f.write(P.build("main"))
    out.append(idx)

    shotdir = os.path.join(docs, "shots")
    tmpdir = os.path.join(docs, "_frames")
    os.makedirs(shotdir, exist_ok=True)
    os.makedirs(tmpdir, exist_ok=True)
    jobs = []
    for frame, png, w, h in JOBS:
        fp = os.path.join(tmpdir, "f_%s.html" % frame)
        with open(fp, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(frame))
        jobs.append((fp, png, w, h))
    if os.environ.get("AGENT_SKIP_SHOTS") == "1":
        print("SHOTS skipped by AGENT_SKIP_SHOTS=1")
    else:
        res = S_.shoot_many(jobs, shotdir)
        print("SHOTS %d/%d 成功" % (sum(1 for _, ok, _ in res if ok), len(res)))

    out.append(T.write_text(os.path.join(docs, "INTERACTION.md"), _interaction()))
    out.append(T.write_text(os.path.join(docs, "VERIFICATION_MATRIX.md"), _matrix()))
    return out


def _interaction():
    L = ["# 交互说明（招商漏斗原型 SL-FUNNEL，全部虚构）", "",
         "> 单文件 HTML，零外链，断网双击即可打开。内容由服务端渲染进 HTML，JS 只负责交互。",
         "> 基准日固定 %s，产物可复现。" % E.BASE_DAY, "",
         "## 一、页面结构", "",
         "| 区块 | 内容 |", "| --- | --- |",
         "| 顶部筛选 | 时间范围（%s）、对比上一周期开关、维度切换（%s） |"
         % (" / ".join(E.TIME_RANGES), " / ".join(d for d, _ in E.DIMS)),
         "| 漏斗主视图 | 6 层：%s；每层显示数量、层间转化率、平均停留天数 |" % " → ".join(E.STAGES),
         "| 流失原因分布 | %s |" % " / ".join(k for k, _ in E.LOSS_REASONS),
         "| 维度分组明细 | 按来源渠道 / 按意向空间类型 / 按业务员，各列出 6 层数量与整体转化率 |",
         "| 下钻抽屉 | 宽 520px，列出该层线索（编号 / 企业 / 负责人 / 进入日期 / 停留天数） |", "",
         "## 二、交互点", "",
         "| 编号 | 触发 | 效果 |", "| --- | --- | --- |",
         "| I1 | 点击漏斗任一层 | 打开该层线索列表抽屉，被点层高亮 |",
         "| I2 | 点击抽屉内「查看详情」 | 跳转线索详情占位页 `f_placeholder.html` |",
         "| I3 | 悬浮层名后的 ? | 显示该层计算口径（如「已带看 = 至少 1 条带看记录且结果已填写」） |",
         "| I4 | 切换时间范围 | 本月 / 本季度 / 自定义（自定义显示 %s 至 %s） |" % E.CUSTOM_RANGE,
         "| I5 | 打开「对比上一周期」 | 每层追加显示上一周期数值与差值（▲/▼/—） |",
         "| I6 | 切换维度 | 漏斗标题与分组明细表随维度变化 |", "",
         "## 三、层口径", ""]
    L += ["- **%s**：%s" % (s, E.RULE_TEXT[s]) for s in E.STAGES]
    L += ["- 层间转化率 = 本层数量 ÷ 上层数量，保留 1 位小数（整数 half-up，不碰 float）",
          "- 首层「线索」无上层，以自身为分母，恒 100.0%", ""]
    return L


def _matrix():
    L = ["# 验收判据表（VERIFICATION_MATRIX）", "",
         "> 断言编号与 `python tools/verify.py` 的输出逐行对应；任何一条失败即非零退出。", "",
         "## 一、AC 判据", "",
         "| AC | 断言 | 判据 | 判定方式 |", "| --- | --- | --- | --- |"]
    for ac, ids, rule, how in MX.RULE:
        L.append("| %s | %s | %s | %s |" % (ac, " / ".join(ids), rule, how))
    L += ["", "## 二、结构类判据（工单【本单范围】逐条，非 AC 但同属交付完整度）", "",
          "| AC | 断言 | 判据 | 判定方式 |", "| --- | --- | --- | --- |"]
    for ac, ids, rule, how in MX.STRUCT_RULE:
        L.append("| %s | %s | %s | %s |" % (ac, " / ".join(ids), rule, how))
    L += ["", "## 三、缺陷注入清单（%d 处）" % len(MX.MUT), "",
          "> 每处都必须让 `python tools/verify.py` 变红。任一未被抓到即判该判据失效，"
          "与交付件缺陷同等严重。", "",
          "| 编号 | 注入内容 | 落点 |", "| --- | --- | --- |"]
    for name, rel, _old, _new in MX.MUT:
        L.append("| %s | %s | `%s` |" % (name.split(" ", 1)[0], name.split(" ", 1)[1], rel))
    L += ["", "## 四、不通过怎么办", "",
          "| 情形 | 处置 |", "| --- | --- |",
          "| 任一断言 FAIL | 判交付件缺陷，按缺陷整改后整轮重跑 |",
          "| 任一变异未被抓到 | 判该判据失效（不是「变异无效」），补强断言或改锚点后重跑 |",
          "| 截图缺失 | 判证据不全，重跑 `python tools/gen.py` 生成 |",
          "| 页面与 CSV 不一致 | 判自洽性缺陷，以 `verify.py` 的实测输出为准 |", "",
          "## 五、可独立验收 vs 须集成后验收", "",
          "| 项 | 类型 |", "| --- | --- |",
          "| 6 层漏斗、转化率、停留天数、数量不增 | 可独立验收（纯静态产物） |",
          "| 对比上一周期两期数值与差值 | 可独立验收 |",
          "| 下钻抽屉与占位页跳转 | 可独立验收（占位页本身由 S3-SALES 系列实现） |",
          "| 三种状态帧 | 可独立验收 |",
          "| 接入真实数据源后的实时数值 | **须集成后验收**（本单只交原型） |", ""]
    return L
