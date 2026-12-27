"""run.py APP SCRIPT: runs a game's patch.py with port.py and unity.py at hand (python -I has no script folder).
run.py APP --edition OUT.cs: the words and the picture of the support button for the C# part: BUTTON_LOOK of game.sh, or the bare cup."""

import base64
import os
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "translator"))
import port
import unity

if sys.argv[2] == "--edition":
	look = os.environ.get("BUTTON_LOOK", "")
	words = {
		"Name": port.EDITION,
		"Button": port.BUTTON_TEXT,
		"Picture": base64.b64encode(unity.button_picture(look) if look else port.CUP.read_bytes()).decode(),
	}
	fields = ", ".join(f'{name} = "{text}"' for name, text in words.items())
	Path(sys.argv[3]).write_text(f"public static class Edition {{ public const string {fields}; }}\n", encoding="utf-8")
	sys.exit()
names = {k: v for m in (port, unity) for k, v in vars(m).items() if not k.startswith("_")}
runpy.run_path(sys.argv[2], init_globals=names)
unity.plain_reads()
unity.check_activities()
port.check_manifest()
