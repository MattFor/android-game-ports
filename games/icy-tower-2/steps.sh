#!/usr/bin/env bash
# steps.sh WORK: WORK/input.apk becomes WORK/unsigned.apk. See unity/pack.sh.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
exec "$here/../../unity/pack.sh" "$1" "$here"
