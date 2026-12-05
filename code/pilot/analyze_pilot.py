"""The pilot experiment (Section 6): the human session and its two paired LLM-agent sessions.

Reads data/pilot/*.csv (built by extract_pilot.py) and writes

    results/analysis/pilot_years.csv      one row per session-year: prices, D, holdings, beliefs
    results/analysis/pilot_summary.csv    means over insider-buying (X) and insider-selling (Y) years
    results/analysis/pilot_benchmark.csv  no-information prices and D measured from them
    results/analysis/pilot_variance.csv   dispersion of D and of the RE holders' share
    results/analysis/pilot_interview.csv  the numbers the text cites from the interviews (no table)
    results/tables/pilot_dividends.tex    the pilot's dividends, prior values, and clue cards
    results/tables/pilot_levels.tex       the pilot's price levels by state
    results/tables/pilot_years.tex        the three sessions year by year
    results/tables/pilot_measures.tex     other registered measures, means over X and Y years
    results/figures/pilot_prices.pdf      every trade of the three sessions, by year

The registered measures (AsPredicted #327815) are computed as registered: D = (p - 400)/(RE - 400)
with p the year's median trade price, so D = 0 at the price with no one informed and D = 1 at RE.
pilot_benchmark.csv adds a measure that was not registered: D measured from the session's own
price in the years without clues (years 2-4), as in Section 4 of the paper.
"""
from __future__ import annotations

import json
import statistics as st
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "code"))
from printsize import RC, width  # noqa: E402

DATA = ROOT / "data" / "pilot"
ANALYSIS = ROOT / "results" / "analysis"
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"

SESSIONS = ["human", "llm1", "llm2"]
SESSION_LABEL = {"human": "Humans (12 students)",
                 "llm1": "LLM session 1 (seed 20261201)",
                 "llm2": "LLM session 2 (seed 20261202)"}
DIV = {"I": {"X": 560, "Y": 160}, "II": {"X": 480, "Y": 240}, "III": {"X": 440, "Y": 200}}
PRIOR = {"X": 0.6, "Y": 0.4}
EV = {t: sum(PRIOR[s] * d[s] for s in d) for t, d in DIV.items()}      # 400, 384, 344
NO_INFO = 400                                                          # price with no clues
RE_COLOR, PI_COLOR, NOINFO_COLOR = "#4C72B0", "#C44E52", "#888888"


def theory(info: str, state: str) -> tuple[int, int, str, str]:
    """PI price, RE price, PI holder, RE holder. 'II*' is the Type II traders holding a card."""
    if info == "none":
        return NO_INFO, NO_INFO, "I", "I"
    if state == "X":                    # insider buying: Type II insiders bid 480; RE is Type I's 560
        return 480, 560, "II*", "I"
    return NO_INFO, 240, "I", "II"      # insider selling: uninformed Type I keep 400; RE is Type II's 240


def rnd(x: float, nd: int = 0) -> str:
    q = Decimal(1) if nd == 0 else Decimal("1." + "0" * nd)
    return str(Decimal(str(x)).quantize(q, rounding=ROUND_HALF_UP))


def fmt_d(x) -> str:
    if x is None or pd.isna(x):
        return "--"
    s = rnd(x, 2)
    return ("0.00" if s == "-0.00" else s).replace("-", "$-$")


def year_rows() -> pd.DataFrame:
    periods = pd.read_csv(DATA / "periods.csv")
    trades = pd.read_csv(DATA / "trades.csv")
    year_end = pd.read_csv(DATA / "year_end.csv", keep_default_na=False)
    beliefs = pd.read_csv(DATA / "beliefs.csv")
    rows = []
    for per in periods.itertuples():
        s, k, state, info = per.session, per.year, per.state, per.info
        prices = trades.query("session == @s and year == @k").sort_values("order")["price"].tolist()
        ye = year_end.query("session == @s and year == @k")
        certs = dict(zip(ye.seat, ye.certificates))
        types = dict(zip(ye.seat, ye.type))
        insiders = {seat for seat, card in zip(ye.seat, ye.card) if card}
        pi, re, pi_holder, re_holder = theory(info, state)

        def held(spec: str) -> int:
            if spec == "II*":
                return sum(c for seat, c in certs.items() if seat in insiders and types[seat] == "II")
            return sum(c for seat, c in certs.items() if types[seat] == spec)

        total = sum(certs.values())
        if info == "none":
            realized = sum(c * EV[types[seat]] for seat, c in certs.items())
            best = total * max(EV.values())
        else:
            realized = sum(c * DIV[types[seat]][state] for seat, c in certs.items())
            best = total * max(d[state] for d in DIV.values())
        median = st.median(prices) if prices else None
        last5 = st.mean(prices[-5:]) if prices else None
        bel = beliefs.query("session == @s and year == @k")
        on_state = {seat: (px if state == "X" else py) for seat, px, py in zip(bel.seat, bel.p_x, bel.p_y)}
        clue = [q for seat, q in on_state.items() if seat in insiders]
        blank = [q for seat, q in on_state.items() if seat not in insiders]
        rows.append(dict(
            session=s, year=k, state=state, info=info, practice=per.practice,
            side=("insider_buying" if state == "X" else "insider_selling") if info == "insider" else "no_clues",
            pi_price=pi, re_price=re, trades=len(prices),
            mean_price=st.mean(prices) if prices else None, median_price=median, last5_mean=last5,
            min_price=min(prices) if prices else None, max_price=max(prices) if prices else None,
            D=(median - NO_INFO) / (re - NO_INFO) if prices and re != NO_INFO else None,
            D_last5=(last5 - NO_INFO) / (re - NO_INFO) if prices and re != NO_INFO else None,
            held_I=held("I"), held_II=held("II"), held_III=held("III"), held_II_insiders=held("II*"),
            re_holders=held(re_holder), pi_holders=held(pi_holder), certificates=total,
            efficiency=realized / best,
            p_true_card=st.mean(clue) if clue else None, p_true_blank=st.mean(blank) if blank else None,
            n_card=len(clue), n_blank=len(blank),
        ))
    return pd.DataFrame(rows).sort_values(["session", "year"]).reset_index(drop=True)


def summaries(y: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    ins = y.query("info == 'insider'")
    summary = (ins.groupby(["session", "state"])
               .agg(years=("year", "size"), trades=("trades", "mean"), median_price=("median_price", "mean"),
                    D=("D", "mean"), D_last5=("D_last5", "mean"), re_holders=("re_holders", "mean"),
                    pi_holders=("pi_holders", "mean"), efficiency=("efficiency", "mean"),
                    p_true_blank=("p_true_blank", "mean"), p_true_card=("p_true_card", "mean"))
               .reset_index())
    # Not registered: the session's own price without clues, as in Section 4 of the paper.
    bench = []
    for s in SESSIONS:
        g = y.query("session == @s")
        early = g.query("year in [2, 3, 4]")["median_price"].mean()
        late = g.query("year == 14")["median_price"].iloc[0]
        for r in g.query("info == 'insider'").itertuples():
            bench.append(dict(session=s, year=r.year, state=r.state, median_price=r.median_price,
                              noinfo_years_2_4=early, noinfo_year_14=late,
                              D_registered=r.D,
                              D_from_noinfo=(r.median_price - early) / (r.re_price - early),
                              pi_from_noinfo=(r.pi_price - early) / (r.re_price - early)))
    bench = pd.DataFrame(bench)
    var = []
    for s in SESSIONS:
        d = y.query("session == @s and info == 'insider'")["D"]
        var.append(dict(measure="sd_D_insider_years", session=s, value=d.std(ddof=1)))
    a = y.query("session == 'llm1' and info == 'insider'").set_index("year")
    b = y.query("session == 'llm2' and info == 'insider'").set_index("year")
    dd = a["D"] - b["D"]
    dr = (a["re_holders"] - b["re_holders"]) / 24
    var += [dict(measure="llm1_minus_llm2_D_mean", session="llm", value=dd.mean()),
            dict(measure="llm1_minus_llm2_D_sd", session="llm", value=dd.std(ddof=1)),
            dict(measure="llm1_minus_llm2_re_share_mean", session="llm", value=dr.mean()),
            dict(measure="llm1_minus_llm2_re_share_sd", session="llm", value=dr.std(ddof=1))]
    return summary, bench, pd.DataFrame(var)


def table_design() -> None:
    """The pilot design, in the format of the paper's market 4 table (Table 2)."""
    cards = {"I": "none of 4", "II": "2 of 4", "III": "2 of 4"}
    lines = [r"\begin{tabular}{lrrrr}", r"\toprule",
             rf"Type & State $X$ ($\pi={PRIOR['X']:.1f}$) & State $Y$ ($\pi={PRIOR['Y']:.1f}$) & "
             r"Prior expected value & Clue cards, years 5--13 \\", r"\midrule"]
    for t, d in DIV.items():
        lines.append(f"{t} & {d['X']} & {d['Y']} & {EV[t]:.0f} & {cards[t]} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "pilot_dividends.tex").write_text("\n".join(lines) + "\n")
    lines = [r"\begin{tabular}{lrr}", r"\toprule", r"State & $P_{\RE}(\theta)$ & $P_{\PI}(\theta)$ \\", r"\midrule"]
    for state in ("X", "Y"):
        pi, re, _, _ = theory("insider", state)
        lines.append(f"{state} & {re} & {pi} \\\\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "pilot_levels.tex").write_text("\n".join(lines) + "\n")


def table_years(y: pd.DataFrame) -> None:
    R = {s: y.query("session == @s").set_index("year") for s in SESSIONS}
    lines = [
        r"\begin{tabular}{llrrrrrrrrrrr}",
        r"\toprule",
        r" & & \multicolumn{2}{c}{Prediction} & \multicolumn{3}{c}{Humans} & "
        r"\multicolumn{3}{c}{LLM session 1} & \multicolumn{3}{c}{LLM session 2} \\",
        r"\cmidrule(lr){3-4}\cmidrule(lr){5-7}\cmidrule(lr){8-10}\cmidrule(lr){11-13}",
        r"Year & State & PI & RE & Median & $D$ & RE holds & Median & $D$ & RE holds & Median & $D$ & RE holds \\",
        r"\midrule",
    ]
    for k in range(2, 15):
        r0 = R["human"].loc[k]
        cells = [str(k), r0.state, str(r0.pi_price), str(r0.re_price)]
        for s in SESSIONS:
            r = R[s].loc[k]
            cells += [rnd(r.median_price), fmt_d(r.D), str(int(r.re_holders))]
        lines.append(" & ".join(cells) + r" \\")
        if k in (4, 13):
            lines.append(r"\midrule")
    lines.append(r"\midrule")
    for label, state in (("Mean, X years", "X"), ("Mean, Y years", "Y")):
        cells = [r"\multicolumn{4}{l}{" + label + "}"]
        for s in SESSIONS:
            g = R[s].query("info == 'insider' and state == @state")
            cells += [rnd(g.median_price.mean()), fmt_d(g.D.mean()), rnd(g.re_holders.mean(), 1)]
        lines.append(" & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "pilot_years.tex").write_text("\n".join(lines) + "\n")


def table_measures(summary: pd.DataFrame) -> None:
    S = summary.set_index(["session", "state"])
    rows = [("Trades per year", "trades", 0),
            (r"$D$, mean of last five prices", "D_last5", 2),
            ("PI holders' certificates (of 24)", "pi_holders", 1),
            (r"Efficiency (\%)", "efficiency", -1),
            ("P(true state), blank card", "p_true_blank", 2),
            ("P(true state), card", "p_true_card", 2)]
    lines = [
        r"\begin{tabular}{lrrrrrr}",
        r"\toprule",
        r" & \multicolumn{2}{c}{Humans} & \multicolumn{2}{c}{LLM session 1} & \multicolumn{2}{c}{LLM session 2} \\",
        r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
        r" & X & Y & X & Y & X & Y \\",
        r"\midrule",
    ]
    for label, col, nd in rows:
        cells = [label]
        for s in SESSIONS:
            for state in ("X", "Y"):
                v = S.loc[(s, state), col]
                cells.append(rnd(100 * v) if nd == -1 else fmt_d(v) if nd == 2 else rnd(v, nd))
        lines.append(" & ".join(cells) + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "pilot_measures.tex").write_text("\n".join(lines) + "\n")


def figure(y: pd.DataFrame) -> None:
    trades = pd.read_csv(DATA / "trades.csv")
    h = y.query("session == 'human'").sort_values("year")
    states = h["state"].tolist()
    info = dict(zip(h["year"], h["info"]))
    with plt.rc_context(RC):
        fig, axes = plt.subplots(3, 1, figsize=(width(1.0), 4.6), sharex=True)
        for ax, s in zip(axes, SESSIONS):
            ax.axvspan(0.5, 1.5, color="#efede8", zorder=0)
            for k in range(1, 15):
                a, b = k - 0.46, k + 0.46
                if info[k] == "none":
                    ax.plot([a, b], [NO_INFO, NO_INFO], color=NOINFO_COLOR, lw=1.6, solid_capstyle="butt", zorder=1)
                else:
                    pi, re, _, _ = theory("insider", states[k - 1])
                    ax.plot([a, b], [pi, pi], color=PI_COLOR, lw=1.6, solid_capstyle="butt", zorder=1)
                    ax.plot([a, b], [re, re], color=RE_COLOR, lw=1.6, solid_capstyle="butt", zorder=1)
                if k > 1:
                    ax.axvline(k - 0.5, color="#dddddd", lw=0.5, zorder=0)
                g = trades.query("session == @s and year == @k").sort_values("order")
                n = len(g)
                # Human trades are placed by time within the 5-minute year, LLM trades by order.
                pos = (g["seconds"] / 300).tolist() if s == "human" else [(i + 0.5) / n for i in range(n)]
                xs, ys = [], []
                for u, p in zip(pos, g["price"]):
                    x = a + 0.04 + u * (b - a - 0.08)
                    if p > 640:
                        ax.scatter([x], [610], marker="^", s=10, color="black", lw=0, zorder=3)
                        ax.text(x + 0.08, 610, f"{p}", fontsize=8, color="#444444", va="center")
                        continue
                    xs.append(x)
                    ys.append(p)
                ax.scatter(xs, ys, s=4, color="black", lw=0, zorder=3)
            ax.set_ylim(60, 650)
            ax.set_yticks([100, 240, 400, 480, 560])
            ax.tick_params(axis="x", length=0)
            ax.set_title(SESSION_LABEL[s], loc="left", pad=7)
            ax.spines[["top", "right"]].set_visible(False)
        axes[2].text(1, 95, "practice", ha="center", fontsize=8, color="#777777")
        axes[1].set_ylabel("Trade price (francs)")
        axes[-1].set_xlim(0.5, 14.5)
        axes[-1].set_xticks(range(1, 15))
        axes[-1].set_xticklabels([f"{k}\n{st_}" for k, st_ in zip(range(1, 15), states)])
        axes[-1].set_xlabel("Year and state drawn (clues in years 5–13)")
        handles = [Line2D([], [], marker="o", ls="", color="black", ms=2.6, label="Trade"),
                   Line2D([], [], color=NOINFO_COLOR, lw=1.6, label="No clues: 400 under both models"),
                   Line2D([], [], color=PI_COLOR, lw=1.6, label="PI prediction"),
                   Line2D([], [], color=RE_COLOR, lw=1.6, label="RE prediction")]
        fig.legend(handles=handles, loc="upper center", ncol=4, frameon=False,
                   bbox_to_anchor=(0.53, 1.0), handlelength=1.6, columnspacing=1.2)
        fig.subplots_adjust(left=0.1, right=0.99, top=0.88, bottom=0.12, hspace=0.5)
        fig.savefig(FIGURES / "pilot_prices.pdf", metadata={"CreationDate": None})
        plt.close(fig)


def interview_summary() -> pd.DataFrame:
    """Stated buying limits by card and stated probabilities of X in the three price scenarios.

    Reads the structured reading of each interview (data/pilot/raw/human_interview_extract.json).
    Type I never received a card, so its answers for an X card are hypothetical.
    Scenarios: V1 the price holds near 400, V2 it rises to 510, V3 it falls to 265.
    """
    x = json.loads((DATA / "raw" / "human_interview_extract.json").read_text(encoding="utf-8"))
    seat_type = {f"S{i:02d}": ("I" if i <= 4 else "II" if i <= 8 else "III") for i in range(1, 13)}
    rows = []

    def add(measure, values, value):
        rows.append(dict(measure=measure, n=len(values), value=value,
                         values=";".join(str(v) for v in values)))

    def limit(seat, card):
        q = x[seat]["data"].get("strategy", {}).get(card) or {}
        return q.get("max_buy")

    blank_I = [v for seat in sorted(x) if seat_type[seat] == "I" and (v := limit(seat, "blank")) is not None]
    add("type_I_blank_max_buy_highest", blank_I, max(blank_I))
    add("type_I_blank_max_buy_at_or_above_RE_560", blank_I, sum(v >= 560 for v in blank_I))
    for t, own in (("II", 480), ("III", 440)):
        v = [b for seat in sorted(x) if seat_type[seat] == t and (b := limit(seat, "X")) is not None]
        add(f"type_{t}_X_card_max_buy_at_or_below_own_dividend_{own}", v, sum(b <= own for b in v))
        add(f"type_{t}_X_card_max_buy_within_10_of_own_dividend_{own}", v, sum(own - 10 <= b <= own for b in v))
    for k, label in (("V1", "holds_400"), ("V2", "rises_510"), ("V3", "falls_265")):
        p = [q["prob"] for seat in sorted(x)
             if (q := x[seat]["data"].get("vignettes", {}).get(k)) and q.get("prob") is not None]
        add(f"scenario_{k}_{label}_median_prob_X_percent", p, st.median(p))
    return pd.DataFrame(rows)


def main() -> None:
    for d in (ANALYSIS, TABLES, FIGURES):
        d.mkdir(parents=True, exist_ok=True)
    y = year_rows()
    summary, bench, var = summaries(y)
    y.to_csv(ANALYSIS / "pilot_years.csv", index=False)
    summary.to_csv(ANALYSIS / "pilot_summary.csv", index=False)
    bench.to_csv(ANALYSIS / "pilot_benchmark.csv", index=False)
    var.to_csv(ANALYSIS / "pilot_variance.csv", index=False)
    interview_summary().to_csv(ANALYSIS / "pilot_interview.csv", index=False)
    table_design()
    table_years(y)
    table_measures(summary)
    figure(y)
    print("wrote pilot_years/summary/benchmark/variance/interview.csv, pilot_years.tex, pilot_measures.tex, pilot_prices.pdf")


if __name__ == "__main__":
    main()
