import re
import time
from datetime import datetime

import requests

ANILIST_ENDPOINT = "https://graphql.anilist.co"

FORMATS = ["TV"]

QUERY = """
query ($page: Int!, $perPage: Int!) {
    Page(page: $page, perPage: $perPage) {
        pageInfo { currentPage hasNextPage }
        media(
            type: MANGA
            format: NOVEL
            countryOfOrigin: JP
            isAdult: false
            sort: POPULARITY_DESC
        ){
            title { english romaji }
        }
    }
}
"""

WORD_RE = re.compile(r"[A-Za-z0-9]+")
WS_RE = re.compile(r"\s+")

def normalize_spaces(s: str) -> str:
    return WS_RE.sub(" ", s).strip()

def english_title(title_obj) -> str:
    t = (title_obj or {}).get("english") or ""
    return normalize_spaces(t)

def word_count(s: str) -> int:
    return len(WORD_RE.findall(s))

def title_fetch(
    out_txt,
    min_tokens=6, 
    max_titles=10, 
    per_page=50, 
    sleep=5.0 ):
    '''Fetch English titles from AniList via GraphQL and write to output text file.'''
    
    session = requests.Session()
    page = 1
    kept = []
    seen_titles = set()
    

    while True:
        variables = {"page": page, "perPage": min(per_page, 50)}
        resp = session.post(ANILIST_ENDPOINT, json={"query": QUERY, "variables": variables}, timeout=30)
        resp.raise_for_status()
        payload = resp.json()
        
        if "errors" in payload:
            # Print the first error for quick diagnosis
            raise SystemExit(f"AniList GraphQL error: {payload['errors'][0]}")
        
        page_data = payload["data"]["Page"]
        media = page_data["media"] or []

        for m in media:
            title_en = english_title(m.get("title"))
            if not title_en:
                continue
            # Deduplicate case-insensitively after simple space normalization
            key = title_en.lower()
            if key in seen_titles:
                continue
            n = word_count(title_en)
            if n < min_tokens:
                continue

            kept.append({
                "title_en": title_en,
            })
            seen_titles.add(key)

            if len(kept) >= max_titles:
                break

        print(f"Page {page}: kept so far = {len(kept)}")
        if len(kept) >= max_titles or not page_data["pageInfo"]["hasNextPage"]:
            break

        page += 1
        time.sleep(sleep)
    
    # Write outputs
    with open(out_txt, "w", encoding="utf-8") as f:
        for row in kept:
            f.write(row["title_en"] + "\n")

    print(f"Done. Wrote {len(kept)} titles to {out_txt}")