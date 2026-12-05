"""Write the shipped raw logs of the Experiment 1 pilot from the server's original logs.

Run once by the author; replicators start from data/pilot/raw/, which this script writes:

    llm1_events.jsonl.gz, llm2_events.jsonl.gz   the two LLM sessions' event logs, unchanged
    human_events.jsonl.gz                        the human market's event log with the nicknames removed
    human_interview.jsonl.gz                     the interview turns, by seat, without the personal items
    human_interview_extract.json                 the structured reading of each interview, by seat
    MANIFEST.csv                                 each shipped file and the original it comes from

What is removed, and why. The ethics approval (CCBEF, #2026SWA06) allows anonymous data only.
  - Nicknames: the market log records the nickname each student chose for each seat
    (period_start.payload.labels); several could identify a student. Removed.
  - Participant codes: replaced by the seat (S01-S12), which the market log already uses.
  - Personal items of the interview: age, gender, grade, major, courses taken, investing
    experience, experiments taken part in, and the closing comment. In a session of 12 students
    these could identify a person, so every turn on them is removed, questions and answers alike.
  - Interviewer model calls (each prompt repeats the trader's record and the conversation so far)
    and absolute timestamps. Seconds from the start of the conversation are kept.
Everything else is kept as recorded: every quote, trade, refused action, and yearly forecast in
the market log, and every turn on strategies, the three price scenarios, the trade review, the
number of informed traders, the three CRT items, the risk task, and the two ratings of the interview.

Usage:
    python3 code/pilot/anonymize_raw.py --raw <directory>
where <directory> holds human/exp1-20261129-2-logs.zip and llm/llm_{1,2}/2026-11-29_132123.jsonl.
The human archive is read in memory; nothing is unpacked to disk.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "pilot" / "raw"
HUMAN_ZIP = "human/exp1-20261129-2-logs.zip"
PREFIX = "cydl3558_"
LLM = {"llm1": "llm/llm_1/2026-11-29_132123.jsonl", "llm2": "llm/llm_2/2026-11-29_132123.jsonl"}
PERSONAL = {"age", "gender", "grade", "major", "courses", "investing", "experiments", "comment"}
# Patterns that would suggest a student wrote something identifying; any hit stops the script.
SUSPECT = re.compile(r"\d{6,}|学号|电话|手机|微信|wechat|QQ|邮箱|@|我叫|我的名字|姓名", re.I)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def gz_write(path: Path, data: bytes) -> bytes:
    """Deterministic gzip: no file name or time stamp in the header."""
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buf, compresslevel=9, mtime=0) as g:
        g.write(data)
    path.write_bytes(buf.getvalue())
    return buf.getvalue()


def jsonl(rows: list[dict]) -> bytes:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8")


def strip_key(o, key: str):
    if isinstance(o, dict):
        return {k: strip_key(v, key) for k, v in o.items() if k != key}
    if isinstance(o, list):
        return [strip_key(v, key) for v in o]
    return o


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--raw", type=Path, required=True)
    raw = ap.parse_args().raw
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = []

    # LLM sessions: unchanged.
    for name, rel in LLM.items():
        data = (raw / rel).read_bytes()
        out = OUT / f"{name}_events.jsonl.gz"
        gz = gz_write(out, data)
        manifest.append(dict(file=out.name, bytes=len(gz), sha256=sha(gz), source=rel,
                             source_sha256=sha(data), changes="none"))

    z = zipfile.ZipFile(raw / HUMAN_ZIP)

    # Human market log: nicknames removed, nothing else changed.
    member = PREFIX + "g1/events.jsonl"
    src = z.read(member)
    events = [json.loads(line) for line in src.decode("utf-8").splitlines() if line.strip()]
    nicknames = {v for e in events if e["type"] == "period_start"
                 for v in e["payload"].get("labels", {}).values() if v}
    events = [strip_key(e, "labels") for e in events]
    data = jsonl(events)
    gz = gz_write(OUT / "human_events.jsonl.gz", data)
    manifest.append(dict(file="human_events.jsonl.gz", bytes=len(gz), sha256=sha(gz),
                         source=f"{HUMAN_ZIP}:{member}", source_sha256=sha(src),
                         changes="removed payload.labels (nicknames)"))

    # Interview: participant code -> seat, from each participant's structured reading.
    extracts, seat_of = {}, {}
    for info in z.infolist():
        if info.filename.startswith(PREFIX + "interview/extract/") and info.filename.endswith(".json"):
            code = info.filename.rsplit("/", 1)[1][:-5]
            x = json.loads(z.read(info))
            seat_of[code] = x["seat"]
            extracts[x["seat"]] = {"seat": x["seat"], "trader": x["trader"], "status": x["status"],
                                   "model": x["model"], "data": x["data"]}
    member = PREFIX + "interview/wire.jsonl"
    src = z.read(member)
    kept, dropped = [], 0
    for line in src.decode("utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("event") in ("model", "guide"):
            dropped += 1
            continue
        item = (r.get("label") or "").split(":")[0]
        if r.get("event") == "turn" and item in PERSONAL:
            dropped += 1
            continue
        r = {k: v for k, v in r.items() if k not in ("ts", "participant")}
        r = {"seat": seat_of[json.loads(line)["participant"]], **r}
        kept.append(r)
    kept.sort(key=lambda r: (r["seat"], r.get("seconds") or 0))
    data = jsonl(kept)
    gz = gz_write(OUT / "human_interview.jsonl.gz", data)
    manifest.append(dict(file="human_interview.jsonl.gz", bytes=len(gz), sha256=sha(gz),
                         source=f"{HUMAN_ZIP}:{member}", source_sha256=sha(src),
                         changes=f"participant code -> seat; removed {dropped} records "
                                 "(personal items, model calls, guides) and time stamps"))
    ex = json.dumps(dict(sorted(extracts.items())), ensure_ascii=False, indent=1).encode("utf-8") + b"\n"
    (OUT / "human_interview_extract.json").write_bytes(ex)
    manifest.append(dict(file="human_interview_extract.json", bytes=len(ex), sha256=sha(ex),
                         source=f"{HUMAN_ZIP}:{PREFIX}interview/extract/*.json", source_sha256="",
                         changes="participant code -> seat; removed model attempts and time stamps"))

    # Checks: no nickname, participant code, or suspect pattern in anything shipped from humans.
    human_text = (gzip.decompress((OUT / "human_events.jsonl.gz").read_bytes()).decode("utf-8")
                  + gzip.decompress((OUT / "human_interview.jsonl.gz").read_bytes()).decode("utf-8")
                  + ex.decode("utf-8"))
    leaks = [n for n in nicknames if len(n) >= 2 and n in human_text]
    leaks += [c for c in seat_of if c in human_text]
    student = [r["text"] for r in kept if r.get("role") in ("me", "draft") and r.get("text")]
    student += [json.dumps(x["data"], ensure_ascii=False) for x in extracts.values()]
    suspect = [m.group(0) for t in student for m in SUSPECT.finditer(t)]
    if leaks or suspect:
        raise SystemExit(f"identifying text found: {len(leaks)} names/codes, suspect patterns {suspect}")

    with open(OUT / "MANIFEST.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["file", "bytes", "sha256", "source", "source_sha256", "changes"],
                           lineterminator="\n")
        w.writeheader()
        w.writerows(manifest)
    for m in manifest:
        print(f"{m['file']:32s} {m['bytes']:>10,d} bytes  {m['changes']}")
    print(f"checks passed: no nickname or participant code; no suspect pattern in {len(student)} student texts")


if __name__ == "__main__":
    main()
