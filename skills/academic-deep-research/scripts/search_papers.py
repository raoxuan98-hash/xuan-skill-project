#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Academic Paper Search Script
Search papers from arXiv API and Semantic Scholar API, merged and deduplicated.

Usage:
    python search_papers.py --topic "transformer attention" --max-results 20
    python search_papers.py --topic "推荐系统 生成式" --max-results 30

Output: JSON to stdout
"""

import json
import sys
import time
import re
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

ARXIV_API = "http://export.arxiv.org/api/query"
SEMANTIC_SCHOLAR_API = "https://api.semanticscholar.org/graph/v1/paper/search"


def fetch_url(url, max_retries=3):
    """Fetch URL with retry."""
    for attempt in range(max_retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "AcademicSearch/1.0"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                return resp.read()
        except Exception as e:
            if attempt == max_retries - 1:
                print(f"[WARN] Failed to fetch {url}: {e}", file=sys.stderr)
                return None
            time.sleep(1)
    return None


def build_arxiv_url(topic, max_results=20):
    """Build arXiv API URL.
    
    arXiv API uses its own query language. The key: spaces between +AND+
    must stay unencoded. So we build the URL manually.
    """
    terms = topic.strip().split()
    if len(terms) == 0:
        return None
    # Filter out stopwords that arXiv ignores
    stopwords = {"a", "an", "the", "of", "in", "on", "at", "to", "for",
                 "with", "by", "and", "or", "is", "are", "was", "were"}
    filtered = [t for t in terms if t.lower() not in stopwords]
    if not filtered:
        return None
    if len(filtered) == 1:
        query_str = f"all:{filtered[0]}"
    else:
        # arXiv query: all:term1+AND+all:term2+AND+...
        # The +AND+ spaces must be literal + signs in the query
        query_str = "+AND+".join([f"all:{t}" for t in filtered])
    
    # Build the URL manually to avoid double-encoding
    return (f"{ARXIV_API}?search_query={query_str}"
            f"&start=0&max_results={max_results}"
            f"&sortBy=relevance&sortOrder=descending")


def search_arxiv(topic, max_results=20):
    """Search arXiv API, return list of paper dicts."""
    url = build_arxiv_url(topic, max_results)
    if not url:
        return []
    data = fetch_url(url)
    if not data:
        return []

    ns = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
    root = ET.fromstring(data)
    papers = []

    for entry in root.findall("atom:entry", ns):
        paper_id = entry.find("atom:id", ns).text.strip()
        arxiv_id = paper_id.split("/abs/")[-1] if "/abs/" in paper_id else paper_id
        # Clean version suffix (e.g., v1, v2)
        arxiv_id_clean = re.sub(r"v\d+$", "", arxiv_id)

        title = entry.find("atom:title", ns).text.strip().replace("\n", " ").replace("  ", " ")
        summary = entry.find("atom:summary", ns).text.strip().replace("\n", " ").replace("  ", " ")

        authors = []
        for author in entry.findall("atom:author", ns):
            name = author.find("atom:name", ns)
            if name is not None:
                authors.append(name.text.strip())

        published = entry.find("atom:published", ns)
        year = published.text[:4] if published is not None else ""

        pdf_link = ""
        for link in entry.findall("atom:link", ns):
            if link.get("title") == "pdf":
                pdf_link = link.get("href", "")
                break
        if not pdf_link:
            pdf_link = f"https://arxiv.org/pdf/{arxiv_id_clean}.pdf"
        # Normalize arXiv PDF URL
        pdf_link = re.sub(r"v\d+$", "", pdf_link) + ".pdf" if "arxiv.org" in pdf_link and not pdf_link.endswith(".pdf") else pdf_link

        categories = []
        for cat in entry.findall("atom:category", ns):
            categories.append(cat.get("term", ""))

        paper = {
            "source": "arxiv",
            "arxiv_id": arxiv_id_clean,
            "title": title,
            "authors": authors,
            "year": int(year) if year else None,
            "abstract": summary,
            "pdf_url": pdf_link,
            "categories": categories,
            "citations": None,
        }
        papers.append(paper)

    return papers


def search_semantic_scholar(topic, max_results=20):
    """Search Semantic Scholar API, return list of paper dicts."""
    fields = "title,authors,year,abstract,externalIds,citationCount,url,publicationVenue"
    params = {
        "query": topic,
        "limit": min(max_results, 100),
        "fields": fields,
    }
    url = f"{SEMANTIC_SCHOLAR_API}?{urllib.parse.urlencode(params)}"
    data = fetch_url(url)
    if not data:
        return []

    try:
        result = json.loads(data)
    except json.JSONDecodeError:
        return []

    papers = []
    for p in result.get("data", []):
        authors = [a.get("name", "") for a in p.get("authors", []) if a.get("name")]
        external_ids = p.get("externalIds", {}) or {}
        arxiv_id = external_ids.get("ArXiv", "")

        paper = {
            "source": "semantic_scholar",
            "arxiv_id": arxiv_id,
            "title": p.get("title", ""),
            "authors": authors,
            "year": p.get("year"),
            "abstract": p.get("abstract", ""),
            "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}.pdf" if arxiv_id else "",
            "categories": [],
            "citations": p.get("citationCount"),
            "url": p.get("url", ""),
            "venue": (p.get("publicationVenue") or {}).get("name", ""),
        }
        papers.append(paper)

    return papers


def deduplicate(papers):
    """Deduplicate papers by arxiv_id or title similarity."""
    seen_ids = set()
    seen_titles = set()
    unique = []

    for p in papers:
        key = p["arxiv_id"] if p["arxiv_id"] else ""
        # Normalize title for dedup
        title_key = re.sub(r"[^a-z0-9]", "", p["title"].lower())[:60]

        if key and key in seen_ids:
            continue
        if title_key in seen_titles:
            continue

        if key:
            seen_ids.add(key)
        seen_titles.add(title_key)
        unique.append(p)

    return unique


def search(topic, max_results=30):
    """Search across both APIs, merge and deduplicate."""
    print(f"[INFO] Searching arXiv for: {topic}", file=sys.stderr)
    arxiv_papers = search_arxiv(topic, max_results)
    print(f"[INFO] Found {len(arxiv_papers)} papers from arXiv", file=sys.stderr)

    # Semantic Scholar often needs a brief delay
    time.sleep(1)
    print(f"[INFO] Searching Semantic Scholar for: {topic}", file=sys.stderr)
    ss_papers = search_semantic_scholar(topic, max_results)
    print(f"[INFO] Found {len(ss_papers)} papers from Semantic Scholar", file=sys.stderr)

    merged = arxiv_papers + ss_papers
    unique = deduplicate(merged)

    # Merge metadata: prefer arXiv info but supplement with Semantic Scholar
    arxiv_by_id = {p["arxiv_id"]: p for p in arxiv_papers if p["arxiv_id"]}
    ss_by_id = {p["arxiv_id"]: p for p in ss_papers if p["arxiv_id"]}
    ss_by_title = {}
    for p in ss_papers:
        tk = re.sub(r"[^a-z0-9]", "", p["title"].lower())[:60]
        ss_by_title[tk] = p

    for p in unique:
        if p["source"] == "arxiv" and p["arxiv_id"] in ss_by_id:
            ss_data = ss_by_id[p["arxiv_id"]]
            if ss_data["citations"]:
                p["citations"] = ss_data["citations"]
            if ss_data.get("venue"):
                p["venue"] = ss_data["venue"]
        elif p["source"] == "semantic_scholar" and not p["arxiv_id"]:
            pass  # Keep as-is

    return unique


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Search academic papers")
    parser.add_argument("--topic", "-t", required=True, help="Search topic")
    parser.add_argument("--max-results", "-n", type=int, default=30, help="Max results")
    parser.add_argument("--output", "-o", help="Output file path (default: stdout as JSON)")
    args = parser.parse_args()

    papers = search(args.topic, args.max_results)

    result = {
        "topic": args.topic,
        "total": len(papers),
        "papers": papers,
    }

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        print(f"[OK] Saved {len(papers)} papers to {args.output}", file=sys.stderr)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
