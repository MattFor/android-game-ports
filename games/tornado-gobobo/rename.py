#!/usr/bin/env python3
"""rename.py NAMES CLASS_DIR: put the real class names of the game in the place of port/Old$NAME, in compiled Java classes.
javac cannot use the real names: com/lib/opengl/a is a class and also a package."""

import re
import sys
from pathlib import Path

NAMES = dict(line.encode().split() for line in Path(sys.argv[1]).read_text().splitlines())
# bytes after the tag of a constant, JVM specification 4.4
SIZES = {3: 4, 4: 4, 5: 8, 6: 8, 7: 2, 8: 2, 9: 4, 10: 4, 11: 4, 12: 4, 15: 3, 16: 2, 17: 4, 18: 4}
TEXT, LONG, DOUBLE = 1, 5, 6


def renamed(data):
	count, at, number = int.from_bytes(data[8:10], "big"), 10, 1
	out = bytearray(data[:at])
	while number < count:
		tag = data[at]
		if tag == TEXT:
			end = at + 3 + int.from_bytes(data[at + 1 : at + 3], "big")
			text = re.sub(rb"port/Old\$(\w+)", lambda m: NAMES[m[1]], data[at + 3 : end])
			out += bytes([TEXT]) + len(text).to_bytes(2, "big") + text
		else:
			end = at + 1 + SIZES[tag]
			out += data[at:end]
		at = end
		number += 2 if tag in (LONG, DOUBLE) else 1
	return bytes(out + data[at:])


for file in Path(sys.argv[2]).rglob("*.class"):
	file.write_bytes(renamed(file.read_bytes()))
