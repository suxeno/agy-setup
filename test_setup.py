import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import restore
import update


class RestoreTests(unittest.TestCase):
    def test_find_agy_falls_back_to_local_bin(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            agy_bin = home / ".local" / "bin" / "agy"
            agy_bin.parent.mkdir(parents=True)
            agy_bin.write_text("#!/bin/sh\n")
            agy_bin.chmod(0o755)
            with patch.object(restore.shutil, "which", return_value=None):
                self.assertEqual(restore.find_agy(home), str(agy_bin))

    def test_ensure_agy_installed_runs_installer_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            agy_bin = home / ".local" / "bin" / "agy"

            def fake_run(cmd, check=True):
                agy_bin.parent.mkdir(parents=True, exist_ok=True)
                agy_bin.write_text("#!/bin/sh\n")
                agy_bin.chmod(0o755)

            with patch.object(restore.shutil, "which", return_value=None), \
                 patch.object(restore.sys, "platform", "darwin"), \
                 patch.object(restore.subprocess, "run", side_effect=fake_run) as mock_run:
                result = restore.ensure_agy_installed(home=home, dry_run=False)
                self.assertEqual(result, str(agy_bin))
                mock_run.assert_called_once()
                self.assertIn(restore.INSTALL_SCRIPT_URL, mock_run.call_args[0][0][2])

    def test_restore_files_backs_up_existing_and_restores_new(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            home = tmp_path / "home"
            home.mkdir()

            (repo / "gemini" / "config").mkdir(parents=True)
            (repo / "gemini" / "config" / "mcp_config.json").write_text('{"mcpServers": {}}')
            (repo / "gemini" / "config" / "skills" / "demo").mkdir(parents=True)
            (repo / "gemini" / "config" / "skills" / "demo" / "SKILL.md").write_text("# Demo")

            existing = home / ".gemini" / "config" / "mcp_config.json"
            existing.parent.mkdir(parents=True)
            existing.write_text('{"old": true}')

            rc = restore.restore_files(root=repo, home=home, dry_run=False)
            self.assertEqual(rc, 0)
            self.assertEqual(existing.read_text(), '{"mcpServers": {}}')
            self.assertEqual(
                (home / ".gemini" / "config" / "skills" / "demo" / "SKILL.md").read_text(),
                "# Demo",
            )
            backups = list(home.glob("agy-restore-*/backup/.gemini/config/mcp_config.json"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_text(), '{"old": true}')

    def test_restore_refuses_symlinked_gemini_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            home = tmp_path / "home"
            home.mkdir()
            target = tmp_path / "elsewhere"
            target.mkdir()
            (home / ".gemini").symlink_to(target)

            with self.assertRaisesRegex(RuntimeError, "symlinked directory"):
                restore.restore_files(root=repo, home=home)


class UpdateTests(unittest.TestCase):
    def test_sync_directory_copies_prunes_and_ignores_ephemeral(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            src = tmp_path / "src"
            dst = repo / "gemini" / "config" / "skills"
            (src / "demo").mkdir(parents=True)
            (src / "demo" / "SKILL.md").write_text("# Updated")
            (src / "demo" / ".env").write_text("SECRET=1")
            (src / "demo" / "node_modules").mkdir()
            (src / "demo" / "node_modules" / "pkg.js").write_text("ignored")

            (dst / "stale").mkdir(parents=True)
            (dst / "stale" / "SKILL.md").write_text("# Old")

            actions = []
            update.sync_directory(src, dst, prune=True, dry_run=False, actions=actions, root=repo)

            self.assertTrue((dst / "demo" / "SKILL.md").is_file())
            self.assertFalse((dst / "demo" / ".env").exists())
            self.assertFalse((dst / "demo" / "node_modules").exists())
            self.assertFalse((dst / "stale" / "SKILL.md").exists())
            self.assertEqual(
                actions,
                [
                    ("add", Path("gemini/config/skills/demo/SKILL.md")),
                    ("remove", Path("gemini/config/skills/stale/SKILL.md")),
                ],
            )


if __name__ == "__main__":
    unittest.main()
