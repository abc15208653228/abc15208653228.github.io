# -*- coding: utf-8 -*-
"""生成图表：中文与负号配置、150dpi、宽度≥1200px（龙远桂 202364100）"""
import os, json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
FIG = os.path.join(ROOT, "07_图表")
os.makedirs(FIG, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 12

with open(os.path.join(ROOT, "02_分析", "中间结果", "key_numbers.json"), encoding="utf-8") as f:
    K = json.load(f)

# ---------- 图1：按质量维度的得分对比 ----------
dims = [d for d in K["质量分"]["维度"] if d["质量维度"] != "总分"]
names = [d["质量维度"] for d in dims]
scores = [d["维度得分"] for d in dims]
weights = [d["权重"] for d in dims]
x = np.arange(len(names))
fig, ax = plt.subplots(figsize=(14, 8), dpi=150)
bars = ax.bar(x, scores, width=0.55, color="#2E5C8A", edgecolor="#1B3A5B", linewidth=1.2)
for b, s, w in zip(bars, scores, weights):
    ax.text(b.get_x() + b.get_width()/2, s + 0.8, f"{s:.2f}", ha="center", va="bottom", fontsize=11, fontweight="bold")
    ax.text(b.get_x() + b.get_width()/2, 6, f"权重{w*100:.0f}%", ha="center", va="bottom", fontsize=10, color="white")
ax.axhline(90, color="#D9822B", linestyle="--", linewidth=1.5, label="90 分参考线")
ax.set_xticks(x); ax.set_xticklabels(names, fontsize=12)
ax.set_ylabel("维度得分（0—100 分）", fontsize=12)
ax.set_xlabel("质量维度", fontsize=12)
ax.set_ylim(0, 108)
ax.set_title("图1  按质量维度的得分对比（口径：orders 表 25,997 行，基准日 2026-12-01）", fontsize=14, fontweight="bold")
ax.legend(loc="upper right")
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "图1_按质量维度的得分对比.png"), dpi=150)
plt.close(fig)

# ---------- 图2：按表的记录数与问题数对比 ----------
tables = K["质量分"]["表级"]
tn = [t["表名"] for t in tables]
rec = [t["记录数"] for t in tables]
bad = [t["问题行数(去重)"] for t in tables]
x = np.arange(len(tn)); w = 0.36
fig, ax = plt.subplots(figsize=(14, 8), dpi=150)
b1 = ax.bar(x - w/2, rec, w, label="记录数（行）", color="#2E5C8A", edgecolor="#1B3A5B")
b2 = ax.bar(x + w/2, bad, w, label="问题行数（去重，行）", color="#E8842A", edgecolor="#B85F18")
for bs in (b1, b2):
    for b in bs:
        ax.text(b.get_x()+b.get_width()/2, b.get_height()+max(rec)*0.012,
                f"{int(b.get_height()):,}", ha="center", va="bottom", fontsize=10)
ax.set_xticks(x); ax.set_xticklabels(tn, fontsize=12)
ax.set_ylabel("数量（行）", fontsize=12)
ax.set_xlabel("数据表", fontsize=12)
ax.set_title("图2  按表的记录数与问题数对比（口径：问题行按表内去重）", fontsize=14, fontweight="bold")
ax.legend()
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "图2_按表的记录数与问题数对比.png"), dpi=150)
plt.close(fig)

# ---------- 图3：样本40行人工台账六类问题与机器对账 ----------
recon = [r for r in K["对账"] if r["问题类别"] != "合计"]
cn = [r["问题类别"] for r in recon]
hv = [r["人工命中行"] for r in recon]
mv = [r["机器命中行"] for r in recon]
x = np.arange(len(cn)); w = 0.36
fig, ax = plt.subplots(figsize=(14, 8), dpi=150)
b1 = ax.bar(x - w/2, hv, w, label="人工命中（行）", color="#3C7A6B", edgecolor="#245447")
b2 = ax.bar(x + w/2, mv, w, label="机器命中（行）", color="#8C6BA8", edgecolor="#5E466F")
for bs in (b1, b2):
    for b in bs:
        ax.text(b.get_x()+b.get_width()/2, b.get_height()+0.12, str(int(b.get_height())),
                ha="center", va="bottom", fontsize=10)
ax.set_xticks(x); ax.set_xticklabels(cn, fontsize=12)
ax.set_ylabel("命中行数（行）", fontsize=12)
ax.set_xlabel("问题类别（40 行样本，random_state=20261015）", fontsize=12)
ax.set_ylim(0, max(hv+mv)+1.5)
ax.set_title("图3  40 行样本人工台账与机器巡检对账（各类命中一致，漏报=0、误报=0）", fontsize=14, fontweight="bold")
ax.legend()
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "图3_样本人工与机器对账.png"), dpi=150)
plt.close(fig)

# ---------- 图4：敏感性分析（六维度±10个百分点总分变化） ----------
sens = K["质量分"]["敏感性"]
labels = [f"{s['调整维度']}\n{s['调整幅度']}" for s in sens]
vals = [s["变化"] for s in sens]
colors = ["#2E8B57" if v >= 0 else "#B22222" for v in vals]
fig, ax = plt.subplots(figsize=(14, 8), dpi=150)
bars = ax.bar(labels, vals, color=colors, edgecolor="#555555", linewidth=0.8)
for b, v in zip(bars, vals):
    ax.text(b.get_x()+b.get_width()/2, v + (0.01 if v >= 0 else -0.04), f"{v:+.2f}",
            ha="center", va="bottom" if v >= 0 else "top", fontsize=10)
ax.axhline(0, color="#333333", linewidth=1)
ax.set_ylabel("总分变化（分）", fontsize=12)
ax.set_xlabel("调整维度与幅度", fontsize=12)
ax.set_title("图4  权重敏感性分析（单维度权重 ±10 个百分点，总分变化）", fontsize=14, fontweight="bold")
ax.grid(axis="y", alpha=0.25)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "图4_权重敏感性分析.png"), dpi=150)
plt.close(fig)

print("CHARTS DONE ->", FIG)
