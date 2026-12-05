# -*- coding: utf-8 -*-
"""招商漏斗原型引擎（全部虚构数据，仅用于本单交付）。

口径（虚构，页面与文档须逐字一致）：
  · 页面 SL-FUNNEL，路径 /sales/funnel
  · 漏斗 6 层：线索 → 有效线索 → 已联系 → 已带看 → 报价中 → 已签约
  · 层间转化率 = 本层数量 ÷ 上层数量，保留 1 位小数（整数运算 half-up，不碰 float）
  · 首层「线索」无上层，以自身为分母，恒 100.0%
  · 平均停留天数 = 该层全部线索从进入该层到离开该层（未离开则到基准日）的自然日数均值
  · 基准日固定取 2026-03-02（虚构固定值，便于复现；接真实站点时只换此常量）
  · 样本少于 10 条时页面提示「样本不足 10 条，转化率仅供参考」
"""
import datetime

BASE_DAY = "2026-03-02"          # 固定基准日：产物可复现，断言可写死
SMALL_SAMPLE = 10                # 样本不足阈值（虚构）

STAGES = ["线索", "有效线索", "已联系", "已带看", "报价中", "已签约"]

# 本月各层数量（逐层不增，AC1 硬要求）
THIS = [248, 186, 132, 68, 31, 12]
# 上一周期同口径（对比用，AC2）
PREV = [221, 172, 118, 55, 24, 9]
# 平均停留天数 ×10（整数，避免浮点）
DWELL_X10 = [18, 24, 52, 41, 76, 0]

# 三种维度各自的分组明细（每组 6 层，逐层不增）
DIMS = [
    ("按来源渠道", [
        ("官网", [96, 74, 52, 27, 12, 5]),
        ("小程序", [68, 49, 34, 17, 8, 3]),
        ("转介绍", [41, 33, 25, 13, 6, 2]),
        ("展会", [26, 19, 13, 7, 3, 1]),
        ("电话外呼", [17, 11, 8, 4, 2, 1]),
    ]),
    ("按意向空间类型", [
        ("开放工位", [88, 66, 47, 24, 11, 4]),
        ("独立办公室", [76, 58, 41, 21, 10, 4]),
        ("整层", [47, 35, 25, 13, 6, 2]),
        ("会议室", [37, 27, 19, 10, 4, 2]),
    ]),
    ("按业务员", [
        ("示例员工甲", [82, 63, 46, 25, 12, 5]),
        ("示例员工乙", [71, 52, 36, 18, 8, 3]),
        ("示例员工丙", [53, 40, 28, 14, 6, 2]),
        ("示例员工丁", [42, 31, 22, 11, 5, 2]),
    ]),
]

# 流失原因分布（条形图）
LOSS_REASONS = [("无需求", 42), ("预算不符", 31), ("已选竞品", 24),
                ("联系不上", 18), ("其他", 9)]

# 三种时间范围（本月为主数据；本季度与自定义各自给一组）
TIME_RANGES = ["本月", "本季度", "自定义"]
QUARTER = [691, 512, 361, 187, 86, 33]
CUSTOM_RANGE = ("2026-01-01", "2026-02-28")

# 下钻抽屉：已带看层的线索列表（名称、负责人、进入该层日期、停留天数）
DRILL_STAGE = "已带看"
DRILL_ROWS = [
    ("L-2026-0412", "蓝湾示例文创有限公司", "示例员工甲", "2026-02-11", 19),
    ("L-2026-0437", "青禾示例智造有限公司", "示例员工乙", "2026-02-14", 16),
    ("L-2026-0451", "叁木示例商贸有限公司", "示例员工甲", "2026-02-17", 13),
    ("L-2026-0468", "云栖示例科技有限公司", "示例员工丙", "2026-02-20", 10),
    ("L-2026-0479", "合川示例咨询有限公司", "示例员工丁", "2026-02-24", 6),
]

# 页面顶部的口径说明（悬浮每层也用它）
RULE_TEXT = {
    "线索": "线索 = 本月新建且未判重的线索数",
    "有效线索": "有效线索 = 通过意向、预算、区域三项校验的线索",
    "已联系": "已联系 = 至少 1 条有效跟进记录（跟进记录已填结果）",
    "已带看": "已带看 = 至少 1 条带看记录且结果已填写",
    "报价中": "报价中 = 已提交报价单且报价单未过期",
    "已签约": "已签约 = 合同已签署并完成首期回款",
}


def conv_dp1(cur, prev):
    """层间转化率，单位 0.1%，整数 half-up（不碰 float）。首层以自身为分母 → 1000。"""
    if prev <= 0:
        return 1000 if cur > 0 else 0
    return (int(cur) * 1000 + int(prev) // 2) // int(prev)


def fmt_dp1(v):
    """0.1% 单位的整数 → '75.0%'。整数拼接，不经过 float。"""
    return "%d.%d%%" % (v // 10, v % 10)


def dwell_str(x10):
    return "%d.%d" % (x10 // 10, x10 % 10)


def funnel_rows(cnts):
    """把一组 6 层数量算成 [(层名, 数量, 转化率串, 停留串)]。"""
    out = []
    for i, n in enumerate(cnts):
        prev = cnts[i - 1] if i > 0 else n
        out.append((STAGES[i], n, fmt_dp1(conv_dp1(n, prev)), dwell_str(DWELL_X10[i])))
    return out


def stage_conv_of(cnts):
    """只返回转化率的整数（0.1%），供断言与变异比对。"""
    return [conv_dp1(cnts[i], cnts[i - 1] if i else cnts[i]) for i in range(len(cnts))]


def non_increasing(cnts):
    """数量逐层不增（相等允许）。"""
    return all(cnts[i] <= cnts[i - 1] for i in range(1, len(cnts)))


def diff_rows():
    """AC2：两期数值与差值。差值 = 本期 − 上期（正为增长）。"""
    return [(STAGES[i], THIS[i], PREV[i], THIS[i] - PREV[i]) for i in range(len(STAGES))]


def drill_days():
    """按固定基准日由进入日期与停留天数反算一致性（同一天数口径，不读系统时钟）。"""
    base = datetime.date(*map(int, BASE_DAY.split("-")))
    out = []
    for lid, ent, owner, since, days in DRILL_ROWS:
        d = datetime.date(*map(int, since.split("-")))
        out.append((lid, ent, owner, since, days, (base - d).days))
    return out


def small_sample(cnts):
    return min(cnts) < SMALL_SAMPLE


def loss_total():
    return sum(n for _, n in LOSS_REASONS)


# ---- 逐层期望表（tools/gen.py 的样例定义；COLUMNS 顺序即 CSV 列序） ----
COLUMNS = ["case_id", "stage", "count", "conv_pct", "dwell_days", "prev_count", "diff", "rule"]


def stage_row(i):
    cnts = THIS
    prev = cnts[i - 1] if i else cnts[i]
    return dict(case_id="ST%d" % (i + 1), stage=STAGES[i], count=cnts[i],
                conv_pct=fmt_dp1(conv_dp1(cnts[i], prev)),
                dwell_days=dwell_str(DWELL_X10[i]),
                prev_count=PREV[i], diff=cnts[i] - PREV[i], rule=RULE_TEXT[STAGES[i]])


CASES = [dict(idx=i) for i in range(len(STAGES))]
CATS = [("K1", "首层（线索：无上层，以自身为分母恒 100.0%）"),
        ("K2", "中间层（有效线索 → 报价中，共 4 层）"),
        ("K3", "末层（已签约，停留天数不计）")]


def case_id(c):
    return "ST%d" % (c["idx"] + 1)


def cats_of(c):
    i = c["idx"]
    return ["K1"] if i == 0 else (["K3"] if i == len(STAGES) - 1 else ["K2"])


def row_of(c):
    return stage_row(c["idx"])
