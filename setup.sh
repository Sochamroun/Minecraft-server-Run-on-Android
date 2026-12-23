#!/data/data/com.termux/files/usr/bin/bash
set -Eeuo pipefail

fail() { printf 'Setup failed: %s\n' "$1" >&2; exit 1; }
download_script() {
    local url="$1" destination="$2" temporary
    temporary=$(mktemp "${TMPDIR:-/tmp}/minecraft-setup.XXXXXX") || fail "Could not create a temporary download file."
    if ! curl --fail --silent --show-error --location --retry 2 "$url" --output "$temporary" || [[ ! -s "$temporary" ]]; then
        rm -f -- "$temporary"
        fail "Could not download $(basename "$destination"). Check your connection and retry."
    fi
    chmod 700 "$temporary" || { rm -f -- "$temporary"; fail "Could not prepare $(basename "$destination")."; }
    mv -f -- "$temporary" "$destination" || { rm -f -- "$temporary"; fail "Could not install $(basename "$destination")."; }
}

REPOSITORY="${MINECRAFT_SERVER_REPOSITORY:-Sochamroun/Minecraft-server-Run-on-Android}"
REPOSITORY_REF="${MINECRAFT_SERVER_REF:-c4ab521a080e2be1b2ad7c0d4d03698cf5c51f37}"
BASE_URL="https://raw.githubusercontent.com/${REPOSITORY}/${REPOSITORY_REF}"
temporary_installer=$(mktemp "${TMPDIR:-/tmp}/minecraft-install.XXXXXX") || fail "Could not create a temporary installer file."
trap 'rm -f -- "$temporary_installer"' EXIT

if ! curl --fail --silent --show-error --location --retry 2 "$BASE_URL/Install.sh" --output "$temporary_installer" || [[ ! -s "$temporary_installer" ]]; then
    fail "Could not download the Termux prerequisite installer."
fi
bash "$temporary_installer" || fail "The Termux prerequisite installer failed."

pkg install -y openjdk-21 openjdk-25 || fail "Could not install Java packages."
pkg install -y proot-distro || fail "Could not install proot-distro."
proot-distro install ubuntu || fail "Could not install Ubuntu with proot-distro."

download_script "$BASE_URL/server/paper_mc.sh" "paper_mc.sh"
download_script "$BASE_URL/server/vanilla_mc.sh" "vanilla_mc.sh"
download_script "$BASE_URL/server/leaf_mc.sh" "leaf_mc.sh"
download_script "$BASE_URL/server/Java_Runime.sh" "Java_Runime.sh"
if ! curl --fail --silent --show-error --location --retry 2 "$BASE_URL/panel/install.sh" --output "$temporary_installer" || [[ ! -s "$temporary_installer" ]]; then
    fail "Could not download the panel installer."
fi
bash "$temporary_installer" || fail "Panel installation failed."

echo "All in One setup complete."
echo "============================"
echo "./paper_mc.sh = Paper server installer"
echo "./vanilla_mc.sh = Vanilla server installer"
echo "./leaf_mc.sh = Leaf server installer"
echo "./Java_Runime.sh = Java runtime selector"
echo "python3 \"\$HOME/.local/share/minecraft-server-panel/panel.py\" = Web panel"
