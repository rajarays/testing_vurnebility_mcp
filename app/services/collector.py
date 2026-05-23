import base64
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import git
import requests

from app.domain import RepoData, RepoMeta


class CollectionError(Exception):
    pass


class DataCollector:
    def __init__(self, cache_dir: str, min_stars: int = 10, github_token: str | None = None):
        self.cache_dir = Path(cache_dir)
        self.min_stars = min_stars
        self.github_token = github_token or os.getenv("GITHUB_TOKEN")
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def collect(self, repo_url: str) -> RepoData:
        owner, repo = self.parse_url(repo_url)
        meta = self.fetch_metadata(owner, repo, repo_url)
        if meta.stars_count < self.min_stars:
            raise CollectionError(
                f"Repository hanya memiliki {meta.stars_count} stars; minimum {self.min_stars}."
            )

        local_path = self.clone_or_update(repo_url, owner, repo)
        all_files = [p for p in local_path.rglob("*") if p.is_file() and ".git" not in p.parts]
        py_files = self._filter_files(all_files, {".py"})
        ts_files = self._filter_files(all_files, {".ts", ".tsx"})
        js_files = self._filter_files(all_files, {".js", ".jsx", ".mjs", ".cjs"})
        all_code = py_files + ts_files + js_files
        return RepoData(meta, local_path, py_files, ts_files, js_files, all_code, all_files)

    @staticmethod
    def parse_url(repo_url: str) -> tuple[str, str]:
        parsed = urlparse(repo_url.strip())
        if parsed.netloc.lower() != "github.com":
            raise CollectionError("URL harus berasal dari github.com.")
        parts = [p for p in parsed.path.strip("/").split("/") if p]
        if len(parts) < 2:
            raise CollectionError("Format URL GitHub tidak valid.")
        repo = re.sub(r"\.git$", "", parts[1])
        return parts[0], repo

    def fetch_metadata(self, owner: str, repo: str, repo_url: str) -> RepoMeta:
        repo_json = self._get(f"https://api.github.com/repos/{owner}/{repo}")
        branch = repo_json.get("default_branch") or "main"
        commit_json = self._get(f"https://api.github.com/repos/{owner}/{repo}/commits/{branch}")
        contributors = self._get(f"https://api.github.com/repos/{owner}/{repo}/contributors?per_page=100")
        readme_text = self._fetch_readme(owner, repo)
        has_ci = self._has_ci(owner, repo)

        last_commit = None
        raw_date = (
            commit_json.get("commit", {})
            .get("committer", {})
            .get("date")
        )
        if raw_date:
            last_commit = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))

        return RepoMeta(
            github_url=repo_url,
            owner=owner,
            repo_name=repo,
            primary_language=repo_json.get("language"),
            stars_count=repo_json.get("stargazers_count", 0),
            forks_count=repo_json.get("forks_count", 0),
            open_issues_count=repo_json.get("open_issues_count", 0),
            total_issues_count=repo_json.get("open_issues_count", 0),
            last_commit_date=last_commit,
            contributor_count=len(contributors) if isinstance(contributors, list) else 0,
            has_ci=has_ci,
            license_name=(repo_json.get("license") or {}).get("spdx_id"),
            default_branch=branch,
            readme_text=readme_text,
        )

    def clone_or_update(self, repo_url: str, owner: str, repo: str) -> Path:
        target = self.cache_dir / f"{owner}__{repo}"
        if target.exists() and (target / ".git").exists():
            git.Repo(str(target)).remotes.origin.pull()
            return target
        if target.exists():
            shutil.rmtree(target)
        git.Repo.clone_from(repo_url, str(target), depth=1)
        return target

    def _get(self, url: str):
        headers = {"Accept": "application/vnd.github+json"}
        if self.github_token:
            headers["Authorization"] = f"Bearer {self.github_token}"
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code >= 400:
            raise CollectionError(f"GitHub API gagal ({response.status_code}): {url}")
        return response.json()

    def _fetch_readme(self, owner: str, repo: str) -> str:
        for name in ("README.md", "README.rst", "README.txt", "readme.md"):
            try:
                data = self._get(f"https://api.github.com/repos/{owner}/{repo}/contents/{name}")
            except CollectionError:
                continue
            content = data.get("content")
            if content:
                return base64.b64decode(content).decode("utf-8", errors="ignore")
        return ""

    def _has_ci(self, owner: str, repo: str) -> bool:
        ci_paths = [".github/workflows", ".travis.yml", ".circleci/config.yml"]
        for path in ci_paths:
            try:
                self._get(f"https://api.github.com/repos/{owner}/{repo}/contents/{path}")
                return True
            except CollectionError:
                continue
        return False

    @staticmethod
    def _filter_files(files: list[Path], extensions: set[str]) -> list[Path]:
        ignored = {"node_modules", ".venv", "venv", "dist", "build", "__pycache__"}
        return [p for p in files if p.suffix.lower() in extensions and not ignored.intersection(p.parts)]


def days_since(dt: datetime | None) -> int | None:
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - dt).days
