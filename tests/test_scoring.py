from datetime import datetime, timezone

from app.domain import DimensionResult, Finding, RepoData, RepoMeta
from app.services.scoring import composite_score, quality_label


def test_quality_label_boundaries():
    assert quality_label(80) == "Excellent"
    assert quality_label(60) == "Good"
    assert quality_label(40) == "Fair"
    assert quality_label(20) == "Poor"
    assert quality_label(19.9) == "Critical"


def test_composite_hard_penalty_for_credentials(tmp_path):
    meta = RepoMeta(
        github_url="https://github.com/a/b",
        owner="a",
        repo_name="b",
        last_commit_date=datetime.now(timezone.utc),
    )
    repo_data = RepoData(meta=meta, local_path=tmp_path)
    security = DimensionResult(90, [Finding("credential_exposure", "BLOCKER", "a.py", 1, "secret")])
    maintainability = DimensionResult(90, [])
    documentation = DimensionResult(90, [])

    score, penalties = composite_score(security, maintainability, documentation, repo_data)

    assert score == 30
    assert penalties
