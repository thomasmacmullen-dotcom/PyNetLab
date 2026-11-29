"""JSON project persistence for PyNetLab."""

from __future__ import annotations

import json
import os
from pathlib import Path

from .models import Topology


def save_topology(topology: Topology, file_path: str | Path) -> None:
    """Save a topology as readable JSON, replacing the destination atomically."""
    destination = Path(file_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(destination.name + ".tmp")
    try:
        temporary.write_text(
            json.dumps(topology.to_dict(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()


def load_topology(file_path: str | Path) -> Topology:
    source = Path(file_path)
    try:
        data = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Project file is not valid JSON: {exc}") from exc
    return Topology.from_dict(data)
