#!/usr/bin/env python3
"""Reproduce the results on the original experiment (Sections 2-5 and Appendices A-D).

Stage 2 of the replication package.  The script reads the stage-1 human outputs in
``results/human/`` (written by ``code/human/run_all.py``) and the transcription in
``data/human/``, and writes the derived CSVs, LaTeX tables, figures, and the
machine-readable summary.  The pilot experiment (Section 6) is stage 3,
``code/pilot/analyze_pilot.py``.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import noinfo_benchmark
import schematics
from printsize import RC, width


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
HUMAN = ROOT / "results" / "human"          # stage-1 outputs of code/human/run_all.py
ANALYSIS = ROOT / "results" / "analysis"
TABLES = ROOT / "results" / "tables"
FIGURES = ROOT / "results" / "figures"

def market_label(market: object) -> str:
    """Market number as printed in the paper."""
    try:
        return str(int(market))
    except (TypeError, ValueError):
        return str(market)


def to_csv(df: pd.DataFrame, path: Path) -> None:
    """Write an output CSV with markets numbered as in the paper."""
    out = df.copy()
    if "market" in out.columns:
        out["market"] = out["market"].map(market_label)
    out.to_csv(path, index=False)


# The paper names an insider period by the side insiders take: insider-selling when the
# informed value P_RE lies below the prior value mu (every insider would sell at mu),
# insider-buying when it lies above.  The CSVs keep the side names seller and buyer.
PERIOD_TYPE = {"seller": "Insider-selling", "buyer": "Insider-buying"}
# Two-line header for the difference column, so the long tables fit the text width.
DIFF_HEADER = r"\shortstack[r]{Insider-selling\\minus insider-buying}"
UP_COLOR, DOWN_COLOR = "#4C72B0", "#C44E52"


def period_type(side: str) -> str:
    return PERIOD_TYPE[side]


def latex_escape(value: object) -> str:
    """Escape compact strings written into generated LaTeX tables."""
    text = str(value)
    for old, new in (("\\", r"\textbackslash{}"), ("&", r"\&"),
                     ("%", r"\%"), ("_", r"\_"), ("#", r"\#")):
        text = text.replace(old, new)
    return text


def ensure_dirs() -> None:
    for path in (ANALYSIS, TABLES, FIGURES):
        path.mkdir(parents=True, exist_ok=True)


def human_analysis() -> dict:
    period = pd.read_csv(HUMAN / "period_table.csv")
    trades = pd.read_csv(HUMAN / "trades.csv")
    transcription = pd.read_csv(DATA / "human" / "plott_sunder_1982_prices.csv")
    identity = pd.read_csv(HUMAN / "identity.csv")
    main = period.query("market in [3, 4, 5] and info == 'insider'").copy()
    # Signed deviations from the RE point benchmark (negative = below it) are the main
    # human franc outcomes; the gap_francs_* columns are absolute deviations.
    main["dev_francs_first"] = main["p_first"] - main["re_price"]
    main["dev_francs_last"] = main["p_last"] - main["re_price"]

    rows = []
    for side, g in main.groupby("side"):
        rows.append(dict(
            side=side, periods=len(g), trades=int(g["n_trades"].sum()),
            first_D_mean=g["D_first"].mean(), last_D_mean=g["D_last"].mean(),
            mean_D=g["D_mean"].mean(), change_D_mean=g["D_change"].mean(),
            first_gap_mean=g["gap_francs_first"].mean(),
            first_gap_median=g["gap_francs_first"].median(),
            last_gap_mean=g["gap_francs_last"].mean(),
            last_gap_median=g["gap_francs_last"].median(),
            francs_change_mean=g["francs_change"].mean(),
            francs_change_median=g["francs_change"].median(),
            first_dev_mean=g["dev_francs_first"].mean(),
            first_dev_median=g["dev_francs_first"].median(),
            last_dev_mean=g["dev_francs_last"].mean(),
            last_dev_median=g["dev_francs_last"].median(),
        ))
    summary = pd.DataFrame(rows).sort_values("side")
    to_csv(summary, ANALYSIS / "human_summary.csv")

    sell = main.query("side == 'seller'")
    buy = main.query("side == 'buyer'")
    tests = []
    for col in ("D_first", "D_last", "D_mean", "D_change",
                "dev_francs_first", "dev_francs_last",
                "gap_francs_first", "gap_francs_last", "francs_change"):
        result = stats.ttest_ind(sell[col], buy[col], equal_var=False, nan_policy="omit")
        tests.append(dict(measure=col, sell_mean=sell[col].mean(),
                          buy_mean=buy[col].mean(), difference=sell[col].mean()-buy[col].mean(),
                          p_welch=result.pvalue))
    to_csv(pd.DataFrame(tests), ANALYSIS / "human_tests.csv")

    # Distributional summaries quoted in the text and the supplementary appendix.
    dist = []
    for side, g in main.groupby("side"):
        first, last, change = g["dev_francs_first"], g["dev_francs_last"], g["francs_change"]
        ci = stats.t.interval(.95, len(g) - 1, loc=g["D_first"].mean(),
                              scale=stats.sem(g["D_first"]))
        dist.append(dict(
            side=side, periods=len(g),
            open_below=int((first < 0).sum()), open_at=int((first == 0).sum()),
            open_above=int((first > 0).sum()),
            close_below=int((last < 0).sum()), close_at=int((last == 0).sum()),
            close_above=int((last > 0).sum()),
            price_rises=int((change > 0).sum()), price_falls=int((change < 0).sum()),
            price_unchanged=int((change == 0).sum()),
            open_abs_dev_mean=first.abs().mean(), open_abs_dev_median=first.abs().median(),
            close_abs_dev_mean=last.abs().mean(), close_abs_dev_median=last.abs().median(),
            D_first_ci95_low=ci[0], D_first_ci95_high=ci[1],
        ))
    to_csv(pd.DataFrame(dist).sort_values("side"), ANALYSIS / "human_distribution.csv")

    colors = {"seller": DOWN_COLOR, "buyer": UP_COLOR}

    # Within-period human paths in francs relative to RE.
    h = trades.query("market in [3, 4, 5] and info == 'insider'").copy()
    h["u"] = np.where(h["n_trades_in_period"] > 1,
                      (h["trade_index"] - 1) / (h["n_trades_in_period"] - 1), 0)
    h["gap"] = h["price"] - h["re_price"]
    # Printed at 0.94 of the text width (Figure 4).
    with plt.rc_context(RC):
        fig, axes = plt.subplots(1, 2, figsize=(width(0.94), 2.75), sharey=True, layout="constrained")
        for ax, side in zip(axes, ("seller", "buyer")):
            g = h.query("side == @side")
            for _, p in g.groupby(["market", "period"]):
                ax.plot(p["u"], p["gap"], color=colors[side], alpha=.18, lw=.7)
            bins = pd.cut(g["u"], np.linspace(0, 1, 11), include_lowest=True, labels=False)
            g = g.assign(bin=bins)
            by_period = g.groupby(["market", "period", "bin"], observed=True)["gap"].mean().reset_index()
            agg = by_period.groupby("bin")["gap"].agg(["mean", "std", "count"]).reset_index()
            x = (agg["bin"] + .5) / 10
            se = agg["std"] / np.sqrt(agg["count"])
            ax.plot(x, agg["mean"], color=colors[side], lw=2.2)
            ax.fill_between(x, agg["mean"] - 1.96*se, agg["mean"] + 1.96*se,
                            color=colors[side], alpha=.15)
            ax.axhline(0, color="black", lw=.9)
            ax.set_title(f"{period_type(side)} periods", loc="left")
            ax.set_xlabel("Trade order in period, $u$")
            ax.spines[["top", "right"]].set_visible(False)
        axes[0].set_ylabel(r"Price minus $P_{\mathrm{RE}}$ (francs)")
        fig.savefig(FIGURES / "human_paths.pdf", metadata={"CreationDate": None})
        plt.close(fig)

    ctab = pd.crosstab(identity["side"], identity["predictions_differ"])
    return {
        "all_human_trades_transcribed": int(len(transcription)),
        "main_human_trades": int(main["n_trades"].sum()),
        "main_human_periods": int(len(main)),
        "selection_crosstab": ctab.to_dict(),
        "summary": summary.set_index("side").to_dict(orient="index"),
    }


def design_table() -> pd.DataFrame:
    """The three conditions that vary with the direction of adjustment (Section 3.3).

    Computed from the dividend schedules and priors in market_specs():
      distance       P_RE - mu, the distance prices must travel;
      net insiders   insiders who would buy at mu minus insiders who would sell at mu
                     (two insiders per type);
      uninformed     uninformed traders whose prior value already lets them trade at
                     P_RE in the direction of adjustment (prior value below P_RE in a
                     insider-selling state); none can in an insider-buying state, since P_RE > mu.
    """
    specs = market_specs()
    rows = []
    for market in (3, 4, 5):
        spec = specs[market]
        prior_ev = {t: sum(p * d for p, d in zip(spec["prior"], vals))
                    for t, vals in spec["div"].items()}
        mu = max(prior_ev.values())
        per_type = spec["insiders"] // len(spec["div"])
        uninformed_per_type = spec["n"] // len(spec["div"]) - per_type
        cells = {"buyer": [], "seller": []}
        for i, state in enumerate(spec["states"]):
            values = {t: vals[i] for t, vals in spec["div"].items()}
            re = max(values.values())
            side = "buyer" if re > mu else "seller"
            buy = sum(per_type for v in values.values() if v > mu)
            sell = sum(per_type for v in values.values() if v < mu)
            helpers = (sum(uninformed_per_type for v in prior_ev.values() if v < re)
                       if side == "seller" else 0)
            cells[side].append((re - mu, buy - sell, helpers))
        row = dict(market=market)
        for side, label in (("buyer", "up"), ("seller", "down")):
            vals = sorted(set(cells[side]), key=lambda c: c[0])
            row[f"{label}_distance"] = " or ".join(f"{c[0]:+g}" for c in vals)
            row[f"{label}_net_insiders"] = " or ".join(sorted({f"{c[1]:+d}" for c in vals}))
            row[f"{label}_uninformed_at_target"] = " or ".join(sorted({str(c[2]) for c in vals}))
        rows.append(row)
    out = pd.DataFrame(rows)
    to_csv(out, ANALYSIS / "design_asymmetries.csv")
    return out


def market_specs() -> dict[int, dict]:
    """Parameters of the five original markets."""
    return {
        1: dict(n=9, insiders=3, states=("X", "Y"), prior=(1/3, 2/3), periods=11,
                info="none 1--4; insider 5--8; all 9--11", usd=.002,
                div={"I": (150, 350), "II": (250, 300), "III": (300, 100)}),
        2: dict(n=12, insiders=6, states=("X", "Y"), prior=(1/3, 2/3), periods=11,
                info="none 1--4; all 5--6; insider 7--11", usd=.002,
                div={"I": (100, 350), "II": (200, 300), "III": (240, 175)}),
        3: dict(n=12, insiders=6, states=("X", "Y"), prior=(.4, .6), periods=12,
                info="none 1--2; insider 3--10; all 11--12", usd=.003,
                div={"I": (400, 100), "II": (300, 150), "III": (125, 175)}),
        4: dict(n=12, insiders=6, states=("X", "Y"), prior=(.4, .6), periods=14,
                info="none 1--4; insider 5--13; none 14", usd=.003,
                div={"I": (375, 100), "II": (275, 150), "III": (100, 175)}),
        5: dict(n=12, insiders=6, states=("X", "Y", "Z"), prior=(.35, .25, .40),
                periods=13, info="none 1--3; insider 4--13", usd=.003,
                div={"I": (120, 170, 320), "II": (155, 245, 135),
                     "III": (180, 100, 160)}),
    }


def appendix_analysis() -> dict[str, pd.DataFrame]:
    """Build the audit, parameter, and robustness appendix data."""
    period = pd.read_csv(HUMAN / "period_table.csv")
    validation = pd.read_csv(HUMAN / "validation.csv")
    robustness = pd.read_csv(HUMAN / "robustness.csv")
    main_h = period.query("market in [3, 4, 5] and info == 'insider'").copy()
    to_csv(validation, ANALYSIS / "human_validation_61_periods.csv")
    to_csv(main_h, ANALYSIS / "human_main_27_periods.csv")

    by_market = (main_h.groupby(["market", "side"])
                 .agg(periods=("period", "size"), trades=("n_trades", "sum"),
                      D_first=("D_first", "mean"), D_mean=("D_mean", "mean"),
                      D_last=("D_last", "mean"), change_francs=("francs_change", "mean"))
                 .reset_index())
    to_csv(by_market, ANALYSIS / "human_results_by_market.csv")

    specs = market_specs()
    structures, dividends, benchmarks = [], [], []
    for market, spec in specs.items():
        prior_text = ", ".join(f"{s}:{p:.2f}" for s, p in zip(spec["states"], spec["prior"]))
        structures.append(dict(market=market, traders=spec["n"], informed=spec["insiders"],
                               states="/".join(spec["states"]), prior=prior_text,
                               periods=spec["periods"], information_schedule=spec["info"],
                               francs_per_dollar=int(round(1/spec["usd"]))))
        prior_ev = {t: sum(p*d for p, d in zip(spec["prior"], vals))
                    for t, vals in spec["div"].items()}
        vbar = max(prior_ev.values())
        for t, vals in spec["div"].items():
            dividends.append(dict(market=market, type=t,
                                  **{s: vals[i] for i, s in enumerate(spec["states"])}))
        if market != 1:
            for i, state in enumerate(spec["states"]):
                re = max(vals[i] for vals in spec["div"].values())
                benchmarks.append(dict(market=market, state=state, vbar=vbar,
                                       RE=re, PI=max(re, vbar), distance=re-vbar,
                                       side="buyer" if re > vbar else "seller"))
    structures = pd.DataFrame(structures)
    dividends = pd.DataFrame(dividends).fillna("--")
    benchmarks = pd.DataFrame(benchmarks)
    to_csv(structures, ANALYSIS / "market_structures.csv")
    to_csv(dividends, ANALYSIS / "market_dividends.csv")
    to_csv(benchmarks, ANALYSIS / "theory_benchmarks_exact_signal.csv")

    identity = pd.read_csv(HUMAN / "identity.csv")
    m1 = identity.query("market == 1").copy()
    m1["posterior_X"] = m1["clue_ones"].apply(
        lambda k: ((1/3)*(.2**k)*(.8**(10-k))) /
                  ((1/3)*(.2**k)*(.8**(10-k)) + (2/3)*(.4**k)*(.6**(10-k))))
    to_csv(m1, ANALYSIS / "market1_posterior_benchmarks.csv")

    return {"validation": validation, "main_h": main_h, "by_market": by_market,
            "robustness": robustness, "structures": structures, "dividends": dividends,
            "benchmarks": benchmarks, "market1": m1}


def latex_tables(human: dict, design: pd.DataFrame) -> None:
    hs = pd.DataFrame(human["summary"]).T.loc[["seller", "buyer"]]
    dist = pd.read_csv(ANALYSIS / "human_distribution.csv").set_index("side")

    def one(x: float) -> str:
        text = f"{x:.1f}"
        text = "0.0" if text == "-0.0" else text
        return text.replace("-", "$-$")

    def francs(mean: float, median: float) -> str:
        """Signed mean with the signed median in parentheses."""
        return f"{one(mean)} ({one(median)})"

    # Section 5: human price positions (main text, two decimals for D).
    lines = [r"\begin{tabular}{lrrrrrrrr}", r"\toprule",
             r" & & & & & & \multicolumn{2}{c}{Opening $p_1-P_{\RE}$} & \\",
             r"\cmidrule(lr){7-8}",
             r"Period type & Periods & Trades & $D_1$ & $\bar D$ & $D_T$ & Signed & Absolute & $p_T-p_1$ \\",
             r"\midrule"]
    for side, r in hs.iterrows():
        lines.append(f"{period_type(side)} & {int(r.periods)} & {int(r.trades)} & {r.first_D_mean:.2f} & "
                     f"{r.mean_D:.2f} & {r.last_D_mean:.2f} & {francs(r.first_dev_mean, r.first_dev_median)} & "
                     f"{francs(dist.loc[side, 'open_abs_dev_mean'], dist.loc[side, 'open_abs_dev_median'])} & "
                     f"{francs(r.francs_change_mean, r.francs_change_median)}" + r" \\")
    lines += [r"\bottomrule", r"\end{tabular}"]
    (TABLES / "human_adjustment.tex").write_text("\n".join(lines) + "\n")

    # Section 3.3: markets 3-5.
    def design_lines(rows: pd.DataFrame) -> list[str]:
        out = [r"\begin{tabular}{lcccccc}", r"\toprule",
               r" & \multicolumn{2}{c}{Distance $P_{\RE}-\mu$} & \multicolumn{2}{c}{Insiders buying minus selling at $\mu$} & \multicolumn{2}{c}{Uninformed trading at $P_{\RE}$ at prior value} \\",
               r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}\cmidrule(lr){6-7}",
               r"Market & Insider-buying & Insider-selling & Insider-buying & Insider-selling & Insider-buying & Insider-selling \\",
               r"\midrule"]
        for _, r in rows.iterrows():
            cells = [r.up_distance, r.down_distance, r.up_net_insiders, r.down_net_insiders,
                     r.up_uninformed_at_target, r.down_uninformed_at_target]
            cells = [str(c).replace("-", "$-$") for c in cells]
            out.append(f"{market_label(r.market)} & " + " & ".join(cells) + r" \\")
        return out + [r"\bottomrule", r"\end{tabular}"]

    (TABLES / "design_asymmetries.tex").write_text(
        "\n".join(design_lines(design[design["market"].isin([3, 4, 5])])) + "\n")


def write_longtable(filename: str, spec: str, caption: str, label: str,
                    header: str, rows: list[str], font: str = r"\scriptsize") -> None:
    lines = [font, rf"\begin{{longtable}}{{{spec}}}",
             rf"\caption{{{caption}}}\label{{{label}}}\\", r"\toprule", header,
             r"\midrule", r"\endfirsthead", rf"\multicolumn{{{header.count('&') + 1}}}{{l}}{{\textit{{Continued}}}}\\",
             r"\toprule", header, r"\midrule", r"\endhead", r"\midrule",
             rf"\multicolumn{{{header.count('&') + 1}}}{{r}}{{\textit{{Continued on next page}}}}\\",
             r"\endfoot", r"\bottomrule", r"\endlastfoot"]
    lines += rows + [r"\end{longtable}"]
    (TABLES / filename).write_text("\n".join(lines) + "\n")


def appendix_latex_tables(a: dict[str, pd.DataFrame]) -> None:
    validation_rows = []
    for _, r in a["validation"].sort_values(["market", "period"]).iterrows():
        validation_rows.append(
            f"{int(r.market)} & {int(r.period)} & {int(r.n_trades)} & {r.mean_printed:.1f} & "
            f"{r.mean_recovered:.3f} & {r.mean_residual:+.3f} & "
            f"{latex_escape(r.quality_flag)}" + " \\\\")
    write_longtable("appendix_human_validation.tex", "rrrrrrl",
                    r"Period-by-period audit of the 987 human transactions",
                    "tab:app-human-validation",
                    r"Market & Period & Trades & Printed mean & Transcribed mean & Error & Check \\",
                    validation_rows)

    main_rows = []
    for _, r in a["main_h"].sort_values(["market", "period"]).iterrows():
        main_rows.append(
            f"{int(r.market)} & {int(r.period)} & {r.state} & {period_type(r.side)} & {int(r.n_trades)} & "
            f"{r.vbar:.1f} & {r.re_price:.1f} & {r.p_first:.1f} & {r.p_mean:.1f} & {r.p_last:.1f} & "
            f"{r.D_first:.3f} & {r.D_mean:.3f} & {r.D_last:.3f}" + " \\\\")
    write_longtable("appendix_human_main_periods.tex", "rrllrrrrrrrrr",
                    r"The 27 human insider periods in the main sample",
                    "tab:app-human-main",
                    r"Mkt. & Per. & State & Type & $N$ & $\mu$ & $P_{\RE}$ & $p_1$ & $\bar p$ & $p_T$ & $D_1$ & $\bar D$ & $D_T$ \\",
                    main_rows, r"\tiny")

    by_market_rows = []
    for _, r in a["by_market"].iterrows():
        by_market_rows.append(
            f"{int(r.market)} & {period_type(r.side)} & {int(r.periods)} & {int(r.trades)} & "
            f"{r.D_first:.3f} & {r.D_mean:.3f} & {r.D_last:.3f} & {r.change_francs:+.1f}" + " \\\\")
    write_longtable("appendix_human_by_market.tex", "rlrrrrrr",
                    r"Human price positions by market and period type",
                    "tab:app-human-market",
                    r"Market & Period type & Periods & Trades & $D_1$ & $\bar D$ & $D_T$ & Mean $p_T-p_1$ \\",
                    by_market_rows)

    rob_rows = []
    shown = a["robustness"].copy()
    fmt_p = lambda p: "--" if pd.isna(p) else (r"$<$0.001" if p < 0.001 else f"{p:.3f}")
    for _, r in shown.iterrows():
        rob_rows.append(
            f"{latex_escape(r.panel)} & {latex_escape(r['sample'])} & {r.measure} & "
            f"{r['diff']:+.3f} & {fmt_p(r.p_welch)} & {fmt_p(r.p_mwu)} & "
            f"{fmt_p(r.p_perm_within_market)} & {fmt_p(r.p_fe_cluster)}" + " \\\\")
    write_longtable("appendix_human_robustness.tex",
                    r"p{2.1cm}p{3.5cm}p{3.0cm}rrrrr",
                    r"Human-data inference and sample robustness",
                    "tab:app-human-robustness",
                    r"Panel & Sample & Measure & Difference & Welch $p$ & MWU $p$ & Within-market $p$ & Clustered FE $p$ \\",
                    rob_rows, r"\tiny")

    structure_rows = []
    for _, r in a["structures"].iterrows():
        structure_rows.append(
            f"{market_label(r.market)} & {int(r.traders)} & {int(r.informed)} & {r.states} & "
            f"{latex_escape(r.prior)} & {int(r.periods)} & {latex_escape(r.information_schedule)} & "
            f"{int(r.francs_per_dollar)}" + " \\\\")
    write_longtable("appendix_market_structure.tex", r"rrrrlrp{4.9cm}r",
                    r"Market structure, priors, and information schedules",
                    "tab:app-market-structure",
                    r"Market & Traders & Informed & States & Prior & Periods & Information schedule & Francs/\$ \\",
                    structure_rows, r"\footnotesize")

    dividend_rows = []
    for _, r in a["dividends"].iterrows():
        z = "--" if str(r.Z) == "--" else f"{float(r.Z):.0f}"
        dividend_rows.append(f"{market_label(r.market)} & {r['type']} & {float(r.X):.0f} & {float(r.Y):.0f} & {z}" + " \\\\")
    write_longtable("appendix_market_dividends.tex", "rlrrr",
                    r"Dividend schedules (francs per certificate)", "tab:app-dividends",
                    r"Market & Type & State X & State Y & State Z \\", dividend_rows)

    benchmark_rows = []
    for _, r in a["benchmarks"].iterrows():
        benchmark_rows.append(
            f"{market_label(r.market)} & {r.state} & {r.vbar:.1f} & {r.RE:.1f} & {r.PI:.1f} & "
            f"{r.distance:+.1f} & {period_type(r.side)}" + " \\\\")
    write_longtable("appendix_theory_benchmarks.tex", "rlrrrrl",
                    r"Prior value, informed value, and PI prediction by market and state", "tab:app-benchmarks",
                    r"Market & State & $\mu$ & $P_{\RE}$ & $P_{\PI}$ & $P_{\RE}-\mu$ & Period type \\",
                    benchmark_rows)

    m1_rows = []
    for _, r in a["market1"].iterrows():
        clue = str(r.clue_card).lstrip("'")
        m1_rows.append(
            f"{int(r.period)} & {r.state} & {latex_escape(clue)} & {int(r.clue_ones)} & "
            f"{r.posterior_X:.4f} & {r.re_price:.3f} & {r.pi_price:.3f} & "
            f"{period_type(r.side)} & {'Yes' if r.predictions_differ else 'No'}" + " \\\\")
    write_longtable("appendix_market1_posterior.tex", "rrlrrrrll",
                    r"Market 1: clue-conditional benchmarks in the insider periods",
                    "tab:app-market1",
                    r"Period & State & Ten-draw clue & Ones & $q(X\mid c)$ & $P_{\RE}(c)$ & $P_{\PI}(c)$ & Period type & Differ? \\",
                    m1_rows, r"\footnotesize\setlength{\tabcolsep}{4.5pt}")


def human_appendix_d(p0: dict) -> None:
    """Appendix D.3-D.6: five-market pooling, the closeness index A, distances from the
    no-information price, and the familiar-state and opening-window checks."""
    period = pd.read_csv(HUMAN / "period_table.csv")
    ins = period.query("info == 'insider'").copy()
    ins["dev_first"] = ins["p_first"] - ins["re_price"]
    ins["dev_last"] = ins["p_last"] - ins["re_price"]

    def fmt(x: float, digits: int = 2) -> str:
        text = f"{x:.{digits}f}"
        text = "0.0" if text in ("-0.0", "-0.00") else text
        return text.replace("-", "$-$")

    # D.3: markets 3-5, markets 1-2, and all five markets.
    rows = []
    for label, sub in (("Markets 3--5", ins[ins["market"].isin([3, 4, 5])]),
                       ("Markets 1--2", ins[ins["market"].isin([1, 2])]),
                       ("Markets 1--5", ins)):
        for side in ("seller", "buyer"):
            g = sub[sub["side"].eq(side)]
            rows.append(dict(sample=label, side=side, periods=len(g), trades=int(g["n_trades"].sum()),
                             D_first=g["D_first"].mean(), D_mean=g["D_mean"].mean(),
                             D_last=g["D_last"].mean(), dev_first=g["dev_first"].mean(),
                             dev_last=g["dev_last"].mean(), change=g["francs_change"].mean()))
    five = pd.DataFrame(rows)
    to_csv(five, ANALYSIS / "human_five_markets.csv")
    body = []
    for _, r in five.iterrows():
        body.append(f"{r['sample'].replace('Markets ', '')} & {period_type(r.side)} & {r.periods} & {r.trades} & {fmt(r.D_first)} & "
                    f"{fmt(r.D_mean)} & {fmt(r.D_last)} & {fmt(r.dev_first, 1)} & {fmt(r.dev_last, 1)} & "
                    f"{fmt(r.change, 1)}" + r" \\")
    write_longtable("appendix_human_five_markets.tex", "llrrrrrrrr",
                    r"Price positions in markets 3--5, markets 1--2, and all five markets",
                    "tab:app-human-five",
                    r"Markets & Type & Periods & Trades & $D_1$ & $\bar D$ & $D_T$ & $p_1-P_{\RE}$ & $p_T-P_{\RE}$ & $p_T-p_1$ \\",
                    body, r"\scriptsize")

    # D.4: closeness A = 1 - |p - P_RE| / |P_RE - mu| = 1 - |D - 1|.
    main = ins[ins["market"].isin([3, 4, 5])].copy()
    rows = []
    for d_col, label in (("D_first", "opening"), ("D_mean", "period mean"), ("D_last", "closing")):
        a = 1 - (main[d_col] - 1).abs()
        for measure, values in ((f"$D$, {label} price", main[d_col]), (f"$A$, {label} price", a)):
            down, up = values[main["side"].eq("seller")], values[main["side"].eq("buyer")]
            rows.append(dict(measure=measure, downward=down.mean(), upward=up.mean(),
                             difference=down.mean() - up.mean(),
                             p_welch=stats.ttest_ind(down, up, equal_var=False).pvalue))
    closeness = pd.DataFrame(rows)
    to_csv(closeness, ANALYSIS / "human_closeness.csv")
    fmt_p = lambda p: r"$<$0.001" if p < 0.001 else f"{p:.3f}"
    body = [f"{r.measure} & {fmt(r.downward, 3)} & {fmt(r.upward, 3)} & {fmt(r.difference, 3)} & {fmt_p(r.p_welch)}" + r" \\"
            for _, r in closeness.iterrows()]
    write_longtable("appendix_human_closeness.tex", "lrrrr",
                    r"Price position $D$ and closeness $A$ in markets 3--5",
                    "tab:app-human-closeness",
                    r"Measure & Insider-selling & Insider-buying & " + DIFF_HEADER + r" & Welch $p$ \\",
                    body, r"\footnotesize")

    # D.5: distance to P_RE measured from the no-information price p0.
    rows = []
    for (market, side, re), g in main.groupby(["market", "side", "re_price"]):
        base = p0[market]
        dist0 = re - base
        same_direction = np.sign(dist0) == np.sign(re - g["vbar"].iloc[0])
        rows.append(dict(market=int(market), side=side, re=re, mu=g["vbar"].iloc[0], p0=base,
                         periods=len(g), distance_mu=re - g["vbar"].iloc[0], distance_p0=dist0,
                         D0_first=((g["p_first"] - base) / dist0).mean() if same_direction else np.nan,
                         D0_last=((g["p_last"] - base) / dist0).mean() if same_direction else np.nan))
    dist = pd.DataFrame(rows).sort_values(["market", "side", "re"], ascending=[True, False, True])
    to_csv(dist, ANALYSIS / "human_noinfo_distance.csv")
    body = []
    for _, r in dist.iterrows():
        d0 = "--" if pd.isna(r.D0_first) else fmt(r.D0_first)
        dT = "--" if pd.isna(r.D0_last) else fmt(r.D0_last)
        body.append(f"{r.market} & {period_type(r.side)} & {r.re:.0f} & {r.mu:.1f} & {r.p0:.1f} & {r.periods} & "
                    f"{fmt(r.distance_mu, 1)} & {fmt(r.distance_p0, 1)} & {d0} & {dT}" + r" \\")
    write_longtable("appendix_human_noinfo_distance.tex", "rlrrrrrrrr",
                    r"Distances to the informed value from the prior value and from the no-information price",
                    "tab:app-human-noinfo-distance",
                    r"Market & Period type & $P_{\RE}$ & $\mu$ & $\bar p_0$ & Periods & $P_{\RE}-\mu$ & $P_{\RE}-\bar p_0$ & $D^0_1$ & $D^0_T$ \\",
                    body, r"\footnotesize")

    # D.6: familiar states and the first tenth of each period's trades.
    est = pd.read_csv(HUMAN / "established.csv")
    traj = pd.read_csv(HUMAN / "trajectory.csv").query("bin == 1")
    labels = {"all": "All insider periods", "k>=2": "State seen in at least one earlier insider period",
              "k>=3": "State seen in at least two earlier insider periods"}
    body = []
    for sample in ("all", "k>=2", "k>=3"):
        g = est[est["sample"].eq(sample)].set_index("side")
        for side in ("seller", "buyer"):
            r = g.loc[side]
            body.append(f"{labels[sample]} & {period_type(side)} & {int(r.n)} & {fmt(r.D_first, 3)} & "
                        f"{fmt_p(r.p_first_vs_1)} & {fmt(r.D_last, 3)}" + r" \\")
        c = g.loc["between-side contrast"]
        body.append(f" & Difference & {int(c.n)} & {fmt(c.D_first, 3)} & {fmt_p(c.p_first_vs_1)} & " + r"\\")
        body.append(r"\addlinespace")
    write_longtable("appendix_human_familiar.tex", r"p{5.2cm}lrrrr",
                    r"Opening positions in periods with familiar states",
                    "tab:app-human-familiar",
                    r"Sample & Period type & Periods & $D_1$ & $p$ & $D_T$ \\",
                    body[:-1], r"\footnotesize")
    window = traj.set_index("side")[["n_periods", "D_mean", "F_mean", "F_median"]]
    to_csv(window.reset_index(), ANALYSIS / "human_opening_window.csv")


def selection_tables() -> None:
    """Paper Table 3, the 61-period ledger."""
    period = pd.read_csv(HUMAN / "period_table.csv")
    rows = []
    for market, g in period.groupby("market"):
        insider = g[g["info"].eq("insider")]
        rows.append(dict(market=int(market), periods=len(g),
                         no_information=int(g["info"].eq("none").sum()),
                         all_informed=int(g["info"].eq("all").sum()),
                         informed_selling=int(insider["side"].eq("seller").sum()),
                         informed_buying=int(insider["side"].eq("buyer").sum())))
    ledger = pd.DataFrame(rows)
    to_csv(ledger, ANALYSIS / "selection_ledger.csv")
    cols = ["periods", "no_information", "all_informed", "informed_selling", "informed_buying"]
    lines = [r"% Counts computed from results/human/period_table.csv by code/analyze.py.",
             r"\begin{tabular}{lrrrrr}", r"\toprule",
             r" & & & & \multicolumn{2}{c}{Insider periods} \\",
             r"\cmidrule(lr){5-6}",
             r"Market & Periods & No-information & All-informed & Insider-selling & Insider-buying \\",
             r"\midrule"]
    for _, r in ledger.iterrows():
        lines.append(" & ".join([str(r["market"])] + [str(r[c]) for c in cols]) + r" \\")
    lines += [r"\midrule",
              " & ".join(["Total"] + [str(int(ledger[c].sum())) for c in cols]) + r" \\",
              r"\bottomrule", r"\end{tabular}"]
    (TABLES / "selection_ledger.tex").write_text("\n".join(lines) + "\n")


def main() -> None:
    ensure_dirs()
    human = human_analysis()
    design = design_table()
    latex_tables(human, design)
    appendix = appendix_analysis()
    appendix_latex_tables(appendix)
    selection_tables()
    schematics.run()
    benchmark = noinfo_benchmark.run()
    human_appendix_d(benchmark["p0"])
    summary = {
        "human": human,
        "noinfo_benchmark": benchmark,
        "notes": [
            "Human transactions are transcribed from Appendix B of Caltech Social Science Working Paper 331.",
            "The transcription contains 987 trades; the markets 3-5 insider sample contains 474 trades.",
        ],
    }
    (ANALYSIS / "analysis_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
