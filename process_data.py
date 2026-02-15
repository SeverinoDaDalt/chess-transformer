import argparse
import zstandard
import chess.pgn
import io
import sys


def get_elo_bucket(elo):
    try:
        val = int(elo)
        if val >= 2500:
            return "2500+"
        lower = (val // 500) * 500
        upper = lower + 500
        return f"{lower}-{upper}"
    except (ValueError, TypeError):
        return "Unknown"

def format_square(sq):
    return chess.square_name(sq).upper()

def get_piece_name(piece_type):
    return chess.piece_name(piece_type).upper()

def get_color_name(color):
    return "WHITE" if color == chess.WHITE else "BLACK"

def process_data(input_file, output_file, limit=None):
    print(f"Processing {input_file} -> {output_file}...")
    
    dctx = zstandard.ZstdDecompressor()
    
    processed_count = 0
    
    with open(input_file, 'rb') as fh_in, open(output_file, 'w', encoding='utf-8') as fh_out:
        with dctx.stream_reader(fh_in) as reader:
            text_stream = io.TextIOWrapper(reader, encoding='utf-8')
            
            while True:
                if limit and processed_count >= limit:
                    break
                    
                try:
                    game = chess.pgn.read_game(text_stream)
                except Exception as e:
                    print(f"Error reading game: {e}")
                    continue
                    
                if game is None:
                    print("Game is None")
                    break
                
                # Metadata
                headers = game.headers
                
                # Let's average valid Elos
                white_elo = headers.get("WhiteElo")
                black_elo = headers.get("BlackElo")
                avg_elo = 0
                valid_elos = 0
                if white_elo and white_elo.isdigit():
                    avg_elo += int(white_elo)
                    valid_elos += 1
                if black_elo and black_elo.isdigit():
                    avg_elo += int(black_elo)
                    valid_elos += 1
                
                final_elo = avg_elo // valid_elos if valid_elos > 0 else "Unknown"
                elo_bucket = get_elo_bucket(final_elo)
                
                result = headers.get("Result", "*")
                
                # Start building game string
                game_lines = []
                game_lines.append(f"[ELO][{elo_bucket}]")
                game_lines.append(f"[RESULT][{result}]")
                
                board = game.board()
                
                current_turn_moves = []
                
                for move in game.mainline_moves():
                    color_name = get_color_name(board.turn)
                    
                    # Identify piece moving (from the board state BEFORE the move)
                    piece = board.piece_at(move.from_square)
                    if not piece:
                        # Should not happen in valid games
                        print("Piece is None")
                        continue
                    
                    piece_name = get_piece_name(piece.piece_type)
                    from_sq = format_square(move.from_square)
                    to_sq = format_square(move.to_square)
                    
                    move_str = f"[{color_name}][{piece_name}]{from_sq}[MOVES]{to_sq}"
                    
                    # Handle Castling
                    # chess.pgn uses King moves for castling (e.g. e1g1)
                    if board.is_castling(move):
                        # We need to manually add the Rook move
                        # Determine rook from/to based on King's move
                        if board.turn == chess.WHITE:
                            if move.to_square == chess.G1: # Short
                                rook_from, rook_to = chess.H1, chess.F1
                            else: # Long (c1)
                                rook_from, rook_to = chess.A1, chess.D1
                        else:
                            if move.to_square == chess.G8: # Short
                                rook_from, rook_to = chess.H8, chess.F8
                            else: # Long (c8)
                                rook_from, rook_to = chess.A8, chess.D8
                        
                        rook_from_sq = format_square(rook_from)
                        rook_to_sq = format_square(rook_to)
                        move_str += f"[ROOK]{rook_from_sq}[MOVES]{rook_to_sq}"
                    
                    # Handle Promotion
                    if move.promotion:
                        # Append promoted piece
                        promoted_piece = get_piece_name(move.promotion)
                        move_str += f"[{promoted_piece}]"
                        
                    current_turn_moves.append(move_str)
                    
                    # Output formatting: WhiteMove[BLACK]BlackMove\n
                    # Actually README says:
                    # [WHITE]...[MOVES]...[BLACK]...[MOVES]...\n
                    
                    if board.turn == chess.BLACK:
                        # End of full turn (White then Black)
                        # Join and add to lines
                        game_lines.append("".join(current_turn_moves))
                        current_turn_moves = []
                    
                    board.push(move)
                
                # If game ended on White's move, append what we have
                if current_turn_moves:
                    game_lines.append("".join(current_turn_moves))
                
                # Write to file
                # Join all lines with \n
                fh_out.write("\n".join(game_lines))
                fh_out.write("\n\n") # Separator between games? Or just one big list?
                # README implies "Games should be written as follows..."
                # I'll add a double newline to separate games clearly for now.
                
                processed_count += 1
                if processed_count % 1000 == 0:
                    print(f"Processed {processed_count} games...")

    print(f"Finished processing {processed_count} games.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert PGN to custom LLM format.")
    parser.add_argument("input_file", help="Input .pgn.zst file")
    parser.add_argument("output_file", help="Output .txt file")
    parser.add_argument("--limit", type=int, help="Limit number of games", default=None)
    
    args = parser.parse_args()
    
    process_data(args.input_file, args.output_file, args.limit)
