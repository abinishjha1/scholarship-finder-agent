#!/bin/zsh
set -e
cd "${0:A:h}"
umask 077
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
if ! command -v uv >/dev/null; then
  echo "Install uv from https://docs.astral.sh/uv/ and reopen this launcher."
  exit 1
fi
exec uv run --locked python app.py
