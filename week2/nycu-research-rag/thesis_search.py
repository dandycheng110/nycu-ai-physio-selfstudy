#!/usr/bin/env python3
"""台灣博碩士論文檢索工具（113 學年度 open data 版）

資料來源：國家圖書館「臺灣博碩士論文」開放資料
    https://ndltd.ncl.edu.tw/opendata/113ndltd.csv
    （政府資料開放授權，約 17.7 MB、5.9 萬筆）

首次執行會自動下載 CSV 並快取到 data/113ndltd.csv，之後全程離線。

用法：
    python thesis_search.py "腦電" --limit 5
    python thesis_search.py "心率變異"
    python thesis_search.py "睡眠" --school 陽明
    python thesis_search.py "EEG" --dept 生醫 --limit 10
    python thesis_search.py --fields          # 印出資料集的實際欄位名
"""

import argparse
import sys
from pathlib import Path

import pandas as pd

# 資料快取位置：跟著這支程式走，不寫死絕對路徑
DATA_DIR = Path(__file__).resolve().parent / "data"
CSV_PATH = DATA_DIR / "113ndltd.csv"
CSV_URL = "https://ndltd.ncl.edu.tw/opendata/113ndltd.csv"


def download_csv():
    """下載 open data CSV。先寫到 .part 暫存檔，完整下載後才改名，避免中斷留下壞檔。"""
    import ssl

    import requests
    from requests.adapters import HTTPAdapter

    # TLS 相容性補丁：Python 3.13 起憑證檢查預設開啟 VERIFY_X509_STRICT，
    # 國圖網站的憑證鏈缺 Subject Key Identifier 會被誤判失敗（與 nycu_timetable.py 同款問題）。
    # 只關掉「嚴格模式」一個 flag，憑證仍完整驗證（不是 verify=False）。
    class _CompatAdapter(HTTPAdapter):
        def init_poolmanager(self, *args, **kwargs):
            ctx = ssl.create_default_context()
            ctx.verify_flags &= ~ssl.VERIFY_X509_STRICT
            kwargs["ssl_context"] = ctx
            return super().init_poolmanager(*args, **kwargs)

    session = requests.Session()
    session.mount("https://ndltd.ncl.edu.tw/", _CompatAdapter())

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    part_path = CSV_PATH.with_suffix(".csv.part")

    print(f"首次使用，下載論文資料中（約 17.7 MB）...", file=sys.stderr)
    print(f"  來源: {CSV_URL}", file=sys.stderr)

    resp = session.get(CSV_URL, stream=True, timeout=120)
    resp.raise_for_status()

    total = int(resp.headers.get("Content-Length", 0))
    done = 0
    with open(part_path, "wb") as f:
        for chunk in resp.iter_content(chunk_size=1 << 20):  # 1 MB 一塊
            f.write(chunk)
            done += len(chunk)
            if total:
                print(f"\r  進度: {done / total * 100:5.1f} %", end="", file=sys.stderr)
    print(file=sys.stderr)

    part_path.rename(CSV_PATH)  # 下載完整才轉正
    print(f"  已存到: {CSV_PATH}", file=sys.stderr)


def load_data() -> pd.DataFrame:
    """讀取快取的 CSV（沒有就先下載）。國圖的檔案是 UTF-8 with BOM，要用 utf-8-sig。"""
    if not CSV_PATH.exists():
        download_csv()
    df = pd.read_csv(CSV_PATH, encoding="utf-8-sig", dtype=str).fillna("")
    # 欄位名有時帶多餘空白，先清掉
    df.columns = [c.strip() for c in df.columns]
    return df


def find_col(df: pd.DataFrame, *keywords: str) -> str:
    """用關鍵字模糊比對欄位名（例：'論文名稱', '中文'），欄位名微調也不會壞。"""
    for col in df.columns:
        if all(kw in col for kw in keywords):
            return col
    return ""


def search(df: pd.DataFrame, keyword: str, school: str = "", dept: str = "") -> pd.DataFrame:
    """關鍵字比對：中英文論文名、系所、作者、指導教授。英文不分大小寫。"""
    search_cols = [
        find_col(df, "論文名稱", "中文"),
        find_col(df, "論文名稱", "外文"),
        find_col(df, "系所名稱"),
        find_col(df, "作者"),
        find_col(df, "指導教授"),
    ]
    search_cols = [c for c in search_cols if c]

    mask = pd.Series(False, index=df.index)
    for col in search_cols:
        mask |= df[col].str.contains(keyword, case=False, regex=False)
    result = df[mask]

    if school:
        col = find_col(df, "學校名稱")
        if col:
            result = result[result[col].str.contains(school, case=False, regex=False)]
    if dept:
        col = find_col(df, "系所名稱")
        if col:
            result = result[result[col].str.contains(dept, case=False, regex=False)]
    return result


def print_results(df_all: pd.DataFrame, hits: pd.DataFrame, keyword: str, limit: int):
    """對人友善的輸出：編號、論文名、學校系所、作者/指導教授、網址。"""
    c_title = find_col(df_all, "論文名稱", "中文")
    c_etitle = find_col(df_all, "論文名稱", "外文")
    c_school = find_col(df_all, "學校名稱")
    c_dept = find_col(df_all, "系所名稱")
    c_year = find_col(df_all, "畢業學年度")
    c_degree = find_col(df_all, "學位類別")
    c_author = find_col(df_all, "作者")
    c_advisor = find_col(df_all, "指導教授")
    c_url = find_col(df_all, "網址")

    total = len(hits)
    print(f"\n關鍵字「{keyword}」共找到 {total} 筆（113 學年度，顯示前 {min(limit, total)} 筆）")
    print("=" * 64)

    if total == 0:
        print("  沒有結果。可以試試：換個關鍵字（例：腦波 → 腦電）、拿掉 --school/--dept 過濾。")
        return

    for i, (_, row) in enumerate(hits.head(limit).iterrows(), start=1):
        title = row.get(c_title, "") or row.get(c_etitle, "")
        print(f"\n[{i}] {title}")
        if row.get(c_etitle) and row.get(c_title):
            print(f"    英文題名: {row[c_etitle]}")
        degree = row.get(c_degree, "")
        year = row.get(c_year, "")
        print(f"    {row.get(c_school, '')} {row.get(c_dept, '')}（{year} 學年度・{degree}）")
        print(f"    作者: {row.get(c_author, '')} | 指導教授: {row.get(c_advisor, '')}")
        if row.get(c_url):
            print(f"    全文連結: {row[c_url]}")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="台灣博碩士論文檢索（國圖 113 學年度 open data）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  %(prog)s "腦電" --limit 5
  %(prog)s "心率變異"
  %(prog)s "睡眠" --school 陽明
  %(prog)s "EEG" --dept 生醫
  %(prog)s --fields
        """,
    )
    parser.add_argument("keyword", nargs="?", default="",
                        help="關鍵字（比對中英文論文名、系所、作者、指導教授）")
    parser.add_argument("--limit", type=int, default=10, help="最多顯示幾筆（預設 10）")
    parser.add_argument("--school", default="", help="過濾學校名稱（例：陽明、台大）")
    parser.add_argument("--dept", default="", help="過濾系所名稱（例：生醫、資工）")
    parser.add_argument("--fields", action="store_true", help="印出資料集的實際欄位名後結束")
    args = parser.parse_args()

    if not args.keyword and not args.fields:
        parser.error("請給一個關鍵字，或用 --fields 看欄位")

    df = load_data()

    if args.fields:
        print(f"\n資料集: {CSV_PATH.name}（共 {len(df)} 筆）")
        print("實際欄位名:")
        for col in df.columns:
            print(f"  - {col}")
        return

    hits = search(df, args.keyword, school=args.school, dept=args.dept)
    print_results(df, hits, args.keyword, args.limit)


if __name__ == "__main__":
    main()
