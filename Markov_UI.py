import argparse
from pathlib import Path
import random as rand
from typing import Dict, List, Tuple
import json
import TitleGenerator.TitleFetch as TF
import TitleGenerator.TitlePreprocessing as TP
import TitleGenerator.TitleParse as TPa
from TitleGenerator.WordState import WordState
from Markov_Main import build_graph, generate_one

START = "#"

def count_titles_in_file(path: Path) -> int:
    if not path.exists():
        return 0
    with open(path, "r", encoding="utf-8") as f:
        return sum(1 for _ in f)

def load_states(path: Path) -> Dict[str, Dict[str, int]]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))

# ----------------------------
# CLI + Interactive UI (REPL)
# ----------------------------

BANNER = "--- Welcome to the Super Awesome Text Generator 9000(tm) ---"

def run_ui(args: argparse.Namespace) -> None:
    # Set random seed if provided
    if args.seed is not None:
                rand.seed(args.seed)
    
    title_path = Path(f"{args.data_dir}/{args.title_path}")
    pre_path = Path(f"{args.data_dir}/{args.pre_path}")
    model_path = Path(f"{args.data_dir}/{args.model_path}")
    save_path = Path(f"{args.data_dir}/{args.save_path}")
    
    if model_path.exists():
        states = load_states(model_path)
        print(f"Loaded model from {model_path} with {len(states)} states.")
        
    elif pre_path.exists():
        print(f"No model found. Training from preprocessed data at {pre_path} ...")
        TPa.parse_and_states(
            in_path=pre_path, 
            text_col=args.text_col, 
            out_path=model_path)
        print(f"Saved model to {model_path}.")
        states = load_states(model_path)
        print(f"Loaded model from {model_path} with {len(states)} states.")
        
    elif title_path.exists():
        print(f"No preprocessed data found at {pre_path}. Cannot train model.")
        print(f"Creating preprocessed data from raw titles at {title_path} ...")
        TP.preprocess(
            text_col="title_en",
            prefix_dedupe=True,
            prefix_min_ratio=0.50,
            prefix_min_tokens=4,
            in_path=title_path,
            out_csv=pre_path,
        )
        print(f"Saved preprocessed data to {pre_path}.")
        print(f"Training model from preprocessed data at {pre_path} ...")
        TPa.parse_and_states(
            in_path=pre_path, 
            text_col=args.text_col, 
            out_path=model_path)
        print(f"Saved model to {model_path}.")
        states = load_states(model_path)
        print(f"Loaded model from {model_path} with {len(states)} states.")
        
    else:
        print("The light novel titles have not been fetched. Please run the fetch script, then retrain or provide your own data and retrain (option: 't').")
        states = {}
    
    generated_buffer: List[str] = []
    autosave = args.auto_save
    
    print(BANNER)
    print("Press Enter to generate. Type 's' for settings, 't' to retrain, 'w' to save, 'q' to quit.")
    
    # --------------------------------------------------------------------------------------------------------------------
    # ------------------------------------------------- Main CLI UI Loop -------------------------------------------------
    # --------------------------------------------------------------------------------------------------------------------
    
    while True:
        states = load_states(Path(f"{args.data_dir}/{args.model_path}"))
        graph = build_graph(states)
        
        
        cmd = input("> ").strip().lower()
        
        # Press Enter to generate
        if cmd == "":
            if not graph or START not in graph:
                print("Model not loaded. Use 't' to retrain or provide a model_path.")
                continue
            # Clear the buffer so we only save the latest batch on manual save
            if not autosave:
                generated_buffer.clear()
            
            for _ in range(args.num_sentences):
                title = generate_one(
                    graph,
                    max_tokens=args.max_tokens,
                )
                
                print(title)
                generated_buffer.append(title)
            if autosave:
                save_path.parent.mkdir(parents=True, exist_ok=True)
                with save_path.open("a", encoding="utf-8") as f:
                    for line in generated_buffer[-args.num_sentences:]:
                        f.write(line + "\n")
                        
        elif cmd == "q":
            print("Exiting. Bye!")
            break
        
        # Save titles created so far
        elif cmd == "w":
            if not generated_buffer:
                print("Nothing to save yet.")
                continue
            save_path.parent.mkdir(parents=True, exist_ok=True)
            with save_path.open("a", encoding="utf-8") as f:
                for line in generated_buffer:
                    f.write(line + "\n")
            print(f"Saved {len(generated_buffer)} lines to {save_path}")
            generated_buffer.clear()
        
        # Retrain the model
        elif cmd == "t":
            # Retrain on folder
            raw_folder = input("Enter folder name with the .txt training files: (Ex. data ").strip()
            raw_file = input("Enter the name to a single .txt training file: (Ex. titles.txt) ").strip()
            if not raw_folder and not raw_file:
                print("No path entered.")
                continue
            args.data_dir = Path(raw_folder)
            if not args.data_dir.exists():
                print(f"Folder not found: {args.data_dir}")
                continue
            if not any(args.data_dir.glob("*.txt")):
                print(f"No .txt files found in folder: {args.data_dir}")
                continue
            
            raw_path = Path(f"{args.data_dir}/{raw_file}")
            pre_path = Path(f"{args.data_dir}/preprocessed_titles.csv")
            model_path = Path(f"{args.data_dir}/states.json")
            
            print(f"Creating preprocessed data from raw titles at {raw_path} ...")
            
            TP.preprocess(
            text_col="title_en",
            prefix_dedupe=True,
            prefix_min_ratio=0.50,
            prefix_min_tokens=4,
            in_path=raw_path,
            out_csv=pre_path,
            )
            
            print(f"Saved preprocessed data to {pre_path}.")
            print(f"Training model from preprocessed data at {pre_path} ...")
            
            TPa.parse_and_states(
                in_path=pre_path, 
                text_col=args.text_col, 
                out_path=model_path)
            
            #states = load_states(model_path)
            #graph = build_graph(states)
            print(f"Model retrained from {args.data_dir} and saved to {model_path}. States: {len(states)}")
            
        # Change settings
        
        elif cmd == "s":
            ln_titles = count_titles_in_file(Path("data/titles_light_novel.txt"))
            print("--- Settings ---")
            print(f"1) Data folder: {args.data_dir or '(none)'}")
            print(f"2) Number of sentences to generate: {args.num_sentences}")
            print(f"3) Autosave: {'ON' if autosave else 'OFF'} (save path: {save_path})")
            print(f"4) Max tokens per sentence: {args.max_tokens}")
            print(f"5) Fetch light novel titles from AniList: Current amount saved = {ln_titles}")
            choice = input("Choose setting to change (or press Enter to cancel): ").strip()
            
            if choice == "1":
                raw = input("Enter new data folder path(Ex. movie_titles): ").strip()
                if raw:
                    args.data_dir = Path(raw)
                    print(f"Data folder set to: {args.data_dir}")
                    
                    
            elif choice == "2":
                n = input("Enter number of sentences to generate each time: ").strip()
                if n.isdigit() and int(n) > 0:
                    args.num_sentences = int(n)
                    print("Updated.")
                    
                    
            elif choice == "3":
                autosave = not autosave
                print(f"Autosave is now {'ON' if autosave else 'OFF'}.")
                
                
            elif choice == "4":
                n = input("Enter max tokens per sentence: ").strip()
                if n.isdigit() and int(n) > 0:
                    args.max_tokens = int(n)
                    print("Updated.")
                    
            elif choice == "5":
                print("Will fetch light novel titles from AniList and save to current data folder.")
                n = input("Enter max titles to fetch from AniList: ").strip()
                if n.isdigit() and int(n) > 0:
                    args.max_titles = int(n)
                    
                m = input("Enter min tokens per fetched title: ").strip()
                if m.isdigit() and int(m) > 0:
                    args.title_length = int(m)
                
                TF.title_fetch(
                min_tokens=args.title_length, 
                max_titles=args.max_titles, 
                per_page=50, 
                out_txt=f"{args.data_dir}/{args.title_path}", 
                )
                    
            else:
                print("Commands: Enter=generate | s=settings | t=retrain | w=save | q=quit")

def Main():
    ap = argparse.ArgumentParser(description="Interactive UI for a Markov title generator.")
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
    
    ap.add_argument("--num-sentences", type=int, default=1, help="How many sentences to generate per Enter press.")
    ap.add_argument("--max-tokens", type=int, default=18, help="Max tokens per generated sentence.")
    ap.add_argument("--use-eos", action="store_true", help="If set, stop on </s> (train with EOS to enable).")
    ap.add_argument("--auto-save", action="store_true", help="If set, append generated lines automatically.")
    ap.add_argument("--save-path", default="generated.txt", help="Where to save generated lines.")
    ap.add_argument("--seed", type=int, default=None, help="Random seed (None = random).")
    args = ap.parse_args()
    
    try:
        run_ui(args)
    except KeyboardInterrupt:
        print("\nInterrupted. Bye!")  
    
if __name__ == "__main__":
    Main()