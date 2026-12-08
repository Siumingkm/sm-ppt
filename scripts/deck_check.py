#!/usr/bin/env python3
"""对 PPT 制作清单做一次机械体检。

用法：
    python deck_check.py manifest.json
    python deck_check.py manifest.json --json

清单格式（manifest.json）：
{
  "title": "校团委2026年度工作总结",
  "minutes": 50,
  "genre": "lecture",
  "slides": [
    {"page": 1, "type": "cover",   "image": "s01.png", "note_chars": 120, "bullet_lines": 2},
    {"page": 2, "type": "toc",     "image": "s02.png", "note_chars": 90,  "bullet_lines": 6},
    {"page": 3, "type": "section", "image": "s03.png", "note_chars": 80,  "bullet_lines": 1},
    {"page": 4, "type": "content", "image": null,      "note_chars": 260, "bullet_lines": 4},
    {"page": 5, "type": "data",    "image": null,      "note_chars": 240, "bullet_lines": 3},
    {"page": 6, "type": "closing", "image": "s06.png", "note_chars": 60,  "bullet_lines": 1}
  ]
}

type 取值：cover / toc / section / content / data / closing
可选字段："partial": true 表示清单只是节选，跳过结构完整性、总字数与总页数校验。
检查项：结构页配图、要点行数上限、备注缺失、备注字数分布、总字数与时长匹配、总页数区间。
退出码：有 error 返回 1，仅有 warning 返回 0。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from word_budget import GENRES, GENRE_LABEL, budget  # noqa: E402

STRUCT_TYPES = {"cover", "toc", "section", "closing"}
KNOWN_TYPES = STRUCT_TYPES | {"content", "data"}
MAX_LINES = 5


def check(manifest: dict) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    slides = manifest.get("slides") or []

    if not slides:
        return ["清单里没有 slides"], []

    minutes = float(manifest.get("minutes") or 0)
    genre = manifest.get("genre", "lecture")
    if genre not in GENRES:
        warnings.append(f"未知体裁 {genre}，按 lecture 处理")
        genre = "lecture"
    if minutes <= 0:
        warnings.append("未给出 minutes，跳过时长与字数校验")

    kinds: dict[str, int] = {}
    for s in slides:
        t = s.get("type", "content")
        kinds[t] = kinds.get(t, 0) + 1
        page = s.get("page", "?")

        if t not in KNOWN_TYPES:
            warnings.append(f"p{page} 类型 {t!r} 未知，按 content 处理")

        if t in STRUCT_TYPES:
            if not s.get("image"):
                errors.append(f"p{page}（{t}）是结构页，缺少配图")
            if not s.get("note_chars"):
                errors.append(f"p{page}（{t}）缺少备注（串场词）")
        else:
            lines = s.get("bullet_lines", 0)
            if lines > MAX_LINES:
                errors.append(f"p{page} 有 {lines} 行要点，超过 {MAX_LINES} 行上限，应拆页")
            if not s.get("note_chars"):
                errors.append(f"p{page} 备注为空")
            if t == "data" and s.get("image"):
                warnings.append(f"p{page} 是数据页却配了插图，建议改用图表")

    partial = bool(manifest.get("partial"))
    if partial:
        warnings.append("清单标记为 partial（节选），跳过结构完整性、总字数与总页数校验")

    for must in ("cover", "toc", "section", "closing"):
        if not partial and kinds.get(must, 0) == 0:
            errors.append(f"整份缺少 {must} 类型页面")
    if kinds.get("cover", 0) > 1:
        warnings.append(f"有 {kinds['cover']} 页封面，确认是否重复")
    if kinds.get("closing", 0) > 1:
        warnings.append(f"有 {kinds['closing']} 页封底，确认是否重复")

    # 备注字数分布（只比内容页，结构页串场词天然短）
    body_notes = [s.get("note_chars", 0) for s in slides
                  if s.get("type", "content") not in STRUCT_TYPES and s.get("note_chars")]
    if body_notes:
        avg = sum(body_notes) / len(body_notes)
        if avg > 0:
            for s in slides:
                if s.get("type", "content") in STRUCT_TYPES:
                    continue
                n = s.get("note_chars", 0)
                if not n:
                    continue
                if n < avg * 0.5:
                    warnings.append(f"p{s.get('page')} 备注 {n} 字，明显少于均值 {avg:.0f}，可能讲太快")
                elif n > avg * 2:
                    warnings.append(f"p{s.get('page')} 备注 {n} 字，超过均值两倍，可能一页讲太久")

    if partial:
        return errors, warnings

    # 总字数与时长（含结构页串场词）
    if minutes > 0:
        total_note = sum(s.get("note_chars", 0) for s in slides)
        b = budget(minutes, None, genre, 0)
        lo_w, hi_w = b["words_range"]
        mid = (lo_w + hi_w) / 2
        dev = (total_note - mid) / mid if mid else 0
        if abs(dev) > 0.30:
            errors.append(
                f"备注共 {total_note:,} 字，目标时长 {minutes:g} 分钟对应 {lo_w:,}–{hi_w:,} 字，"
                f"偏差 {dev:+.0%}，照读会明显超时或不够"
            )
        elif abs(dev) > 0.15:
            warnings.append(
                f"备注共 {total_note:,} 字，与 {minutes:g} 分钟目标（{lo_w:,}–{hi_w:,} 字）偏差 {dev:+.0%}"
            )

        # 总页数
        lo_t, hi_t = b["total_pages"]
        n_pages = len(slides)
        if n_pages < lo_t or n_pages > hi_t:
            warnings.append(
                f"共 {n_pages} 页，{GENRE_LABEL[genre]} {minutes:g} 分钟的建议区间是 {lo_t}–{hi_t} 页"
            )

    return errors, warnings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="PPT 制作清单体检")
    ap.add_argument("manifest", help="清单 JSON 路径")
    ap.add_argument("--json", action="store_true", help="输出 JSON 报告")
    args = ap.parse_args(argv)

    raw = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    errors, warnings = check(raw)

    if args.json:
        print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings}, ensure_ascii=False, indent=2))
    else:
        print(f"标题：{raw.get('title', '(未命名)')}　页数：{len(raw.get('slides') or [])}")
        for e in errors:
            print(f"[x] {e}")
        for w in warnings:
            print(f"[!] {w}")
        if not errors and not warnings:
            print("[OK] 全部检查通过")
        else:
            print(f"\n结论：{len(errors)} 个错误，{len(warnings)} 个提醒")

    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())