# -*- coding: utf-8 -*-
"""
股票数据共享抓取模块
===================
一次性并发抓取所有成分股的日线数据, 供多个策略脚本共享, 避免重复抓取。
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
CONS_CSV = os.path.join(BASE_DIR, "strategy_stocks", "932000cons.csv")

MAX_RETRY = 2
WORKERS = 15


def _to_sina_symbol(code: str) -> str:
    if code.startswith(("6", "9")):
        return f"sh{code}"
    return f"sz{code}"


def _fetch_one(code, start_date, end_date):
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


def load_cons(csv_path=CONS_CSV):
    """从成分股 CSV 加载代码和名称"""
    codes = []
    name_dict = {}
    if not os.path.exists(csv_path):
        return codes, name_dict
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


def fetch_all_stocks(csv_path=CONS_CSV, lookback_days=120, progress_cb=None):
    """一次性并发抓取所有成分股日线数据。

    Args:
        csv_path: 成分股 CSV 路径
        lookback_days: 回看天数(日历日), 决定 start_date
        progress_cb: 进度回调 fn(done, total, code, name, ok) 可选

    Returns:
        {code: df} dict, df 含列 date/open/high/low/close/volume
    """
    codes, name_dict = load_cons(csv_path)
    if not codes:
        return {}

    today = datetime.date.today()
    start_date = (today - datetime.timedelta(days=lookback_days)).strftime("%Y%m%d")
    end_date = today.strftime("%Y%m%d")

    # V8 预热
    try:
        from py_mini_racer import MiniRacer
        MiniRacer()
    except Exception:
        _fetch_one(codes[0], start_date, end_date)

    results = {}
    total = len(codes)
    done = 0

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = {}
        for code in codes:
            f = pool.submit(_fetch_one, code, start_date, end_date)
            futures[f] = (code, name_dict.get(code, code))

        for f in as_completed(futures):
            code, name = futures[f]
            done += 1
            try:
                df = f.result()
            except Exception:
                df = None
            if df is not None:
                results[code] = df
            if progress_cb:
                progress_cb(done, total, code, name, df is not None)

    return results
