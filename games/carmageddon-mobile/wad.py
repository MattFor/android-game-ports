"""The WAD of the BZ engine: a head, names, times, places, a tree of folders and files, then the packed files."""

import struct
import sys
import zlib


class Wad:
	def __init__(self, data):
		self.data = bytearray(data)
		magic, version, flags, extra, names = struct.unpack_from("<HHIII", data)
		if (magic, version, flags, extra) != (0x1234, 0x202, 0x242, 0):
			sys.exit("WAD: another kind")
		self.names = data[16 : 16 + names]
		at = 16 + names
		times = struct.unpack_from("<I", data, at)[0]
		at += 4 + 8 * times
		files, folders, places = struct.unpack_from("<3I", data, at)
		self.places = at + 12
		self.entry = self.places + 4 * places
		self.files = {}  # path: where its entry lies
		end = self.entry + 16 * (files + folders)
		self._folder("")
		if (len(self.files), self.entry) != (files, end):
			sys.exit("WAD: the tree does not fit")

	def _name(self, at):
		return self.names[at : self.names.index(b"\0", at)].decode("latin-1")

	def _folder(self, before):
		name, files, folders, _ = struct.unpack_from("<4I", self.data, self.entry)
		self.entry += 16
		here = f"{before}{self._name(name)}/"
		for _ in range(folders):
			self._folder(here)
		for _ in range(files):
			self.files[here + self._name(struct.unpack_from("<I", self.data, self.entry)[0])] = self.entry
			self.entry += 16

	def _place(self, path):
		_, size, number, _ = struct.unpack_from("<4I", self.data, self.files[path])
		return size, self.places + 4 * (number & 0xFFFFFF)

	def read(self, path):
		size, slot = self._place(path)
		at = struct.unpack_from("<I", self.data, slot)[0]
		full = struct.unpack_from("<I", self.data, at)[0]
		if full == 0xFFFFFFFF:
			return bytes(self.data[at + 4 : at + size])
		return zlib.decompress(self.data[at + 4 : at + 4 + size])

	def write(self, path, content):
		"""New content for a file that is there: it goes to the end, and the old content stays unused."""
		packed = struct.pack("<I", len(content)) + zlib.compress(content, 9)
		self.data += bytes(-len(self.data) % 4)
		slot = self._place(path)[1]
		struct.pack_into("<I", self.data, slot, len(self.data))
		struct.pack_into("<I", self.data, self.files[path] + 4, len(packed))
		self.data += packed
