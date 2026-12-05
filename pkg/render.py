# -*- coding: utf-8 -*-
"""逐层 Markdown 渲染：每个漏斗层一小节（数量 / 转化率 / 停留天数 / 口径）。"""
import engine as E
from kitlib import tables as T


def md_head():
    L = ["# 招商漏斗原型 · 逐层期望表（全部虚构）", "",
         "> 页面 SL-FUNNEL，路径 `/sales/funnel`。基准日固定 %s，便于复现。" % E.BASE_DAY,
         "> 层间转化率 = 本层 ÷ 上层，保留 1 位小数（整数 half-up）；首层以自身为分母恒 100.0%。", "",
         "## 漏斗口径", ""]
    L += ["- **%s**：%s" % (s, E.RULE_TEXT[s]) for s in E.STAGES]
    L += ["- 平均停留天数 = 该层全部线索从进入该层到离开该层（未离开则到基准日）的自然日均值",
          "- 数量逐层不增（硬约束）：%s" % ("成立" if E.non_increasing(E.THIS) else "**不成立**"),
          "- 样本少于 %d 条时提示「样本不足 10 条，转化率仅供参考」" % E.SMALL_SAMPLE, "",
          "## 本月总览", ""]
    L += T.grid(["层", "数量", "层间转化率", "平均停留天数"],
                [[s, n, c, d] for s, n, c, d in E.funnel_rows(E.THIS)])
    L += ["", "## 与上一周期对比", ""]
    L += T.grid(["层", "本月", "上一周期", "差值"],
                [[s, th, pv, "%+d" % df] for s, th, pv, df in E.diff_rows()])
    L += ["", "## 流失原因分布", ""]
    L += T.grid(["原因", "条数"], [[k, v] for k, v in E.LOSS_REASONS])
    L += [""]
    return L


def md_section(c):
    i = c["idx"]
    nm = E.STAGES[i]
    prev = E.THIS[i - 1] if i else E.THIS[i]
    return ["## %s %s" % (E.case_id(c), nm), "",
            "- 数量：**%d**" % E.THIS[i],
            "- 层间转化率：**%s**（%d ÷ %d，整数 half-up 到 0.1%%）"
            % (E.fmt_dp1(E.conv_dp1(E.THIS[i], prev)), E.THIS[i], prev),
            "- 平均停留天数：**%s**" % E.dwell_str(E.DWELL_X10[i]),
            "- 上一周期：**%d**，差值 **%+d**" % (E.PREV[i], E.THIS[i] - E.PREV[i]),
            "- 口径：%s" % E.RULE_TEXT[nm], ""]
