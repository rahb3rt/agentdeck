#!/usr/bin/env bash
# Install agentdeck: links the `agentdeck` command onto your PATH.
#   ./install.sh                 install into ~/.local/bin
#   PREFIX=/usr/local ./install.sh
#   ./install.sh --uninstall
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BIN="${PREFIX:-$HOME/.local}/bin"

if [[ "${1:-}" == "--uninstall" ]]; then
  rm -f "$BIN/agentdeck"
  echo "removed $BIN/agentdeck"
  exit 0
fi

need() { command -v "$1" >/dev/null 2>&1; }

if ! need python3; then
  echo "agentdeck needs python3 (3.8+)"; exit 1
fi

if ! need tmux; then
  if need brew; then
    echo "installing tmux via Homebrew…"; brew install tmux
  elif need apt-get; then
    sudo apt-get install -y tmux
  else
    echo "agentdeck needs tmux — install it with your package manager"; exit 1
  fi
fi

need claude || echo "warning: \`claude\` (Claude Code) not found on PATH — set AGENTDECK_CLAUDE if it lives elsewhere"

mkdir -p "$BIN"
chmod +x "$REPO/agentdeck"
ln -sf "$REPO/agentdeck" "$BIN/agentdeck"
echo "linked $BIN/agentdeck -> $REPO/agentdeck"

case ":$PATH:" in
  *":$BIN:"*) ;;
  *) echo "note: add $BIN to your PATH, e.g.  echo 'export PATH=\"$BIN:\$PATH\"' >> ~/.zshrc" ;;
esac
echo "done — run: agentdeck ~/code/repo-a ~/code/repo-b"
