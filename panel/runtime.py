import ipaddress
import os
import re
import signal
import subprocess
import threading
import time
from pathlib import Path

HOME_DIR = Path.home().resolve()
ROOT = (HOME_DIR / "server").resolve()
HOST, PORT = os.environ.get("PANEL_HOST", "127.0.0.1"), int(os.environ.get("PANEL_PORT", "8080"))
lock = threading.RLock()
proc = None
started_at = None
folder, jar, script = ROOT, None, None
logs = []
players, max_players = None, None
online_names = set()
latest_log_position = 0
latest_log_path = None

def is_loopback_host(host=None):
    host = HOST if host is None else host
    if host.lower() == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False

def panel_password():
    return os.environ.get("PANEL_PASSWORD", "")

def auth_enabled():
    return bool(panel_password()) or not is_loopback_host()

def validate_panel_config():
    if HOST not in {"127.0.0.1", "localhost", "0.0.0.0"}:
        raise ValueError("PANEL_HOST must be 127.0.0.1, localhost, or 0.0.0.0.")
    password = panel_password()
    if not is_loopback_host() and len(password) < 16:
        raise ValueError("LAN access requires PANEL_PASSWORD with at least 16 characters.")
    return True

def addlog(s):
    with lock:
        logs.append(time.strftime("[%H:%M:%S] ") + str(s))
        del logs[:-800]

def valid_server_folder(p):
    return p.is_dir() and (p / "server.jar").is_file() and (p / "start.sh").is_file()

def scan():
    """Find only actual server folders under Termux home; never list dependency JARs."""
    found = []
    excluded = {".git", ".cache", "node_modules", "libraries", ".gradle", ".npm", ".minecraft_panel"}
    for current, dirs, files in os.walk(HOME_DIR):
        cur = Path(current)
        dirs[:] = [d for d in dirs if d not in excluded and not d.startswith(".")]
        if "server.jar" in files and "start.sh" in files:
            found.append({"path": str(cur.resolve()), "jars": ["server.jar"], "scripts": ["start.sh"]})
            dirs[:] = []
    return sorted(found, key=lambda x: (x["path"] != str(ROOT), x["path"]))

def select(path, jarname=None):
    global folder, jar, script, latest_log_path, latest_log_position, players, max_players, online_names
    p = Path(path).resolve()
    try: p.relative_to(HOME_DIR)
    except ValueError: raise ValueError("Choose a server folder inside " + str(HOME_DIR))
    if not valid_server_folder(p):
        raise ValueError("Selected folder must contain both server.jar and start.sh")
    if jarname and jarname != "server.jar": raise ValueError("Only server.jar is accepted")
    folder, jar, script = p, "server.jar", p / "start.sh"
    latest_log_path = p / "logs" / "latest.log"
    latest_log_position = 0
    players, max_players, online_names = None, None, set()
    addlog(f"Selected {folder} | server.jar | start.sh")

def update_latest_log():
    global latest_log_position, players, max_players, online_names
    lp = folder / "logs" / "latest.log"
    if not lp.is_file(): return
    try:
        size = lp.stat().st_size
        if size < latest_log_position: latest_log_position = 0
        with lp.open("r", encoding="utf-8", errors="ignore") as f:
            if latest_log_position:
                f.seek(latest_log_position)
            chunk = f.read()
            latest_log_position = f.tell()
        for line in chunk.splitlines():
            m = re.search(r"There are (\d+) of a max of (\d+) players online", line, re.I)
            if m: players, max_players = int(m.group(1)), int(m.group(2))
            elif re.search(r"There are no players online", line, re.I): players = 0
            m = re.search(r":\s*([A-Za-z0-9_]{1,16}) joined the game", line)
            if m:
                online_names.add(m.group(1))
                players = len(online_names)
            m = re.search(r":\s*([A-Za-z0-9_]{1,16}) left the game", line)
            if m:
                online_names.discard(m.group(1))
                players = len(online_names)
            # Most vanilla servers log the list response in the console/latest.log.
            m = re.search(r"There are (\d+) of a max of (\d+) players online:?(.*)", line, re.I)
            if m:
                players, max_players = int(m.group(1)), int(m.group(2))
                names = [x.strip() for x in m.group(3).split(",") if x.strip()]
                if names: online_names = set(names)
    except OSError:
        pass

def available_ram_mb():
    try:
        info = Path("/proc/meminfo").read_text(errors="ignore")
        m = re.search(r"^MemAvailable:\s+(\d+)\s+kB", info, re.M)
        return round(int(m.group(1)) / 1024) if m else None
    except OSError: return None

def running():
    return proc is not None and proc.poll() is None

def read_output(p):
    global players, max_players, online_names
    for raw in iter(p.stdout.readline, ""):
        if not raw: break
        line = raw.rstrip()
        m = re.search(r"There are\s+(\d+)\s+of a max of\s+(\d+)\s+players online", line, re.I)
        if m: players, max_players = int(m.group(1)), int(m.group(2))
        if re.search(r"There are no players online", line, re.I): players = 0
        m = re.search(r"There are (\d+) of a max of (\d+) players online:?(.*)", line, re.I)
        if m:
            players, max_players = int(m.group(1)), int(m.group(2))
            names = [x.strip() for x in m.group(3).split(",") if x.strip()]
            if names: online_names = set(names)
        addlog(line)
    addlog("Server output closed.")

def descendants(pid):
    found, todo = set(), [pid]
    while todo:
        parent = todo.pop()
        if parent in found: continue
        found.add(parent)
        try:
            for p in Path("/proc").iterdir():
                if not p.name.isdigit(): continue
                try:
                    s = (p / "status").read_text(errors="ignore")
                    m = re.search(r"^PPid:\s*(\d+)", s, re.M)
                    if m and int(m.group(1)) == parent: todo.append(int(p.name))
                except OSError: pass
        except OSError: pass
    return found

def java_pid():
    if not running(): return None
    for pid in descendants(proc.pid):
        try:
            cmd = Path(f"/proc/{pid}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="ignore")
            if "java" in cmd.lower() and (".jar" in cmd.lower() or "server" in cmd.lower()): return pid
        except OSError: pass
    return proc.pid

def ram(pid):
    if not pid: return None
    try:
        s = Path(f"/proc/{pid}/status").read_text(errors="ignore")
        m = re.search(r"^VmRSS:\s+(\d+)\s+kB", s, re.M)
        return round(int(m.group(1))/1024, 1) if m else None
    except OSError: return None

def heap():
    try:
        m = re.findall(r"-Xmx\s*([0-9]+[kKmMgGtT])", script.read_text(errors="ignore"))
        return m[-1].upper() if m else "Set by start.sh"
    except Exception: return "Unknown"

def start():
    global proc, started_at, players, max_players
    if running(): return False, "Server is already online."
    if not script or not script.is_file(): return False, "Select a folder containing start.sh first."
    try:
        child_env = os.environ.copy()
        child_env.pop("PANEL_PASSWORD", None)
        # Run the user's shell script, not a Java command assembled by the panel.
        proc = subprocess.Popen(["bash", str(script)], cwd=str(folder), stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                bufsize=1, start_new_session=True, env=child_env)
        started_at, players, max_players = time.time(), 0, 0
        addlog(f"Started {script} (PID {proc.pid})")
        threading.Thread(target=read_output, args=(proc,), daemon=True).start()
        return True, f"Started with PID {proc.pid}."
    except Exception as e: return False, str(e)

def stop(force=False):
    if not running(): return False, "Server is already offline."
    p = proc
    try:
        if force:
            os.killpg(p.pid, signal.SIGKILL)
            addlog("Force stop: SIGKILL sent.")
        else:
            try: p.stdin.write("stop\n"); p.stdin.flush()
            except Exception: pass
            addlog("Sent Minecraft command: stop")
            def wait_stop():
                try: p.wait(timeout=25); addlog("Server stopped.")
                except subprocess.TimeoutExpired:
                    try: os.killpg(p.pid, signal.SIGTERM); p.wait(timeout=5)
                    except Exception:
                        try: os.killpg(p.pid, signal.SIGKILL)
                        except Exception: pass
            threading.Thread(target=wait_stop, daemon=True).start()
        return True, "Force stop requested." if force else "Stop command sent."
    except Exception as e: return False, str(e)

def status():
    on = running()
    jp = java_pid() if on else None
    update_latest_log()
    return {"running": on, "state": "Online" if on else "Offline",
      "pid": proc.pid if on else None, "java_pid": jp,
      "uptime": int(time.time()-started_at) if on and started_at else 0,
      "players": players, "max_players": max_players, "ram": ram(jp),
      "free_ram": available_ram_mb(), "heap": heap(), "folder": str(folder), "jar": jar or "Not detected",
      "script": str(script) if script else "Not selected", "plugin_directory": str(_plugin_directory_path()), "folders": scan()}



def _plugin_directory_path():
    try:
        from .plugins import plugin_directory
    except ImportError:
        from plugins import plugin_directory
    return plugin_directory()
