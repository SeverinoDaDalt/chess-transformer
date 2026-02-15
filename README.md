# Chess Transformer Data Pipeline

This repository contains tools and scripts to process, filter, and analyze chess game data (PGN format) for training a **Decoder Transformer** model. The goal is to train a model that can understand and generate chess moves based on game state and metadata.

## Overview

The pipeline consists of several stages:
1.  **Sampling & Filtering**: Efficiently extracting a subset of valid games from massive Lichess PGN datasets.
2.  **Preprocessing**: Converting PGN strings into a custom tokenized text format optimized for LLM training.
3.  **Tokenization**: Training a custom Word-Level Tokenizer.
4.  **Analysis**: Generating statistics and visualizations to understand the dataset distribution.

## Workflow & Scripts

### 1. Sampling Games (`sample_games.py`)
Extracts a random sample of games from a compressed `.pgn.zst` file (`python-zstandard` required).
- **Filters**:
    - `Termination="Normal"` (excludes time forfeits, abandonment, etc.)
    - Excludes unfinished games (`Result="*"`)
    - Optional: Filter by maximum number of turns (full moves).
- **Output**: A smaller, shuffled `.pgn.zst` file.

```bash
python sample_games.py input.pgn.zst output.pgn.zst <sample_size> <pool_size> [--max_turns N]
```

### 2. Processing Data for Training (`process_data.py`)
Converts PGN games into the custom text format required for the transformer.
- **Filters**: Excludes games with Time Control < 180s (Bullet/UltraBullet) to focus on higher quality games.
- **Format**:
  ```text
  [ELO][1500-2000]
  [RESULT][1-0]
  [WHITE][PAWN]E2[MOVES]E4[BLACK][PAWN]E7[MOVES]E5
  ...
  ```
- **Features**:
  - Encodes ELO buckets (e.g., `[0-500]`, `[1500-2000]`).
  - Encodes Pieces (`[PAWN]`, `[KNIGHT]`, etc.) and Squares (`E2`, `G1`).
  - Handles Castling (e.g. King move + Rook move) and Promotions.

```bash
python process_data.py input.pgn.zst output.txt [--limit N]
```

### 3. Training Tokenizer (`train_tokenizer.py`)
Generates a `tokenizers` (HuggingFace) JSON tokenizer tailored to the custom format.
- Uses a **WordLevel** model with a specific vocabulary.
- Implements a **Regex Pre-Tokenizer** (`\[[^\]]+\]|\n|[1-8]|[A-H]`) to correctly split tokens like `[WHITE]` or `[ELO]` while keeping them intact, and extracting coordinates like `E`, `4`.

```bash
# Basic usage
python train_tokenizer.py --output tokenizer/chess_tokenizer.json

# With versioning (creates tokenizer/chess_tokenizer_v1.json)
python train_tokenizer.py --output tokenizer/chess_tokenizer --version v1
```

### 4. Data Analysis (`analyze_games.py`)
Generates distribution plots and statistics for a given dataset.
- **Plots**: ELO distribution, Game Lengths, Openings (ECO), Time Controls, Results.
- **Outputs**: Saves `.png` charts in the `plots/` directory.

```bash
python analyze_games.py input.pgn.zst [--limit N]
```

## Requirements
- `python >= 3.8`
- `chess` (python-chess)
- `zstandard`
- `pandas`, `matplotlib`
- `tokenizers`

Install dependencies:
```bash
pip install python-chess zstandard pandas matplotlib tokenizers
```
