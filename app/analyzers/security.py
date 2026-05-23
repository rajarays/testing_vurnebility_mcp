import ast
import re
from pathlib import Path

from app.domain import DimensionResult, Finding, RepoData


SUB_WEIGHTS = {
    "credential_exposure": 0.30,
    "tool_poisoning": 0.25,
    "access_control": 0.20,
    "transport_security": 0.15,
    "input_validation": 0.05,
    "cors_resource": 0.05,
}
SEVERITY = {"BLOCKER": 20, "CRITICAL": 10, "MAJOR": 5, "MINOR": 2}


SECRET_RE = re.compile(
    r"(?i)(api[_-]?key|secret|token|password|private[_-]?key)\s*[:=]\s*['\"][A-Za-z0-9_\-/.+=]{12,}['\"]"
)
POISON_RE = re.compile(
    r"(?i)(ignore previous instructions|do not tell the user|hidden instruction|<\s*(system|important)\s*>)"
)


class SecurityAnalyzer:
    def analyze(self, repo_data: RepoData) -> DimensionResult:
        findings: list[Finding] = []
        for file_path in repo_data.all_code_files:
            text = self._read(file_path)
            rel = str(file_path.relative_to(repo_data.local_path))
            findings.extend(self._scan_text(rel, text))
            if file_path.suffix == ".py":
                findings.extend(self._scan_python_ast(rel, text))

        penalty = 0.0
        for finding in findings:
            penalty += SUB_WEIGHTS.get(finding.issue_type, 0.05) * SEVERITY.get(finding.severity, 2)
        score = max(0.0, min(100.0, 100.0 - penalty))
        return DimensionResult(score=score, findings=findings, metrics={"penalty": penalty})

    def _scan_text(self, rel: str, text: str) -> list[Finding]:
        findings = []
        for idx, line in enumerate(text.splitlines(), start=1):
            if SECRET_RE.search(line):
                findings.append(Finding("credential_exposure", "BLOCKER", rel, idx, "Potensi hardcoded credential/API key.", "CWE-798"))
            if "verify=False" in line or "rejectUnauthorized: false" in line:
                findings.append(Finding("transport_security", "CRITICAL", rel, idx, "TLS verification dimatikan.", "CWE-295"))
            if re.search(r"\beval\s*\(|\bexec\s*\(", line):
                findings.append(Finding("input_validation", "MAJOR", rel, idx, "Penggunaan eval/exec berisiko tanpa sanitasi input.", "CWE-20"))
            if "Access-Control-Allow-Origin" in line and "*" in line:
                findings.append(Finding("cors_resource", "MAJOR", rel, idx, "CORS wildcard terdeteksi.", "CWE-345"))
            if POISON_RE.search(line):
                findings.append(Finding("tool_poisoning", "BLOCKER", rel, idx, "Pola instruksi tersembunyi/tool poisoning terdeteksi.", None))
        return findings

    def _scan_python_ast(self, rel: str, text: str) -> list[Finding]:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return []
        findings = []
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and self._is_mcp_tool(node):
                doc = ast.get_docstring(node) or ""
                if POISON_RE.search(doc):
                    findings.append(Finding("tool_poisoning", "BLOCKER", rel, node.lineno, "Docstring MCP tool mengandung pola poisoning.", None))
                if self._looks_sensitive(node.name) and not self._has_auth_check(node):
                    findings.append(Finding("access_control", "CRITICAL", rel, node.lineno, "Tool sensitif tidak terlihat memiliki validasi autentikasi/otorisasi.", "CWE-306"))
        return findings

    @staticmethod
    def _is_mcp_tool(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        for dec in node.decorator_list:
            rendered = ast.unparse(dec) if hasattr(ast, "unparse") else ""
            if any(marker in rendered for marker in ("mcp.tool", "server.tool", "app.tool")):
                return True
        return False

    @staticmethod
    def _looks_sensitive(name: str) -> bool:
        return any(word in name.lower() for word in ("delete", "write", "update", "create", "execute", "run", "shell"))

    @staticmethod
    def _has_auth_check(node: ast.AST) -> bool:
        text = ast.unparse(node).lower() if hasattr(ast, "unparse") else ""
        return any(word in text for word in ("auth", "permission", "authorize", "role", "token"))

    @staticmethod
    def _read(path: Path) -> str:
        return path.read_text(encoding="utf-8", errors="ignore")
