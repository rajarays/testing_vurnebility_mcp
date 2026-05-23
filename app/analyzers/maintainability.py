import ast
from collections import Counter
from pathlib import Path

from app.domain import DimensionResult, Finding, RepoData
from app.services.collector import days_since


class MaintainabilityAnalyzer:
    def analyze(self, repo_data: RepoData) -> DimensionResult:
        findings: list[Finding] = []
        cc_score, cc_findings = self._score_complexity(repo_data.py_files)
        struct_score, struct_findings = self._score_structure(repo_data.py_files)
        type_score, type_findings = self._score_type_safety(repo_data.py_files, repo_data.ts_files)
        dup_score, dup_findings = self._score_duplication(repo_data.all_code_files)
        findings.extend(cc_findings + struct_findings + type_findings + dup_findings)

        recency = self._score_recency(repo_data)
        ci = 100.0 if repo_data.meta.has_ci else 0.0
        contributors = self._score_contributors(repo_data.meta.contributor_count)
        responsiveness = self._score_issues(repo_data.meta.open_issues_count, repo_data.meta.total_issues_count)

        weighted = (
            0.20 * cc_score
            + 0.10 * dup_score
            + 0.10 * struct_score
            + 0.10 * type_score
            + 0.15 * recency
            + 0.10 * ci
            + 0.15 * contributors
            + 0.10 * responsiveness
        )
        return DimensionResult(
            score=max(0.0, min(100.0, weighted)),
            findings=findings,
            metrics={
                "cognitive_complexity": cc_score,
                "duplication": dup_score,
                "function_structure": struct_score,
                "type_safety": type_score,
                "recency": recency,
                "ci": ci,
                "contributors": contributors,
                "issue_responsiveness": responsiveness,
            },
        )

    def _score_complexity(self, files: list[Path]) -> tuple[float, list[Finding]]:
        findings = []
        penalty = 0
        for path in files:
            tree = self._parse(path)
            if not tree:
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    complexity = self._complexity(node)
                    if 16 <= complexity <= 25:
                        penalty += 2
                        findings.append(self._maint_issue("high_cognitive_complexity", path, node, complexity, 15))
                    elif complexity > 25:
                        penalty += 5
                        findings.append(self._maint_issue("critical_cognitive_complexity", path, node, complexity, 25))
        return max(0.0, 100.0 - penalty), findings

    def _score_structure(self, files: list[Path]) -> tuple[float, list[Finding]]:
        findings = []
        penalty = 0
        for path in files:
            tree = self._parse(path)
            if not tree:
                continue
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    length = (getattr(node, "end_lineno", node.lineno) or node.lineno) - node.lineno + 1
                    nesting = self._max_nesting(node)
                    if length > 50:
                        penalty += 4
                        findings.append(self._maint_issue("long_function", path, node, length, 50))
                    if nesting > 4:
                        penalty += 4
                        findings.append(self._maint_issue("deeply_nested_function", path, node, nesting, 4))
                    body_lines = [lines[i - 1].strip() for i in range(node.lineno + 1, min(len(lines), getattr(node, "end_lineno", node.lineno) or node.lineno) + 1)]
                    if body_lines and all(line in ("pass", "...", "") for line in body_lines):
                        penalty += 2
                        findings.append(self._maint_issue("empty_function", path, node, 0, 1))
        return max(0.0, 100.0 - penalty), findings

    def _score_type_safety(self, py_files: list[Path], ts_files: list[Path]) -> tuple[float, list[Finding]]:
        findings = []
        checked = 0
        missing = 0
        for path in py_files:
            tree = self._parse(path)
            if not tree:
                continue
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
                    checked += 1
                    args = [a for a in node.args.args if a.arg not in ("self", "cls")]
                    if node.returns is None or any(arg.annotation is None for arg in args):
                        missing += 1
                        findings.append(self._maint_issue("missing_type_hint", path, node, missing, 1))
        for path in ts_files:
            text = path.read_text(encoding="utf-8", errors="ignore")
            any_count = text.count(": any") + text.count("<any>")
            if any_count:
                checked += any_count
                missing += any_count
                findings.append(Finding("typescript_any_type", "MAJOR", str(path), None, "TypeScript menggunakan any type.", metric_value=any_count, threshold=0))
        if checked == 0:
            return 60.0, findings
        return max(0.0, 100.0 - (missing / checked * 100.0)), findings

    def _score_duplication(self, files: list[Path]) -> tuple[float, list[Finding]]:
        chunks = Counter()
        owners = {}
        for path in files:
            lines = [line.strip() for line in path.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip()]
            for i in range(0, max(0, len(lines) - 9)):
                chunk = "\n".join(lines[i:i + 10])
                chunks[chunk] += 1
                owners.setdefault(chunk, str(path))
        duplicate_chunks = [chunk for chunk, count in chunks.items() if count > 1 and len(chunk) > 80]
        findings = [
            Finding("code_duplication", "MAJOR", owners[chunk], None, "Duplikasi kode signifikan terdeteksi.", metric_value=chunks[chunk], threshold=1)
            for chunk in duplicate_chunks[:20]
        ]
        return max(0.0, 100.0 - len(duplicate_chunks) * 5), findings

    @staticmethod
    def _score_recency(repo_data: RepoData) -> float:
        days = days_since(repo_data.meta.last_commit_date)
        if days is None:
            return 0.0
        if days <= 30:
            return 100.0
        if days <= 90:
            return 75.0
        if days <= 365:
            return 40.0
        return 0.0

    @staticmethod
    def _score_contributors(count: int) -> float:
        if count >= 5:
            return 100.0
        if count >= 2:
            return 60.0
        if count == 1:
            return 25.0
        return 0.0

    @staticmethod
    def _score_issues(open_issues: int, total_issues: int) -> float:
        if total_issues == 0:
            return 50.0
        ratio = open_issues / total_issues
        return max(0.0, 100.0 - ratio * 100.0)

    @staticmethod
    def _parse(path: Path):
        try:
            return ast.parse(path.read_text(encoding="utf-8", errors="ignore"))
        except SyntaxError:
            return None

    @staticmethod
    def _complexity(node: ast.AST) -> int:
        score = 1
        for child in ast.walk(node):
            if isinstance(child, (ast.If, ast.For, ast.While, ast.Try, ast.ExceptHandler, ast.BoolOp, ast.IfExp, ast.Match)):
                score += 1
        return score

    @staticmethod
    def _max_nesting(node: ast.AST) -> int:
        nested_types = (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.Match)

        def walk(current, depth):
            child_depths = []
            for child in ast.iter_child_nodes(current):
                child_depths.append(walk(child, depth + 1 if isinstance(child, nested_types) else depth))
            return max([depth] + child_depths)

        return walk(node, 0)

    @staticmethod
    def _maint_issue(kind: str, path: Path, node: ast.AST, value: float, threshold: float) -> Finding:
        return Finding(kind, "MAJOR", str(path), getattr(node, "lineno", None), kind.replace("_", " "), function_name=getattr(node, "name", None), metric_value=value, threshold=threshold)
