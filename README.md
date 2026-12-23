# 🌿 Minecraft Server Run on Android
Run Your Own Minecraft Java Server Directly on Android! 
A lightweight server management toolkit powered by Termux. 
| ✨ Features | 🔥 Tools |
|-----------------|----------------|
| 📱 Platform | Android devices with Termux |
| 🛠️ Installation | Automated installation scripts | 
| ☕ Java Runtime | See the compatibility notes |
| 📜 Paper Server | Compatibility notes |
| 🥱 Vanilla Server | Compatibility notes |
| 🌿 Leaf Server  | Compatibility notes |
| 🖥️ Web Panel | Browser-based server management |
| 📁 Panel | Install Plugins |
| 🤖 Mineflayer Bot | JavaScript-based Minecraft bot |
| ⚡ Optimization | 🌿 Leaf 📜 Paper |
| 🌐 Network Tunnel | Playit.gg integration |
| 🐧 Linux Support | Ubuntu & Termux |
| 🔧 Troubleshooting | Common issues and solutions |
|💬 Community Support | Telegram: @Sochamroun123 |

<div align="center">
  
[![🇰🇭Cambodia](https://img.shields.io/badge/🇰🇭-Cambodia-blue?style=for-the-badge)](https://github.com/Sochamroun/Minecraft-server-Run-on-Android/blob/f6bcb8f840125d0814ecc4d295cdef3a724f44e8/KHMER.md)

</div>

<img src="./assets/branding/ZinPromax.gif" width="100%" alt="ZinProMax">


<div align="center">

[![✅ Termux](https://img.shields.io/badge/🥱-Termux_Download_click_here-blue?style=for-the-badge)](https://github.com/Sochamroun/Termux-EasySetup/releases/download/App/termux.apk)
[![📁 Material_Files](https://img.shields.io/badge/📁-Material_Files_Download_click_here-blue?style=for-the-badge)](https://play.google.com/store/apps/details?id=me.zhanghai.android.files)

</div>

## 📋 Requirements
* Android device
* Termux
* Internet connection for installation and downloads
* Java version required by the Minecraft version you choose; see the
  [compatibility notes](docs/compatibility.md)
* Enough free storage and memory for your world and players

The Material Files app shown above is optional. You do not need it to install
or run a server.

See [the project structure guide](docs/project-structure.md) for the repository
layout, [server configuration notes](docs/server-configuration.md), and the
[tested platform and version notes](docs/compatibility.md).

## Install your first server

Follow these steps in order. The commands are for the **Termux** app on your
Android device.

### 1. Prepare Termux

Install and open Termux. Make sure your phone has internet access and keep
Termux open while setup runs. If Termux asks you to choose a package
repository, choose the main repository and confirm. If you have used Termux
before, run `cd ~` so the setup files are saved in your home folder.

### 2. Run the setup

Copy the command below into Termux and press **Enter**. On Android, tap and
hold in the terminal and choose **Paste** if needed.

```bash
curl -fsSL https://raw.githubusercontent.com/Sochamroun/Minecraft-server-Run-on-Android/c4ab521a080e2be1b2ad7c0d4d03698cf5c51f37/setup.sh | MINECRAFT_SERVER_REF=c4ab521a080e2be1b2ad7c0d4d03698cf5c51f37 bash
```

Setup installs the required tools and Java packages, downloads the server
installers, installs the web panel, and creates an Ubuntu environment. It may
take several minutes and use a large amount of mobile data. Let it finish
before entering another command.

### 3. Choose one server

When setup finishes, run **one** of these commands. Do not run all three.
Vanilla is the official unmodified server. Paper and Leaf support server
plugins; check the compatibility notes before choosing a Minecraft version.

```bash
bash ./paper_mc.sh
```

Or choose Vanilla:

```bash
bash ./vanilla_mc.sh
```

Or choose Leaf:

```bash
bash ./leaf_mc.sh
```

### 4. Answer the installer questions

- **Server folder:** choose a short name such as `my-world`.
- **Minecraft version:** enter the version you want. Check the
  [compatibility notes](docs/compatibility.md); combinations have not yet been
  verified on Android in this repository.
- **RAM and timezone:** press **Enter** to use the suggested defaults if you
  are unsure.
- **Online mode:** choose `2` for a normal server using licensed Minecraft
  accounts.

On the first run, Minecraft creates `eula.txt` and the installer stops. Read
the EULA linked in that file. If you agree, change `eula=false` to
`eula=true`, save the file, and run the installer again. The installer does
not accept it for you. Online mode also requires a valid `1` or `2` answer;
invalid answers are asked again.

### 5. Join your server

The installer shows the server address and port when it finishes. Connect from
Minecraft Java Edition on the same network. Keep Termux open while the server
is running. To start it later, use the shortcut named after your server folder;
for example:

```bash
bash "$HOME/my-world.sh"
```

If a step fails, see [Troubleshooting](#-troubleshooting) or ask for help in
the support section below.

## Optional: Web panel

The setup command above already installs the panel. To start it, run:

```bash
python3 "$HOME/.local/share/minecraft-server-panel/panel.py"
```

It is available on the Android device only by default. LAN access is optional;
it requires setting `PANEL_HOST=0.0.0.0` and a `PANEL_PASSWORD` of at least 16
characters. LAN traffic uses HTTP, so only enable it on a trusted private
network.

## Optional: Change Java runtime

The setup installs the Java packages used by the included selector. Only
change the Java version if your Minecraft/server version requires it:

```bash
bash ./Java_Runime.sh
```
---
## ⚡ Plugins 
```bash
curl -#LOC - https://github.com/Sochamroun/Minecraft-server-Run-on-Android/releases/download/File/plugins_26.3.zip && unzip -o plugins_26.3.zip && rm -rf plugins_26.3.zip
```

---
## 🌏 Playit-gg tunnel Minecraft server 
* Free tunnel tcp server to public

[![playit-gg](https://img.shields.io/badge/🎲-Playit_gg_Download-orange?style=for-the-badge)](https://playit.gg/download/linux)

## 🐧 Playit-gg on Ubuntu 
* vision v1.0.10

[![🥱Playit-gg](https://img.shields.io/badge/🥱-Playit_gg_Cick_here-blue?style=for-the-badge)](https://github.com/Sochamroun/Minecraft-server-Run-on-Android/tree/main/Playit-gg)

---

### Server Type Link Website Official 
[![🌿 Leaf](https://img.shields.io/badge/🌿-Leaf_Server_Download-green?style=for-the-badge)](https://www.leafmc.one/en/download/1.21.11)

[![📃 Paper](https://img.shields.io/badge/📃-Paper_Server_Download-yellow?style=for-the-badge)](https://fill-ui.papermc.io/projects/paper)

---
### Optional: Mineflayer bot

The bot is separate from the Minecraft server and is not needed to host a
world. Install it only if you want to connect a bot to a server:

```bash
curl -fsSL https://raw.githubusercontent.com/Sochamroun/Minecraft-server-Run-on-Android/c4ab521a080e2be1b2ad7c0d4d03698cf5c51f37/bot-setup.sh | bash
```
Press **Ctrl+C** to stop the bot.
---

## How to use Termux 
| Command line | Description |
|--------------|-------------|
| cd | select folder 📁 |
| ls | show All folder and file |
| nano |Edit file script |
| mkdir |create folder |
| cp | copy file rename |
| du -sh * | show size file= MB |
| ifconfig | show ip |
| CTRL+X and Y | Save and exit |
| CTRL+C | Stop script or close |
| CTRL+D | Exit Termux App| 
| pkg install | packages | 

---
## 🔧 Troubleshooting
| Problem	| Suggested Solution | 
|---------|--------------------|
| Java not found | Check Java installation and PATH |
| Server fails to start |	Check server.properties and console logs |
| Out of memory |	Adjust Java heap allocation |
| Cannot connect locally | Check Wi-Fi and server port |
| Tunnel not connecting |	Check Playit.gg configuration |
| Plugin errors | Verify Minecraft and plugin compatibility |
--- 
## 📞 Support & Community
* Need help or want to report a problem?
* Telegram: @Sochamroun123
* GitHub Issues: Report a Bug / Request a Feature
* Security reports: see [SECURITY.md](SECURITY.md)
## 📜 License
* This project is licensed under the Apache License 2.0.
* See LICENSE for details
---
## 🧪 Run project checks
From a project checkout, run the standard-library test suite with:
```bash
python3 -m unittest discover -s test -v
```

## Project structure
```text
assets/branding/   README and project artwork
docs/              setup and configuration guides
panel/             Python web panel, split by runtime, files, plugins and HTTP
  templates/       panel HTML, CSS and browser JavaScript
server/            Minecraft installers and Java runtime selector
test/              automated syntax, runtime and API checks
Playit-gg/         Playit setup scripts and guide
```

Install the complete panel package with `panel/install.sh`; do not download
`panel.py` by itself because it uses the sibling modules and template.

For project changes, see [CONTRIBUTING.md](CONTRIBUTING.md) and the
[developer guide](DeveloperGuide.md).

<div align="center">
  
[![Facebook](https://img.shields.io/badge/📍-Facebook-blue?style=for-the-badge)](https://www.facebook.com/share/18q25LzNnc/)
[![telegram](https://img.shields.io/badge/🌐-Telegram-blue?style=for-the-badge)](https://t.me/Sochamroun123)
[![support](https://img.shields.io/badge/☕-Support_Me-blue?style=for-the-badge)](https://github.com/Sochamroun/Minecraft-server-Run-on-Android/blob/2a008aec64d1201f5eb29e3f72c59a22de74cb67/Buy_my_coffee.png)

</div>
<div align="center">
    <p><b> Developed by Sochamroeun </b></p>
    <p><b>If this project helps you, please give it a Stars ⭐</b></p>
    <p><b>Last updated: 25-11-2026 </b></p>
</div>

![Banner](./assets/branding/banner.png)
