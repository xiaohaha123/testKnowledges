# -*- coding: utf-8 -*-
"""
期货 CSV 去重清理脚本 (一次性)
============================
扫描 output_futures 目录下所有品种 CSV, 按日期去重, 保留最后一条, 写回。
用法: python clean_futures_csv.py
"""
import os
import glob

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "output_futures")


def clean_csv(path):
    """读取 CSV, 按日期去重, 写回"""
    with open(path, encoding="utf-8-sig") as f:
        lines = f.readlines()
    orig_count = len(lines)
    if orig_count == 0:
        return 0, 0

    seen = {}
    for line in lines:
        line = line.strip()
        if not line:
            continue
        parts = line.split(",")
        if len(parts) < 3:
            continue
        date = parts[2]
        seen[date] = line

    sorted_lines = [seen[k] for k in sorted(seen.keys())]
    new_count = len(sorted_lines)
    if new_count == orig_count:
        return orig_count, new_count

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(sorted_lines) + "\n")
    return orig_count, new_count


def main():
    if not os.path.isdir(OUTPUT_DIR):
        print(f"目录不存在: {OUTPUT_DIR}")
        return
    csvs = glob.glob(os.path.join(OUTPUT_DIR, "*.csv"))
    csvs = [c for c in csvs if not os.path.basename(c).startswith("futures_main_daily")
            and not os.path.basename(c).startswith("main_contracts")]
    print(f"扫描 {len(csvs)} 个品种 CSV...")
    cleaned = 0
    total_removed = 0
    for c in csvs:
        orig, new = clean_csv(c)
        if orig != new:
            removed = orig - new
            total_removed += removed
            cleaned += 1
            print(f"  {os.path.basename(c)}: {orig} -> {new} 行 (去除 {removed} 重复)")
    print(f"\n完成: 清理 {cleaned}/{len(csvs)} 个文件, 共去除 {total_removed} 行重复")
    if cleaned == 0:
        print("所有 CSV 均无重复, 无需清理")


if __name__ == "__main__":
    main()
