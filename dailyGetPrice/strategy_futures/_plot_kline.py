# -*- coding: utf-8 -*-
"""
期货K线图绘制工具
================
为期货策略输出绘制近 N 根日K线图, 标注开仓位置。
"""
import os
import pandas as pd


def plot_futures_kline(bars, out_png, title, mark_idx=None, mark_direction="多",
                       img_bars=60):
    """绘制最近 img_bars 根日K线, 在 mark_idx 位置标注开仓箭头。

    Args:
        bars: Bar 对象列表 (含 date/o/h/l/c/v), 按 date 升序
        out_png: 输出 PNG 路径
        title: 图表标题
        mark_idx: 要标注的 K 线在 bars 中的索引 (None 表示不标注)
        mark_direction: "多" 或 "空", 决定箭头颜色和方向
        img_bars: 显示的 K 线根数
    """
    import mplfinance as mpf
    import matplotlib
    matplotlib.use("Agg")
    matplotlib.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
    matplotlib.rcParams["axes.unicode_minus"] = False
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D

    n = len(bars)
    start = max(0, n - img_bars)
    dc_bars = bars[start:]

    df = pd.DataFrame([{
        "date": b.date,
        "open": b.o, "high": b.h, "low": b.l, "close": b.c, "volume": b.v
    } for b in dc_bars])
    df["date"] = pd.to_datetime(df["date"])
    pdf = df.set_index("date")[["open", "high", "low", "close", "volume"]].copy()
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

    # 在 mark_idx 位置标注开仓箭头
    if mark_idx is not None:
        j = mark_idx - start
        if 0 <= j < len(dc_bars):
            b = dc_bars[j]
            H, L, C = float(b.h), float(b.l), float(b.c)
            rng = H - L
            off = max(rng * 0.30, C * 0.005)
            dates = df["date"].values
            if mark_direction == "多":
                # 多头开仓: 低点下方画红色上三角
                ax.scatter([dates[j]], [L - off], marker="^",
                           color="#d32f2f", s=80, zorder=5,
                           edgecolors="black", linewidths=0.5)
            else:
                # 空头开仓: 高点上方画绿色下三角
                ax.scatter([dates[j]], [H + off], marker="v",
                           color="#2e7d32", s=80, zorder=5,
                           edgecolors="black", linewidths=0.5)

    ax.set_title(title, fontsize=12, fontweight="bold")
    fig.savefig(out_png, dpi=100)
    plt.close(fig)
