import argparse
from tokenizers import Tokenizer, pre_tokenizers, models, Regex
from tokenizers.pre_tokenizers import Split, Sequence

def train_tokenizer(output_file):
    # ... (vocab definition unchanged)
    vocab_list = [
        "[PAD]", "[UNK]",  # Special tokens
        "[ELO]", "[0-500]", "[500-1000]", "[1000-1500]", "[1500-2000]", "[2000-2500]", "[2500+]",  # ELO tokens
        "[RESULT]", "[1-0]", "[0-1]", "[1/2-1/2]",  # Results tokens
        "[MOVES]",
        "[WHITE]", "[BLACK]",  # Players
        "[PAWN]", "[KNIGHT]", "[BISHOP]", "[ROOK]", "[QUEEN]", "[KING]",  # Pieces
        "A", "B", "C", "D", "E", "F", "G", "H",  # Columns
        "1", "2", "3", "4", "5", "6", "7", "8",  # Rows
        "\n"  # New turn
    ]

    vocab_map = {token: i for i, token in enumerate(vocab_list)}

    # Initialize Tokenizer
    tokenizer = Tokenizer(models.WordLevel(vocab=vocab_map, unk_token="[UNK]"))

    # Pre-tokenizer: Split on special tokens [...] and single characters/digits/newline
    # Using Regex objects for patterns
    
    # Combined regex to split on tokens while preserving precedence
    # Matches: [...] OR newline OR single digit 1-8 OR single letter A-H
    # behavior="isolated" keeps the matched part as a token
    tokenizer.pre_tokenizer = pre_tokenizers.Split(
        pattern=Regex(r"\[[^\]]+\]|\n|[1-8]|[A-H]"),
        behavior="isolated"
    )
    
    tokenizer.save(output_file)
    print(f"Tokenizer saved to {output_file} with vocab size: {tokenizer.get_vocab_size()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate a tokenizer for Chess games.")
    parser.add_argument("--output", default="tokenizer/default.json", help="Output JSON file for the tokenizer")
    args = parser.parse_args()
    
    train_tokenizer(args.output)