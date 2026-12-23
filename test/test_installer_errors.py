import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLERS = ("vanilla_mc.sh", "paper_mc.sh", "leaf_mc.sh")


def write_command(directory, name, source):
    command = directory / name
    command.write_text(source, encoding="utf-8")
    command.chmod(0o755)


class InstallerErrorHandlingTests(unittest.TestCase):
    def make_stubs(self, directory, *, wget_source):
        write_command(directory, "clear", "#!/bin/sh\nexit 0\n")
        write_command(directory, "sleep", "#!/bin/sh\nexit 0\n")
        write_command(directory, "curl", "#!/bin/sh\nprintf '{}'\n")
        write_command(
            directory,
            "jq",
            "#!/bin/sh\n"
            'case "$*" in\n'
            '  *leaf-*) echo leaf-1.21.4-123.jar ;;\n'
            '  *".[0].id"*) echo 123 ;;\n'
            '  *) echo https://downloads.example/server.jar ;;\n'
            'esac\n',
        )
        write_command(directory, "wget", wget_source)

    def run_installer(self, name, *, wget_source, answers):
        temporary = tempfile.TemporaryDirectory()
        base = Path(temporary.name)
        home = base / "home"
        commands = base / "bin"
        server = home / "world"
        server.mkdir(parents=True)
        commands.mkdir()
        self.make_stubs(commands, wget_source=wget_source)
        old_jar = server / "server.jar"
        old_jar.write_bytes(b"known-good-server-jar")
        env = {**os.environ, "HOME": str(home), "PATH": f"{commands}:/usr/bin:/bin", "TERM": "dumb"}
        result = subprocess.run(
            ["bash", str(ROOT / "server" / name)],
            input=answers,
            capture_output=True,
            text=True,
            cwd=base,
            env=env,
            timeout=10,
        )
        return temporary, server, old_jar, result

    def test_failed_download_keeps_existing_jar_for_all_server_installers(self):
        for name in INSTALLERS:
            with self.subTest(installer=name):
                temporary, server, jar, result = self.run_installer(
                    name,
                    wget_source="#!/bin/sh\nexit 17\n",
                    answers="world\n1.21.4\n",
                )
                try:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("existing server.jar was kept", result.stderr + result.stdout)
                    self.assertEqual(jar.read_bytes(), b"known-good-server-jar")
                    self.assertEqual(list(server.glob(".server.jar.*")), [])
                finally:
                    temporary.cleanup()

    def test_startup_without_eula_file_reports_startup_error(self):
        temporary, server, _jar, result = self.run_installer(
            "vanilla_mc.sh",
            wget_source='#!/bin/sh\nwhile [ "$1" != "-O" ]; do shift; done\nshift\nprintf jar > "$1"\n',
            answers="world\n1.21.4\n\n\n",
        )
        try:
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Server startup did not create eula.txt", output)
            self.assertNotIn("EULA has not been accepted", output)
            self.assertFalse((server / "eula.txt").exists())
        finally:
            temporary.cleanup()


if __name__ == "__main__":
    unittest.main()
