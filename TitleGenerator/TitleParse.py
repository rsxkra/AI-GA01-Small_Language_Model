from pathlib import Path
import csv
import json
from collections import defaultdict, Counter

START = "#"

def read_and_parse_csv(path: str | Path, text_col: str = "text_norm") -> list[list[str]]:
    '''Read a CSV file and parse the specified text column into token sequences.'''
    seqs: list[list[str]] = []
    with Path(path).open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if text_col not in (reader.fieldnames or []):
            raise SystemExit(f"Column '{text_col}' not found. Available: {reader.fieldnames}")
        for row in reader:
            text = (row.get(text_col) or "").strip()
            if not text:
                continue
            toks = text.split()  # text_norm is already cleaned; whitespace split is enough
            if not toks:
                continue
            seqs.append(toks)
    return seqs


def build_states_from_list(seqs: list[list[str]]) -> dict:
    '''Build the Markov states dict from a list of token sequences.'''
    states = defaultdict(Counter)
    for tokens in seqs:
        if not tokens:
            continue
        # Count start -> first token
        states[START][tokens[0]] += 1
        # Count token -> next_token
        for i in range(len(tokens) - 1):
            a, b = tokens[i], tokens[i + 1]
            states[a][b] += 1
        # Ensure last token exists as a key even if it has no successors
        _ = states[tokens[-1]]
    # Convert Counters to plain dicts
    return {state: dict(nexts) for state, nexts in states.items()}


def parse_and_states(in_path: Path, out_path: Path,  text_col: str = "text_norm"):
    '''Parse input CSV and build Markov states, then write to output JSON.'''
    if not in_path.exists():
        raise SystemExit(f"Input not found: {in_path}")
    seqs = read_and_parse_csv(in_path, text_col=text_col)

    states = build_states_from_list(seqs)

    out_path.write_text(json.dumps(states, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote states to {out_path} (states={len(states)})")