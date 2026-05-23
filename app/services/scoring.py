from app.domain import DimensionResult, RepoData
from app.services.collector import days_since


def quality_label(score: float) -> str:
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Good"
    if score >= 40:
        return "Fair"
    if score >= 20:
        return "Poor"
    return "Critical"


def composite_score(security: DimensionResult, maintainability: DimensionResult, documentation: DimensionResult, repo_data: RepoData) -> tuple[float, list[str]]:
    score = 0.40 * security.score + 0.35 * maintainability.score + 0.25 * documentation.score
    penalties = []

    if any(f.issue_type == "credential_exposure" for f in security.findings):
        score = min(score, 30.0)
        penalties.append("CQS dikap maksimum 30 karena credential exposure.")
    if any(f.issue_type == "tool_poisoning" for f in security.findings):
        score = min(score, 25.0)
        penalties.append("CQS dikap maksimum 25 karena tool poisoning.")
    if any(f.issue_type == "transport_security" for f in security.findings):
        score -= 15.0
        penalties.append("CQS dikurangi 15 karena TLS verification bypass.")
    if (days_since(repo_data.meta.last_commit_date) or 0) > 365:
        score -= 10.0
        penalties.append("CQS dikurangi 10 karena repository tidak aktif lebih dari 1 tahun.")

    return max(0.0, min(100.0, score)), penalties
