#!/usr/bin/env python3
"""时长 / 字数 / 页数 三向换算。

用法：
    python word_budget.py --minutes 45 --genre lecture
    python word_budget.py --words 9000 --genre party
    python word_budget.py --minutes 8 --genre demo --struct-pages 5 --json

输出的四个数同源：总字数、内容页数、每页备注字数、总页数。
任一参数变更都要重跑本脚本，不要心算。
"""

from __future__ import annotations

import argparse
import json
import sys

# 体裁 -> ((语速下限, 语速上限), (最小分钟/页, 最大分钟/页))
GENRES = {
    "party": ((170, 190), (2.5, 3.0)),      # 党课、正式讲话、宣读式
    "lecture": ((200, 220), (2.0, 2.5)),    # 培训授课、工作汇报
    "report": ((200, 220), (2.0, 2.5)),     # 年度总结、述职
    "demo": ((240, 260), (0.5, 1.0)),       # 说课、路演、主持
    "roundtable": ((180, 200), (3.0, 4.0)),  # 座谈、圆桌
}

GENRE_LABEL = {
    "party": "党课 / 正式讲话",
    "lecture": "培训授课",
    "report": "工作汇报",
    "demo": "说课 / 路演",
    "roundtable": "座谈 / 圆桌",
}


def budget(minutes: float | None, words: int | None, genre: str, struct_pages: int) -> dict:
    (rate_lo, rate_hi), (dens_lo, dens_hi) = GENRES[genre]

    if minutes is None:
        if words is None:
            raise ValueError("必须给出 --minutes 或 --words 之一")
        minutes_lo, minutes_hi = words / rate_hi, words / rate_lo
        minutes_mid = (minutes_lo + minutes_hi) / 2
    else:
        minutes_mid = minutes
        words_lo, words_hi = minutes * rate_lo, minutes * rate_hi

    words_lo = minutes_mid * rate_lo
    words_hi = minutes_mid * rate_hi

    # 分钟/页越大，页数越少
    content_lo = max(1, round(minutes_mid / dens_hi))
    content_hi = max(1, round(minutes_mid / dens_lo))

    # 每页分配时长 -> 每页备注字数
    note_lo = round((minutes_mid / content_hi) * rate_lo)
    note_hi = round((minutes_mid / content_lo) * rate_hi)

    return {
        "genre": genre,
        "genre_label": GENRE_LABEL[genre],
        "minutes": round(minutes_mid, 1),
        "minutes_range": [round(minutes_lo, 1), round(minutes_hi, 1)] if words is not None else None,
        "rate": [rate_lo, rate_hi],
        "words_range": [round(words_lo), round(words_hi)],
        "content_pages": [content_lo, content_hi],
        "struct_pages": struct_pages,
        "total_pages": [content_lo + struct_pages, content_hi + struct_pages],
        "note_chars_per_page": [note_lo, note_hi],
    }


def report(b: dict) -> str:
    lo_w, hi_w = b["words_range"]
    lo_p, hi_p = b["content_pages"]
    lo_t, hi_t = b["total_pages"]
    lo_n, hi_n = b["note_chars_per_page"]
    lines = [
        f"体裁：{b['genre_label']}（{b['rate'][0]}–{b['rate'][1]} 字/分钟）",
        f"时长：{b['minutes']} 分钟",
        f"讲稿字数：{lo_w:,} – {hi_w:,} 字（建议取中值 {(lo_w + hi_w) // 2:,}）",
        f"内容页：{lo_p} – {hi_p} 页；加结构页 {b['struct_pages']} 页，总 {lo_t} – {hi_t} 页",
        f"每页备注：{lo_n} – {hi_n} 字",
    ]
    if b["minutes_range"]:
        lines.insert(1, f"按字数反算时长：{b['minutes_range'][0]} – {b['minutes_range'][1]} 分钟")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="时长 / 字数 / 页数三向换算")
    ap.add_argument("--minutes", type=float, help="目标时长（分钟）")
    ap.add_argument("--words", type=int, help="讲稿字数")
    ap.add_argument("--genre", default="lecture", choices=sorted(GENRES), help="体裁")
    ap.add_argument("--struct-pages", type=int, default=4, help="结构页数（封面/目录/章节/封底），默认 4")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    args = ap.parse_args(argv)

    try:
        b = budget(args.minutes, args.words, args.genre, args.struct_pages)
    except ValueError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    print(json.dumps(b, ensure_ascii=False, indent=2) if args.json else report(b))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())