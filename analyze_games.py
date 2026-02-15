import argparse
import pandas as pd
import matplotlib.pyplot as plt
import os
from pgn_streamer import stream_chess_games_fast
import collections

def analyze_games(file_path, limit=None):
    """
    Analyzes chess games and generates statistics and plots.
    ECO: Encyclopedia of Chess Openings (standard classification system).
    """
    print(f"Analyzing games from {file_path}...")
    
    data = {
        "avg_elo": [],
        "result": [],
        "length": [],
        "eco": [],
        "opening": [],
        "termination": [],
        "time_control": []
    }
    
    count = 0
    
    # Ensure plots directory exists
    os.makedirs("plots", exist_ok=True)
    
    for game in stream_chess_games_fast(file_path):
        if limit and count >= limit:
            break
            
        headers = game.headers
        
        # Average ELO
        try:
            white_elo = int(headers.get("WhiteElo", 0))
            black_elo = int(headers.get("BlackElo", 0))
            if white_elo > 0 and black_elo > 0:
                data["avg_elo"].append((white_elo + black_elo) / 2)
            else:
                data["avg_elo"].append(None)
        except ValueError:
            data["avg_elo"].append(None)
            
        # Result
        data["result"].append(headers.get("Result", "*"))
        
        # Length (number of moves)
        # game.end().board().fullmove_number is one way, but let's count moves for accuracy if needed
        # Or faster: just take ply count from headers if available? Lichess games usually don't have PlyCount header.
        # Traversing game to get length
        data["length"].append(game.end().ply() // 2 + 1)
        
        # ECO (Encyclopedia of Chess Openings) and Opening Name
        data["eco"].append(headers.get("ECO", "Unknown"))
        data["opening"].append(headers.get("Opening", "Unknown").split(":")[0]) # Simplified name
        
        # Termination
        data["termination"].append(headers.get("Termination", "Unknown"))

        # Time Control
        data["time_control"].append(headers.get("TimeControl", "-"))
        
        count += 1
        if count % 1000 == 0:
            print(f"Processed {count} games...")

    df = pd.DataFrame(data)
    
    # 1. Average ELO Histogram
    # Get basename for plot files
    basename = os.path.basename(file_path).split('.')[0]

    # 1. Average ELO Histogram
    plt.figure(figsize=(10, 6))
    elo_data = df["avg_elo"].dropna()
    if not elo_data.empty:
        plt.hist(elo_data, bins=range(0, 3200, 100), edgecolor='black')
        plt.title("Distribution of Games by Average ELO")
        plt.xlabel("Average ELO")
        plt.ylabel("Number of Games")
        plt.savefig(f"plots/{basename}_elo_distribution.png")
    plt.close()
    
    
    # 2. Result Distribution
    # Clean up results
    df["result"] = df["result"].replace("*", "Unfinished")
    result_counts = df["result"].value_counts()
    
    plt.figure(figsize=(8, 6))
    ax = result_counts.plot(kind='bar', color=['white', 'black', 'gray', 'orange'], edgecolor='black')
    plt.title("Game Results Distribution")
    plt.xlabel("Result")
    plt.ylabel("Number of Games")
    ax.bar_label(ax.containers[0], fmt='%d')
    plt.xticks(rotation=0)
    plt.tight_layout()
    plt.savefig(f"plots/{basename}_result_distribution.png")
    plt.close()
    
    # 3. Game Length Distribution
    plt.figure(figsize=(10, 6))
    plt.hist(df["length"], bins=50, edgecolor='black')
    plt.title("Distribution of Game Lengths (Moves)")
    plt.xlabel("Number of Moves")
    plt.ylabel("Number of Games")
    plt.savefig(f"plots/{basename}_length_distribution.png")
    plt.close()

    # 4. Top 10 Openings (ECO)
    # Group by ECO to get counts, but also find the most common opening name for each ECO
    top_eco = df["eco"].value_counts().head(10)
    
    # Create labels with ECO + Name
    labels = []
    for eco in top_eco.index:
        # Get most common opening name for this ECO
        name = df[df["eco"] == eco]["opening"].mode()[0]
        labels.append(f"{eco}\n{name}")
        
    plt.figure(figsize=(14, 8))
    bars = plt.bar(range(len(top_eco)), top_eco.values, align='center', color='skyblue', edgecolor='black')
    plt.xticks(range(len(top_eco)), labels, rotation=45, ha='right')
    plt.title("Top 10 Openings (ECO Codes)")
    plt.xlabel("ECO Code & Opening Name")
    plt.ylabel("Number of Games")
    plt.bar_label(bars, fmt='%d')
    plt.tight_layout()
    plt.savefig(f"plots/{basename}_top_openings.png")
    plt.close()

    # 5. Termination Types
    term_counts = df["termination"].value_counts()
    plt.figure(figsize=(10, 6))
    ax = term_counts.plot(kind='barh', color='lightcoral', edgecolor='black')
    plt.title("Termination Types")
    plt.xlabel("Number of Games")
    ax.bar_label(ax.containers[0], fmt='%d')
    plt.tight_layout()
    plt.savefig(f"plots/{basename}_termination_distribution.png")
    plt.close()

    # 6. Time Control Analysis
    # Parse TimeControl (e.g. "180+0")
    def classify_time_control(tc):
        if not isinstance(tc, str) or tc == "-" or "+" not in tc:
            return "Unknown"
        try:
            base, inc = map(int, tc.split("+"))
            est_duration = base + 40 * inc
            
            if est_duration < 29:
                return "UltraBullet"
            elif est_duration < 179:
                return "Bullet"
            elif est_duration < 479:
                return "Blitz"
            elif est_duration < 1499:
                return "Rapid"
            else:
                return "Classical"
        except ValueError:
            return "Unknown"

    df["time_category"] = df["time_control"].apply(classify_time_control)
    
    # 6a. Categories Distribution
    cat_counts = df["time_category"].value_counts()
    order = ["UltraBullet", "Bullet", "Blitz", "Rapid", "Classical", "Unknown"]
    # Reindex to force specific order, dropping empty ones if preferred, or keeping them
    cat_counts = cat_counts.reindex([c for c in order if c in cat_counts.index])
    
    plt.figure(figsize=(8, 6))
    ax = cat_counts.plot(kind='bar', color='mediumpurple', edgecolor='black')
    plt.title("Time Control Categories")
    plt.xlabel("Category")
    plt.ylabel("Number of Games")
    ax.bar_label(ax.containers[0], fmt='%d')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig(f"plots/{basename}_time_control_categories.png")
    plt.close()

    # 6b. Top Specific Time Controls
    # Get total count
    total_games = df.shape[0]
    
    # Get top 20 most frequent (arbitrary cutoff, but user asked for "OTHER")
    # Actually user likely wants the *distribution* of time controls, perhaps top N + Other.
    top_n = 15
    tc_counts = df["time_control"].value_counts()
    
    top_tc = tc_counts.head(top_n)
    other_count = tc_counts.iloc[top_n:].sum()
    
    # Create plotting data
    plot_data = top_tc.to_dict()
    if other_count > 0:
        plot_data["Other"] = other_count
        
    # Helper to sort by duration
    def get_duration(tc_str):
        if tc_str == "Other":
            return float('inf') # Put Other at the end
        if not isinstance(tc_str, str) or "+" not in tc_str:
            return -1 # Unknown/Invalid at start
        try:
            base, inc = map(int, tc_str.split("+"))
            return base + 40 * inc
        except ValueError:
            return -1

    # Sort keys by duration
    sorted_keys = sorted(plot_data.keys(), key=get_duration)
    sorted_values = [plot_data[k] for k in sorted_keys]
    
    plt.figure(figsize=(12, 6)) # Wider figure
    bars = plt.bar(sorted_keys, sorted_values, color='teal', edgecolor='black')
    plt.title(f"Top {top_n} Time Controls (Ordered by Duration)")
    plt.xlabel("Time Control (Base+Inc)")
    plt.ylabel("Number of Games")
    plt.bar_label(bars, fmt='%d')
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(f"plots/{basename}_top_time_controls.png")
    plt.close()
    
    print(f"Analysis complete. Plots saved in 'plots/' directory. Processed {count} games.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Analyze chess games from PGN.")
    parser.add_argument("file_path", help="Path to .pgn.zst file")
    parser.add_argument("--limit", type=int, help="Limit number of games to analyze", default=None)
    
    args = parser.parse_args()
    
    analyze_games(args.file_path, args.limit)
