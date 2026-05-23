import ast
import re
from pathlib import Path

from app.domain import DimensionResult, Finding, RepoData


class DocumentationAnalyzer:
    def analyze(self, repo_data: RepoData) -> DimensionResult:
        readme = repo_data.meta.readme_text or self._read_local_readme(repo_data.local_path)
        readme_score = self._score_readme(readme)
        install_score = self._score_installation(readme)
        tool_score = self._score_tool_descriptions(repo_data)
        comment_score = self._score_comments(repo_data.all_code_files)
        license_score = 100.0 if repo_data.meta.license_name or self._has_file(repo_data.local_path, "LICENSE") else 0.0
        changelog_score = 100.0 if self._has_file(repo_data.local_path, "CHANGELOG.md") or self._has_versioning(repo_data.local_path) else 0.0

        score = (
            0.25 * readme_score
            + 0.25 * install_score
            + 0.25 * tool_score
            + 0.10 * comment_score
            + 0.10 * license_score
            + 0.05 * changelog_score
        )
        findings = []
        if readme_score < 75:
            findings.append(Finding("readme_incomplete", "MAJOR", "README", None, "README belum lengkap atau terlalu pendek."))
        if install_score < 75:
            findings.append(Finding("installation_guide_incomplete", "MAJOR", "README", None, "Panduan instalasi/setup belum lengkap."))
        if tool_score < 75:
            findings.append(Finding("tool_description_incomplete", "MAJOR", "", None, "Sebagian MCP tool belum memiliki deskripsi/docstring memadai."))

        return DimensionResult(
            score=max(0.0, min(100.0, score)),
            findings=findings,
            metrics={
                "readme_completeness": readme_score,
                "installation_guide": install_score,
                "tool_descriptions": tool_score,
                "code_comments": comment_score,
                "license": license_score,
                "changelog_versioning": changelog_score,
            },
        )

    @staticmethod
    def _score_readme(readme: str) -> float:
        if not readme:
            return 0.0
        score = 25.0
        if len(readme) > 500:
            score += 25
        if not re.search(r"(?i)(todo|placeholder|coming soon|lorem ipsum)", readme):
            score += 25
        if re.search(r"(?i)(mcp|model context protocol|server|tool)", readme):
            score += 25
        return min(100.0, score)

    @staticmethod
    def _score_installation(readme: str) -> float:
        checks = [
            re.search(r"(?i)(install|installation|setup|getting started)", readme),
            re.search(r"(?i)(prerequisite|requirements|dependencies|python|node|npm|pip)", readme),
            "```" in readme,
            re.search(r"(?i)(env|environment|api[_-]?key|token)", readme),
        ]
        return sum(25.0 for item in checks if item)

    def _score_tool_descriptions(self, repo_data: RepoData) -> float:
        tools = []
        for path in repo_data.py_files:
            tools.extend(self._python_tools(path))
        for path in repo_data.ts_files + repo_data.js_files:
            tools.extend(self._js_tools(path))
        if not tools:
            return 0.0
        good = sum(1 for item in tools if item)
        return good / len(tools) * 100.0

    @staticmethod
    def _python_tools(path: Path) -> list[bool]:
        try:
            tree = ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            return []
        results = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                decorators = [ast.unparse(dec) if hasattr(ast, "unparse") else "" for dec in node.decorator_list]
                if any(marker in dec for dec in decorators for marker in ("mcp.tool", "server.tool", "app.tool")):
                    doc = ast.get_docstring(node) or ""
                    has_params = bool(node.args.args) and any(arg.arg in doc for arg in node.args.args if arg.arg not in ("self", "cls"))
                    results.append(len(doc.strip()) > 20 and has_params)
        return results

    @staticmethod
    def _js_tools(path: Path) -> list[bool]:
        text = path.read_text(encoding="utf-8", errors="ignore")
        results = []
        for match in re.finditer(r"server\.(tool|setRequestHandler)\s*\((.{0,300})", text, re.DOTALL):
            snippet = match.group(2)
            results.append(len(snippet) > 60 and bool(re.search(r"['\"][^'\"]{20,}['\"]", snippet)))
        return results

    @staticmethod
    def _score_comments(files: list[Path]) -> float:
        total = 0
        comments = 0
        for path in files:
            for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
                stripped = line.strip()
                if not stripped:
                    continue
                total += 1
                if stripped.startswith("#") or stripped.startswith("//") or stripped.startswith("*"):
                    comments += 1
        if total == 0:
            return 0.0
        density = comments / total
        if density < 0.05:
            return 0.0
        if density < 0.15:
            return 60.0
        if density < 0.25:
            return 90.0
        return 100.0

    @staticmethod
    def _read_local_readme(path: Path) -> str:
        for readme in path.glob("README*"):
            if readme.is_file():
                return readme.read_text(encoding="utf-8", errors="ignore")
        return ""

    @staticmethod
    def _has_file(path: Path, name: str) -> bool:
        return any(p.name.lower() == name.lower() for p in path.iterdir() if p.is_file())

    @staticmethod
    def _has_versioning(path: Path) -> bool:
        for name in ("package.json", "pyproject.toml"):
            file_path = path / name
            if file_path.exists() and "version" in file_path.read_text(encoding="utf-8", errors="ignore").lower():
                return True
        return False
