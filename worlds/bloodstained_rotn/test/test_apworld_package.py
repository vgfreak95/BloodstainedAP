from __future__ import annotations

import subprocess
import sys
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path

from Utils import read_apignore

class APWorldPackageTest(unittest.TestCase):
    def test_generated_logic_data_is_current(self) -> None:
        world_directory = Path(__file__).resolve().parent.parent
        result = subprocess.run(
            [sys.executable, str(world_directory / "generators" / "logic_data_generator.py"), "--check"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_built_apworld_imports_without_development_files(self) -> None:
        world_directory = Path(__file__).resolve().parent.parent
        repository = world_directory.parents[1]
        ignores = read_apignore(repository / "data" / "GLOBAL.apignore")
        local_ignores = read_apignore(world_directory / ".apignore")
        if local_ignores:
            ignores += local_ignores

        with tempfile.TemporaryDirectory(prefix="bloodstained-apworld-test-") as temporary:
            archive_path = Path(temporary) / "bloodstained_rotn.apworld"
            with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
                for relative in ignores.match_tree_files(world_directory, negate=True):
                    archive.write(world_directory / relative, Path(world_directory.name) / relative)

            with zipfile.ZipFile(archive_path) as archive:
                packaged_files = set(archive.namelist())
            self.assertIn("bloodstained_rotn/logic_data.py", packaged_files)
            self.assertFalse(
                any(name.startswith("bloodstained_rotn/data/") for name in packaged_files),
                "development data must not be shipped in the APWorld",
            )

            probe = textwrap.dedent(
                """
                import pathlib
                import sys
                import types

                archive, repository = sys.argv[1:]
                worlds = types.ModuleType("worlds")
                worlds.__package__ = "worlds"
                worlds.__path__ = [str(pathlib.Path(repository) / "worlds")]
                sys.modules["worlds"] = worlds
                sys.path.insert(0, repository)
                sys.path.insert(0, archive)

                import bloodstained_rotn

                assert bloodstained_rotn.RitualWorld.game == "Bloodstained: Ritual of the Night"
                """
            )
            result = subprocess.run(
                [sys.executable, "-c", probe, str(archive_path), str(repository)],
                cwd=temporary,
                capture_output=True,
                text=True,
            )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
