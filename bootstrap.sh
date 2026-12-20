#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
if [[ $# == 0 || $1 == -f || $1 == --force ]]; then
    exec ./scripts/dots apply
fi
exec ./scripts/dots init "$@"
