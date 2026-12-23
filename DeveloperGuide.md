# Developer guide

This guide is for people changing the scripts, web panel, tests, or project
documentation. For the user installation steps, see [README.md](README.md).

## Set up a local checkout

The local checks use Python 3 and Bash. No Python package installation is
needed. Clone the repository and run these commands from its root:

```bash
python3 -m unittest discover -s test -v
```

The suite creates temporary files and mocks server processes and plugin
requests; it does not contact Minecraft, Modrinth, or Playit services. The
embedded JavaScript syntax check runs when Node.js is available and is skipped
otherwise.

## Repository layout

- `Install.sh` installs Termux tools used by the project.
- `setup.sh` runs the all-in-one setup, installs Java and Ubuntu through
  `proot-distro`, and downloads the server scripts and panel installer.
- `server/vanilla_mc.sh`, `server/paper_mc.sh`, and `server/leaf_mc.sh` are
  standalone interactive server installers. Each fetches its server build and
  writes a `start.sh` and `server.properties` in the selected server folder.
- `server/Java_Runime.sh` switches the Java runtime used in Termux.
- `server/leaf_mc_legacy.sh` is an older Leaf installer retained for users who
  already rely on it.
- `bot-setup.sh` installs the separate Mineflayer bot.
- `Playit-gg/` contains the Playit setup scripts and guide.

The panel is split by responsibility:

- `panel/runtime.py` scans server folders and manages the Minecraft process.
- `panel/files.py` confines file operations to the selected server folder.
- `panel/plugins.py` searches Modrinth and installs or removes plugin JARs.
- `panel/http_api.py` handles browser requests and panel authentication.
- `panel/panel.py` starts the HTTP server; `panel/templates/index.html` is the
  browser interface.
- `test/` contains the offline test suite.

## Run and check the panel

From a checkout with a server folder at `$HOME/server`, start the panel with:

```bash
python3 -m panel
```

The default address is `http://127.0.0.1:8080`, which is available only on the
device running the panel. Set `PANEL_PORT` to change the port. To allow LAN
connections, set `PANEL_HOST=0.0.0.0` and `PANEL_PASSWORD` to a value with at
least 16 characters. The panel rejects LAN startup without that password.
LAN traffic uses HTTP, so document and test LAN behavior on a trusted private
network only.

The panel scans the Termux home folder for directories containing both
`server.jar` and `start.sh`. It runs the selected `start.sh` and provides
status, logs, file editing, server controls, and plugin management in the
browser.

## Run the checks

Run the complete offline suite:

```bash
python3 -m unittest discover -s test -v
```

It checks Bash syntax with `bash -n`, parses Python source, tests installer
validators and panel routes, and uses mocks for external processes and
downloads. To compile the panel modules separately, run:

```bash
python3 -m compileall -q panel
```

The GitHub Actions workflow runs the compile check and offline suite on pull
requests. It does not test on an Android device. Keep device smoke-test results
separate and include the device architecture, Android and Termux versions,
Java version, and Minecraft/server version.

## Change guidance

- Keep each server installer usable on its own. Users may download one script
  without downloading the other server installers.
- Validate values before using them in paths, generated shell scripts, or
  server properties.
- Keep tests offline and isolated from the user's Termux home.
- Update `README.md` for user-facing installation or configuration changes.
- Update `issues.md` when a listed issue is fixed or its status changes.
- Do not label a platform or version combination as tested without recording
  the environment and result in `docs/compatibility.md`.
