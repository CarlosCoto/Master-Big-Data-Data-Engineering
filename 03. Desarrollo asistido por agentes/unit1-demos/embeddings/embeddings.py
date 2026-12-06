"""Vector operations with real embeddings: similarity, subtraction, addition, analogies and search.

The vectors come from all-MiniLM-L6-v2, a small transformer from the sentence-transformers
family (384 dimensions). fastembed runs it with ONNX Runtime, so there is no need to install
PyTorch. The first run downloads the model (about 90 MB) into the .models/ folder.

Usage:
    uv run embeddings.py                       # guided tour
    uv run embeddings.py "spark + r"           # evaluate your own expression
"""
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

import numpy as np
from fastembed import TextEmbedding
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

MODEL = "BAAI/bge-small-en-v1.5"
MODEL_DIR = Path(__file__).parent / ".models"
console = Console()

# Candidate words for rankings and analogies. The model can embed any text,
# but "closest word" needs a list of words to choose from.
VOCABULARY = """
select from where join group order insert update delete table column row index query
sql python r java scala javascript rust
pandas polars numpy dplyr tidyverse ggplot matplotlib seaborn pyspark sparklyr spark hadoop flink kafka airflow dbt
postgres postgresql mysql sqlite oracle mongodb cassandra queen redis elasticsearch duckdb snowflake bigquery redshift
csv json parquet avro xml excel
aws azure gcp s3 gcs lambda ec2 emr dataproc
document key value graph stream batch cluster server cloud plot chart dashboard notebook jupyter
""".split()

MATRIX_WORDS = ["select", "join", "postgres", "mysql", "mongodb", "pandas", "numpy", "ggplot"]
PLOT_WORDS = ["select", "join", "where", "postgres", "mysql", "mongodb", "pandas", "numpy",
              "matplotlib", "ggplot", "spark", "kafka", "aws", "gcp", "s3", "csv", "parquet"]

DOCUMENTS = [
    "SELECT name FROM users WHERE age > 30",
    "DELETE FROM users WHERE age > 30",
    "df[df['age'] > 30]['name']",
    "users %>% filter(age > 30) %>% select(name)",
    "Get the names of the users older than thirty",
    "The weather in Madrid is sunny today",
    "SELECT customer_name FROM customers WHERE total_spent > 1000",
]

with console.status(f"Loading {MODEL} (the first run downloads it)..."):
    model = TextEmbedding(MODEL, cache_dir=str(MODEL_DIR))


def embed(texts: list[str]) -> np.ndarray:
    return np.array(list(model.embed(texts)))


VECTORS = dict(zip(VOCABULARY, embed(VOCABULARY)))


# --- Vector operations -------------------------------------------------------------------

def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity: 1 = same direction, 0 = unrelated, -1 = opposite."""
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))


def vector_of(word: str) -> np.ndarray:
    """Vocabulary words are cached; any other word is sent to the model."""
    if word not in VECTORS:
        VECTORS[word] = embed([word])[0]
    return VECTORS[word]


def ranking(vector: np.ndarray, exclude: set[str] = frozenset()) -> list[tuple[str, float]]:
    """Vocabulary words sorted by cosine similarity to `vector`."""
    scores = [(word, cosine(vector, vector_of(word))) for word in VOCABULARY if word not in exclude]
    return sorted(scores, key=lambda item: item[1], reverse=True)


def parse(expression: str) -> list[tuple[str, str]]:
    """Split 's3 - aws + gcp' into [('', 's3'), ('-', 'aws'), ('+', 'gcp')]."""
    terms = re.findall(r"([+-]?)\s*([^\s+-]+)", expression.lower())
    if not terms:
        raise ValueError("Empty expression")
    return terms


def evaluate(terms: list[tuple[str, str]]) -> np.ndarray:
    result = np.zeros_like(vector_of(terms[0][1]))
    for sign, word in terms:
        result = result - vector_of(word) if sign == "-" else result + vector_of(word)
    return result


def project_2d(words: list[str]) -> np.ndarray:
    """Dimensionality reduction from 384D to 2D with PCA (the two directions with the most variance)."""
    matrix = np.array([vector_of(word) for word in words])
    centered = matrix - matrix.mean(axis=0)
    _, _, components = np.linalg.svd(centered, full_matrices=False)
    return centered @ components[:2].T


# --- Rendering helpers ---------------------------------------------------------------------

def similarity_bar(score: float, width: int = 20) -> str:
    filled = round(max(score, 0) * width)
    return f"[green]{'█' * filled}[/][dim]{'·' * (width - filled)}[/] {score:+.2f}"


def similarity_style(score: float) -> str:
    return "bold green" if score > 0.6 else "green" if score > 0.35 else "dim"


def section(number: int, title: str, explanation: str) -> None:
    console.print()
    console.rule(f"[bold cyan]{number}. {title}")
    console.print(f"[italic]{explanation}[/]\n")


def show_ranking(title: str, items: list[tuple[str, float]], expected: str | None = None) -> None:
    table = Table(title=title, header_style="bold", box=None, padding=(0, 1), title_justify="left")
    table.add_column("closest word")
    table.add_column("cosine similarity")
    for name, score in items:
        style = "bold green" if name == expected else "bold"
        mark = " ✔" if name == expected else ""
        table.add_row(f"[{style}]{name}{mark}[/]", similarity_bar(score))
    console.print(table)


def show_expression(expression: str, expected: str | None = None) -> None:
    terms = parse(expression)
    results = ranking(evaluate(terms), exclude={word for _, word in terms})
    show_ranking(f"[bold cyan]{expression}[/]", results[:3], expected)
    if expected:
        position = next(i for i, (name, _) in enumerate(results, 1) if name == expected)
        verdict = "[bold green]hit[/]" if position == 1 else f"[yellow]position {position}[/]"
        console.print(f"  expected [bold]{expected}[/]: {verdict}")
    console.print()


def plot_2d(words: list[str], width: int = 64, height: int = 18) -> Panel:
    points = project_2d(words)
    mins, maxs = points.min(axis=0), points.max(axis=0)
    scaled = (points - mins) / np.where(maxs - mins == 0, 1, maxs - mins)
    grid: list[list[tuple[str, str]]] = [[(" ", "")] * width for _ in range(height)]
    for name, (x, y) in zip(words, scaled):
        label = "● " + name
        col = round(x * (width - len(label) - 1))
        row = round((1 - y) * (height - 1))
        # Very close words would overwrite each other: move the label to the nearest free row
        for offset in [0, 1, -1, 2, -2, 3, -3]:
            r = min(max(row + offset, 0), height - 1)
            if all(grid[r][c][0] == " " for c in range(col, col + len(label) + 1)):
                row = r
                break
        for i, char in enumerate(label):
            grid[row][col + i] = (char, "bold cyan" if i == 0 else "bold")
    canvas = Text("\n").join(Text.assemble(*row) for row in grid)
    return Panel(canvas, title="[bold]Embeddings reduced from 384D to 2D (PCA)", border_style="cyan", expand=False)


# --- Guided tour ---------------------------------------------------------------------------

def tour() -> None:
    console.print(Panel.fit(
        f"[bold]Real embeddings with {MODEL}[/]\n"
        "Each text becomes a vector of 384 numbers. Texts with similar meanings point in similar\n"
        "directions, so we can measure, add and subtract meanings with plain vector arithmetic.",
        border_style="bold cyan",
    ))

    section(1, "What an embedding looks like",
            "The model turns any text into 384 numbers. No single number has a meaning you can name.")
    table = Table(header_style="bold")
    table.add_column("text", no_wrap=True, max_width=26, overflow="ellipsis")
    for i in range(6):
        table.add_column(f"d{i}", justify="right")
    table.add_column("...", justify="center")
    table.add_column("size", justify="right")
    table.add_column("norm", justify="right")
    for text in ["select", "join", "pandas", DOCUMENTS[0]]:
        vector = vector_of(text) if text in VOCABULARY else embed([text])[0]
        table.add_row(text, *[f"{v:+.3f}" for v in vector[:6]], "…", str(len(vector)),
                      f"{np.linalg.norm(vector):.2f}")
    console.print(table)
    console.print("[dim]The model normalizes every vector to length 1, so the dot product equals the cosine.[/]")

    section(2, "Cosine similarity", "cos(a, b) = a·b / (|a|·|b|). It compares directions, not lengths.")
    matrix = Table(header_style="bold")
    matrix.add_column("")
    for name in MATRIX_WORDS:
        matrix.add_column(name, justify="right")
    for a in MATRIX_WORDS:
        cells = []
        for b in MATRIX_WORDS:
            score = cosine(vector_of(a), vector_of(b))
            cells.append(f"[{similarity_style(score)}]{score:+.2f}[/]")
        matrix.add_row(f"[bold]{a}[/]", *cells)
    console.print(matrix)
    a, b = vector_of("postgres"), vector_of("postgresql")
    console.print(
        f"\nStep by step for [bold]postgres[/] and [bold]postgresql[/]:\n"
        f"  dot product a·b = {a @ b:.2f}   |a| = {np.linalg.norm(a):.2f}   |b| = {np.linalg.norm(b):.2f}   "
        f"cosine = [bold green]{cosine(a, b):.2f}[/]   euclidean distance |a - b| = {np.linalg.norm(a - b):.2f}"
    )

    section(3, "Nearest neighbours",
            f"Rank the {len(VOCABULARY)} vocabulary words by cosine similarity to one word. This is semantic search.")
    for query in ["join", "postgres", "kafka"]:
        show_ranking(f"closest to [bold cyan]{query}[/]", ranking(vector_of(query), exclude={query})[:4])
        console.print()

    section(4, "Subtraction: a difference is a direction",
            "If two pairs differ in the same way, their differences point in a similar direction.")
    diffs = Table(header_style="bold", box=None, padding=(0, 1))
    diffs.add_column("difference A")
    diffs.add_column("difference B")
    diffs.add_column("cos(A, B)", justify="right")
    diffs.add_column("")
    for (a1, a2), (b1, b2), note in [
        (("gcs", "s3"), ("gcp", "aws"), "same change: AWS → Google Cloud"),
        (("ggplot", "matplotlib"), ("r", "python"), "same change: Python → R"),
        (("flink", "csv"), ("r", "python"), "unrelated pairs, for comparison"),
    ]:
        score = cosine(vector_of(a1) - vector_of(a2), vector_of(b1) - vector_of(b2))
        diffs.add_row(f"{a1} - {a2}", f"{b1} - {b2}", f"[{similarity_style(score)}]{score:+.2f}[/]", f"[dim]{note}[/]")
    console.print(diffs)
    console.print("\n[dim]In a real model the directions are noisy: clearly above the unrelated pair, far from 1.[/]")

    section(5, "Analogies: subtract a meaning and add another",
            "s3 - aws + gcp: take away \"AWS\", add \"Google Cloud\", keep \"object storage\".")
    show_expression("s3 - aws + gcp", expected="gcs")
    show_expression("matplotlib - python + r", expected="ggplot")
    show_expression("spark - batch + stream", expected="flink")
    show_expression("pandas - python + r", expected="dplyr")
    console.print("[dim]Analogies are not magic: some land on the right word, some come close, some miss.[/]")

    section(6, "Addition: combine meanings", "The sum points between both words.")
    show_expression("python + plot", expected="matplotlib")

    section(7, "Beyond words: sentences",
            "A transformer embeds whole sentences, code included, and ranks them by meaning, not by shared words.")
    doc_vectors = embed(DOCUMENTS)
    for query in ["names of people over 30", "remove old users from the table","find customers who spent more than 1000"]:
        query_vector = embed([query])[0]
        results = sorted(zip(DOCUMENTS, doc_vectors), key=lambda item: cosine(query_vector, item[1]), reverse=True)
        table = Table(title=f"query: [bold cyan]{query}[/]", header_style="bold", box=None, title_justify="left")
        table.add_column("cosine similarity")
        table.add_column("document")
        for document, vector in results:
            table.add_row(similarity_bar(cosine(query_vector, vector)), document)
        console.print(table)
        console.print()

    section(8, "Dimensionality reduction to 2D", "384 numbers per word become 2, so we can draw them.")
    console.print(plot_2d(PLOT_WORDS))
    console.print("[dim]Two dimensions keep only part of the information, so some neighbours drift apart.[/]")

    console.print(Panel.fit(
        'Try your own expression:  [bold]uv run embeddings.py "spark + r"[/]\n'
        "Any word works in the expression; the result is searched among the vocabulary words.",
        border_style="bold cyan",
    ))


def main() -> None:
    if len(sys.argv) > 1:
        try:
            show_expression(" ".join(sys.argv[1:]))
        except ValueError as error:
            console.print(f"[bold red]✘[/] {error}")
            sys.exit(1)
    else:
        tour()


if __name__ == "__main__":
    main()
