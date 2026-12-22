"""port_run.py APP SCRIPT: runs a game's patch.py or assets.py with port.py at hand (python -I has no script folder)."""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import port

runpy.run_path(sys.argv[2], init_globals={k: v for k, v in vars(port).items() if not k.startswith("_")})
port.check_manifest()
