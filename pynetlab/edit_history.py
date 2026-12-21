"""Bounded history of persisted topology configuration, independent of Qt."""
from copy import deepcopy


class EditHistory:
    def __init__(self, initial, limit=100):
        self.limit = max(2, limit)
        self.reset(initial)

    def reset(self, state, clean=True):
        self._states = [deepcopy(state)]
        self._index = 0
        self._saved = deepcopy(state) if clean else None

    @property
    def can_undo(self):
        return self._index > 0

    @property
    def can_redo(self):
        return self._index + 1 < len(self._states)

    @property
    def dirty(self):
        return self._saved != self._states[self._index]

    def record(self, state):
        if state == self._states[self._index]:
            return False
        self._states = self._states[:self._index + 1]
        self._states.append(deepcopy(state))
        self._states = self._states[-self.limit:]
        self._index = len(self._states) - 1
        return True

    def mark_saved(self, state):
        self.record(state)
        self._saved = deepcopy(state)

    def undo(self):
        if not self.can_undo:
            return None
        self._index -= 1
        return deepcopy(self._states[self._index])

    def redo(self):
        if not self.can_redo:
            return None
        self._index += 1
        return deepcopy(self._states[self._index])
