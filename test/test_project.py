import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ProjectSmokeTests(unittest.TestCase):
    def test_shell_scripts_parse_without_running(self):
        scripts = sorted(path for path in ROOT.rglob("*.sh") if ".git" not in path.parts)
        self.assertTrue(scripts)
        for script in scripts:
            with self.subTest(script=script.relative_to(ROOT)):
                result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_python_sources_parse(self):
        import ast

        sources = sorted(path for path in ROOT.rglob("*.py") if ".git" not in path.parts)
        self.assertTrue(sources)
        for source in sources:
            with self.subTest(source=source.relative_to(ROOT)):
                ast.parse(source.read_text(encoding="utf-8"), filename=str(source))

    def test_panel_installer_contains_all_runtime_files(self):
        installer = (ROOT / "panel/install.sh").read_text(encoding="utf-8")
        expected = [
            "__init__.py", "__main__.py", "panel.py", "runtime.py", "files.py",
            "plugins.py", "http_api.py", "templates/index.html", "templates/style.css", "templates/app.js",
        ]
        for relative in expected:
            with self.subTest(file=relative):
                self.assertTrue((ROOT / "panel" / relative).is_file())
                self.assertIn(relative, installer)

    def test_installers_use_original_project_and_allow_fork_override(self):
        setup = (ROOT / "setup.sh").read_text(encoding="utf-8")
        installer = (ROOT / "panel/install.sh").read_text(encoding="utf-8")
        for source in (setup, installer):
            self.assertIn("Sochamroun/Minecraft-server-Run-on-Android", source)
            self.assertIn("MINECRAFT_SERVER_REPOSITORY", source)
            self.assertIn("MINECRAFT_SERVER_REF", source)

    def test_readme_documents_package_install_and_test_command(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("panel/install.sh", readme)
        self.assertIn("python3 -m unittest discover -s test -v", readme)
        self.assertIn("Project structure", readme)

    def test_ci_and_install_failure_guidance_are_present(self):
        workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
        setup = (ROOT / "setup.sh").read_text(encoding="utf-8")
        installer = (ROOT / "Install.sh").read_text(encoding="utf-8")
        self.assertIn("pull_request:", workflow)
        self.assertIn("python -m compileall -q panel", workflow)
        self.assertIn("python -m unittest discover -s test -v", workflow)
        self.assertIn("--fail", setup)
        self.assertIn("fail \"", setup)
        self.assertIn("set -Eeuo pipefail", installer)

    def test_panel_defaults_to_loopback_and_documents_lan_password(self):
        runtime_source = (ROOT / "panel/runtime.py").read_text(encoding="utf-8")
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn('os.environ.get("PANEL_HOST", "127.0.0.1")', runtime_source)
        self.assertIn("PANEL_PASSWORD", readme)
        self.assertIn("at least 16 characters", runtime_source)

    def test_panel_ui_has_labels_status_feedback_and_force_stop_confirmation(self):
        page = (ROOT / "panel/templates/index.html").read_text(encoding="utf-8")
        style = (ROOT / "panel/templates/style.css").read_text(encoding="utf-8")
        app = (ROOT / "panel/templates/app.js").read_text(encoding="utf-8")
        for control in ("cmd", "pluginquery", "pluginloader", "pluginmcversion"):
            with self.subTest(control=control):
                self.assertIn(f'for="{control}"', page)
        self.assertIn('role="status" aria-live="polite"', page)
        self.assertIn('aria-pressed="true"', page)
        self.assertIn("[hidden]", style)
        self.assertIn("display: none !important", style)
        self.assertIn("This sends SIGKILL and may interrupt server writes.", app)
        self.assertIn("setAttribute('aria-pressed'", app)
        self.assertIn('aria-labelledby="navplugins"', page)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_panel_javascript_parses(self):
        script = ROOT / "panel/templates/app.js"
        result = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_embedded_mineflayer_javascript_parses(self):
        setup = (ROOT / "bot-setup.sh").read_text(encoding="utf-8")
        blocks = re.findall(r"cat > ~/mcbot/[^\n]+<< 'EOF'\n(.*?)\nEOF", setup, flags=re.S)
        self.assertEqual(len(blocks), 1)
        self.assertNotIn("npc.js", setup)
        with tempfile.TemporaryDirectory() as tmp:
            for index, source in enumerate(blocks):
                script = Path(tmp) / f"generated-{index}.js"
                script.write_text(source, encoding="utf-8")
                with self.subTest(script=script.name):
                    result = subprocess.run(["node", "--check", str(script)], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_legacy_leaf_installer_is_not_named_as_a_test(self):
        self.assertTrue((ROOT / "server/leaf_mc_legacy.sh").is_file())
        self.assertFalse((ROOT / "server/test.sh").exists())

    def test_server_installer_validators_reject_bad_values(self):
        for name in ("vanilla_mc.sh", "paper_mc.sh", "leaf_mc.sh"):
            source = (ROOT / "server" / name).read_text(encoding="utf-8")
            functions = "\n".join(re.findall(
                r"(?ms)^(?:valid_server_name|valid_ram|valid_timezone|valid_property_text|valid_integer)\(\) \{.*?^\}", source
            ))
            with self.subTest(installer=name):
                self.assertEqual(len(re.findall(r"(?m)^valid_\w+\(\) \{", functions)), 5)
                for value in ("survival-1", "_bad", "../outside", "a/b", "x;touch /tmp/nope"):
                    result = subprocess.run(["bash", "-c", functions + '\nvalid_server_name "$1"', "test", value])
                    self.assertEqual(result.returncode == 0, value == "survival-1", value)
                for value, accepted in (("2048M", True), ("2G", True), ("128M", False), ("65G", False), ("$(touch /tmp/nope)", False)):
                    result = subprocess.run(["bash", "-c", functions + '\nvalid_ram "$1"', "test", value])
                    self.assertEqual(result.returncode == 0, accepted, value)
                for value, accepted in (("Asia/Phnom_Penh", True), ("Etc/GMT+7", True), ("../UTC", False), ("/etc/passwd", False)):
                    result = subprocess.run(["bash", "-c", functions + '\nvalid_timezone "$1"', "test", value])
                    self.assertEqual(result.returncode == 0, accepted, value)
                for value, accepted in (("Hello world", True), ("Hi\rthere", False), ("Tab\tvalue", False)):
                    result = subprocess.run(["bash", "-c", functions + '\nvalid_property_text "$1"', "test", value])
                    self.assertEqual(result.returncode == 0, accepted, repr(value))
                for value, accepted in (("25565", True), ("1", True), ("0", False), ("65536", False), ("12;id", False)):
                    result = subprocess.run(["bash", "-c", functions + '\nvalid_integer "$1" 1 65535', "test", value])
                    self.assertEqual(result.returncode == 0, accepted, value)

    def test_installers_reject_traversal_before_creating_server_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            temp = Path(temporary)
            home = temp / "home"
            home.mkdir()
            commands = temp / "bin"
            commands.mkdir()
            for command in ("clear", "sleep"):
                path = commands / command
                path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
                path.chmod(0o755)
            env = {"HOME": str(home), "PATH": f"{commands}:/usr/bin:/bin"}
            for name in ("vanilla_mc.sh", "paper_mc.sh", "leaf_mc.sh"):
                with self.subTest(installer=name):
                    result = subprocess.run(
                        ["bash", str(ROOT / "server" / name)], input="../escape\n",
                        capture_output=True, text=True, cwd=temp, env=env, timeout=5,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Server folder name", result.stderr)
                    self.assertFalse((temp / "escape").exists())


if __name__ == "__main__":
    unittest.main()
