#!/usr/bin/env python3
"""Mirrors KickPi's newest rk356x Linux SDK, when new, to sormy/swt6621s as a branch: the SWT6621S
driver and firmware, each SDK commit touching them as one commit, and the README updated."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

RCLONE_FOLDER = "kickpi:linux"
RELEASE = re.compile(r"^rk356x-linux-\d{10}$")
REPO = "https://github.com/sormy/swt6621s.git"
BRANCH_PREFIX = "kickpi-"
PATHS = ("external/rkwifibt/drivers/ea6x21qx", "external/rkwifibt/firmware/seekwave/ea6x21qx")
GENVER = "external/rkwifibt/drivers/ea6x21qx/drivers/swt6621s_wifi/genver.pl"
SKW_VERSION = re.compile(r'^\$skw_version = "([^"]+)";$', re.M)
TRAILER = re.compile(r"^KickPi SDK \S+ commit ([0-9a-f]{40})$", re.M)
TRAILER_GREP = "^KickPi SDK .+ commit [0-9a-f]{40}$"
MD5 = re.compile(r"\b[0-9a-f]{32}\b")
CELL_SEPARATOR = re.compile(r"(?<!\\)\|")
HISTORY = "## History"
WORK = Path.home() / ".cache/swt6621s-mirror"
CHUNK = 8 << 20


@dataclass(frozen=True)
class SdkCommit:
    sha: str
    author: str
    email: str
    date: str
    message: str

    @property
    def subject(self) -> str:
        return self.message.splitlines()[0]


def run(*args: str, cwd: Path | None = None, env: dict[str, str] | None = None) -> str:
    done = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{' '.join(args)} failed:\n{done.stderr.strip()}")
    return done.stdout.strip()


def newest_release(names: list[str]) -> str | None:
    """Release names end in a date and hour, so the newest sorts last."""
    return max((n for n in names if RELEASE.match(n)), default=None)


def driver_version(genver: str) -> str:
    match = SKW_VERSION.search(genver)
    if not match:
        raise SystemExit("genver.pl names no $skw_version")
    return match.group(1)


def align_table(lines: list[str]) -> list[str]:
    rows = [[c.strip() for c in CELL_SEPARATOR.split(line.strip()[1:-1])] for line in lines]
    widths = [max(len(r[i]) for r in rows if not set(r[i]) <= {"-"}) for i in range(len(rows[0]))]
    out = []
    for row in rows:
        if all(set(c) <= {"-"} for c in row):
            row = ["-" * w for w in widths]
        out.append("| " + " | ".join(c.ljust(w) for c, w in zip(row, widths)) + " |")
    return out


def with_history(readme: str, rows: list[str]) -> str:
    """The README with rows added to the table under its History heading."""
    lines = readme.split("\n")
    start = next(
        i for i, line in enumerate(lines) if line.startswith("|") and i > lines.index(HISTORY)
    )
    end = next(i for i in range(start, len(lines)) if not lines[i].startswith("|"))
    return "\n".join(lines[:start] + align_table(lines[start:end] + rows) + lines[end:])


def history_row(here: str, commit: SdkCommit) -> str:
    change = commit.subject.replace("|", "\\|")
    return f"| `{here}` | `{commit.sha[:10]}` | {commit.date[:10]} | {change} |"


def updated_readme(
    readme: str, old: tuple[str, str, str], new: tuple[str, str, str], rows: list[str]
) -> str:
    """old and new are (release, md5, driver version)."""
    for before, after in zip(old, new):
        readme = readme.replace(before, after)
    return with_history(readme, rows) if rows else readme


class Sdk:
    """The SDK's git repository, unpacked from KickPi's tarball once its MD5 matches."""

    def __init__(self, release: str):
        self.release = release
        self.root = WORK / release / "sdk"
        self.git_dir = self.root / ".git"
        self.verified = self.root / ".md5-verified"

    def fetch(self) -> str:
        expected = run("rclone", "cat", self.remote(".tar.gz.md5sum")).split()[0]
        if self.verified.exists() and self.verified.read_text() == expected:
            return expected
        shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir(parents=True)
        md5 = hashlib.md5()
        source = subprocess.Popen(["rclone", "cat", self.remote(".tar.gz")], stdout=subprocess.PIPE)
        sink = subprocess.Popen(
            ["tar", "-xzf", "-", "-C", str(self.root), ".git"], stdin=subprocess.PIPE
        )
        assert source.stdout and sink.stdin
        while chunk := source.stdout.read(CHUNK):
            md5.update(chunk)
            sink.stdin.write(chunk)
        sink.stdin.close()
        if source.wait() or sink.wait():
            raise SystemExit(f"{self.release}: download or unpack failed")
        if md5.hexdigest() != expected:
            raise SystemExit(f"{self.release}: MD5 {md5.hexdigest()}, KickPi's {expected}")
        self.verified.write_text(expected)
        return expected

    def remote(self, suffix: str) -> str:
        return f"{RCLONE_FOLDER}/{self.release}/{self.release}{suffix}"

    def git(self, *args: str) -> str:
        return run("git", "--git-dir", str(self.git_dir), *args)

    def commits_since(self, sha: str) -> list[SdkCommit]:
        if subprocess.run(
            [
                "git",
                "--git-dir",
                str(self.git_dir),
                "merge-base",
                "--is-ancestor",
                sha,
                self.release,
            ]
        ).returncode:
            raise SystemExit(f"{sha} is not in {self.release}'s history: KickPi rewrote it")
        shas = self.git(
            "rev-list", "--reverse", "--no-merges", f"{sha}..{self.release}", "--", *PATHS
        )
        return [self.commit(s) for s in shas.split()]

    def commit(self, sha: str) -> SdkCommit:
        author, email, date, message = self.git(
            "log", "-1", "--format=%an%x00%ae%x00%aI%x00%B", sha
        ).split("\0")
        return SdkCommit(sha, author, email, date, message.strip())

    def tree(self, path: str) -> str:
        return self.git("rev-parse", f"{self.release}:{path}")


class Mirror:
    """A clone of sormy/swt6621s, on its newest KickPi branch."""

    def __init__(self, release: str, remote_branches: list[str]):
        self.root = WORK / release / "mirror"
        shutil.rmtree(self.root, ignore_errors=True)
        latest = max(b for b in remote_branches if b.startswith(BRANCH_PREFIX))
        self.release = latest.removeprefix(BRANCH_PREFIX)
        run("git", "clone", "-q", "--branch", latest, REPO, str(self.root))

    def git(self, *args: str, env: dict[str, str] | None = None) -> str:
        return run("git", *args, cwd=self.root, env=env)

    def last_import(self, base: str) -> tuple[str, str]:
        """The newest imported commit at or before base, and the SDK commit it imported."""
        here = self.git("log", "-1", "--format=%H", "-E", "--grep", TRAILER_GREP, base)
        match = TRAILER.search(self.git("log", "-1", "--format=%B", here))
        if not match:
            raise SystemExit(f"no imported commit at or before {base}")
        return here, match.group(1)

    def commit(self, message: str, author: SdkCommit | None = None) -> str:
        """Committed by git's configured identity; authored by the SDK commit's author if given."""
        env = os.environ.copy()
        if author:
            env |= {
                "GIT_AUTHOR_NAME": author.author,
                "GIT_AUTHOR_EMAIL": author.email,
                "GIT_AUTHOR_DATE": author.date,
            }
        self.git("commit", "-q", "--allow-empty", "-m", message, env=env)
        return self.git("rev-parse", "--short", "HEAD")

    def take(self, sdk: Sdk, sha: str) -> None:
        """The driver paths as they are at the SDK's commit sha."""
        self.git("rm", "-r", "-q", "--ignore-unmatch", *PATHS)
        archive = subprocess.Popen(
            ["git", "--git-dir", str(sdk.git_dir), "archive", sha, "--", *PATHS],
            stdout=subprocess.PIPE,
        )
        subprocess.run(["tar", "-x", "-C", str(self.root)], stdin=archive.stdout, check=True)
        if archive.wait():
            raise SystemExit(f"git archive {sha} failed")
        self.git("add", "-A", *PATHS)


def remote_branches() -> list[str]:
    heads = run("git", "ls-remote", "--heads", REPO)
    return [line.split("refs/heads/")[1] for line in heads.splitlines()]


def releases() -> list[str]:
    entries = json.loads(run("rclone", "lsjson", "--dirs-only", RCLONE_FOLDER))
    return [e["Name"] for e in entries]


def mirror(release: str, base: str, push: bool) -> None:
    branches = remote_branches()
    branch = BRANCH_PREFIX + release
    if branch in branches and push:
        print(f"{branch} is already mirrored")
        return
    sdk = Sdk(release)
    md5 = sdk.fetch()
    repo = Mirror(release, branches)
    readme = repo.root.joinpath("README.md").read_text()
    old_version = driver_version(repo.root.joinpath(GENVER).read_text())
    here, last = repo.last_import(base)
    old_md5 = MD5.search(readme)
    assert old_md5
    repo.git("checkout", "-q", "--detach", here)
    rows = []
    for commit in sdk.commits_since(last):
        repo.take(sdk, commit.sha)
        trailer = f"KickPi SDK {release} commit {commit.sha}"
        short = repo.commit(f"{commit.message}\n\n{trailer}", commit)
        rows.append(history_row(short, commit))
        print(f"{short} {commit.sha[:10]} {commit.subject}")
    for path in PATHS:
        if repo.git("rev-parse", f"HEAD:{path}") != sdk.tree(path):
            raise SystemExit(f"{path} differs from {release}'s")
    version = driver_version(sdk.git("show", f"{release}:{GENVER}"))
    new_readme = updated_readme(
        readme, (repo.release, old_md5.group(0), old_version), (release, md5, version), rows
    )
    repo.root.joinpath("README.md").write_text(new_readme)
    repo.git("add", "README.md")
    repo.commit(f"README: KickPi's {release}")
    if push:
        repo.git("push", "-q", "origin", f"HEAD:refs/heads/{branch}")
        shutil.rmtree(WORK / release)
        print(f"{branch} pushed: {len(rows)} SDK commits")
    else:
        print(f"{branch} built in {repo.root}, not pushed")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", help="an SDK release, not the newest")
    parser.add_argument("--base", default="HEAD", help="import after this mirror commit")
    parser.add_argument("--no-push", dest="push", action="store_false")
    args = parser.parse_args()
    release = args.release or newest_release(releases())
    if not release:
        sys.exit(f"no release in {RCLONE_FOLDER}")
    mirror(release, args.base, args.push)


if __name__ == "__main__":
    main()
