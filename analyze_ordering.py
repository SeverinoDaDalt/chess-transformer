import pandas as pd
import matplotlib.pyplot as plt
import os
from pgn_streamer import stream_chess_games_fast
from datetime import datetime
import argparse

def analyze_ordering(file_path, limit=None):
    print(f"Analyzing game ordering from {file_path}...")
    
    data = {"index": [], "timestamp": []}
    count = 0
    
    os.makedirs("plots", exist_ok=True)
    
    for game in stream_chess_games_fast(file_path):
        if limit and count >= limit:
            break
            
        date_str = game.headers.get("Date", "????.??.??")
        time_str = game.headers.get("UTCTime", "??:??:??")
        
        # Parse date and time
        # Expecting YYYY.MM.DD and HH:MM:SS
        try:
            if "?" in date_str or "?" in time_str:
                 pass
            else:
                dt_str = f"{date_str} {time_str}"
                # Handle potentially missing seconds? converting 2026.01.01 12:00:00
                dt = datetime.strptime(dt_str, "%Y.%m.%d %H:%M:%S")
                data["index"].append(count)
                data["timestamp"].append(dt)
        except ValueError:
            pass
            
        count += 1
        if count % 50000 == 0:
            print(f"Processed {count} games...")

    df = pd.DataFrame(data)
    
    if df.empty:
        print("No valid timestamps found.")
        return

    # Get basename for plot file
    basename = os.path.basename(file_path).split('.')[0]
    plot_file = f"plots/{basename}_game_ordering.png"

    plt.figure(figsize=(12, 6))
    plt.plot(df["index"], df["timestamp"], '.', markersize=1, alpha=0.5, label='Game Timestamp')
    plt.title("Game Timestamp vs Index")
    plt.xlabel("Game Index")
    plt.ylabel("Date/Time")
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
    plt.savefig(plot_file)
    plt.close()
    
    print(f"Analysis complete. Plot saved to {plot_file}. Processed {count} games.")
    
    # Check for monotonic increase
    if not df["timestamp"].is_monotonic_increasing:
        print("Warning: Games are NOT strictly chronologically ordered.")
        # Find biggest backward jump
        diffs = df["timestamp"].diff()
        min_diff = diffs.min()
        if min_diff < pd.Timedelta(0):
            print(f"Max backward jump: {min_diff}")
    else:
        print("Games appear to be chronologically ordered.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze chess game ordering.")
    parser.add_argument("file_path", help="Path to .pgn.zst file")
    parser.add_argument("--limit", type=int, help="Limit number of games", default=None)
    args = parser.parse_args()
    
    analyze_ordering(args.file_path, args.limit)
