#!/bin/zsh
set -e
cd "${0:A:h}"
umask 077
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
if [[ ! -x .venv/bin/python ]]; then
  uv venv --python 3.12
  uv pip sync requirements.txt
fi
mkdir -p private
exec .venv/bin/python app.py
