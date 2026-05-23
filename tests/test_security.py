from app.analyzers.security import SecurityAnalyzer
from app.domain import RepoData, RepoMeta


def test_security_detects_secret(tmp_path):
    file_path = tmp_path / "server.py"
    file_path.write_text("OPENAI_API_KEY = 'sk-test_123456789abcdef'\n", encoding="utf-8")
    repo = RepoData(
        meta=RepoMeta("https://github.com/a/b", "a", "b"),
        local_path=tmp_path,
        py_files=[file_path],
        all_code_files=[file_path],
        all_files=[file_path],
    )

    result = SecurityAnalyzer().analyze(repo)

    assert result.score < 100
    assert result.findings[0].issue_type == "credential_exposure"
