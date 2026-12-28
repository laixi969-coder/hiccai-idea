#!/usr/bin/env python3
"""
Hiccai Idea — Deterministic Cross-Industry Case & Operator Collision Engine.

Reads bundled `references/cases-66.json` and `references/operators-47.md` to:
1. Surface relevant same-domain / same-constraint cases (highlighting rejected clichés & jury critiques);
2. Force 3 orthogonal creative routes (from 5 distinct route archetypes) with cross-industry & international wildcards;
3. Output concrete Operator Collision Cards ready for LLM creative generation without context bloat.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

SKILL_ROOT = Path(__file__).resolve().parent.parent
CASES_PATH = SKILL_ROOT / "references" / "cases-66.json"
OPS_PATH = SKILL_ROOT / "references" / "operators-47.md"

ROUTES: dict[str, dict[str, Any]] = {
    "A": {
        "name": "路线 A · 古典极简穿透",
        "desc": "一句话讲清、3秒视觉/文案击穿、自带打卡与小预算爆发力",
        "operators": ["OP-V01", "OP-V02", "OP-V07", "OP-V08", "OP-C02", "OP-C03", "OP-S01", "OP-S03"],
    },
    "B": {
        "name": "路线 B · 深度情绪与戏剧反转",
        "desc": "撕碎滤镜说真话、人设鲜明、产品长在冲突与情感转折点里",
        "operators": ["OP-I01", "OP-I02", "OP-I03", "OP-I04", "OP-I05", "OP-N01", "OP-N02", "OP-N03", "OP-N05", "OP-N06", "OP-N07", "OP-C01"],
    },
    "C": {
        "name": "路线 C · 暗黑挑衅与反营销锐度",
        "desc": "贴脸开大、撕破行业伪科学/潜规则、自黑造节或悬疑反套路",
        "operators": ["OP-S04", "OP-S07", "OP-S08", "OP-S10", "OP-I06", "OP-I08", "OP-N04"],
    },
    "D": {
        "name": "路线 D · 媒介/规则/包装/物理黑客",
        "desc": "不拍常规广告，改合同/改包装/黑地图POS游戏/黄金资源让位/暴力物理实测",
        "operators": ["OP-S02", "OP-S06", "OP-S09", "OP-I07", "OP-V03", "OP-V06", "OP-V08", "OP-M01", "OP-M02", "OP-M03", "OP-M04", "OP-M05", "OP-M06"],
    },
    "E": {
        "name": "路线 E · 听觉/纪实/文化升维",
        "desc": "1秒声音错觉、改造日常提示音、放弃剧本零干预纪实、硬核技术诗意转译",
        "operators": ["OP-A01", "OP-A02", "OP-A03", "OP-N08", "OP-N09", "OP-S05", "OP-V04", "OP-V05"],
    },
}


def load_operators() -> dict[str, dict[str, str]]:
    text = OPS_PATH.read_text(encoding="utf-8")
    ops: dict[str, dict[str, str]] = {}
    row_re = re.compile(
        r"^\|\s*`(OP-[A-Z]\d{2})`\s*\|\s*\*\*(.+?)\*\*\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$",
        re.MULTILINE,
    )
    for m in row_re.finditer(text):
        op_id, name, definition, trigger, examples, prompt_q = [g.strip() for g in m.groups()]
        ops[op_id] = {
            "id": op_id,
            "name": name,
            "definition": definition,
            "trigger": trigger,
            "examples": examples,
            "prompt_q": prompt_q,
        }
    return ops


def load_cases() -> list[dict[str, Any]]:
    data = json.loads(CASES_PATH.read_text(encoding="utf-8"))
    return data["cases"]


def tokenize(text: str) -> list[str]:
    # Split ASCII words and extract CJK bigrams + unigrams for solid Chinese substring scoring
    tokens: list[str] = []
    for word in re.findall(r"[A-Za-z0-9]+", text.lower()):
        if len(word) >= 2:
            tokens.append(word)
    cjk_chunks = re.findall(r"[\u4e00-\u9fff]+", text)
    for chunk in cjk_chunks:
        if len(chunk) >= 2:
            for i in range(len(chunk) - 1):
                tokens.append(chunk[i : i + 2])
        else:
            tokens.append(chunk)
    return list(dict.fromkeys(tokens))


def score_case(case: dict[str, Any], query_tokens: list[str], medium: str) -> float:
    blob = " ".join(
        [
            case.get("title", ""),
            case.get("brand", ""),
            case.get("industry", ""),
            case.get("raw_brief", ""),
            " ".join(case.get("dead_constraints", [])),
            " ".join(case.get("tone_tags", [])),
            case.get("creative_leap", ""),
        ]
    ).lower()
    score = 0.0
    for tok in query_tokens:
        if tok in blob:
            score += 2.0 if len(tok) >= 2 else 0.5
        if tok in case.get("industry", "").lower():
            score += 3.0
    if medium and medium != "all" and case.get("primary_medium") == medium:
        score += 2.5
    return score


def score_operator(op: dict[str, str], query_tokens: list[str]) -> float:
    blob = f"{op['name']} {op['definition']} {op['trigger']} {op['examples']}".lower()
    return sum(1.5 for tok in query_tokens if tok in blob)


def deterministic_pick(items: list[Any], seed_str: str, k: int) -> list[Any]:
    if len(items) <= k:
        return items
    scored = []
    for idx, item in enumerate(items):
        h = int(hashlib.md5(f"{seed_str}:{idx}".encode("utf-8")).hexdigest()[:8], 16)
        scored.append((h, item))
    scored.sort(key=lambda x: x[0])
    return [x[1] for x in scored[:k]]


def select_routes(query_tokens: list[str], medium: str, exclude: set[str], seed: str, ops: dict[str, dict[str, str]]) -> list[str]:
    candidates = [r for r in ["A", "B", "C", "D", "E"] if r not in exclude]
    # Score routes by relevance, then deliberately combine top-relevant + high-contrast wildcard route
    route_scores: list[tuple[float, str]] = []
    for r in candidates:
        s = sum(score_operator(ops[oid], query_tokens) for oid in ROUTES[r]["operators"] if oid in ops)
        if medium == "video" and r in ("B", "C", "E"):
            s += 2.0
        elif medium == "visual" and r in ("A", "D"):
            s += 2.5
        elif medium == "copy" and r in ("A", "B", "C"):
            s += 2.5
        elif medium == "integrated" and r in ("C", "D", "E"):
            s += 2.5
        # Small deterministic tie-breaker
        tie = (int(hashlib.md5(f"{seed}:{r}".encode("utf-8")).hexdigest()[:4], 16) % 100) / 1000.0
        route_scores.append((s + tie, r))
    route_scores.sort(reverse=True)
    if len(route_scores) <= 3:
        return [r for _, r in route_scores]
    # Pick top 2 best-fit routes + 1 unexpected wildcard from the remaining routes to prevent tunnel vision
    chosen = [route_scores[0][1], route_scores[1][1]]
    rest = [r for _, r in route_scores[2:]]
    wildcard = deterministic_pick(rest, f"{seed}:wildcard", 1)[0]
    chosen.append(wildcard)
    return chosen


def main() -> None:
    parser = argparse.ArgumentParser(description="Hiccai Idea Cross-Industry Case & Operator Collision Engine")
    parser.add_argument("--query", "-q", default="", help="Brief keywords (industry, product, constraint, node)")
    parser.add_argument("--medium", "-m", default="all", choices=["all", "video", "copy", "visual", "integrated"])
    parser.add_argument("--routes", "-r", default="", help="Explicit 3 routes e.g. A,C,D (overrides auto diversity pick)")
    parser.add_argument("--exclude-routes", default="", help="Comma-separated routes to skip e.g. B")
    parser.add_argument("--seed", default="v1", help="Change seed to rotate fresh operator collisions on same brief")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    args = parser.parse_args()

    ops = load_operators()
    cases = load_cases()
    q_tokens = tokenize(args.query)

    # 1. Rank cases for relevance (same-domain traps & critiques)
    ranked_cases = sorted(
        cases,
        key=lambda c: (score_case(c, q_tokens, args.medium), c["year"], c["id"]),
        reverse=True,
    )
    direct_refs = ranked_cases[:3]

    # 2. Pick 3 orthogonal routes
    exclude = {x.strip().upper() for x in args.exclude_routes.split(",") if x.strip()}
    if args.routes:
        chosen_routes = [x.strip().upper() for x in args.routes.split(",") if x.strip().upper() in ROUTES][:3]
    else:
        chosen_routes = select_routes(q_tokens, args.medium, exclude, f"{args.query}:{args.seed}", ops)

    # 3. Build 3 collision cards with guaranteed international + cross-industry diversity
    used_case_ids = {c["id"] for c in direct_refs}
    cards = []
    for idx, r_key in enumerate(chosen_routes):
        r_info = ROUTES[r_key]
        r_op_objs = [ops[oid] for oid in r_info["operators"] if oid in ops]
        # Rank operators by relevance + pick 1 top-fit and 1 cross-pollinated wildcard
        r_op_ranked = sorted(
            r_op_objs,
            key=lambda o: (
                score_operator(o, q_tokens),
                int(hashlib.md5(f"{args.seed}:{r_key}:{o['id']}".encode("utf-8")).hexdigest()[:6], 16),
            ),
            reverse=True,
        )
        selected_ops = [r_op_ranked[0]]
        if len(r_op_ranked) > 1:
            selected_ops.append(deterministic_pick(r_op_ranked[1:], f"{args.seed}:{r_key}:op2", 1)[0])
        sel_op_ids = {o["id"] for o in selected_ops}

        # Match 2 diverse benchmark cases for this route (prefer 1 international + 1 domestic where available)
        route_cases = [
            c for c in cases
            if c["id"] not in used_case_ids and (set(c["operator_ids"]) & set(r_info["operators"]))
        ]
        # Boost cases hitting selected_ops directly
        route_cases.sort(
            key=lambda c: (
                len(set(c["operator_ids"]) & sel_op_ids),
                1 if (idx % 2 == 0 and c["region"] == "international") or (idx % 2 == 1 and c["region"] == "domestic") else 0,
                int(hashlib.md5(f"{args.seed}:{c['id']}".encode("utf-8")).hexdigest()[:6], 16),
            ),
            reverse=True,
        )
        picked_cases: list[dict[str, Any]] = []
        regions_seen: set[str] = set()
        for c in route_cases:
            if len(picked_cases) >= 2:
                break
            if len(picked_cases) == 1 and c["region"] in regions_seen:
                continue
            picked_cases.append(c)
            regions_seen.add(c["region"])
            used_case_ids.add(c["id"])
        if len(picked_cases) < 2:
            for c in route_cases:
                if c["id"] not in used_case_ids and len(picked_cases) < 2:
                    picked_cases.append(c)
                    used_case_ids.add(c["id"])

        cards.append(
            {
                "route_key": r_key,
                "route_name": r_info["name"],
                "route_desc": r_info["desc"],
                "operators": selected_ops,
                "benchmark_cases": [
                    {
                        "id": c["id"],
                        "title": c["title"],
                        "brand": c["brand"],
                        "region": c["region"],
                        "industry": c["industry"],
                        "primary_medium": c["primary_medium"],
                        "tone_tags": c["tone_tags"],
                        "creative_leap": c["creative_leap"],
                        "rejected_cliches": c["rejected_cliches"],
                        "jury_critique": c["jury_critique"],
                        "source_url": (c.get("source_urls") or [""])[0],
                    }
                    for c in picked_cases
                ],
            }
        )

    payload = {
        "query": args.query,
        "medium": args.medium,
        "database_stats": {"total_cases": len(cases), "total_operators": len(ops)},
        "direct_domain_references": [
            {
                "id": c["id"],
                "title": c["title"],
                "brand": c["brand"],
                "industry": c["industry"],
                "region": c["region"],
                "dead_constraints": c["dead_constraints"],
                "rejected_cliches": c["rejected_cliches"],
                "creative_leap": c["creative_leap"],
                "jury_critique": c["jury_critique"],
                "source_url": (c.get("source_urls") or [""])[0],
            }
            for c in direct_refs
        ],
        "collision_routes": cards,
    }

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return

    # Pretty markdown output for direct LLM consumption
    print(f"# Hiccai Idea 跨界检索与算子碰撞卡（库容：{len(cases)} 案 / {len(ops)} 算子）")
    print(f"- **输入检索**：`{args.query or '(通用盲抽)'}` | **目标媒介**：`{args.medium}` | **随机种子**：`{args.seed}`\n")
    print("## 一、最相关同域/同约束避坑参考（重点看「被毙废稿」与「评委挑刺」）")
    for c in payload["direct_domain_references"]:
        src_part = f" | {c['source_url']}" if c.get("source_url") else ""
        print(f"- **[{c['region']}] {c['brand']}《{c['title']}》**（{c['industry']}{src_part}）")
        print(f"  - 避坑废稿：{'；'.join(c['rejected_cliches'])}")
        print(f"  - 顿悟转折：{c['creative_leap']}")
        print(f"  - 红队警示：{'；'.join(c['jury_critique'])}")

    print("\n## 二、强制差异化 3 路线算子碰撞方案（禁止 3 条路线调性趋同）")
    for card in cards:
        print(f"\n### {card['route_name']}（{card['route_desc']}）")
        for op in card["operators"]:
            print(f"- **算子 `{op['id']}` {op['name']}**：{op['definition']}")
            print(f"  - 强制提问：{op['prompt_q']}")
        print("- **跨界标杆对标**：")
        for bc in card["benchmark_cases"]:
            src_tail = f" ({bc['source_url']})" if bc.get("source_url") else ""
            print(
                f"  - [{bc['region']}·{bc['industry']}·{bc['primary_medium']}] **{bc['brand']}《{bc['title']}》**"
                f"（调性：{'/'.join(bc['tone_tags'])}）→ {bc['creative_leap']}{src_tail}"
            )


if __name__ == "__main__":
    main()
