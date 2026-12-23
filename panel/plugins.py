import hashlib
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

try:
    from . import runtime as rt
except ImportError:
    import runtime as rt


MODRINTH_API = "https://api.modrinth.com/v2"
MODRINTH_UA = "TermuxMinecraftPanel/1.0 (local server plugin manager)"


def modrinth_get(path, params=None):
    url = MODRINTH_API + path
    if params:
        url += "?" + urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": MODRINTH_UA, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=25) as response:
            raw = response.read(8 * 1024 * 1024 + 1)
            if len(raw) > 8 * 1024 * 1024:
                raise ValueError("Modrinth response is too large.")
            return json.loads(raw.decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise ValueError("Modrinth API error: HTTP " + str(e.code))
    except (urllib.error.URLError, TimeoutError) as e:
        raise ValueError("Cannot connect to Modrinth: " + str(e))


def plugin_directory():
    """The plugins folder always follows the currently selected server."""
    plugin_path = rt.folder / "plugins"
    if plugin_path.is_symlink():
        raise ValueError("The plugins directory cannot be a symbolic link.")
    target = plugin_path.resolve()
    try:
        target.relative_to(rt.folder.resolve())
    except ValueError:
        raise ValueError("Invalid plugins directory.")
    return target


def list_installed_plugins():
    target = plugin_directory()
    if not target.is_dir():
        return []
    return sorted([{"name": x.name, "size": x.stat().st_size} for x in target.iterdir()
                   if x.is_file() and not x.is_symlink() and x.suffix.lower() == ".jar"],
                  key=lambda x: x["name"].lower())


def get_plugin_versions(project, loader="paper", game_version=""):
    if not re.fullmatch(r"[A-Za-z0-9_-]{2,64}", str(project)):
        raise ValueError("Invalid Modrinth project ID/slug.")
    if loader not in ("paper", "spigot", "bukkit", "purpur"):
        raise ValueError("Unsupported plugin loader.")
    api_loader = "paper" if loader == "purpur" else loader
    params = {"loaders": json.dumps([api_loader])}
    if game_version:
        if not re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", game_version):
            raise ValueError("Invalid Minecraft version.")
        params["game_versions"] = json.dumps([game_version])
    versions = modrinth_get("/project/" + quote(project, safe="") + "/version", params)
    result = []
    for v in versions:
        files = v.get("files") or []
        primary = next((f for f in files if f.get("primary")), files[0] if files else None)
        if not primary or not str(primary.get("filename", "")).lower().endswith(".jar"):
            continue
        result.append({"id": v.get("id"), "version": v.get("version_number"),
                       "game_versions": v.get("game_versions", []), "loaders": v.get("loaders", []),
                       "version_type": v.get("version_type", "release"), "filename": primary.get("filename")})
    return result


def install_modrinth_plugin(project, version_id, replace_existing=False):
    if rt.running():
        raise ValueError("Stop the Minecraft server before installing plugins.")
    if not rt.valid_server_folder(rt.folder):
        raise ValueError("Select a valid server folder first.")
    if not re.fullmatch(r"[A-Za-z0-9_-]{2,64}", str(project)) or not re.fullmatch(r"[A-Za-z0-9_-]{2,64}", str(version_id)):
        raise ValueError("Invalid project or version ID.")
    version = modrinth_get("/version/" + quote(version_id, safe=""))
    if version.get("project_id") != project:
        raise ValueError("This version does not belong to the selected project.")
    files = version.get("files") or []
    file_info = next((f for f in files if f.get("primary")), files[0] if files else None)
    if not file_info:
        raise ValueError("This version has no downloadable file.")
    filename = Path(str(file_info.get("filename", ""))).name
    if not filename.lower().endswith(".jar") or filename in ("", ".", ".."):
        raise ValueError("Modrinth did not provide a valid JAR filename.")
    url = str(file_info.get("url", ""))
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ("cdn.modrinth.com", "cdn-raw.modrinth.com"):
        raise ValueError("Refusing an untrusted download URL.")
    target_dir = plugin_directory()
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / filename
    if target.is_symlink() or (target.exists() and not target.is_file()):
        raise ValueError("The target path is not a regular plugin file.")
    if target.exists() and not replace_existing:
        raise ValueError("A file named " + filename + " already exists. Confirm replacement to update it.")
    req = urllib.request.Request(url, headers={"User-Agent": MODRINTH_UA})
    temp = target.with_name(target.name + ".download")
    digest = hashlib.sha512()
    total = 0
    try:
        with urllib.request.urlopen(req, timeout=45) as response, temp.open("wb") as out:
            while True:
                chunk = response.read(256 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > 100 * 1024 * 1024:
                    raise ValueError("Plugin file exceeds the 100 MB safety limit.")
                digest.update(chunk)
                out.write(chunk)
        expected = (file_info.get("hashes") or {}).get("sha512")
        if expected and digest.hexdigest().lower() != expected.lower():
            raise ValueError("SHA-512 verification failed; file was not installed.")
        if total == 0:
            raise ValueError("Downloaded file is empty.")
        os.replace(temp, target)
    except Exception:
        try: temp.unlink()
        except OSError: pass
        raise
    rt.addlog("Installed Modrinth plugin: " + filename + " (" + str(version.get("version_number", "unknown")) + ")")
    return {"filename": filename, "size": total, "directory": str(target_dir), "version": version.get("version_number")}
