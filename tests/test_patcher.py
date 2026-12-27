"""Tests of the patcher on a small game: a recipe makes the port again, and a file of the game never gets into the app."""

import importlib.util
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zipfile
import zlib
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[1]
JAVA = REPO / "patcher"
HEAD = "game\tA Game\npackage\ta.game\nversion\t2\t1.2.0\nsources\tnone\ninput\t0\tthe APK\t9\ninput\t0\tthe data\t9\n"


def load(path):
	spec = importlib.util.spec_from_file_location(path.stem, path)
	module = importlib.util.module_from_spec(spec)
	spec.loader.exec_module(module)
	return module


def pack(path, files):
	with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as out:
		for name, data in files.items():
			out.writestr(name, data)


@unittest.skipUnless(shutil.which("javac"), "needs a JDK")
class PatcherTest(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		folder = tempfile.TemporaryDirectory()
		cls.addClassCleanup(folder.cleanup)
		cls.tool = Path(folder.name)
		engine = [JAVA / f"java/port/patcher/{name}.java" for name in ("Delta", "Picture", "Recipe", "Words")]
		sources = [*engine, *JAVA.glob("make/port/patcher/*.java"), *JAVA.glob("test/port/patcher/*.java")]
		subprocess.run(["javac", "-d", cls.tool, *sources], check=True)

	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.dir = Path(folder.name)
		self.recipe, self.parts = self.dir / "recipe", self.dir / "parts"
		self.recipe.mkdir()
		self.parts.mkdir()
		dice = random.Random(1)
		self.game = {"lib/game.so": dice.randbytes(20000), "assets/level.bin": dice.randbytes(3000)}
		app = self.dir / "app"
		app.mkdir()
		Image.frombytes("RGBA", (20, 30), dice.randbytes(2400)).save(app / "menu.png")
		Image.linear_gradient("L").convert("RGB").save(app / "sky.jpg")
		Image.frombytes("RGBA", (4, 4), dice.randbytes(64)).save(app / "icon.png")
		for name in ("menu.png", "sky.jpg", "icon.png"):
			self.game[name] = (app / name).read_bytes()
		data = b"HEAD" + dice.randbytes(5000)
		(self.dir / "data.obb").write_bytes(data)
		pack(self.dir / "game.apk", self.game)

		# the port: a changed library, our own code, a file of the data, and pictures that port.py drew
		argv, sys.argv, os.environ["EDITION_VERSION"] = sys.argv, ["port.py", str(app)], "1.2.0"
		self.addCleanup(setattr, sys, "argv", argv)
		port = load(REPO / "translator/port.py")
		port.draw("menu.png", (40, 90), [((0, 0, 20, 10), (0, 0, 40, 25)), ((5, 5, 10, 20), (20, 30, -10, -20))])
		port.draw("sky.jpg", (256, 300), [((0, 0, 256, 1), (0, 0, 256, 44)), ((0, 0, 256, 256), (0, 44, 256, 256))])
		plate = [((1, 1, 1, 1), (0, 0, 9, 9)), ((0, 0, 4, 4), (1, 1, 6, 6), (0, 1))]
		cup = [((0, 0, 9, 9), (3, 2, 30, 30), (2, 0)), ((0, 0, 466, 310), (5, 4, 44, 30), (1, 1))]
		again = [((0, 0, 9, 9), (20, 10, -25, 25), (2, 1))]
		port.draw("icon.png", (9, 9), [*plate, ((60, 50),), *cup, *again], "button.png", [port.CUP])
		(self.parts / "classes.dex").write_bytes(b"our own code" * 200)
		shutil.copy(port.CUP, self.parts)
		library = bytearray(self.game["lib/game.so"])
		library[700:704] = b"port"
		self.port = {
			"lib/game.so": bytes(library),
			"assets/moved.bin": self.game["assets/level.bin"],
			"assets/data.obb": data,
			"assets/data.wad": data[4:],
			"classes.dex": (self.parts / "classes.dex").read_bytes(),
			"note.txt": b"MattFor Edition",
			"menu.png": (app / "menu.png").read_bytes(),
			"button.png": (app / "button.png").read_bytes(),
			"sky.jpg": (app / "sky.jpg").read_bytes(),
		}

	def make(self):
		(self.dir / "head.txt").write_text(HEAD)
		pack(self.dir / "port.apk", self.port)
		names = ("recipe", "head.txt", "parts", "pictures.tsv", "port.apk", "game.apk", "data.obb")
		command = ["java", "-cp", self.tool, "port.patcher.MakeRecipe", *(self.dir / name for name in names)]
		return subprocess.run(command, capture_output=True, text=True, check=False)

	def faults(self, extra=()):
		files = {f"assets/{f.name}": f.read_bytes() for f in self.recipe.iterdir() if f.name != "original.txt"}
		files |= {f"assets/parts/{f.name}": f.read_bytes() for f in self.parts.iterdir()}
		files |= {"AndroidManifest.xml": b"ours", **dict(extra)}
		pack(self.dir / "patcher.apk", files)
		return list(load(JAVA / "check.py").faults(self.dir / "patcher.apk", self.recipe, self.parts))

	def test_the_recipe_makes_the_port(self):
		run = self.make()  # it builds the game from the recipe and compares every file
		self.assertEqual(run.returncode, 0, run.stderr)
		self.assertIn(" 0 files differ", run.stdout)
		kinds = [
			line.split("\t")[3]
			for line in (self.recipe / "recipe.txt").read_text().splitlines()
			if line.startswith("file")
		]
		self.assertEqual(
			sorted(kinds), ["delta", "delta", "own", "part", "picture", "picture", "picture", "same", "same"]
		)

	def test_a_file_from_elsewhere_stops_the_recipe(self):
		self.port["assets/other.bin"] = random.Random(2).randbytes(5000)
		run = self.make()
		self.assertNotEqual(run.returncode, 0)
		self.assertIn("assets/other.bin", run.stderr)

	def test_no_file_of_the_game_gets_into_the_app(self):
		self.assertEqual(self.make().returncode, 0)
		self.assertEqual(self.faults(), [])
		level = self.game["assets/level.bin"]
		for name in ("assets/level.bin", "res/layout/level.xml"):  # the second name is one that an app may have
			self.assertIn(f"{name}: a file of the game", self.faults({name: level}.items()))
		self.assertEqual(self.faults({"assets/new.bin": b"unknown"}.items()), ["assets/new.bin: not a known file"])
		(self.recipe / "left.bin").write_bytes(b"in the folder, but in no step")
		self.assertEqual(self.faults(), ["assets/left.bin: not a known file"])
		(self.recipe / "left.bin").unlink()
		news = random.Random(3).randbytes(2000)  # a delta that copies nothing: size, one step, and only new bytes
		(self.recipe / "0.delta").write_bytes(zlib.compress(struct.pack(">5i", 2000, 1, 0, 2000, 0) + news))
		self.assertEqual(self.faults(), ["assets/0.delta: holds 2000 of 2000 bytes itself"])
		(self.recipe / "0.delta").write_bytes(zlib.compress(struct.pack(">5i", 2000, 1, 2000, 0, 0) + bytes(2000)))
		(self.recipe / "0.own").write_bytes(bytes(2000))
		self.assertEqual(self.faults(), ["assets/0.own: 2000 bytes"])

	def test_words(self):
		subprocess.run(["java", "-cp", self.tool, "port.patcher.WordsTest"], check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
	unittest.main()
