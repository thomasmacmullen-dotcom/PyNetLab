"""Recovery snapshot discovery; snapshots use ordinary topology JSON."""
from pathlib import Path
from uuid import uuid4
from .storage import save_topology


class RecoveryStore:
    def __init__(self, directory):
        self.directory = Path(directory)
        self.path = self.directory / f"recovery-{uuid4().hex}.json"

    def write(self, topology):
        save_topology(topology, self.path)

    def clear(self):
        self.path.unlink(missing_ok=True)

    def candidates(self):
        entries = []
        for path in self.directory.glob("recovery-*.json"):
            if path == self.path:
                continue
            try:
                entries.append((path.stat().st_mtime, path))
            except OSError:
                continue
        return [path for _, path in sorted(entries, reverse=True)]
