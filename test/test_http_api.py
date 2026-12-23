import base64
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from panel import http_api, runtime


class PanelApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.server_folder = self.home / "server"
        self.server_folder.mkdir()
        (self.server_folder / "server.jar").write_bytes(b"fixture")
        (self.server_folder / "start.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        (self.server_folder / "server.properties").write_text("motd=before\n", encoding="utf-8")
        self.old_home = runtime.HOME_DIR
        self.old_root = runtime.ROOT
        self.old_folder = runtime.folder
        self.old_script = runtime.script
        self.old_jar = runtime.jar
        self.old_proc = runtime.proc
        self.old_logs = runtime.logs
        runtime.HOME_DIR = self.home
        runtime.ROOT = self.server_folder
        runtime.folder = self.server_folder
        runtime.script = self.server_folder / "start.sh"
        runtime.jar = "server.jar"
        runtime.proc = None
        runtime.logs = []

    def tearDown(self):
        runtime.HOME_DIR = self.old_home
        runtime.ROOT = self.old_root
        runtime.folder = self.old_folder
        runtime.script = self.old_script
        runtime.jar = self.old_jar
        runtime.proc = self.old_proc
        runtime.logs = self.old_logs
        self.temp.cleanup()

    def request(self, method, path, payload=None, headers=None):
        class Harness:
            do_GET = http_api.Handler.do_GET
            do_POST = http_api.Handler.do_POST
            reply = http_api.Handler.reply
            auth = http_api.Handler.auth
            csrf_valid = http_api.Handler.csrf_valid

            def __init__(self):
                body = b"" if payload is None else json.dumps(payload).encode("utf-8")
                self.path = path
                self.rfile = io.BytesIO(body)
                self.headers = {"Content-Length": str(len(body)), **(headers or {})}
                self.wfile = io.BytesIO()
                self.status = None
                self.response_headers = {}

            def send_response(self, status):
                self.status = status

            def send_header(self, key, value):
                self.response_headers[key] = value

            def end_headers(self):
                pass

        harness = Harness()
        getattr(harness, "do_" + method.upper())()
        self.last_response_headers = harness.response_headers
        raw = harness.wfile.getvalue()
        content_type = harness.response_headers.get("Content-Type", "")
        result = json.loads(raw) if "application/json" in content_type else raw.decode("utf-8")
        return harness.status, result

    def test_home_and_read_endpoints(self):
        code, page = self.request("GET", "/")
        self.assertEqual(code, 200)
        self.assertIn('aria-live="polite"', page)
        self.assertIn("Minecraft command", page)
        self.assertRegex(page, r'href="(?:/|\./)?style\.css"')
        self.assertRegex(page, r'src="(?:/|\./)?app\.js"')

        code, css = self.request("GET", "/style.css")
        self.assertEqual(code, 200)
        self.assertEqual(self.last_response_headers.get("Content-Type"), "text/css; charset=utf-8")
        self.assertIn(".view.active", css)

        code, script = self.request("GET", "/app.js")
        self.assertEqual(code, 200)
        self.assertEqual(self.last_response_headers.get("Content-Type"), "application/javascript; charset=utf-8")
        self.assertIn("initialize();", script)
        for route in ("/api/status", "/api/logs", "/api/scan", "/api/files", "/api/browse", "/api/plugins/installed"):
            with self.subTest(route=route):
                code, payload = self.request("GET", route)
                self.assertEqual(code, 200, payload)
                self.assertIsInstance(payload, dict)

    def test_file_read_write_upload_and_delete(self):
        code, payload = self.request("GET", "/api/file?path=server.properties")
        self.assertEqual(code, 200)
        self.assertEqual(payload["content"], "motd=before\n")

        code, payload = self.request("POST", "/api/file", {"path": "server.properties", "content": "motd=after\n"})
        self.assertEqual(code, 200, payload)
        self.assertEqual((self.server_folder / "server.properties").read_text(encoding="utf-8"), "motd=after\n")

        upload = {"directory": "", "name": "uploaded.txt", "data": base64.b64encode(b"upload").decode("ascii")}
        code, _ = self.request("POST", "/api/upload", upload)
        self.assertEqual(code, 200)
        self.assertEqual((self.server_folder / "uploaded.txt").read_bytes(), b"upload")
        code, _ = self.request("POST", "/api/delete", {"path": "uploaded.txt"})
        self.assertEqual(code, 200)
        self.assertFalse((self.server_folder / "uploaded.txt").exists())

    def test_file_editor_rejects_binary_content(self):
        (self.server_folder / "binary.dat").write_bytes(b"prefix\x00suffix")
        code, error = self.request("GET", "/api/file?path=binary.dat")
        self.assertEqual(code, 415)
        self.assertIn("Binary files", error["error"])

    def test_plugin_search_versions_install_and_remove_routes(self):
        with patch.object(http_api.pm, "modrinth_get", return_value={"hits": [{
            "project_id": "project", "slug": "project", "title": "Plugin", "all_project_types": ["plugin"]
        }], "total_hits": 1}), patch.object(http_api.pm, "get_plugin_versions", return_value=[{"id": "v1"}]):
            code, results = self.request("GET", "/api/plugins/search?game_version=1.21.4&loader=paper")
            self.assertEqual(code, 200)
            self.assertEqual(results["hits"][0]["title"], "Plugin")
            code, versions = self.request("GET", "/api/plugins/versions?project=project&game_version=1.21.4")
            self.assertEqual(code, 200)
            self.assertEqual(versions["versions"][0]["id"], "v1")

        with patch.object(http_api.pm, "install_modrinth_plugin", return_value={"filename": "new.jar"}):
            code, result = self.request("POST", "/api/plugins/install", {"project": "project", "version_id": "v1"})
            self.assertEqual(code, 200)
            self.assertEqual(result["filename"], "new.jar")

        plugin_dir = self.server_folder / "plugins"
        plugin_dir.mkdir()
        (plugin_dir / "remove.jar").write_bytes(b"jar")
        with patch.object(http_api, "running", return_value=False):
            code, _ = self.request("POST", "/api/plugins/remove", {"name": "remove.jar"})
        self.assertEqual(code, 200)
        self.assertFalse((plugin_dir / "remove.jar").exists())

    def test_control_and_selection_routes(self):
        with patch.object(http_api, "start", return_value=(True, "Started")), \
             patch.object(http_api, "stop", return_value=(True, "Stopped")), \
             patch.object(http_api, "running", return_value=False):
            for route in ("/api/start", "/api/stop", "/api/force", "/api/restart"):
                with self.subTest(route=route):
                    code, result = self.request("POST", route, {})
                    self.assertEqual(code, 200, result)
                    self.assertIn("message", result)
            alternate = self.home / "alternate"
            alternate.mkdir()
            (alternate / "server.jar").touch()
            (alternate / "start.sh").touch()
            code, result = self.request("POST", "/api/select", {"path": str(alternate), "jar": "server.jar"})
            self.assertEqual(code, 200, result)
            self.assertEqual(runtime.folder, alternate)

    def test_rejects_offline_command_and_unknown_route(self):
        code, error = self.request("POST", "/api/command", {"command": "list"})
        self.assertEqual(code, 409)
        self.assertIn("offline", error["error"])
        code, error = self.request("GET", "/missing")
        self.assertEqual(code, 404)
        self.assertIn("Not found", error["error"])

    def test_panel_auth_requires_password_for_lan_and_authenticates_api(self):
        from unittest.mock import patch

        with patch.object(runtime, "HOST", "0.0.0.0"), patch.dict("os.environ", {"PANEL_PASSWORD": "a-secure-test-password"}):
            code, config = self.request("GET", "/api/auth/config")
            self.assertEqual(code, 200)
            self.assertTrue(config["required"])

            code, error = self.request("GET", "/api/status")
            self.assertEqual(code, 401)
            self.assertIn("authentication", error["error"].lower())

            code, login = self.request("POST", "/api/auth/login", {"password": "wrong"})
            self.assertEqual(code, 401)
            code, login = self.request("POST", "/api/auth/login", {"password": "a-secure-test-password"})
            self.assertEqual(code, 200, login)
            cookie = self.last_response_headers.get("Set-Cookie", "").split(";", 1)[0]
            self.assertTrue(cookie.startswith("panel_session="))

            code, _ = self.request("GET", "/api/status", headers={"Cookie": cookie})
            self.assertEqual(code, 200)
            code, error = self.request("POST", "/api/start", {}, headers={"Cookie": cookie})
            self.assertEqual(code, 403)
            self.assertIn("CSRF", error["error"])
            code, result = self.request("POST", "/api/stop", {}, headers={"Cookie": cookie, "X-CSRF-Token": login["csrf"]})
            self.assertEqual(code, 409)
            self.assertIn("already offline", result["message"])
            code, _ = self.request("POST", "/api/auth/logout", {}, headers={"Cookie": cookie, "X-CSRF-Token": login["csrf"]})
            self.assertEqual(code, 200)
            code, _ = self.request("GET", "/api/status")
            self.assertEqual(code, 401)

    def test_panel_refuses_unprotected_lan_configuration(self):
        with patch.object(runtime, "HOST", "0.0.0.0"), patch.dict("os.environ", {}, clear=True):
            with self.assertRaisesRegex(ValueError, "PANEL_PASSWORD"):
                runtime.validate_panel_config()


if __name__ == "__main__":
    unittest.main()
