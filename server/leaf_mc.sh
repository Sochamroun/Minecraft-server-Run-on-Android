#!/data/data/com.termux/files/usr/bin/bash

fail() { printf 'Error: %s\n' "$1" >&2; exit 1; }
valid_server_name() { [[ "$1" =~ ^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$ ]]; }
valid_ram() {
    [[ "$1" =~ ^([0-9]{1,5})([mMgG])?$ ]] || return 1
    local amount="${BASH_REMATCH[1]}" unit="${BASH_REMATCH[2]:-M}" mib
    if [[ "${unit^^}" == G ]]; then mib=$((10#$amount * 1024)); else mib=$((10#$amount)); fi
    (( mib >= 256 && mib <= 65536 )) || return 1
    RAM="${amount}${unit^^}"
}
valid_timezone() { [[ "$1" =~ ^[A-Za-z0-9_+/-]+$ && "$1" != /* && "$1" != *..* ]]; }
valid_property_text() { [[ "$1" != *[[:cntrl:]]* ]]; }
valid_integer() {
    local value="$1" minimum="$2" maximum="$3"
    [[ "$value" =~ ^[0-9]{1,6}$ ]] || return 1
    (( 10#$value >= minimum && 10#$value <= maximum ))
}

clear

echo "==============================================="
echo " 🍃 Minecraft Leaf Server Install"
echo " 🌐 Termux Script Auto Setup by Sochamroun🤓"
echo "==============================================="

sleep 2

echo ""
echo "==============================================="
echo " 📁 Server Folder"
echo "==============================================="

echo ""
read -p "Enter server folder 📂 name: " SERVERNAME

valid_server_name "$SERVERNAME" || fail "Server folder name must be 1-64 letters, numbers, dots, underscores, or hyphens, and start with a letter or number."
SERVER_DIR="$HOME/$SERVERNAME"
[[ ! -L "$SERVER_DIR" ]] || fail "Server folder cannot be a symbolic link."
mkdir -p -- "$SERVER_DIR" || fail "Could not create server folder."
cd -- "$SERVER_DIR" || fail "Could not enter server folder."

echo ""
echo "==============================================="
echo " 🎲 Minecraft Version"
echo "==============================================="
echo ""
echo "Example: 1.21.11"
echo ""

read -p "Version: " VERSION

[[ "$VERSION" =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?$ ]] || fail "Enter a Minecraft version such as 1.21.4."

echo ""
echo "🍃 Searching Leaf release..."
echo "Minecraft: $VERSION"

API_URL="https://api.github.com/repos/Winds-Studio/Leaf/releases/tags/ver-$VERSION"

RELEASE_JSON=$(curl -LfsS \
    -H "Accept: application/vnd.github+json" \
    -H "X-GitHub-Api-Version: 2022-11-28" \
    "$API_URL") || fail "Could not fetch the Leaf release. Check the Minecraft version and network connection."

JAR_NAME=$(printf '%s' "$RELEASE_JSON" | jq -er --arg prefix "leaf-$VERSION-" '[.assets[]?.name | select(startswith($prefix) and endswith(".jar"))][0] // empty' 2>/dev/null) || fail "No Leaf server JAR was listed for Minecraft $VERSION."
[[ "$JAR_NAME" =~ ^leaf-[0-9]+\.[0-9]+(\.[0-9]+)?-[0-9]+\.jar$ ]] || fail "Leaf returned an invalid JAR filename."
BUILD=${JAR_NAME#leaf-$VERSION-}
BUILD=${BUILD%.jar}

URL="https://github.com/Winds-Studio/Leaf/releases/download/ver-$VERSION/$JAR_NAME"

echo ""
echo "✅ Leaf build found!"
echo "📦 Minecraft Version: $VERSION"
echo "🔢 Build: #$BUILD"
echo "📦 JAR: $JAR_NAME"
echo "📂 Download URL: $URL"

tmp_jar=$(mktemp "$PWD/.server.jar.XXXXXX") || fail "Could not create a temporary server JAR file."
trap 'rm -f -- "$tmp_jar"' EXIT
wget -O "$tmp_jar" "$URL" || fail "Leaf server download failed; the existing server.jar was kept."
[[ -s "$tmp_jar" ]] || fail "Leaf server download was empty; the existing server.jar was kept."
mv -f -- "$tmp_jar" server.jar || fail "Could not install the downloaded Leaf JAR; the existing server.jar was kept."

echo ""
echo "✅ Leaf download complete!"
echo "📦 server.jar"

echo ""
echo "==============================================="
echo " 💾 Server RAM"
echo "==============================================="

echo ""
read -p "RAM (default 2048M = 2G): " RAM

RAM=${RAM:-2048M}
valid_ram "$RAM" || fail "RAM must be 256M-64G, for example 2048M or 2G."

echo ""
echo "✅ RAM: $RAM"

echo ""
echo "==============================================="
echo " 🕐 TimeZone"
echo "==============================================="

echo ""
echo "Search TimeZoneDB"

read -p "TIMEZONE (default=Asia/Phnom_Penh): " TIMEZONE

TIMEZONE=${TIMEZONE:-Asia/Phnom_Penh}
valid_timezone "$TIMEZONE" || fail "Timezone contains unsupported characters or path traversal."

cat > start.sh <<EOF
#!/data/data/com.termux/files/usr/bin/bash

export TZ="$TIMEZONE"

java -Xms"$RAM" -Xmx"$RAM" -jar server.jar nogui
EOF

chmod +x start.sh

echo ""
echo "✅ start.sh created"

echo ""
echo "📝 Running server..."

if [[ ! -f eula.txt ]]; then
    echo "Minecraft will now create eula.txt and exit if you have not accepted the EULA."
    ./start.sh
    [[ -f eula.txt ]] || fail "Server startup did not create eula.txt. Check the startup output above."
fi

if ! grep -qx 'eula=true' eula.txt 2>/dev/null; then
    echo "Minecraft's EULA has not been accepted. Read eula.txt in $SERVER_DIR."
    echo "If you agree, edit eula=false to eula=true, then run this installer again."
    exit 0
fi
echo "EULA acceptance found in eula.txt."

echo ""
echo "==============================================="
echo " ⚙️ Server Settings"
echo "==============================================="

# Online Mode

echo ""
echo "🔐 Online Mode:"
echo "1) false (Offline/Cracked)"
echo "2) true (Premium)"

while true; do
    read -p "Choose (1-2): " ONLINE_CHOICE
    case "$ONLINE_CHOICE" in
        1) ONLINE_MODE=false; break ;;
        2) ONLINE_MODE=true; break ;;
        *) echo "Please enter 1 or 2. No setting was changed." ;;
    esac
done

# View Distance

echo ""
read -p " View Distance (chunks, default 10): " VIEW_DISTANCE

VIEW_DISTANCE=${VIEW_DISTANCE:-10}
valid_integer "$VIEW_DISTANCE" 2 32 || fail "View distance must be a number from 2 to 32."

# Server Port

echo ""
read -p "🌐 Server Port (default 25565): " SERVER_PORT

SERVER_PORT=${SERVER_PORT:-25565}
valid_integer "$SERVER_PORT" 1 65535 || fail "Server port must be a number from 1 to 65535."

# Max Players

echo ""
read -p "👥 Max Players (default 20): " MAX_PLAYERS

MAX_PLAYERS=${MAX_PLAYERS:-20}
valid_integer "$MAX_PLAYERS" 1 100000 || fail "Max players must be a number from 1 to 100000."

# Level Seed

echo ""
read -p "🌱 Level Seed (leave blank for random): " LEVEL_SEED
[[ ${#LEVEL_SEED} -le 64 ]] && valid_property_text "$LEVEL_SEED" || fail "Level seed must be at most 64 characters and contain no control characters."

# Hardcore

echo ""
echo "😠 Hardcore Mode:"
echo "1) false (Normal)"
echo "2) true (Hardcore)"

read -p "Choose (1-2): " HARDCORE_CHOICE

case "$HARDCORE_CHOICE" in
    1)
        HARDCORE=false
        ;;
    2)
        HARDCORE=true
        ;;
    *)
        fail "Choose 1 or 2 for hardcore mode."
        ;;
esac

echo ""
read -p "🌈 Enter MOTD: " MOTD
[[ ${#MOTD} -le 120 ]] && valid_property_text "$MOTD" || fail "MOTD must be at most 120 characters and contain no control characters."

echo ""
echo "==============================================="
echo " ⚙️ Writing Server Properties"
echo "==============================================="

cat > server.properties <<EOF
online-mode=$ONLINE_MODE
view-distance=$VIEW_DISTANCE
server-port=$SERVER_PORT
max-players=$MAX_PLAYERS
hardcore=$HARDCORE
motd=$MOTD
difficulty=normal
network-compression-threshold=64
white-list=false
spawn-protection=1
pause-when-empty-seconds=60
EOF

if [ -n "$LEVEL_SEED" ]; then
    echo "level-seed=$LEVEL_SEED" >> server.properties
fi

echo ""
echo "✅ Settings saved!"

echo ""
echo "==============================================="
echo " 🔌 Plugins"
echo "==============================================="

mkdir -p plugins

echo ""
echo "✅ plugins folder created"

echo ""
echo "==============================================="
echo " ⚡ Server Shortcut"
echo "==============================================="

cat > "$HOME/$SERVERNAME.sh" <<EOF
#!/data/data/com.termux/files/usr/bin/bash

SERVER_PORT="$SERVER_PORT"
SERVER_DIR="\$HOME/$SERVERNAME"

# Detect local IPv4 using Python
ip_address=\$(python -c '
import socket

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    s.connect(("8.8.8.8", 80))
    ip = s.getsockname()[0]
    if ip.startswith("127.") or ip == "0.0.0.0":
        print("IP_NOT_FOUND")
    else:
        print(ip)
except OSError:
    print("IP_NOT_FOUND")
finally:
    s.close()
' 2>/dev/null)

echo ""
echo "==============================================="
echo " 🍃 Leaf Minecraft Server"
echo "==============================================="

if [ -n "\$ip_address" ] && [ "\$ip_address" != "IP_NOT_FOUND" ]; then
    echo " Private IPv4 Server Minecraft: \$ip_address:\$SERVER_PORT"
else
    echo " ⚠️ Wi-Fi LAN IP not found"
    echo " Check Wi-Fi connection."
fi

echo "==============================================="

sleep 10

cd "\$SERVER_DIR" || exit 1

./start.sh
EOF

chmod +x "$HOME/$SERVERNAME.sh"

echo ""
echo "✅ Shortcut created"

echo ""
echo "==============================================="
echo " 🎉 leaf Server Installed Successfully"
echo "==============================================="

echo ""
echo "📁 Folder:"
echo "cd $SERVERNAME"

echo ""
echo "▶️ Start server:"
echo "bash $SERVERNAME.sh"

echo ""
echo "==============================================="
echo " 📊 Server Information"
echo "==============================================="

echo ""
echo "🌿 leaf Version  : $VERSION"
echo "💾 RAM           : $RAM"
echo "🌐 Port          : $SERVER_PORT"
echo "👥 Players       : $MAX_PLAYERS"
echo "🔐 Online-mode   : $ONLINE_MODE"
echo "😠 Hardcore      : $HARDCORE"
echo "🌈 MOTD          : $MOTD"
echo "🕐 TimeZone      : $TIMEZONE"

echo ""
echo "==============================================="
echo " ✅ READY!"
echo "==============================================="
