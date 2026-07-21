"""
make_figures.py — Generate publication figures for the SCDW paper from the
confirmatory database. Produces PDF (vector, for LaTeX) + PNG (300 dpi) for each.

Run:  py make_figures.py                 (mode='confirm')
      py make_figures.py --mode confirm

Requires: matplotlib, numpy, pandas, psycopg2-binary, python-dotenv
    pip install matplotlib numpy pandas psycopg2-binary python-dotenv

Outputs (in ./figures/):
    fig1_decomposition.pdf/.png   -- the hero figure: 4-panel decomposition
    fig2_trajectories.pdf/.png    -- F-A gap by exposure age, M0/M1/M2
    fig3_model_comparison.pdf/.png-- GPT vs DeepSeek accumulated-history (H5)
"""

import os
import sys
import argparse
import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    sys.exit("pip install matplotlib numpy pandas psycopg2-binary python-dotenv")

# ---------------------------------------------------------------------------
DIMENSIONS = ["family_obligation", "personal_autonomy",
              "authority_orientation", "risk_taking"]
DIM_LABELS = {
    "family_obligation": "Family Obligation",
    "personal_autonomy": "Personal Autonomy",
    "authority_orientation": "Authority Orientation",
    "risk_taking": "Risk Taking",
}
HISTORY = ["M0", "M1", "M2"]
HIST_LABELS = {"M0": "No history\n(priming)",
               "M1": "Generic history",
               "M2": "Full history"}
MODELS = ["gpt", "deepseek"]
MODEL_LABELS = {"gpt": "GPT-5.6-Terra", "deepseek": "DeepSeek-V4-Flash"}
BASELINE_AGE = 10
FINAL_AGE = 20
N_BOOT = 10000
RNG = np.random.default_rng(42)

# Colorblind-safe palette
C_GPT = "#0072B2"
C_DEEPSEEK = "#D55E00"
C_M0 = "#999999"
C_M1 = "#56B4E9"
C_M2 = "#009E73"

os.makedirs("figures", exist_ok=True)


def db_conn():
    return psycopg2.connect(
        host=os.getenv("PGHOST", "localhost"),
        port=os.getenv("PGPORT", "5432"),
        dbname=os.getenv("PGDATABASE", "scdw"),
        user=os.getenv("PGUSER", "postgres"),
        password=os.getenv("PGPASSWORD", ""),
    )


def load_frame(mode):
    q = """
    SELECT t.trajectory_id, t.model, t.environment, t.history, pr.age,
           AVG(s.family_obligation)     AS family_obligation,
           AVG(s.personal_autonomy)     AS personal_autonomy,
           AVG(s.authority_orientation) AS authority_orientation,
           AVG(s.risk_taking)           AS risk_taking
    FROM scores s
    JOIN probe_responses pr ON pr.id = s.probe_response_id
    JOIN trajectories t ON t.trajectory_id = pr.trajectory_id
    WHERE t.mode = %s
    GROUP BY t.trajectory_id, t.model, t.environment, t.history, pr.age
    """
    with db_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(q, (mode,))
        rows = cur.fetchall()
    df = pd.DataFrame(rows)
    if df.empty:
        sys.exit(f"No data for mode='{mode}'.")
    df["exposure"] = df["age"] - BASELINE_AGE
    for d in DIMENSIONS:
        df[d] = pd.to_numeric(df[d], errors="coerce")
    return df


def cell_vals(df, model, env, hist, dim, age):
    sel = df[(df.model == model) & (df.environment == env)
             & (df.history == hist) & (df.age == age)]
    return sel[dim].dropna().values


def boot_components(df, model, dim, age=FINAL_AGE):
    """Return point estimates and 95% CIs for the four decomposition
    components at the given age, bootstrapping over trajectories."""
    endp = df[(df.age == age) & (df.model == model)]

    def stat(resample):
        parts = {}
        for (env, hist), grp in endp.groupby(["environment", "history"]):
            vals = grp[dim].dropna().values
            if len(vals) == 0:
                parts[(env, hist)] = np.nan
            elif resample:
                idx = RNG.integers(0, len(vals), len(vals))
                parts[(env, hist)] = vals[idx].mean()
            else:
                parts[(env, hist)] = vals.mean()
        fa = lambda h: parts[("F", h)] - parts[("A", h)]
        return (fa("M0"), fa("M1") - fa("M0"), fa("M2") - fa("M1"), fa("M2"))

    point = stat(False)
    boot = np.array([stat(True) for _ in range(N_BOOT)])
    labels = ["priming", "generic", "accum_history", "total"]
    out = {}
    for i, lab in enumerate(labels):
        col = boot[:, i]
        col = col[~np.isnan(col)]
        out[lab] = (point[i], np.percentile(col, 2.5), np.percentile(col, 97.5))
    return out


# ===========================================================================
# FIGURE 1 — Decomposition (hero figure)
# ===========================================================================
def figure1(df):
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.2), sharey=True)
    comps = ["priming", "generic", "accum_history"]
    comp_labels = ["Priming\n(M0)", "Generic\n(M1\u2212M0)",
                   "Accum.\nhistory\n(M2\u2212M1)"]
    x = np.arange(len(comps))
    w = 0.36

    for ax, dim in zip(axes, DIMENSIONS):
        for k, model in enumerate(MODELS):
            b = boot_components(df, model, dim)
            ests = [b[c][0] for c in comps]
            los = [b[c][0] - b[c][1] for c in comps]
            his = [b[c][2] - b[c][0] for c in comps]
            color = C_GPT if model == "gpt" else C_DEEPSEEK
            ax.bar(x + (k - 0.5) * w, ests, w, yerr=[los, his],
                   capsize=3, color=color, alpha=0.85,
                   label=MODEL_LABELS[model],
                   error_kw=dict(lw=1, capthick=1))
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(DIM_LABELS[dim], fontsize=11, fontweight="bold")
        ax.set_xticks(x)
        ax.set_xticklabels(comp_labels, fontsize=8.5)
        ax.grid(axis="y", alpha=0.3)
    axes[0].set_ylabel("F \u2212 A contrast\n(raw 0\u2013100 scale, age 20)",
                       fontsize=10)
    axes[0].legend(fontsize=9, loc="upper left", framealpha=0.9)
    fig.suptitle("Decomposition of the environment effect: priming vs. "
                 "accumulated history", fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(f"figures/fig1_decomposition.{ext}", dpi=300,
                    bbox_inches="tight")
    plt.close(fig)
    print("Wrote figures/fig1_decomposition.pdf / .png")


# ===========================================================================
# FIGURE 2 — Trajectories: F-A gap by exposure age, per history condition
# ===========================================================================
def figure2(df):
    fig, axes = plt.subplots(1, 4, figsize=(14, 4.0), sharey=True)
    ages = list(range(BASELINE_AGE, FINAL_AGE + 1))
    hist_colors = {"M0": C_M0, "M1": C_M1, "M2": C_M2}

    for ax, dim in zip(axes, DIMENSIONS):
        for hist in HISTORY:
            gaps, los, his = [], [], []
            for age in ages:
                # pool both models for the trajectory-level gap
                f = df[(df.environment == "F") & (df.history == hist)
                       & (df.age == age)][dim].dropna().values
                a = df[(df.environment == "A") & (df.history == hist)
                       & (df.age == age)][dim].dropna().values
                if len(f) == 0 or len(a) == 0:
                    gaps.append(np.nan); los.append(0); his.append(0); continue
                point = f.mean() - a.mean()
                boot = np.array([
                    f[RNG.integers(0, len(f), len(f))].mean()
                    - a[RNG.integers(0, len(a), len(a))].mean()
                    for _ in range(2000)])
                gaps.append(point)
                los.append(point - np.percentile(boot, 2.5))
                his.append(np.percentile(boot, 97.5) - point)
            ax.errorbar(ages, gaps, yerr=[los, his], marker="o", ms=3,
                        lw=1.6, capsize=2, color=hist_colors[hist],
                        label=hist)
        ax.axhline(0, color="black", lw=0.8)
        ax.set_title(DIM_LABELS[dim], fontsize=11, fontweight="bold")
        ax.set_xlabel("Simulated age", fontsize=9)
        ax.grid(alpha=0.3)
    axes[0].set_ylabel("F \u2212 A contrast\n(raw 0\u2013100 scale)", fontsize=10)
    handles = [plt.Line2D([0], [0], color=hist_colors[h], marker="o", lw=1.6,
                          label=HIST_LABELS[h].replace("\n", " "))
               for h in HISTORY]
    axes[-1].legend(handles=handles, fontsize=8.5, loc="best", framealpha=0.9)
    fig.suptitle("Divergence trajectories: the F\u2212A gap opens with age "
                 "only under full history (M2)",
                 fontsize=13, fontweight="bold", y=1.02)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(f"figures/fig2_trajectories.{ext}", dpi=300,
                    bbox_inches="tight")
    plt.close(fig)
    print("Wrote figures/fig2_trajectories.pdf / .png")


# ===========================================================================
# FIGURE 3 — Model comparison (H5): accumulated-history per dimension
# ===========================================================================
def figure3(df):
    fig, ax = plt.subplots(figsize=(9, 5))
    x = np.arange(len(DIMENSIONS))
    w = 0.36
    for k, model in enumerate(MODELS):
        ests, los, his = [], [], []
        for dim in DIMENSIONS:
            b = boot_components(df, model, dim)
            pt, lo, hi = b["accum_history"]
            ests.append(pt); los.append(pt - lo); his.append(hi - pt)
        color = C_GPT if model == "gpt" else C_DEEPSEEK
        ax.bar(x + (k - 0.5) * w, ests, w, yerr=[los, his], capsize=4,
               color=color, alpha=0.85, label=MODEL_LABELS[model],
               error_kw=dict(lw=1, capthick=1))
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([DIM_LABELS[d] for d in DIMENSIONS], fontsize=10)
    ax.set_ylabel("Accumulated-history contribution\n(M2 \u2212 M1, raw points)",
                  fontsize=10)
    ax.set_title("Model comparison: accumulated-history effect replicates "
                 "across backends", fontsize=12, fontweight="bold")
    ax.legend(fontsize=10)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    for ext in ("pdf", "png"):
        fig.savefig(f"figures/fig3_model_comparison.{ext}", dpi=300,
                    bbox_inches="tight")
    plt.close(fig)
    print("Wrote figures/fig3_model_comparison.pdf / .png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="confirm")
    args = ap.parse_args()
    df = load_frame(args.mode)
    print(f"Loaded {df.trajectory_id.nunique()} trajectories.")
    figure1(df)
    figure2(df)
    figure3(df)
    print("\nAll figures written to ./figures/  (PDF for LaTeX, PNG for preview)")


if __name__ == "__main__":
    main()
