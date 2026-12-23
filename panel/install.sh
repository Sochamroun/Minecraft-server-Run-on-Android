#!/usr/bin/env bash
set -Eeuo pipefail

fail() { printf 'Panel install failed: %s\n' "$1" >&2; exit 1; }
PROJECT_REPOSITORY="${MINECRAFT_SERVER_REPOSITORY:-Sochamroun/Minecraft-server-Run-on-Android}"
REPOSITORY_REF="${MINECRAFT_SERVER_REF:-c4ab521a080e2be1b2ad7c0d4d03698cf5c51f37}"
REPOSITORY="https://raw.githubusercontent.com/${PROJECT_REPOSITORY}/${REPOSITORY_REF}/panel"
INSTALL_DIR="${HOME}/.local/share/minecraft-server-panel"
STAGING_DIR=$(mktemp -d "${TMPDIR:-/tmp}/minecraft-panel-install.XXXXXX") || fail "Could not create a temporary staging directory."
trap 'rm -rf -- "$STAGING_DIR"' EXIT

FILES=(
    __init__.py
    __main__.py
    panel.py
    runtime.py
    files.py
    plugins.py
    http_api.py
    templates/index.html
    templates/style.css
    templates/app.js
)
for file in "${FILES[@]}"; do
    mkdir -p "${STAGING_DIR}/$(dirname "$file")"
    if ! curl --fail --silent --show-error --location --retry 2 "${REPOSITORY}/${file}" --output "${STAGING_DIR}/${file}" || [[ ! -s "${STAGING_DIR}/${file}" ]]; then
        rm -f -- "${STAGING_DIR}/${file}"
        fail "Could not download ${file}; no staged partial file was kept."
    fi
done

mkdir -p "${INSTALL_DIR}/templates" || fail "Could not create the panel install directory."
for file in "${FILES[@]}"; do
    install -m 0644 "${STAGING_DIR}/${file}" "${INSTALL_DIR}/${file}" || fail "Could not install ${file}."
done

printf 'Panel files installed in %s\n' "$INSTALL_DIR"
printf 'Start with: python3 "%s/panel.py"\n' "$INSTALL_DIR"
