# Contributing

Thanks for taking the time to improve the project. Before changing code, read
the [developer guide](DeveloperGuide.md) for the repository layout and local
checks.

## Before opening a pull request

Use Python 3 and Bash. The automated checks need no Python packages or live
Minecraft services. From the repository root, run:

```bash
python3 -m unittest discover -s test -v
```

The suite checks shell and Python syntax, installer input validation, and panel
behavior. It uses temporary files and mocked services; it does not download
server JARs or start Minecraft. If you test a change on Android or Termux, note
the device architecture, Android and Termux versions, Java version, and
Minecraft/server version in the pull request.

## Keep changes reviewable

- Explain what changes for users and include any setup or configuration steps.
- Add or update offline tests for bug fixes, validation changes, and panel
  behavior.
- Keep each server installer self-contained. Users can download one installer
  without downloading the other server scripts.
- Keep generated files, credentials, and private server data out of commits.
- Say which entry point is affected: `Install.sh`, `setup.sh`, a script under
  `server/`, `panel/install.sh`, or `bot-setup.sh`.
- `server/leaf_mc_legacy.sh` is an older interactive installer. It is not a
  test command.

## Report bugs

Use the GitHub issue tracker for ordinary bugs. Include the command you ran,
the error text, and the relevant Android, Termux, Java, and server versions.
Remove passwords, tokens, and private server details before posting.

For security problems, follow [SECURITY.md](SECURITY.md) and avoid posting
exploitable details in a public issue.
