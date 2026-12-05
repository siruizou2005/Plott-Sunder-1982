.PHONY: all human analysis pilot pilot-data pilot-raw transactions clean

PYTHON ?= python3
# Directory holding the raw JSONL logs of the simulation runs (only for `make transactions`).
RUNS ?= ../Plott-Sunder-1982-LLM/runs
# The server's original pilot logs (only for `make pilot-raw`, which the author runs once).
PILOT_RAW ?= ../analysis/data/raw/exp1_pilot_20261129

export MPLBACKEND := Agg
export OPENBLAS_NUM_THREADS := 1
export VECLIB_MAXIMUM_THREADS := 1

all: human analysis pilot

# Stage 1: Appendix B transcription -> human period data, Table 1 ledger, Figure 1.
human:
	$(PYTHON) code/human/run_all.py

# Stage 2: every table and figure in the paper, plus CSV summaries.
analysis: human
	$(PYTHON) code/analyze.py

# Stage 3: the Experiment 1 pilot (one human and two LLM sessions): tables, figure, CSV summaries.
pilot:
	$(PYTHON) code/pilot/analyze_pilot.py

# Optional: rebuild data/pilot/*.csv from the shipped raw logs in data/pilot/raw/.
pilot-data:
	$(PYTHON) code/pilot/extract_pilot.py

# Author only: write data/pilot/raw/ from the server's original logs (removes nicknames and personal items).
pilot-raw:
	$(PYTHON) code/pilot/anonymize_raw.py --raw $(PILOT_RAW)

# Optional stage 0: rebuild data/llm/llm_transactions.csv from the raw JSONL logs.
transactions:
	$(PYTHON) code/extract_llm_transactions.py --runs $(RUNS)

# Remove generated outputs. market4_periods78.pdf is a static figure and is kept.
clean:
	rm -rf results/human results/analysis results/tables
	find results/figures -type f ! -name market4_periods78.pdf -delete
