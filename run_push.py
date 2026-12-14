#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Defense-first multi-source literature digest. ASCII source only (\\u escapes)."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta
from html import unescape
from pathlib import Path

from wechat_push import push_wechat

ROOT = Path(__file__).resolve().parent
CFG_PATH = ROOT / "config.json"
UA = "literature-defense-push/0.5 (mailto={m})"
PENDING = "\u6458\u8981\u672a\u63d0\u4f9b"
MAX_ZH = 200
SECTIONS = [
    ("\u6838\u5fc3\u79d1\u5b66\u95ee\u9898", "scientific_question"),
    ("\u6570\u636e/\u6837\u672c\u6765\u6e90", "data_source"),
    ("\u6837\u672c\u89c4\u6a21", "sample_size"),
    ("\u6574\u4f53\u7814\u7a76\u601d\u8def", "approach"),
    ("\u6838\u5fc3\u53d1\u73b0", "findings"),
    ("\u6700\u7ec8\u7ed3\u8bba", "conclusion"),
    ("\u5c40\u9650\u6027", "limitations"),
]
MOD_RANK = {"confirmed_mag": 3, "hint_mag": 1, "unknown": 0, "hint_raw": -1}
MOD_ZH = {
    "confirmed_mag": "MAG(OA)",
    "hint_mag": "maybe-MAG(abstract)",
    "hint_raw": "maybe-raw-metagenome(abstract)",
    "unknown": "modality-unknown",
}
DEFENSE_QUERY = (
    '"antiphage defense" OR "prokaryotic defense system" OR "bacterial immune system" OR '
    '"defense island" OR DefenseFinder OR PADLOC OR "abortive infection" OR '
    '"restriction-modification" OR anti-CRISPR OR "anti-defense"'
)


def load_cfg(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def get(url: str, mail: str, timeout: int = 45, json_mode: bool = True):
    req = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": UA.format(m=mail)},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read().decode("utf-8", errors="replace")
    return json.loads(raw) if json_mode else raw


def strip_html(t: str) -> str:
    t = unescape(t or "")
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def norm_title(t: str) -> str:
    t = re.sub(r"[^a-z0-9]+", " ", (t or "").lower())
    return re.sub(r"\s+", " ", t).strip()


def parse_ymd(s: str | None):
    if not s:
        return None
    m = re.match(r"^(\d{4})(?:-(\d{2}))?(?:-(\d{2}))?", str(s).strip().replace("/", "-"))
    if not m:
        return None
    try:
        return date(int(m.group(1)), int(m.group(2) or 1), int(m.group(3) or 1))
    except ValueError:
        return None


def md(s: str) -> str:
    return (s or "N/A").replace("|", "\\|").replace("\n", " ").strip()


def short(t: str, n: int = 64) -> str:
    t = re.sub(r"\s+", " ", (t or "").strip())
    return t if len(t) <= n else t[: n - 1].rstrip() + "..."


def clip_zh(s: str, n: int = MAX_ZH) -> str:
    s = (s or "").strip()
    chars = list(s)
    if len(chars) <= n:
        return s
    return "".join(chars[: n - 1]) + "..."


def strip_bullet_prefix(x: str) -> str:
    s = (x or "").strip()
    # Only real list markers ("- ", "* ", "1. ", "1) "); keep numbers like 873,716 intact.
    re_mark = re.compile(r"^([-*+]|\d+[.)])\s+")
    while True:
        n = re_mark.sub("", s, count=1).strip()
        if n == s:
            break
        s = n
    return s


def to_bullet_lines(s: str, n: int = MAX_ZH) -> list[str]:
    s = clip_zh(s, n)
    if not s:
        return [f"- {PENDING}"]
    parts = [strip_bullet_prefix(x) for x in re.split(r"[\r\n]+", s) if x.strip()]
    if len(parts) <= 1:
        one = parts[0] if parts else strip_bullet_prefix(s)
        if re.search(r"[;\uFF1B]", one or ""):
            parts = [strip_bullet_prefix(x) for x in re.split(r"[;\uFF1B]", one) if x.strip()]
        else:
            parts = [one] if one else []
    out, used = [], 0
    for p in parts:
        p = strip_bullet_prefix(clip_zh(p, max(20, n - used)))
        if not p:
            continue
        if used + len(list(p)) > n and out:
            break
        out.append(f"- {p}")
        used += len(list(p))
        if used >= n:
            break
    return out or [f"- {clip_zh(strip_bullet_prefix(s))}"]


def paper(source, id_, title, abstract, authors, journal, doi, url, pub, cited=0):
    return {
        "source": source,
        "id": id_,
        "title": title or "",
        "abstract": abstract or "",
        "authors": authors or [],
        "journal": journal or "",
        "doi": (doi or "").replace("https://doi.org/", ""),
        "url": url or "",
        "pub_date": pub.isoformat() if pub else "",
        "pub_date_obj": pub,
        "cited_by": cited or 0,
    }


def fetch_openalex(cfg, start, end, n):
    mail = cfg.get("openalex_mailto", "literature-push@local.invalid")
    q = " OR ".join(
        f'"{k}"'
        for k in [
            "antiphage defense",
            "prokaryotic defense system",
            "bacterial immune system",
            "defense island",
            "DefenseFinder",
            "PADLOC",
            "abortive infection",
            "restriction-modification system",
        ]
    )
    params = urllib.parse.urlencode(
        {
            "search": q,
            "filter": (
                f"from_publication_date:{start.isoformat()},"
                f"to_publication_date:{end.isoformat()},"
                "type:article|preprint|review"
            ),
            "sort": "relevance_score:desc",
            "per_page": min(n, 50),
            "mailto": mail,
        }
    )
    data = get("https://api.openalex.org/works?" + params, mail)
    out = []
    for w in data.get("results") or []:
        inv = w.get("abstract_inverted_index") or {}
        abs_ = " ".join(
            wrd
            for wrd, _ in sorted(
                ((wrd, p) for wrd, ps in inv.items() for p in ps), key=lambda x: x[1]
            )
        )
        authors = [
            a
            for a in (
                (a.get("author") or {}).get("display_name")
                for a in (w.get("authorships") or [])[:12]
            )
            if a
        ]
        doi = (w.get("doi") or "").replace("https://doi.org/", "")
        pub = parse_ymd(w.get("publication_date") or str(w.get("publication_year") or ""))
        host = ((w.get("primary_location") or {}).get("source") or {}).get("display_name") or ""
        out.append(
            paper(
                "openalex",
                (w.get("id") or "").rsplit("/", 1)[-1],
                w.get("display_name") or "",
                abs_,
                authors,
                host,
                doi,
                f"https://doi.org/{doi}" if doi else (w.get("id") or ""),
                pub,
                w.get("cited_by_count") or 0,
            )
        )
    return out


def fetch_pubmed(cfg, start, end, n):
    mail = cfg.get("ncbi_email", "literature-push@local.invalid")
    tool = cfg.get("ncbi_tool", "lit_radar_public")
    topic = (
        '("defense system"[Title/Abstract] OR antiphage[Title/Abstract] OR '
        '"bacterial immune"[Title/Abstract] OR "archaeal defense"[Title/Abstract] OR '
        '"defense island"[Title/Abstract] OR DefenseFinder[Title/Abstract] OR '
        "PADLOC[Title/Abstract] OR \"abortive infection\"[Title/Abstract] OR "
        '"restriction-modification"[Title/Abstract] OR anti-CRISPR[Title/Abstract] OR '
        '"anti-defense"[Title/Abstract])'
    )
    host = (
        "(bacteria[Title/Abstract] OR archaea[Title/Abstract] OR prokaryot*[Title/Abstract] OR "
        "phage[Title/Abstract] OR bacteriophage[Title/Abstract])"
    )
    dates = (
        f'("{start.strftime("%Y/%m/%d")}"[Date - Publication] : '
        f'"{end.strftime("%Y/%m/%d")}"[Date - Publication])'
    )
    term = " AND ".join([topic, host, dates])
    ids = (
        (
            get(
                "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?"
                + urllib.parse.urlencode(
                    {
                        "db": "pubmed",
                        "term": term,
                        "retmax": n,
                        "retmode": "json",
                        "sort": "relevance",
                        "tool": tool,
                        "email": mail,
                    }
                ),
                mail,
            ).get("esearchresult")
            or {}
        ).get("idlist")
        or []
    )
    if not ids:
        return []
    time.sleep(0.34)
    xml = get(
        "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?"
        + urllib.parse.urlencode(
            {
                "db": "pubmed",
                "id": ",".join(ids),
                "retmode": "xml",
                "tool": tool,
                "email": mail,
            }
        ),
        mail,
        timeout=60,
        json_mode=False,
    )
    out = []
    for block in re.split(r"<PubmedArticle>", xml)[1:]:
        g = lambda pat, flags=0: (
            re.search(pat, block, flags).group(1) if re.search(pat, block, flags) else ""
        )
        pmid = g(r"<PMID[^>]*>(\d+)</PMID>")
        title = strip_html(g(r"<ArticleTitle>(.*?)</ArticleTitle>", re.S))
        abstract = " ".join(
            strip_html(x)
            for x in re.findall(r"<AbstractText[^>]*>(.*?)</AbstractText>", block, re.S)
        )
        journal = strip_html(g(r"<Title>(.*?)</Title>", re.S)) or strip_html(
            g(r"<ISOAbbreviation>(.*?)</ISOAbbreviation>")
        )
        authors = []
        for am in re.finditer(
            r"<Author[^>]*>.*?<LastName>(.*?)</LastName>.*?(?:<ForeName>(.*?)</ForeName>)?.*?</Author>",
            block,
            re.S,
        ):
            authors.append(f"{strip_html(am.group(2) or '')} {strip_html(am.group(1))}".strip())
        doi = g(r'<ArticleId IdType="doi">(.*?)</ArticleId>')
        y = g(r"<PubDate>.*?<Year>(\d{4})</Year>", re.S)
        mo = g(r"<PubDate>.*?<Month>(\w+)</Month>", re.S) or "1"
        d = g(r"<PubDate>.*?<Day>(\d{1,2})</Day>", re.S) or "1"
        pub = None
        if y:
            mmap = {
                "Jan": 1, "Feb": 2, "Mar": 3, "Apr": 4, "May": 5, "Jun": 6,
                "Jul": 7, "Aug": 8, "Sep": 9, "Oct": 10, "Nov": 11, "Dec": 12,
            }
            mi = int(mo) if mo.isdigit() else mmap.get(mo[:3], 1)
            try:
                pub = date(int(y), mi, int(d))
            except ValueError:
                pub = date(int(y), mi, 1)
        out.append(
            paper(
                "pubmed",
                pmid,
                title,
                abstract,
                authors[:12],
                journal,
                doi,
                f"https://doi.org/{doi}"
                if doi
                else (f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else ""),
                pub,
            )
        )
    return out


def fetch_europe_pmc(cfg, start, end, n):
    mail = cfg.get("openalex_mailto", "literature-push@local.invalid")
    q = f"({DEFENSE_QUERY}) AND (FIRST_PDATE:[{start.isoformat()} TO {end.isoformat()}])"
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/search?" + urllib.parse.urlencode(
        {
            "query": q,
            "format": "json",
            "pageSize": min(n, 50),
            "resultType": "core",
            "sort": "RELEVANCE",
        }
    )
    data = get(url, mail)
    out = []
    for w in (data.get("resultList") or {}).get("result") or []:
        doi = w.get("doi") or ""
        pub = parse_ymd(w.get("firstPublicationDate") or w.get("pubYear"))
        al = w.get("authorString") or ""
        authors = [a.strip() for a in al.split(",")[:8] if a.strip()] if al else []
        pid = w.get("id") or w.get("pmid") or doi or ""
        url_p = (
            f"https://doi.org/{doi}"
            if doi
            else f"https://europepmc.org/article/{w.get('source', 'MED')}/{pid}"
        )
        out.append(
            paper(
                "europe_pmc",
                str(pid),
                w.get("title") or "",
                w.get("abstractText") or "",
                authors,
                w.get("journalTitle") or "",
                doi,
                url_p,
                pub,
                int(w.get("citedByCount") or 0),
            )
        )
    return out


def fetch_crossref(cfg, start, end, n, preprint_only=False):
    mail = cfg.get("openalex_mailto", "literature-push@local.invalid")
    filt = [f"from-pub-date:{start.isoformat()}", f"until-pub-date:{end.isoformat()}"]
    if preprint_only:
        filt.append("prefix:10.1101")
    params = {
        "query": "antiphage defense OR prokaryotic defense system OR DefenseFinder OR PADLOC",
        "filter": ",".join(filt),
        "rows": min(n, 50),
        "mailto": mail,
    }
    data = get("https://api.crossref.org/works?" + urllib.parse.urlencode(params), mail)
    out = []
    src = "biorxiv_medrxiv" if preprint_only else "crossref"
    for w in (data.get("message") or {}).get("items") or []:
        doi = w.get("DOI") or ""
        title = " ".join(w.get("title") or [])
        abstract = strip_html(w.get("abstract") or "")
        journal = " ".join(w.get("container-title") or []) or (
            "bioRxiv/medRxiv" if preprint_only else ""
        )
        authors = []
        for a in (w.get("author") or [])[:8]:
            name = f"{a.get('given', '')} {a.get('family', '')}".strip()
            if name:
                authors.append(name)
        issued = ((w.get("issued") or {}).get("date-parts") or [[None]])[0]
        pub = None
        if issued and issued[0]:
            try:
                pub = date(
                    int(issued[0]),
                    int(issued[1] if len(issued) > 1 else 1),
                    int(issued[2] if len(issued) > 2 else 1),
                )
            except Exception:
                pub = parse_ymd(str(issued[0]))
        out.append(
            paper(
                src,
                doi or title[:40],
                title,
                abstract,
                authors,
                journal,
                doi,
                f"https://doi.org/{doi}" if doi else "",
                pub,
            )
        )
    return out


def fetch_semantic_scholar(cfg, start, end, n):
    mail = cfg.get("openalex_mailto", "literature-push@local.invalid")
    y0, y1 = start.year, end.year
    params = urllib.parse.urlencode(
        {
            "query": "antiphage defense OR prokaryotic defense system OR DefenseFinder OR PADLOC",
            "limit": min(n, 50),
            "fields": "title,abstract,authors,venue,year,externalIds,publicationDate,citationCount",
            "year": f"{y0}-{y1}",
        }
    )
    try:
        data = get(
            "https://api.semanticscholar.org/graph/v1/paper/search?" + params,
            mail,
            timeout=50,
        )
    except Exception:
        params = urllib.parse.urlencode(
            {
                "query": "prokaryotic antiphage defense system",
                "limit": min(n, 30),
                "fields": "title,abstract,authors,venue,year,externalIds,publicationDate,citationCount",
            }
        )
        data = get(
            "https://api.semanticscholar.org/graph/v1/paper/search?" + params,
            mail,
            timeout=50,
        )
    out = []
    for w in data.get("data") or []:
        ext = w.get("externalIds") or {}
        doi = ext.get("DOI") or ""
        pub = parse_ymd(w.get("publicationDate") or str(w.get("year") or ""))
        if pub and not (start <= pub <= end):
            continue
        authors = [a.get("name") for a in (w.get("authors") or [])[:8] if a.get("name")]
        pid = w.get("paperId") or doi
        out.append(
            paper(
                "semantic_scholar",
                pid,
                w.get("title") or "",
                w.get("abstract") or "",
                authors,
                w.get("venue") or "",
                doi,
                f"https://doi.org/{doi}"
                if doi
                else f"https://www.semanticscholar.org/paper/{pid}",
                pub,
                w.get("citationCount") or 0,
            )
        )
    return out


FETCHERS = {
    "openalex": fetch_openalex,
    "pubmed": fetch_pubmed,
    "europe_pmc": fetch_europe_pmc,
    "crossref": lambda c, s, e, n: fetch_crossref(c, s, e, n, False),
    "biorxiv_medrxiv": lambda c, s, e, n: fetch_crossref(c, s, e, n, True),
    "semantic_scholar": fetch_semantic_scholar,
}



def load_seen(path: Path) -> list:
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("items") or [])
    except Exception as e:
        print(f"[warn] load seen failed: {e}", file=sys.stderr)
        return []


def prune_seen(items: list, expire_days: int, today: date | None = None) -> list:
    today = today or date.today()
    keep = []
    for it in items or []:
        raw = str(it.get("pushed_at") or "")[:10]
        d = parse_ymd(raw)
        if d is None:
            continue
        if (today - d).days <= int(expire_days):
            keep.append(it)
    return keep


def seen_indexes(items: list) -> tuple[set, set]:
    dois, titles = set(), set()
    for it in items or []:
        doi = (it.get("doi") or "").lower().strip()
        nt = (it.get("title_norm") or "") or norm_title(it.get("title") or "")
        if doi:
            dois.add(doi)
        if nt:
            titles.add(nt)
    return dois, titles


def paper_is_seen(p: dict, dois: set, titles: set) -> bool:
    doi = (p.get("doi") or "").lower().strip()
    nt = norm_title(p.get("title") or "")
    if doi and doi in dois:
        return True
    if nt and nt in titles:
        return True
    return False


def remember_selected(items: list, selected: list, today: date | None = None) -> list:
    today = today or date.today()
    out = list(items or [])
    dois, titles = seen_indexes(out)
    for p in selected or []:
        doi = (p.get("doi") or "").lower().strip()
        nt = norm_title(p.get("title") or "")
        if (doi and doi in dois) or (nt and nt in titles):
            continue
        out.append(
            {
                "doi": doi,
                "title": (p.get("title") or "")[:300],
                "title_norm": nt,
                "pushed_at": today.isoformat(),
            }
        )
        if doi:
            dois.add(doi)
        if nt:
            titles.add(nt)
    return out


def save_seen(path: Path, items: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps({"items": items}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def dedup(papers):
    seen_d, seen_t, out = set(), set(), []
    for p in papers:
        doi = (p.get("doi") or "").lower().strip()
        nt = norm_title(p.get("title") or "")
        if (doi and doi in seen_d) or (nt and nt in seen_t):
            continue
        if doi:
            seen_d.add(doi)
        if nt:
            seen_t.add(nt)
        out.append(p)
    return out


def journal_name_variants(journal: str) -> list[str]:
    j = (journal or "").strip()
    if not j:
        return []
    out = [j]
    for sep in (":", " - ", " ("):
        if sep in j:
            out.append(j.split(sep, 1)[0].strip())
    if j.lower().startswith("the "):
        out.append(j[4:].strip())
    seen, uniq = set(), []
    for x in out:
        k = x.lower()
        if x and k not in seen:
            seen.add(k)
            uniq.append(x)
    return uniq


def fetch_easyscholar_rank(journal: str, cfg: dict, cache: dict) -> dict:
    empty = {"sciif5": "N/A", "sciUp": "N/A"}
    j0 = (journal or "").strip()
    if not j0:
        return empty
    if j0 in cache:
        return cache[j0]
    es = cfg.get("easyscholar") or {}
    if es.get("enabled") is False:
        cache[j0] = empty
        return empty
    key = (
        os.environ.get(es.get("secret_key_env") or "EASYSCHOLAR_SECRET_KEY")
        or (es.get("secret_key") or "")
    ).strip()
    if not key:
        print("[warn] EASYSCHOLAR_SECRET_KEY missing; journal rank = N/A", file=sys.stderr)
        cache[j0] = empty
        return empty
    mail = cfg.get("openalex_mailto", "literature-push@local.invalid")
    best = dict(empty)
    for name in journal_name_variants(j0):
        if name in cache and cache[name] != empty:
            cache[j0] = cache[name]
            return cache[name]
        url = "https://www.easyscholar.cc/open/getPublicationRank?" + urllib.parse.urlencode(
            {"secretKey": key, "publicationName": name}
        )
        time.sleep(float(es.get("min_interval_sec") or 0.55))
        try:
            data = get(url, mail, timeout=30)
            if int(data.get("code") or 0) != 200:
                print(f"[warn] easyScholar '{name}': {data.get('msg')}", file=sys.stderr)
                continue
            all_rank = (((data.get("data") or {}).get("officialRank") or {}).get("all") or {})
            sciif5 = all_rank.get("sciif5") or all_rank.get("sciif")
            sci_up = all_rank.get("sciUp") or all_rank.get("sciBase") or all_rank.get("sci")
            out = {"sciif5": str(sciif5 or "N/A"), "sciUp": str(sci_up or "N/A")}
            cache[name] = out
            if out["sciif5"] != "N/A" or out["sciUp"] != "N/A":
                cache[j0] = out
                return out
            best = out
        except Exception as e:
            print(f"[warn] easyScholar '{name}': {e}", file=sys.stderr)
    cache[j0] = best
    return best


def enrich_journal_metrics(selected, cfg):
    cache = {}
    for p in selected:
        r = fetch_easyscholar_rank(p.get("journal") or "", cfg, cache)
        p["sciif5"] = r["sciif5"]
        p["sciUp"] = r["sciUp"]
    return selected


def score_defense(p, cfg):
    text = f"{p.get('title', '')} {p.get('abstract', '')}".lower()
    journal = (p.get("journal") or "").lower()
    authors = " ".join(p.get("authors") or []).lower()
    kw = cfg.get("defense_keywords") or {}
    inc = [k.lower() for k in kw.get("include") or []]
    boost = [k.lower() for k in kw.get("boost") or []]
    exc = [k.lower() for k in kw.get("exclude") or []]
    reasons = []
    hi = [k for k in inc if k in text]
    hb = [k for k in boost if k in text]
    he = [k for k in exc if k in text]
    topic = 5.0 * (min(len(hi), 5) / 5.0)
    if hb:
        topic = min(5.0, topic + 0.2 * min(len(hb), 3))
        reasons.append("defense_boost:" + ",".join(hb[:4]))
    if hi:
        reasons.append("defense_kw:" + ",".join(hi[:5]))
    mc = [
        "defensefinder",
        "padloc",
        "co-occurrence",
        "mutual exclus",
        "comparative genomic",
        "phylogen",
        "defense island",
        "antiphage",
    ]
    method = min(2.0, 0.35 * sum(1 for c in mc if c in text))
    venue = 0.0
    for j in cfg.get("priority_journals") or []:
        if j and j.lower() in journal:
            venue = 1.0
            reasons.append("priority_journal")
            break
    for a in cfg.get("priority_authors") or []:
        if a and a.lower() in authors:
            venue = min(1.5, venue + 0.5)
            reasons.append("priority_author")
            break
    nc = ["novel", "new defense", "candidate system", "previously unknown", "discovery"]
    novelty = min(1.0, 0.25 * sum(1 for c in nc if c in text))
    meta = (0.3 if p.get("doi") else 0.0) + (0.2 if p.get("abstract") else 0.0)
    total = topic + method + venue + novelty + meta
    if he:
        total *= 0.3
        reasons.append("exclude:" + ",".join(he[:3]))
    editing = ["genome editing", "gene therapy", "base editor", "prime editing", "car-t"]
    anchor = any(
        x in text
        for x in [
            "antiphage",
            "defense system",
            "defense island",
            "abortive infection",
            "padloc",
            "defensefinder",
        ]
    )
    if any(c in text for c in editing) and not anchor:
        total *= 0.25
        reasons.append("exclude:editing-without-defense")
    if topic < 1.0 and method < 0.5:
        total *= 0.2
        reasons.append("weak_defense_signal")
    return round(min(10.0, total), 2), reasons


def tag_modality(p, cfg):
    text = f" {p.get('title', '')} {p.get('abstract', '')} ".lower()
    mod = cfg.get("modality") or {}
    if any(t in text for t in [x.lower() for x in mod.get("mag_terms") or []]) or re.search(
        r"\bmags?\b", text
    ):
        return "hint_mag"
    if any(t in text for t in [x.lower() for x in mod.get("raw_terms") or []]):
        return "hint_raw"
    return "unknown"


def confirm_mag_fulltext(p, cfg):
    doi = (p.get("doi") or "").strip()
    if not doi:
        return None
    mail = cfg.get("openalex_mailto", "literature-push@local.invalid")
    terms = [t.lower() for t in (cfg.get("modality") or {}).get("mag_terms") or []]
    try:
        ups = get(f"https://api.unpaywall.org/v2/{urllib.parse.quote(doi)}?email={mail}", mail)
        url = (ups.get("best_oa_location") or {}).get("url_for_pdf") or (
            ups.get("best_oa_location") or {}
        ).get("url")
        if not url:
            return None
        time.sleep(0.2)
        body = get(url, mail, timeout=50, json_mode=False).lower()
        if "\x00" in body[:1000] or len(body) < 500:
            return None
        body = strip_html(body)[:200000]
        if any(t in body for t in terms) and (
            "metagenome-assembled" in body
            or "metagenome assembled" in body
            or re.search(r"\bmags?\b", body)
        ):
            if any(
                x in body
                for x in [
                    "defense",
                    "antiphage",
                    "crispr",
                    "restriction-modification",
                    "padloc",
                    "defensefinder",
                ]
            ):
                return "confirmed_mag"
    except Exception:
        return None
    return None


def select_papers(papers, cfg, start, end, seen_dois=None, seen_titles=None):
    pool_n = int((cfg.get("search") or {}).get("candidate_pool_size") or 40)
    final_n = int((cfg.get("search") or {}).get("final_selection_count") or 5)
    scored = []
    for p in papers:
        pub = p.get("pub_date_obj")
        if pub is not None and not (start <= pub <= end):
            continue
        if paper_is_seen(p, seen_dois or set(), seen_titles or set()):
            continue
        score, reasons = score_defense(p, cfg)
        if score < 2.0:
            continue
        item = dict(p)
        item.update(
            {
                "defense_score": score,
                "score": score,
                "reasons": reasons,
                "modality": tag_modality(p, cfg),
                "modality_note": "abstract_hint",
            }
        )
        scored.append(item)
    scored.sort(key=lambda x: -x["defense_score"])
    if (cfg.get("modality") or {}).get("fulltext_confirm", False):
        for p in scored[:12]:
            c = confirm_mag_fulltext(p, cfg)
            if c:
                p["modality"], p["modality_note"] = c, "oa_fulltext_confirmed"
    scored.sort(
        key=lambda x: (
            -x["defense_score"],
            -MOD_RANK.get(x.get("modality") or "unknown", 0),
            -(x.get("cited_by") or 0),
        )
    )
    pool = scored[:pool_n]
    return pool[:final_n], pool


def fill_zh(selected, cfg):
    ai = cfg.get("ai") or {}
    if not ai.get("enabled"):
        return selected
    provider = (ai.get("provider") or "openai_compatible").strip().lower()
    limit = int(ai.get("max_chars") or MAX_ZH)
    field = (cfg.get("research_profile") or {}).get("field") or ""
    zh_list = []

    if provider in ("openai_compatible", "openai", "api"):
        key_env = ai.get("api_key_env") or "AI_API_KEY"
        key = (os.environ.get(key_env) or (ai.get("api_key") or "")).strip()
        if not key:
            print(f"[warn] {key_env} missing; skip AI", file=sys.stderr)
            return selected
        try:
            from summarize_api import summarize_papers

            zh_list = summarize_papers(selected, field=field, cfg=ai, api_key=key)
        except Exception as e:
            print(f"[warn] AI summarize failed: {e}", file=sys.stderr)
            return selected
    elif provider in ("cursor_sdk", "cursor"):
        if not os.environ.get("CURSOR_API_KEY"):
            print("[warn] CURSOR_API_KEY missing; skip AI", file=sys.stderr)
            return selected
        tmp = ROOT / ".tmp"
        tmp.mkdir(exist_ok=True)
        inp, outp = tmp / "ai_in.json", tmp / "ai_out.json"
        payload = {
            "model": ai.get("model") or "composer-2.5",
            "field": field,
            "cwd": str(ROOT),
            "papers": [
                {
                    "title": p.get("title"),
                    "abstract": p.get("abstract"),
                    "journal": p.get("journal"),
                    "pub_date": p.get("pub_date"),
                    "doi": p.get("doi"),
                    "authors": p.get("authors") or [],
                }
                for p in selected
            ],
        }
        inp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        node = ai.get("node") or "node"
        script = ROOT / (ai.get("script") or "summarize.mjs")
        try:
            subprocess.run([node, str(script), str(inp), str(outp)], check=True, cwd=str(ROOT))
        except Exception as e:
            print(f"[warn] AI summarize failed: {e}", file=sys.stderr)
            return selected
        if not outp.exists():
            return selected
        zh_list = json.loads(outp.read_text(encoding="utf-8")).get("zh_list") or []
    else:
        print(f"[warn] unknown ai.provider: {provider}", file=sys.stderr)
        return selected

    for i, p in enumerate(selected):
        if i >= len(zh_list):
            continue
        zh = zh_list[i]
        for k in ["why"] + [x[1] for x in SECTIONS]:
            if k in zh:
                zh[k] = "\n".join(to_bullet_lines(zh.get(k) or "", limit))
        p["zh"] = zh
    return selected


def why_zh(p, cfg):
    field = (cfg.get("research_profile") or {}).get("field") or "defense-systems"
    bits = [f"related-to: {field}"]
    for r in p.get("reasons") or []:
        if r.startswith("defense_kw:"):
            bits.append("hit-defense-keywords")
        elif r.startswith("defense_boost:"):
            bits.append("hit-boost-topics")
        elif r == "priority_journal":
            bits.append("priority-journal-boost")
    mod = p.get("modality") or "unknown"
    if mod == "hint_mag":
        bits.append("abstract-hint-MAG")
    elif mod == "hint_raw":
        bits.append("abstract-hint-raw-metagenome")
    text = "; ".join(dict.fromkeys(bits))
    return "\n".join(to_bullet_lines(text, MAX_ZH))


def digest_root(cfg) -> Path:
    d = cfg.get("delivery") or {}
    env_out = os.environ.get("DIGEST_OUT_DIR")
    if env_out:
        return Path(env_out)
    return ROOT / (d.get("repo_output") or "output")


def seen_file_path(cfg) -> Path:
    d = cfg.get("delivery") or {}
    return digest_root(cfg) / (d.get("seen_file") or "seen.json")

def write_digest(selected, pool, cfg, start, end, ts):
    root = digest_root(cfg)
    root.mkdir(parents=True, exist_ok=True)
    day = ts.strftime("%Y-%m-%d")
    path = root / f"Digest-{day}.md"
    field = (cfg.get("research_profile") or {}).get("field") or ""
    srcs = ",".join((cfg.get("search") or {}).get("sources") or [])
    ai_on = "ON" if (cfg.get("ai") or {}).get("enabled") else "OFF"
    L = [
        f"# Literature Digest  |  {day}",
        "",
        "> Literature digest (keyword relevance first)",
        "",
        "```",
        "========================================",
        "  Literature Digest | Lit Radar",
        "========================================",
        "```",
        "",
        "## Run info",
        "",
        "| Item | Value |",
        "| --- | --- |",
        f"| Field | {md(field)} |",
        f"| Window | {start.isoformat()} ~ {end.isoformat()} |",
        f"| Sources | {md(srcs)} |",
        f"| Pool -> Selected | {len(pool)} -> **{len(selected)}** |",
        f"| Generated | {ts.strftime('%Y-%m-%d %H:%M:%S')} |",
        f"| AI summary | {ai_on} |",
        f"| Fulltext MAG confirm | {'ON' if (cfg.get('modality') or {}).get('fulltext_confirm') else 'OFF'} |",
        "",
        "---",
        "",
    ]
    if not selected:
        L += ["## Result", "", "> No paper selected.", ""]
    else:
        L += ["## TOC", ""]
        for i, p in enumerate(selected, 1):
            L.append(
                f"{i}. [{md(short(p.get('title') or ''))}](#paper-{i})  |  **{p.get('score')}/10**"
            )
        L += ["", "---", ""]

    for i, p in enumerate(selected, 1):
        a3 = ", ".join((p.get("authors") or [])[:3]) or "N/A"
        if len(p.get("authors") or []) > 3:
            a3 += " et al."
        doi = p.get("doi") or ""
        doi_l = f"https://doi.org/{doi}" if doi else (p.get("url") or "N/A")
        why = (p.get("zh") or {}).get("why") or why_zh(p, cfg)
        L += [
            f"## Paper {i}",
            "",
            f'<a id="paper-{i}"></a>',
            "",
            f"### {p.get('title') or 'untitled'}",
            "",
            "#### Metadata",
            "",
            "| Field | Value |",
            "| --- | --- |",
            f"| Journal | {md(p.get('journal') or 'N/A')} |",
            f"| sciif5 | {md(str(p.get('sciif5') or 'N/A'))} |",
            f"| sciUp | {md(str(p.get('sciUp') or 'N/A'))} |",
            f"| Date | {md(p.get('pub_date') or 'N/A')} |",
            f"| Authors | {md(a3)} |",
            f"| DOI | {md(doi_l)} |",
            f"| source | {md(p.get('source') or '')} |",
            f"| Defense score | **{p.get('score')}/10** |",
            f"| Modality | {MOD_ZH.get(p.get('modality') or 'unknown')} |",
            "",
            "#### Why selected",
            "",
        ]
        why_lines = [strip_bullet_prefix(x) for x in str(why).splitlines() if x.strip()]
        if why_lines:
            L.extend(f"- {x}" for x in why_lines)
        else:
            L.extend(to_bullet_lines(str(why)))
        L += ["", "#### Chinese notes", ""]
        zh = p.get("zh") or {}
        for lab, key in SECTIONS:
            L.append(f"**{lab}**")
            L.append("")
            body = zh.get(key) or PENDING
            for line in str(body).splitlines() or [PENDING]:
                L.append(f"- {strip_bullet_prefix(line) or PENDING}")
            L.append("")
        L += ["```", "----------------------------------------", "```", ""]

    (ROOT / "runs").mkdir(exist_ok=True)
    dump = [{k: v for k, v in p.items() if k != "pub_date_obj"} for p in selected]
    (ROOT / "runs" / f"run-{ts.strftime('%Y%m%d-%H%M%S')}.json").write_text(
        json.dumps(
            {
                "generated_at": ts.isoformat(),
                "window": [start.isoformat(), end.isoformat()],
                "selected": dump,
                "digest": str(path),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    path.write_text("\n".join(L), encoding="utf-8")
    return path


def run(cfg_path, lookback=None, count=None):
    cfg = load_cfg(cfg_path)
    search = cfg.setdefault("search", {})
    if lookback is not None:
        search["lookback_days"] = lookback
    if count is not None:
        search["final_selection_count"] = count
    end = date.today()
    start = end - timedelta(days=int(search.get("lookback_days") or 30))
    per = int(search.get("per_source_limit") or 15)
    papers, errors = [], []
    for name in search.get("sources") or list(FETCHERS):
        fn = FETCHERS.get(name)
        if not fn:
            print(f"[warn] unknown source: {name}", file=sys.stderr)
            continue
        try:
            got = fn(cfg, start, end, per)
            papers.extend(got)
            print(f"[ok] {name}: +{len(got)} total={len(papers)}", file=sys.stderr)
            time.sleep(0.25)
        except Exception as e:
            errors.append(f"{name}: {e}")
            print(f"[warn] {name}: {e}", file=sys.stderr)
    papers = dedup(papers)
    print(f"[ok] dedup={len(papers)}", file=sys.stderr)
    dcfg = cfg.get("delivery") or {}
    expire_days = int(dcfg.get("seen_expire_days") or 90)
    spath = seen_file_path(cfg)
    seen_items = prune_seen(load_seen(spath), expire_days)
    seen_dois, seen_titles = seen_indexes(seen_items)
    print(
        f"[ok] seen={len(seen_items)} expire_days={expire_days} file={spath}",
        file=sys.stderr,
    )
    selected, pool = select_papers(papers, cfg, start, end, seen_dois, seen_titles)
    print(f"[ok] selected={len(selected)} pool={len(pool)}", file=sys.stderr)
    selected = enrich_journal_metrics(selected, cfg)
    selected = fill_zh(selected, cfg)
    path = write_digest(selected, pool, cfg, start, end, datetime.now())
    print(f"[ok] digest={path}", file=sys.stderr)
    seen_items = remember_selected(seen_items, selected)
    save_seen(spath, seen_items)
    print(f"[ok] seen_saved n={len(seen_items)}", file=sys.stderr)
    try:
        push_wechat(selected, path, cfg)
    except Exception as e:
        print(f"[warn] wechat push failed: {e}", file=sys.stderr)
    if errors:
        print("[warn] " + " | ".join(errors), file=sys.stderr)
    return path


def main():
    ap = argparse.ArgumentParser(description="Defense-first literature digest")
    ap.add_argument("--config", type=Path, default=CFG_PATH)
    ap.add_argument("--lookback-days", type=int, default=None)
    ap.add_argument("--count", type=int, default=None)
    a = ap.parse_args()
    if not a.config.exists():
        print(f"Config not found: {a.config}", file=sys.stderr)
        return 1
    try:
        print(str(run(a.config, a.lookback_days, a.count)))
        return 0
    except Exception as e:
        print(f"[error] {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
