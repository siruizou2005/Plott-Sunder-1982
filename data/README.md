# Data codebook

All prices are in experimental francs. `human/` holds the original Plott and Sunder (1982) markets 1–5, and `pilot/` the pilot experiment of Section 6.

## `human/plott_sunder_1982_prices.csv`

987 transactions in 61 periods across markets 1–5, transcribed from Appendix B, "Bids, Offers, Prices" (typescript pp. 81–97), of Plott and Sunder (1980), Caltech Social Science Working Paper 331. The working paper is the pre-publication version of Plott and Sunder (1982, *JPE* 90(4): 663–698).

| Column | Description |
|---|---|
| `market` | Market number, 1–5. |
| `period` | Trading period ("YEAR" in the appendix): 1–11, 1–11, 1–12, 1–14, and 1–13 in markets 1–5. |
| `txn` | Transaction number within the period, in the order the appendix lists it. |
| `price` | Transaction price. |
| `wp_page` | Working-paper typescript page on which the period's listing begins. |
| `printed_period_avg` | Average price printed under the period's panel in working-paper Figures 7–11 (published Figures 2–6). |
| `recon_period_avg` | Mean of the transcribed prices in the period. |
| `period_validated` | `yes` when `recon_period_avg` reproduces `printed_period_avg` to within one franc; `NO` otherwise. |

**Transcription.** The 17 appendix pages were rendered at 400 dpi, cut into their 65 printed columns, and read by hand. No character in the file comes from automated recognition. A row is a transaction only when the appendix gives a buyer, a seller, and a numeric price. Standing bids and offers that never traded are excluded. The appendix also identifies the buyer and seller in each trade; these identifiers were not transcribed.

**Validation.** 60 of 61 periods reproduce the printed average to within one franc. In 58 of them the printed integer is exactly the rounded transcribed mean (`results/human/rounding_check.csv`). The exception is market 1, period 2 (typescript pp. 81–82, 14 rows flagged `NO`). The appendix lists 14 trades: 250, 255, 265, 260, 255, 260, 260, 275, 275, 275, 260, 275, 270, 260. They sum to 3,695 and average 263.93, against a printed 269. Reaching 269 would require a sum of 3,766, so a single missing trade would have to be at 340 francs, far outside the panel's plotted range. The neighbouring periods match (239.41 against 239, and 271.79 against 272). Either the appendix omits a trade or the printed average is wrong. The period has no insiders and enters no comparison in the paper.

## `pilot/`

The pilot experiment of 29 November 2026: one human session (`human`) and two LLM sessions (`llm1`, seed 20261201; `llm2`, seed 20261202). The CSV files are built by `code/pilot/extract_pilot.py` from the event logs in `raw/`. Traders are identified by seat, `S01`–`S04` Type I, `S05`–`S08` Type II, `S09`–`S12` Type III; in every year seat *i* has the same type and clue card in all three sessions. Years run from 1 to 14; year 1 is an unpaid practice year.

| File | One row per | Columns |
|---|---|---|
| `sessions.csv` | session | `kind` (human or llm); `seed` (the human session's seed draws each year's insiders); `model_calls`, and by kind `turn_calls` (turns), `quote_calls` (answers to another agent's quote), `trade_note_calls` and `year_note_calls` (notes after a trade and at the end of a year), `api_failures`, `unparsed_replies` (LLM only); `refused_actions` (actions the server refused) |
| `periods.csv` | session-year | `state` (X or Y); `info` (`none` or `insider`); `practice`; `insiders` (seats holding a card, `;`-separated) |
| `trades.csv` | trade | `order` within the year; `round` (LLM turn round; 0 for humans); `seconds` from the opening of the 5-minute year (humans only); `price` in francs; `buyer`, `seller` seats |
| `year_end.csv` | session-year-seat | `type`; `card` (the state named on the card, blank if none); `certificates` held at the end of the year |
| `beliefs.csv` | session-year-seat | `p_x`, `p_y`: the last stated probability of each state in the year (humans: the yearly forecast, made after trading and before the state is announced; LLM agents: the posterior stated on their last turn); `statements` |

`raw/` holds the logs, one JSON object per line, gzipped:

| File | Contents |
|---|---|
| `llm1_events.jsonl.gz`, `llm2_events.jsonl.gz` | The LLM sessions' event logs, unchanged: session settings, every turn's prompt, reasoning, and reply (`model_turn`), stated beliefs and reservation prices (`agent_view`), quotes, trades, year-end results |
| `human_events.jsonl.gz` | The human market's event log without `payload.labels` (nicknames): every quote and acceptance (`action`), trade, refused action (`violation`), yearly forecast (`agent_view`, `basis` = `forecast`), year-end results |
| `human_interview.jsonl.gz` | The post-market interview, one record per turn: `seat`, `role` (`ai` interviewer, `card` scenario card, `me` student, `draft` unsent text at time-out), `label` (part and item), `source`, `text`, `seconds` and `elapsed` from the start of the conversation. Turns on personal items (age, gender, grade, major, courses, investing, past experiments, closing comment) are removed |
| `human_interview_extract.json` | Each interview read into structured data after the session (strategies by card, the three price scenarios, the trade review, the number of informed traders), each item with the student's own words, keyed by seat |
| `MANIFEST.csv` | Each file, the original it comes from, and what was changed |

