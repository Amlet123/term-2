"""Общие вспомогательные средства для тестов."""

import json
import os
import shutil
import tempfile
import unittest


class TempDirTestCase(unittest.TestCase):
    """Основа для тестов, которым нужны временные файлы."""

    def make_folder(self) -> str:
        """Создаёт временную папку, удаляемую после теста."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        return folder

    def write_file(self, text, name="file.txt", encoding="utf-8") -> str:
        """Записывает файл во временную папку и возвращает его путь."""
        path = os.path.join(self.make_folder(), name)
        with open(path, "w", encoding=encoding, newline="") as handle:
            handle.write(text)
        return path

    def write_config(self, **changes) -> str:
        """Записывает корректную конфигурацию с заменой отдельных полей."""
        folder = self.make_folder()
        data = {
            "package_name": "express",
            "repository": "https://registry.npmjs.org",
            "test_mode": False,
            "output_file": os.path.join(folder, "graph.png"),
            "max_depth": 3,
        }
        data.update(changes)
        path = os.path.join(folder, "config.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle)
        return path
