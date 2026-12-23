# Project study and architecture review

Date: 2026-12-23
Repository: `Minecraft-server-Run-on-Android`
Review type: ECC-inspired plan, research, review, verify, document sequence. The ECC OpenCode specialist integration is not active in this Codex harness, so this is a direct repository review, not a claimed ECC-agent run.

## Project goal

The project aims to help Android users run Minecraft Java servers from Termux. It provides interactive installers for Vanilla, Paper, and Leaf; Java/runtime setup; a browser-based server control and configuration panel; an optional Mineflayer bot; and Playit.gg tunneling instructions.

## Architecture and current state

This is a script-first toolkit rather than a packaged application. The repository has no declared release process, CI, dependency lockfiles, automated test suite, or project-specific architecture documentation.

- Root shell scripts install Termux packages or download the project's scripts.
- `server/*_mc.sh` fetches server JARs, generates `start.sh` and server properties, then starts the first server run.
- `server/panel.py` is a single-file Python HTTP server with embedded HTML/CSS/JavaScript. It scans the Termux home directory, launches a selected server process, streams status/logs, edits files, and manages Modrinth plugins.
- `bot-setup.sh` installs Mineflayer and generates a chat bot plus a separate 20-client connection/load script.
- `Playit-gg/` downloads architecture-specific tunnel binaries and starts them.

The code has some good foundations: server folder selection is restricted to Termux home, path traversal and symlink escapes are checked in the panel's file browser, Modrinth downloads are host-allowlisted and size-limited, and SHA-512 is checked when the API provides it.

## Findings, ordered by priority

### Critical — web panel gives unauthenticated network users control of the Termux account

Evidence: `server/panel.py:9` binds to `0.0.0.0`; `server/panel.py:497-498` has an `auth()` stub that always succeeds; `server/panel.py:324+` says “Wi-Fi LAN” and “No password”; `server/panel.py:669-670` advertises the Wi-Fi URL. No request handler calls an authorization check.

Impact: a reachable user can invoke `/api/command` (`640-646`), execute the selected `start.sh` via `/api/start` (`623-624`), alter or delete server files (`564-605`), upload files (`575-590`), or install/remove plugins (`607-622`). This is effectively remote control of the Termux user's server files and processes. Browser-originated requests also have no CSRF defense.

Recommended fix: before further distributing the panel, bind to loopback by default and make LAN access an explicit opt-in. For LAN mode, require a per-run secret or other real authentication for every API route, protect state-changing actions against CSRF, and avoid exposing the panel to the public internet. Do not treat a hidden URL as access control.

### High — installation instructions execute mutable remote code directly

Evidence: the README pipes `Install.sh`, `setup.sh`, and `bot-setup.sh` from the moving `main` branch straight into `bash` (`README.md:45-48`, `105-106`, `148-150`). `setup.sh:3` repeats that pattern. `setup.sh:8-16` then downloads additional executable scripts from the moving branch.

Impact: users execute whatever content the branch serves at install time, with no opportunity to inspect it first and no pinned revision or integrity check.

Recommended fix: publish versioned releases and use a pinned commit or release asset; download, inspect, and verify scripts before execution. Add checksums/signatures and document how to validate them.

### High — “test.sh” is not a test and runs an interactive installer

Evidence: `server/test.sh` is a slightly modified copy of the Leaf installer flow, prompts for settings, downloads and starts a server, and accepts the EULA. It contains no assertions or isolated test setup. It is not byte-for-byte identical to `leaf_mc.sh`.

Impact: a user or CI invoking a file named as a test can modify their home directory, download/run a server, and block on prompts. There is no regression gate for the panel or installers.

Recommended fix: rename it to the correct installer or remove the duplicate; add actual non-destructive checks for shell syntax and panel behavior. Keep any integration test isolated and clearly opt-in.

### High — bot setup includes a 20-client load generator labelled “ddos Server”

Evidence: `bot-setup.sh:121-219` writes `npc.js`; when run, that generated script attempts connections to a hard-coded placeholder host, up to 20 Mineflayer clients, on a five-second stagger. `bot-setup.sh` itself does not run `npc.js`, and the setup script does not explain authorization or scope.

Impact: users may run a traffic-generating tool against a server they do not own or administer. The DDoS label is unsuitable for an open-source helper and the target placeholder makes intent unclear.

Recommended fix: remove this feature from the default setup. If legitimate load testing is needed, move it to a separate opt-in tool, name it a load test, require an explicit target and ownership confirmation, and provide clear caps, cancellation, and rate controls.

### High — installers silently accept the Minecraft EULA and default to offline authentication

Evidence: `server/paper_mc.sh`, `server/vanilla_mc.sh`, and `server/leaf_mc.sh` run a first server start, then change `eula=false` to `eula=true` automatically (Paper around lines 130-146; Leaf around 128-148; Vanilla around 97-113). Their invalid online-mode choice defaults to `false` (Paper around 155-174; Leaf around 155-174; Vanilla around 124-143).

Impact: the scripts accept a legal agreement without a clear user action and make the less secure offline mode the default. Offline mode can allow identity spoofing on reachable servers.

Recommended fix: stop after first run and ask the user to review and accept the EULA explicitly. Default `online-mode=true`; reject invalid input instead of silently choosing offline mode. Document offline mode's identity risks.

### Medium — panel process and file operations can race

Evidence: the server process state and selected folder are module globals; `ThreadingHTTPServer` handles concurrent requests; start/stop/select/plugin/file routes do not share a single operation lock. File saves use a predictable sibling `.panel-tmp` path (`panel.py:597-602`).

Impact: concurrent requests can race start/stop/select or plugin changes. Concurrent saves can overwrite each other's temporary file, and an attacker with the panel's existing access can exploit the same operations.

Recommended fix: after authentication is fixed, serialize process and folder-changing operations with a lock; use unique temporary files created securely in the target directory and atomic replacement; test simultaneous requests and error cleanup.

### Medium — installer input is not validated before use in paths and generated scripts

Evidence: server names are used in `mkdir`/`cd` paths without rejecting `..` or path separators (`vanilla_mc.sh:12-15`, `paper_mc.sh:18-21`, `leaf_mc.sh:18-21`). RAM and timezone values are inserted into generated `start.sh` files (`vanilla_mc.sh:60-92`, `paper_mc.sh:92-121`, `leaf_mc.sh:82-119`) and other answers are written to `server.properties`. The unquoted heredocs expand the answers while generating shell code; values such as RAM are emitted into an executable command line without validation.

Impact: malformed input can create invalid settings or paths. Crafted values can also alter the generated startup script when they are later interpreted by Bash. This is an input-validation issue in an interactive local installer, not a remotely reachable injection path.

Recommended fix: validate each field against a narrow format before using it; reject path separators and traversal in server names; quote/escape generated values correctly; build the startup script from fixed commands and validated arguments.

### Medium — documentation and supported-version claims are not reproducible

Evidence: README claims Vanilla, Paper, and Leaf support `1.12.x - 26.X` (`README.md:9-11`) without a compatibility matrix or validation. It lists Java 21 and 25 (`README.md:8, 42`) but lacks per-server version requirements. Instructions depend on mutable `main`, and the “Last updated” marker is manual.

Impact: users cannot tell which combinations work or reproduce a known-good setup; installation can fail as upstream APIs/releases change.

Recommended fix: document tested Android/Termux architectures, Java/server compatibility, and tested server versions. Pin or discover versions from upstream metadata, check API failures, and keep examples tied to a tagged release.

### Low — the panel is too concentrated in one source file and diagnostics are weak

Evidence: `server/panel.py` combines process control, filesystem operations, HTTP routing, Modrinth integration, and a large embedded UI in one file. `log_message()` discards HTTP logs (`494`) and several broad exception handlers return raw error strings.

Impact: changes are hard to review and test independently; request failures, abuse, and operational issues are hard to diagnose.

Recommended fix: split the panel into small modules (process, files, plugins, HTTP/UI), add structured request/error logging with secret redaction, and use bounded, specific error handling.

## Source verification pass

The issue claims above were checked directly against the current tracked source:

| Issue | Result | Source evidence / qualification |
|---|---|---|
| Panel has no auth and is LAN reachable | Verified | `panel.py:9, 497-498, 560-652, 673`; server binds `0.0.0.0`, auth stub returns `True`, sensitive routes are active. Kept as a separate lower-priority side-project issue per project context. |
| Mutable branch install instructions | Verified | README pipes `Install.sh`, `bot-setup.sh`, and `setup.sh` from `refs/heads/main` into Bash; setup then downloads scripts from `main`. The concern applies to code integrity/reviewability; it does not prove the current scripts are malicious. |
| `server/test.sh` is a test | Verified false | File is an interactive Leaf installer variant; no test assertions or harness are present. It is similar to, but not identical to, `leaf_mc.sh`. |
| Bot setup creates load-generation code | Verified with qualification | `bot-setup.sh` writes an `npc.js` that attempts 20 staggered connections if manually run; setup does not execute it. |
| EULA is auto-accepted | Verified | All three installers launch `./start.sh`, then change `eula=false` to `eula=true` without asking the user. |
| Offline mode is default on invalid input | Verified | All three installers set `ONLINE_MODE=false` in the invalid-choice branch. This happens only when the user enters an invalid response; option 1 also explicitly selects it. |
| Installer input/path handling | Verified, narrowed | Server names are used in paths without traversal validation; RAM and timezone are copied into generated shell scripts. This is local interactive input, not remote exposure. |
| Claimed version support is unsubstantiated | Verified as documentation gap | README lists broad ranges, but this repository contains no compatibility matrix or automated evidence for those ranges. The review does not claim every listed version fails. |
| Automated tests/CI are absent | Verified in tracked repo | `server/test.sh` is the only tracked filename matching `*test*`; no GitHub workflow or test/dependency configuration was found. |
| Panel concurrency/temp-file concerns | Verified as implementation facts | Threaded HTTP server shares process/folder globals; the module lock is used for logs, while operation handlers do not serialize those state changes. Save temp path is fixed. No runtime race was demonstrated. |

The source pass confirmed the main issue claims and tightened three descriptions: `test.sh` is not an exact duplicate, the load generator is written but not auto-run, and installer input risk is local rather than a remote attack surface. No source files were changed.

## What to fix, improve, remove, and add

### Fix first

1. Restrict panel network access and add real authentication plus CSRF protection.
2. Remove automatic EULA acceptance and make online authentication secure by default.
3. Stop piping unpinned branch content directly to a shell; publish a pinned, verifiable install path.
4. Validate and safely encode every installer value before generating scripts or properties.

### Improve next

1. Add a real test suite: pure logic tests for panel paths and API validation, mocked Modrinth tests, shell syntax checks, and isolated installer tests.
2. Add CI for syntax, Python checks, tests, and release artifact verification.
3. Make setup idempotent, fail fast on failed downloads/commands, verify downloaded artifacts, and print actionable errors.
4. Record supported Android/Termux/CPU/Java/server combinations and known limitations.
5. Refactor the panel into modules after locking down its API and adding tests.

### Remove or redesign

1. Remove the default-generated 20-client `npc.js` from bot setup; only reintroduce a scoped load-testing tool with safeguards.
2. Rename or replace `server/test.sh`; it must not present an installer as a test.
3. Remove duplicate setup logic and stale hard-coded version/binary assumptions where a maintained release manifest can be used.

### Add

1. `CONTRIBUTING.md` with supported environments, development setup, testing, and issue/PR expectations.
2. A release manifest or versioned install method with checksum/signature instructions.
3. An explicit security model for LAN panel access and server configuration defaults.
4. A tested compatibility matrix and troubleshooting entries tied to actual errors.

## Verification performed

- `python -m py_compile server/panel.py` — passed.
- `bash -n` across root, server, and Playit shell scripts — passed.
- No runtime tests were found. `server/test.sh` is an installer, not a test suite.
- Review was static; no Android/Termux device or live server behavior was exercised.
- No application files were changed as part of this study. The only artifact added is this report.

## Overall assessment

The project has a clear and useful goal, and a broad set of features for a personal Termux setup. Its main release blocker is the unauthenticated LAN panel, because it grants filesystem and process control to every reachable client. The install flow also needs a safer, pinned distribution path, explicit EULA handling, and tests before the project can be considered dependable for new users.
