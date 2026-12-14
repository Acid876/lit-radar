#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OpenAI-compatible chat completions summarizer. ASCII source + \\u escapes."""
from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from typing import Any


KEYS = [
    "scientific_question",
    "data_source",
    "sample_size",
    "approach",
    "findings",
    "conclusion",
    "limitations",
]


def _extract_json(text: str) -> dict | None:
    if not text:
        return None
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    raw = fence.group(1) if fence else text
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        return json.loads(raw[start : end + 1])
    except Exception:
        return None


def _empty_zh(reason: str) -> dict:
    out = {"why": f"- {reason}"}
    for k in KEYS:
        out[k] = f"- \u5f85\u751f\u6210"
    return out


def _chat(api_base: str, api_key: str, model: str, messages: list, timeout: int = 120) -> str:
    base = (api_base or "https://api.openai.com/v1").rstrip("/")
    url = base + "/chat/completions"
    body = json.dumps(
        {
            "model": model,
            "temperature": 0.2,
            "messages": messages,
        },
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "lit-radar-public/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.loads(r.read().decode("utf-8", errors="replace"))
    choices = data.get("choices") or []
    if not choices:
        return ""
    msg = (choices[0].get("message") or {}).get("content") or ""
    return str(msg)


def summarize_one(paper: dict, field: str, ai_cfg: dict, api_key: str) -> dict:
    authors = ", ".join((paper.get("authors") or [])[:5])
    prompt = "\n".join(
        [
            "\u4f60\u662f\u79d1\u7814\u6587\u732e\u52a9\u624b\u3002\u53ea\u6839\u636e\u6807\u9898/\u6458\u8981/\u5143\u6570\u636e\u8f93\u51fa\u4e25\u683c JSON"
            "\uff08\u65e0 Markdown\u3001\u65e0\u5de5\u5177\u8c03\u7528\u3001\u65e0\u89e3\u91ca\uff09\u3002",
            f"\u7814\u7a76\u4e3b\u9898\uff1a{field}",
            "\u5b57\u6bb5\uff1awhy, scientific_question, data_source, sample_size, approach, findings, conclusion, limitations",
            "\u683c\u5f0f\uff1a",
            "1) \u6bcf\u5b57\u6bb5\u603b\u5b57\u6570<=200",
            "2) \u591a\u4fe1\u606f\u7528\u5206\u70b9\u884c\uff0c\u6bcf\u884c\u4ee5 '- ' \u5f00\u5934",
            "3) why=\u4e0e\u4e3b\u9898\u5173\u8054\uff1b\u5176\u4f59\u4e3a\u4e03\u6bb5\u89e3\u8bfb",
            "4) \u7f3a\u5931\u4fe1\u606f\u5199\u300c\u6458\u8981\u672a\u63d0\u4f9b\u300d\uff0c\u7981\u7f16\u9020\u6570\u5b57",
            "5) \u5168\u4e2d\u6587\u3001\u7b80\u77ed",
            "",
            f"\u6807\u9898\uff1a{paper.get('title') or ''}",
            f"\u671f\u520a\uff1a{paper.get('journal') or ''}",
            f"\u65e5\u671f\uff1a{paper.get('pub_date') or ''}",
            f"DOI: {paper.get('doi') or ''}",
            f"\u4f5c\u8005\uff1a{authors}",
            f"\u6458\u8981\uff1a{paper.get('abstract') or '(none)'}",
        ]
    )
    api_base = ai_cfg.get("api_base") or "https://api.openai.com/v1"
    model = ai_cfg.get("model") or "gpt-4o-mini"
    try:
        content = _chat(api_base, api_key, model, [{"role": "user", "content": prompt}])
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:300]
        return _empty_zh(f"HTTP {e.code}: {detail}")
    except Exception as e:
        return _empty_zh(str(e))
    parsed = _extract_json(content)
    if not parsed:
        return _empty_zh("\u6a21\u578b\u672a\u8fd4\u56de\u53ef\u89e3\u6790 JSON")
    out: dict[str, Any] = {"why": str(parsed.get("why") or "")}
    for k in KEYS:
        out[k] = str(parsed.get(k) or "\u6458\u8981\u672a\u63d0\u4f9b")
    return out


def summarize_papers(papers: list, field: str, cfg: dict, api_key: str) -> list:
    out = []
    for i, p in enumerate(papers or []):
        title = (p.get("title") or "")[:60]
        print(f"[ai] {i + 1}/{len(papers)} {title}", file=sys.stderr)
        out.append(summarize_one(p, field, cfg, api_key))
    return out
