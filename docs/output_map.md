# Output map

This file maps each exhibit and cited number in the paper to the program that produces it and the file that holds it. Exhibit numbers follow the December 2026 manuscript ("Do Prices Reveal What Insiders Know? A Reexamination of Plott and Sunder (1982)"); LaTeX labels are given so the map survives renumbering. All paths are relative to the repository root.

The paper calls an insider period *insider-selling* when the informed value P_RE lies below the prior value μ (every insider would sell at μ) and *insider-buying* when it lies above. The CSV files for the original experiment keep the side names `seller` (insider-selling) and `buyer` (insider-buying); `vbar` is μ. In the pilot, state X years are insider-buying and state Y years insider-selling.

Programs:

- **Stage 1**: `code/human/run_all.py`, which runs `load_trades.py`, `period_table.py`, `results.py`, and `fig1_identity.py`.
- **Stage 2**: `code/analyze.py`, which also calls `code/schematics.py` (design exhibits) and `code/noinfo_benchmark.py` (Section 4 and Appendix C).
- **Stage 3**: `code/pilot/analyze_pilot.py` (Section 6).

## Main text

| Exhibit | Label | Output file | Program | Numbers behind it |
|---|---|---|---|---|
| Table 1: the five original markets | `tab:markets` | `results/tables/market_summary.tex` | Stage 2 (`schematics.market_summary`) | `results/analysis/market_summary.csv` |
| Table 2: market 4 dividends, prior values, and price levels | `tab:market4` | `results/tables/market4_dividends.tex`, `market4_levels.tex` | Stage 2 (`schematics.market4_tables`) | parameters in `code/human/ps1982_params.py` |
| Table 3: the 61 periods by information condition and period type | `tab:ledger` | `results/tables/selection_ledger.tex` | Stage 2 (`selection_tables`) | `results/analysis/selection_ledger.csv`; classification in `results/human/identity.csv` |
| Figure 1: RE and PI differ only in insider-selling periods | `fig:selection` | `results/figures/selection_identity.png` | Stage 1 (`fig1_identity.py`) | `results/human/identity.csv` |
| Table 4: differences between insider-buying and insider-selling periods, markets 3–5 | `tab:design` | `results/tables/design_asymmetries.tex` | Stage 2 (`design_table`) | `results/analysis/design_asymmetries.csv` |
| Table 5: no-information and insider-selling-period prices | `tab:noinfo` | `results/tables/noinfo_downward.tex` | Stage 2 (`noinfo_benchmark`) | `results/analysis/noinfo_downward.csv` |
| Figure 2: no-information and insider-selling-period prices by market | `fig:noinfo` | `results/figures/noinfo_downward.pdf` | Stage 2 (`noinfo_benchmark`) | `results/analysis/noinfo_downward_periods.csv` |
| Figure 3: the price position D in market 4 | `fig:scale` | `results/figures/position_scale.pdf` | Stage 2 (`schematics.position_scale_figure`) | parameters only |
| Table 6: price positions at the opening, over the period, and at the close | `tab:human` | `results/tables/human_adjustment.tex` | Stage 2 (`human_analysis`) | `results/analysis/human_summary.csv`, `human_tests.csv`, `human_distribution.csv` |
| Figure 4: transaction prices within insider-selling and insider-buying periods | `fig:humanpaths` | `results/figures/human_paths.pdf` | Stage 2 (`human_analysis`) | `results/human/trades.csv` |
| Table 7: the pilot experiment: dividends, prior values, and price levels | `tab:pilot-design` | `results/tables/pilot_dividends.tex`, `pilot_levels.tex` | Stage 3 (`table_design`) | parameters in `code/pilot/analyze_pilot.py` |
| Figure 5: every trade in the three pilot sessions, by year | `fig:pilot-prices` | `results/figures/pilot_prices.pdf` | Stage 3 (`figure`) | `data/pilot/trades.csv` |
| Table 8: the three pilot sessions year by year | `tab:pilot-years` | `results/tables/pilot_years.tex` | Stage 3 (`table_years`) | `results/analysis/pilot_years.csv` |
| Table 9: other preregistered measures, means over the insider years | `tab:pilot-measures` | `results/tables/pilot_measures.tex` | Stage 3 (`table_measures`) | `results/analysis/pilot_summary.csv` |

## Appendices

| Exhibit | Label | Output file | Program | Numbers behind it |
|---|---|---|---|---|
| Table A1: market structure | `tab:app-market-structure` | `results/tables/appendix_market_structure.tex` | Stage 2 | `results/analysis/market_structures.csv` |
| Table A2: dividend schedules | `tab:app-dividends` | `results/tables/appendix_market_dividends.tex` | Stage 2 | `results/analysis/market_dividends.csv` |
| Table A3: prior values, informed values, PI predictions | `tab:app-benchmarks` | `results/tables/appendix_theory_benchmarks.tex` | Stage 2 | `results/analysis/theory_benchmarks_exact_signal.csv` |
| Table A4: market 1 clue-conditional benchmarks | `tab:app-market1` | `results/tables/appendix_market1_posterior.tex` | Stage 2 | `results/analysis/market1_posterior_benchmarks.csv` |
| Table B1: audit of the 987 transactions | `tab:app-human-validation` | `results/tables/appendix_human_validation.tex` | Stage 2 | `results/human/validation.csv`, `rounding_check.csv` |
| Table B2: the 27 main-sample periods | `tab:app-human-main` | `results/tables/appendix_human_main_periods.tex` | Stage 2 | `results/analysis/human_main_27_periods.csv` |
| Table B3: inconsistencies in the original | `tab:app-inconsistencies` | typed in the manuscript | none | data sources cited in the table |
| Figure B1: market 4, periods 7–8 | `fig:app-market4-offset` | `results/figures/market4_periods78.pdf` | static file | left panel: `data/human/plott_sunder_1982_prices.csv`; right panel: working-paper Figure 10 |
| Table C1: the 18 no-information periods | `tab:app-noinfo-periods` | `results/tables/appendix_noinfo_periods.tex` | Stage 2 (`noinfo_benchmark`) | `results/analysis/noinfo_downward_periods.csv` |
| Table C2: alternative definitions of the benchmark | `tab:app-noinfo-variants` | `results/tables/appendix_noinfo_variants.tex` | Stage 2 (`noinfo_benchmark`) | `results/analysis/noinfo_variants.csv` |
| Table C3: trade-level inference | `tab:app-noinfo-trades` | `results/tables/appendix_noinfo_trade_level.tex` | Stage 2 (`noinfo_benchmark`) | `results/analysis/noinfo_trade_level.csv` |
| Table D1: human results by market | `tab:app-human-market` | `results/tables/appendix_human_by_market.tex` | Stage 2 | `results/analysis/human_results_by_market.csv` |
| Table D2: human inference and sample robustness | `tab:app-human-robustness` | `results/tables/appendix_human_robustness.tex` | Stage 1 (`results.py`), typeset by Stage 2 | `results/human/robustness.csv` |
| Table D3: markets 3–5, 1–2, and all five | `tab:app-human-five` | `results/tables/appendix_human_five_markets.tex` | Stage 2 (`human_appendix_d`) | `results/analysis/human_five_markets.csv` |
| Table D4: price position D and closeness A | `tab:app-human-closeness` | `results/tables/appendix_human_closeness.tex` | Stage 2 (`human_appendix_d`) | `results/analysis/human_closeness.csv` |
| Table D5: distances from the no-information price | `tab:app-human-noinfo-distance` | `results/tables/appendix_human_noinfo_distance.tex` | Stage 2 (`human_appendix_d`) | `results/analysis/human_noinfo_distance.csv` |
| Table D6: familiar states | `tab:app-human-familiar` | `results/tables/appendix_human_familiar.tex` | Stage 2 (`human_appendix_d`) | `results/human/established.csv`; opening window in `results/analysis/human_opening_window.csv` |
| Table E1: the human and LLM sessions of the pilot | `tab:app-pilot-sessions` | typed in the manuscript | none | session settings in `data/pilot/raw/llm*_events.jsonl.gz` (`session_start`); the preregistration |
| Prompts E1–E2 and the interview questions in Appendix E | `app:pilot-prompts`, `app:pilot-human` | quoted in the manuscript (Chinese originals in the Chinese version) | none | `data/pilot/raw/llm1_events.jsonl.gz` (`model_turn`: `system`, `user`, `completion`); `data/pilot/raw/human_interview.jsonl.gz` |

## Numbers cited in the text

| Where | Statement | File and field |
|---|---|---|
| Section 2.1 | 61 periods: 18 no-information, 7 all-informed, 36 insider | `results/analysis/selection_ledger.csv` |
| Section 3.2, (A4) | One trader's cash buys 25 certificates at 400 francs | `results/human/endowment_capacity.csv` |
| Section 3.2 | 17 insider-selling and 19 insider-buying insider periods; RE and PI differ exactly in the insider-selling periods | `results/human/identity.csv` (`side`, `predictions_differ`); `analysis_summary.json` (`human.selection_crosstab`) |
| Section 3.3 | Distances, insiders buying minus selling at μ, uninformed traders able to trade at P_RE | `results/analysis/design_asymmetries.csv` |
| Section 4.2 | No-information prices 263.7, 257.2, 225.8, 162.6, 170.7; insider-selling means 289.5, 287.2, 171.4, 164.0, 177.0; Welch and rank-sum p-values | `results/analysis/noinfo_downward.csv` |
| Section 4.2 | Market 1 mean prices from 239 (period 1) to 347 (period 11); market 2 period 9 at 230–240 in its second half | `results/human/period_table.csv` (`p_mean`); `data/human/plott_sunder_1982_prices.csv` |
| Section 4.1, Appendix C.1 | Market 4 period 1: six of eight trades at 500–1,500 francs; mean 784 | `analysis_summary.json` (`noinfo_benchmark.market4_period1_prices`); `results/analysis/noinfo_downward_periods.csv` |
| Section 5.1 footnote, Appendix B.1 | 60 of 61 periods reproduce the printed mean within one franc; market 1's no-information price changes by about 1 franc with the printed 269 for period 2 (263.7 against 264.9, in Appendix B.1) | `analysis_summary.json` (`noinfo_benchmark.market1_p0_with_printed_period2`) |
| Section 5.2 | Insider-buying opening −82.5 francs, D₁ 0.30, 14/14 below P_RE, 4 with D₁ < 0; insider-selling opening −3.1 signed and 15.4 absolute; 8 below, 2 at, 3 above | `results/analysis/human_summary.csv`, `human_distribution.csv`; D₁ < 0 from `human_main_27_periods.csv` |
| Section 5.2 | Change 70.8 (median 59) insider-buying and −2.3 (median 0) insider-selling; 11 rise and 3 unchanged | `results/analysis/human_summary.csv`, `human_distribution.csv` |
| Section 5.2 | Closing −11.7 and −5.4 francs (p = 0.186), medians −5; D_T 0.89 and 1.15 (p < 0.001); 13/14 insider-buying close below | `results/analysis/human_tests.csv` (`dev_francs_last`, `D_last`), `human_distribution.csv` |
| Section 5.2 | Familiar states: D₁ 0.99 (7 insider-selling) and 0.72 (6 insider-buying); insider-buying below 1 (p = 0.017); difference p = 0.28 | `results/human/established.csv`, rows `k>=3` |
| Section 5.2, Appendix D.3 | All five markets: insider-buying opening −68.7 francs; markets 1–2 insider-buying change 6.0 | `results/analysis/human_five_markets.csv` |
| Section 6.1 | Insider years: four X years (6, 8, 9, 11) and five Y years (5, 7, 10, 12, 13); the same seats hold clue cards in all three sessions | `data/pilot/periods.csv` (`state`, `info`, `insiders`) |
| Section 6.1 | The two LLM sessions made 5,240 and 5,521 model calls, none of which failed | `data/pilot/sessions.csv` (`model_calls`, `api_failures`) |
| Section 6.2 | Medians without clues: humans 300 in years 2–4 and 418 in year 14; LLM 380–396 in years 2–4, 375 and 350 in year 14 | `results/analysis/pilot_years.csv` (`median_price`) |
| Section 6.2 | X years: human medians 460, 450, 495, 470, mean D 0.43; LLM mean D 0.24 and 0.26 | `results/analysis/pilot_years.csv`; `pilot_summary.csv` (`D`) |
| Section 6.2 | Measured from the human no-information price of 300: D⁰ 0.65 in X years against 0.69 for PI; years 5 and 7 at D = 0.63 from μ and 0 from 300 | `results/analysis/pilot_benchmark.csv` (`D_registered`, `D_from_noinfo`, `pi_from_noinfo`) |
| Section 6.2 | Y years: human medians 300 (years 5, 7) and 400 (years 10, 12, 13); LLM 350–395, and 300 and 250 in year 13 | `results/analysis/pilot_years.csv` (`median_price`) |
| Section 6.3 | X years: Type I (RE holders) 11.5 and Type II insiders (PI holders) 9.0 of 24 certificates for humans; LLM PI holders 16.8 and 16.0; Y years about 16 with Type I in all three sessions | `results/analysis/pilot_summary.csv` (`re_holders`, `pi_holders`) |
| Section 6.3 | Blank-card probability of the true state: humans 0.74 (X) and 0.42 (Y); LLM 0.64 and 0.65 (X), 0.41 (Y) | `results/analysis/pilot_summary.csv` (`p_true_blank`) |
| Section 6.3 | Interviews: all eight Type II and III traders with an X card cap their buying limit at their own dividend; no Type I trader with a blank card would pay 560, highest limit 500; scenario medians 66, 90, and 15 percent | `results/analysis/pilot_interview.csv` |
| Appendix E.2 | Calls per session: 504 turns; 4,094 and 4,295 quote answers; 474 and 554 trade notes; 168 year-end notes | `data/pilot/sessions.csv` (`turn_calls`, `quote_calls`, `trade_note_calls`, `year_note_calls`) |
| Appendix E.4 | Refused actions: 72 (human), 0 and 1 (LLM); no failed model calls | `data/pilot/sessions.csv` (`refused_actions`, `api_failures`) |
| Section 6.3 | SD of D over the nine insider years 0.27, 0.19, 0.28; LLM1 minus LLM2 −0.02 on average (SD 0.19) | `results/analysis/pilot_variance.csv` |
| Appendix C | Variants, trade-level p-values, opening and closing versions | `results/analysis/noinfo_variants.csv`, `noinfo_trade_level.csv` |
| Appendix D.4 | Opening gap 0.79 in D and 0.29 in A | `results/analysis/human_closeness.csv` |
| Appendix D.5 | From the no-information price, insider-buying D⁰₁ 0.33–0.71 and D⁰_T 0.83–0.99 | `results/analysis/human_noinfo_distance.csv` |
| Appendix D.6 | First-tenth medians −5 (insider-selling) and −65 (insider-buying) francs | `results/analysis/human_opening_window.csv` (`F_median`) |

## Other generated files

- `results/human/trades.csv`: every transcribed transaction, joined to its market, period, realized state, information condition, μ (`vbar`), RE and PI benchmarks, side, and the index D.
- `results/human/period_table.csv`: one row per period (61 rows), with benchmarks, first, mean, and last prices, D₁, D̄, D_T, and within-period path measures.
- `results/analysis/analysis_summary.json`: headline counts and notes printed at the end of Stage 2.
