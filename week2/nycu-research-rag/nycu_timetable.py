#!/usr/bin/env python3
"""NYCU 課程時間表 CLI 查詢工具 - 115 學年度"""

import argparse
import json
import sys
import requests

BASE_URL = "https://timetable.nycu.edu.tw/"

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
    "Referer": BASE_URL,
    "Origin": BASE_URL.rstrip("/"),
})

# --- TLS 相容性補丁（2026-08 加，原始邏輯完全未動）--------------------------
# Python 3.13 起憑證檢查預設開啟 VERIFY_X509_STRICT，而學校憑證鏈的根
# （TWCA Global Root CA）缺少 RFC 5280 要求的 Subject Key Identifier 欄位，
# 會被誤判成「certificate verify failed: Missing Subject Key Identifier」。
# 這裡只關掉「嚴格模式」那一個 flag，憑證本身仍會完整驗證（不是 verify=False）。
import ssl as _ssl
from requests.adapters import HTTPAdapter as _HTTPAdapter


class _TWCACompatAdapter(_HTTPAdapter):
    def init_poolmanager(self, *args, **kwargs):
        ctx = _ssl.create_default_context()
        ctx.verify_flags &= ~_ssl.VERIFY_X509_STRICT
        kwargs["ssl_context"] = ctx
        return super().init_poolmanager(*args, **kwargs)


SESSION.mount("https://timetable.nycu.edu.tw/", _TWCACompatAdapter())
# ---------------------------------------------------------------------------

# 星期對照
DAY_MAP = {"M": "一", "T": "二", "W": "三", "R": "四", "F": "五", "S": "六", "U": "日"}

# 學期名稱
SEM_NAME = {"1": "上學期", "2": "下學期", "X": "暑期"}


def api_post(endpoint, data=None):
    """POST to NYCU timetable API."""
    for attempt in range(3):
        try:
            r = SESSION.post(
                f"{BASE_URL}?r=main/{endpoint}",
                data=data or {},
                timeout=120,
            )
            r.raise_for_status()
            return r.json()
        except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError) as e:
            if attempt < 2:
                print(f"  (連線問題，重試中 {attempt+2}/3...)", file=sys.stderr)
                import time
                time.sleep(2)
            else:
                print(f"  (連線失敗: {type(e).__name__})", file=sys.stderr)
                return {}


def get_semesters():
    """取得所有可用學期."""
    return api_post("get_acysem")


def get_types(acysem):
    """取得課程類別 (學士/碩士/...)."""
    return api_post("get_type", {"flang": "zh-tw", "acysem": acysem, "acysemend": acysem})


def get_categories(ftype_uid, acysem):
    """取得所有類別 (一般學士班/一般研究所/在職專班...)."""
    return api_post("get_category", {
        "flang": "zh-tw", "ftype": ftype_uid,
        "acysem": acysem, "acysemend": acysem,
    })


def get_colleges(ftype_uid, acysem, fcategory="3*"):
    """取得學院列表."""
    return api_post("get_college", {
        "flang": "zh-tw", "ftype": ftype_uid,
        "fcategory": fcategory, "acysem": acysem, "acysemend": acysem,
    })


def get_deps(ftype_uid, college, acysem, fcategory="3*"):
    """取得系所列表."""
    return api_post("get_dep", {
        "flang": "zh-tw", "ftype": ftype_uid,
        "fcategory": fcategory, "fcollege": college,
        "acysem": acysem, "acysemend": acysem,
    })


def search_courses(acy, sem, dep_uid="**", teacher="", crsname="", cos_id=""):
    """搜尋課程."""
    option = "**"
    if teacher:
        option = "teaname"
    elif crsname:
        option = "crsname"
    elif cos_id:
        option = "cos_id"

    data = {
        "m_acy": acy, "m_sem": sem,
        "m_acyend": acy, "m_semend": sem,
        "m_dep_uid": dep_uid, "m_group": "**", "m_grade": "**",
        "m_class": "**", "m_option": option,
        "m_crsname": crsname or "**", "m_teaname": teacher or "**",
        "m_cos_id": cos_id or "**", "m_cos_code": "**",
        "m_crstime": "**", "m_crsoutline": "**",
        "m_costype": "**", "m_selcampus": "**",
    }
    return api_post("get_cos_list", data)


def parse_time(cos_time):
    """解析上課時間, e.g. 'M34W2-EE102[GF]' -> 可讀格式."""
    if not cos_time:
        return "未定"
    parts = []
    for segment in cos_time.split(","):
        seg = segment.strip()
        # 格式: DaySlots-Room[Campus]
        dash = seg.find("-")
        if dash > 0:
            time_part = seg[:dash]
            room_part = seg[dash + 1:]
        else:
            time_part = seg
            room_part = ""
        # 解析 time_part: M34, T56R2 等
        day_slots = []
        current_day = ""
        slots = ""
        for ch in time_part:
            if ch in DAY_MAP:
                if current_day and slots:
                    day_slots.append(f"週{DAY_MAP[current_day]} {slots}節")
                current_day = ch
                slots = ""
            else:
                slots += ch
        if current_day and slots:
            day_slots.append(f"週{DAY_MAP[current_day]} {slots}節")

        # 去掉 room 的 campus tag
        room = room_part.split("[")[0] if room_part else ""
        time_str = ", ".join(day_slots)
        if room:
            time_str += f" ({room})"
        parts.append(time_str)
    return " / ".join(parts)


def flatten_courses(raw):
    """從 API 回傳的巢狀結構中提取課程列表."""
    courses = []
    if not isinstance(raw, dict):
        return courses
    for dep_key, dep_data in raw.items():
        if not isinstance(dep_data, dict):
            continue
        dep_cname = dep_data.get("dep_cname", "")
        dep_ename = dep_data.get("dep_ename", "")
        for key, val in dep_data.items():
            if not isinstance(val, dict):
                continue
            for cid, c in val.items():
                if isinstance(c, dict) and "cos_cname" in c:
                    c["_dep_cname"] = dep_cname
                    c["_dep_ename"] = dep_ename
                    courses.append(c)
    return courses


def print_courses(courses, verbose=False):
    """格式化印出課程."""
    if not courses:
        print("  (無結果)")
        return

    # 去重: 同 cos_id + acy + sem 只留一筆
    seen = set()
    unique = []
    for c in courses:
        key = (c.get("acy"), c.get("sem"), c.get("cos_id"))
        if key not in seen:
            seen.add(key)
            unique.append(c)
    courses = unique

    # 按 cos_id 排序
    courses.sort(key=lambda c: c.get("cos_id", ""))
    print(f"  共 {len(courses)} 門課\n")

    for c in courses:
        cos_id = c.get("cos_id", "")
        name = c.get("cos_cname", "")
        ename = c.get("cos_ename", "")
        teacher = c.get("teacher", "")
        credit = c.get("cos_credit", "")
        cos_type = c.get("cos_type", "")
        time_str = parse_time(c.get("cos_time", ""))
        dep = c.get("_dep_cname", "")
        reg = c.get("reg_num", "")

        # 精簡信用顯示
        try:
            credit_f = float(credit)
            credit = str(int(credit_f)) if credit_f == int(credit_f) else str(credit_f)
        except (ValueError, TypeError):
            pass

        print(f"  {cos_id} | {name} ({ename})")
        print(f"         {credit}學分 {cos_type} | {teacher}")
        print(f"         {time_str}")
        if verbose:
            print(f"         系所: {dep} | 修課人數: {reg} | 永久課號: {c.get('cos_code','')}")
            if c.get("memo"):
                print(f"         備註: {c['memo']}")
        print()


def cmd_teacher(args):
    """搜尋老師開的課."""
    semesters = []
    if args.sem == "both":
        semesters = [("115", "1", "1151"), ("115", "2", "1152")]
    elif args.sem == "1":
        semesters = [("115", "1", "1151")]
    elif args.sem == "2":
        semesters = [("115", "2", "1152")]

    for acy, sem, label in semesters:
        print(f"\n{'='*60}")
        print(f"  115 學年度 {SEM_NAME[sem]} — 搜尋教師: {args.name}")
        print(f"{'='*60}")
        raw = search_courses(acy, sem, teacher=args.name)
        courses = flatten_courses(raw)
        print_courses(courses, verbose=args.verbose)


def cmd_dept(args):
    """列出系所開的全部課程."""
    semesters = []
    if args.sem == "both":
        semesters = [("115", "1", "1151"), ("115", "2", "1152")]
    elif args.sem == "1":
        semesters = [("115", "1", "1151")]
    elif args.sem == "2":
        semesters = [("115", "2", "1152")]

    for acy, sem, acysem in semesters:
        print(f"\n{'='*60}")
        print(f"  115 學年度 {SEM_NAME[sem]}")
        print(f"{'='*60}")

        # 搜尋所有類別 (學士/碩士/...) x 所有 category (一般/在職/...)
        types = get_types(acysem)
        found = False
        seen_deps = set()
        for t in types:
            uid = t["uid"]
            categories = get_categories(uid, acysem)
            if not isinstance(categories, dict):
                continue
            for cat_code, cat_name in categories.items():
                colleges = get_colleges(uid, acysem, fcategory=cat_code)
                if not isinstance(colleges, dict):
                    continue
                for college_code, college_name in colleges.items():
                    deps = get_deps(uid, college_code, acysem, fcategory=cat_code)
                    if not isinstance(deps, dict):
                        continue
                    for dep_uid, dep_name in deps.items():
                        if dep_uid in seen_deps:
                            continue
                        dep_str = dep_name if isinstance(dep_name, str) else str(dep_name)
                        if args.query.lower() in dep_str.lower():
                            seen_deps.add(dep_uid)
                            print(f"\n  >> {dep_str} ({college_name} / {t['cname']})")
                            print(f"  {'-'*50}")
                            raw = search_courses(acy, sem, dep_uid=dep_uid)
                            courses = flatten_courses(raw)
                            print_courses(courses, verbose=args.verbose)
                            found = True
        if not found:
            print(f"  找不到符合 '{args.query}' 的系所")


def cmd_search(args):
    """用課程名稱搜尋."""
    semesters = []
    if args.sem == "both":
        semesters = [("115", "1", "1151"), ("115", "2", "1152")]
    elif args.sem == "1":
        semesters = [("115", "1", "1151")]
    elif args.sem == "2":
        semesters = [("115", "2", "1152")]

    for acy, sem, label in semesters:
        print(f"\n{'='*60}")
        print(f"  115 學年度 {SEM_NAME[sem]} — 搜尋課程: {args.query}")
        print(f"{'='*60}")
        raw = search_courses(acy, sem, crsname=args.query)
        courses = flatten_courses(raw)
        print_courses(courses, verbose=args.verbose)


def cmd_outline(args):
    """查詢課程大綱."""
    cos_id = args.cos_id
    sem = args.sem if args.sem != "both" else None

    # 如果沒指定學期，先試下學期再試上學期 (通常查的是當前/下學期)
    semesters_to_try = []
    if sem:
        semesters_to_try = [(sem, f"115{sem}")]
    else:
        semesters_to_try = [("2", "1152"), ("1", "1151")]

    base = None
    found_sem = None
    for s, _ in semesters_to_try:
        base = api_post("getCrsOutlineBase", {"acy": "115", "sem": s, "cos_id": cos_id, "lang": "zh-tw"})
        if base and base.get("cos_name"):
            found_sem = s
            break

    if not base or not base.get("cos_name"):
        print(f"  找不到課號 {cos_id} 的課程大綱")
        return

    desc = api_post("getCrsOutlineDescription", {"acy": "115", "sem": found_sem, "cos_id": cos_id, "lang": "zh-tw"})
    syllabus = api_post("getCrsOutlineSyllabuses", {"acy": "115", "sem": found_sem, "cos_id": cos_id, "lang": "zh-tw"})

    # 基本資訊
    print(f"\n{'='*60}")
    print(f"  {base.get('cos_name', '')} ({base.get('cos_eng_name', '')})")
    print(f"{'='*60}")
    print(f"  課號: {cos_id} | 永久課號: {base.get('cos_code', '')}")
    print(f"  學期: 115 {SEM_NAME.get(found_sem, found_sem)}")
    print(f"  教師: {base.get('Instructors', base.get('tea_name', ''))}")
    print(f"  系所: {base.get('dep_name', '')} ({base.get('depEName', '')})")
    print(f"  學分: {base.get('cos_credit', '')} | {base.get('sel_type_name', '')}")
    print(f"  時間: {parse_time(base.get('cos_time', ''))}")
    print()

    # 課程描述
    if desc:
        if desc.get("crs_prerequisite"):
            print(f"  先修條件: {desc['crs_prerequisite']}")
        if desc.get("crs_outline"):
            outline_text = desc["crs_outline"]
            print(f"\n  【課程目標】")
            for line in outline_text.split("\n"):
                line = line.strip()
                if line:
                    print(f"  {line}")
        if desc.get("crs_textbook"):
            print(f"\n  【教科書】")
            for line in desc["crs_textbook"].split("\n"):
                line = line.strip()
                if line:
                    print(f"  {line}")
        if desc.get("crs_exam_score"):
            print(f"\n  【評分方式】")
            for line in desc["crs_exam_score"].split("\n"):
                line = line.strip()
                if line:
                    print(f"  {line}")
        if desc.get("crs_teach_method"):
            print(f"\n  【教學方法】")
            for line in desc["crs_teach_method"].split("\n"):
                line = line.strip()
                if line:
                    print(f"  {line}")
        if desc.get("crs_meeting_time"):
            print(f"\n  Office Hours: {desc['crs_meeting_time']}")
        if desc.get("crs_meeting_place"):
            print(f"  Office 地點: {desc['crs_meeting_place']}")
        if desc.get("crs_contact"):
            print(f"  聯絡方式: {desc['crs_contact']}")

    # 每週進度
    if syllabus and isinstance(syllabus, list) and len(syllabus) > 0:
        print(f"\n  {'─'*50}")
        print(f"  【每週進度】")
        print(f"  {'─'*50}")
        print(f"  {'週次':<6} {'日期':<16} 主題")
        print(f"  {'─'*50}")
        for week in syllabus:
            wk = week.get("week_id", "")
            date = week.get("class_date", "")
            topic = week.get("class_data", "").strip()
            print(f"  {wk:<6} {date:<16} {topic}")

    print()


def cmd_colleges(args):
    """列出所有學院和系所."""
    acysem = f"115{args.sem}" if args.sem != "both" else "1151"
    types = get_types(acysem)
    for t in types:
        print(f"\n{'='*60}")
        print(f"  {t['cname']} ({t['ename']})")
        print(f"{'='*60}")
        categories = get_categories(t["uid"], acysem)
        if not isinstance(categories, dict):
            continue
        for cat_code, cat_name in categories.items():
            colleges = get_colleges(t["uid"], acysem, fcategory=cat_code)
            if not isinstance(colleges, dict):
                continue
            for code, name in colleges.items():
                print(f"\n  [{code}] {name}")
                deps = get_deps(t["uid"], code, acysem, fcategory=cat_code)
                if isinstance(deps, dict):
                    for dep_uid, dep_name in deps.items():
                        dep_str = dep_name if isinstance(dep_name, str) else str(dep_name)
                        print(f"      {dep_str}")


def main():
    parser = argparse.ArgumentParser(
        description="NYCU 課程時間表 CLI (115 學年度)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例:
  %(prog)s teacher 林         # 搜尋姓林的老師 (上下學期)
  %(prog)s teacher 黃育綸 -s 1  # 搜尋特定老師 (上學期)
  %(prog)s dept 資工           # 列出資工系所有課
  %(prog)s search 機器學習     # 搜尋課程名稱
  %(prog)s outline 132601     # 查課程大綱 (用課號)
  %(prog)s o 535310 -s 1      # 查課程大綱 (指定上學期)
  %(prog)s colleges            # 列出所有學院/系所
        """,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # 共用參數
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("-s", "--sem", default="both", choices=["1", "2", "both"],
                        help="學期: 1=上, 2=下, both=兩學期 (預設: both)")
    common.add_argument("-v", "--verbose", action="store_true",
                        help="顯示詳細資訊 (系所/修課人數/備註)")

    # teacher
    p_teacher = sub.add_parser("teacher", help="用教師姓名搜尋", aliases=["t"], parents=[common])
    p_teacher.add_argument("name", help="教師姓名 (可部分)")
    p_teacher.set_defaults(func=cmd_teacher)

    # dept
    p_dept = sub.add_parser("dept", help="列出系所全部課程", aliases=["d"], parents=[common])
    p_dept.add_argument("query", help="系所關鍵字, e.g. 資工, EE, 電機")
    p_dept.set_defaults(func=cmd_dept)

    # search
    p_search = sub.add_parser("search", help="用課程名稱搜尋", aliases=["s"], parents=[common])
    p_search.add_argument("query", help="課程名稱關鍵字")
    p_search.set_defaults(func=cmd_search)

    # outline
    p_outline = sub.add_parser("outline", help="查詢課程大綱 (用課號)", aliases=["o"], parents=[common])
    p_outline.add_argument("cos_id", help="課號, e.g. 132601, 535310")
    p_outline.set_defaults(func=cmd_outline)

    # colleges
    p_colleges = sub.add_parser("colleges", help="列出所有學院與系所", aliases=["c"], parents=[common])
    p_colleges.set_defaults(func=cmd_colleges)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
