#!/bin/bash
# Reinstall Claude Code + Gemini CLI ke prefix home (tahan ganti VM)
# Global npm di /usr hilang tiap VM diganti; home (~) selamat.
# Jalankan: bash ~/workspace/tools/reinstall-ai-clis.sh
set -e
mkdir -p "$HOME/.npm-global/bin"
npm config set prefix "$HOME/.npm-global"
npm install -g @anthropic-ai/claude-code @google/gemini-cli
ln -sf "$HOME/.npm-global/bin/claude" /usr/bin/claude 2>/dev/null || true
ln -sf "$HOME/.npm-global/bin/gemini" /usr/bin/gemini 2>/dev/null || true
grep -q '.npm-global/bin' ~/.bashrc 2>/dev/null || echo 'export PATH="$HOME/.npm-global/bin:$PATH"' >> ~/.bashrc
export PATH="$HOME/.npm-global/bin:$PATH"
echo "claude: $(claude --version)"
echo "gemini: $(gemini --version)"
