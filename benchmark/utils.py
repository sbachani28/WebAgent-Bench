"""Shared utilities: result serialization, ASCII charts, markdown tables."""
import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any

from tabulate import tabulate


def ensure_results_dir(subdir: str = "") -> Path:
    base = Path(os.getenv("RESULTS_DIR", "results"))
    target = base / subdir if subdir else base
    target.mkdir(parents=True, exist_ok=True)
    return target


def save_json(data: Any, path: Path) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=2, default=str)


def load_json(path: Path) -> Any:
    with open(path) as f:
        return json.load(f)


def ascii_bar_chart(
    labels: list[str],
    values: list[float],
    title: str = "",
    width: int = 40,
    unit: str = "%",
) -> str:
    lines = []
    if title:
        lines.append(f"\n{'─' * (width + 20)}")
        lines.append(f"  {title}")
        lines.append(f"{'─' * (width + 20)}")
    max_val = max(values) if values else 1
    max_label = max(len(l) for l in labels)
    for label, val in zip(labels, values):
        bar_len = int((val / max_val) * width)
        bar = "█" * bar_len
        lines.append(f"  {label:<{max_label}} │ {bar:<{width}} {val:.1f}{unit}")
    return "\n".join(lines)


def ascii_line_chart(
    x_vals: list[float],
    y_vals: list[float],
    title: str = "",
    width: int = 60,
    height: int = 12,
    x_label: str = "x",
    y_label: str = "y",
) -> str:
    """Render a simple ASCII line/scatter chart."""
    if not x_vals:
        return "(no data)"
    min_x, max_x = min(x_vals), max(x_vals)
    min_y, max_y = min(y_vals), max(y_vals)
    grid = [[" "] * width for _ in range(height)]

    def col(x):
        if max_x == min_x:
            return 0
        return int((x - min_x) / (max_x - min_x) * (width - 1))

    def row(y):
        if max_y == min_y:
            return height // 2
        return height - 1 - int((y - min_y) / (max_y - min_y) * (height - 1))

    for x, y in zip(x_vals, y_vals):
        r, c = row(y), col(x)
        grid[r][c] = "●"

    lines = []
    if title:
        lines.append(f"\n  {title}")
    for i, row_data in enumerate(grid):
        y_tick = max_y - i * (max_y - min_y) / (height - 1) if height > 1 else max_y
        prefix = f"{y_tick:6.1f} │"
        lines.append(prefix + "".join(row_data))
    lines.append(" " * 7 + "└" + "─" * width)
    x_axis = f"{'':>7}  {min_x:<{width//2}}{max_x:>{width//2}}"
    lines.append(x_axis)
    lines.append(f"{'':>7}  {x_label}")
    return "\n".join(lines)


def markdown_table(headers: list[str], rows: list[list[Any]]) -> str:
    return tabulate(rows, headers=headers, tablefmt="github")


def timestamp() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


class Timer:
    def __init__(self):
        self._start = None

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *_):
        self.elapsed = time.perf_counter() - self._start
