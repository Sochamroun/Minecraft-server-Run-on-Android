#!/data/data/com.termux/files/usr/bin/bash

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

mkdir -p ~/"$SERVERNAME"
cd ~/"$SERVERNAME" || exit 1

echo ""
echo "==============================================="
echo " 🎲 Minecraft Version"
echo "==============================================="
echo ""
echo "Example: 1.21.11"
echo ""

read -p "Version: " VERSION

if [ -z "$VERSION" ]; then
    echo "❌ Version cannot be empty!"
    exit 1
fi

echo ""
echo "🍃 Searching Leaf release..."
echo "Minecraft: $VERSION"

API_URL="https://api.github.com/repos/Winds-Studio/Leaf/releases/tags/ver-$VERSION"

RELEASE_JSON=$(curl -LfsS \
    -H "Accept: application/vnd.github+json" \
    -H "X-GitHub-Api-Version: 2022-11-28" \
    "$API_URL")

BUILD=$(echo "$RELEASE_JSON" | jq -r '
    .assets[]
    | select(.name | endswith(".jar"))
    | .name
' | sed -E "s/^leaf-$VERSION-([0-9]+)\.jar$/\1/" | head -n 1)

JAR_NAME="leaf-$VERSION-$BUILD.jar"

URL="https://github.com/Winds-Studio/Leaf/releases/download/ver-$VERSION/$JAR_NAME"

echo "🍃 Leaf Version: $VERSION"
echo "🔢 Build: #$BUILD"
echo "📦 JAR: $JAR_NAME"
echo "🔗 URL: $URL"

tmp_jar=$(mktemp "$PWD/.server.jar.XXXXXX") || { echo "Could not create a temporary server JAR file." >&2; exit 1; }
trap 'rm -f -- "$tmp_jar"' EXIT
wget -O "$tmp_jar" "$URL" || { echo "Leaf download failed; the existing server.jar was kept." >&2; exit 1; }
[[ -s "$tmp_jar" ]] || { echo "Leaf download was empty; the existing server.jar was kept." >&2; exit 1; }
mv -f -- "$tmp_jar" server.jar || { echo "Could not install the downloaded Leaf JAR; the existing server.jar was kept." >&2; exit 1; }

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

if [[ "$RAM" =~ ^[0-9]+$ ]]; then
    RAM="${RAM}M"
fi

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

echo ""
echo "✅ TimeZone: $TIMEZONE"

echo ""
echo "==============================================="
echo " ▶️ Creating Start Script"
echo "==============================================="

cat > start.sh <<EOF
#!/data/data/com.termux/files/usr/bin/bash

export TZ=$TIMEZONE

java -Xms$RAM -Xmx$RAM -jar server.jar nogui
EOF

chmod +x start.sh

echo ""
echo "✅ start.sh created"

echo ""
echo "==============================================="
echo " 🚀 Starting Paper First Time"
echo "==============================================="

echo ""
echo "📝 Running server..."

if [[ ! -f eula.txt ]]; then
    echo "Minecraft will now create eula.txt and exit if you have not accepted the EULA."
    ./start.sh
    [[ -f eula.txt ]] || { echo "Server startup did not create eula.txt. Check the startup output above." >&2; exit 1; }
fi

if ! grep -qx 'eula=true' eula.txt 2>/dev/null; then
    echo "Minecraft's EULA has not been accepted. Read eula.txt in $HOME/$SERVERNAME."
    echo "If you agree, edit eula=false to eula=true, save the file, then run this installer again."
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

# Server Port

echo ""
read -p "🌐 Server Port (default 25565): " SERVER_PORT

SERVER_PORT=${SERVER_PORT:-25565}

# Max Players

echo ""
read -p "👥 Max Players (default 20): " MAX_PLAYERS

MAX_PLAYERS=${MAX_PLAYERS:-20}

# Level Seed

echo ""
read -p "🌱 Level Seed (leave blank for random): " LEVEL_SEED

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
        echo "⚠️ Invalid choice!"
        echo "Defaulting to false"
        HARDCORE=false
        ;;
esac

echo ""
read -p "🌈 Enter MOTD: " MOTD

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
    echo " IPv4 Server Minecraft: \$ip_address:\$SERVER_PORT"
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
