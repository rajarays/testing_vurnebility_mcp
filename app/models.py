from datetime import datetime, timezone

from flask_sqlalchemy import SQLAlchemy


db = SQLAlchemy()


class Repository(db.Model):
    __tablename__ = "repositories"

    id = db.Column(db.Integer, primary_key=True)
    github_url = db.Column(db.Text, unique=True, nullable=False)
    owner = db.Column(db.Text, nullable=False)
    repo_name = db.Column(db.Text, nullable=False)
    primary_language = db.Column(db.Text)
    stars_count = db.Column(db.Integer, default=0)
    forks_count = db.Column(db.Integer, default=0)
    open_issues_count = db.Column(db.Integer, default=0)
    total_issues_count = db.Column(db.Integer, default=0)
    last_commit_date = db.Column(db.DateTime)
    contributor_count = db.Column(db.Integer, default=0)
    has_ci = db.Column(db.Boolean, default=False)
    license_name = db.Column(db.Text)
    default_branch = db.Column(db.Text, default="main")
    security_score = db.Column(db.Float, default=0)
    maintainability_score = db.Column(db.Float, default=0)
    documentation_score = db.Column(db.Float, default=0)
    composite_score = db.Column(db.Float, default=0)
    quality_label = db.Column(db.Text, default="Critical")
    analyzed_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    security_issues = db.relationship(
        "SecurityIssue", backref="repository", cascade="all, delete-orphan"
    )
    maintainability_issues = db.relationship(
        "MaintainabilityIssue", backref="repository", cascade="all, delete-orphan"
    )

    def to_dict(self, include_issues=False):
        data = {
            "id": self.id,
            "github_url": self.github_url,
            "owner": self.owner,
            "repo_name": self.repo_name,
            "primary_language": self.primary_language,
            "stars_count": self.stars_count,
            "forks_count": self.forks_count,
            "open_issues_count": self.open_issues_count,
            "total_issues_count": self.total_issues_count,
            "last_commit_date": self.last_commit_date.isoformat() if self.last_commit_date else None,
            "contributor_count": self.contributor_count,
            "has_ci": self.has_ci,
            "license_name": self.license_name,
            "security_score": round(self.security_score, 2),
            "maintainability_score": round(self.maintainability_score, 2),
            "documentation_score": round(self.documentation_score, 2),
            "composite_score": round(self.composite_score, 2),
            "quality_label": self.quality_label,
            "analyzed_at": self.analyzed_at.isoformat() if self.analyzed_at else None,
        }
        if include_issues:
            data["security_issues"] = [issue.to_dict() for issue in self.security_issues]
            data["maintainability_issues"] = [issue.to_dict() for issue in self.maintainability_issues]
        return data


class SecurityIssue(db.Model):
    __tablename__ = "security_issues"

    id = db.Column(db.Integer, primary_key=True)
    repo_id = db.Column(db.Integer, db.ForeignKey("repositories.id"), nullable=False)
    issue_type = db.Column(db.Text, nullable=False)
    severity = db.Column(db.Text, nullable=False)
    file_path = db.Column(db.Text)
    line_number = db.Column(db.Integer)
    description = db.Column(db.Text, nullable=False)
    cwe_id = db.Column(db.Text)

    def to_dict(self):
        return {
            "id": self.id,
            "issue_type": self.issue_type,
            "severity": self.severity,
            "file_path": self.file_path,
            "line_number": self.line_number,
            "description": self.description,
            "cwe_id": self.cwe_id,
        }


class MaintainabilityIssue(db.Model):
    __tablename__ = "maintainability_issues"

    id = db.Column(db.Integer, primary_key=True)
    repo_id = db.Column(db.Integer, db.ForeignKey("repositories.id"), nullable=False)
    issue_type = db.Column(db.Text, nullable=False)
    file_path = db.Column(db.Text)
    function_name = db.Column(db.Text)
    metric_value = db.Column(db.Float)
    threshold = db.Column(db.Float)

    def to_dict(self):
        return {
            "id": self.id,
            "issue_type": self.issue_type,
            "file_path": self.file_path,
            "function_name": self.function_name,
            "metric_value": self.metric_value,
            "threshold": self.threshold,
        }
