# Test suite

Run all local checks from the repository root:

```bash
python3 -m unittest discover -s test -v
```

The suite checks shell and Python syntax, the panel and generated Mineflayer JavaScript,
panel runtime behavior, authentication and CSRF, file operations, plugin
handling, installer input validation, and HTTP routes. It uses temporary
folders and mocks external plugin downloads and Minecraft processes. It does
not install packages, contact Modrinth, download server binaries, or start a
real Minecraft server. The Termux/Android installation flow still needs a
manual smoke test on a supported device. Pushes to `main` and pull requests run these offline checks
through `.github/workflows/tests.yml`.
