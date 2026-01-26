#!/usr/bin/env python3
"""
Script to check for updates in the DiscordVideoSaver repository
and optionally update to the latest version.
"""

import subprocess
import sys
import os

def run_git_command(command, cwd=None):
    """Run a git command and return the result."""
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            cwd=cwd
        )
        return result.returncode == 0, result.stdout.strip(), result.stderr.strip()
    except Exception as e:
        return False, "", str(e)

def is_git_repo():
    """Check if current directory is a git repository."""
    success, _, _ = run_git_command("git rev-parse --git-dir")
    return success

def get_current_branch():
    """Get the current branch name."""
    success, output, _ = run_git_command("git branch --show-current")
    return output if success else None

def fetch_updates():
    """Fetch latest changes from remote."""
    print("🔄 Fetching latest changes from remote...")
    success, _, error = run_git_command("git fetch origin")
    if not success:
        print(f"❌ Error fetching updates: {error}")
        return False
    return True

def check_for_updates():
    """Check if there are updates available."""
    branch = get_current_branch()
    if not branch:
        print("❌ Could not determine current branch")
        return False, 0

    # Check if local branch is behind remote
    success, output, error = run_git_command(f"git rev-list HEAD...origin/{branch} --count")
    if not success:
        print(f"❌ Error checking for updates: {error}")
        return False, 0

    try:
        commits_behind = int(output)
        return True, commits_behind
    except ValueError:
        return False, 0

def get_update_info():
    """Get information about available updates."""
    branch = get_current_branch()
    if not branch:
        return None

    success, output, _ = run_git_command(f"git log HEAD..origin/{branch} --oneline")
    return output if success else None

def perform_update():
    """Perform git pull to update to latest version."""
    print("📥 Updating to latest version...")
    success, output, error = run_git_command("git pull origin main")
    if success:
        print("✅ Successfully updated to latest version!")
        return True
    else:
        print(f"❌ Error during update: {error}")
        return False

def main():
    print("🔍 Checking for updates in DiscordVideoSaver repository...")

    # Check if it's a git repository
    if not is_git_repo():
        print("❌ This is not a git repository. Please run this script from the DiscordVideoSaver directory.")
        sys.exit(1)

    # Get current branch
    branch = get_current_branch()
    if not branch:
        print("❌ Could not determine current branch")
        sys.exit(1)

    print(f"📂 Current branch: {branch}")

    # Fetch updates
    if not fetch_updates():
        sys.exit(1)

    # Check for updates
    success, commits_behind = check_for_updates()
    if not success:
        sys.exit(1)

    if commits_behind == 0:
        print("✅ Your repository is up to date!")
        return

    print(f"📈 Found {commits_behind} new commit(s) available")

    # Show update info
    update_info = get_update_info()
    if update_info:
        print("\n📋 Changes:")
        print(update_info)

    # Ask user if they want to update
    while True:
        response = input("\n❓ ¿Quieres actualizar los archivos a la última versión? (s/n): ").strip().lower()
        if response in ['s', 'si', 'y', 'yes']:
            if perform_update():
                print("\n🎉 Update completed successfully!")
            break
        elif response in ['n', 'no']:
            print("\n👋 Update cancelled by user.")
            break
        else:
            print("❌ Por favor responde con 's' (sí) o 'n' (no)")

if __name__ == "__main__":
    main()
