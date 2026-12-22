"""Tests of translator/port.py on a small decoded app: each edit works once and stops when the game is another one."""

import importlib.util
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
MANIFEST = """<manifest package="a.game"><application>
<activity android:name="a.Main"/><activity android:name="a.Shop"><intent-filter/></activity>
</application></manifest>"""


class PortTest(unittest.TestCase):
	def setUp(self):
		folder = tempfile.TemporaryDirectory()
		self.addCleanup(folder.cleanup)
		self.app = Path(folder.name)
		(self.app / "AndroidManifest.xml").write_text(MANIFEST)
		(self.app / "apktool.yml").write_text(
			"sdkInfo:\n  minSdkVersion: 9\n  targetSdkVersion: 19\nversionInfo:\n  versionCode: 7\n  versionName: 1.0\n"
		)
		(self.app / "a.smali").write_text("start\n  one\nend\nstart\n  one\n  two\nend\n")
		(self.app / "lib.so").write_bytes(bytes(range(16)))
		sys.argv, os.environ["EDITION_VERSION"] = ["port.py", str(self.app)], "2.3.4"
		spec = importlib.util.spec_from_file_location("port", REPO / "translator/port.py")
		self.port = importlib.util.module_from_spec(spec)
		spec.loader.exec_module(self.port)

	def text(self, name):
		return (self.app / name).read_text()

	def test_edit(self):
		self.port.edit("a.smali", "two", "2")
		self.assertIn("  2\n", self.text("a.smali"))
		with self.assertRaises(SystemExit):
			self.port.edit("a.smali", "one", "1")  # there twice

	def test_cut_takes_the_block_with_that_many_lines(self):
		self.port.cut("a.smali", "start\n", "end\n", 4, "new\n")
		self.assertEqual(self.text("a.smali"), "start\n  one\nend\nnew\n")
		for lines in (4, 9):
			with self.assertRaises(SystemExit):
				self.port.cut("a.smali", "start\n", "end\n", lines)
		(self.app / "a.smali").write_text("start\nend\nstart\nend\n")
		with self.assertRaises(SystemExit):
			self.port.cut("a.smali", "start\n", "end\n", 2)  # two such blocks

	def test_poke(self):
		self.port.poke("lib.so", 4, "0405", "ffffffff")
		self.assertEqual((self.app / "lib.so").read_bytes()[2:10].hex(), "0203ffffffff0809")
		for offset, old, new in ((0, "01", "00"), (0, "0001", "00"), (0, "", "00"), (14, "0e", "000000")):
			with self.assertRaises(SystemExit):
				self.port.poke("lib.so", offset, old, new)

	def test_manifest(self):
		self.port.drop_components("a.Shop")
		self.port.save_kit("data/files/pictures")
		self.port.version_code(8)
		self.port.target(35)
		self.port.check_manifest()
		manifest, info = self.text("AndroidManifest.xml"), self.text("apktool.yml")
		self.assertNotIn("a.Shop", manifest)
		self.assertIn('authorities="a.game.saves"', manifest)
		self.assertIn("external/files/arm32on64,data/files/pictures", manifest)
		for line in ("minSdkVersion: 26", "targetSdkVersion: 35", "versionCode: 8", "versionName: 2.3.4"):
			self.assertIn(line, info)
		with self.assertRaises(SystemExit):
			self.port.drop_components("a.Shop")


if __name__ == "__main__":
	unittest.main()
