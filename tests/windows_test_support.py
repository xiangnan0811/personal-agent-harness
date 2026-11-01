"""Temporary fixtures whose cleanup can remove deep Windows installer backups."""

from __future__ import annotations

import os
import tempfile


class TemporaryDirectory(tempfile.TemporaryDirectory):
    @classmethod
    def _rmtree(cls, name, *args, **kwargs):
        if os.name == "nt":
            name = os.path.abspath(os.fsdecode(name))
            if not name.startswith("\\\\?\\"):
                name = "\\\\?\\UNC\\" + name[2:] if name.startswith("\\\\") else "\\\\?\\" + name
        return super()._rmtree(name, *args, **kwargs)
