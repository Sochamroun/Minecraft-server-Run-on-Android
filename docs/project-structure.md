# Project structure

This repository groups documentation and visual assets by purpose while keeping
the existing script locations available for the install commands in the README.

```text
.
├── assets/
│   └── branding/             # README and project artwork
├── docs/                     # setup and configuration guides
├── panel/                    # Python web panel
│   ├── templates/            # panel HTML, CSS and browser JavaScript
│   ├── files.py              # confined server-file operations
│   ├── http_api.py           # HTTP routes and response handling
│   ├── plugins.py            # Modrinth integration
│   ├── runtime.py            # Minecraft process and status handling
│   ├── panel.py              # panel launcher
│   └── install.sh            # downloads the complete runnable package
├── Playit-gg/                # Playit setup scripts and guide
├── server/                   # Minecraft installers, Java selector, older Leaf variant
├── test/                     # automated project checks and panel tests
├── Install.sh                # Termux package setup entry point
├── bot-setup.sh              # Mineflayer bot setup entry point
├── setup.sh                  # all-in-one setup entry point
└── README.md                 # overview and user-facing commands
```

Server scripts remain under `server/` because the documented raw GitHub URLs
download them directly. The standalone panel is split into runtime, file,
plugin, HTTP and template modules. `panel/install.sh` downloads the complete
panel package while keeping the launch command at
`$HOME/.local/share/minecraft-server-panel/panel.py`.

`server/leaf_mc_legacy.sh` is an older interactive Leaf installer variant; it
is not a test. Automated checks live under `test/` and avoid running setup
scripts that install packages, download server binaries or start Minecraft.

The detailed server configuration notes are in
[`server-configuration.md`](server-configuration.md).
