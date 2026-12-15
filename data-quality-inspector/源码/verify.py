# -*- coding: utf-8 -*-
"""独立交叉验证：只用标准库 csv/datetime 重算关键数字，与 build_analysis.py 结果核对"""
import os, csv, json, re
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "01_数据", "原始数据")

def rows(f):
    with open(os.path.join(DATA, f), encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))

def num(s):
    try: return float(s)
    except: return None

p, c, o = rows("products.csv"), rows("customers.csv"), rows("orders.csv")
cids = {r["customer_id"] for r in c}
pids = {r["product_id"] for r in p}
CANON = {"线上","线下","小程序","电商"}
CANON_CAT = {"个护清洁","数码配件","家居纺织","厨房用品","食品饮料","家用电器","运动户外","文具办公"}

def d(s):
    s = s.strip()
    for f in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d", "%d/%m/%Y"):
        try: return datetime.strptime(s, f)
        except: pass
    m = re.fullmatch(r"(\d{4})年(\d{2})月(\d{2})日", s)
    if m: return datetime(int(m[1]), int(m[2]), int(m[3]))
    return None

keys = [r["order_id"] + "#" + r["line_no"] for r in o]
seen, dup = set(), 0
for k in keys:
    if k in seen: dup += 1
    else: seen.add(k)

orphan_c = sum(1 for r in o if r["customer_id"] != "" and r["customer_id"] not in cids)
orphan_p = sum(1 for r in o if r["product_id"] not in pids)
ch_bad = sum(1 for r in o if r["channel"] not in CANON)
cat_bad = sum(1 for r in p if r["category"] not in CANON_CAT)
empty_cid = sum(1 for r in o if r["customer_id"] == "")
empty_cost = sum(1 for r in o if r["cost_amount"] == "")
amt_bad = 0
for r in o:
    q, up, dr, pa = num(r["quantity"]), num(r["unit_price"]), num(r["discount_rate"]), num(r["pay_amount"])
    if None in (q, up, dr, pa): continue
    if abs(pa - up*q*(1-dr)) > 0.01: amt_bad += 1
time_bad = 0; future = 0
for r in o:
    od = d(r["order_date"]); ct = d(r["created_at"][:10])
    if od and ct and od > ct: time_bad += 1
    if od and od > datetime(2026,12,1): future += 1

computed = {
    "orders行数": len(o), "customers行数": len(c), "products行数": len(p),
    "重复行": dup, "孤儿客户": orphan_c, "孤儿商品": orphan_p,
    "渠道不规范": ch_bad, "品类非标准": cat_bad,
    "客户编号空": empty_cid, "成本金额空": empty_cost,
    "金额勾稽异常": amt_bad, "时间倒挂": time_bad, "未来日期": future,
}
with open(os.path.join(ROOT, "02_分析", "中间结果", "key_numbers.json"), encoding="utf-8") as f:
    K = json.load(f)
claimed = {
    "orders行数": K["样本量"]["orders"], "customers行数": K["样本量"]["customers"],
    "products行数": K["样本量"]["products"],
    "重复行": K["orders"]["重复行"], "孤儿客户": K["orders"]["孤儿客户"],
    "孤儿商品": K["orders"]["孤儿商品"], "渠道不规范": K["orders"]["渠道不规范"],
    "品类非标准": K["products"]["非标准品类行"],
    "客户编号空": K["orders"]["customer_id空"], "成本金额空": K["orders"]["cost_amount空"],
    "金额勾稽异常": K["orders"]["金额勾稽异常"], "时间倒挂": K["orders"]["时间倒挂"],
    "未来日期": K["orders"]["未来日期"],
}
print(f"{'指标':<16}{'标准库重算':>12}{'分析脚本':>12}{'一致':>8}")
all_ok = True
for k in computed:
    ok = computed[k] == claimed[k]
    all_ok &= ok
    print(f"{k:<16}{computed[k]:>12,}{claimed[k]:>12,}{('OK' if ok else 'DIFF'):>8}")
print("\n交叉验证结论:", "全部一致" if all_ok else "存在差异，请核查")
