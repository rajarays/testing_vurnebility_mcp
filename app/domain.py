from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path


@dataclass
class RepoMeta:
    github_url: str
    owner: str
    repo_name: str
    primary_language: str | None = None
    stars_count: int = 0
    forks_count: int = 0
    open_issues_count: int = 0
    total_issues_count: int = 0
    last_commit_date: datetime | None = None
    contributor_count: int = 0
    has_ci: bool = False
    license_name: str | None = None
    default_branch: str = "main"
    readme_text: str = ""


@dataclass
class RepoData:
    meta: RepoMeta
    local_path: Path
    py_files: list[Path] = field(default_factory=list)
    ts_files: list[Path] = field(default_factory=list)
    js_files: list[Path] = field(default_factory=list)
    all_code_files: list[Path] = field(default_factory=list)
    all_files: list[Path] = field(default_factory=list)


@dataclass
class Finding:
    issue_type: str
    severity: str
    file_path: str
    line_number: int | None
    description: str
    cwe_id: str | None = None
    function_name: str | None = None
    metric_value: float | None = None
    threshold: float | None = None


@dataclass
class DimensionResult:
    score: float
    findings: list[Finding] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
