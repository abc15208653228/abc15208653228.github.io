# -*- coding: utf-8 -*-
"""生成单文件离线应用 03_应用/index.html（资产目录 + 质量巡检 + 血缘 + v2 变更）"""
import os, json, base64, csv, html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
APP  = os.path.join(ROOT, "03_应用")
FIG  = os.path.join(ROOT, "07_图表")
os.makedirs(APP, exist_ok=True)

with open(os.path.join(ROOT, "02_分析", "中间结果", "key_numbers.json"), encoding="utf-8") as f:
    K = json.load(f)

def readcsv(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def b64(name):
    with open(os.path.join(FIG, name), "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode()

def esc(s):
    return html.escape(str(s))

dict_rows = readcsv("02_分析/数据字典.csv")
rules = readcsv("02_分析/质量规则清单.csv")
v2rules = readcsv("06_过程/变更响应/新增规则清单.csv")
diff = readcsv("06_过程/变更响应/v1_v2差异表.csv")
over = readcsv("06_过程/变更响应/被推翻结论清单.csv")
recon = readcsv("06_过程/对账表/对账表.csv")
ledger = readcsv("06_过程/手算稿/人工问题台账_40行.csv")

dim = [d for d in K["质量分"]["维度"] if d["质量维度"] != "总分"]
tab = K["质量分"]["表级"]
total = K["质量分"]["总分"]

# ---------- 目录表 ----------
def dict_table():
    out = []
    for r in dict_rows:
        domain = "客户域" if r["表名"].startswith("customers") else ("商品域" if r["表名"] == "products" else ("交易域" if r["表名"] == "orders" else "退款域"))
        out.append(f"""<tr data-domain="{domain}" data-text="{esc((r['表名']+r['字段名']+r['业务含义']+r['取值范围或约束']).lower())}">
<td><span class="tag {domain}">{domain}</span></td><td class="mono">{esc(r['表名'])}</td>
<td class="mono strong">{esc(r['字段名'])}</td><td>{esc(r['业务含义'])}</td>
<td>{esc(r['数据类型'])}</td><td>{esc(r['是否必填'])}</td>
<td>{esc(r['取值范围或约束'])}</td><td>{esc(r['敏感级别'])}</td>
<td class="small">{esc(r['判断依据'])}</td></tr>""")
    return "\n".join(out)

def rules_table(rows, prefix=""):
    out = []
    for r in rows:
        out.append(f"""<tr><td class="mono strong">{esc(r.get('规则编号',''))}</td><td>{esc(r.get('规则名称',''))}</td>
<td>{esc(r.get('质量维度',''))}</td><td class="small">{esc(r.get('判定条件',''))}</td>
<td class="num">{esc(r.get('命中行数', r.get('命中记录数','')))}</td>
<td>{esc(r.get('严重级别','—'))}</td></tr>""")
    return "\n".join(out)

def recon_table():
    out=[]
    for r in recon:
        out.append(f"""<tr class="{'totalrow' if r['问题类别']=='合计' else ''}"><td>{esc(r['问题类别'])}</td>
<td class="mono small">{esc(r['对应规则'])}</td><td class="num">{esc(r['人工命中行'])}</td>
<td class="num">{esc(r['机器命中行'])}</td><td class="num">{esc(r['命中(双方一致)'])}</td>
<td class="num">{esc(r['漏报'])}</td><td class="num">{esc(r['误报'])}</td>
<td class="num">{esc(r['检出率%'])}%</td></tr>""")
    return "\n".join(out)

def diff_table():
    out=[]
    for r in diff:
        out.append(f"""<tr><td>{esc(r['对比项'])}</td><td class="num">{esc(r['v1'])}</td>
<td class="num">{esc(r['v2'])}</td><td class="small">{esc(r['变化说明'])}</td></tr>""")
    return "\n".join(out)

def over_table():
    out=[]
    for r in over:
        out.append(f"""<tr><td class="mono strong">{esc(r['编号'])}</td><td>{esc(r['v1历史结论'])}</td>
<td>{esc(r['推翻原因'])}</td><td class="small">{esc(r['证据'])}</td></tr>""")
    return "\n".join(out)

def ledger_table():
    out=[]
    cls = ["空值","重复","孤儿外键","格式不一致","金额异常","时间倒挂"]
    for r in ledger:
        flags = "".join(f'<span class="dot {"on" if r[c]=="1" else ""}">{c[:2]}</span>' for c in cls)
        ev = " ".join(filter(None, [r.get(c+"_证据","") for c in cls]))
        out.append(f"""<tr><td class="num">{esc(r['台账序号'])}</td><td class="mono">{esc(r['order_id'])}#{esc(r['line_no'])}</td>
<td>{esc(r['order_date'])}</td><td class="mono">{esc(r['customer_id'])}</td>
<td class="mono">{esc(r['product_id'])}</td><td>{esc(r['channel'])}</td>
<td>{flags}</td><td class="small">{esc(ev)}</td></tr>""")
    return "\n".join(out)

dim_html = "".join(f"""<div class="metric"><div class="mlabel">{esc(d['质量维度'])}</div>
<div class="mvalue">{d['维度得分']:.2f}</div><div class="msub">权重 {d['权重']*100:.0f}% · 命中 {d['命中行数(去重)']:,} 行</div></div>""" for d in dim)
tab_html = "".join(f"""<tr><td class="mono strong">{esc(t['表名'])}</td><td class="num">{t['记录数']:,}</td>
<td class="num">{t['问题行数(去重)']:,}</td><td class="num">{t['问题率%']:.3f}%</td>
<td class="num"><b>{t['质量分']:.2f}</b></td></tr>""" for t in tab)

HTML = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>企业数据资产目录与质量巡检助手 · 龙远桂 202364100</title>
<style>
:root{{--navy:#1B3A5B;--blue:#2E5C8A;--orange:#E8842A;--bg:#F4F6F9;--card:#fff;--line:#D9E1EA;--text:#1F2D3D;--muted:#5B6B7C;--green:#3C7A6B}}
*{{box-sizing:border-box}}body{{margin:0;font-family:"Microsoft YaHei","PingFang SC",Arial,sans-serif;background:var(--bg);color:var(--text);font-size:14px}}
header{{background:linear-gradient(120deg,var(--navy),var(--blue));color:#fff;padding:22px 32px}}
header h1{{margin:0;font-size:23px}}header p{{margin:6px 0 0;opacity:.85;font-size:13px}}
nav{{background:#fff;border-bottom:1px solid var(--line);padding:0 24px;display:flex;gap:4px;flex-wrap:wrap;position:sticky;top:0;z-index:10}}
nav button{{border:0;background:none;padding:14px 16px;cursor:pointer;font-size:14px;color:var(--muted);border-bottom:3px solid transparent}}
nav button.active{{color:var(--navy);font-weight:bold;border-bottom-color:var(--orange)}}
main{{max-width:1480px;margin:0 auto;padding:24px}}
section{{display:none}}section.active{{display:block}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;margin-bottom:18px;box-shadow:0 1px 3px rgba(0,0,0,.04)}}
.card h2{{margin:0 0 14px;font-size:17px;color:var(--navy);border-left:4px solid var(--orange);padding-left:10px}}
.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:14px}}
.metric{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;text-align:center}}
.mlabel{{color:var(--muted);font-size:13px}}.mvalue{{font-size:30px;font-weight:bold;color:var(--navy);margin:4px 0}}
.msub{{color:var(--muted);font-size:11px}}
.bigscore{{font-size:46px;color:var(--orange);font-weight:bold}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{border:1px solid var(--line);padding:8px 10px;text-align:left;vertical-align:top}}
th{{background:#EAF0F6;color:var(--navy);font-weight:bold;white-space:nowrap;position:sticky;top:0}}
tr:nth-child(even) td{{background:#FAFCFE}}.totalrow td{{background:#FFF3E6!important;font-weight:bold}}
.mono{{font-family:Consolas,Monaco,monospace;white-space:nowrap}}.strong{{font-weight:bold}}
.small{{font-size:11px;color:var(--muted);max-width:340px}}.num{{text-align:right;font-variant-numeric:tabular-nums}}
.tag{{display:inline-block;padding:2px 8px;border-radius:10px;font-size:11px;color:#fff;white-space:nowrap}}
.tag.客户域{{background:#3C7A6B}}.tag.商品域{{background:#8C6BA8}}.tag.交易域{{background:#2E5C8A}}.tag.退款域{{background:#C9772E}}
.toolbar{{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:12px;align-items:center}}
.toolbar input,.toolbar select{{padding:9px 12px;border:1px solid var(--line);border-radius:6px;font-size:14px}}
.toolbar input{{flex:1;min-width:260px}}
img{{width:100%;height:auto;border:1px solid var(--line);border-radius:6px}}
.note{{background:#FFF8EC;border-left:4px solid var(--orange);padding:12px 16px;border-radius:4px;color:#6B4A22;font-size:13px;margin:12px 0}}
.dot{{display:inline-block;min-width:30px;text-align:center;padding:2px 4px;margin:1px;border-radius:4px;background:#EDF1F5;color:#9AA7B4;font-size:10px}}
.dot.on{{background:#C0392B;color:#fff;font-weight:bold}}
.blood{{display:flex;align-items:center;justify-content:center;gap:18px;flex-wrap:wrap;padding:20px 0}}
.node{{background:#fff;border:2px solid var(--blue);border-radius:12px;padding:16px 22px;text-align:center;min-width:150px}}
.node h3{{margin:0;color:var(--navy);font-size:15px}}.node p{{margin:6px 0 0;font-size:12px;color:var(--muted)}}
.node.refund{{border-color:var(--orange)}}.arrow{{font-size:26px;color:var(--muted)}}
footer{{text-align:center;color:var(--muted);font-size:12px;padding:24px}}
</style>
</head>
<body>
<header><h1>企业数据资产目录与质量巡检助手</h1>
<p>云栖生活用品有限公司 · 数据治理专员：龙远桂（学号 202364100） · 基准日 2026-12-01 · v2（响应变更单 CR-A-01）</p></header>
<nav>
<button class="active" onclick="tab('over',this)">概览</button>
<button onclick="tab('cat',this)">资产目录</button>
<button onclick="tab('line',this)">血缘关系</button>
<button onclick="tab('rule',this)">质量规则</button>
<button onclick="tab('audit',this)">巡检与对账</button>
<button onclick="tab('chg',this)">v2 变更</button>
</nav>
<main>
<section id="over" class="active">
 <div class="card"><h2>总体质量分</h2>
  <div style="display:flex;gap:30px;align-items:center;flex-wrap:wrap">
   <div><div class="bigscore">{total:.2f}</div><div class="msub">总分（六维加权，0—100）</div></div>
   <div style="flex:1">{dim_html}</div>
  </div>
  <div class="note">口径：维度得分以订单表 25,997 行为受检集合，问题行按维度去重；权重由业务重要性设定（完整性/有效性/参照完整性各 20%，唯一性/一致性各 15%，及时性 10%），已做 ±10 个百分点敏感性检验。</div>
 </div>
 <div class="card"><h2>表级质量分</h2>
  <table><thead><tr><th>表名</th><th>记录数（行）</th><th>问题行数（去重）</th><th>问题率</th><th>质量分</th></tr></thead><tbody>{tab_html}</tbody></table>
 </div>
 <div class="card"><h2>图1 · 按质量维度的得分对比</h2><img src="{b64('图1_按质量维度的得分对比.png')}" alt="图1"></div>
 <div class="card"><h2>图2 · 按表的记录数与问题数对比</h2><img src="{b64('图2_按表的记录数与问题数对比.png')}" alt="图2"></div>
</section>

<section id="cat">
 <div class="card"><h2>数据资产目录（33 字段：31 原始 + 2 个 v2 新增）</h2>
  <div class="toolbar"><input id="q" placeholder="搜索表名、字段名、业务含义、取值范围…" oninput="filter()">
  <select id="dom" onchange="filter()"><option value="">全部主题域</option><option>客户域</option><option>商品域</option><option>交易域</option><option>退款域</option></select></div>
  <div style="overflow:auto;max-height:640px"><table><thead><tr><th>主题域</th><th>表名</th><th>字段名</th><th>业务含义</th><th>类型</th><th>必填</th><th>取值范围或约束</th><th>敏感级别</th><th>判断依据</th></tr></thead>
  <tbody id="dictbody">{dict_table()}</tbody></table></div>
  <div class="note">检索方法：输入关键词即时过滤，或按主题域筛选。字段含义均附样本/统计依据；无法从数据判断的口径已在澄清单标注“待确认”。</div>
 </div>
</section>

<section id="line">
 <div class="card"><h2>v2 血缘关系（新增退款表后共 4 张表）</h2>
  <div class="blood">
   <div class="node"><h3>customers_v2</h3><p>CRM · 2,500 行 · 11 字段</p><p>新增 is_blacklist / prefer_channel</p></div>
   <div class="arrow">←</div>
   <div class="node"><h3>orders</h3><p>交易系统 · 25,997 行 · 14 字段</p><p>事实表；联合主键 order_id+line_no</p></div>
   <div class="arrow">→</div>
   <div class="node"><h3>products</h3><p>商品中心 · 400 行 · 8 字段</p></div>
  </div>
  <div class="blood">
   <div class="node refund"><h3>refunds（v2 新增）</h3><p>交易系统 · 200 行 · 6 字段</p><p>通过 (order_id, line_no) 关联订单行</p></div>
   <div class="arrow">→</div><div class="node"><h3>orders</h3><p>1 订单行 : 0~N 退款单</p><p>15 条退款单无法关联（孤儿），单列挂起核查</p></div>
  </div>
  <div class="note">基数关系：orders.customer_id → customers.customer_id（N:1，孤儿 277 行、空值 1,020 行）；orders.product_id → products.product_id（N:1，孤儿 515 行）；refunds → orders（N:1，孤儿 15 行）。</div>
 </div>
</section>

<section id="rule">
 <div class="card"><h2>v1 质量规则清单（12 条，覆盖六维度）</h2>
  <table><thead><tr><th>编号</th><th>规则名称</th><th>维度</th><th>判定条件</th><th>命中行数</th><th>严重级别</th></tr></thead><tbody>{rules_table(rules)}</tbody></table>
 </div>
 <div class="card"><h2>v2 新增规则（4 条）</h2>
  <table><thead><tr><th>编号</th><th>规则名称</th><th>维度</th><th>判定条件</th><th>命中记录数</th><th>说明</th></tr></thead><tbody>{rules_table(v2rules)}</tbody></table>
 </div>
 <div class="card"><h2>图3 · 40 行样本人工台账与机器巡检对账</h2><img src="{b64('图3_样本人工与机器对账.png')}" alt="图3"></div>
 <div class="card"><h2>图4 · 权重敏感性分析</h2><img src="{b64('图4_权重敏感性分析.png')}" alt="图4"></div>
</section>

<section id="audit">
 <div class="card"><h2>对账表（人工基准 vs 机器巡检）</h2>
  <table><thead><tr><th>问题类别</th><th>对应规则</th><th>人工命中行</th><th>机器命中行</th><th>命中(一致)</th><th>漏报</th><th>误报</th><th>检出率</th></tr></thead><tbody>{recon_table()}</tbody></table>
  <div class="note">对账口径：40 行样本按 random_state=20261015 抽取，与教师复核清单使用同一命令；六类问题逐行标注证据，机器规则与人工台账独立判定后按类别对齐。合计检出率 100%，漏报 0 条、误报 0 条。</div>
 </div>
 <div class="card"><h2>40 行人工问题台账</h2>
  <div style="overflow:auto;max-height:600px"><table><thead><tr><th>序号</th><th>订单行</th><th>下单日期</th><th>客户</th><th>商品</th><th>渠道</th><th>六类标记</th><th>证据</th></tr></thead><tbody>{ledger_table()}</tbody></table></div>
 </div>
</section>

<section id="chg">
 <div class="card"><h2>v1 → v2 差异表</h2>
  <table><thead><tr><th>对比项</th><th>v1</th><th>v2</th><th>变化说明</th></tr></thead><tbody>{diff_table()}</tbody></table>
 </div>
 <div class="card"><h2>被推翻的历史结论（4 条）</h2>
  <table><thead><tr><th>编号</th><th>v1 历史结论</th><th>推翻原因</th><th>证据</th></tr></thead><tbody>{over_table()}</tbody></table>
  <div class="note">关键口径：渠道枚举命中数由 1,587 降为 0 是口径统一（channel_map 映射）的结果，不代表数据质量问题消失；历史结论须改写。</div>
 </div>
</section>
</main>
<footer>本工具为单机离线静态页面，双击 index.html 即可运行，无需登录与网络。数据来源：课程材料包模拟脱敏数据，仅用于课程分析。</footer>
<script>
function tab(id,btn){{
 document.querySelectorAll('section').forEach(s=>s.classList.remove('active'));
 document.querySelectorAll('nav button').forEach(b=>b.classList.remove('active'));
 document.getElementById(id).classList.add('active');btn.classList.add('active');
 window.scrollTo(0,0);
}}
function filter(){{
 const q=document.getElementById('q').value.trim().toLowerCase();
 const d=document.getElementById('dom').value;
 document.querySelectorAll('#dictbody tr').forEach(tr=>{{
   const okq=!q||tr.dataset.text.includes(q);
   const okd=!d||tr.dataset.domain===d;
   tr.style.display=(okq&&okd)?'':'none';
 }});
}}
</script>
</body></html>
"""
with open(os.path.join(APP, "index.html"), "w", encoding="utf-8") as f:
    f.write(HTML)
print("APP DONE, size:", len(HTML))
