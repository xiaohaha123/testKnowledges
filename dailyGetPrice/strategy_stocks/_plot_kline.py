# -*- coding: utf-8 -*-
"""
股票K线图绘制工具
================
为股票策略输出绘制近 N 根日K线图, 标注突破/命中位置。
三个股票策略脚本共用此模块。
"""
import os
import pandas as pd


def plot_stock_kline(df, out_png, title, mark_idx=None, mark_color="#d32f2f",
                     img_bars=60):
    """绘制最近 img_bars 根日K线, 在 mark_idx 位置标注箭头。

    Args:
        df: 含列 date/open/high/low/close/volume 的 DataFrame (按 date 升序)
        out_png: 输出 PNG 路径
        title: 图表标题
        mark_idx: 要标注的 K 线在 df 中的索引 (None 表示不标注)
        mark_color: 标注颜色
        img_bars: 显示的 K 线根数
    """
    import mplfinance as mpf
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    matplotlib.rcParams["axes.unicode_minus"] = False
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    n = len(df)
    start = max(0, n - img_bars)
    dc = df.iloc[start:].copy()
    dc["date"] = pd.to_datetime(dc["date"])
    pdf = dc.set_index("date")[["open", "high", "low", "close", "volume"]].copy()
    pdf.columns = ["Open", "High", "Low", "Close", "Volume"]
    pdf = pdf.astype(float)

    mc = mpf.make_marketcolors(up="#d32f2f", down="#2e7d32",
                               edge="inherit", wick="inherit")
    style = mpf.make_mpf_style(base_mpf_style="charles", marketcolors=mc,
                               rc={"font.sans-serif": ["Microsoft YaHei", "SimHei"],
                                   "axes.unicode_minus": False})
    fig, axes = mpf.plot(pdf, type="candle", style=style, figsize=(14, 7.8),
                         returnfig=True, tight_layout=True)
    ax = axes[0]
    ax.yaxis.tick_left()
    ax.spines["right"].set_visible(False)

    # 在 mark_idx 位置标注箭头 (突破日)
    if mark_idx is not None:
        j = mark_idx - start
        if 0 <= j < len(dc):
            row = dc.iloc[j]
            H = float(row["high"])
            L = float(row["low"])
            C = float(row["close"])
            rng = H - L
            off = max(rng * 0.30, C * 0.005)
            dates = dc["date"].values
            # 突破日: 低点下方画红色上三角
            ax.scatter([dates[j]], [L - off], marker="^",
                       color=mark_color, s=80, zorder=5,
                       edgecolors="black", linewidths=0.5)

    ax.set_title(title, fontsize=12, fontweight="bold")
    fig.savefig(out_png, dpi=100)
    plt.close(fig)
