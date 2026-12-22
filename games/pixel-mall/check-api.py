#!/usr/bin/env python3
"""check-api.py SMALI_DIR ANDROID_JAR: list platform methods and fields the smali uses that the jar does not have."""

import re
import subprocess
import sys
import zipfile
from pathlib import Path

smali, jar = Path(sys.argv[1]), sys.argv[2]
refs = set()
for p in smali.rglob("*.smali"):
	refs |= set(
		re.findall(
			r"L((?:android|java|javax|dalvik|org/(?:json|xml|w3c))/[\w/$]+);->([\w<>$]+)([(:]\S*)", p.read_text()
		)
	)
names = {n[:-6] for n in zipfile.ZipFile(jar).namelist() if n.endswith(".class")}
info = {}


def load(classes):
	classes = [c for c in classes if c in names and c not in info]
	for i in range(0, len(classes), 200):
		out = subprocess.run(
			["javap", "-s", "-protected", "-cp", jar, *classes[i : i + 200]],
			capture_output=True,
			text=True,
			check=False,
		).stdout
		for block in re.split(r"^Compiled from .*\n", out, flags=re.MULTILINE):
			m = re.search(r"^(?:[\w ]*?)(?:class|interface) ([\w.$]+)", block, re.MULTILINE)
			if not m:
				continue
			head = re.sub(r"<[^{]*?>(?=[ ,{])", "", block[m.start() : block.index("{")])
			ups = [
				u.replace(".", "/") for u in re.findall(r"[\w.$]+", head[head.index(m[1]) + len(m[1]) :]) if "." in u
			]
			own = m[1].replace(".", "/")
			mem = set()
			for sig, d in re.findall(r"^  ([^\n]*);\n    descriptor: (\S+)", block, re.MULTILINE):
				n = re.search(r"([\w.$]+)\(", sig)
				n = n[1] if n else sig.split(" = ")[0].split()[-1]
				mem.add(("<init>" if n.replace(".", "/") == own else n, d))
			info[own] = (mem, ups)


def has(c, m, d):
	load([c])
	if c not in info:
		return False
	mem, ups = info[c]
	return (m, d) in mem or any(has(u, m, d) for u in [*ups, "java/lang/Object"] if u != c)


load(sorted({c for c, _, _ in refs}))
bad = 0
for c, m, d in sorted(refs):
	if c not in names:
		print("no class ", c)
		bad += 1
	elif not has(c, m, d.lstrip(":")):
		print("no member", c, m, d)
		bad += 1
print(f"{len(refs)} platform references, {bad} missing")
