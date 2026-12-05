# -*- coding: utf-8 -*-
"""本单 18 条 AC 断言 + 7 条范围断言。断言名带 [ACn] 锚点，便于与工单原文逐条对齐。

所有断言读的都是**生成出来的真实 HTML 文件**（docs/index.html 与 docs/_frames/f_*.html），
不是内存对象——否则改了页面渲染却断言内存值，等于没测。
"""
import os
import re

import engine as E
from kitlib.checks import check

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
FR = os.path.join(DOCS, "_frames")
SHOTS = os.path.join(DOCS, "shots")

# 工单原文写死的期望值，**不读 engine 常量**：否则「引擎改坏 → 页面跟着变 → 两边仍然
# 相等」会自洽通过（本包 M2/M5/M11 实测就漏在这里）。
EXP_STAGES = ["线索", "有效线索", "已联系", "已带看", "报价中", "已签约"]
EXP_COUNT = [248, 186, 132, 68, 31, 12]
EXP_CONV = [1000, 750, 710, 515, 456, 387]      # 单位 0.1%
EXP_DWELL = [18, 24, 52, 41, 76, 0]              # ×10
EXP_PREV = [221, 172, 118, 55, 24, 9]
EXP_DIFF = [27, 14, 14, 13, 7, 3]

STAGE_RE = re.compile(
    r'<div class="fstage[^"]*"[^>]*?data-stage="([^"]+)" data-count="(\d+)" '
    r'data-conv="(\d+)" data-dwell="(\d+)" data-idx="(\d+)"[^>]*>')
CMP_RE = re.compile(
    r'<div class="fstage"[^>]*?data-stage="([^"]+)" data-this="(\d+)" '
    r'data-prev="(\d+)" data-diff="(-?\d+)"')


def frame(name):
    """读帧 HTML。docs/_frames/ 是生成中间件、不进 zip，所以买家全新解压后这里必然没有
    文件——先就地用 page.build 生成一份再读，而不是让 verify 崩在 FileNotFoundError 上。"""
    p = os.path.join(FR, "f_%s.html" % name)
    if not os.path.exists(p):
        import page as P
        os.makedirs(FR, exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(P.build(name))
    return open(p, encoding="utf-8").read()


def stages(h):
    return [(m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5)))
            for m in STAGE_RE.finditer(h)]


def png(name):
    return os.path.exists(os.path.join(SHOTS, name))


def main():
    h = frame("main")
    st = stages(h)

    # ---------- AC1 漏斗 6 层齐全，每层显示数量、转化率、平均停留天数 ----------
    check("[AC1] V01 漏斗 6 层名称与顺序逐字等于工单（实测 %d 层）" % len(st),
          [s[0] for s in st] == EXP_STAGES, "实测 %s" % [s[0] for s in st])
    vals = []
    for nm, n, cv, dw, _i in st:
        vals.append((nm, n > 0, cv > 0, dw >= 0))
    bad = [v[0] for v in vals if not (v[1] and v[2] and v[3])]
    check("[AC1] V02 每层都渲染出数量 / 转化率 / 平均停留天数三值（实测 %d/%d）"
          % (len(st) - len(bad), len(EXP_STAGES)), not bad, "不合规 %s" % (bad or "无"))
    cnts = [s[1] for s in st]
    check("[AC1] V03 数量逐层不增（相等允许）",
          len(cnts) == 6 and all(cnts[i] <= cnts[i - 1] for i in range(1, 6)),
          "实测 %s" % cnts)
    check("[AC1] V03b 数量逐层等于期望表字面量（防数据被改）", cnts == EXP_COUNT,
          "实测 %s / 期望 %s" % (cnts, EXP_COUNT))

    # ---------- AC1 转化率口径 ----------
    convs = [s[2] for s in st]
    check("[AC1] V04 层间转化率逐层等于整数 half-up 反算值（1 位小数）",
          convs == EXP_CONV, "实测 %s / 期望 %s" % (convs, EXP_CONV))
    # 判据有判别力：若改成向下取整，必须至少有一层不同（否则这条断言测不出取整方式）
    floor_vals = [EXP_COUNT[i] * 1000 // (EXP_COUNT[i - 1] if i else EXP_COUNT[i])
                  for i in range(6)]
    check("[AC1] V04b 判据有判别力：floor 取整与 half-up 至少有 1 层不同",
          any(f != e for f, e in zip(floor_vals, EXP_CONV)),
          "floor=%s / half-up=%s" % (floor_vals, EXP_CONV))
    check("[AC1] V05 首层「线索」以自身为分母，恒 100.0%",
          len(convs) == 6 and convs[0] == 1000,
          "实测 %s" % (convs[:1] if convs else "漏斗未渲染"))

    dwells = [s[3] for s in st]
    check("[AC1] V06 每层平均停留天数等于期望表字面量", dwells == EXP_DWELL,
          "实测 %s / 期望 %s" % (dwells, EXP_DWELL))
    EXP_DWELL_S = ["1.8", "2.4", "5.2", "4.1", "7.6", "0.0"]
    missd = [d for d in EXP_DWELL_S if ("平均停留 %s 天" % d) not in h]
    check("[AC1] V06b 每层页面文本逐字写出「平均停留 X.Y 天」（防只渲染整数）",
          not missd, "缺 %s / 页面命中 %d/6" % (missd or "无", 6 - len(missd)))

    # ---------- AC2 对比上一周期 ----------
    hc = frame("compare")
    cm = [(m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)))
          for m in CMP_RE.finditer(hc)]
    check("[AC2] V07 对比帧每层显示两期数值（实测 %d 层）" % len(cm),
          len(cm) == 6, "实测 %s" % [c[0] for c in cm])
    mh3 = re.search(r"<h3>([^<]*)</h3>", hc)
    h3 = mh3.group(1) if mh3 else ""
    check("[AC2] V07b 对比帧标题标明「对比上一周期」（只查 h3，不拿顶部开关充数）",
          "对比上一周期" in h3, "实测 h3=%r" % h3)
    check("[AC2] V08 上一周期数值逐层等于期望（%s）" % EXP_PREV,
          [c[2] for c in cm] == EXP_PREV, "实测 %s" % [c[2] for c in cm])
    check("[AC2] V08b 差值 = 本月 − 上一周期，符号与数值都对",
          [c[3] for c in cm] == EXP_DIFF, "实测 %s / 期望 %s" % ([c[3] for c in cm], EXP_DIFF))
    n_cmp = h.count('data-compare="1"') + h.count('data-prev="')
    check("[AC2] V09 反向对照：未开启对比时主帧不得出现两期数值（防一刀切）",
          n_cmp == 0, "主帧命中 %d 次" % n_cmp)
    check("[AC2] V10 对比上一周期状态已截图为画板（02_compare_prev.png）",
          png("02_compare_prev.png"), "截图目录 %s" % ("存在" if png("02_compare_prev.png") else "缺"))

    # ---------- AC3 下钻抽屉 + 占位页 ----------
    hooks = re.findall(r'data-idx="\d+" onclick="openDrill\(', h)
    check("[AC3] V11 6 层全部带打开抽屉的钩子（实测 %d/6）" % len(hooks), len(hooks) == 6,
          "实测 %d" % len(hooks))
    hd = frame("drill")
    m = re.search(r'<div class="drawer"[^>]*data-drawer="1" data-stage="([^"]+)"', hd)
    check("[AC3] V12 下钻抽屉存在且标注该层（实测 %s）" % (m.group(1) if m else "无"),
          bool(m) and m.group(1) == "已带看", "实测 %r" % (m.group(1) if m else None))
    rows = re.findall(r'<tr data-lead="([^"]+)" data-days="(\d+)">(.*?)</tr>', hd, re.S)
    check("[AC3] V12b 抽屉列出该层线索 5 行（实测 %d 行）" % len(rows), len(rows) == 5,
          "实测 %s" % [r[0] for r in rows])
    cells_ok = []
    for lid, days, body in rows:
        tds = [re.sub(r"<[^>]+>", "", x).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", body, re.S)]
        cells_ok.append(len(tds) >= 5 and all(tds[i] for i in range(5)))
    check("[AC3] V13 每行含企业名 / 负责人 / 进入该层日期 / 停留天数（四列均非空）",
          rows and all(cells_ok), "合规行 %d/%d" % (sum(cells_ok), len(rows)))
    dseg = hd.split('data-drawer="1"')[1] if 'data-drawer="1"' in hd else ""
    dseg = dseg[:dseg.find("</table>")]
    heads = re.findall(r"<th[^>]*>([^<]+)</th>", dseg)
    check("[AC3] V13b 抽屉表头逐字等于 5 列（线索编号/企业名称/负责人/进入该层日期/停留天数）",
          heads == ["线索编号", "企业名称", "负责人", "进入该层日期", "停留天数", "详情"],
          "实测 %s" % heads)
    jumps = re.findall(r'href="(f_placeholder\.html)" data-jump="lead_detail"', hd)
    check("[AC3] V14 每行可跳转线索详情占位页，且占位页文件存在",
          len(jumps) == len(rows) and len(jumps) > 0 and bool(frame("placeholder")),
          "跳转链接 %d 条 / 占位页 %s" % (len(jumps), "存在" if frame("placeholder") else "缺"))
    ph = frame("placeholder")
    check("[AC3] V14b 占位页标注对接点与原页路径",
          'data-placeholder="lead_detail"' in ph and "/sales/leads" in ph,
          "对接点命中 %s" % ("/sales/leads" in ph))
    check("[AC3] V15 下钻与占位页均已截图为画板",
          png("08_drill_drawer.png") and png("09_placeholder_lead.png"),
          "drill=%s placeholder=%s" % (png("08_drill_drawer.png"), png("09_placeholder_lead.png")))

    # ---------- AC4 三种状态帧 ----------
    want = {"empty": "所选时间无数据", "small": "样本不足", "error": "加载失败"}
    miss = [k for k in want if not frame(k)]
    check("[AC4] V16 无数据空态 / 样本不足 / 报错 三帧文件均存在", not miss,
          "缺帧 %s" % (miss or "无"))
    got, texts = {}, {}
    for k, txt in want.items():
        hh = frame(k)
        m2 = re.search(r'data-state="([^"]+)"', hh)
        got[k] = m2.group(1) if m2 else None
        texts[k] = txt in hh
    bad2 = [k for k in want if got[k] != k or not texts[k]]
    check("[AC4] V17 三帧各含专属 data-state 与专属文案（实测 %d/3）" % (3 - len(bad2)),
          not bad2, "实测 %s" % got)
    check("[AC4] V18 反向对照：三帧正文互不相同（防用同一帧充三种状态）",
          len({frame(k) for k in want}) == 3, "三帧去重后 %d 份" % len({frame(k) for k in want}))
    check("[AC4] V18b 样本不足帧的阈值文案逐字为「样本不足 10 条」（字面量，不读引擎常量）",
          "样本不足 10 条" in frame("small"),
          "实测含「样本不足 10 条」= %s" % ("样本不足 10 条" in frame("small")))

    # ---------- 范围类（工单【本单范围】逐条，非 AC 但同属交付完整度） ----------
    dims = re.findall(r'data-dimtable="([^"]+)"', h)
    check("[范围] V19 维度切换三种齐（按来源渠道 / 按意向空间类型 / 按业务员）",
          dims == ["按来源渠道", "按意向空间类型", "按业务员"], "实测 %s" % dims)
    grp = len(re.findall(r'<tr data-group="([^"]+)">', h))
    check("[范围] V19b 三张分组表的分组合计 13 组", grp == 13, "实测 %d 组" % grp)
    reasons = re.findall(r'<span class="bn">([^<]+)</span>', h)
    check("[范围] V20 流失原因分布 5 项齐（无需求/预算不符/已选竞品/联系不上/其他）",
          reasons == ["无需求", "预算不符", "已选竞品", "联系不上", "其他"], "实测 %s" % reasons)
    check("[范围] V21 页面数量逐层等于期望表字面量（data-count 三查）",
          [s[1] for s in st] == EXP_COUNT, "实测 %s" % [s[1] for s in st])
    tips = re.findall(r'<span class="q" title="([^"]+)">\?</span>', h)
    check("[范围] V22 悬浮显示指标口径，6 层文案互不相同",
          len(tips) == 6 and len(set(tips)) == 6, "实测 %d 条 / 去重 %d 条" % (len(tips), len(set(tips))))
    ext = len(re.findall(r'(?:src|href)="https?://', h))
    check("[范围] V23 零外链（单文件离线可用）", ext == 0, "外链命中 %d" % ext)
    bare = re.sub(r"<script.*?</script>", "", h, flags=re.S)
    hit = [str(n) for n in EXP_COUNT if ('>%d<' % n) in bare]
    check("[范围] V24 内容服务端渲染（去掉 script 后仍能 grep 到 6 层数量）",
          len(hit) == 6, "命中 %d/6：%s" % (len(hit), hit))
    check("[范围] V25 基准日固定为 2026-03-02 且页面标注", "2026-03-02" in h,
          "页面出现 %d 次" % h.count("2026-03-02"))
    # ---------- 换行一致性（git 树 LF vs zip CRLF 会让买家 clone 后校验和 FAILED） ----------
    cr = []
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in ("__pycache__", ".pytest_cache", "report",
                                              "_frames", "shots", ".git")]
        for fn in sorted(fns):
            if fn.endswith((".pyc", ".png", ".zip")):
                continue
            fp = os.path.join(dp, fn)
            b = open(fp, "rb").read()
            if b"\r" in b:
                cr.append(os.path.relpath(fp, ROOT).replace(os.sep, "/"))
    check("[范围] V26 被校验和覆盖的文本文件一律纯 LF（无 CR，防 clone 后校验和 FAILED）",
          not cr, "含 CR 的文件 %s" % (cr or "无"))
    return 0
