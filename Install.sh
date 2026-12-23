#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

fail() { printf 'Termux setup failed: %s\n' "$1" >&2; exit 1; }

echo "Starting Termux Setup install software..."
# Server 
termux-change-repo || fail "Repository selection did not complete."
# update 
pkg update -y && pkg upgrade -y || fail "Could not update Termux packages."

# Install packages
pkg install -y python git jq tmux wget iproute2 unzip fish nano nodejs nmap || fail "Could not install required Termux packages."

# pip install
python -m pip install -U dnspython || fail "Could not install the Python dnspython package."

# Fix fish config folder (important)
mkdir -p ~/.config/fish

# Set fish shell (safe)
chsh -s fish || echo "⚠️ Cannot change shell (ignore if error)"

# Fix PATH
grep -qxF 'set -U fish_user_paths $fish_user_paths $HOME' ~/.config/fish/config.fish || \
echo 'set -U fish_user_paths $fish_user_paths $HOME' >> ~/.config/fish/config.fish

clear

echo "THANK You"
