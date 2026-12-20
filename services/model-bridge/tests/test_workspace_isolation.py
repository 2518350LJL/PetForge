"""Regression tests for PetForge's local test-artifact boundaries.

Run from the repository root:
    python -I -B -m unittest discover -s services/model-bridge/tests -p "test_workspace_isolation.py" -v

The checks use virtual paths only. They do not create probe files, read saves,
or call any model/service.
"""

import subprocess
import unittest
from pathlib import Path

SERVICE_RELATIVE_DIR = Path("services") / "model-bridge"


def _find_repo_root(start):
    """Find the repository by walking up from this test file."""
    for candidate in (start, *start.parents):
        if (candidate / ".git").exists():
            return candidate
    raise RuntimeError(f"cannot find a Git repository above {start}")


REPO_ROOT = _find_repo_root(Path(__file__).resolve().parent)


class WorkspaceIsolationTests(unittest.TestCase):
    """Pin the ignored/allowed boundary for PetForge test artifacts."""

    def _check_ignore(self, service_relative_path, verbose=False):
        """Run git check-ignore for a path that is relative to services/model-bridge."""
        git_relative_path = (
            SERVICE_RELATIVE_DIR / service_relative_path
        ).as_posix()
        command = ["git", "-C", str(REPO_ROOT), "check-ignore", "--no-index"]
        command.append("-v" if verbose else "--quiet")
        command.extend(["--", git_relative_path])
        try:
            result = subprocess.run(
                command,
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except OSError as exc:
            self.fail(
                "git could not be executed for check-ignore "
                f"({git_relative_path!r}): {exc}"
            )
        return result

    def _assert_ignored_by_project_gitignore(self, service_relative_path):
        """Require an ignored path and prove the matching source is root .gitignore."""
        quiet_result = self._check_ignore(service_relative_path)
        self.assertEqual(
            quiet_result.returncode,
            0,
            msg=(
                f"{service_relative_path!r} should be ignored; "
                f"git exit={quiet_result.returncode}, stderr={quiet_result.stderr!r}"
            ),
        )

        verbose_result = self._check_ignore(service_relative_path, verbose=True)
        self.assertEqual(
            verbose_result.returncode,
            0,
            msg=(
                f"verbose check should succeed for {service_relative_path!r}; "
                f"git exit={verbose_result.returncode}, "
                f"stderr={verbose_result.stderr!r}"
            ),
        )
        lines = [line for line in verbose_result.stdout.splitlines() if line]
        self.assertEqual(
            len(lines),
            1,
            msg=(
                "expected exactly one check-ignore -v match for "
                f"{service_relative_path!r}, got {verbose_result.stdout!r}"
            ),
        )
        source_field, separator, _matched_pattern = lines[0].partition("\t")
        self.assertEqual(
            separator,
            "\t",
            msg=f"unexpected check-ignore -v format: {lines[0]!r}",
        )
        source = source_field.split(":", 1)[0]
        source_path = (REPO_ROOT / source).resolve()
        self.assertEqual(
            source_path,
            (REPO_ROOT / ".gitignore").resolve(),
            msg=(
                f"{service_relative_path!r} was ignored by {source!r}; "
                "expected the repository root .gitignore"
            ),
        )

    def _assert_not_ignored(self, service_relative_path):
        """Require Git exit code exactly 1 (not ignored), never treat errors as allowed."""
        result = self._check_ignore(service_relative_path)
        self.assertEqual(
            result.returncode,
            1,
            msg=(
                f"{service_relative_path!r} must be allowed by Git ignore rules; "
                f"exit code 1 means not ignored, other values may be a Git failure; "
                f"got exit={result.returncode}, stderr={result.stderr!r}"
            ),
        )

    def test_pytest_cache_probe_is_ignored(self):
        self._assert_ignored_by_project_gitignore(
            ".pytest_cache/petforge-tests/probe"
        )

    def test_isolated_test_data_is_ignored(self):
        self._assert_ignored_by_project_gitignore(
            "data/isolated-test/probe.json"
        )

    def test_isolated_directory_has_no_tracked_files(self):
        result = subprocess.run(
            ["git", "ls-files", "--", "services/model-bridge/data/isolated-test/"],
            cwd=REPO_ROOT,
            capture_output=True,
            check=True,
        )
        self.assertEqual(result.stdout, b"")

    def test_balance_probe_is_not_ignored(self):
        self._assert_not_ignored("data/balance/probe.json")

    def test_this_test_file_is_not_ignored(self):
        self._assert_not_ignored("tests/test_workspace_isolation.py")


if __name__ == "__main__":
    unittest.main()
