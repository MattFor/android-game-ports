#!/usr/bin/env bash
# own.sh OUT: the files of the port that are ours. See unity/own.sh.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
exec "$here/../../unity/own.sh" "$here" "$1"
