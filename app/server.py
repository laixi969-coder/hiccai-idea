#!/usr/bin/env python3
"""
hiccai-idea Studio — Local Web Server & Creative Engine API.
Zero external dependencies (Python 3 stdlib only). Single source of truth:
reads `.agents/skills/hiccai-idea/` directly.
"""

from __future__ import annotations

import importlib.util
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

APP_DIR = Path(__file__).resolve().parent
REPO_ROOT = APP_DIR.parent
PUBLIC_DIR = APP_DIR / "public"
SKILL_ROOT = REPO_ROOT / ".agents" / "skills" / "hiccai-idea"
DEMO_DIR = REPO_ROOT / "stage2-mvp-demo"

# Dynamically load retrieve_engine.py from the canonical skill directory
_spec = importlib.util.spec_from_file_location(
    "retrieve_engine", SKILL_ROOT / "scripts" / "retrieve_engine.py"
)
assert _spec and _spec.loader
retrieve_engine = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(retrieve_engine)

BANNED_CLICHE_WORDS: list[dict[str, str]] = [
    {"word": "致敬", "reason": "空洞拔高，易显假大空与说教感", "fix": "改写为具体致敬动作或当事人原话"},
    {"word": "赋能", "reason": "互联网 B 端黑话，C 端零画面感", "fix": "直接写出帮用户省了多少时间/解决什么具体麻烦"},
    {"word": "焕新", "reason": "高频模板促销词，毫无记忆点", "fix": "描述肉眼可见的物理变化或新体验瞬间"},
    {"word": "匠心", "reason": "过度使用的老套工艺形容词", "fix": "用真实工时、原材料物理细节或操作动作替代（如 4104 颗零件 / 3 小时倒计时）"},
    {"word": "重塑", "reason": "宏大空词，脱离普通人日常语言", "fix": "说清具体打破了哪一条旧习惯"},
    {"word": "定义新纪元", "reason": "典型 AI 吹牛腔", "fix": "删掉，回归 15 字内大白话原点"},
    {"word": "开启无限可能", "reason": "万金油空心句，换任何竞品都成立", "fix": "锚定一个极具体的使用场景"},
    {"word": "不止于", "reason": "「不止于X，更是Y」高度 AI 模板化", "fix": "直接讲最锋利的那个核心反转"},
    {"word": "奔赴山海", "reason": "严重审美疲劳的网络抒情套话", "fix": "换成真实地名、具体路况或身体感受"},
    {"word": "双向奔赴", "reason": "过度泛滥的营销俗词", "fix": "描写两个角色之间一个具体的眼神或动作交互"},
    {"word": "温度感", "reason": "把抽象评价词直接塞进受众文案", "fix": "用热气、灯光、一句真话制造温度，不要口头说有温度"},
    {"word": "治愈系", "reason": "标签化堆砌，无真实情绪触点", "fix": "写出被治愈前的真实委屈与松弛瞬间"},
    {"word": "情绪价值", "reason": "策略术语直接写进用户文案，瞬间出戏", "fix": "把策略翻译成普通人会脱口而出的大白话"},
    {"word": "值得被看见", "reason": "近年公益/女性向广告过度复用句式", "fix": "像《我认得你》一样直面真实复杂人性而非喊口号"},
]

RED_TEAM_RULES: list[dict[str, Any]] = [
    {"id": "R1", "title": "品牌隐身 / 换竞品照样成立", "penalty": -25, "veto": True, "quote": "「片子拍得好，但不知道品牌在哪。」（2026 数英终审评委）"},
    {"id": "R2", "title": "行业自嗨 / 创作刻意", "penalty": -20, "veto": False, "quote": "「创意和执行都很好，但这就是行业自嗨代表，一般消费者没看过。」"},
    {"id": "R3", "title": "洞察老套 / 套路已被用烂", "penalty": -20, "veto": False, "quote": "「有巧思，不够原创……之前很多外卖和快递都搞过。」"},
    {"id": "R4", "title": "小题大做 / 概念空心", "penalty": -15, "veto": False, "quote": "「多少有种小题不值得大做的贫乏感。」"},
    {"id": "R5", "title": "视频流水账 / 全程旁白念经", "penalty": -20, "veto": False, "quote": "「如果你的本子全程用一段旁白贯穿到底，请别来短片竞赛。」"},
    {"id": "R6", "title": "媒介与物理消费场景错配", "penalty": -15, "veto": False, "quote": "「在地铁展示空间和距离有限，放路边骑行场景才更合适。」"},
    {"id": "R7", "title": "跟风口裸泳 / 廉价大字报", "penalty": -15, "veto": False, "quote": "「纯色背景+大字+循环口号的套公式病毒广告，淘汰几率极大升高。」"},
    {"id": "R8", "title": "传播虽热但商业/行动断层", "penalty": -15, "veto": False, "quote": "「能让效应更长久的衍生品与转化承接部分有些薄弱。」"},
]

OP_CATEGORY_MAP = {
    "S": "策略卡位",
    "I": "洞察翻面",
    "N": "叙事结构",
    "V": "视觉与实体",
    "A": "听觉与声音",
    "C": "文案修辞",
    "M": "媒介与系统黑客",
}


def load_bootstrap_data() -> dict[str, Any]:
    cases = retrieve_engine.load_cases()
    ops_dict = retrieve_engine.load_operators()
    # Count case hits per operator
    op_hits: dict[str, list[str]] = {k: [] for k in ops_dict}
    for c in cases:
        for oid in c.get("operator_ids", []):
            if oid in op_hits:
                op_hits[oid].append(c["id"])

    operators = []
    for oid, o in sorted(ops_dict.items()):
        cat_code = oid.split("-")[1][0]
        operators.append(
            {
                **o,
                "category_code": cat_code,
                "category_name": OP_CATEGORY_MAP.get(cat_code, "其他"),
                "case_ids": op_hits.get(oid, []),
                "case_count": len(op_hits.get(oid, [])),
            }
        )

    demos = []
    if DEMO_DIR.exists():
        for p in sorted(DEMO_DIR.glob("*.md")):
            demos.append(
                {
                    "filename": p.name,
                    "title": p.stem,
                    "content": p.read_text(encoding="utf-8"),
                }
            )

    medium_blueprints = (SKILL_ROOT / "references" / "medium-blueprints.md").read_text(encoding="utf-8")
    critic_rubric = (SKILL_ROOT / "references" / "critic-rubric.md").read_text(encoding="utf-8")

    return {
        "stats": {
            "total_cases": len(cases),
            "domestic_cases": sum(1 for c in cases if c.get("region") == "domestic"),
            "international_cases": sum(1 for c in cases if c.get("region") == "international"),
            "total_operators": len(operators),
            "total_routes": len(retrieve_engine.ROUTES),
        },
        "cases": cases,
        "operators": operators,
        "routes": retrieve_engine.ROUTES,
        "red_team_rules": RED_TEAM_RULES,
        "banned_words": BANNED_CLICHE_WORDS,
        "demos": demos,
        "blueprints_md": medium_blueprints,
        "critic_md": critic_rubric,
    }


def run_forge(payload: dict[str, Any]) -> dict[str, Any]:
    brand = (payload.get("brand") or "").strip()
    brief = (payload.get("brief") or "").strip()
    constraints = (payload.get("constraints") or "").strip()
    medium = (payload.get("medium") or "all").strip()
    if medium not in {"all", "video", "copy", "visual", "integrated"}:
        medium = "all"
    seed = (payload.get("seed") or "v1").strip()
    explicit_routes = payload.get("routes") or []
    exclude_routes = set(payload.get("exclude_routes") or [])

    query = " ".join(x for x in [brand, brief, constraints] if x).strip()
    ops = retrieve_engine.load_operators()
    cases = retrieve_engine.load_cases()
    q_tokens = retrieve_engine.tokenize(query)

    ranked_cases = sorted(
        cases,
        key=lambda c: (retrieve_engine.score_case(c, q_tokens, medium), c["year"], c["id"]),
        reverse=True,
    )
    direct_refs = ranked_cases[:3]

    if explicit_routes:
        chosen_routes = [r.upper() for r in explicit_routes if r.upper() in retrieve_engine.ROUTES][:3]
    else:
        chosen_routes = retrieve_engine.select_routes(q_tokens, medium, exclude_routes, f"{query}:{seed}", ops)

    used_ids = {c["id"] for c in direct_refs}
    cards = []
    for idx, r_key in enumerate(chosen_routes):
        r_info = retrieve_engine.ROUTES[r_key]
        r_op_objs = [ops[oid] for oid in r_info["operators"] if oid in ops]
        r_op_ranked = sorted(
            r_op_objs,
            key=lambda o: (
                retrieve_engine.score_operator(o, q_tokens),
                int(retrieve_engine.hashlib.md5(f"{seed}:{r_key}:{o['id']}".encode()).hexdigest()[:6], 16),
            ),
            reverse=True,
        )
        selected_ops = [r_op_ranked[0]]
        if len(r_op_ranked) > 1:
            selected_ops.append(retrieve_engine.deterministic_pick(r_op_ranked[1:], f"{seed}:{r_key}:op2", 1)[0])
        sel_ids = {o["id"] for o in selected_ops}

        route_cases = [
            c for c in cases if c["id"] not in used_ids and (set(c["operator_ids"]) & set(r_info["operators"]))
        ]
        route_cases.sort(
            key=lambda c: (
                len(set(c["operator_ids"]) & sel_ids),
                1 if (idx % 2 == 0 and c["region"] == "international") or (idx % 2 == 1 and c["region"] == "domestic") else 0,
                int(retrieve_engine.hashlib.md5(f"{seed}:{c['id']}".encode()).hexdigest()[:6], 16),
            ),
            reverse=True,
        )
        picked = []
        regions_seen = set()
        for c in route_cases:
            if len(picked) >= 2:
                break
            if len(picked) == 1 and c["region"] in regions_seen:
                continue
            picked.append(c)
            regions_seen.add(c["region"])
            used_ids.add(c["id"])
        if len(picked) < 2:
            for c in route_cases:
                if c["id"] not in used_ids and len(picked) < 2:
                    picked.append(c)
                    used_ids.add(c["id"])

        cards.append(
            {
                "route_key": r_key,
                "route_name": r_info["name"],
                "route_desc": r_info["desc"],
                "operators": selected_ops,
                "benchmark_cases": picked,
            }
        )

    # Assemble a production-grade 5-stage super prompt
    route_blocks = []
    for c in cards:
        op_lines = "\n".join(
            f"  - `{o['id']} {o['name']}`：{o['definition']}（强制自问：{o['prompt_q']}）" for o in c["operators"]
        )
        ref_lines = "\n".join(
            f"  - 对标 [{bc['region']}] {bc['brand']}《{bc['title']}》：{bc['creative_leap']}" for bc in c["benchmark_cases"]
        )
        route_blocks.append(f"### {c['route_name']}\n{op_lines}\n{ref_lines}")

    cliche_refs = "\n".join(
        f"- 参考 {c['brand']}《{c['title']}》曾毙掉的平庸解：{'；'.join(c['rejected_cliches'])}" for c in direct_refs
    )

    super_prompt = f"""你是顶级全媒介创意总监与策略总监，请严格按照 hiccai-idea 五步生产管线执行以下商业 Brief：

【原始 Brief】
- 品牌 / 产品：{brand or '未指定'}
- 核心商业目标与背景：{brief or '未指定'}
- 死约束条件：{constraints or '预算有限、需高自然传播与品牌强绑定'}
- 目标交付媒介：{medium}

【Step 1 · 先立废稿排雷黑名单（必须先写）】
先明确列出本课题最容易想到的 3 条「第一反应平庸废稿」并宣布禁用。
可参考同域历史避坑案例：
{cliche_refs}

【Step 2 & 3 · 强制按以下 3 条异质算子路线并行破局（严禁调性趋同）】
{chr(10).join(route_blocks)}

【Step 4 · 按目标媒介交付可执行落地稿】
- 视频必须交付 6 栏节拍表（片长定调 / 0-5s钩子 / 3-4画面节拍无旁白灌水 / 核心反转时刻 / 产品不可替代锚点 / 结尾金句）
- 文案必须交付 1 句核心主张 + 5 句可直接出街成品文案，严禁出现「致敬、赋能、焕新、匠心、重塑、不止于、奔赴山海、温度感、治愈系、情绪价值」等 AI 死词
- 视觉必须交付 `A + B → C` 视觉同构公式、点位空间关系与中英文 AI 生图 Prompt
- 整合必须交付核心机制、三波段节奏、UGC 低门槛参与接口与商业/社会转化闭环

【Step 5 · 数英终审三派红队审计与真实打回精修】
模拟【实效商业派(35%) + 工艺原创派(35%) + 路人传播派(30%)】按 100 分制逐条审稿，严查「换竞品是否成立（一票否决）」「是否行业自嗨」「是否套路疲劳」「是否媒介错配」。若任一方案 <82 分，必须当场点出命中的红线、强制切换算子重写至 ≥82 分后呈现。"""

    return {
        "query": query,
        "medium": medium,
        "seed": seed,
        "direct_domain_references": direct_refs,
        "collision_routes": cards,
        "super_prompt": super_prompt,
    }


def scan_copy(text: str) -> dict[str, Any]:
    hits = []
    for item in BANNED_CLICHE_WORDS:
        w = item["word"]
        matches = [m.start() for m in re.finditer(re.escape(w), text)]
        if matches:
            hits.append({**item, "count": len(matches), "positions": matches})
    total_hits = sum(h["count"] for h in hits)
    clean_score = max(0, 100 - total_hits * 12)
    verdict = "干净有力（0 AI 死词）" if total_hits == 0 else ("轻度含水（建议替换标红词）" if total_hits <= 2 else "重度 AI 广告腔（必须重写）")
    return {
        "char_count": len(text.strip()),
        "total_hits": total_hits,
        "clean_score": clean_score,
        "verdict": verdict,
        "hits": hits,
    }


def derive_openai_urls(raw_url: str) -> tuple[str, str]:
    """Accept base URL, /v1, or full /v1/chat/completions and return (chat_url, models_url)."""
    u = (raw_url or "https://api.openai.com/v1/chat/completions").strip().rstrip("/")
    if u.endswith("/chat/completions"):
        base = u[: -len("/chat/completions")]
        return u, f"{base}/models"
    if u.endswith("/models"):
        base = u[: -len("/models")]
        return f"{base}/chat/completions", u
    if re.search(r"/v\d+(?:beta\d*)?$", u) or u.endswith("/openai"):
        return f"{u}/chat/completions", f"{u}/models"
    return f"{u}/v1/chat/completions", f"{u}/v1/models"


def _http_json_error_hint(code: int, detail: str) -> str:
    if code == 401:
        return "鉴权失败 (401)：请检查 API Key 是否正确或已过期。"
    if code == 403:
        return "权限不足 (403)：当前 Key 无权访问该端点或模型。"
    if code == 404:
        return "接口或模型不存在 (404)：请检查 Endpoint URL 或模型名称拼写。"
    if code == 429:
        return "触发限流或余额不足 (429)：请检查账户配额或稍后重试。"
    return f"上游返回 HTTP {code}：{detail[:240]}"


def fetch_upstream_models(payload: dict[str, Any]) -> dict[str, Any]:
    api_url = (payload.get("api_url") or "https://api.openai.com/v1/chat/completions").strip()
    api_key = (payload.get("api_key") or "").strip()
    if not api_key:
        raise ValueError("请先填入 API Key，再同步模型列表。")

    chat_url, models_url = derive_openai_urls(api_url)
    req = urllib.request.Request(
        models_url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Accept": "application/json",
            "User-Agent": "HiccaiIdeaStudio/1.0",
        },
        method="GET",
    )
    import time
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            parsed = json.loads(raw)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(_http_json_error_hint(e.code, detail)) from e
    except Exception as e:
        raise RuntimeError(f"拉取模型列表失败（{models_url}）：{e}") from e

    items = parsed.get("data") if isinstance(parsed, dict) else (parsed if isinstance(parsed, list) else [])
    if not items and isinstance(parsed, dict) and isinstance(parsed.get("models"), list):
        items = parsed["models"]

    models = []
    for it in items:
        if isinstance(it, str):
            models.append({"id": it, "created": 0, "owned_by": ""})
        elif isinstance(it, dict):
            mid = it.get("id") or it.get("name") or ""
            if mid.startswith("models/"):
                mid = mid[len("models/"):]
            if mid:
                models.append(
                    {
                        "id": mid,
                        "created": int(it.get("created") or 0) if str(it.get("created") or "").isdigit() else 0,
                        "owned_by": str(it.get("owned_by") or ""),
                    }
                )

    # Sort newest first when timestamps exist, otherwise alphabetically while keeping chat models accessible
    models.sort(key=lambda m: (-m["created"], m["id"].lower()))
    return {
        "ok": True,
        "models_url": models_url,
        "chat_url": chat_url,
        "count": len(models),
        "latency_ms": elapsed_ms,
        "models": models,
    }


def test_upstream_connection(payload: dict[str, Any]) -> dict[str, Any]:
    api_url = (payload.get("api_url") or "https://api.openai.com/v1/chat/completions").strip()
    api_key = (payload.get("api_key") or "").strip()
    model = (payload.get("model") or "").strip()
    if not api_key:
        raise ValueError("请先填入 API Key。")
    if not model:
        raise ValueError("请先填写或同步选择一个 Model 名称。")

    chat_url, models_url = derive_openai_urls(api_url)
    body = json.dumps(
        {
            "model": model,
            "messages": [{"role": "user", "content": "Reply with OK only."}],
            "max_tokens": 16,
            "temperature": 0,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        chat_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "HiccaiIdeaStudio/1.0",
        },
        method="POST",
    )
    import time
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            parsed = json.loads(raw)
            reply = ""
            if isinstance(parsed, dict) and parsed.get("choices"):
                msg = parsed["choices"][0].get("message") or {}
                reply = str(msg.get("content") or msg.get("reasoning_content") or "").strip()[:80]
            return {
                "ok": True,
                "chat_url": chat_url,
                "models_url": models_url,
                "model": parsed.get("model", model) if isinstance(parsed, dict) else model,
                "latency_ms": elapsed_ms,
                "reply_preview": reply or "OK",
            }
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:400]
        raise RuntimeError(_http_json_error_hint(e.code, detail)) from e
    except Exception as e:
        raise RuntimeError(f"连接测试失败（{chat_url}）：{e}") from e


def proxy_byok_generate(payload: dict[str, Any]) -> dict[str, Any]:
    api_url = (payload.get("api_url") or "https://api.openai.com/v1/chat/completions").strip()
    api_key = (payload.get("api_key") or "").strip()
    model = (payload.get("model") or "gpt-4o-mini").strip()
    prompt = (payload.get("prompt") or "").strip()

    if not api_key:
        raise ValueError("请先在右上角「AI 引擎配置」中填入你自己的 API Key（仅存本地浏览器，不落盘）。")
    if not prompt:
        raise ValueError("Prompt 不能为空。")

    chat_url, _ = derive_openai_urls(api_url)
    body = json.dumps(
        {
            "model": model,
            "messages": [
                {"role": "system", "content": "你是 hiccai-idea 顶级全媒介创意总监与数英奖终审红队主审。输出锋利、具体、去 AI 味、可执行。"},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.85,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        chat_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "HiccaiIdeaStudio/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            raw = resp.read().decode("utf-8")
            parsed = json.loads(raw)
            content = parsed["choices"][0]["message"]["content"]
            return {"content": content, "model": parsed.get("model", model)}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(_http_json_error_hint(e.code, detail)) from e
    except Exception as e:
        raise RuntimeError(f"模型请求失败: {e}") from e


class StudioHandler(BaseHTTPRequestHandler):
    server_version = "HiccaiIdeaStudio/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        # Quiet clean logging
        sys.stderr.write(f"[hiccai-idea] {self.address_string()} - {format % args}\n")

    def _send_json(self, data: Any, status: int = 200) -> None:
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length).decode("utf-8")
        return json.loads(raw) if raw else {}

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/health":
            self._send_json({"ok": True, "service": "hiccai-idea-studio"})
            return

        if path == "/api/bootstrap":
            try:
                self._send_json(load_bootstrap_data())
            except Exception as e:
                self._send_json({"error": str(e)}, status=500)
            return

        # Serve static files from PUBLIC_DIR
        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        file_path = (PUBLIC_DIR / rel).resolve()
        if not str(file_path).startswith(str(PUBLIC_DIR.resolve())) or not file_path.is_file():
            file_path = PUBLIC_DIR / "index.html"

        mime, _ = mimetypes.guess_type(str(file_path))
        content = file_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        try:
            body = self._read_json_body()
            if path == "/api/forge":
                self._send_json(run_forge(body))
            elif path == "/api/scan-copy":
                self._send_json(scan_copy(body.get("text", "")))
            elif path == "/api/models":
                self._send_json(fetch_upstream_models(body))
            elif path == "/api/test-connection":
                self._send_json(test_upstream_connection(body))
            elif path == "/api/generate":
                self._send_json(proxy_byok_generate(body))
            else:
                self._send_json({"error": "Not Found"}, status=404)
        except ValueError as e:
            self._send_json({"error": str(e)}, status=400)
        except Exception as e:
            self._send_json({"error": str(e)}, status=500)


def main() -> None:
    port = int(os.environ.get("PORT", "8799"))
    host = os.environ.get("HOST", "127.0.0.1")
    httpd = ThreadingHTTPServer((host, port), StudioHandler)
    print(f"hiccai-idea Studio running at http://{host}:{port}", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
