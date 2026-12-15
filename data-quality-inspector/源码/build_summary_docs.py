# -*- coding: utf-8 -*-
"""生成一页纸摘要 HTML→PDF，以及 README / 启动说明 / 原始数据说明"""
import os, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "04_报告")
os.makedirs(REP, exist_ok=True)

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

summary_html = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>一页纸摘要</title>
<style>
@page{size:A4;margin:14mm}
body{font-family:"Microsoft YaHei",Arial,sans-serif;color:#1F2D3D;font-size:12px;line-height:1.55}
h1{font-size:20px;color:#1B3A5B;margin:0 0 4px;text-align:center}
.sub{text-align:center;color:#5B6B7C;font-size:11px;margin-bottom:14px;border-bottom:2px solid #E8842A;padding-bottom:8px}
h2{font-size:14px;color:#1B3A5B;border-left:4px solid #E8842A;padding-left:8px;margin:14px 0 6px}
table{width:100%;border-collapse:collapse;font-size:11px;margin-top:4px}
th,td{border:1px solid #C9D4E0;padding:5px 7px;vertical-align:top}
th{background:#EAF0F6;color:#1B3A5B}
ul{margin:4px 0 4px 18px;padding:0}li{margin:3px 0}
.kpi{display:flex;gap:10px;flex-wrap:wrap;margin:8px 0}
.kpi div{flex:1;border:1px solid #C9D4E0;border-radius:8px;padding:8px;text-align:center;background:#FAFCFE}
.kpi b{display:block;font-size:22px;color:#2E5C8A}.kpi span{font-size:10px;color:#5B6B7C}
.note{background:#FFF8EC;border-left:3px solid #E8842A;padding:6px 10px;font-size:10px;color:#6B4A22;margin-top:8px}
</style></head><body>
<h1>企业数据资产目录与质量巡检 · 一页纸摘要</h1>
<div class="sub">云栖生活用品有限公司 ｜ 数据治理专员：龙远桂（202364100） ｜ 基准日 2026-12-01 ｜ v2（响应 CR-A-01）</div>
<div class="kpi">
<div><b>94.54</b><span>六维加权总分</span></div>
<div><b>91.50</b><span>products 质量分</span></div>
<div><b>32.04</b><span>customers 质量分</span></div>
<div><b>73.55</b><span>orders 质量分</span></div>
<div><b>100%</b><span>40行样本检出率</span></div>
</div>
<h2>问题</h2>
<p>客户、商品、订单分别来自 CRM、商品中心与交易系统，字段命名、日期格式、渠道取值与必填约束互不统一；企业无数据字典，月度报表依赖手工“对数”，一次对不上要确认两天。业务方沟通记录中至少 4 处说法与源数据不符（渠道仅三种、一单一行、成本不会空、注册日期格式统一），均已用数据反证。</p>
<h2>方法</h2>
<p>三步骤递进：① 按 random_state=20261015 抽 40 行，逐行标注空值、重复、孤儿外键、格式不一致、金额异常、时间倒挂六类问题，形成人工台账与 12 字段假设；② 设计 12 条规则覆盖六维度，建立 0—100 质量分模型并做 ±10 个百分点敏感性检验；③ 响应变更单扩展血缘至 4 表、新增 4 条规则，输出 v1/v2 差异与被推翻结论。</p>
<h2>关键发现</h2>
<ul>
<li>订单表：主键重复 250 行、客户编号空 1,020 行与孤儿 277 行、商品孤儿 515 行、成本金额空 1,327 行、渠道不规范 1,587 行、金额勾稽差异 395 行、时间倒挂 282 行、未来日期 195 行。</li>
<li>客户表：邮箱空 716 行、生日日期非标准 716 行、注册日期非标准 683 行，日期共 5 种格式。</li>
<li>渠道实际 7 种取值（运营部称 3 种）；order_id 仅 18,000 个唯一值对应 25,997 行（IT 称一单一行）。</li>
<li>40 行样本人工与机器命中完全一致，漏报 0、误报 0；总分对权重不敏感（波动区间 93.85—95.23）。</li>
</ul>
<h2>建议（按影响排序）</h2>
<table><tr><th>优先级</th><th>建议动作</th><th>量化影响与口径</th><th>责任方</th></tr>
<tr><td>1</td><td>渠道枚举标准化，按 channel_map 一次性映射历史数据并加录入校验</td><td>涉及 1,587 行（6.10%），分组准确率 93.90%→100%；年节约约 24 人日（2 人日/月×12，估算待确认）</td><td>运营部+IT</td></tr>
<tr><td>2</td><td>补录 cost_amount 空值、逐单核查 395 行勾稽差异，明确财务口径</td><td>空值 5.10%、勾稽异常 1.52%，涉及实付 1,333,971.67 元、差异绝对值 144,083.70 元；约 144 人时（每行5分钟，估算）</td><td>财务部+IT</td></tr>
<tr><td>3</td><td>以 order_id+line_no 去重 250 行，孤儿外键挂起补录主数据</td><td>孤儿 792 行（3.05%）涉及 1,025,123.48 元；重复 250 行涉及 886,540.03 元（占总额 0.996%）</td><td>IT+客服</td></tr></table>
<h2>限制</h2>
<p>结论基于静态脱敏导出文件，无法验证源系统实时数据；pay_amount 含运费/不含税等口径为业务声明，尚未取得书面确认；时间倒挂与未来日期是否为测试单待确认；40 行样本的检出率不外推全表。所有工作量与人日均为口径明确的估算值，标注“待确认”，不构成真实经营结论或投资建议。</p>
<div class="note">数据来源：课程材料包模拟脱敏数据，仅用于课程分析。所有数字可由 02_分析/计算脚本/build_analysis.py 复现。</div>
</body></html>"""

html_path = os.path.join(REP, "_摘要.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(summary_html)
pdf_path = os.path.join(REP, "202364100-龙远桂-一页纸摘要.pdf")
url = "file:///" + html_path.replace("\\", "/")
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                f"--print-to-pdf={pdf_path}", url], check=True,
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
print("摘要 PDF:", os.path.exists(pdf_path), os.path.getsize(pdf_path) if os.path.exists(pdf_path) else 0)
os.remove(html_path)

# ---------- README ----------
readme = """# 企业数据资产目录与质量巡检助手（题目A）

- 学号/姓名：202364100 / 龙远桂
- 班级：23级大数据（数据管理方向）班
- 方向：数据管理（数据标准、数据质量、元数据与血缘）
- 题目类型：工具开发 + 治理报告
- 状态：v2（已响应变更单 CR-A-01）

## 运行环境
- 操作系统：Windows 10/11；浏览器：Edge/Chrome（打开 HTML 应用）
- Python 3.10+（实测 3.13），依赖：pandas、numpy、matplotlib、python-docx
- 安装依赖：`pip install pandas numpy matplotlib python-docx`
- 报告转 PDF 额外依赖：Microsoft Word（或任意 DOCX→PDF 工具）

## 一键运行 / 打开方式
1. 双击 `03_应用/index.html` 打开资产目录与巡检界面（单文件、离线、无需登录与网络）。
2. 重算全部分析：`python 02_分析/计算脚本/build_analysis.py`
3. 重绘图表：`python 02_分析/计算脚本/make_charts.py`
4. 重建应用：`python 02_分析/计算脚本/build_app.py`
5. 重建报告：`python 02_分析/计算脚本/generate_report.py`

> 脚本全部使用相对路径，须在交付包根目录或其子目录下运行。

## 数据文件说明与口径来源
- `01_数据/原始数据/`：三张原始表的只读副本（products 400 / customers 2,500 / orders 25,997 行），来自课程材料包，未做任何修改。
- `01_数据/增量数据/`：refunds.csv（200 行）、customers_v2.csv、channel_map.csv，来自题目A第三步增量数据。
- `01_数据/清洗后数据/`：脚本另存的清洗结果，不覆盖原始文件。
- 字段口径来源：`02_分析/数据字典.csv`（31 原始字段 + 2 个 v2 新增字段），每条附判断依据；无法从数据判断的口径见 `06_过程/手算稿/澄清单.md`，标注“待确认”。

## 复现步骤（从原始数据到最终结果）
1. 运行 `build_analysis.py`：读取原始数据 → 抽 40 行人工台账 → 12 条规则巡检 → 对账 → 质量分与敏感性 → v2 变更差异 → 清洗数据 → `02_分析/中间结果/key_numbers.json`。
2. 运行 `make_charts.py`：由 key_numbers.json 生成 4 张 PNG 到 `07_图表/`。
3. 运行 `build_app.py`：将字典、规则、对账、v2 差异与图表内嵌为单文件 `03_应用/index.html`。
4. 运行 `generate_report.py`：按模板生成 DOCX 报告；用 Word 转 PDF。
5. 运行 `build_docs.py`：生成数据字典与过程文档（12 字段假设、澄清单、决策日志、AI 记录、变更响应）。

## 关键结果
- 质量总分 94.54；表级：products 91.50 / customers 32.04 / orders 73.55。
- 40 行样本检出率 100%，漏报 0、误报 0。
- v2 新增 4 条规则；渠道映射后 R05 命中 1,587→0（口径统一，非质量改善）；4 条历史结论被推翻。

## 已知限制与未完成事项
- 结论基于静态脱敏导出文件，无法验证源系统实时数据。
- pay_amount 含运费/不含税、时间倒挂是否为测试单等口径待业务方书面确认，字段标“待确认”。
- 演示视频为自动生成的讲解视频（非本人出镜），已在 `05_演示/` 中说明。
- 本包数据仅用于课程分析，不构成真实经营结论或投资建议。
"""

with open(os.path.join(ROOT, "README.md"), "w", encoding="utf-8") as f:
    f.write(readme)

start = """# 启动说明

## 1. 应用（推荐）
直接双击 `03_应用/index.html`，用 Edge 或 Chrome 打开。页面为单文件静态应用，图表已内嵌，无需网络、无需登录、无需安装任何软件。顶部标签页包括：概览、资产目录（支持关键词搜索与主题域筛选）、血缘关系、质量规则、巡检与对账、v2 变更。

## 2. 重跑分析脚本
在交付包根目录下打开命令行，依次执行：
```
python 02_分析/计算脚本/build_analysis.py
python 02_分析/计算脚本/make_charts.py
python 02_分析/计算脚本/build_app.py
python 02_分析/计算脚本/build_docs.py
python 02_分析/计算脚本/generate_report.py
```
依赖：`pip install pandas numpy matplotlib python-docx`。报告转 PDF 需本机安装 Microsoft Word。

## 3. 输入与输出
- 输入：`01_数据/原始数据/`（只读，不得修改）、`01_数据/增量数据/`。
- 输出：`02_分析/`（规则、字典、质量分、敏感性、中间结果）、`06_过程/`（台账、对账、决策日志、变更响应）、`07_图表/`、`04_报告/`、`03_应用/index.html`。

## 4. 常见提示
- 若 Excel 打开 CSV 出现乱码，请用“数据→从文本/CSV”导入并选择 UTF-8 编码。
- 抽样固定 `random_state=20261015`，重跑结果一致；如教师复核清单不同，请先核对 pandas 版本与原始文件是否一致。
"""
with open(os.path.join(ROOT, "03_应用", "启动说明.md"), "w", encoding="utf-8") as f:
    f.write(start)

raw = """# 原始数据说明

| 文件 | 行数 | 粒度 | 字段数 | 来源系统 | 说明 |
|---|---|---|---|---|---|
| products.csv | 400 | 一行一个 SKU | 8 | 商品中心 | 品类存在中英文混写 34 行 |
| customers.csv | 2,500 | 一行一个客户 | 9 | CRM | 日期 5 种格式，邮箱空 716 行 |
| orders.csv | 25,997 | 一行一个订单行 | 14 | 交易系统 | 含多行订单；联合主键 order_id+line_no |
| refunds.csv | 200 | 一行一个退款流水 | 6 | 交易系统（v2 新增） | 15 条无法关联订单行 |
| customers_v2.csv | 2,500 | 一行一个客户 | 11 | CRM（v2 新增 2 字段） | is_blacklist、prefer_channel |
| channel_map.csv | 7 | 旧值→新值映射 | 2 | 运营部（v2） | 渠道归一为 4 种 |

## 口径要点
- 金额单位为人民币元，未区分含税/不含税；pay_amount 含运费不含税为业务方声明，源文件无运费/税额字段，属“待确认”。
- 缺失值以空单元格表示，空值不等于 0；cost_amount 空 1,327 行标“待确认”，store_id 空对线上订单属正常。
- 巡检基准日 2026-12-01；晚于基准日的记录单列“未来日期”。
- 折扣率 0.1 表示 10% 折扣（客户支付原价 90%），勾稽公式：pay_amount = unit_price × quantity × (1 − discount_rate)。
- 数据为模拟脱敏数据，不含真实个人信息，仅用于课程分析。
"""
with open(os.path.join(ROOT, "01_数据", "原始数据说明.md"), "w", encoding="utf-8") as f:
    f.write(raw)

print("SUMMARY DOCS DONE")
