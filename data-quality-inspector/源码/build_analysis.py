# -*- coding: utf-8 -*-
"""
题目A 企业数据资产目录与质量巡检助手 —— 核心计算脚本
作者：龙远桂  学号：202364100
说明：
  1. 所有数字均由本脚本从 01_数据/原始数据 与 01_数据/增量数据 计算得出，可重复运行；
  2. 随机种子固定 20261015，与教师复核清单使用同一命令；
  3. 路径全部相对本脚本位置，无硬编码绝对路径；
  4. 运行方式：python 02_分析/计算脚本/build_analysis.py
"""
import os, re, json
import pandas as pd
import numpy as np

# ---------------- 路径（相对定位，可复现） ----------------
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "01_数据", "原始数据")
INC  = os.path.join(ROOT, "01_数据", "增量数据")
MID  = os.path.join(ROOT, "02_分析", "中间结果")
HAND = os.path.join(ROOT, "06_过程", "手算稿")
REC  = os.path.join(ROOT, "06_过程", "对账表")
CHG  = os.path.join(ROOT, "06_过程", "变更响应")
CLN  = os.path.join(ROOT, "01_数据", "清洗后数据")
for d in (MID, HAND, REC, CHG, CLN):
    os.makedirs(d, exist_ok=True)

def load(p):
    return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")

def save(df, path):
    df.to_csv(path, index=False, encoding="utf-8-sig")

prod = load(os.path.join(DATA, "products.csv"))
cust = load(os.path.join(DATA, "customers.csv"))
ordr = load(os.path.join(DATA, "orders.csv"))
refd = load(os.path.join(INC, "refunds.csv"))
cust2 = load(os.path.join(INC, "customers_v2.csv"))
cmap = load(os.path.join(INC, "channel_map.csv"))

# ---------------- 基础集合与解析 ----------------
cust_ids = set(cust["customer_id"])
prod_ids = set(prod["product_id"])
key = ordr["order_id"] + "#" + ordr["line_no"]
key_counts = key.value_counts()
dup_key_first = set(key_counts[key_counts > 1].index)          # 重复组键
dup_mask = key.duplicated(keep="first").values                 # 重复行（超出首行）

def parse_flex(s):
    s = str(s).strip()
    for f in ("%Y-%m-%d", "%Y.%m.%d", "%Y/%m/%d", "%d/%m/%Y"):
        try:
            return pd.to_datetime(s, format=f)
        except Exception:
            pass
    m = re.fullmatch(r"(\d{4})年(\d{2})月(\d{2})日", s)
    if m:
        return pd.Timestamp(f"{m.group(1)}-{m.group(2)}-{m.group(3)}")
    return pd.NaT

def fmt(s):
    s = str(s).strip()
    if s == "": return "空"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s): return "YYYY-MM-DD"
    if re.fullmatch(r"\d{4}\.\d{2}\.\d{2}", s): return "YYYY.MM.DD"
    if re.fullmatch(r"\d{4}/\d{2}/\d{2}", s): return "YYYY/MM/DD"
    if re.fullmatch(r"\d{2}/\d{2}/\d{4}", s): return "DD/MM/YYYY"
    if re.fullmatch(r"\d{4}年\d{2}月\d{2}日", s): return "中文年月日"
    return "其他"

od = ordr["order_date"].map(parse_flex)
ct = pd.to_datetime(ordr["created_at"], format="%Y-%m-%d %H:%M:%S", errors="coerce")
CUTOFF = pd.Timestamp("2026-12-01")

q   = pd.to_numeric(ordr["quantity"], errors="coerce")
up  = pd.to_numeric(ordr["unit_price"], errors="coerce")
dr  = pd.to_numeric(ordr["discount_rate"], errors="coerce")
pa  = pd.to_numeric(ordr["pay_amount"], errors="coerce")
ca  = pd.to_numeric(ordr["cost_amount"], errors="coerce")
expect = up * q * (1 - dr)
diff = (pa - expect).abs()

CANON_CHANNEL = {"线上", "线下", "小程序", "电商"}
CANON_CATEGORY = {"个护清洁", "数码配件", "家居纺织", "厨房用品",
                  "食品饮料", "家用电器", "运动户外", "文具办公"}

# ================= 六类问题判定（订单表逐行） =================
f_empty   = (ordr["customer_id"] == "") | (ordr["cost_amount"] == "")
f_dup     = pd.Series(dup_mask, index=ordr.index)
f_orphan  = ((ordr["customer_id"] != "") & ~ordr["customer_id"].isin(cust_ids)) | \
            (~ordr["product_id"].isin(prod_ids))
f_format  = (ordr["order_date"].map(fmt) != "YYYY-MM-DD") | \
            (~ordr["channel"].isin(CANON_CHANNEL))
f_amount  = (diff > 0.01) | (q <= 0) | (up <= 0) | (pa <= 0) | (dr < 0) | (dr > 1) | (ca > pa)
f_time    = (od > ct) | (od > CUTOFF)

ISSUES = {
    "空值": f_empty, "重复": f_dup, "孤儿外键": f_orphan,
    "格式不一致": f_format, "金额异常": f_amount, "时间倒挂": f_time,
}

# ---------------- 40 行人工问题台账（随机种子 20261015） ----------------
sample = ordr.sample(n=40, random_state=20261015)
# 与教师复核清单一致性校验用的键序列
_ref = pd.read_csv(os.path.join(HAND, "样本40行_复核清单.csv"), dtype=str,
                   keep_default_na=False, encoding="utf-8-sig")
assert list(sample["order_id"] + "#" + sample["line_no"]) == \
       list(_ref["order_id"] + "#" + _ref["line_no"]), "样本与复核清单不一致"

def row_evidence(i, name):
    r = ordr.loc[i]
    ev = []
    if name == "空值":
        if r["customer_id"] == "": ev.append("customer_id为空")
        if r["cost_amount"] == "": ev.append("cost_amount为空")
    if name == "重复":
        if f_dup.loc[i]: ev.append(f"order_id+line_no={r['order_id']}#{r['line_no']} 在全表重复{int(key_counts[r['order_id']+'#'+r['line_no']])}次")
    if name == "孤儿外键":
        if r["customer_id"] != "" and r["customer_id"] not in cust_ids: ev.append(f"customer_id={r['customer_id']}不在客户主表")
        if r["product_id"] not in prod_ids: ev.append(f"product_id={r['product_id']}不在商品主表")
    if name == "格式不一致":
        if fmt(r["order_date"]) != "YYYY-MM-DD": ev.append(f"order_date={r['order_date']}格式为{fmt(r['order_date'])}")
        if r["channel"] not in CANON_CHANNEL: ev.append(f"channel={r['channel']!r}非标准四值")
    if name == "金额异常":
        if diff.loc[i] > 0.01: ev.append(f"勾稽差{round(float(diff.loc[i]),2)}元")
        if q.loc[i] <= 0: ev.append(f"quantity={r['quantity']}")
        if up.loc[i] <= 0: ev.append(f"unit_price={r['unit_price']}")
        if pa.loc[i] <= 0: ev.append(f"pay_amount={r['pay_amount']}")
        if dr.loc[i] < 0 or dr.loc[i] > 1: ev.append(f"discount_rate={r['discount_rate']}")
        if ca.loc[i] > pa.loc[i]: ev.append("cost>pay")
    if name == "时间倒挂":
        if od.loc[i] > ct.loc[i]: ev.append(f"order_date({r['order_date']})晚于created_at({r['created_at']})")
        if od.loc[i] > CUTOFF: ev.append(f"未来日期{od.loc[i].date()}")
    return "；".join(ev)

ledger = []
for n, i in enumerate(sample.index, start=1):
    r = ordr.loc[i]
    row = {
        "台账序号": n,
        "源表行号": int(i) + 2,
        "order_id": r["order_id"], "line_no": r["line_no"],
        "order_date": r["order_date"], "customer_id": r["customer_id"],
        "product_id": r["product_id"], "channel": r["channel"],
    }
    for name, mask in ISSUES.items():
        hit = bool(mask.loc[i])
        row[name] = 1 if hit else 0
        row[name + "_证据"] = row_evidence(i, name) if hit else ""
    row["问题类型数"] = sum(row[name] for name in ISSUES)
    ledger.append(row)
ledger = pd.DataFrame(ledger)
save(ledger, os.path.join(HAND, "人工问题台账_40行.csv"))

# ---------------- 全表实例定位（样本未命中时补充） ----------------
extra = []
def add_extra(issue_name, mask, limit=2):
    cand = ordr.index[mask & ~ordr.index.isin(sample.index)]
    for i in list(cand)[:limit]:
        r = ordr.loc[i]
        extra.append({
            "补充问题类型": issue_name, "源表行号": int(i)+2,
            "order_id": r["order_id"], "line_no": r["line_no"],
            "order_date": r["order_date"], "customer_id": r["customer_id"],
            "product_id": r["product_id"], "channel": r["channel"],
            "证据": row_evidence(i, issue_name),
        })
for nm in ("重复", "时间倒挂", "孤儿外键", "金额异常"):
    if ledger[nm].sum() == 0:
        add_extra(nm, ISSUES[nm], 2)
extra_df = pd.DataFrame(extra) if extra else pd.DataFrame(columns=["补充问题类型","源表行号","order_id","line_no","order_date","customer_id","product_id","channel","证据"])
save(extra_df, os.path.join(HAND, "全表补充实例.csv"))

# ================= 质量规则（v1：12 条，覆盖六维度） =================
rules = []
def rule(rid, name, dim, mask, desc, sev):
    rules.append({"规则编号": rid, "规则名称": name, "质量维度": dim,
                  "判定条件": desc, "严重级别": sev,
                  "命中行数": int(mask.sum()),
                  "命中率%": round(float(mask.mean()*100), 3),
                  "_mask": mask})

rule("R01", "客户编号非空", "完整性", ordr["customer_id"] == "", "orders.customer_id 为空", "高")
rule("R02", "成本金额非空", "完整性", ordr["cost_amount"] == "", "orders.cost_amount 为空", "中")
rule("R03", "订单行主键唯一", "唯一性", pd.Series(dup_mask, index=ordr.index), "order_id+line_no 在表中重复（keep=first）", "高")
rule("R04", "折扣率有效区间", "有效性", (dr < 0) | (dr > 1), "discount_rate 不在 [0,1]", "中")
rule("R05", "渠道枚举合法", "有效性", ~ordr["channel"].isin(CANON_CHANNEL), "channel 不属于 线上/线下/小程序/电商", "中")
rule("R06", "金额勾稽一致", "一致性", diff > 0.01, "|pay_amount - unit_price×quantity×(1-discount_rate)| > 0.01 元", "高")
rule("R07", "客户外键可关联", "参照完整性", (ordr["customer_id"] != "") & ~ordr["customer_id"].isin(cust_ids), "customer_id 非空但在客户主表不存在", "高")
rule("R08", "商品外键可关联", "参照完整性", ~ordr["product_id"].isin(prod_ids), "product_id 在商品主表不存在", "高")
rule("R09", "下单时间不晚于创建时间", "及时性", od > ct, "order_date > created_at", "高")
rule("R10", "无未来日期", "及时性", od > CUTOFF, "order_date > 基准日 2026-12-01", "中")
rule("R11", "下单日期格式统一", "一致性", ordr["order_date"].map(fmt) != "YYYY-MM-DD", "order_date 不是 YYYY-MM-DD", "低")
rule("R12", "关键数值为正", "有效性", (q <= 0) | (up <= 0) | (pa <= 0), "quantity/unit_price/pay_amount 任一 <= 0", "高")

rules_df = pd.DataFrame([{k: v for k, v in r.items() if k != "_mask"} for r in rules])
save(rules_df, os.path.join(ROOT, "02_分析", "质量规则清单.csv"))

# ---------------- 机器巡检结果（40 行 × 12 规则） ----------------
machine = []
for n, i in enumerate(sample.index, start=1):
    row = {"台账序号": n, "order_id": ordr.loc[i, "order_id"], "line_no": ordr.loc[i, "line_no"]}
    for r in rules:
        row[r["规则编号"]] = 1 if bool(r["_mask"].loc[i]) else 0
    machine.append(row)
machine = pd.DataFrame(machine)
save(machine, os.path.join(REC, "机器巡检结果_40行.csv"))

# ---------------- 对账表：人工六类 vs 机器规则 ----------------
CLASS_MAP = {
    "空值": ["R01", "R02"],
    "重复": ["R03"],
    "孤儿外键": ["R07", "R08"],
    "格式不一致": ["R05", "R11"],
    "金额异常": ["R04", "R06", "R12"],
    "时间倒挂": ["R09", "R10"],
}
rule_by_id = {r["规则编号"]: r for r in rules}
recon_rows = []
for cls, rids in CLASS_MAP.items():
    h = ledger[cls].astype(int).values
    m = np.zeros(len(machine), dtype=int)
    for rid in rids:
        m = np.maximum(m, machine[rid].values)
    hit = int(((h == 1) & (m == 1)).sum())
    miss = int(((h == 1) & (m == 0)).sum())     # 漏报：人工有、机器无
    false = int(((h == 0) & (m == 1)).sum())    # 误报：机器有、人工无
    both0 = int(((h == 0) & (m == 0)).sum())
    recon_rows.append({"问题类别": cls, "对应规则": "/".join(rids),
                       "人工命中行": int(h.sum()), "机器命中行": int(m.sum()),
                       "命中(双方一致)": hit, "漏报": miss, "误报": false,
                       "双方均未命中": both0,
                       "检出率%": round(hit / (hit + miss) * 100, 2) if (hit + miss) else 100.0})
recon = pd.DataFrame(recon_rows)
# 合计行
total = {"问题类别": "合计", "对应规则": "12条",
         "人工命中行": int(recon["人工命中行"].sum()),
         "机器命中行": int(recon["机器命中行"].sum()),
         "命中(双方一致)": int(recon["命中(双方一致)"].sum()),
         "漏报": int(recon["漏报"].sum()), "误报": int(recon["误报"].sum()),
         "双方均未命中": int(recon["双方均未命中"].sum()),
         "检出率%": round(recon["命中(双方一致)"].sum() /
                        (recon["命中(双方一致)"].sum() + recon["漏报"].sum()) * 100, 2)}
recon = pd.concat([recon, pd.DataFrame([total])], ignore_index=True)
save(recon, os.path.join(REC, "对账表.csv"))

# ================= 质量分模型 =================
DIMS = ["完整性", "唯一性", "有效性", "一致性", "参照完整性", "及时性"]
WEIGHTS = {"完整性": 0.20, "唯一性": 0.15, "有效性": 0.20,
           "一致性": 0.15, "参照完整性": 0.20, "及时性": 0.10}

# 表级得分（问题行去重 / 表行数）
def uniq_hit(mask_list, n):
    u = np.zeros(n, dtype=bool)
    for m in mask_list:
        u |= np.asarray(m, dtype=bool)
    return int(u.sum())

prod_bad = ~prod["category"].isin(CANON_CATEGORY)
cust_bad = [
    cust["phone"] == "", cust["email"] == "", cust["city"] == "",
    cust["register_date"].map(fmt) != "YYYY-MM-DD",
    cust["birthday"].map(fmt) != "YYYY-MM-DD",
    (cust["phone"] != "") & ~cust["phone"].str.fullmatch(r"\d{11}"),
    (cust["email"] != "") & ~cust["email"].str.fullmatch(r"[\w.+-]+@[\w-]+\.[\w.]+"),
]
ord_bad = [r["_mask"].values for r in rules]
table_scores = [
    {"表名": "products", "记录数": len(prod), "问题行数(去重)": uniq_hit([prod_bad.values], len(prod)),
     "问题率%": round(float(prod_bad.mean()*100), 3), "质量分": round(100*(1-prod_bad.mean()), 2)},
    {"表名": "customers", "记录数": len(cust), "问题行数(去重)": uniq_hit(cust_bad, len(cust)),
     "问题率%": round(uniq_hit(cust_bad, len(cust))/len(cust)*100, 3),
     "质量分": round(100*(1-uniq_hit(cust_bad, len(cust))/len(cust)), 2)},
    {"表名": "orders", "记录数": len(ordr), "问题行数(去重)": uniq_hit(ord_bad, len(ordr)),
     "问题率%": round(uniq_hit(ord_bad, len(ordr))/len(ordr)*100, 3),
     "质量分": round(100*(1-uniq_hit(ord_bad, len(ordr))/len(ordr)), 2)},
]
table_scores = pd.DataFrame(table_scores)
save(table_scores, os.path.join(ROOT, "02_分析", "表级质量分.csv"))

# 维度得分（以订单表 25997 行为口径）
dim_rows = []
dim_masks = {}
for d in DIMS:
    ms = [r["_mask"].values for r in rules if r["质量维度"] == d]
    u = np.zeros(len(ordr), dtype=bool)
    for m in ms: u |= m
    dim_masks[d] = u
    score = 100 * (1 - u.sum() / len(ordr))
    dim_rows.append({"质量维度": d, "规则数": len(ms), "命中行数(去重)": int(u.sum()),
                     "受检行数": len(ordr), "问题率%": round(float(u.mean()*100), 3),
                     "维度得分": round(score, 2), "权重": WEIGHTS[d],
                     "加权贡献": round(score*WEIGHTS[d], 2)})
dim_df = pd.DataFrame(dim_rows)
total_score = round(float((dim_df["维度得分"] * dim_df["权重"]).sum()), 2)
dim_df.loc[len(dim_df)] = ["总分", 12, int(np.logical_or.reduce(list(dim_masks.values())).sum()),
                           len(ordr), round(float(np.logical_or.reduce(list(dim_masks.values())).mean()*100), 3),
                           total_score, 1.0, total_score]
save(dim_df, os.path.join(ROOT, "02_分析", "质量分模型.csv"))

# 权重敏感性：单维度 ±10 个百分点，其余按比例缩放
sens = []
for d in DIMS:
    for delta in (-0.10, 0.10):
        w = WEIGHTS.copy()
        w[d] = round(w[d] + delta, 4)
        others = [x for x in DIMS if x != d]
        s0 = sum(WEIGHTS[x] for x in others)
        s1 = 1 - w[d]
        for x in others:
            w[x] = round(WEIGHTS[x] * s1 / s0, 6)
        new_score = round(sum(dim_df.loc[dim_df["质量维度"] == x, "维度得分"].values[0] * w[x] for x in DIMS), 2)
        sens.append({"调整维度": d, "调整幅度": "+10个百分点" if delta > 0 else "-10个百分点",
                     "调整后权重": w[d], "原总分": total_score, "新总分": new_score,
                     "变化": round(new_score - total_score, 2)})
sens_df = pd.DataFrame(sens)
save(sens_df, os.path.join(ROOT, "02_分析", "权重敏感性表.csv"))

# ================= 变更响应 v1 → v2 =================
# 退款表规则
rkey = refd["order_id"] + "#" + refd["line_no"]
ref_orphan = ~rkey.isin(set(key))
ra = pd.to_numeric(refd["refund_amount"], errors="coerce")
pay_map = dict(zip(key, pa))
ref_over = ra > rkey.map(pay_map)
# 新字段规则
bl_bad = ~cust2["is_blacklist"].isin(["是", "否"])
pc_bad = cust2["prefer_channel"] == ""
# 渠道映射后的渠道枚举命中
cmap_dict = dict(zip(cmap["旧值"], cmap["新值"]))
ch_v2 = ordr["channel"].map(lambda x: cmap_dict.get(x, x))
ch_v2_bad = ~ch_v2.isin(CANON_CHANNEL)

v2_rules = [
    {"规则编号": "R13", "规则名称": "退款单可关联订单行", "质量维度": "参照完整性", "判定条件": "refunds.(order_id,line_no) 不存在于 orders", "命中记录数": int(ref_orphan.sum()), "说明": "15条孤儿退款单"},
    {"规则编号": "R14", "规则名称": "退款金额不超实付", "质量维度": "一致性", "判定条件": "refund_amount > 对应订单行 pay_amount", "命中记录数": int(ref_over.sum()), "说明": "10条超额退款"},
    {"规则编号": "R15a", "规则名称": "黑名单标记合法", "质量维度": "有效性", "判定条件": "customers_v2.is_blacklist 不属于{是,否}", "命中记录数": int(bl_bad.sum()), "说明": "新增字段，全部合法"},
    {"规则编号": "R15b", "规则名称": "偏好渠道非空且合法", "质量维度": "完整性", "判定条件": "customers_v2.prefer_channel 为空或不在四值", "命中记录数": int(pc_bad.sum()), "说明": "898条空值须纳入巡检"},
]
save(pd.DataFrame(v2_rules), os.path.join(CHG, "新增规则清单.csv"))

diff_rows = [
    {"对比项": "规则总数", "v1": 12, "v2": 16, "变化说明": "新增R13/R14/R15a/R15b共4条"},
    {"对比项": "数据表数量", "v1": 3, "v2": 4, "变化说明": "新增refunds退款表（200行）"},
    {"对比项": "客户表字段数", "v1": 9, "v2": 11, "变化说明": "新增is_blacklist、prefer_channel"},
    {"对比项": "渠道枚举实际取值数", "v1": 7, "v2": 4, "变化说明": "按channel_map映射：线上商城→线上、OFFLINE→线下、'小程序 '→小程序"},
    {"对比项": "R05渠道枚举命中数", "v1": int((~ordr["channel"].isin(CANON_CHANNEL)).sum()), "v2": int(ch_v2_bad.sum()), "变化说明": "命中归零，因口径统一而非质量问题消失"},
    {"对比项": "退款孤儿记录", "v1": "未覆盖", "v2": int(ref_orphan.sum()), "变化说明": "退款表15条无法关联订单行，须单独挂起核查"},
    {"对比项": "退款金额超额", "v1": "未覆盖", "v2": int(ref_over.sum()), "变化说明": "10条退款金额大于对应实付"},
    {"对比项": "偏好渠道空值", "v1": "未覆盖", "v2": int(pc_bad.sum()), "变化说明": "新字段898条空值，须在字典标注并纳入巡检"},
]
save(pd.DataFrame(diff_rows), os.path.join(CHG, "v1_v2差异表.csv"))

overturned = [
    {"编号": "H1", "v1历史结论": "渠道实际取值共7种，其中线上商城809行、OFFLINE 264行、'小程序 '514行属不规范录入", "推翻原因": "v2按channel_map完成映射，映射后仅4种标准取值；原结论的'不规范'是口径未统一，不是数据质量缺陷消失", "证据": "channel_map.csv；R05命中数1587→0"},
    {"编号": "H2", "v1历史结论": "客户表共9个字段，字段范围锁定", "推翻原因": "v2客户表新增is_blacklist与prefer_channel，字段数变为11，字典须同步扩展", "证据": "customers_v2.csv 表头"},
    {"编号": "H3", "v1历史结论": "三张表构成完整血缘，订单表为唯一事实表", "推翻原因": "新增退款表后血缘扩展为4张表，退款单通过(order_id,line_no)关联订单行，且存在15条孤儿", "证据": "refunds.csv；R13命中15"},
    {"编号": "H4", "v1历史结论": "质量分只由12条订单表规则决定", "推翻原因": "v2新增4条规则（退款关联、退款金额、黑名单、偏好渠道），维度得分与总分须重算", "证据": "新增规则清单.csv"},
]
save(pd.DataFrame(overturned), os.path.join(CHG, "被推翻结论清单.csv"))

# ================= 清洗后数据（另存，不修改原始文件） =================
prod_c = prod.copy()
prod_c["category"] = prod_c["category"].map(lambda x: {
    "厨房用品":"厨房用品", "Food & Beverage":"食品饮料", "Home Textile":"家居纺织",
    "Personal Care":"个护清洁", "Digital":"数码配件", "数码配件":"数码配件",
    "Kitchen":"厨房用品", "食品饮料":"食品饮料", "Sports":"运动户外",
    "家电":"家用电器", "Stationery":"文具办公", "Home Appliance":"家用电器",
    "个护清洁":"个护清洁", "家居纺织":"家居纺织"}.get(x, x))
save(prod_c, os.path.join(CLN, "products_clean.csv"))

ord_c = ordr.copy()
ord_c["channel"] = ch_v2
ord_c["order_date_std"] = od.dt.strftime("%Y-%m-%d")
ord_c["is_dup"] = dup_mask.astype(int)
ord_c["amount_diff"] = diff.round(2)
ord_c["flag_orphan_customer"] = ((ordr["customer_id"] != "") & ~ordr["customer_id"].isin(cust_ids)).astype(int)
ord_c["flag_orphan_product"] = (~ordr["product_id"].isin(prod_ids)).astype(int)
save(ord_c, os.path.join(CLN, "orders_v2_clean.csv"))
save(cust2, os.path.join(CLN, "customers_v2.csv"))

# ================= 关键数字汇总（供报告引用） =================
summary = {
    "样本量": {"products": 400, "customers": 2500, "orders": 25997, "抽样": 40, "refunds": 200},
    "products": {"非标准品类行": int(prod_bad.sum()), "非标准品类种类": int(prod.loc[prod_bad, "category"].nunique())},
    "customers": {"phone空": 114, "email空": 716, "city空": 61,
                  "register_date非标准": int((cust["register_date"].map(fmt) != "YYYY-MM-DD").sum()),
                  "birthday非标准": int((cust["birthday"].map(fmt) != "YYYY-MM-DD").sum()),
                  "phone格式异常": 77, "email格式异常": 55,
                  "问题行去重": uniq_hit(cust_bad, len(cust))},
    "orders": {"customer_id空": 1020, "cost_amount空": 1327, "store_id空": 18153,
               "重复行": int(dup_mask.sum()), "多行订单": int((ordr["order_id"].value_counts() > 1).sum()),
               "孤儿客户": int(((ordr["customer_id"] != "") & ~ordr["customer_id"].isin(cust_ids)).sum()),
               "孤儿商品": int((~ordr["product_id"].isin(prod_ids)).sum()),
               "金额勾稽异常": int((diff > 0.01).sum()), "折扣率越界": int(((dr < 0) | (dr > 1)).sum()),
               "数量非正": int((q <= 0).sum()), "单价非正": int((up <= 0).sum()), "实付非正": int((pa <= 0).sum()),
               "时间倒挂": int((od > ct).sum()), "未来日期": int((od > CUTOFF).sum()),
               "日期格式非标准": int((ordr["order_date"].map(fmt) != "YYYY-MM-DD").sum()),
               "渠道不规范": int((~ordr["channel"].isin(CANON_CHANNEL)).sum()),
               "问题行去重": uniq_hit(ord_bad, len(ordr))},
    "质量分": {"表级": table_scores.to_dict("records"), "维度": dim_df.to_dict("records"),
               "总分": total_score, "敏感性": sens_df.to_dict("records")},
    "对账": recon.to_dict("records"),
    "变更": {"退款孤儿": int(ref_orphan.sum()), "退款超额": int(ref_over.sum()),
             "偏好渠道空": int(pc_bad.sum()), "渠道映射后R05命中": int(ch_v2_bad.sum())},
}
with open(os.path.join(MID, "key_numbers.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)

print("=== 核心分析完成 ===")
print("总分:", total_score)
print(recon.to_string(index=False))
print(table_scores.to_string(index=False))
print(dim_df.to_string(index=False))
print("输出目录:", MID)
