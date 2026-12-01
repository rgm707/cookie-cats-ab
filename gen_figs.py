"""Cookie Cats A/B 实验：一把重算数字、重画图。

用法：
    python gen_figs.py
数据默认在 E:/ABtest/cookie_cats.csv，可用环境变量 COOKIE_CATS 覆盖。
"""

import os
import numpy as np
import pandas as pd
from scipy.stats import chisquare, mannwhitneyu
from statsmodels.stats.proportion import (
    proportions_ztest, confint_proportions_2indep,
    proportion_effectsize,
)
from statsmodels.stats.power import NormalIndPower
import matplotlib.pyplot as plt
from matplotlib import font_manager
import seaborn as sns

DATA = os.environ.get("COOKIE_CATS", r"E:/ABtest/cookie_cats.csv")
FIGDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figs")
os.makedirs(FIGDIR, exist_ok=True)

# 中文字体
font_manager.fontManager.addfont("C:/Windows/Fonts/msyh.ttc")
plt.rcParams["font.family"] = "Microsoft YaHei"
plt.rcParams["axes.unicode_minus"] = False
sns.set_theme(style="whitegrid", font="Microsoft YaHei")


def main():
    df = pd.read_csv(DATA)
    n = df["version"].value_counts()
    n30, n40 = int(n["gate_30"]), int(n["gate_40"])

    # 1) 分流质量
    chi, p_srm = chisquare(f_obs=[n30, n40], f_exp=[(n30 + n40) / 2] * 2)
    print(f"[SRM] n30={n30:,} n40={n40:,} diff={(n40-n30)/((n30+n40)/2):.2%} chi2={chi:.4f} p={p_srm:.5f}")

    # 2) 留存
    print("\n[留存]")
    res = {}
    for col in ["retention_1", "retention_7"]:
        t = df.groupby("version")[col].agg(["sum", "size"])
        c30, n_c = t.loc["gate_30"]
        c40, n_t = t.loc["gate_40"]
        p30, p40 = c30 / n_c, c40 / n_t
        diff = p40 - p30
        z, p = proportions_ztest([c40, c30], [n_t, n_c], alternative="two-sided")
        lo, hi = confint_proportions_2indep(c40, n_t, c30, n_c, compare="diff", method="newcomb")
        res[col] = dict(p30=p30, p40=p40, diff=diff, lo=lo, hi=hi, z=z, p=p)
        print(f"  {col}: {p30:.4%} vs {p40:.4%} diff={diff:+.2%} "
              f"CI=[{lo:+.2%},{hi:+.2%}] z={z:.3f} p={p:.4f}")

    # 3) 样本量 / MDE
    print("\n[样本量]")
    power = NormalIndPower()
    for col in ["retention_1", "retention_7"]:
        d = res[col]
        es = proportion_effectsize(d["p30"], d["p40"])
        need = int(np.ceil(power.solve_power(effect_size=es, alpha=0.05, power=0.8, ratio=1.0)))
        mde = power.solve_power(effect_size=None, nobs1=(n30 + n40) / 2,
                                alpha=0.05, power=0.8, ratio=1.0)
        print(f"  {col}: |h|={abs(es):.4f} 每组需 {need:,} 人；n≈{(n30+n40)//2:,} 时 MDE≈{mde:.4f}（h）")

    # 4) 游戏轮数分布
    gp = {v: df.loc[df["version"] == v, "sum_gamerounds"] for v in ["gate_30", "gate_40"]}
    u, p_mwu = mannwhitneyu(gp["gate_30"], gp["gate_40"], alternative="two-sided")
    print(f"\n[游戏轮数] 中位数 {gp['gate_30'].median():.0f} vs {gp['gate_40'].median():.0f}；"
          f"均值 {gp['gate_30'].mean():.2f} vs {gp['gate_40'].mean():.2f}；MWU p={p_mwu:.4f}")

    # ---------- 出图 ----------
    # 图 1：分流质量
    fig, ax = plt.subplots(figsize=(6, 4))
    bars = ax.bar(["gate_30", "gate_40"], [n30, n40], color=["#4c72b0", "#dd8452"], width=0.5)
    for b, v in zip(bars, [n30, n40]):
        ax.text(b.get_x() + b.get_width() / 2, v + 300, f"{v:,}", ha="center", fontsize=9)
    ax.axhline((n30 + n40) / 2, ls="--", c="gray", lw=1, label="期望人数")
    ax.set_ylabel("用户数")
    ax.set_title(f"分流质量：χ²={chi:.2f}, p={p_srm:.3f}")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig_srm.png"), dpi=140)
    plt.close(fig)

    # 图 2：留存对比（带 95% CI）
    fig, axes = plt.subplots(1, 2, figsize=(9, 4))
    for ax, col, title in zip(axes, ["retention_1", "retention_7"], ["1 日留存", "7 日留存"]):
        d = res[col]
        vals = [d["p30"] * 100, d["p40"] * 100]
        bars = ax.bar(["gate_30", "gate_40"], vals,
                      color=["#4c72b0", "#dd8452"], width=0.5)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.2f}%", ha="center", fontsize=9)
        ax.set_title(f"{title}（p={d['p']:.3f}）")
        ax.set_ylabel("留存率 (%)")
        ax.set_ylim(0, max(vals) * 1.55)
        ax.text(0.02, 0.97,
                f"差值 {d['diff']*100:+.2f}pp\n95% CI [{d['lo']*100:+.2f}, {d['hi']*100:+.2f}]pp",
                transform=ax.transAxes, ha="left", va="top", fontsize=9,
                bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="gray", alpha=0.9))
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig_retention.png"), dpi=140)
    plt.close(fig)

    # 图 3：游戏轮数分布（截断到 P99）
    q99 = df["sum_gamerounds"].quantile(0.99)
    fig, ax = plt.subplots(figsize=(10, 4.5))
    sub = df[df["sum_gamerounds"] <= q99]
    sns.histplot(data=sub, x="sum_gamerounds", hue="version", bins=50,
                 stat="density", common_norm=False, alpha=0.5, ax=ax)
    ax.set_title(f"游戏轮数分布（截断到 P99={q99:.0f}）")
    ax.set_xlabel("游戏轮数")
    ax.set_ylabel("密度")
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig_gamerounds.png"), dpi=140)
    plt.close(fig)

    print("\n图已保存到:", FIGDIR)


if __name__ == "__main__":
    main()
