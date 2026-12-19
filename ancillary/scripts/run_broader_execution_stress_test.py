from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "large_fixed_universe"
FIG_DIR = ROOT / "figures"
TABLE_DIR = ROOT / "tables"
RESULTS_DIR = ROOT / "results"

UNIVERSE = [
    "ABBV",
    "ADBE",
    "AMD",
    "AVGO",
    "BAC",
    "BRK-B",
    "COST",
    "CVX",
    "GE",
    "HD",
    "HPQ",
    "JNJ",
    "JPM",
    "LLY",
    "MA",
    "MRK",
    "NFLX",
    "PEP",
    "PG",
    "UNH",
    "XOM",
]
BENCHMARK = "SPY"
UNIVERSE_SIZE = len(UNIVERSE)
UNIVERSE_LABEL = f"{UNIVERSE_SIZE}-Stock"

START_DATE = "2020-01-02"
TRADING_DAYS = 252


@dataclass
class BacktestResult:
    strategy: str
    config: str
    equity: pd.Series
    daily_returns: pd.Series
    turnover: pd.Series


def load_prices() -> pd.DataFrame:
    series = {}
    for ticker in UNIVERSE + [BENCHMARK]:
        path = DATA_DIR / f"{ticker}.csv"
        df = pd.read_csv(path)
        df.columns = [c.strip() for c in df.columns]
        lowered = {c.lower(): c for c in df.columns}
        date_col = lowered.get("date", "Date")
        adj_col = lowered.get("adj close") or lowered.get("adjusted_close") or lowered.get("close")
        df[date_col] = pd.to_datetime(df[date_col])
        df = df[[date_col, adj_col]].rename(columns={date_col: "Date", adj_col: ticker})
        df = df.dropna()
        series[ticker] = df.set_index("Date")[ticker]

    prices = pd.concat(series.values(), axis=1, join="inner")
    prices.columns = list(series.keys())
    prices = prices.loc[prices.index >= START_DATE].sort_index()
    return prices


def ma_crossover_weights(prices: pd.DataFrame) -> pd.DataFrame:
    ma5 = prices.rolling(5).mean()
    ma20 = prices.rolling(20).mean()
    active = ((prices > ma20) & (ma5 > ma20)).astype(float)
    denom = active.sum(axis=1).replace(0.0, np.nan)
    weights = active.div(denom, axis=0).fillna(0.0)
    return weights


def monthly_momentum_weights(prices: pd.DataFrame, top_k: int = 5) -> pd.DataFrame:
    mom20 = prices.pct_change(20)
    month_keys = prices.index.to_period("M")
    rebalance_idx = prices.groupby(month_keys).tail(1).index

    weights = pd.DataFrame(0.0, index=prices.index, columns=prices.columns)
    current = pd.Series(0.0, index=prices.columns)

    for dt in prices.index:
        if dt in rebalance_idx:
            scores = mom20.loc[dt].dropna().sort_values(ascending=False)
            chosen = scores.head(top_k).index.tolist()
            current = pd.Series(0.0, index=prices.columns)
            if chosen:
                current.loc[chosen] = 1.0 / len(chosen)
        weights.loc[dt] = current

    return weights


def compute_turnover(target_weights: pd.DataFrame, asset_returns: pd.DataFrame) -> pd.Series:
    turnover = pd.Series(0.0, index=target_weights.index)
    prev_weights = pd.Series(0.0, index=target_weights.columns)

    for dt in target_weights.index:
        gross = 1.0 + asset_returns.loc[dt].fillna(0.0)
        drifted = prev_weights * gross
        total = drifted.sum()
        if total > 0:
            drifted = drifted / total
        else:
            drifted[:] = 0.0
        target = target_weights.loc[dt].fillna(0.0)
        turnover.loc[dt] = 0.5 * np.abs(target - drifted).sum()
        prev_weights = target
    return turnover


def run_backtest(
    strategy: str,
    target_weights: pd.DataFrame,
    asset_returns: pd.DataFrame,
    execution: str,
    cost_bps: float,
) -> BacktestResult:
    if execution == "same_close":
        effective_weights = target_weights.copy()
    elif execution == "next_close":
        effective_weights = target_weights.shift(1).fillna(0.0)
    else:
        raise ValueError(f"Unknown execution mode: {execution}")

    turnover = compute_turnover(effective_weights, asset_returns)
    gross = (effective_weights * asset_returns).sum(axis=1)
    net = gross - turnover * (cost_bps / 10000.0)
    equity = (1.0 + net).cumprod()
    config = f"{execution}_{int(cost_bps)}bps"
    return BacktestResult(strategy, config, equity, net, turnover)


def summarize_result(result: BacktestResult) -> dict[str, float | str]:
    rets = result.daily_returns.fillna(0.0)
    equity = result.equity.ffill()
    years = len(rets) / TRADING_DAYS
    ann_return = equity.iloc[-1] ** (1.0 / years) - 1.0 if years > 0 else np.nan
    ann_vol = rets.std(ddof=0) * np.sqrt(TRADING_DAYS)
    sharpe = ann_return / ann_vol if ann_vol > 0 else np.nan
    drawdown = equity / equity.cummax() - 1.0
    max_dd = drawdown.min()
    return {
        "Strategy": result.strategy,
        "Config": result.config,
        "Final Equity": equity.iloc[-1],
        "Ann. Return": ann_return,
        "Ann. Vol.": ann_vol,
        "Sharpe": sharpe,
        "Max DD": max_dd,
        "Avg Daily Turnover": result.turnover.mean(),
    }


def latex_table(df: pd.DataFrame, caption: str, label: str, fmt_map: dict[str, str]) -> str:
    render = df.copy()
    for col, fmt in fmt_map.items():
        render[col] = render[col].map(lambda x: format(x, fmt) if pd.notna(x) else "")
    cols = "l" + "r" * (len(render.columns) - 1)
    lines = [
        "\\begin{table*}[!t]",
        "\\caption{" + caption + "}",
        "\\label{" + label + "}",
        "\\centering",
        "\\begin{tabular}{" + cols + "}",
        "\\toprule",
        " & ".join(render.columns) + " \\\\",
        "\\midrule",
    ]
    for _, row in render.iterrows():
        lines.append(" & ".join(str(v) for v in row.values) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}", "\\end{table*}"]
    return "\n".join(lines) + "\n"


def draw_equity_chart(curves: dict[str, pd.Series], output_path: Path) -> None:
    width, height = 1400, 800
    left, right, top, bottom = 110, 40, 40, 120
    plot_w = width - left - right
    plot_h = height - top - bottom

    all_dates = next(iter(curves.values())).index
    x_vals = np.arange(len(all_dates))
    y_min = min(float(s.min()) for s in curves.values())
    y_max = max(float(s.max()) for s in curves.values())
    y_min = min(0.9, y_min)
    y_max = max(1.05, y_max)
    y_pad = 0.05 * (y_max - y_min)
    y_min -= y_pad
    y_max += y_pad

    def x_to_px(i: int) -> float:
        if len(x_vals) <= 1:
            return left
        return left + plot_w * (i / (len(x_vals) - 1))

    def y_to_px(y: float) -> float:
        return top + plot_h * (1.0 - (y - y_min) / (y_max - y_min))

    img = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    grid_color = (220, 220, 220)
    axis_color = (80, 80, 80)
    palette = {
        "SPY Buy-and-Hold": (31, 119, 180),
        f"EW {UNIVERSE_LABEL} Buy-and-Hold": (255, 127, 14),
        "EW 5/20 MA Overlay": (44, 160, 44),
        "Monthly Top-5 Momentum": (214, 39, 40),
    }

    for frac in np.linspace(0, 1, 6):
        y = top + plot_h * frac
        draw.line([(left, y), (left + plot_w, y)], fill=grid_color, width=1)
        val = y_max - frac * (y_max - y_min)
        draw.text((20, y - 8), f"{val:.2f}", fill=axis_color, font=font)

    tick_idx = np.linspace(0, len(all_dates) - 1, 6, dtype=int)
    for idx in tick_idx:
        x = x_to_px(idx)
        draw.line([(x, top), (x, top + plot_h)], fill=grid_color, width=1)
        draw.text((x - 28, top + plot_h + 12), all_dates[idx].strftime("%Y-%m"), fill=axis_color, font=font)

    draw.rectangle([left, top, left + plot_w, top + plot_h], outline=axis_color, width=2)
    draw.text(
        (width // 2 - 190, 10),
        f"Fixed {UNIVERSE_LABEL} Execution-Sensitivity Stress Test (Next-Close, 10 bps)",
        fill="black",
        font=font,
    )
    draw.text((width // 2 - 25, height - 35), "Date", fill="black", font=font)
    draw.text((20, 20), "Equity", fill="black", font=font)

    for name, series in curves.items():
        pts = [(x_to_px(i), y_to_px(float(v))) for i, v in enumerate(series.values)]
        draw.line(pts, fill=palette[name], width=4)

    legend_x = left + 20
    legend_y = height - 85
    for i, name in enumerate(curves.keys()):
        y = legend_y + i * 18
        draw.line([(legend_x, y + 7), (legend_x + 24, y + 7)], fill=palette[name], width=4)
        draw.text((legend_x + 34, y), name, fill="black", font=font)

    img.save(output_path)


if __name__ == "__main__":
    FIG_DIR.mkdir(exist_ok=True)
    TABLE_DIR.mkdir(exist_ok=True)
    RESULTS_DIR.mkdir(exist_ok=True)

    prices = load_prices()
    universe_prices = prices[UNIVERSE]
    benchmark_prices = prices[[BENCHMARK]]
    asset_returns = universe_prices.pct_change().fillna(0.0)
    benchmark_returns = benchmark_prices.pct_change().fillna(0.0)

    ew_weights = pd.DataFrame(1.0 / len(UNIVERSE), index=universe_prices.index, columns=UNIVERSE)
    ma_weights = ma_crossover_weights(universe_prices)
    mom_weights = monthly_momentum_weights(universe_prices, top_k=5)
    spy_weights = pd.DataFrame(1.0, index=benchmark_prices.index, columns=[BENCHMARK])

    configs = [
        ("same_close", 0.0),
        ("next_close", 10.0),
        ("next_close", 25.0),
    ]

    results: list[BacktestResult] = []

    for execution, cost_bps in configs:
        results.append(run_backtest("SPY Buy-and-Hold", spy_weights, benchmark_returns, execution, cost_bps))
        results.append(run_backtest(f"EW {UNIVERSE_LABEL} Buy-and-Hold", ew_weights, asset_returns, execution, cost_bps))
        results.append(run_backtest("EW 5/20 MA Overlay", ma_weights, asset_returns, execution, cost_bps))
        results.append(run_backtest("Monthly Top-5 Momentum", mom_weights, asset_returns, execution, cost_bps))

    summary = pd.DataFrame([summarize_result(r) for r in results])
    summary.to_csv(FIG_DIR / "broader_execution_results.csv", index=False)

    realistic = summary[summary["Config"] == "next_close_10bps"].copy()
    realistic = realistic[
        ["Strategy", "Final Equity", "Ann. Return", "Sharpe", "Max DD", "Ann. Vol.", "Avg Daily Turnover"]
    ]
    realistic.to_csv(FIG_DIR / "broader_execution_realistic_10bps.csv", index=False)

    sensitivity = (
        summary.pivot(index="Strategy", columns="Config", values="Final Equity")
        .reset_index()
        .rename_axis(None, axis=1)
    )
    sensitivity["Delta ideal_to_10bps"] = sensitivity["next_close_10bps"] - sensitivity["same_close_0bps"]
    sensitivity["Delta 10_to_25bps"] = sensitivity["next_close_25bps"] - sensitivity["next_close_10bps"]
    sensitivity.to_csv(FIG_DIR / "broader_execution_sensitivity.csv", index=False)

    sensitivity_display = sensitivity.rename(
        columns={
            "same_close_0bps": "Same-close 0 bps",
            "next_close_10bps": "Next-close 10 bps",
            "next_close_25bps": "Next-close 25 bps",
            "Delta ideal_to_10bps": "Delta ideal to 10 bps",
            "Delta 10_to_25bps": "Delta 10 to 25 bps",
        }
    )

    realistic_table = latex_table(
        realistic,
        f"Fixed {UNIVERSE_LABEL} Execution-Sensitivity Stress Test Under Realistic Next-Close Execution with 10 bps Trading Costs",
        "tab:broader_execution_main",
        {
            "Final Equity": ".4f",
            "Ann. Return": ".4f",
            "Sharpe": ".4f",
            "Max DD": ".4f",
            "Ann. Vol.": ".4f",
            "Avg Daily Turnover": ".4f",
        },
    )
    (TABLE_DIR / "broader_execution_main.tex").write_text(realistic_table)

    sensitivity_table = latex_table(
        sensitivity_display,
        f"Final-Equity Sensitivity to Execution Timing and Trading Costs in the Fixed {UNIVERSE_LABEL} Stress Test",
        "tab:broader_execution_sensitivity",
        {
            "Same-close 0 bps": ".4f",
            "Next-close 10 bps": ".4f",
            "Next-close 25 bps": ".4f",
            "Delta ideal to 10 bps": ".4f",
            "Delta 10 to 25 bps": ".4f",
        },
    )
    (TABLE_DIR / "broader_execution_sensitivity.tex").write_text(sensitivity_table)

    realistic_curves = {
        result.strategy: result.equity
        for result in results
        if result.config == "next_close_10bps"
    }
    draw_equity_chart(realistic_curves, FIG_DIR / "broader_execution_curves.png")

    metadata = {
        "universe": UNIVERSE,
        "benchmark": BENCHMARK,
        "start_date": str(prices.index.min().date()),
        "end_date": str(prices.index.max().date()),
        "num_trading_days": int(len(prices)),
        "data_source_note": "Public daily OHLCV mirror snapshot downloaded from GitHub; all series truncated to the common overlap window.",
    }
    (RESULTS_DIR / "broader_execution_metadata.json").write_text(json.dumps(metadata, indent=2))
