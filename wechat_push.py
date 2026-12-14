#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""WeChat relay push via PushPlus / ServerChan. ASCII source only."""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path


def _short(t: str, n: int = 72) -> str:
    t = " ".join((t or "").split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "..."


def build_message(selected: list, digest_path: Path, cfg: dict) -> tuple[str, str]:
    day = digest_path.stem.replace("Digest-", "") if digest_path else ""
    title = f"Defense Digest {day} ({len(selected)})"
    lines = [
        f"## Defense literature digest | {day}",
        "",
        f"- selected: **{len(selected)}**",
        f"- file: `{digest_path.name if digest_path else 'N/A'}`",
    ]
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    branch = os.environ.get("GITHUB_REF_NAME") or "main"
    out_rel = ""
    d = cfg.get("delivery") or {}
    if digest_path:
        try:
            out_rel = digest_path.as_posix()
            if "output/" in out_rel:
                out_rel = out_rel[out_rel.index("output/") :]
            elif digest_path.name:
                out_rel = f"output/{digest_path.name}"
        except Exception:
            out_rel = f"output/{digest_path.name}"
    if repo and out_rel:
        url = f"https://github.com/{repo}/blob/{branch}/{out_rel}"
        lines += ["", f"- full digest: {url}"]
    lines += ["", "---", ""]
    if not selected:
        lines.append("No paper selected this run.")
    else:
        for i, p in enumerate(selected, 1):
            doi = (p.get("doi") or "").strip()
            link = f"https://doi.org/{doi}" if doi else (p.get("url") or "")
            why = ""
            zh = p.get("zh") or {}
            if zh.get("why"):
                why = " ".join(str(zh.get("why")).splitlines()[:2])[:120]
            lines.append(f"### {i}. {_short(p.get('title') or 'untitled')}")
            lines.append("")
            lines.append(
                f"- score: **{p.get('score')}/10** | {p.get('journal') or 'N/A'} | {p.get('pub_date') or 'N/A'}"
            )
            if link:
                lines.append(f"- link: {link}")
            if why:
                lines.append(f"- why: {why}")
            lines.append("")
    return title, "\n".join(lines)


def _post_form(url: str, data: dict, timeout: int = 30) -> dict:
    body = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "literature-defense-push/wechat",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", errors="replace")
    try:
        return json.loads(raw)
    except Exception:
        return {"raw": raw}


def _post_json(url: str, data: dict, timeout: int = 30) -> dict:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "literature-defense-push/wechat",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", errors="replace")
    try:
        return json.loads(raw)
    except Exception:
        return {"raw": raw}


def push_wechat(selected: list, digest_path: Path, cfg: dict) -> bool:
    w = (cfg.get("delivery") or {}).get("wechat") or {}
    if w.get("enabled") is False:
        print("[wechat] disabled", file=sys.stderr)
        return False
    provider = (w.get("provider") or "pushplus").strip().lower()
    title, content = build_message(selected, digest_path, cfg)
    prefix = (w.get("title_prefix") or "").strip()
    if prefix:
        title = f"{prefix} | {title}"

    if provider in ("pushplus", "push-plus"):
        token = (
            os.environ.get(w.get("token_env") or "PUSHPLUS_TOKEN")
            or (w.get("token") or "")
        ).strip()
        if not token:
            raise RuntimeError(
                "wechat.enabled=true but PUSHPLUS_TOKEN (or configured token_env) is missing"
            )
        resp = _post_json(
            "https://www.pushplus.plus/send",
            {
                "token": token,
                "title": title[:100],
                "content": content,
                "template": "markdown",
            },
        )
        code = resp.get("code")
        ok = code == 200 or str(code) == "200"
        print(f"[wechat] pushplus code={code} msg={resp.get('msg')}", file=sys.stderr)
        if not ok:
            raise RuntimeError(f"pushplus push failed: code={code} msg={resp.get('msg')}")
        return True

    if provider in ("serverchan", "server_chan", "sct"):
        key = (
            os.environ.get(w.get("token_env") or "SERVERCHAN_SENDKEY")
            or (w.get("sendkey") or w.get("token") or "")
        ).strip()
        if not key:
            raise RuntimeError(
                "wechat.enabled=true but SERVERCHAN_SENDKEY (or configured token_env) is missing"
            )
        url = f"https://sctapi.ftqq.com/{key}.send"
        resp = _post_form(url, {"title": title[:100], "desp": content})
        code = resp.get("code")
        ok = code == 0 or str(code) == "0"
        print(f"[wechat] serverchan code={code} msg={resp.get('message') or resp.get('msg')}", file=sys.stderr)
        if not ok:
            raise RuntimeError(
                f"Server酱 push failed: code={code} msg={resp.get('message') or resp.get('msg')}"
            )
        return True

    raise RuntimeError(f"unknown wechat provider: {provider}")
