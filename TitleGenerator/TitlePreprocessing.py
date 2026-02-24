from pathlib import Path
import pandas as pd
import re
import string

# Keep apostrophes; remove the rest
PUNCT_TO_REMOVE = string.punctuation.replace("'", "")

def remove_punctuation_keep_contractions(text: str) -> str:
    """Remove punctuation but keep in-word apostrophes and hyphens."""
    if text is None:
        return ""
    # Normalize common Unicode variants
    text = (str(text)).replace("’", "'").replace("–", " ").replace("—", " ").replace("-", " ").replace("&", " and ")
    # Remove all ASCII punctuation except apostrophes
    tmp = text.translate(str.maketrans('', '', PUNCT_TO_REMOVE))
    # Remove non-ASCII punctuation like ellipsis, curly quotes, etc., but keep '
    tmp = re.sub(r"[^0-9A-Za-z'\s]", " ", tmp)
    # Drop apostrophes that are NOT between letters/digits (keep contractions/possessives)
    tmp = re.sub(r"(?<![0-9A-Za-z])'|'(?![0-9A-Za-z])", "", tmp)
    # Normalize whitespace
    return re.sub(r"\s+", " ", tmp).strip()

def remove_sequels_and_ordinals(text: str) -> str:
    if not text:
        return text
    t = str(text)

    # labels + number/roman (year 2, part ii)
    labels = r"(?:part|year)"
    t = re.sub(labels + r"\.?\s*(?:\d+|[ivxlcdm]+)\b", "", t, flags=re.IGNORECASE)

    # Collapse spaces and trim edge punctuation
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"^[\-:;]+|[\-:;]+$", "", t).strip()
    return t

def normalize_title(text: str) -> str:
    """
    One-pass normalization for dedupe keys:
    - lowercase
    - remove squel/part/year markers
    - remove punctuation (keep apostrophes)
    """
    if text is None:
        return ""
    s = str(text).lower()
    s = remove_sequels_and_ordinals(s)
    s = remove_punctuation_keep_contractions(s)
    return s

def prefix_overlap_duplicate(   
                            a: list[str],
                            b: list[str],
                            min_ratio: float = 0.75,
                            min_tokens: int = 4,
                            relative_to: str = "shorter") -> bool:
    """
    Consider two sequences duplicates if they share a long common prefix.

    relative_to:
        - "shorter": compare LCP length to the shorter sequence length (more permissive)
        - "longer":  compare LCP length to the longer sequence length (stricter)
    """
    if not a or not b:
        return False

    la, lb = len(a), len(b)
    # Longest common prefix length
    lcp = 0
    for x, y in zip(a, b):
        if x == y:
            lcp += 1
        else:
            break

    if lcp < min_tokens:
        return False

    denom = min(la, lb) if relative_to == "shorter" else max(la, lb)
    coverage = lcp / denom
    return coverage >= min_ratio

def preprocess( in_path: Path, 
                out_csv: Path, 
                text_col: str = "title_en", 
                prefix_dedupe: bool = True, 
                prefix_min_ratio: float = 0.75, 
                prefix_min_tokens: int = 4):

    in_path = Path(in_path)
    if not in_path.exists():
        raise SystemExit(f"Input not found: {in_path}")

    # Load input
    if in_path.suffix.lower() in {".jsonl", ".json"}:
        df = pd.read_json(in_path, lines=True)
    elif in_path.suffix.lower() == ".csv":
        df = pd.read_csv(in_path)
    elif in_path.suffix.lower() == ".txt":
        with open(in_path, "r", encoding="utf-8") as f:
            df = pd.DataFrame({text_col: [line.rstrip("\n") for line in f]})
    else:
        raise SystemExit("Unsupported input type. Use .jsonl, .json, .csv, or .txt")

    if text_col not in df.columns:
        raise SystemExit(f"Column {text_col} not found in input. Available: {list(df.columns)}")

    # Normalize columns
    df = df.copy()
    df["text_norm"] = df[text_col].apply(lambda s: normalize_title(s))

    # Base dedupe: keep the shortest raw title per normalized key
    df["__len__"] = df[text_col].astype(str).str.len()
    df = df.sort_values("__len__", ascending=True)
    deduped = df.drop_duplicates(subset=["text_norm"], keep="first").drop(columns="__len__").reset_index(drop=True)

    if prefix_dedupe:
        # Token-prefix dedupe across remaining entries
        kept_rows = []
        kept_tokens = []  # list of tokens for kept rows
        for idx, row in deduped.iterrows():
            tokens = row["text_norm"].split()
            is_dup = False
            remove_indices = []
            # iterate over kept tokens and find prefix-duplicates
            for j, ktoks in enumerate(kept_tokens):
                if prefix_overlap_duplicate(tokens, ktoks, min_ratio=prefix_min_ratio, min_tokens=prefix_min_tokens):
                    # If current is shorter than the kept one, we should remove the kept (longer) one
                    if len(tokens) < len(ktoks):
                        remove_indices.append(j)
                    else:
                        # current is longer or equal -> it's the duplicate, skip adding
                        is_dup = True
                        break

            if remove_indices:
                # remove kept entries (in reverse order to keep indices valid)
                for j in reversed(remove_indices):
                    del kept_tokens[j]
                    del kept_rows[j]

            if not is_dup:
                kept_rows.append(idx)
                kept_tokens.append(tokens)

        deduped = deduped.loc[kept_rows].reset_index(drop=True)

    

    # Save once
    out_path = Path(out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    deduped.to_csv(out_path, index=False, encoding="utf-8")

    print(f"Saved CSV -> {out_path}")
    print(f"Rows: {len(deduped)}")
    print("Options:",
            f"prefix_dedupe={prefix_dedupe},",
            f"prefix_min_ratio={prefix_min_ratio},",
            f"prefix_min_tokens={prefix_min_tokens}")