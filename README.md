# Replication Package: Do Prices Reveal What Insiders Know?

Data and code for

> Sirui Zou. "Do Prices Reveal What Insiders Know? A Reexamination of Plott and Sunder (1982)." Working paper, October 2026.

The package reproduces every table and figure in the paper, from three inputs:

1. **Human data.** A row-by-row transcription of every transaction in the Plott and Sunder (1982) experimental asset markets: 987 trades in 61 periods across five markets.
2. **LLM data.** Per-session outputs of the 51 large-language-model trading sessions used in the paper, recorded by the simulation engine [`Plott-Sunder-1982-LLM`](https://github.com/siruizou2005/Plott-Sunder-1982-LLM) at commit [`4e8466a`](https://github.com/siruizou2005/Plott-Sunder-1982-LLM/commit/4e8466a463119f8d327b135ea9f44e12fc5cb2c4).
3. **Pilot data.** The Experiment 1 pilot of 29 November 2026: one session with 12 human traders and two paired sessions with 12 LLM agents each. The event logs of all three sessions and the anonymized interviews are shipped (see [Experiment 1 pilot](#experiment-1-pilot)).

No API access, model calls, or raw conversation logs are needed to reproduce the results. The full run takes under a minute on a laptop.

## Quick start

```bash
pip install -r requirements.txt
make all
```

`make all` runs three stages:

| Stage | Command | Reads | Writes |
|---|---|---|---|
| 1. Human data | `python3 code/human/run_all.py` | `data/human/plott_sunder_1982_prices.csv` | `results/human/*.csv`, `results/figures/selection_identity.png` |
| 2. Analysis | `python3 code/analyze.py` (calls `code/schematics.py` and `code/noinfo_benchmark.py`) | `data/`, `results/human/` | `results/analysis/*.csv`, `results/tables/*.tex`, `results/figures/*` |
| 3. Pilot | `python3 code/pilot/analyze_pilot.py` | `data/pilot/` | `results/analysis/pilot_*.csv`, `results/tables/pilot_*.tex`, `results/figures/pilot_prices.pdf` |

An optional stage rebuilds the compact LLM transaction file from the raw simulation logs (see [Raw simulation logs](#raw-simulation-logs)):

```bash
make transactions RUNS=/path/to/Plott-Sunder-1982-LLM/runs
```

The code was run with Python 3.13 and the package versions pinned in `requirements.txt`. PDF figures and all LaTeX table fragments regenerate identically to those in the manuscript. Because of font and version differences in matplotlib, `selection_identity.png` may differ by a few pixels of padding.

## Repository layout

```
.
├── data/                                   inputs (see data/README.md for the codebook)
│   ├── human/
│   │   └── plott_sunder_1982_prices.csv    987 transcribed transactions, 5 markets, 61 periods
│   ├── pilot/                              Experiment 1 pilot: analysis files by seat; raw/ holds the event logs and interviews
│   └── llm/
│       ├── metrics/<group>/<run_id>/       per-session metrics.json and meta.json (51 sessions)
│       ├── llm_transactions.csv            6,808 public trades in the insider periods used
│       ├── prompts/                        rendered system prompts for the disclosure steps
│       └── raw_log_manifest.csv            size and SHA-256 of the 51 raw JSONL logs (not shipped)
├── code/
│   ├── human/                              stage 1: human period data, period classification, Figure 1
│   ├── analyze.py                          stage 2: every other table and figure
│   ├── pilot/                              stage 3: Experiment 1 pilot; extract_pilot.py rebuilds data/pilot/ from raw/
│   ├── schematics.py                       stage 2: design exhibits (Tables 1-2, Figure 3)
│   ├── noinfo_benchmark.py                 stage 2: no-information benchmark (Section 4, Appendix C)
│   └── extract_llm_transactions.py         optional: raw JSONL logs -> llm_transactions.csv
├── results/                                generated outputs, committed for inspection
│   ├── human/                              period-level human data and supplementary checks
│   ├── analysis/                           CSV summaries behind every number in the text
│   ├── tables/                             LaTeX fragments \input by the manuscript
│   └── figures/                            PDF/PNG figures included by the manuscript
├── docs/
│   └── output_map.md                       paper exhibit -> program -> output file
├── Makefile
├── requirements.txt
├── CITATION.cff
└── LICENSE
```

## Where each part of the paper is

| Part of the paper | Exhibits | Inputs | Programs |
|---|---|---|---|
| Sections 2–3: design, price levels, Proposition 1; Appendix A | Tables 1–4, Figure 1, Tables A1–A4 | market parameters in `code/human/ps1982_params.py` | `code/schematics.py` (Tables 1–2), `code/human/run_all.py` (period classification, Figure 1), `code/analyze.py` (the rest) |
| Section 4: no-information benchmark; Appendix C | Table 5, Figure 2, Tables C1–C3 | `data/human/plott_sunder_1982_prices.csv` | `code/noinfo_benchmark.py` |
| Section 5: price paths in insider-buying periods; Appendices B and D | Table 6, Figures 3–4, Tables B1–B2, D1–D6 | `data/human/plott_sunder_1982_prices.csv` | `code/human/run_all.py` (transcription checks, robustness checks), `code/analyze.py`, `code/schematics.py` (Figure 3) |
| Experiment 1 pilot (replaces the LLM pretest in the next manuscript version) | pilot tables and figure | `data/pilot/` | `code/pilot/analyze_pilot.py` |
| Section 6: LLM pretest; Appendix E | Tables 7–8, Figures 5–6, Tables E2–E8, Figure E1 | `data/llm/metrics/`, `data/llm/llm_transactions.csv`, `data/llm/prompts/` | `code/analyze.py` |

Stage 1 writes to `results/human/`. Stage 2 writes CSV files to `results/analysis/`, LaTeX tables to `results/tables/`, and figures to `results/figures/`. `docs/output_map.md` gives the same map exhibit by exhibit, together with the file behind each number cited in the text.

Four exhibits are not generated by code: Tables 9, B3, and E1 are typed in the manuscript, and Figure B1 (`results/figures/market4_periods78.pdf`) is a static file (see [What is not in this package](#what-is-not-in-this-package)).

## Data sources

### Human transactions

Plott and Sunder (1982) publish period-average prices and price plots, but not individual transactions. The working-paper version, Caltech Social Science Working Paper 331 (Plott and Sunder, 1980; revised August 1980), prints the full record of bids, offers, and trades in its Appendix B, "Bids, Offers, Prices" (typescript pp. 81–97). `data/human/plott_sunder_1982_prices.csv` transcribes that appendix by hand, row by row; no text in it comes from automated character recognition. A row is a transaction only when the appendix lists a buyer, a seller, and a numeric price. Unaccepted bids and offers are not included.

Every period is checked against the published paper's own arithmetic: the mean of the transcribed prices must reproduce the average price printed under the corresponding panel. The check passes, within one franc, in 60 of the 61 periods. The exception is market 1, period 2, where the 14 listed trades (rechecked against the page image) average 263.93 francs against a printed 269. That period is a no-information period; it enters only market 1's no-information price in Section 4 of the paper, which changes by about one franc if the printed 269 is used instead. `results/human/validation.csv` and `results/human/rounding_check.csv` report the check period by period.

The appendix also records buyer and seller identifiers. They were not transcribed.

Market parameters (dividend schedules, priors, realized states, and information schedules) are the published values of Plott and Sunder (1982, Tables 1–2 and Figures 2–6). They are coded in `code/human/ps1982_params.py` and `code/analyze.py`.

### LLM sessions

The simulation engine, scenario files, and prompt templates are in the public repository [`siruizou2005/Plott-Sunder-1982-LLM`](https://github.com/siruizou2005/Plott-Sunder-1982-LLM). All sessions in this package were run with commit `4e8466a`. Each session's `meta.json` records its scenario, configuration, seed, and realized state and information sequence. Each `metrics.json` is the engine's summary of the session's event log (`python -m ps1982 metrics`). It contains per-period prices, the normalized price index, allocative efficiency, insider profits, and belief reports.

The 51 sessions comprise:

| Group | Sessions | Role in the paper |
|---|---:|---|
| `m1`–`m5` | 26 | Original markets 1–5: two sessions on the published state sequence and three prior redraws per market, plus one market-3 session with a second model vendor (Gemini 3.5 Flash, `m3_gem_paper`). Market 4 is the reference design. |
| `control` | 7 | Step 0 (baseline) of the symmetric markets A (`m7_*`, seeds 42–45) and B (`m8_*`, seeds 42–44). Seeds 42–44 form the symmetric-market sample. |
| `disclosed` | 2 | Step 1: dividend schedules and informed counts disclosed (seed 42). |
| `ladder1b` | 2 | Step 1b: profit objective, clue certainty, and persistent memo (seed 42). |
| `ladder2` | 4 | Step 2: current-period information-status announcement (A seeds 42, 45; B seeds 42, 44). |
| `ladder3` | 4 | Step 3: disclosure that the same traders always receive the clues (same seeds as step 2). |
| `rounds` | 6 | Market 4 with four, five, and six turns per trader, on the published and prior-redraw sequences. |

As in the paper's run inventory, run IDs use the prefix `m7` for market A and `m8` for market B. All outputs refer to the markets as A and B. Unless a table says otherwise, sessions use DeepSeek-V4-Flash at temperature 0.7 with reasoning enabled. `results/analysis/llm_run_inventory.csv` lists every session with its model, seed, realized states, and no-trade periods.

Model outputs are not deterministic. Re-running a scenario produces a new session, not a copy of the recorded one. Reproduction therefore starts from the recorded session outputs shipped here.

### Experiment 1 pilot

On 29 November 2026, 12 students traded Experiment 1 for 14 years at Southwestern University of Finance and Economics (ethics approval: CCBEF Research Ethics Committee, #2026SWA06). Two sessions of 12 LLM agents (DeepSeek-V4.1-Flash, seeds 20261201 and 20261202) traded the same market, the same pre-drawn states, and in every year the same insiders, seat by seat. The sessions were preregistered at AsPredicted (#327815) before any data were collected. The registered measures are computed as registered; `results/analysis/pilot_benchmark.csv` adds one that was not registered, the price position measured from each session's own no-information price.

`data/pilot/raw/` holds the three sessions' event logs and the human interviews; traders are identified by seat (S01–S12) throughout. The LLM logs are shipped unchanged, with every prompt, stated reasoning, belief, quote, and trade. The human market log is shipped without the nickname each student chose for the session; the interviews are shipped without the participant codes and without the items on age, gender, grade, major, courses, investing experience, past experiments, and the closing comment, which in a session of 12 students could identify a person. The ethics approval allows anonymous data only. `code/pilot/anonymize_raw.py` records exactly what was removed, and `data/pilot/raw/MANIFEST.csv` gives the SHA-256 of each shipped file and of the original it comes from. `data/pilot/*.csv` holds only what the analysis reads; `make pilot-data` rebuilds it from `data/pilot/raw/`.

### Raw simulation logs

Each session also wrote a JSONL event log with the complete agent record: every prompt, model response, stated reasoning, belief report, quote, and trade. The 51 logs total 3.6 GB, and several exceed GitHub's 100 MB file limit, so they are not included here.

- **Online viewer.** Part of this material can be browsed at <https://plott-demo.siruizou.com/>.
- **Complete logs.** The full raw logs, including all agent reasoning, are available from the author on request: <siruizou2005@gmail.com>.

`data/llm/raw_log_manifest.csv` lists each log's path, size, and SHA-256 hash, so any copy can be verified. The logs are needed only to rebuild `data/llm/llm_transactions.csv` or to recompute `metrics.json` with the engine. None of the reported results reads them directly.

## What is not in this package

- The raw JSONL agent logs (see [Raw simulation logs](#raw-simulation-logs)).
- From the Experiment 1 pilot: the students' nicknames, their answers on personal items, and the server's other logs (registration, browser activity, interviewer model calls), none of which the analysis uses (see [Experiment 1 pilot](#experiment-1-pilot)).
- The simulation engine itself, which is versioned in its own public repository at the commit cited above.
- The Plott and Sunder (1980, 1982) texts and page images, which remain the rights holders' property. The right panel of `results/figures/market4_periods78.pdf` reproduces part of working-paper Figure 10 for comparison. That figure is a static file with no generating script.

## References

Plott, Charles R., and Shyam Sunder. 1980. "Efficiency of Experimental Security Markets with Insider Information: An Application of Rational Expectations Models." Social Science Working Paper 331, California Institute of Technology.

Plott, Charles R., and Shyam Sunder. 1982. "Efficiency of Experimental Security Markets with Insider Information: An Application of Rational-Expectations Models." *Journal of Political Economy* 90 (4): 663–698.

## License

Code is released under the BSD 3-Clause License; data, results, and documentation under CC BY 4.0. See `LICENSE` for details and exclusions.
