import zstandard
import chess.pgn
import io
from typing import Generator, Optional

import re

class FastGame:
    def __init__(self, headers, ply_count):
        self.headers = headers
        self._ply_count = ply_count
    
    def end(self):
        return self
    
    def ply(self):
        return self._ply_count

def get_ply_count_fast(text):
    # Remove standard comments { ... }
    text = re.sub(r'\{[^}]*\}', '', text) 
    # Remove move numbers
    text = re.sub(r'\d+\.+', '', text)
    # Remove result
    text = re.sub(r'(1-0|0-1|1/2-1/2|\*)$', '', text.strip())
    # Split by whitespace
    tokens = text.split()
    # Filter out junk
    moves = [t for t in tokens if not t.startswith('$')]
    return len(moves)

def stream_chess_games_fast(file_path: str) -> Generator[FastGame, None, None]:
    """
    Streams chess games efficiently by parsing headers and estimating metrics without full validation.
    """
    dctx = zstandard.ZstdDecompressor()
    
    with open(file_path, 'rb') as fh:
        with dctx.stream_reader(fh) as reader:
            text_stream = io.TextIOWrapper(reader, encoding='utf-8')
            
            headers = {}
            move_lines = []
            in_headers = True
            
            while True:
                line = text_stream.readline()
                if not line:
                    break
                    
                line = line.strip()
                if not line:
                    continue
                    
                if line.startswith("["):
                    if not in_headers:
                        # Yield previous game
                        ply = get_ply_count_fast(" ".join(move_lines))
                        yield FastGame(headers, ply)
                        
                        headers = {}
                        move_lines = []
                        in_headers = True
                    
                    # Parse header
                    parts = line[1:-1].split('"', 1)
                    if len(parts) == 2:
                        key = parts[0].strip()
                        val = parts[1].strip('"')
                        headers[key] = val
                else:
                    in_headers = False
                    move_lines.append(line)
            
            # Yield last game
            if headers or move_lines:
                ply = get_ply_count_fast(" ".join(move_lines))
                yield FastGame(headers, ply)

def stream_raw_games(file_path: str) -> Generator[str, None, None]:
    """
    Streams raw chess game text from a compressed PGN file.
    """
    dctx = zstandard.ZstdDecompressor()
    
    with open(file_path, 'rb') as fh:
        with dctx.stream_reader(fh) as reader:
            text_stream = io.TextIOWrapper(reader, encoding='utf-8')
            
            game_lines = []
            # We assume the file starts with a game
            
            while True:
                line = text_stream.readline()
                if not line:
                    break
                
                # Check for start of new game
                # Lichess PGNs always start with [Event "
                if line.startswith("[Event ") and game_lines:
                     yield "".join(game_lines)
                     game_lines = []
                
                game_lines.append(line)
            
            if game_lines:
                yield "".join(game_lines)


if __name__ == "__main__":
    # Example usage (can be replaced with a proper test script)
    import sys
    
    if len(sys.argv) > 1:
        pgn_file = sys.argv[1]
        print(f"Reading games from {pgn_file}...")
        try:
            for i, game in enumerate(stream_chess_games_fast(pgn_file)):
                print(f"Game {i+1}: {game.headers.get('White')} vs {game.headers.get('Black')} ({game.headers.get('Result')})")
                if i >= 4: # Read first 5 games
                    break
        except FileNotFoundError:
            print(f"Error: File '{pgn_file}' not found.")
        except Exception as e:
            print(f"An error occurred: {e}")
    else:
        print("Usage: python pgn_streamer.py <path_to_pgn_zst_file>")
