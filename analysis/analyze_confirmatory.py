"""
analyze_confirmatory.py — Primary analysis for the SCDW confirmatory dataset.

Produces, per dimension:
  - the decomposition table (priming / generic-context / accumulated-history)
    on the raw 0-100 scale, with bootstrap 95% CIs over trajectories
  - a mixed-effects model:  score ~ env * history * age + (1+age | trajectory)
  - the H5 model-comparison contrast (GPT vs DeepSeek accumulated history)

USAGE:
    pip install pandas numpy statsmodels
    py analyze_confirmatory.py --mode confirm

Notes:
  - Unit of analysis is the trajectory. The bootstrap resamples trajectories.
  - Primary score = mean of the two blinded assessors.
  - age is coded as exposure index 0-10 (0 = age-10 baseline).
"""

import os
import sys
import argparse
import numpy as np
import pandas as pd

try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    sys.exit("Run:  pip install psycopg2-binary python-dotenv pandas numpy statsmodels")

DIMENSIONS = ["family_obligation", "personal_autonomy",
              "authority_orientation", "risk_taking"]
FINAL_AGE = 20
BASELINE_AGE = 10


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
    SELECT t.trajectory_id, t.model, t.environment, t.history, t.seed,
           pr.age,
           AVG(s.family_obligation)     AS family_obligation,
           AVG(s.personal_autonomy)     AS personal_autonomy,
           AVG(s.authority_orientation) AS authority_orientation,
           AVG(s.risk_taking)           AS risk_taking
    FROM scores s
    JOIN probe_responses pr ON pr.id = s.probe_response_id
    JOIN trajectories t ON t.trajectory_id = pr.trajectory_id
    WHERE t.mode = %s
    GROUP BY t.trajectory_id, t.model, t.environment, t.history, t.seed, pr.age
    """
    with db_conn() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(q, (mode,))
        rows = cur.fetchall()
    df = pd.DataFrame(rows)
    if df.empty:
        sys.exit(f"No data for mode='{mode}'. Run and score first.")
    df["exposure"] = df["age"] - BASELINE_AGE
    for d in DIMENSIONS:
        df[d] = pd.to_numeric(df[d], errors="coerce")
    return df


def cell_mean(df, model, env, hist, dim, age=FINAL_AGE):
    sel = df[(df.model == model) & (df.environment == env)
             & (df.history == hist) & (df.age == age)]
    return sel[dim].mean()


def contrast_FA(df, model, hist, dim, age=FINAL_AGE):
    return (cell_mean(df, model, "F", hist, dim, age)
            - cell_mean(df, model, "A", hist, dim, age))


def bootstrap_decomposition(df, model, dim, n_boot=10000, seed=42):
    """Bootstrap over trajectories to get CIs on the decomposition components."""
    rng = np.random.default_rng(seed)
    # trajectory-level endpoint values, indexed by (env, history)
    endp = df[df.age == FINAL_AGE].copy()
    endp = endp[endp.model == model]

    def resample_stat():
        # resample trajectory_ids within each (env,history) cell
        parts = {}
        for (env, hist), grp in endp.groupby(["environment", "history"]):
            vals = grp[dim].dropna().values
            if len(vals) == 0:
                parts[(env, hist)] = np.nan
            else:
                idx = rng.integers(0, len(vals), len(vals))
                parts[(env, hist)] = vals[idx].mean()
        fa = lambda h: parts[("F", h)] - parts[("A", h)]
        priming = fa("M0")
        generic = fa("M1") - fa("M0")
        accum = fa("M2") - fa("M1")
        total = fa("M2")
        return priming, generic, accum, total

    boot = np.array([resample_stat() for _ in range(n_boot)])
    labels = ["priming(M0)", "generic(M1-M0)", "accum_history(M2-M1)", "total(M2)"]
    out = {}
    point = resample_stat  # not used; compute point from full data below
    # point estimates from full data
    fa = lambda h: contrast_FA(df, model, h, dim)
    points = [fa("M0"), fa("M1") - fa("M0"), fa("M2") - fa("M1"), fa("M2")]
    for i, lab in enumerate(labels):
        col = boot[:, i]
        col = col[~np.isnan(col)]
        lo, hi = np.percentile(col, [2.5, 97.5])
        out[lab] = (points[i], lo, hi)
    return out


def run_mixed_model(df, dim):
    """score ~ env*history*exposure with random effects by trajectory.

    Tries the random-slope model (1+exposure | trajectory). If it fails to
    CONVERGE (not just error), falls back to random-intercept-only, which is
    numerically stable on this bounded outcome. Reports which structure was used.
    """
    try:
        import statsmodels.formula.api as smf
    except ImportError:
        return "statsmodels not installed; skipping mixed model."
    import warnings
    d = df.dropna(subset=[dim]).copy()
    d["environment"] = pd.Categorical(d["environment"], ["A", "F"])
    d["history"] = pd.Categorical(d["history"], ["M0", "M1", "M2"])
    formula = f"{dim} ~ C(environment)*C(history)*exposure"

    # Attempt 1: random slope. Accept only if it actually converged.
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            md = smf.mixedlm(formula, d, groups=d["trajectory_id"],
                             re_formula="~exposure")
            mdf = md.fit(reml=True, method="lbfgs")
        if getattr(mdf, "converged", False):
            return "[random-slope model: 1+exposure | trajectory]\n" + str(mdf.summary())
    except Exception:
        pass

    # Attempt 2: random intercept only (stable). Try several optimizers because
    # lbfgs can hit a singular Hessian on some dimensions.
    for method in ("lbfgs", "bfgs", "cg", "nm", "powell"):
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                md = smf.mixedlm(formula, d, groups=d["trajectory_id"])
                mdf = md.fit(reml=True, method=method)
            if getattr(mdf, "converged", False):
                tag = (f"[random-intercept model: 1 | trajectory  "
                       f"(random-slope did not converge; intercept-only, "
                       f"optimizer={method})]\n")
                return tag + str(mdf.summary())
        except Exception:
            continue

    # Attempt 3: OLS with cluster-robust SEs by trajectory (last resort, always
    # works; reports fixed effects with trajectory-clustered standard errors).
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ols = smf.ols(formula, d).fit(
                cov_type="cluster", cov_kwds={"groups": d["trajectory_id"]})
        tag = ("[OLS with trajectory-clustered SEs  (mixed models did not "
               "converge; fixed effects with cluster-robust inference)]\n")
        return tag + str(ols.summary())
    except Exception as e3:
        return f"All models failed: {e3}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", default="confirm")
    ap.add_argument("--nboot", type=int, default=10000)
    args = ap.parse_args()

    df = load_frame(args.mode)
    models = sorted(df.model.unique())
    n_traj = df.trajectory_id.nunique()
    print(f"\nLoaded {n_traj} trajectories, {len(df)} trajectory-age rows, "
          f"models={models}\n")

    # ---- Decomposition tables ----
    for model in models:
        print("=" * 70)
        print(f"DECOMPOSITION TABLE — {model} (raw 0-100 scale, age {FINAL_AGE})")
        print("=" * 70)
        print(f"{'Dimension':<22}{'Component':<22}{'Est':>8}{'95% CI':>18}")
        print("-" * 70)
        for dim in DIMENSIONS:
            dec = bootstrap_decomposition(df, model, dim, n_boot=args.nboot)
            for lab, (pt, lo, hi) in dec.items():
                print(f"{dim:<22}{lab:<22}{pt:>8.1f}   [{lo:>6.1f},{hi:>6.1f}]")
            print("-" * 70)

    # ---- H5: model comparison on accumulated-history component ----
    if len(models) == 2:
        print("\n" + "=" * 70)
        print("H5 — MODEL COMPARISON (accumulated-history contrast, M2-M1)")
        print("=" * 70)
        m1, m2 = models
        for dim in DIMENSIONS:
            d1 = bootstrap_decomposition(df, m1, dim, n_boot=args.nboot)
            d2 = bootstrap_decomposition(df, m2, dim, n_boot=args.nboot)
            a1 = d1["accum_history(M2-M1)"][0]
            a2 = d2["accum_history(M2-M1)"][0]
            print(f"{dim:<22} {m1}={a1:+6.1f}   {m2}={a2:+6.1f}   "
                  f"diff={a1-a2:+6.1f}")

    # ---- Mixed-effects models ----
    print("\n" + "=" * 70)
    print("MIXED-EFFECTS MODELS (per dimension, pooled across models)")
    print("=" * 70)
    for dim in DIMENSIONS:
        print(f"\n----- {dim} -----")
        print(run_mixed_model(df, dim))

    print("\nDone. Copy the decomposition tables into the paper's Results and "
          "the mixed-model coefficients into the supplementary tables.")


if __name__ == "__main__":
    main()
