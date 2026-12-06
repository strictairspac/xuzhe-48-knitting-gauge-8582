#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""后身花样纸页排版 + 领页记录对账工具（棉针手作）。

领域常量（来自工单）：
  后身 72 行；每 9 行一花（共 8 花）；每页最多印 24 行；
  两面不套印 => 每个行号在整单中只属于一个印页，行段不重叠、不重印。

子命令：
  plan                       输出满足“整花不跨页 + 用纸最少”的排页表（Markdown）
  plan --json                输出结构化排法 JSON
  reconcile <ledger.json>    按版本化排法对账领页记录，输出新页“还需织”行段
  reconcile <ledger.json> --json

台账 JSON 结构见 tools/sample_claims.json。
仅使用 Python 标准库。
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from typing import Any

TOTAL_ROWS = 72
FLOWER_ROWS = 9
PAGE_CAP = 24
FLOWER_COUNT = TOTAL_ROWS // FLOWER_ROWS  # 8


# ---------- 基础换算 ----------

def flower_of(row: int) -> tuple[int, int]:
    """行号 -> (花号 1..8, 花内第几行 1..9)。"""
    k = (row - 1) // FLOWER_ROWS + 1
    local = row - (k - 1) * FLOWER_ROWS
    return k, local


def flower_interval(flower: int) -> tuple[int, int]:
    return (flower - 1) * FLOWER_ROWS + 1, flower * FLOWER_ROWS


def segments(s: int, e: int) -> list[dict[str, Any]]:
    """把连续行段 [s,e] 按花切分，标注花内起止位置与是否整花。"""
    out: list[dict[str, Any]] = []
    r = s
    while r <= e:
        k, local = flower_of(r)
        fs, fe = flower_interval(k)
        seg_e = min(e, fe)
        _, local_end = flower_of(seg_e)
        out.append({
            "flower": k,
            "start_row": r,
            "end_row": seg_e,
            "local_from": local,
            "local_to": local_end,
            "whole": local == 1 and local_end == FLOWER_ROWS,
        })
        r = seg_e + 1
    return out


def fmt_seg(seg: dict[str, Any]) -> str:
    if seg["whole"]:
        return f"花{seg['flower']}（行{seg['start_row']}–{seg['end_row']}，花内1–9行）"
    return (f"花{seg['flower']}第{seg['local_from']}–{seg['local_to']}行"
            f"（行{seg['start_row']}–{seg['end_row']}）")


def fmt_seg_compact(seg: dict[str, Any]) -> str:
    if seg["whole"]:
        return f"花{seg['flower']}整花"
    return f"花{seg['flower']}第{seg['local_from']}–{seg['local_to']}行"


# ---------- 排法构造 ----------

def build_flower_layout() -> list[dict[str, Any]]:
    """花整页排法：整花为不可拆单位，每页尽量多放花（3 花=27>24，故每页至多 2 花）。"""
    pages: list[dict[str, Any]] = []
    f = 1
    page_no = 1
    while f <= FLOWER_COUNT:
        flowers: list[int] = []
        while f <= FLOWER_COUNT and (len(flowers) + 1) * FLOWER_ROWS <= PAGE_CAP:
            flowers.append(f)
            f += 1
        s, _ = flower_interval(flowers[0])
        _, e = flower_interval(flowers[-1])
        pages.append({
            "page": page_no,
            "start": s,
            "end": e,
            "row_count": e - s + 1,
            "kind": "flower-aligned",
            "segments": segments(s, e),
            "continuation_in": "无：本页每朵花都从花内第1行开始，不跨页",
        })
        page_no += 1
    return pages


def build_dense_layout() -> list[dict[str, Any]]:
    """满印排法（旧版候选）：每页硬切 24 行，会拆开两朵花。"""
    pages: list[dict[str, Any]] = []
    for page_no, s in enumerate(range(1, TOTAL_ROWS + 1, PAGE_CAP), start=1):
        e = min(s + PAGE_CAP - 1, TOTAL_ROWS)
        segs = segments(s, e)
        splits = [g for g in segs if not g["whole"]]
        cont = []
        for g in splits:
            if g["local_from"] > 1:
                cont.append(f"本页起接花{g['flower']}第{g['local_from']}行")
            if g["local_to"] < FLOWER_ROWS:
                cont.append(f"花{g['flower']}本页止于第{g['local_to']}行，下页接第{g['local_to'] + 1}行")
        pages.append({
            "page": page_no,
            "start": s,
            "end": e,
            "row_count": e - s + 1,
            "kind": "dense-24",
            "segments": segs,
            "continuation_in": "；".join(cont) or "无跨花",
        })
    return pages


LAYOUT_BUILDERS = {"N": build_flower_layout, "O": build_dense_layout}


# ---------- 输出 ----------

def plan_markdown(pages: list[dict[str, Any]], title: str) -> str:
    lines = [f"# {title}", "",
             f"- 总行数 {TOTAL_ROWS}；每花 {FLOWER_ROWS} 行；共 {FLOWER_COUNT} 花；每页上限 {PAGE_CAP} 行。",
             f"- 页数：{len(pages)}；每页行数：" + "、".join(str(p["row_count"]) for p in pages) + "。",
             "",
             "| 领页编号 | 起止行 | 行数 | 本页花段（花内位置） | 跨页续织标注 |",
             "|---|---|---|---|---|"]
    for p in pages:
        seg_txt = "<br>".join(fmt_seg(g) for g in p["segments"])
        lines.append(f"| 第{p['page']}页 | {p['start']}–{p['end']} | {p['row_count']} | {seg_txt} | {p['continuation_in']} |")
    lines.append("")
    return "\n".join(lines)


def plan_json(pages: list[dict[str, Any]]) -> str:
    return json.dumps({"total_rows": TOTAL_ROWS, "flower_rows": FLOWER_ROWS,
                       "page_cap": PAGE_CAP, "flower_count": FLOWER_COUNT,
                       "pages": pages}, ensure_ascii=False, indent=2)


# ---------- 领页对账 ----------

def _parse_ts(s: str | None) -> Any:
    if not s:
        return None
    from datetime import datetime
    return datetime.fromisoformat(s)


def resolve_layout_name(ledger: dict[str, Any], rec: dict[str, Any]) -> str:
    """晚到记录按认领发生当时生效的排法解释：优先记录显式 layout，否则按 at 落入版本区间。"""
    layouts = ledger["layouts"]
    if rec.get("layout") in layouts:
        return rec["layout"]
    at = _parse_ts(rec.get("at"))
    if at is not None:
        for name, spec in layouts.items():
            since = _parse_ts(spec.get("since"))
            until = _parse_ts(spec.get("until"))
            if (since is None or at >= since) and (until is None or at < until):
                return name
    raise ValueError(f"记录 {rec.get('id')} 无法按时间定位排法版本，需显式指定 layout")


def page_interval(layout_spec: dict[str, Any], page_no: int) -> tuple[int, int]:
    for p in layout_spec["pages"]:
        if p["page"] == page_no:
            return int(p["start"]), int(p["end"])
    raise ValueError(f"排法中找不到第 {page_no} 页")


def expand_record(ledger: dict[str, Any], rec: dict[str, Any]) -> dict[str, Any]:
    name = resolve_layout_name(ledger, rec)
    spec = ledger["layouts"][name]
    if rec.get("rows"):
        s, e = int(rec["rows"][0]), int(rec["rows"][1])
        source = f"行段 {s}–{e}"
    else:
        s, e = page_interval(spec, int(rec["page"]))
        source = f"{name} 第{rec['page']}页（按当时排法展开为行 {s}–{e}）"
    return {
        "id": rec["id"],
        "claimant": rec.get("claimant", ""),
        "at": rec.get("at"),
        "arrived_at": rec.get("arrived_at"),
        "layout": name,
        "source": source,
        "start": s,
        "end": e,
        "rows": set(range(s, e + 1)),
        "note": rec.get("note", ""),
    }


def complement_runs(s: int, e: int, covered: set[int]) -> list[tuple[int, int]]:
    runs: list[tuple[int, int]] = []
    r = s
    while r <= e:
        if r in covered:
            r += 1
            continue
        t = r
        while t + 1 <= e and (t + 1) not in covered:
            t += 1
        runs.append((r, t))
        r = t + 1
    return runs


def reconcile(ledger: dict[str, Any]) -> dict[str, Any]:
    current = ledger["current_layout"]
    cur_pages = ledger["layouts"][current]["pages"]
    claims = [expand_record(ledger, r) for r in ledger["records"]]

    union: set[int] = set()
    for c in claims:
        union |= c["rows"]

    overlaps: list[dict[str, Any]] = []
    for i in range(len(claims)):
        for j in range(i + 1, len(claims)):
            inter = sorted(claims[i]["rows"] & claims[j]["rows"])
            if inter:
                overlaps.append({
                    "records": [claims[i]["id"], claims[j]["id"]],
                    "claimants": [claims[i]["claimant"], claims[j]["claimant"]],
                    "rows": [inter[0], inter[-1]] if len(inter) > 1 else [inter[0], inter[0]],
                    "row_count": len(inter),
                    "earlier_event": min(claims[i]["at"] or "", claims[j]["at"] or ""),
                })

    page_reports = []
    for p in cur_pages:
        s, e = int(p["start"]), int(p["end"])
        covered_here = sorted(set(range(s, e + 1)) & union)
        remaining_runs = complement_runs(s, e, union)
        remaining_desc = "；".join(
            f"行{a}–{b}：" + "、".join(fmt_seg_compact(g) for g in segments(a, b))
            for a, b in remaining_runs
        )
        covering = []
        for c in claims:
            inter = sorted(c["rows"] & set(range(s, e + 1)))
            if inter:
                covering.append({
                    "record": c["id"], "claimant": c["claimant"], "layout": c["layout"],
                    "rows": [inter[0], inter[-1]], "row_count": len(inter),
                    "at": c["at"],
                })
        page_reports.append({
            "page": p["page"], "start": s, "end": e,
            "covered_rows": [covered_here[0], covered_here[-1]] if covered_here else None,
            "covered_count": len(covered_here),
            "remaining": [
                {"start": a, "end": b, "row_count": b - a + 1,
                 "segments": segments(a, b)}
                for a, b in remaining_runs
            ],
            "covering_claims": covering,
            "action": ("整页已被有效认领覆盖，不补发、不重织" if not remaining_runs
                       else f"混页：仍需织 {sum(b-a+1 for a,b in remaining_runs)} 行；{remaining_desc}"),
        })

    # 花内交接标记：同一朵花的相邻行被不同认领记录/未认领切开时给出续织起点
    handoffs = []
    owner_of_row: dict[int, list[str]] = {}
    for c in claims:
        for r in c["rows"]:
            owner_of_row.setdefault(r, []).append(c["id"])
    for k in range(1, FLOWER_COUNT + 1):
        fs, fe = flower_interval(k)
        for r in range(fs, fe):
            left = owner_of_row.get(r, [])
            right = owner_of_row.get(r + 1, [])
            if left != right:
                _, local_next = flower_of(r + 1)
                handoffs.append({
                    "flower": k, "after_row": r, "next_row": r + 1,
                    "next_local_row": local_next,
                    "boundary": f"花{k}在第{r}行后交接：下一段从花内第{local_next}行（总第{r+1}行）起织",
                    "left_owners": left or ["未认领"], "right_owners": right or ["未认领"],
                })

    total_remaining = sum(r["row_count"] for pg in page_reports for r in pg["remaining"])
    return {"current_layout": current, "claims": [{k: v for k, v in c.items() if k != "rows"} for c in claims],
            "claimed_row_count": len(union), "total_rows": TOTAL_ROWS,
            "remaining_row_count": total_remaining,
            "overlaps": overlaps, "pages": page_reports, "handoffs": handoffs}


def reconcile_markdown(result: dict[str, Any]) -> str:
    L = ["# 领页对账结果", "",
         f"- 当前排法版本：{result['current_layout']}；已认领行 {result['claimed_row_count']}/{result['total_rows']}；"
         f"仍需织行 {result['remaining_row_count']}。",
         "",
         "## 认领记录展开（晚到记录按认领当时排法解释）", "",
         "| 记录 | 认领人 | 认领时间 | 采用排法 | 展开行段 | 备注 |", "|---|---|---|---|---|---|"]
    for c in result["claims"]:
        L.append(f"| {c['id']} | {c['claimant']} | {c['at']} | {c['layout']} | {c['source']} | {c['note']} |")
    L += ["", "## 新排法各页待织标注", "",
          "| 新页 | 起止行 | 已覆盖 | 还要织的行段（花内位置） | 处置 |",
          "|---|---|---|---|---|"]
    for p in result["pages"]:
        if p["remaining"]:
            rem = "<br>".join(
                f"行{r['start']}–{r['end']}：" + "、".join(fmt_seg(g) for g in r["segments"])
                for r in p["remaining"])
            rem_cnt = sum(r["row_count"] for r in p["remaining"])
        else:
            rem = "—"
            rem_cnt = 0
        cov = f"行{p['covered_rows'][0]}–{p['covered_rows'][1]}（{p['covered_count']}行）" if p["covered_rows"] else "无"
        L.append(f"| 第{p['page']}页 | {p['start']}–{p['end']} | {cov} | {rem} | {p['action']} |")
    if result["overlaps"]:
        L += ["", "## 重叠认领（需店里按时间/实物裁定，默认以认领发生更早者为凭，不重复计织）", ""]
        for o in result["overlaps"]:
            L.append(f"- 记录 {o['records'][0]}（{o['claimants'][0]}）与 {o['records'][1]}（{o['claimants'][1]}）"
                     f"重叠行 {o['rows'][0]}–{o['rows'][1]}（{o['row_count']} 行）；较早认领时间 {o['earlier_event']}。")
    if result["handoffs"]:
        L += ["", "## 跨段续织标记（花内第几行起）", ""]
        for h in result["handoffs"]:
            L.append(f"- {h['boundary']}（前段归属 {','.join(h['left_owners'])}；后段归属 {','.join(h['right_owners'])}）")
    L.append("")
    return "\n".join(L)


# ---------- CLI ----------

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="后身花样纸页排版与领页对账")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_plan = sub.add_parser("plan", help="输出最优花整页排法")
    p_plan.add_argument("--json", action="store_true")
    p_plan.add_argument("--dense", action="store_true", help="同时输出旧版满印3页排法对照")
    p_rec = sub.add_parser("reconcile", help="对账领页台账 JSON")
    p_rec.add_argument("ledger")
    p_rec.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    if args.cmd == "plan":
        pages = build_flower_layout()
        if args.json:
            print(plan_json(pages))
        else:
            print(plan_markdown(pages, "后身花样纸页排法（花整页·最少用纸）"))
            if args.dense:
                print(plan_markdown(build_dense_layout(), "对照：满印 24 行/页的旧排法（拆花，仅用于改排对账）"))
        return 0

    with open(args.ledger, "r", encoding="utf-8") as fh:
        ledger = json.load(fh)
    result = reconcile(ledger)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(reconcile_markdown(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
