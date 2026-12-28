"""Exercise the first-build helper without a game, network or toolchain."""

import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import build


class BuildTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.game = self.root / "Test Game"
        self.game.mkdir()
        self.files = {name: name.encode() for name in build.FILES}
        for name, data in self.files.items():
            (self.game / name.lower()).write_bytes(data)
        (self.game / "player.sav").write_bytes(b"save")
        config = patch.multiple(
            build,
            DOS=self.root / "local.zip",
            GBA=self.root / "gba",
            EXE_HASH=sha256(self.files["ON.EXE"]).hexdigest(),
        )
        config.start()
        self.addCleanup(config.stop)

    def test_folder_excludes_saves_and_reuses_archive(self):
        build.prepare_game(self.game)
        with ZipFile(build.DOS) as archive:
            self.assertEqual(set(archive.namelist()), {"DOS/" + name for name in self.files})
        self.assertEqual(build.read_game(build.DOS), self.files)
        before = build.DOS.read_bytes()
        build.prepare_game(None)
        build.prepare_game(self.game)
        (self.game / "nep001.dat").write_bytes(b"different")
        with self.assertRaisesRegex(ValueError, "different game"):
            build.prepare_game(self.game)
        self.assertEqual(build.DOS.read_bytes(), before)
        self.assertEqual((self.game / "player.sav").read_bytes(), b"save")

    def test_zip_subfolder_and_duplicate_names(self):
        source = self.root / "input.zip"
        with ZipFile(source, "w") as archive:
            for name, data in self.files.items():
                archive.writestr("game/" + name, data)
            archive.writestr("game/demo.sav", b"save")
        self.assertEqual(build.read_game(source), self.files)
        with ZipFile(source, "a") as archive:
            archive.writestr("other/on.exe", b"other version")
        with self.assertRaisesRegex(ValueError, "Multiple copies"):
            build.prepare_game(source)
        self.assertFalse(build.DOS.exists())

    def test_bad_or_incomplete_input_stops_before_copying(self):
        (self.game / "on.exe").write_bytes(b"wrong version")
        with self.assertRaisesRegex(ValueError, "English DOS"):
            build.prepare_game(self.game)
        (self.game / "nep002.dat").unlink()
        with self.assertRaisesRegex(ValueError, "NEP002.DAT"):
            build.prepare_game(self.game)
        self.assertFalse(build.DOS.exists())

    def test_restored_archive_skips_replay_and_repairs_missing_panels(self):
        art = build.GBA / "presentation"
        art.mkdir(parents=True)
        for name in (
            "intro.bin",
            "v15.bin",
            "e15.bin",
            "ship.png",
            "station.png",
            "logo.png",
            "brief.png",
            "instruments.xz",
        ):
            (art / name).touch()
        for bank, row in build.monitor_references():
            (art / f"instrument_{bank}_{row}.png").touch()
        with patch.object(build, "run") as run, patch("shutil.which", return_value=None):
            build.prepare_art("2")
            run.assert_not_called()
            # A spare ballast image shouldn't mask a missing static panel.
            (art / "instrument_44_0.png").rename(art / "instrument_152_0.png")
            build.prepare_art("2")
            run.assert_called_once_with(
                "python3", "-B", "tests/sync/import_panels.py", "--first-build", "-j", "2"
            )


if __name__ == "__main__":
    unittest.main()
