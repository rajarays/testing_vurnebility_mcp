from datetime import datetime, timedelta, timezone

from flask import current_app

from app.analyzers.documentation import DocumentationAnalyzer
from app.analyzers.maintainability import MaintainabilityAnalyzer
from app.analyzers.security import SecurityAnalyzer
from app.models import MaintainabilityIssue, Repository, SecurityIssue, db
from app.services.collector import CollectionError, DataCollector
from app.services.scoring import composite_score, quality_label


class AnalysisPipeline:
    def analyze(self, repo_url: str, force: bool = False) -> Repository:
        cached = Repository.query.filter_by(github_url=repo_url).first()
        ttl = timedelta(hours=current_app.config["CACHE_TTL_HOURS"])
        now = datetime.now(timezone.utc)
        if cached and not force and cached.analyzed_at:
            analyzed_at = cached.analyzed_at
            if analyzed_at.tzinfo is None:
                analyzed_at = analyzed_at.replace(tzinfo=timezone.utc)
            if now - analyzed_at < ttl:
                return cached

        collector = DataCollector(
            cache_dir=current_app.config["REPO_CACHE_DIR"],
            min_stars=current_app.config["MIN_STARS"],
        )
        repo_data = collector.collect(repo_url)
        security = SecurityAnalyzer().analyze(repo_data)
        maintainability = MaintainabilityAnalyzer().analyze(repo_data)
        documentation = DocumentationAnalyzer().analyze(repo_data)
        cqs, penalties = composite_score(security, maintainability, documentation, repo_data)

        repo = cached or Repository(github_url=repo_url)
        repo.owner = repo_data.meta.owner
        repo.repo_name = repo_data.meta.repo_name
        repo.primary_language = repo_data.meta.primary_language
        repo.stars_count = repo_data.meta.stars_count
        repo.forks_count = repo_data.meta.forks_count
        repo.open_issues_count = repo_data.meta.open_issues_count
        repo.total_issues_count = repo_data.meta.total_issues_count
        repo.last_commit_date = repo_data.meta.last_commit_date
        repo.contributor_count = repo_data.meta.contributor_count
        repo.has_ci = repo_data.meta.has_ci
        repo.license_name = repo_data.meta.license_name
        repo.default_branch = repo_data.meta.default_branch
        repo.security_score = security.score
        repo.maintainability_score = maintainability.score
        repo.documentation_score = documentation.score
        repo.composite_score = cqs
        repo.quality_label = quality_label(cqs)
        repo.analyzed_at = now

        repo.security_issues.clear()
        repo.maintainability_issues.clear()
        for finding in security.findings:
            repo.security_issues.append(
                SecurityIssue(
                    issue_type=finding.issue_type,
                    severity=finding.severity,
                    file_path=finding.file_path,
                    line_number=finding.line_number,
                    description=finding.description,
                    cwe_id=finding.cwe_id,
                )
            )
        for finding in maintainability.findings:
            repo.maintainability_issues.append(
                MaintainabilityIssue(
                    issue_type=finding.issue_type,
                    file_path=finding.file_path,
                    function_name=finding.function_name,
                    metric_value=finding.metric_value,
                    threshold=finding.threshold,
                )
            )

        if penalties:
            for penalty in penalties:
                repo.security_issues.append(
                    SecurityIssue(
                        issue_type="hard_penalty",
                        severity="CRITICAL",
                        file_path="",
                        line_number=None,
                        description=penalty,
                    )
                )

        db.session.add(repo)
        db.session.commit()
        return repo


def analyze_repo(repo_url: str, force: bool = False) -> Repository:
    try:
        return AnalysisPipeline().analyze(repo_url, force=force)
    except CollectionError:
        raise
