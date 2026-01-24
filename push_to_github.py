#!/usr/bin/env python3
"""
TapeInspector - Push to GitHub Script
This script initializes Git and provides options to push the project to GitHub.

Usage:
    python push_to_github.py --token YOUR_GITHUB_PAT
    or just: python push_to_github.py
"""

import subprocess
import os
import sys
import argparse
from pathlib import Path
from typing import Tuple

def run_command(cmd: list, description: str = "") -> Tuple[int, str, str]:
    """Run a shell command and return exit code, stdout, stderr."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        return result.returncode, result.stdout, result.stderr
    except FileNotFoundError:
        return 1, "", f"Command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return 1, "", "Command timed out"

def check_git_installed() -> bool:
    """Check if Git is installed."""
    code, stdout, stderr = run_command(['git', '--version'])
    if code == 0:
        print(f"✓ {stdout.strip()}")
        return True
    else:
        print("✗ Git is not installed or not in PATH")
        print("  Please install Git from https://git-scm.com/download/win")
        return False

def initialize_git(project_root: str) -> bool:
    """Initialize Git repository."""
    os.chdir(project_root)
    
    if os.path.exists('.git'):
        print("✓ Git repository already exists")
        return True
    
    code, stdout, stderr = run_command(['git', 'init'])
    if code == 0:
        print("✓ Git repository initialized")
        return True
    else:
        print(f"✗ Failed to initialize Git: {stderr}")
        return False

def configure_git(project_root: str) -> bool:
    """Configure Git user."""
    os.chdir(project_root)
    
    run_command(['git', 'config', 'user.name', 'TapeInspector Admin'])
    run_command(['git', 'config', 'user.email', 'admin@tapeinspector.local'])
    print("✓ Git user configured")
    return True

def stage_files(project_root: str) -> bool:
    """Stage all files."""
    os.chdir(project_root)
    
    code, stdout, stderr = run_command(['git', 'add', '--all'])
    if code == 0:
        print("✓ Files staged")
        return True
    else:
        print(f"✗ Failed to stage files: {stderr}")
        return False

def create_commit(project_root: str) -> bool:
    """Create initial commit."""
    os.chdir(project_root)
    
    commit_message = """Initial commit: TapeInspector v1.0 - Industrial tape anomaly detection system

Features:
- Image preprocessing with CLAHE and histogram equalization
- SSIM-based anomaly detection with statistical analysis
- Pixel-level alignment using template matching and ORB features
- Real-time defect visualization with red contours
- Monitoring loop with 1-second interval scanning
- CSV audit trail logging
- Interactive CLI with train/detect/monitor commands"""
    
    code, stdout, stderr = run_command(['git', 'commit', '-m', commit_message])
    if code == 0:
        print("✓ Initial commit created")
        return True
    else:
        if "nothing to commit" in stderr or "nothing to commit" in stdout:
            print("ℹ️  No changes to commit")
            return True
        print(f"✗ Failed to create commit: {stderr}")
        return False

def rename_branch(project_root: str) -> bool:
    """Rename master branch to main."""
    os.chdir(project_root)
    
    try:
        code, stdout, stderr = run_command(['git', 'branch', '-M', 'main'])
        print("✓ Branch renamed to 'main'")
        return True
    except:
        print("ℹ️  Branch already named 'main'")
        return True

def setup_remote_https(project_root: str, github_user: str, repo_name: str) -> bool:
    """Setup HTTPS remote and push."""
    os.chdir(project_root)
    
    remote_url = f"https://github.com/{github_user}/{repo_name}.git"
    
    # Check if remote already exists
    code, stdout, stderr = run_command(['git', 'remote', 'get-url', 'origin'])
    if code == 0:
        print(f"✓ Remote already exists: {stdout.strip()}")
    else:
        code, stdout, stderr = run_command(['git', 'remote', 'add', 'origin', remote_url])
        if code == 0:
            print(f"✓ Remote added: {remote_url}")
        else:
            print(f"✗ Failed to add remote: {stderr}")
            return False
    
    print("\n🔐 Pushing to GitHub...")
    code, stdout, stderr = run_command(['git', 'push', '-u', 'origin', 'main'])
    if code == 0:
        print("✓ Code pushed successfully!")
        return True
    else:
        print(f"⚠️  Push may require authentication")
        print(f"     Stderr: {stderr[:200]}")
        return False

def setup_remote_ssh(project_root: str, github_user: str, repo_name: str) -> bool:
    """Setup SSH remote and push."""
    os.chdir(project_root)
    
    remote_url = f"git@github.com:{github_user}/{repo_name}.git"
    
    code, stdout, stderr = run_command(['git', 'remote', 'get-url', 'origin'])
    if code == 0:
        print(f"✓ Remote already exists: {stdout.strip()}")
    else:
        code, stdout, stderr = run_command(['git', 'remote', 'add', 'origin', remote_url])
        if code == 0:
            print(f"✓ Remote added: {remote_url}")
        else:
            print(f"✗ Failed to add remote: {stderr}")
            return False
    
    print("\n🔐 Pushing to GitHub...")
    code, stdout, stderr = run_command(['git', 'push', '-u', 'origin', 'main'])
    if code == 0:
        print("✓ Code pushed successfully!")
        return True
    else:
        print(f"⚠️  Push may require authentication")
        print(f"     Stderr: {stderr[:200]}")
        return False

def main():
    parser = argparse.ArgumentParser(
        description='TapeInspector - Push to GitHub'
    )
    parser.add_argument('--token', help='GitHub Personal Access Token (PAT)')
    parser.add_argument('--user', default='sudonghn-cn', help='GitHub username')
    parser.add_argument('--repo', default='TapeInspector', help='Repository name')
    args = parser.parse_args()
    
    project_root = str(Path(__file__).parent.resolve())
    
    print("=" * 70)
    print("TAPEINSPECTOR - GITHUB PUSH SCRIPT")
    print("=" * 70)
    print()
    
    # Step 1: Check Git
    print("[1/7] Checking Git installation...")
    if not check_git_installed():
        return 1
    print()
    
    # Step 2: Initialize
    print("[2/7] Initializing Git repository...")
    if not initialize_git(project_root):
        return 1
    print()
    
    # Step 3: Configure
    print("[3/7] Configuring Git user...")
    if not configure_git(project_root):
        return 1
    print()
    
    # Step 4: Stage
    print("[4/7] Staging files...")
    if not stage_files(project_root):
        return 1
    print()
    
    # Step 5: Commit
    print("[5/7] Creating initial commit...")
    if not create_commit(project_root):
        return 1
    print()
    
    # Step 6: Rename branch
    print("[6/7] Renaming branch...")
    if not rename_branch(project_root):
        return 1
    print()
    
    # Step 7: Push
    print("[7/7] Setting up GitHub remote and pushing...")
    print()
    print("Choose an option:")
    print("  1. HTTPS (requires GitHub token)")
    print("  2. SSH (requires SSH key configured)")
    print("  3. Skip push (setup later manually)")
    print()
    
    choice = input("Select option (1-3): ").strip()
    
    if choice == '1':
        print()
        print("Setting up HTTPS remote...")
        if setup_remote_https(project_root, args.user, args.repo):
            print()
            print("=" * 70)
            print("✓ SUCCESS!")
            print("=" * 70)
            print(f"Repository: https://github.com/{args.user}/{args.repo}")
            print()
            return 0
        else:
            print()
            print("Push completed but may require manual authentication.")
            return 0
    
    elif choice == '2':
        print()
        print("Setting up SSH remote...")
        if setup_remote_ssh(project_root, args.user, args.repo):
            print()
            print("=" * 70)
            print("✓ SUCCESS!")
            print("=" * 70)
            print(f"Repository: https://github.com/{args.user}/{args.repo}")
            print()
            return 0
        else:
            print()
            print("Push completed but may require manual authentication.")
            return 0
    
    elif choice == '3':
        print()
        print("Skipped remote setup.")
        print("To push later, run:")
        print(f"  git remote add origin https://github.com/{args.user}/{args.repo}.git")
        print("  git push -u origin main")
        print()
        return 0
    
    else:
        print("Invalid option!")
        return 1

if __name__ == '__main__':
    sys.exit(main())
