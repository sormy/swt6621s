"""mirror.py: the newest release picked, and the README carried to it."""

from __future__ import annotations

import unittest

from mirror import (
    SdkCommit,
    align_table,
    driver_version,
    history_row,
    newest_release,
    updated_readme,
)

OLD = ("rk356x-linux-2026092909", "d4afc991e1c5eb79ce9735c593f8e664", "2.0.260303.eb237de")
NEW = ("rk356x-linux-2027010112", "0123456789abcdef0123456789abcdef", "2.0.261201.0a1b2c3")
README = """# SWT6621S

| Item    | Value                                                                      |
| ------- | -------------------------------------------------------------------------- |
| Tarball | `rk356x-linux-2026092909.tar.gz`                                           |
| MD5     | `d4afc991e1c5eb79ce9735c593f8e664`, as in KickPi's `rk356x-linux-2026092909.tar.gz.md5sum` |
| Driver  | `swt6621s_dev` `2.0.260303.eb237de`, from `genver.pl`                      |

## History

| Here      | SDK          | Date       | Change               |
| --------- | ------------ | ---------- | -------------------- |
| `b731712` | `b9adaf98f3` | 2025-07-07 | driver added         |

## Checking it

```sh
md5sum rk356x-linux-2026092909.tar.gz
```
"""
COMMIT = SdkCommit(
    "a" * 40, "xie", "x@example.com", "2026-11-02T03:04:05+08:00", "fix: a | b\n\nbody"
)


class NewestRelease(unittest.TestCase):
    def test_newest_by_name(self) -> None:
        names = ["rk356x-linux-2026060111", "rk356x-linux-2026092909", "rk356x-linux-2026051515"]
        self.assertEqual(newest_release(names), "rk356x-linux-2026092909")

    def test_other_folders_ignored(self) -> None:
        names = ["rootfs", "rk-linux6.1-2026091606", "rk356x-linux-2026092909-old"]
        self.assertIsNone(newest_release(names))


class DriverVersion(unittest.TestCase):
    def test_read(self) -> None:
        genver = '$skw_branch = "swt6621s_dev";\n$skw_version = "2.0.260303.eb237de";\n'
        self.assertEqual(driver_version(genver), "2.0.260303.eb237de")

    def test_missing_refused(self) -> None:
        with self.assertRaises(SystemExit):
            driver_version('$skw_branch = "swt6621s_dev";\n')


class Readme(unittest.TestCase):
    def test_release_md5_and_version_replaced_everywhere(self) -> None:
        readme = updated_readme(README, OLD, NEW, [])
        for before, after in zip(OLD, NEW):
            self.assertNotIn(before, readme)
            self.assertIn(after, readme)

    def test_rows_appended_and_aligned(self) -> None:
        readme = updated_readme(README, OLD, NEW, [history_row("1234567", COMMIT)])
        table = [line for line in readme.split("\n## History\n")[1].splitlines() if line[:1] == "|"]
        self.assertEqual(len(table), 4)
        self.assertEqual(len({len(line) for line in table}), 1)
        self.assertIn(r"| `1234567` | `aaaaaaaaaa` | 2026-11-02 | fix: a \| b  |", table[3])

    def test_no_rows_leaves_history(self) -> None:
        self.assertIn(
            "| `b731712` | `b9adaf98f3` | 2025-07-07 | driver added         |",
            updated_readme(README, OLD, NEW, []),
        )


class AlignTable(unittest.TestCase):
    def test_separator_follows_widths(self) -> None:
        self.assertEqual(
            align_table(["| a | b |", "| - | - |", "| long | x |"]),
            ["| a    | b |", "| ---- | - |", "| long | x |"],
        )


if __name__ == "__main__":
    unittest.main()
