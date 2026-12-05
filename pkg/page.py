# -*- coding: utf-8 -*-
"""页面渲染：内容一律由 Python 服务端渲染进 HTML（不靠 JS 填充）。

硬约束：JS 只做交互（切页签、开关抽屉），漏斗数值、转化率、停留天数、对比差值
必须在不执行 JS 时就能被 grep 到——否则断网双击打开是空白，截图截到的也只是
JS 偶然跑通的结果。
"""
import engine as E
from kitlib import html as H

CSS = """
*{box-sizing:border-box}body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;
background:#f5f6f8;color:#1f2329}
.top{background:#fff;border-bottom:1px solid #e5e6eb;padding:12px 20px;display:flex;
gap:16px;align-items:center;flex-wrap:wrap}
.top h1{margin:0;font-size:17px}.tag{color:#8a8f99;font-size:12px}
.seg{display:inline-flex;border:1px solid #d9dbe0;border-radius:4px;overflow:hidden}
.seg span{padding:6px 14px;font-size:13px;border-right:1px solid #d9dbe0;background:#fff;cursor:pointer}
.seg span:last-child{border-right:0}
.seg span.on{background:#0052d9;color:#fff;font-weight:600}
.sw{display:inline-flex;align-items:center;gap:6px;font-size:13px;color:#646a73}
.sw i{width:34px;height:18px;border-radius:9px;background:#d9dbe0;display:inline-block;position:relative}
.sw i.on{background:#0052d9}
.sw i.on::after{content:"";position:absolute;right:2px;top:2px;width:14px;height:14px;
background:#fff;border-radius:50%}
.sw i::after{content:"";position:absolute;left:2px;top:2px;width:14px;height:14px;
background:#fff;border-radius:50%}
.wrap{padding:16px 20px;max-width:1180px}
.panel{background:#fff;border:1px solid #e5e6eb;border-radius:6px;padding:14px 16px;margin-bottom:14px}
.panel h3{margin:0 0 12px;font-size:15px}
.hint{color:#8a8f99;font-size:12px}
.fstage{position:relative;margin-bottom:6px;border-radius:4px;background:#e8f3ff;
border:1px solid #b8d4ff;cursor:pointer;padding:8px 12px;display:flex;align-items:center;
gap:12px;min-height:44px}
.fstage:hover{background:#d6e8ff}
.fstage .nm{width:96px;font-weight:600;flex:none}
.fstage .cnt{width:76px;text-align:right;font-variant-numeric:tabular-nums;font-size:16px;
font-weight:700;color:#0052d9;flex:none}
.fstage .cv{width:92px;text-align:right;font-variant-numeric:tabular-nums;flex:none}
.fstage .dw{width:120px;text-align:right;color:#646a73;flex:none}
.fstage .bar{flex:1;height:10px;background:#0052d9;border-radius:5px;opacity:.5;min-width:2px}
.fstage .q{width:18px;height:18px;border-radius:50%;background:#fff;border:1px solid #b8d4ff;
color:#0052d9;font-size:12px;line-height:16px;text-align:center;flex:none;cursor:help}
.fstage.sig{background:#e8f8f0;border-color:#a8dfc4}
.fstage.sig .cnt{color:#0e7a4f}.fstage.sig .bar{background:#0e7a4f}
table{border-collapse:collapse;width:100%;font-size:13px}
th,td{border:1px solid #e5e6eb;padding:7px 9px;text-align:left}
th{background:#f7f8fa;font-weight:600;white-space:nowrap}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
tr.sel td{background:#e8f3ff}
.banner{background:#fff1e9;border:1px solid #ed7b2f;color:#b2551f;border-radius:4px;
padding:8px 12px;margin-bottom:12px}
.banner.info{background:#e8f3ff;border-color:#0052d9;color:#184b9e}
.bars{display:flex;flex-direction:column;gap:8px}
.brow{display:flex;align-items:center;gap:10px;font-size:13px}
.brow .bn{width:84px;color:#646a73;flex:none}
.brow .bb{height:16px;background:#7b9ff5;border-radius:3px}
.brow .bv{color:#1f2329;font-variant-numeric:tabular-nums}
.drawer{position:fixed;right:0;top:0;bottom:0;width:520px;background:#fff;
box-shadow:-4px 0 16px rgba(0,0,0,.12);padding:16px 18px;overflow:auto}
.drawer h3{margin:0 0 4px;font-size:16px}
.drawer .close{float:right;color:#8a8f99;cursor:pointer}
.link{color:#0052d9;text-decoration:none;cursor:pointer}
.state{background:#fff;border:1px dashed #d9dbe0;border-radius:6px;padding:46px 20px;
text-align:center}
.state .big{font-size:32px;margin-bottom:10px}
.state .t{font-size:16px;font-weight:600;margin-bottom:6px}
.mini{max-width:520px}
.ph{padding:40px;text-align:center;border:2px dashed #d9dbe0;border-radius:8px;color:#646a73}
"""


def _q(stage):
    return '<span class="q" title="%s">?</span>' % H.esc(E.RULE_TEXT.get(stage, ""))


def _funnel(cnts, sel_stage="", dim=None):
    """漏斗主视图：6 层，每层显示数量 / 转化率 / 平均停留天数 / 口径悬浮。"""
    top = cnts[0] or 1
    L = ['<div class="panel" data-funnel="1" data-stages="%d"%s>'
         % (len(cnts), (' data-dim="%s"' % H.esc(dim)) if dim else ""),
         "<h3>招商漏斗（%s）</h3>" % H.esc(dim or "本月 · 全部渠道")]
    rows = E.funnel_rows(cnts)
    for i, (nm, n, cv, dw) in enumerate(rows):
        sig = " sig" if nm == "已签约" else ""
        sel = ' style="outline:2px solid #0052d9"' if nm == sel_stage else ""
        w = max(2, n * 100 // top)
        L.append(
            '<div class="fstage%s"%s data-stage="%s" data-count="%d" data-conv="%d" '
            'data-dwell="%d" data-idx="%d" onclick="openDrill(\'%s\')">'
            '<span class="nm">%s</span><span class="cnt">%d</span>'
            '<span class="cv">%s</span><span class="dw">平均停留 %s 天</span>'
            '<span class="bar" style="width:%d%%"></span>%s</div>'
            % (sig, sel, H.esc(nm), n, E.conv_dp1(n, cnts[i - 1] if i else n),
               E.DWELL_X10[i], i, H.esc(nm), H.esc(nm), n, H.esc(cv), H.esc(dw), w,
               _q(nm)))
    L.append('<div class="hint">点击任一层打开该层线索列表抽屉；悬浮 ? 查看该层计算口径。'
             '层间转化率 = 本层数量 ÷ 上层数量，保留 1 位小数；首层以自身为分母，恒 100.0%。</div>')
    L.append("</div>")
    return "\n".join(L)


def _compare_block():
    """AC2：开启对比后每层显示两期数值与差值。"""
    L = ['<div class="panel" data-compare="1"><h3>招商漏斗（本月 · 对比上一周期）</h3>']
    top = max(max(v for _, v, _, _ in E.diff_rows()), 1)
    for nm, th, pv, df in E.diff_rows():
        w = max(2, th * 100 // top)
        w2 = max(2, pv * 100 // top)
        arrow = "▲" if df > 0 else ("▼" if df < 0 else "—")
        cls = "up" if df > 0 else ("down" if df < 0 else "flat")
        L.append(
            '<div class="fstage" data-stage="%s" data-this="%d" data-prev="%d" data-diff="%d">'
            '<span class="nm">%s</span>'
            '<span class="cnt">%d</span>'
            '<span class="cv">上期 %d</span>'
            '<span class="dw" data-diffdir="%s">%s %+d</span>'
            '<span class="bar" style="width:%d%%"></span>'
            '<span class="bar" style="width:%d%%;background:#b8c4d9;opacity:.55"></span></div>'
            % (H.esc(nm), th, pv, df, H.esc(nm), th, pv, cls, arrow, df, w, w2))
    L.append('<div class="hint">深色条为本月，浅色条为上一周期；差值 = 本月 − 上一周期。'
             '两期口径相同（同站点、同维度）。</div></div>')
    return "\n".join(L)


def _dims():
    L = ['<div class="panel" data-dims="1"><h3>按维度分组明细</h3>']
    for dim, groups in E.DIMS:
        L.append('<div data-dimtable="%s">' % H.esc(dim))
        L.append('<div class="hint" style="margin:6px 0">%s</div>' % H.esc(dim))
        head = ["分组"] + [s for s in E.STAGES] + ["整体转化率"]
        L.append("<table><thead><tr>")
        L.append("".join('<th%s>%s</th>' % (' class="num"' if i else "", H.esc(h))
                         for i, h in enumerate(head)))
        L.append("</tr></thead><tbody>")
        for gname, cnts in groups:
            cv = E.conv_dp1(cnts[-1], cnts[0])
            L.append("<tr data-group=\"%s\">" % H.esc(gname))
            L.append("<td>%s</td>" % H.esc(gname))
            L.append("".join('<td class="num">%d</td>' % n for n in cnts))
            L.append('<td class="num">%s</td>' % E.fmt_dp1(cv))
            L.append("</tr>")
        L.append("</tbody></table></div>")
    L.append('<div class="hint">业务员只能看自己，主管可看团队；本原型按主管视角展示全团队。</div>')
    L.append("</div>")
    return "\n".join(L)


def _loss():
    tot = E.loss_total() or 1
    L = ['<div class="panel" data-loss="1"><h3>流失原因分布</h3><div class="bars">']
    for nm, n in E.LOSS_REASONS:
        L.append('<div class="brow"><span class="bn">%s</span>'
                 '<span class="bb" style="width:%dpx"></span>'
                 '<span class="bv">%d（%d%%）</span></div>'
                 % (H.esc(nm), max(4, n * 6), n, n * 100 // tot))
    L.append("</div><div class=\"hint\">流失原因由业务员在放弃线索时必填，合计 %d 条。</div></div>"
             % tot)
    return "\n".join(L)


def _topbar(range_on="本月", compare=False, dim=None):
    L = ['<div class="top"><h1>招商漏斗</h1>'
         '<span class="tag">SL-FUNNEL · /sales/funnel</span>']
    L.append('<span class="seg" data-seg="time">')
    for r in E.TIME_RANGES:
        L.append('<span data-time="%s"%s>%s</span>'
                 % (H.esc(r), ' class="on"' if r == range_on else "", H.esc(r)))
    L.append("</span>")
    L.append('<span class="sw" data-compare-switch="%d"><i%s></i>对比上一周期</span>'
             % (1 if compare else 0, ' class="on"' if compare else ""))
    L.append('<span class="seg" data-seg="dim">')
    for d, _ in E.DIMS:
        L.append('<span data-dim="%s"%s>%s</span>'
                 % (H.esc(d), ' class="on"' if d == dim else "", H.esc(d)))
    L.append("</span>")
    if range_on == "自定义":
        L.append('<span class="hint">%s 至 %s</span>' % E.CUSTOM_RANGE)
    L.append("</div>")
    return "\n".join(L)


def _script():
    return """
function openDrill(s){document.querySelectorAll('.fstage').forEach(function(e){
if(e.dataset.stage===s){e.style.outline='2px solid #0052d9'}});
var d=document.getElementById('drill'); if(d){d.hidden=false;
document.getElementById('drillStage').textContent=s;}}
function closeDrill(){var d=document.getElementById('drill');if(d)d.hidden=true;}
document.addEventListener('click',function(e){
var t=e.target.closest('[data-time],[data-dim]');
if(t&&t.parentElement&&t.parentElement.dataset.seg){
t.parentElement.querySelectorAll('span').forEach(function(x){x.classList.remove('on')});
t.classList.add('on');}});
"""


def _body(range_on="本月", compare=False, dim=None, sel_stage="", extra=""):
    L = [_topbar(range_on, compare, dim)]
    L.append('<div class="wrap">')
    if compare:
        L.append(_compare_block())
    else:
        cnts = E.THIS if range_on != "本季度" else E.QUARTER
        L.append(_funnel(cnts, sel_stage, dim))
    L.append(extra)
    L.append(_loss())
    L.append(_dims())
    L.append('<div class="hint" data-baseday="%s">数值基准日 %s（虚构固定值，便于复现）。'
             '「样本不足」阈值为 %d 条。</div>' % (E.BASE_DAY, E.BASE_DAY, E.SMALL_SAMPLE))
    L.append("</div>")
    return "\n".join(L)


def build(name):
    T = "招商漏斗原型（虚构数据）"
    if name == "main":
        return H.page(T, CSS, _body(), "{}", _script())
    if name == "compare":
        return H.page(T, CSS, _body(compare=True), "{}", _script())
    if name == "quarter":
        return H.page(T, CSS, _body(range_on="本季度"), "{}", _script())
    if name == "custom":
        return H.page(T, CSS, _body(range_on="自定义"), "{}", _script())
    for i, (dim, _g) in enumerate(E.DIMS):
        if name == "dim%d" % (i + 1):
            return H.page(T, CSS, _body(dim=dim), "{}", _script())
    if name == "drill":
        return H.page(T, CSS, _body(sel_stage=E.DRILL_STAGE,
                                    extra=_drawer()), "{}", _script())
    if name == "placeholder":
        return H.page(T, CSS, _placeholder(), "{}", _script())
    return H.page(T, CSS, _state(name), "{}", _script())


def _drawer():
    """AC3：点击任一层打开该层线索列表抽屉（名称、负责人、进入该层日期、停留天数）。"""
    rows = E.drill_days()
    L = ['<div class="drawer" id="drill" data-drawer="1" data-stage="%s">' % H.esc(E.DRILL_STAGE),
         '<span class="close" onclick="closeDrill()">✕</span>',
         '<h3>%s 层线索列表</h3>' % H.esc(E.DRILL_STAGE),
         '<div class="hint" id="drillStage">共 %d 条（虚构）；点击行可跳转线索详情占位页。</div>'
         % len(rows)]
    L.append('<table><thead><tr><th>线索编号</th><th>企业名称</th><th>负责人</th>'
             '<th>进入该层日期</th><th class="num">停留天数</th><th>详情</th></tr></thead><tbody>')
    for lid, ent, owner, since, days, calc in rows:
        L.append('<tr data-lead="%s" data-days="%d"><td>%s</td><td>%s</td><td>%s</td>'
                 '<td>%s</td><td class="num">%d</td>'
                 '<td><a class="link" href="f_placeholder.html" data-jump="lead_detail">'
                 '查看详情</a></td></tr>'
                 % (H.esc(lid), days, H.esc(lid), H.esc(ent), H.esc(owner),
                    H.esc(since), days))
    L.append('</tbody></table>')
    L.append('<div class="hint" style="margin-top:10px">停留天数 = 基准日 %s − 进入该层日期'
             '（自然日，未离开该层则计到基准日）。</div>' % E.BASE_DAY)
    L.append('</div>')
    return "\n".join(L)


def _placeholder():
    """AC3 附录屏：线索详情占位页。"""
    L = ['<div class="top"><h1>线索详情（占位页）</h1>'
         '<span class="tag">SL-LEAD-DETAIL · /sales/leads/{id}</span></div>',
         '<div class="wrap"><div class="panel" data-placeholder="lead_detail">',
         '<h3>该页由工单 S3-SALES 系列实现，本原型仅提供跳转落点</h3>',
         '<div class="ph">线索详情页占位<br><span class="hint">'
         '真实页面含线索基础信息、跟进记录、带看记录、报价单与转化操作；'
         '本单（S1-PROTO-017）只负责从漏斗下钻跳到这里。</span></div>',
         '<div class="hint" style="margin-top:12px">对接点：/sales/leads/:id（见 README）。</div>',
         '</div>',
         '<div class="panel"><h3>返回</h3><a class="link" href="f_drill.html" '
         'data-jump="back_funnel">← 返回招商漏斗</a></div></div>']
    return "\n".join(L)


def _state(name):
    """AC4 三种状态各一帧（empty / small / error），另加 loading。"""
    if name == "empty":
        t, d = "所选时间无数据", "所选时间范围内没有产生任何线索。请调整时间范围或确认数据同步状态。"
        ic, attr = "📭", 'data-state="empty"'
    elif name == "small":
        t = "样本不足 %d 条，转化率仅供参考" % E.SMALL_SAMPLE
        d = "当前筛选条件下有效样本少于 %d 条，转化率与停留天数波动较大。" % E.SMALL_SAMPLE
        ic, attr = "⚠️", 'data-state="small"'
    elif name == "error":
        t, d = "加载失败", "漏斗数据加载失败：接口返回 500（虚构）。请稍后重试或联系管理员。"
        ic, attr = "⛔", 'data-state="error"'
    else:
        t, d = "加载中", "正在计算漏斗各层数量与转化率…"
        ic, attr = "⏳", 'data-state="loading"'
    L = [_topbar(), '<div class="wrap"><div class="panel" %s>' % attr]
    L.append('<div class="state"><div class="big">%s</div><div class="t">%s</div>'
             '<div class="hint">%s</div>' % (ic, H.esc(t), H.esc(d)))
    if name == "error":
        L.append('<div style="margin-top:14px"><span class="seg"><span class="on" '
                 'data-retry="1">重试</span></span></div>')
    if name == "small":
        L.append('<div style="margin-top:14px" class="hint">阈值：任何一层样本少于 %d 条即提示。'
                 '</div>' % E.SMALL_SAMPLE)
    L.append('</div>')
    L.append('<div class="hint">本帧为状态画板，用于交付前的状态核对。</div></div>')
    return "\n".join(L)
