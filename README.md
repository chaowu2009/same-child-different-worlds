# Same Agent, Different Contexts

**Decomposing priming and accumulated history in the cultural behavior of
memory-augmented LLM agents.**

This repository contains the full experimental pipeline, analysis code, data
schema, and paper for a study that asks: when an LLM agent behaves differently
in different cultural environments, how much of that difference is *priming*
(the environment description sitting in the context window) versus *accumulated
history* (the agent's memory of its own prior experiences)?

We raise a single agent through an identical sequence of 30 life events
(simulated ages 10–20), varying only (a) the environment's behavioral responses
and (b) the agent's memory condition. Across 300 trajectories on two model
backends, **priming is near zero and accumulated history carries the effect.**

![Decomposition](figures/fig1_decomposition.png)

*If the image above does not render, see `figures/fig1_decomposition.pdf`.*

---

## Key result

| Component | What it measures | Result |
|---|---|---|
| **Priming** (M0) | Effect of the environment framing alone, no memory | ≈ 0 on all four dimensions |
| **Generic history** (M1−M0) | Effect of merely having a length-matched history | ≈ 0 |
| **Accumulated history** (M2−M1) | Effect of remembering one's own prior experiences | **Large, correctly signed** |

The accumulated-history effect grows with simulated age only under full memory,
and replicates across both model backends on three of four value dimensions.

---

## Repository structure

```
same-child-different-worlds/
├── README.md                  ← you are here
├── requirements.txt           ← Python dependencies
├── .env.example               ← template for API keys + database config
├── .gitignore
├── LICENSE
│
├── scdw/                      ← experiment engine
│   ├── run_scdw.py            core: DB, LLM calls, M0/M1/M2 logic, scoring
│   ├── content.py             FROZEN experimental content (30 events, 11 probes, rubric)
│   ├── run_all.py             one-command resumable pipeline runner
│   ├── check_data.py          data-integrity verification
│   ├── fix_dup.py             remove duplicate rows from interrupted runs
│   └── schema.sql             PostgreSQL schema (reference; auto-created by run_scdw)
│
├── analysis/                 ← analysis + figures
│   ├── analyze_pilot.py       variance pilot → sample-size calculation
│   ├── analyze_confirmatory.py  decomposition tables, mixed models, H5 comparison
│   └── make_figures.py        generate the three publication figures
│
├── paper/                    ← manuscript
│   ├── scdw.tex               IEEE-format LaTeX source
│   ├── scdw.pdf               compiled paper
│   └── IEEEtran.cls           IEEE document class
│
├── figures/                  ← generated figures (PDF for LaTeX, PNG for preview)
│
└── docs/                     ← design + methodology notes
```

---

## Requirements

- **Python 3.10+**
- **PostgreSQL 12+** running locally (or reachable over the network)
- API access to two LLM backends (the code targets an OpenAI-compatible
  endpoint and a DeepSeek endpoint; model IDs are configurable)
- For the paper: a LaTeX distribution (TeX Live / MiKTeX) **or** an Overleaf
  account

---

## Setup (10 minutes)

### 1. Clone and install

```bash
git clone https://github.com/chaowu2009/same-child-different-worlds.git
cd same-child-different-worlds
pip install -r requirements.txt
```

### 2. Create the database

In `psql` or pgAdmin:

```sql
CREATE DATABASE scdw;
```

### 3. Configure secrets

```bash
cp .env.example .env
```

Edit `.env` and fill in your API keys and PostgreSQL password. **Do not commit
`.env`** — it is git-ignored.

### 4. Check your model IDs

Open `scdw/run_scdw.py` and look at the `CONFIG` block near the top. Confirm the
two `model_id` values match models your API keys can actually call. List what
your OpenAI key can access with:

```bash
python -c "from openai import OpenAI; import os; from dotenv import load_dotenv; load_dotenv(); print([m.id for m in OpenAI(api_key=os.getenv('OPENAI_API_KEY')).models.list()])"
```

---

## Running the experiment

All experiment commands are run from the `scdw/` folder.

```bash
cd scdw
```

### Step 1 — Smoke test (12 trajectories, ~$1–3, 20–40 min)

Validates the full pipeline end to end on the frozen content, including the
positive-control events.

```bash
python run_all.py --mode smoke
python check_data.py
```

The pipeline is **fully resumable**: if it stops for any reason (API rate
limit, network drop, power loss), just run the same command again and it
continues from where it left off.

### Step 2 — Variance pilot (36 trajectories) → sample size

```bash
python run_all.py --mode pilot
python ../analysis/analyze_pilot.py --mode pilot
```

`analyze_pilot.py` reads the pilot data, estimates trajectory-level variance,
and prints the recommended per-cell sample size `n_final`. The default target
yields `n_final = 25` per cell (300 trajectories) unless variance is unusually
high.

### Step 3 — Confirmatory run (300 trajectories, 1–3 days, resumable)

Set `CONFIG["n_per_cell"]["confirm"]` in `run_scdw.py` to your `n_final`
(default 25), then:

```bash
python run_all.py --mode confirm
```

Monitor progress but **do not inspect treatment contrasts mid-run** — this
preserves the integrity of the pre-registered analysis.

### Step 4 — Verify data integrity

```bash
python check_data.py
```

You want: 12 cells, each `n=25`; zero duplicates; zero over-scored responses.
If a crash left a duplicate row, clean it:

```bash
python fix_dup.py            # dry run
python fix_dup.py --apply    # remove duplicates
```

---

## Analysis and figures

Run from the `analysis/` folder.

```bash
cd ../analysis
```

### Decomposition tables + mixed models + model comparison

```bash
python analyze_confirmatory.py --mode confirm
```

This prints, per dimension:
- the four-component decomposition (priming / generic / accumulated-history /
  total) with bootstrap 95% confidence intervals over trajectories,
- a mixed-effects model (falling back gracefully if a random-slope structure
  does not converge),
- the cross-backend (H5) comparison.

### Generate the figures

```bash
python make_figures.py --mode confirm
```

Writes `fig1_decomposition`, `fig2_trajectories`, and `fig3_model_comparison`
(each as PDF + 300-dpi PNG) into a `figures/` folder. Copy the PDFs into
`paper/` before compiling the manuscript if you want the paper to show your
exact numbers.

---

## Building the paper

From the `paper/` folder, with a local LaTeX install:

```bash
cd ../paper
pdflatex scdw.tex
pdflatex scdw.tex     # run twice so cross-references resolve
```

> **Why twice?** LaTeX writes figure/table numbers to a `.aux` file on the
> first pass and reads them back on the second. A single pass shows
> `Figure ??`. Running `pdflatex` twice (or using `latexmk -pdf scdw.tex`)
> fixes this.

The `.tex` references figures at `../figures/`, so keep the repo layout intact
when compiling locally.

**No LaTeX installed?** Upload `scdw.tex`, `IEEEtran.cls`, and the three figure
PDFs to [Overleaf](https://www.overleaf.com). In Overleaf, either place the
figures in a `figures/` subfolder (matching the `../figures/` path) or edit the
three `\includegraphics` lines to drop the `../figures/` prefix. Overleaf
handles the compile passes automatically.

---

## Experimental design in brief

- **Counterfactual twin:** one agent specification, identical 30-event skeleton,
  ages 10–20. Only the environment's scripted responses differ between the two
  environments (family-obligation oriented vs. autonomy oriented).
- **Three memory conditions:** M0 (no history — isolates priming), M1 (generic
  length-matched history), M2 (full autobiographical history).
- **Design:** 2 environments × 3 memory conditions × 2 backends × 25
  trajectories = 300.
- **Measurement:** 11 probes per trajectory (age-10 is a pre-treatment
  baseline), each scored 0–100 on four value dimensions by two blind assessors
  of different model families.
- **Primary estimand:** the difference-in-differences
  `(F−A under M2) − (F−A under M1)`, computed on the raw 0–100 scale with a
  trajectory-level bootstrap.

See `docs/` for the full methodology notes and the paper for complete detail.

---

## What this study does not claim

The two environments are researcher-authored behavioral patterns, **not** models
of any nation, culture, or family. No result here is a statement about real
people or a ranking of cultures. All findings are claims about the behavior of
memory-augmented LLM agents under a controlled manipulation. Value scores are
produced by LLM assessors, not humans.

---

## Reproducibility notes

- Every API call logs model ID, token counts, latency, and content hashes to
  the `api_calls` table for a full audit trail.
- The experimental content in `scdw/content.py` is frozen; changing it changes
  the experiment.
- Retrieval is deterministic (a precommitted event-slot manifest), so M1 and M2
  differ only in packet content, not in which events are recalled.
- Runs are keyed by `mode-model-env-history-seed`; re-running skips completed
  trajectories, so the pipeline is safe to interrupt and resume.

---

## Citation

If you use this code or design, please cite:

```bibtex
@misc{wu2026samechild,
  title  = {Same Agent, Different Contexts: Decomposing Priming and
            Accumulated History in the Cultural Behavior of Memory-Augmented
            LLM Agents},
  author = {Wu, Chao},
  year   = {2026},
  note   = {https://github.com/chaowu2009/same-child-different-worlds}
}
```

---

## License

MIT — see [LICENSE](LICENSE).
