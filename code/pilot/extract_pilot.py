"""Rebuild data/pilot/*.csv from the pilot's raw logs in data/pilot/raw/.

The pilot (29 November 2026) has one human session and two LLM-agent sessions on the same
market, state sequence, and insiders. Their event logs are shipped in data/pilot/raw/ (the human
log without the students' nicknames; see code/pilot/anonymize_raw.py). This script keeps only
what the analysis needs, with traders identified by seat (S01-S12), and writes:

    data/pilot/sessions.csv           one row per session: seed, model calls by kind, failures, refused actions
    data/pilot/periods.csv            one row per session-year: state, information, insiders' seats
    data/pilot/trades.csv             one row per trade: year, order, time in the year, price, buyer, seller
    data/pilot/year_end.csv           one row per session-year-seat: type, clue card, certificates held
    data/pilot/beliefs.csv            one row per session-year-seat: last stated probability of each state

Usage:
    python3 code/pilot/extract_pilot.py [--raw data/pilot/raw]
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "pilot"

SESSIONS = ["human", "llm1", "llm2"]


def read_log(raw: Path, name: str) -> list[dict]:
    data = gzip.decompress((raw / f"{name}_events.jsonl.gz").read_bytes())
    return [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]


def write(name: str, fields: list[str], rows: list[dict]) -> None:
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, default=ROOT / "data" / "pilot" / "raw",
                    help="directory with the shipped raw pilot logs")
    raw = ap.parse_args().raw
    OUT.mkdir(parents=True, exist_ok=True)

    sessions, periods, trades, year_end, beliefs = [], [], [], [], []
    for name in SESSIONS:
        events = read_log(raw, name)
        human = name == "human"
        calls = api_errors = unparsed = refused = 0
        purposes: dict[str, int] = {}
        seed = None
        cards: dict[int, dict] = {}
        seq: dict[int, int] = {}
        last_view: dict[tuple[int, str], dict] = {}
        n_views: dict[tuple[int, str], int] = {}
        for e in events:
            t, p, year = e["type"], e.get("payload", {}), e.get("period")
            if t == "session_start":
                seed = p.get("seed")
            elif t == "period_start":
                cards[year] = p["cards"]
                periods.append(dict(session=name, year=year, state=p["state"], info=p["info"],
                                    practice=int(year == 1),
                                    insiders=";".join(s for s in sorted(p["cards"]) if p["cards"][s])))
            elif t == "trade":
                seq[year] = seq.get(year, 0) + 1
                trades.append(dict(session=name, year=year, order=seq[year], round=e.get("round"),
                                   seconds=p.get("t", ""), price=p["price"],
                                   buyer=p["buyer"], seller=p["seller"]))
            elif t == "agent_view" and "posterior" in p:
                key = (year, e["seat"])
                last_view[key] = p["posterior"]          # the last statement in the year counts
                n_views[key] = n_views.get(key, 0) + 1
            elif t == "period_end":
                for seat, r in sorted(p["results"].items()):
                    year_end.append(dict(session=name, year=year, seat=seat, type=r["type"],
                                         card=cards[year].get(seat) or "", certificates=r["certs"]))
            elif t == "model_turn":
                calls += 1
                purposes[p.get("purpose")] = purposes.get(p.get("purpose"), 0) + 1
                if p.get("api_error"):
                    api_errors += 1
                elif p.get("error"):
                    unparsed += 1
            elif t == "violation":
                refused += 1
        for (year, seat), post in sorted(last_view.items()):
            beliefs.append(dict(session=name, year=year, seat=seat, p_x=post.get("X"),
                                p_y=post.get("Y"), statements=n_views[(year, seat)]))
        sessions.append(dict(session=name, kind="human" if human else "llm", seed=seed,
                             model_calls="" if human else calls,
                             turn_calls="" if human else purposes.get("turn", 0),
                             quote_calls="" if human else purposes.get("broadcast", 0),
                             trade_note_calls="" if human else purposes.get("trade_feedback", 0),
                             year_note_calls="" if human else purposes.get("period_end", 0),
                             api_failures="" if human else api_errors,
                             unparsed_replies="" if human else unparsed,
                             refused_actions=refused))

    write("sessions.csv", ["session", "kind", "seed", "model_calls", "turn_calls", "quote_calls",
                           "trade_note_calls", "year_note_calls", "api_failures",
                           "unparsed_replies", "refused_actions"], sessions)
    write("periods.csv", ["session", "year", "state", "info", "practice", "insiders"], periods)
    write("trades.csv", ["session", "year", "order", "round", "seconds", "price", "buyer", "seller"],
          trades)
    write("year_end.csv", ["session", "year", "seat", "type", "card", "certificates"], year_end)
    write("beliefs.csv", ["session", "year", "seat", "p_x", "p_y", "statements"], beliefs)
    for f in ("sessions", "periods", "trades", "year_end", "beliefs"):
        n = sum(1 for _ in open(OUT / f"{f}.csv", encoding="utf-8")) - 1
        print(f"wrote data/pilot/{f}.csv ({n} rows)")


if __name__ == "__main__":
    main()
