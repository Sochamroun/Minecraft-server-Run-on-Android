import hashlib
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from panel import files, panel as launcher, plugins, runtime


class PanelFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.home = Path(self.temp.name)
        self.server = self.home / "server"
        self.server.mkdir()
        (self.server / "server.jar").write_bytes(b"fixture")
        (self.server / "start.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        self.old = {name: getattr(runtime, name) for name in (
            "HOME_DIR", "ROOT", "folder", "jar", "script", "proc", "started_at",
            "logs", "players", "max_players", "online_names", "latest_log_position",
            "latest_log_path",
        )}
        runtime.HOME_DIR = self.home
        runtime.ROOT = self.server
        runtime.folder = self.server
        runtime.jar = "server.jar"
        runtime.script = self.server / "start.sh"
        runtime.proc = None
        runtime.started_at = None
        runtime.logs = []
        runtime.players = None
        runtime.max_players = None
        runtime.online_names = set()
        runtime.latest_log_position = 0
        runtime.latest_log_path = None

    def tearDown(self):
        for name, value in self.old.items():
            setattr(runtime, name, value)
        self.temp.cleanup()


class RuntimeTests(PanelFixture):
    def test_scan_and_select_valid_server(self):
        found = runtime.scan()
        self.assertEqual([item["path"] for item in found], [str(self.server)])
        runtime.select(str(self.server))
        self.assertEqual(runtime.folder, self.server)
        self.assertEqual(runtime.jar, "server.jar")
        self.assertEqual(runtime.script, self.server / "start.sh")

    def test_select_rejects_server_outside_termux_home(self):
        outside = self.home.parent / (self.home.name + "-outside")
        outside.mkdir()
        try:
            (outside / "server.jar").touch()
            (outside / "start.sh").touch()
            with self.assertRaisesRegex(ValueError, "inside"):
                runtime.select(str(outside))
        finally:
            for item in outside.iterdir():
                item.unlink()
            outside.rmdir()

    def test_latest_log_updates_player_count_incrementally(self):
        log_dir = self.server / "logs"
        log_dir.mkdir()
        log = log_dir / "latest.log"
        log.write_text("[Server thread/INFO]: There are 2 of a max of 20 players online: Alex, Steve\n", encoding="utf-8")
        runtime.update_latest_log()
        self.assertEqual((runtime.players, runtime.max_players), (2, 20))
        log.write_text(log.read_text(encoding="utf-8") + "[Server thread/INFO]: Alex left the game\n", encoding="utf-8")
        runtime.update_latest_log()
        self.assertEqual(runtime.players, 1)

    def test_start_uses_selected_script_and_reports_duplicate_start(self):
        fake = Mock(pid=123, stdout=io.StringIO(""))
        fake.poll.side_effect = [None, None]
        with patch.dict("os.environ", {"PANEL_PASSWORD":"test-panel-secret"}), \
             patch.object(runtime.subprocess, "Popen", return_value=fake) as popen, \
             patch.object(runtime.threading, "Thread") as thread:
            ok, message = runtime.start()
            self.assertTrue(ok)
            self.assertIn("123", message)
            self.assertEqual(popen.call_args.args[0], ["bash", str(self.server / "start.sh")])
            self.assertEqual(popen.call_args.kwargs["cwd"], str(self.server))
            self.assertNotIn("PANEL_PASSWORD", popen.call_args.kwargs["env"])
            thread.return_value.start.assert_called_once()
            ok, message = runtime.start()
            self.assertFalse(ok)
            self.assertIn("already online", message)

    def test_force_stop_sends_sigkill_to_server_process_group(self):
        process = Mock(pid=456)
        process.poll.return_value = None
        runtime.proc = process
        with patch.object(runtime.os, "killpg") as killpg:
            ok, message = runtime.stop(force=True)
        self.assertTrue(ok)
        self.assertIn("Force stop", message)
        killpg.assert_called_once_with(456, runtime.signal.SIGKILL)

    def test_graceful_stop_writes_stop_command(self):
        process = Mock(pid=456)
        process.poll.return_value = None
        process.stdin = io.StringIO()
        runtime.proc = process
        with patch.object(runtime.threading, "Thread") as thread:
            ok, message = runtime.stop()
        self.assertTrue(ok)
        self.assertIn("Stop command", message)
        self.assertEqual(process.stdin.getvalue(), "stop\n")
        thread.return_value.start.assert_called_once()

    def test_launcher_wires_http_server_without_binding_in_test(self):
        server = Mock()
        output = io.StringIO()
        with patch.object(launcher, "ThreadingHTTPServer", return_value=server) as make_server, \
             patch.object(launcher, "wifi_ip", return_value="127.0.0.1"), \
             patch.object(runtime, "select") as select:
            with redirect_stdout(output):
                launcher.main()
        select.assert_called_once_with(str(runtime.ROOT))
        make_server.assert_called_once_with((runtime.HOST, runtime.PORT), launcher.Handler)
        server.serve_forever.assert_called_once()
        self.assertIn("Local URL", output.getvalue())

    def test_status_reports_offline_server_and_folder(self):
        snapshot = runtime.status()
        self.assertFalse(snapshot["running"])
        self.assertEqual(snapshot["state"], "Offline")
        self.assertEqual(snapshot["folder"], str(self.server))
        self.assertEqual(Path(snapshot["plugin_directory"]).name, "plugins")


class ServerFileTests(PanelFixture):
    def test_list_and_read_files_inside_selected_folder(self):
        (self.server / "server.properties").write_text("motd=hello\n", encoding="utf-8")
        (self.server / "plugins").mkdir()
        entries = files.list_server_entries("")
        self.assertEqual([entry["name"] for entry in entries], ["plugins", "server.jar", "server.properties", "start.sh"])
        self.assertEqual(files.safe_selected_file("server.properties").read_text(encoding="utf-8"), "motd=hello\n")

    def test_reject_path_traversal_and_symlink_escape(self):
        outside = self.home / "outside.txt"
        outside.write_text("secret", encoding="utf-8")
        with self.assertRaises(ValueError):
            files.safe_selected_path("../outside.txt")
        link = self.server / "escape.txt"
        link.symlink_to(outside)
        with self.assertRaises((ValueError, OSError)):
            files.safe_selected_file("escape.txt")

    def test_rejects_symlink_that_points_inside_server_folder(self):
        target = self.server / "real.txt"
        target.write_text("text", encoding="utf-8")
        (self.server / "alias.txt").symlink_to(target)
        with self.assertRaisesRegex(ValueError, "Symbolic links"):
            files.safe_selected_file("alias.txt")

    def test_directory_listing_omits_symlinks(self):
        outside = self.home / "outside.txt"
        outside.touch()
        (self.server / "escape.txt").symlink_to(outside)
        self.assertNotIn("escape.txt", [entry["name"] for entry in files.list_server_entries("")])


class PluginTests(PanelFixture):
    def test_installed_plugin_listing_filters_non_jars_and_symlinks(self):
        plugin_dir = self.server / "plugins"
        plugin_dir.mkdir()
        (plugin_dir / "okay.jar").write_bytes(b"jar")
        (plugin_dir / "notes.txt").write_text("no", encoding="utf-8")
        (plugin_dir / "link.jar").symlink_to(plugin_dir / "okay.jar")
        self.assertEqual([item["name"] for item in plugins.list_installed_plugins()], ["okay.jar"])

    def test_plugin_directory_rejects_a_symlink(self):
        outside = self.home / "external-plugins"
        outside.mkdir()
        (self.server / "plugins").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "symbolic link"):
            plugins.plugin_directory()

    def test_get_plugin_versions_filters_non_jar_and_rejects_bad_project(self):
        payload = [{"id": "v1", "version_number": "1.0", "files": [
            {"primary": True, "filename": "plugin.jar"},
            {"primary": False, "filename": "notes.txt"},
        ]}]
        with patch.object(plugins, "modrinth_get", return_value=payload) as request:
            versions = plugins.get_plugin_versions("plugin", game_version="1.21.4")
        self.assertEqual([item["filename"] for item in versions], ["plugin.jar"])
        request.assert_called_once()
        with self.assertRaisesRegex(ValueError, "project ID"):
            plugins.get_plugin_versions("bad project")

    def test_plugin_install_verifies_hash_before_replacing_target(self):
        content = b"test plugin jar"
        metadata = {"project_id": "project", "version_number": "1.0", "files": [{
            "primary": True,
            "filename": "plugin.jar",
            "url": "https://cdn.modrinth.com/data/plugin.jar",
            "hashes": {"sha512": hashlib.sha512(content).hexdigest()},
        }]}
        response = io.BytesIO(content)
        with patch.object(plugins, "modrinth_get", return_value=metadata), \
             patch.object(plugins.urllib.request, "urlopen", return_value=response):
            result = plugins.install_modrinth_plugin("project", "version")
        self.assertEqual(result["filename"], "plugin.jar")
        self.assertEqual((self.server / "plugins/plugin.jar").read_bytes(), content)


if __name__ == "__main__":
    unittest.main()
