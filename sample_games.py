import argparse
import random
import zstandard
from pgn_streamer import stream_raw_games, get_ply_count_fast
import sys

def sample_games(input_file, output_file, sample_size, pool_size, max_turns=None):
    print(f"Sampling {sample_size} games from the first {pool_size} games in {input_file}...")
    if max_turns:
        print(f"Filtering games with > {max_turns} turns (plies/2).")

    reservoir = []
    count = 0
    
    valid_count = 0
    
    for game_text in stream_raw_games(input_file):
        if count >= pool_size:
            break
        
        count += 1
        
        # Filter checks
        # 1. Termination must be "Normal"
        if '[Termination "Normal"]' not in game_text:
            if count % 10000 == 0:
                 print(f"Processed {count}/{pool_size} games (Valid: {valid_count})...", flush=True)
            continue
            
        # 2. Result must not be unfinished "*"
        if '[Result "*"]' in game_text:
            if count % 10000 == 0:
                 print(f"Processed {count}/{pool_size} games (Valid: {valid_count})...", flush=True)
            continue

        # 3. Max turns check
        if max_turns is not None:
             # Improved counting: extract moves and use get_ply_count_fast
             lines = game_text.splitlines()
             move_lines = [l for l in lines if not l.startswith("[") and l.strip()]
             move_text = " ".join(move_lines)
             
             ply_count = get_ply_count_fast(move_text)
             turns = (ply_count + 1) // 2 
             
             if turns > max_turns:
                 if count % 10000 == 0:
                     print(f"Processed {count}/{pool_size} games (Valid: {valid_count})...", flush=True)
                 continue

        # Reservoir sampling on VALID games
        if valid_count < sample_size:
            reservoir.append(game_text)
        else:
            j = random.randint(0, valid_count)
            if j < sample_size:
                reservoir[j] = game_text
        
        valid_count += 1
        
        if count % 10000 == 0:
            print(f"Processed {count}/{pool_size} games (Valid: {valid_count})...", flush=True)
            
    print(f"Finished processing. Collected {len(reservoir)} games. Shuffling and writing...")
    
    random.shuffle(reservoir)
    
    cctx = zstandard.ZstdCompressor()
    with open(output_file, 'wb') as fh:
        with cctx.stream_writer(fh) as writer:
            for game in reservoir:
                writer.write(game.encode('utf-8'))
                
    print(f"Saved to {output_file}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Sample games from PGN.")
    parser.add_argument("input_file", help="Input .pgn.zst file")
    parser.add_argument("output_file", help="Output .pgn.zst file")
    parser.add_argument("sample_size", type=int, help="Number of games to sample")
    parser.add_argument("pool_size", type=int, help="Size of the pool to sample from (first N games)")
    parser.add_argument("--max_turns", type=int, help="Max turns (full moves) per game", default=None)
    
    args = parser.parse_args()
    
    if args.sample_size > args.pool_size:
        print("Error: sample_size cannot be larger than pool_size")
        sys.exit(1)
        
    sample_games(args.input_file, args.output_file, args.sample_size, args.pool_size, args.max_turns)
