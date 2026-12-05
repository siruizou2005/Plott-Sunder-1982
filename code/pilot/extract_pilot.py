"""Optional stage: rebuild data/pilot/ from the raw logs of the Experiment 1 pilot.

The pilot (29 November 2026) has one human session and two LLM-agent sessions on the same
market, state sequence, and insiders. The raw logs are not shipped: the human server log
records the nickname each student chose, and the LLM logs (about 150 MB) hold every prompt and
reply. This script keeps only what the analysis needs, with traders identified by seat
(S01-S12) and nothing else, and writes:

    data/pilot/sessions.csv           one row per session: seed, model calls, failures, refused actions
    data/pilot/periods.csv            one row per session-year: state, information, insiders' seats
    data/pilot/trades.csv             one row per trade: year, order, time in the year, price, buyer, seller
    data/pilot/year_end.csv           one row per session-year-seat: type, clue card, certificates held
    data/pilot/beliefs.csv            one row per session-year-seat: last stated probability of each state
    data/pilot/raw_log_manifest.csv   size and SHA-256 of each raw log read

Usage:
    python3 code/pilot/extract_pilot.py --raw <directory>

where <directory> holds human/exp1-20261129-2-logs.zip and llm/llm_{1,2}/2026-11-29_132123.jsonl.
The human log is read from the zip archive in memory; nothing is unpacked to disk.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "pilot"

# (session, file under --raw, member inside the zip archive or None)
SESSIONS = [
    ("human", "human/exp1-20261129-2-logs.zip", "cydl3558_g1/events.jsonl"),
    ("llm1", "llm/llm_1/2026-11-29_132123.jsonl", None),
    ("llm2", "llm/llm_2/2026-11-29_132123.jsonl", None),
]


def read_log(raw: Path, rel: str, member: str | None) -> tuple[bytes, list[dict]]:
    path = raw / rel
    if member is None:
        data = path.read_bytes()
    else:
        with zipfile.ZipFile(path) as z:
            data = z.read(member)
    events = [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]
    return data, events


def write(name: str, fields: list[str], rows: list[dict]) -> None:
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True, help="directory with the raw pilot logs")
    raw = ap.parse_args().raw
    OUT.mkdir(parents=True, exist_ok=True)

    sessions, periods, trades, year_end, beliefs, manifest = [], [], [], [], [], []
    for name, rel, member in SESSIONS:
        data, events = read_log(raw, rel, member)
        manifest.append(dict(session=name, file=rel, member=member or "", bytes=len(data),
                             sha256=hashlib.sha256(data).hexdigest()))
        calls = api_errors = unparsed = refused = 0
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
                if p.get("api_error"):
                    api_errors += 1
                elif p.get("error"):
                    unparsed += 1
            elif t == "violation":
                refused += 1
        for (year, seat), post in sorted(last_view.items()):
            beliefs.append(dict(session=name, year=year, seat=seat, p_x=post.get("X"),
                                p_y=post.get("Y"), statements=n_views[(year, seat)]))
        sessions.append(dict(session=name, kind="human" if member else "llm", seed=seed,
                             model_calls=calls if not member else "",
                             api_failures=api_errors if not member else "",
                             unparsed_replies=unparsed if not member else "",
                             refused_actions=refused))

    write("sessions.csv", ["session", "kind", "seed", "model_calls", "api_failures",
                           "unparsed_replies", "refused_actions"], sessions)
    write("periods.csv", ["session", "year", "state", "info", "practice", "insiders"], periods)
    write("trades.csv", ["session", "year", "order", "round", "seconds", "price", "buyer", "seller"],
          trades)
    write("year_end.csv", ["session", "year", "seat", "type", "card", "certificates"], year_end)
    write("beliefs.csv", ["session", "year", "seat", "p_x", "p_y", "statements"], beliefs)
    write("raw_log_manifest.csv", ["session", "file", "member", "bytes", "sha256"], manifest)
    for f in ("sessions", "periods", "trades", "year_end", "beliefs"):
        n = sum(1 for _ in open(OUT / f"{f}.csv", encoding="utf-8")) - 1
        print(f"wrote data/pilot/{f}.csv ({n} rows)")


if __name__ == "__main__":
    main()
