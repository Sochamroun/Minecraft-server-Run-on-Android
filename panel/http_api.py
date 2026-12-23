import base64
import hmac
import json
import os
import re
import secrets
import shutil
import threading
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

try:
    from . import files as fs
    from . import plugins as pm
    from . import runtime as rt
except ImportError:
    import files as fs
    import plugins as pm
    import runtime as rt

if __package__:
    from .runtime import addlog, scan, select, valid_server_folder, status, running, start, stop
else:
    from runtime import addlog, scan, select, valid_server_folder, status, running, start, stop

PAGE = (Path(__file__).parent / "templates" / "index.html").read_text(encoding="utf-8")
STYLE = (Path(__file__).parent / "templates" / "style.css").read_text(encoding="utf-8")
SCRIPT = (Path(__file__).parent / "templates" / "app.js").read_text(encoding="utf-8")
AUTH_LOCK = threading.RLock()
AUTH_SESSIONS = {}
SESSION_SECONDS = 3600


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def reply(self, data, code=200, headers=None):
        b=json.dumps(data).encode(); self.send_response(code); self.send_header("Content-Type","application/json; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store")
        for name,value in (headers or {}).items(): self.send_header(name,value)
        self.end_headers(); self.wfile.write(b)
    def auth(self):
        if not rt.auth_enabled(): return True
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
            item = cookie.get("panel_session")
            token = item.value if item else ""
        except Exception: return False
        with AUTH_LOCK:
            session = AUTH_SESSIONS.get(token)
            if not session: return False
            expires, csrf = session
            if expires < time.time(): AUTH_SESSIONS.pop(token, None); return False
            AUTH_SESSIONS[token] = (time.time() + SESSION_SECONDS, csrf)
            return True
    def csrf_valid(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", "")); item = cookie.get("panel_session"); token = item.value if item else ""
        except Exception: return False
        with AUTH_LOCK:
            session = AUTH_SESSIONS.get(token)
            return bool(session and session[0] >= time.time() and hmac.compare_digest(session[1], self.headers.get("X-CSRF-Token", "")))
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/":
            b=PAGE.encode(); self.send_response(200); self.send_header("Content-Type","text/html; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b); return
        if path == "/style.css":
            b=STYLE.encode(); self.send_response(200); self.send_header("Content-Type","text/css; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(b); return
        if path == "/app.js":
            b=SCRIPT.encode(); self.send_response(200); self.send_header("Content-Type","application/javascript; charset=utf-8"); self.send_header("Content-Length",str(len(b))); self.send_header("Cache-Control","no-store"); self.end_headers(); self.wfile.write(b); return
        if path == "/api/auth/config": self.reply({"required":rt.auth_enabled()})
        elif path.startswith("/api/") and not self.auth(): self.reply({"error":"Authentication required."},401)
        elif path=="/api/browse":
            try:
                relative=parse_qs(urlparse(self.path).query).get("path",[""])[0]
                self.reply({"folder":str(rt.folder),"path":relative,"entries":fs.list_server_entries(relative)})
            except (OSError,ValueError) as e: self.reply({"error":str(e)},400)
        elif path=="/api/files":
            if not valid_server_folder(rt.folder): self.reply({"error":"Select a valid server folder first."},409); return
            self.reply({"folder":str(rt.folder),"files":fs.list_server_files()})
        elif path=="/api/file":
            try:
                relative=parse_qs(urlparse(self.path).query).get("path",[""])[0]
                target=fs.safe_selected_file(relative)
                if target.stat().st_size > 2 * 1024 * 1024: self.reply({"error":"File is larger than the 2 MB editor limit."},413); return
                content=target.read_bytes()
                if b"\0" in content: self.reply({"error":"Binary files cannot be edited in the text editor."},415); return
                self.reply({"path":target.relative_to(rt.folder).as_posix(),"content":content.decode("utf-8"),"size":len(content)})
            except UnicodeDecodeError: self.reply({"error":"This file is not valid UTF-8 text."},415)
            except (OSError, ValueError) as e: self.reply({"error":str(e)},400)
        elif path=="/api/plugins/search":
            try:
                if not valid_server_folder(rt.folder): raise ValueError("Select a valid server folder first.")
                query=parse_qs(urlparse(self.path).query).get("q",[""])[0].strip()[:100]
                loader=parse_qs(urlparse(self.path).query).get("loader",["paper"])[0]
                game_version=parse_qs(urlparse(self.path).query).get("game_version",[""])[0].strip()
                try: page=int(parse_qs(urlparse(self.path).query).get("page",["1"])[0])
                except (TypeError,ValueError): raise ValueError("Page must be a number from 1 to 1000.")
                if loader not in ("paper","spigot","bukkit","purpur"): raise ValueError("Unsupported loader.")
                if not re.fullmatch(r"[0-9]+\.[0-9]+(?:\.[0-9]+)?", game_version):
                    raise ValueError("Enter a valid Minecraft version, for example 1.21.4.")
                if page < 1 or page > 1000: raise ValueError("Page must be between 1 and 1000.")
                # Filter Modrinth projects by plugin type, server loader and Minecraft version.
                facets=json.dumps([["all_project_types:plugin"],["categories:"+loader],["versions:"+game_version]])
                limit=20; offset=(page-1)*limit
                params={"facets":facets,"limit":str(limit),"offset":str(offset),"index":"downloads"}
                if query: params["query"]=query
                result=pm.modrinth_get("/search",params)
                hits=[]
                for x in result.get("hits",[]):
                    types=x.get("all_project_types") or []
                    if "plugin" in types or x.get("project_type")=="plugin":
                        hits.append({"project_id":x.get("project_id"),"slug":x.get("slug"),"title":x.get("title"),"description":x.get("description"),"author":x.get("author"),"downloads":x.get("downloads"),"icon_url":x.get("icon_url")})
                self.reply({"hits":hits,"total_hits":int(result.get("total_hits",0)),"offset":offset,"page":page,"limit":limit})
            except Exception as e: self.reply({"error":str(e)},400)
        elif path=="/api/plugins/versions":
            try:
                q=parse_qs(urlparse(self.path).query)
                versions=pm.get_plugin_versions(q.get("project",[""])[0],q.get("loader",["paper"])[0],q.get("game_version",[""])[0].strip())
                self.reply({"versions":versions})
            except Exception as e: self.reply({"error":str(e)},400)
        elif path=="/api/plugins/installed":
            try: self.reply({"directory":str(pm.plugin_directory()),"plugins":pm.list_installed_plugins()})
            except Exception as e: self.reply({"error":str(e)},400)
        elif path=="/api/status": self.reply(status())
        elif path=="/api/logs":
            with rt.lock: self.reply({"logs":list(rt.logs)})
        elif path=="/api/scan": self.reply({"folders":scan()})
        else: self.reply({"error":"Not found"},404)
    def do_POST(self):
        try: data=json.loads(self.rfile.read(min(int(self.headers.get("Content-Length","0")),14 * 1024 * 1024)) or b"{}")
        except Exception: data={}
        path=urlparse(self.path).path
        if path == "/api/auth/login":
            password=data.get("password","") if isinstance(data,dict) else ""; expected=rt.panel_password()
            if not rt.auth_enabled(): self.reply({"error":"Authentication is not enabled."},409); return
            if not isinstance(password,str) or not expected or not hmac.compare_digest(password,expected): self.reply({"error":"Invalid password."},401); return
            token,csrf=secrets.token_urlsafe(32),secrets.token_urlsafe(32); now=time.time()
            with AUTH_LOCK:
                for old,value in list(AUTH_SESSIONS.items()):
                    if value[0]<now: AUTH_SESSIONS.pop(old,None)
                AUTH_SESSIONS[token]=(now+SESSION_SECONDS,csrf)
            self.reply({"ok":True,"csrf":csrf},headers={"Set-Cookie":f"panel_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={SESSION_SECONDS}"}); return
        if path.startswith("/api/") and rt.auth_enabled():
            if not self.auth(): self.reply({"error":"Authentication required."},401); return
            if not self.csrf_valid(): self.reply({"error":"CSRF token required or invalid."},403); return
        if path == "/api/auth/logout":
            try:
                cookie=SimpleCookie(self.headers.get("Cookie", "")); item=cookie.get("panel_session"); token=item.value if item else ""
            except Exception: token=""
            with AUTH_LOCK: AUTH_SESSIONS.pop(token,None)
            self.reply({"ok":True},headers={"Set-Cookie":"panel_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0"}); return
        if path=="/api/delete":
            try:
                target=fs.safe_selected_path(data.get("path"),True)
                if target==rt.folder.resolve(): raise ValueError("The selected server root cannot be deleted.")
                rel=target.relative_to(rt.folder.resolve()).as_posix()
                if target.is_dir(): shutil.rmtree(target)
                elif target.is_file(): target.unlink()
                else: raise ValueError("Unsupported filesystem entry.")
                addlog("Deleted from Configuration editor: "+rel)
                self.reply({"ok":True,"message":"Deleted "+rel})
            except (OSError,ValueError) as e: self.reply({"error":str(e)},400)
        elif path=="/api/upload":
            try:
                name=data.get("name"); encoded=data.get("data"); relative=data.get("directory","")
                if not isinstance(name,str) or not name or name in (".","..") or Path(name).name!=name or "/" in name or "\\" in name or name.startswith("."):
                    raise ValueError("Invalid upload filename.")
                if not isinstance(encoded,str): raise ValueError("No upload data received.")
                target_dir=fs.safe_selected_path(relative,True)
                if not target_dir.is_dir(): raise ValueError("Upload destination is not a folder.")
                target=target_dir/name
                if target.exists() or target.is_symlink(): raise ValueError("A file or folder with that name already exists; rename it before uploading.")
                raw=base64.b64decode(encoded,validate=True)
                if len(raw)>10*1024*1024: raise ValueError("Upload limit is 10 MB per file.")
                target.write_bytes(raw)
                addlog("Uploaded into Configuration editor: "+target.relative_to(rt.folder).as_posix())
                self.reply({"ok":True,"message":"Uploaded "+target.relative_to(rt.folder).as_posix()})
            except (OSError,ValueError) as e: self.reply({"error":str(e)},400)
        elif path=="/api/file":
            try:
                relative=data.get("path")
                content=data.get("content")
                if not isinstance(content,str): self.reply({"error":"File content must be text."},400); return
                if len(content.encode("utf-8")) > 2 * 1024 * 1024: self.reply({"error":"File exceeds the 2 MB editor limit."},413); return
                target=fs.safe_selected_file(relative)
                mode=target.stat().st_mode
                temp=target.with_name(target.name+".panel-tmp")
                temp.write_text(content,encoding="utf-8",newline="")
                os.chmod(temp,mode)
                os.replace(temp,target)
                addlog("Edited file from Configuration editor: "+target.relative_to(rt.folder).as_posix())
                self.reply({"ok":True,"message":"Saved "+target.relative_to(rt.folder).as_posix()})
            except (OSError, ValueError) as e:
                self.reply({"error":str(e)},400)
        elif path=="/api/plugins/install":
            try:
                result=pm.install_modrinth_plugin(data.get("project",""),data.get("version_id",""),bool(data.get("replace",False)))
                self.reply({"ok":True,**result})
            except Exception as e: self.reply({"error":str(e)},400)
        elif path=="/api/plugins/remove":
            try:
                if running(): raise ValueError("Stop the Minecraft server before removing plugins.")
                name=data.get("name","")
                if not isinstance(name,str) or Path(name).name!=name or not name.lower().endswith(".jar"):
                    raise ValueError("Invalid plugin filename.")
                target=pm.plugin_directory()/name
                if target.is_symlink() or not target.is_file(): raise ValueError("Plugin file not found.")
                target.unlink(); addlog("Removed plugin: "+name)
                self.reply({"ok":True,"message":"Removed "+name})
            except Exception as e: self.reply({"error":str(e)},400)
        elif path=="/api/start":
            ok,msg=start(); self.reply({"ok":ok,"message":msg},200 if ok else 409)
        elif path=="/api/stop":
            ok,msg=stop(); self.reply({"ok":ok,"message":msg},200 if ok else 409)
        elif path=="/api/force":
            ok,msg=stop(True); self.reply({"ok":ok,"message":msg},200 if ok else 409)
        elif path=="/api/restart":
            if running():
                stop(False)
                def later():
                    end=time.time()+35
                    while running() and time.time()<end: time.sleep(.5)
                    if not running(): start()
                    else: addlog("Restart cancelled: server did not stop in time.")
                threading.Thread(target=later,daemon=True).start(); self.reply({"ok":True,"message":"Restart queued."})
            else:
                ok,msg=start(); self.reply({"ok":ok,"message":msg},200 if ok else 409)
        elif path=="/api/command":
            cmd=str(data.get("command","")).strip()
            if not cmd or "\n" in cmd or "\r" in cmd: self.reply({"error":"Enter one command."},400)
            elif not running(): self.reply({"error":"Server is offline."},409)
            else:
                try: rt.proc.stdin.write(cmd+"\n"); rt.proc.stdin.flush(); addlog("> "+cmd); self.reply({"ok":True,"message":"Command sent."})
                except Exception as e: self.reply({"error":str(e)},500)
        elif path=="/api/select":
            if running(): self.reply({"error":"Stop server before changing folder."},409)
            else:
                try: select(str(data.get("path","")),str(data.get("jar","")) or None); self.reply({"ok":True,"message":"Selected "+str(rt.folder)})
                except Exception as e: self.reply({"error":str(e)},400)
        else: self.reply({"error":"Not found"},404)
