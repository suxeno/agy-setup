#!/usr/bin/env python3
"""Restore portable Antigravity (agy) settings, MCP config, plugins, and skills."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
INSTALL_SCRIPT_URL = "https://antigravity.google/cli/install.sh"

# (repo_subpath, destination_relative_to_home)
FILE_MAPPINGS = (
    ("gemini/antigravity-cli/settings.json", ".gemini/antigravity-cli/settings.json"),
    ("gemini/config/config.json", ".gemini/config/config.json"),
    ("gemini/config/mcp_config.json", ".gemini/config/mcp_config.json"),
    ("gemini/config/plugins.json", ".gemini/config/plugins.json"),
    ("gemini/config/skills.json", ".gemini/config/skills.json"),
    ("gemini/config/hooks.json", ".gemini/config/hooks.json"),
    ("gemini/config/GEMINI.md", ".gemini/config/GEMINI.md"),
    ("gemini/config/AGENTS.md", ".gemini/config/AGENTS.md"),
)

DIR_MAPPINGS = (
    ("gemini/config/skills", ".gemini/config/skills"),
    ("gemini/config/plugins", ".gemini/config/plugins"),
)


def find_agy(home=None):
    """Return path to the agy binary if installed, else None."""
    found = shutil.which("agy")
    if found:
        return found
    home = home or Path.home()
    candidate = home / ".local" / "bin" / "agy"
    if candidate.is_file() and os.access(candidate, os.X_OK):
        return str(candidate)
    return None


def ensure_agy_installed(home=None, dry_run=False):
    """Install agy CLI via the official installer if it is not already present."""
    home = home or Path.home()
    existing = find_agy(home)
    if existing:
        print(f"Found agy at {existing}")
        return existing
    if sys.platform not in ("darwin", "linux"):
        raise RuntimeError(
            f"Unsupported platform '{sys.platform}' for automatic agy install. "
            "Install agy manually and re-run with --skip-install."
        )
    if dry_run:
        print(f"[dry-run] Would install agy via {INSTALL_SCRIPT_URL}")
        return str(home / ".local" / "bin" / "agy")

    print(f"agy not found; installing via {INSTALL_SCRIPT_URL}...")
    subprocess.run(
        ("bash", "-c", f"curl -fsSL {INSTALL_SCRIPT_URL} | bash"),
        check=True,
    )
    installed = find_agy(home)
    if not installed:
        raise RuntimeError(
            "agy installer finished, but 'agy' was not found on PATH or in ~/.local/bin/agy."
        )
    if not shutil.which("agy"):
        print(
            f"Note: {Path(installed).parent} is not in PATH. "
            f"Run '{installed} install' or add it to your shell profile."
        )
    return installed


def backup_target(destination, home, backup_root):
    """Move an existing file or symlink into backup_root preserving home-relative path."""
    backup = backup_root / destination.relative_to(home)
    backup.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(destination), str(backup))


def copy_preserving(source, destination, home, backup_root, dry_run=False):
    """Copy source to destination, backing up any replaced files under backup_root."""
    if not (source.exists() or source.is_symlink()):
        return False
    if source.is_dir() and not source.is_symlink():
        if destination.is_symlink() or (destination.exists() and not destination.is_dir()):
            if dry_run:
                print(f"[dry-run] Would replace {destination}")
            else:
                backup_target(destination, home, backup_root)
        if not dry_run:
            destination.mkdir(parents=True, exist_ok=True)
        for child in sorted(source.iterdir()):
            copy_preserving(child, destination / child.name, home, backup_root, dry_run=dry_run)
        return True

    if dry_run:
        action = "replace" if (destination.exists() or destination.is_symlink()) else "create"
        print(f"[dry-run] Would {action} {destination}")
        return True

    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() or destination.is_symlink():
        backup_target(destination, home, backup_root)
    if source.is_symlink():
        destination.symlink_to(os.readlink(source))
    else:
        shutil.copy2(source, destination)
    return True


def restore_files(root=ROOT, home=None, dry_run=False):
    """Restore tracked config files, plugins, and skills into ~/.gemini."""
    home = (home or Path.home()).resolve()
    protected = home / ".gemini"
    if protected.is_symlink():
        raise RuntimeError(f"Refusing to restore through symlinked directory: {protected}")

    backups = None
    stamp = None
    if not dry_run:
        stamp = tempfile.mkdtemp(prefix="agy-restore-", dir=home)
        backups = Path(stamp) / "backup"

    restored = 0
    failed = False
    for repo_rel, dest_rel in (*FILE_MAPPINGS, *DIR_MAPPINGS):
        source = root / repo_rel
        if not (source.exists() or source.is_symlink()):
            continue
        try:
            if copy_preserving(source, home / dest_rel, home, backups, dry_run=dry_run):
                restored += 1
        except OSError as error:
            print(f"Copy failed ({repo_rel}): {error}", file=sys.stderr)
            failed = True

    if stamp is not None:
        if backups.exists():
            print(f"Existing files backed up to {backups}")
        else:
            shutil.rmtree(stamp)

    if failed:
        return 1
    if restored == 0:
        print("No snapshot files found in repository to restore.")
    else:
        print(f"Restored {restored} item(s) into {home / '.gemini'}.")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Install agy if missing and restore Antigravity settings, MCP, plugins, and skills."
    )
    parser.add_argument(
        "--home",
        type=Path,
        default=Path.home(),
        help="Target home directory (default: ~)",
    )
    parser.add_argument(
        "--skip-install",
        action="store_true",
        help="Do not install agy automatically if it is missing",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview actions without installing or modifying files",
    )
    args = parser.parse_args(argv)
    home = args.home.expanduser().resolve()

    if not args.skip_install:
        try:
            ensure_agy_installed(home=home, dry_run=args.dry_run)
        except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
            print(f"agy installation failed: {error}", file=sys.stderr)
            return 1

    try:
        return restore_files(root=ROOT, home=home, dry_run=args.dry_run)
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
