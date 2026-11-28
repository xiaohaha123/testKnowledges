# -*- coding: utf-8 -*-
"""
输出昨天涨停、今天收盘下跌的股票
================================
联网获取中证2000成分股日线数据(不下载到本地), 对每只股票判断:
  昨日涨幅 >= 9.5% (涨停) 且 今日收盘 < 昨日收盘 (下跌)
输出: limit_up_then_down.md (列表, 无命中则输出空文件)

用法:
  python -m strategy_stocks.get_limit_up_then_down
  python -m strategy_stocks.get_limit_up_then_down 000852   # 也可指定其他指数代码
"""

import os
import sys
import datetime
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import akshare as ak
except ImportError as e:
    sys.exit(f"缺少依赖: {e.name}\n请运行: pip install akshare")

import requests
_orig_request = requests.Session.request
def _patched_request(self, method, url, **kwargs):
    if kwargs.get("timeout") is None:
        kwargs["timeout"] = 15
    return _orig_request(self, method, url, **kwargs)
requests.Session.request = _patched_request


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "output_stocks")

MAX_RETRY = 2
DEFAULT_INDEX = "932000"
WORKERS = 20

LIMIT_UP_CHG = 9.5


def _to_sina_symbol(code: str) -> str:
    if code.startswith(("6", "9")):
        return f"sh{code}"
    return f"sz{code}"


def _fetch_stock_daily(code: str, start_date: str, end_date: str):
    sina_sym = _to_sina_symbol(code)
    for attempt in range(1, MAX_RETRY + 1):
        try:
            df = ak.stock_zh_a_daily(symbol=sina_sym, start_date=start_date,
                                     end_date=end_date, adjust="qfq")
            if df is not None and len(df) > 0:
                return df
        except Exception:
            if attempt < MAX_RETRY:
                time.sleep(2)
    return None


def _check_one(code, name, df):
    if df is None or len(df) < 3:
        return None
    df = df.sort_values("date").reset_index(drop=True)
    last = df.iloc[-1]
    prev = df.iloc[-2]
    cur_close = last["close"]
    prev_close = prev["close"]
    latest_date = str(last["date"])
    prev_date = str(prev["date"])

    prev_chg = (prev_close - df.iloc[-3]["close"]) / df.iloc[-3]["close"] * 100
    cur_chg = (cur_close - prev_close) / prev_close * 100

    if prev_chg >= LIMIT_UP_CHG and cur_close < prev_close:
        return (code, name, latest_date, prev_date,
                cur_close, prev_close, cur_chg, prev_chg, df)
    return None


def _load_cons_from_csv(csv_path: str):
    codes = []
    name_dict = {}
    with open(csv_path, encoding="utf-8-sig") as f:
        header = f.readline()
        for line in f:
            parts = line.strip().split(",")
            if len(parts) < 6:
                continue
            code = parts[4].strip()
            name = parts[5].strip()
            if code and code.startswith(("00", "60")):
                codes.append(code)
                name_dict[code] = name
    return codes, name_dict


def run_limit_up_then_down(cons_csv_path: str = None, stock_data: dict = None):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    today = datetime.date.today()
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    if cons_csv_path and os.path.exists(cons_csv_path):
        print(f"从本地文件读取成分股: {cons_csv_path}")
        codes, name_dict = _load_cons_from_csv(cons_csv_path)
    else:
        print(f"联网获取中证2000({DEFAULT_INDEX})成分股...")
        try:
            cons_df = ak.index_stock_cons_csindex(symbol=DEFAULT_INDEX)
        except Exception as e:
            sys.exit(f"获取成分股失败: {e}")
        codes = cons_df.iloc[:, 4].astype(str).tolist()
        names = cons_df.iloc[:, 5].astype(str).tolist()
        name_dict = dict(zip(codes, names))
        codes = [c for c in codes if c.startswith(("00", "60"))]
    total = len(codes)
    print(f"共 {total} 只成分股")

    if stock_data is None:
        from _stock_data import fetch_all_stocks
        print("自抓数据...")
        stock_data = fetch_all_stocks(cons_csv_path or CONS_CSV, lookback_days=90)

    print(f"开始分析 {len(stock_data)} 只股票...\n")

    hits = []
    done = 0

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {}
        for code in codes:
            sname = name_dict.get(code, code)
            df = stock_data.get(code)
            if df is None:
                continue
            f = pool.submit(_check_one, code, sname, df)
            futures[f] = (code, sname)

        for f in as_completed(futures):
            code, sname = futures[f]
            done += 1
            try:
                result = f.result()
            except Exception:
                result = None

            if result is not None:
                hits.append(result)
                print(f"[{done}/{total}] {code} {sname}  命中! "
                      f"昨涨停{result[7]:.2f}% 今收{result[4]:.2f} 跌{result[6]:.2f}%")
            else:
                print(f"[{done}/{total}] {code} {sname}  —")

    out_path = os.path.join(OUTPUT_DIR, "limit_up_then_down.md")
    img_dir = os.path.join(OUTPUT_DIR, "limit_up_then_down_img")
    if hits:
        os.makedirs(img_dir, exist_ok=True)
        for f in os.listdir(img_dir):
            if f.endswith(".png"):
                try:
                    os.remove(os.path.join(img_dir, f))
                except OSError:
                    pass
    with open(out_path, "w", encoding="utf-8") as f:
        if hits:
            hits.sort(key=lambda x: x[6])
            f.write("# 昨日涨停今日下跌股票\n\n")
            f.write(f"- 指数: 中证2000\n")
            f.write(f"- 生成时间: {now}\n")
            f.write(f"- 检查股票数: {total}\n")
            f.write(f"- 命中股票数: {len(hits)}\n\n")
            f.write("| 股票代码 | 名称 | 涨停日 | 今日日期 | 昨日收盘 | 今日收盘 | "
                    "昨日涨幅 | 今日涨幅 |\n")
            f.write("| --- | --- | --- | --- | --- | --- | --- | --- |\n")
            for code, sname, today_date, yest_date, cur_close, prev_close, cur_chg, prev_chg, _ in hits:
                f.write(f"| {code} | {sname} | {yest_date} | {today_date} | "
                        f"{prev_close:.2f} | {cur_close:.2f} | "
                        f"{prev_chg:.2f}% | {cur_chg:.2f}% |\n")
            names = ",".join(sname for _, sname, *_ in hits)
            f.write(f"\n**命中股票名称:** {names}\n\n")
            f.write("## 命中股票K线图\n\n")
            try:
                from _plot_kline import plot_stock_kline
                for code, sname, today_date, yest_date, cur_close, prev_close, cur_chg, prev_chg, df in hits:
                    png_name = f"{code}_{sname}.png"
                    png_path = os.path.join(img_dir, png_name)
                    title = f"{code} {sname}  {today_date}  昨涨停{prev_chg:.1f}% 今跌{cur_chg:.1f}%"
                    try:
                        plot_stock_kline(df, png_path, title, mark_idx=len(df)-1)
                        f.write(f"### {code} {sname}\n\n")
                        f.write(f"![{code} {sname}](limit_up_then_down_img/{png_name})\n\n")
                    except Exception as e:
                        f.write(f"### {code} {sname}\n\n[绘图失败: {e}]\n\n")
            except ImportError:
                pass
        else:
            f.write("")

    print(f"\n{'='*60}")
    print(f"检查完成: {total}只, 命中{len(hits)}只")
    if hits:
        hits.sort(key=lambda x: x[6])
        print(f"\n昨日涨停今日下跌: {len(hits)} 只")
        for code, sname, today_date, yest_date, cur_close, prev_close, cur_chg, prev_chg, _ in hits:
            print(f"  {code} {sname}  昨涨停{prev_chg:.2f}% 今收{cur_close:.2f} "
                  f"跌{cur_chg:.2f}%")
    else:
        print("无命中股票")
    print(f"报告: {out_path}")


if __name__ == "__main__":
    cons_csv = sys.argv[1] if len(sys.argv) > 1 else None
    run_limit_up_then_down(cons_csv)
