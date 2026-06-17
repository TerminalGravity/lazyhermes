#!/usr/bin/env bash
set -euo pipefail

if [[ ${EUID:-$(id -u)} -ne 0 ]]; then
  echo "install-lazyhermes: run as root to install system-wide" >&2
  echo "  sudo $0" >&2
  exit 1
fi

script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
dest_dir="${PREFIX:-/usr/local/bin}"
mkdir -p "$dest_dir"
install -m 0755 "$script_dir/lazyhermes" "$dest_dir/lazyhermes"

printf 'Installed lazyhermes to %s/lazyhermes
' "$dest_dir"
command -v lazyhermes || printf '%s/lazyhermes
' "$dest_dir"
