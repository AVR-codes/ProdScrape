#!/usr/bin/env python3
"""
Project Cleanup and Organization Script
========================================
Organizes project structure, cleans temporary files, and maintains project hygiene.

Usage:
    python cleanup.py --all
    python cleanup.py --outputs --docs
    python cleanup.py --dry-run
    python cleanup.py  # Interactive mode

Author: Product Supplier Scraper Team
Date: October 18, 2025
Version: 1.0.0
"""

import argparse
import os
import shutil
import sys
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Tuple, Optional
import logging

# Optional imports with fallbacks
try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False
    # Fallback: no colors

    class Fore:
        GREEN = RED = YELLOW = CYAN = MAGENTA = BLUE = WHITE = ""

    class Style:
        BRIGHT = RESET_ALL = ""


class CleanupStats:
    """Track cleanup statistics."""

    def __init__(self):
        self.files_removed: Dict[str, int] = {}
        self.files_moved: Dict[str, int] = {}
        self.dirs_created: List[str] = []
        self.space_freed: int = 0  # bytes
        self.backup_location: Optional[str] = None

    def add_removed(self, category: str, count: int = 1):
        """Add removed files count."""
        self.files_removed[category] = self.files_removed.get(
            category, 0) + count

    def add_moved(self, category: str, count: int = 1):
        """Add moved files count."""
        self.files_moved[category] = self.files_moved.get(category, 0) + count

    def add_space(self, bytes_freed: int):
        """Add freed space."""
        self.space_freed += bytes_freed

    def add_dir(self, directory: str):
        """Add created directory."""
        if directory not in self.dirs_created:
            self.dirs_created.append(directory)


class ProjectCleanup:
    """Main cleanup orchestrator."""

    # Protected files/directories that should never be deleted
    PROTECTED_FILES = {
        'README.md',
        'requirements.txt',
        'config.py',
        'main.py',
        'batch_scrape.py',
        'cleanup.py',
        '.gitignore',
        '.git',
        'LICENSE'
    }

    PROTECTED_DIRS = {
        '.git',
        'venv',
        'env',
        '.venv',
        'scrapers',
        'utils',
        'src'
    }

    def __init__(self, dry_run: bool = False, force: bool = False, verbose: bool = False):
        """
        Initialize cleanup manager.

        Args:
            dry_run: Show what would be done without doing it
            force: Skip confirmation prompts
            verbose: Enable verbose logging
        """
        self.dry_run = dry_run
        self.force = force
        self.verbose = verbose
        self.stats = CleanupStats()
        self.project_root = Path.cwd()
        self.backup_dir: Optional[Path] = None

        # Setup logging
        log_level = logging.DEBUG if verbose else logging.INFO
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('cleanup_log.txt'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        self.logger = logging.getLogger(__name__)

    def _create_backup(self) -> Path:
        """Create backup directory for moved files."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        backup_dir = self.project_root / '.backup' / f'cleanup_{timestamp}'

        if not self.dry_run:
            backup_dir.mkdir(parents=True, exist_ok=True)
            self.logger.info(f"Created backup directory: {backup_dir}")

        self.backup_dir = backup_dir
        self.stats.backup_location = str(backup_dir)
        return backup_dir

    def _get_file_size(self, filepath: Path) -> int:
        """Get file size in bytes."""
        try:
            return filepath.stat().st_size
        except Exception:
            return 0

    def _safe_remove(self, filepath: Path) -> bool:
        """
        Safely remove a file.

        Args:
            filepath: Path to file

        Returns:
            True if removed, False otherwise
        """
        if filepath.name in self.PROTECTED_FILES:
            self.logger.warning(f"Skipping protected file: {filepath}")
            return False

        try:
            size = self._get_file_size(filepath)

            if self.dry_run:
                self.logger.info(f"[DRY RUN] Would remove: {filepath}")
                return True

            filepath.unlink()
            self.stats.add_space(size)
            self.logger.info(f"Removed: {filepath}")
            return True

        except Exception as e:
            self.logger.error(f"Error removing {filepath}: {e}")
            return False

    def _safe_move(self, source: Path, dest: Path, category: str = "files") -> bool:
        """
        Safely move a file with backup.

        Args:
            source: Source path
            dest: Destination path
            category: Category for statistics

        Returns:
            True if moved, False otherwise
        """
        if source.name in self.PROTECTED_FILES and dest.parent != self.project_root:
            self.logger.warning(f"Skipping protected file: {source}")
            return False

        try:
            # Create destination directory
            if not self.dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)

            # Create backup if not exists
            if self.backup_dir is None:
                self._create_backup()

            # Backup original
            if not self.dry_run and source.exists():
                backup_path = self.backup_dir / source.name
                shutil.copy2(source, backup_path)

            if self.dry_run:
                self.logger.info(f"[DRY RUN] Would move: {source} → {dest}")
                return True

            # Move file
            shutil.move(str(source), str(dest))
            self.stats.add_moved(category)
            self.logger.info(f"Moved: {source} → {dest}")
            return True

        except Exception as e:
            self.logger.error(f"Error moving {source}: {e}")
            return False

    def clean_test_outputs(self) -> int:
        """
        Remove test CSV/XLSX files from project root.

        Returns:
            Number of files removed
        """
        print(f"\n{Fore.CYAN}Cleaning test outputs...{Style.RESET_ALL}")

        count = 0
        patterns = ['*.csv', '*.xlsx', '*.xls']

        # Find files in root only
        for pattern in patterns:
            for filepath in self.project_root.glob(pattern):
                if filepath.is_file() and filepath.parent == self.project_root:
                    if self._safe_remove(filepath):
                        ext = filepath.suffix.upper()[1:]
                        self.stats.add_removed(f"{ext} files")
                        count += 1

        print(f"{Fore.GREEN}✓ Removed {count} test output files{Style.RESET_ALL}")
        return count

    def clean_documentation(self) -> int:
        """
        Organize documentation files into docs/ directory.

        Returns:
            Number of files moved
        """
        print(f"\n{Fore.CYAN}Organizing documentation...{Style.RESET_ALL}")

        # Create docs structure
        docs_categories = {
            'implementation': ['IMPLEMENTATION', 'COMPLETE', 'SUMMARY'],
            'verification': ['VERIFICATION', 'TEST', 'CHECKLIST'],
            'api': ['API', 'REFERENCE', 'GUIDE']
        }

        docs_root = self.project_root / 'docs'

        if not self.dry_run:
            for category in docs_categories.keys():
                category_dir = docs_root / category
                category_dir.mkdir(parents=True, exist_ok=True)
                self.stats.add_dir(f"docs/{category}/")

        count = 0

        # Find all .md files in root
        for md_file in self.project_root.glob('*.md'):
            if md_file.is_file() and md_file.name != 'README.md':
                # Determine category
                dest_dir = docs_root
                file_upper = md_file.name.upper()

                for category, keywords in docs_categories.items():
                    if any(keyword in file_upper for keyword in keywords):
                        dest_dir = docs_root / category
                        break

                dest_path = dest_dir / md_file.name

                if self._safe_move(md_file, dest_path, "Documentation"):
                    count += 1

        print(f"{Fore.GREEN}✓ Organized {count} documentation files{Style.RESET_ALL}")
        return count

    def clean_test_files(self) -> int:
        """
        Move test files to tests/ directory.

        Returns:
            Number of files moved
        """
        print(f"\n{Fore.CYAN}Organizing test files...{Style.RESET_ALL}")

        tests_dir = self.project_root / 'tests'

        if not self.dry_run:
            tests_dir.mkdir(exist_ok=True)
            self.stats.add_dir("tests/")

        count = 0

        # Find test_*.py files in root
        for test_file in self.project_root.glob('test_*.py'):
            if test_file.is_file() and test_file.parent == self.project_root:
                dest_path = tests_dir / test_file.name

                # Check for duplicates
                if dest_path.exists() and not self.dry_run:
                    self.logger.warning(
                        f"Duplicate test file exists: {dest_path}")
                    # Keep newer version
                    if test_file.stat().st_mtime > dest_path.stat().st_mtime:
                        dest_path.unlink()
                        self.logger.info(
                            f"Replaced older version: {dest_path}")
                    else:
                        self.logger.info(
                            f"Keeping existing version: {dest_path}")
                        test_file.unlink()
                        continue

                if self._safe_move(test_file, dest_path, "Test files"):
                    count += 1

        print(f"{Fore.GREEN}✓ Organized {count} test files{Style.RESET_ALL}")
        return count

    def organize_logs(self, max_age_days: int = 30) -> Tuple[int, int]:
        """
        Organize log files.

        Args:
            max_age_days: Remove logs older than this many days

        Returns:
            Tuple of (moved_count, removed_count)
        """
        print(f"\n{Fore.CYAN}Organizing log files...{Style.RESET_ALL}")

        logs_dir = self.project_root / 'logs'

        if not self.dry_run:
            logs_dir.mkdir(exist_ok=True)
            self.stats.add_dir("logs/")

        moved = 0
        removed = 0
        cutoff_date = datetime.now() - timedelta(days=max_age_days)

        # Move .log files from root
        for log_file in self.project_root.glob('*.log'):
            if log_file.is_file() and log_file.parent == self.project_root:
                # Check age
                file_time = datetime.fromtimestamp(log_file.stat().st_mtime)

                if file_time < cutoff_date:
                    # Old log - ask to remove
                    if self.force or self._confirm(f"Remove old log: {log_file.name}?"):
                        if self._safe_remove(log_file):
                            self.stats.add_removed("Log files")
                            removed += 1
                else:
                    # Recent log - move to logs/
                    dest_path = logs_dir / log_file.name
                    if self._safe_move(log_file, dest_path, "Log files"):
                        moved += 1

        print(
            f"{Fore.GREEN}✓ Moved {moved} logs, removed {removed} old logs{Style.RESET_ALL}")
        return moved, removed

    def clean_cache(self) -> int:
        """
        Remove Python cache files and directories.

        Returns:
            Number of items removed
        """
        print(f"\n{Fore.CYAN}Cleaning Python cache...{Style.RESET_ALL}")

        count = 0

        # Remove __pycache__ directories
        for pycache_dir in self.project_root.rglob('__pycache__'):
            if pycache_dir.is_dir():
                try:
                    size = sum(f.stat().st_size for f in pycache_dir.rglob(
                        '*') if f.is_file())

                    if self.dry_run:
                        self.logger.info(
                            f"[DRY RUN] Would remove: {pycache_dir}")
                    else:
                        shutil.rmtree(pycache_dir)
                        self.stats.add_space(size)
                        self.logger.info(f"Removed: {pycache_dir}")

                    self.stats.add_removed("Cache directories")
                    count += 1

                except Exception as e:
                    self.logger.error(f"Error removing {pycache_dir}: {e}")

        # Remove .pyc files
        for pyc_file in self.project_root.rglob('*.pyc'):
            if self._safe_remove(pyc_file):
                self.stats.add_removed("Cache files")
                count += 1

        # Remove .pyo files
        for pyo_file in self.project_root.rglob('*.pyo'):
            if self._safe_remove(pyo_file):
                self.stats.add_removed("Cache files")
                count += 1

        # Remove .pytest_cache
        for pytest_cache in self.project_root.rglob('.pytest_cache'):
            if pytest_cache.is_dir():
                try:
                    if self.dry_run:
                        self.logger.info(
                            f"[DRY RUN] Would remove: {pytest_cache}")
                    else:
                        shutil.rmtree(pytest_cache)
                        self.logger.info(f"Removed: {pytest_cache}")

                    self.stats.add_removed("Cache directories")
                    count += 1

                except Exception as e:
                    self.logger.error(f"Error removing {pytest_cache}: {e}")

        # Remove .checkpoint files from root
        for checkpoint in self.project_root.glob('.checkpoint*'):
            if checkpoint.is_file():
                if self._safe_remove(checkpoint):
                    self.stats.add_removed("Checkpoint files")
                    count += 1

        print(f"{Fore.GREEN}✓ Removed {count} cache items{Style.RESET_ALL}")
        return count

    def organize_output(self) -> Tuple[int, int]:
        """
        Organize output files.

        Returns:
            Tuple of (organized_count, removed_empty_count)
        """
        print(f"\n{Fore.CYAN}Organizing output files...{Style.RESET_ALL}")

        # Create output structure
        output_dir = self.project_root / 'data' / 'exports'

        subdirs = {
            'single_searches': output_dir / 'single_searches',
            'batch_results': output_dir / 'batch_results'
        }

        if not self.dry_run:
            for subdir_name, subdir_path in subdirs.items():
                subdir_path.mkdir(parents=True, exist_ok=True)
                self.stats.add_dir(f"data/exports/{subdir_name}/")

        organized = 0
        removed = 0

        # Remove empty files
        if output_dir.exists():
            for output_file in output_dir.rglob('*'):
                if output_file.is_file() and output_file.stat().st_size == 0:
                    if self._safe_remove(output_file):
                        self.stats.add_removed("Empty files")
                        removed += 1

        print(
            f"{Fore.GREEN}✓ Organized outputs, removed {removed} empty files{Style.RESET_ALL}")
        return organized, removed

    def create_project_structure(self) -> int:
        """
        Ensure all required directories exist.

        Returns:
            Number of directories created
        """
        print(f"\n{Fore.CYAN}Creating project structure...{Style.RESET_ALL}")

        required_dirs = [
            'src/scrapers',
            'src/utils',
            'src/models',
            'src/parsers',
            'src/exporters',
            'tests',
            'data/exports',
            'data/raw',
            'data/processed',
            'logs',
            'docs/implementation',
            'docs/verification',
            'docs/api',
            'config'
        ]

        count = 0

        for dir_path in required_dirs:
            full_path = self.project_root / dir_path

            if not full_path.exists():
                if not self.dry_run:
                    full_path.mkdir(parents=True, exist_ok=True)

                    # Create .gitkeep for empty dirs
                    gitkeep = full_path / '.gitkeep'
                    if not any(full_path.iterdir()):
                        gitkeep.touch()

                self.stats.add_dir(f"{dir_path}/")
                self.logger.info(f"Created: {dir_path}/")
                count += 1

        print(f"{Fore.GREEN}✓ Created {count} directories{Style.RESET_ALL}")
        return count

    def generate_gitignore(self) -> bool:
        """
        Create or update .gitignore file.

        Returns:
            True if created/updated, False otherwise
        """
        print(f"\n{Fore.CYAN}Updating .gitignore...{Style.RESET_ALL}")

        gitignore_content = """# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual Environment
venv/
ENV/
env/
.venv/

# IDE
.vscode/
.idea/
*.swp
*.swo
*~
.DS_Store

# Logs
*.log
logs/*.log

# Output Files
data/exports/*.csv
data/exports/*.xlsx
data/raw/*
data/processed/*
!data/exports/.gitkeep
!data/raw/.gitkeep
!data/processed/.gitkeep

# Temporary Files
*.tmp
*.bak
.checkpoint
*.checkpoint

# Environment
.env
.env.local

# Testing
.pytest_cache/
.coverage
htmlcov/

# Backup
.backup/

# OS
Thumbs.db
"""

        gitignore_path = self.project_root / '.gitignore'

        try:
            if self.dry_run:
                self.logger.info(
                    f"[DRY RUN] Would create/update: {gitignore_path}")
                return True

            with open(gitignore_path, 'w', encoding='utf-8') as f:
                f.write(gitignore_content)

            self.logger.info(f"Updated: {gitignore_path}")
            print(f"{Fore.GREEN}✓ .gitignore updated{Style.RESET_ALL}")
            return True

        except Exception as e:
            self.logger.error(f"Error updating .gitignore: {e}")
            return False

    def _confirm(self, message: str) -> bool:
        """Ask user for confirmation."""
        if self.force:
            return True

        response = input(
            f"{Fore.YELLOW}{message} (y/n): {Style.RESET_ALL}").lower()
        return response in ['y', 'yes']

    def _format_bytes(self, bytes_size: int) -> str:
        """Format bytes as human-readable string."""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.1f} {unit}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f} TB"

    def print_summary(self):
        """Print cleanup summary."""
        print(f"\n{Fore.CYAN}{'═' * 63}")
        print(f"{Fore.GREEN}{Style.BRIGHT}Cleanup Complete!{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'═' * 63}{Style.RESET_ALL}\n")

        # Files removed
        if self.stats.files_removed:
            print(f"{Fore.YELLOW}Files Removed:{Style.RESET_ALL}")
            for category, count in self.stats.files_removed.items():
                print(f"  • {category}: {Fore.RED}{count}{Style.RESET_ALL}")
            print()

        # Files moved
        if self.stats.files_moved:
            print(f"{Fore.YELLOW}Files Moved:{Style.RESET_ALL}")
            for category, count in self.stats.files_moved.items():
                print(f"  • {category}: {Fore.CYAN}{count}{Style.RESET_ALL}")
            print()

        # Directories created
        if self.stats.dirs_created:
            print(f"{Fore.YELLOW}Directories Created:{Style.RESET_ALL}")
            for directory in self.stats.dirs_created[:5]:  # Show first 5
                print(f"  • {directory}")
            if len(self.stats.dirs_created) > 5:
                print(f"  • ... and {len(self.stats.dirs_created) - 5} more")
            print()

        # Space freed
        if self.stats.space_freed > 0:
            print(
                f"{Fore.YELLOW}Space Freed: {Fore.GREEN}{self._format_bytes(self.stats.space_freed)}{Style.RESET_ALL}\n")

        # Backup location
        if self.stats.backup_location:
            print(
                f"{Fore.YELLOW}Backup created: {Fore.CYAN}{self.stats.backup_location}{Style.RESET_ALL}\n")

        # Project status
        print(f"{Fore.YELLOW}Project Structure:{Style.RESET_ALL}")
        print(f"  {Fore.GREEN}✓{Style.RESET_ALL} All core files in place")
        print(f"  {Fore.GREEN}✓{Style.RESET_ALL} Organized directory structure")
        print(f"  {Fore.GREEN}✓{Style.RESET_ALL} .gitignore updated")

        print(f"\n{Fore.CYAN}{'═' * 63}{Style.RESET_ALL}\n")

    def run_all(self):
        """Run all cleanup operations."""
        print(f"\n{Fore.CYAN}{Style.BRIGHT}Running Full Cleanup...{Style.RESET_ALL}")

        if not self.force and not self.dry_run:
            if not self._confirm("Run full cleanup?"):
                print(f"{Fore.YELLOW}Cleanup cancelled{Style.RESET_ALL}")
                return

        self.clean_test_outputs()
        self.clean_documentation()
        self.clean_test_files()
        self.organize_logs()
        self.clean_cache()
        self.organize_output()
        self.create_project_structure()
        self.generate_gitignore()

        self.print_summary()

    def run_aggressive(self):
        """Run aggressive cleanup (removes all non-essential files)."""
        print(
            f"\n{Fore.RED}{Style.BRIGHT}⚠ AGGRESSIVE CLEANUP MODE{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}This will remove:{Style.RESET_ALL}")
        print("  • All test outputs (CSV, XLSX)")
        print("  • All logs")
        print("  • All cache files")
        print("  • All markdown files except README.md")
        print("  • All checkpoint files")
        print()

        if not self._confirm("Continue with aggressive cleanup?"):
            print(f"{Fore.YELLOW}Cleanup cancelled{Style.RESET_ALL}")
            return

        # Run normal cleanup first
        self.clean_test_outputs()
        self.clean_cache()

        # Remove all logs
        logs_dir = self.project_root / 'logs'
        if logs_dir.exists():
            for log_file in logs_dir.glob('*.log'):
                self._safe_remove(log_file)

        # Remove all checkpoints
        for checkpoint in self.project_root.rglob('*.checkpoint'):
            self._safe_remove(checkpoint)

        # Move all .md files except README
        self.clean_documentation()

        self.create_project_structure()
        self.generate_gitignore()

        self.print_summary()


def interactive_mode(cleanup: ProjectCleanup):
    """Run cleanup in interactive mode."""
    while True:
        print(f"\n{Fore.CYAN}{'═' * 63}")
        print(f"{Fore.GREEN}{Style.BRIGHT}Project Cleanup Menu{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'═' * 63}{Style.RESET_ALL}\n")

        print(f"{Fore.WHITE}1.{Style.RESET_ALL} Clean test outputs (CSV/XLSX in root)")
        print(f"{Fore.WHITE}2.{Style.RESET_ALL} Organize documentation")
        print(f"{Fore.WHITE}3.{Style.RESET_ALL} Organize tests")
        print(f"{Fore.WHITE}4.{Style.RESET_ALL} Clean cache")
        print(f"{Fore.WHITE}5.{Style.RESET_ALL} Organize logs")
        print(f"{Fore.WHITE}6.{Style.RESET_ALL} Full cleanup (all of above)")
        print(
            f"{Fore.WHITE}7.{Style.RESET_ALL} {Fore.RED}Aggressive cleanup{Style.RESET_ALL}")
        print(f"{Fore.WHITE}8.{Style.RESET_ALL} Create project structure")
        print(f"{Fore.WHITE}9.{Style.RESET_ALL} Update .gitignore")
        print(f"{Fore.WHITE}0.{Style.RESET_ALL} Exit")

        choice = input(
            f"\n{Fore.CYAN}Choose option: {Style.RESET_ALL}").strip()

        if choice == '1':
            cleanup.clean_test_outputs()
        elif choice == '2':
            cleanup.clean_documentation()
        elif choice == '3':
            cleanup.clean_test_files()
        elif choice == '4':
            cleanup.clean_cache()
        elif choice == '5':
            cleanup.organize_logs()
        elif choice == '6':
            cleanup.run_all()
        elif choice == '7':
            cleanup.run_aggressive()
        elif choice == '8':
            cleanup.create_project_structure()
        elif choice == '9':
            cleanup.generate_gitignore()
        elif choice == '0':
            print(f"\n{Fore.GREEN}Goodbye!{Style.RESET_ALL}\n")
            break
        else:
            print(f"\n{Fore.RED}Invalid choice{Style.RESET_ALL}")


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser."""
    parser = argparse.ArgumentParser(
        description='Project Cleanup and Organization Script',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                          # Interactive mode
  %(prog)s --all                    # Run all cleanup operations
  %(prog)s --outputs --docs         # Clean outputs and organize docs
  %(prog)s --dry-run --all          # Show what would be done
  %(prog)s --aggressive --force     # Aggressive cleanup without prompts

Categories:
  --all         Run all cleanup operations
  --outputs     Clean test outputs (CSV/XLSX in root)
  --docs        Organize documentation files
  --tests       Organize test files
  --cache       Clean Python cache
  --logs        Organize log files

Options:
  --dry-run     Show what would be done without doing it
  --force       Skip confirmation prompts
  --verbose     Enable verbose logging
  --aggressive  Remove all non-essential files (with confirmation)
        """
    )

    # Operations
    parser.add_argument('--all', action='store_true',
                        help='Run all cleanup operations')
    parser.add_argument('--outputs', action='store_true',
                        help='Clean test outputs')
    parser.add_argument('--docs', action='store_true',
                        help='Organize documentation')
    parser.add_argument('--tests', action='store_true',
                        help='Organize test files')
    parser.add_argument('--cache', action='store_true',
                        help='Clean Python cache')
    parser.add_argument('--logs', action='store_true',
                        help='Organize log files')
    parser.add_argument('--aggressive', action='store_true',
                        help='Aggressive cleanup')

    # Options
    parser.add_argument('--dry-run', action='store_true',
                        help='Show what would be done')
    parser.add_argument('--force', action='store_true',
                        help='Skip confirmations')
    parser.add_argument('--verbose', '-v',
                        action='store_true', help='Verbose logging')

    return parser


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    # Create cleanup manager
    cleanup = ProjectCleanup(
        dry_run=args.dry_run,
        force=args.force,
        verbose=args.verbose
    )

    # Check if any operation specified
    has_operation = any([
        args.all, args.outputs, args.docs, args.tests,
        args.cache, args.logs, args.aggressive
    ])

    # Run operations
    if not has_operation:
        # Interactive mode
        interactive_mode(cleanup)
    else:
        # Command-line mode
        if args.aggressive:
            cleanup.run_aggressive()
        elif args.all:
            cleanup.run_all()
        else:
            # Run selected operations
            if args.outputs:
                cleanup.clean_test_outputs()
            if args.docs:
                cleanup.clean_documentation()
            if args.tests:
                cleanup.clean_test_files()
            if args.cache:
                cleanup.clean_cache()
            if args.logs:
                cleanup.organize_logs()

            # Always create structure and update gitignore
            cleanup.create_project_structure()
            cleanup.generate_gitignore()

            cleanup.print_summary()


if __name__ == "__main__":
    main()
