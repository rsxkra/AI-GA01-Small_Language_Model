from TitleGenerator.WordState import WordState # Use as needed.
from typing import Dict
from pathlib import Path
import argparse
import TitleGenerator.TitleFetch as TF
import TitleGenerator.TitlePreprocessing as TP
import TitleGenerator.TitleParse as TPa
import random as rand


# Some sentences to test your code on...
test_sentences = ["hello there friend",
                "hello there good friend",
                "hello there my good friend",
                "hello my friend",
                "hello my good friend",
                "good day friend",
                "good morning friend",
                "good morning to you my friend",
                "good morning to you my good friend"]

# A simple "pre-trained model"/graph derived from above sentences with words and corresponding frequencies.
states = {"#": {"hello": 5, "good": 4},
        "hello": {"there": 3, "my": 2},
        "good": {"friend": 4, "day": 1, "morning": 3},
        "there": {"friend": 1, "good": 1, "my": 1},
        "my": {"good": 2, "friend": 2},
        "friend": {},
        "day": {"friend": 1},
        "morning": {"friend": 1, "to": 2},
        "to": {"you": 2},
        "you": {"my": 1}}

START = "#"

def build_graph(states_dict: Dict[str, Dict[str, int]]) -> Dict[str, WordState]:
        """
        Convert the plain states dict (token -> {next_token: count})
        into a graph of WordState objects.
        """
        graph: Dict[str, WordState] = {}

        # Ensure every state has a WordState, including ones that only appear as next tokens
        for curr, nexts in states_dict.items():
                if curr not in graph:
                        graph[curr] = WordState()
                for nxt in nexts.keys():
                        if nxt not in graph:
                                graph[nxt] = WordState()

        # Populate successor frequencies
        for curr, nexts in states_dict.items():
                ws = graph[curr]
                for nxt, count in nexts.items():
                        for _ in range(count):
                                ws.add_next_word(nxt)

        return graph

def generate_one(graph: Dict[str, WordState], max_tokens: int = 20) -> str:
        """
        Generate a single sequence by walking the bigram graph:
        START ("#") -> next -> next -> ... until dead end or max_tokens.
        """
        curr = START
        out: list[str] = []

        for _ in range(max_tokens):
                ws = graph.get(curr)
                if ws is None or not ws.has_next():
                        break
                nxt = ws.get_next()
                if not nxt:
                        break
                out.append(nxt)
                curr = nxt

        return " ".join(out)

def read_json_states(path: str) -> Dict[str, Dict[str, int]]:
        """
        Read a states.json file and return the contained states dict.
        """
        import json
        with open(path, 'r') as f:
                jstates = json.load(f)
        return jstates


def Main():
        ap = argparse.ArgumentParser(description="Interactive UI for a Markov title generator.")
        ap.add_argument("-gen" ,"--generate", action="store_true", help="Run the interactive generation loop.")
        ap.add_argument("-num", "--num-sentences", type=int, default=1, help="How many sentences to generate per Enter press.")
        ap.add_argument("-max","--max-tokens", type=int, default=18, help="Max tokens per generated sentence.")
        
        ap.add_argument("--title-fetch", action="store_true", help="Run the title fetching script")
        ap.add_argument("--title-length", type=int, default=6, help="Min tokens per fetched title")
        ap.add_argument("--max-titles", type=int, default=100, help="Max titles to fetch")
        ap.add_argument("--title-path", default="titles_light_novel.txt", help="Path to raw titles text file.")
        
        ap.add_argument("--title-prepro", action="store_true", help="Run the title preprocessing script")
        ap.add_argument("--pre-path", default="titles_preprocessed.csv", help="Path to preprocessed titles CSV.")
        
        ap.add_argument("--title-parse", action="store_true", help="Run the title generation script")
        ap.add_argument("--model-path", default="states.json", help="Path to states.json for the model.")
        ap.add_argument("--text-col", default="text_norm", help="CSV column to read when training.")
        
        ap.add_argument("--data-dir", default="data", help="Default directory to read and write to.")
        ap.add_argument("--seed", type=int, default=None, help="Random seed (None = random).")
        args = ap.parse_args()
        
        # Set random seed if provided
        if args.seed is not None:
                rand.seed(args.seed)
        
        if args.title_fetch:
                TF.title_fetch(
                out_txt=f"{args.data_dir}/{args.title_path}",
                min_tokens=args.title_length, 
                max_titles=args.max_titles, 
                per_page=50,
                )
                
        if args.title_prepro:
                TP.preprocess(
                text_col="title_en", 
                prefix_dedupe=True, 
                prefix_min_ratio=0.50, 
                prefix_min_tokens=4,
                in_path=Path(f"{args.data_dir}/{args.title_path}"),
                out_csv=Path(f"{args.data_dir}/{args.pre_path}"),
                )
                
        if args.title_parse:
                TPa.parse_and_states(
                in_path=Path(f"{args.data_dir}/{args.pre_path}"), 
                text_col=args.text_col,
                out_path=Path(f"{args.data_dir}/{args.model_path}")
                )
        
        if args.generate:
                states = read_json_states(f"{args.data_dir}/states.json")
                
                graph = build_graph(states)
                # Generate a few samples
                for i in range(args.num_sentences):
                        print(f"{i+1:02d}:", generate_one(graph, max_tokens=args.max_tokens))



if __name__ == "__main__":
        Main()



