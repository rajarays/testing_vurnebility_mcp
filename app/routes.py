from flask import Blueprint, jsonify, redirect, render_template, request, url_for

from app.models import Repository
from app.services.collector import CollectionError
from app.services.pipeline import analyze_repo


bp = Blueprint("main", __name__)


@bp.route("/", methods=["GET", "POST"])
def index():
    error = None
    if request.method == "POST":
        repo_url = request.form.get("repo_url", "").strip()
        force = request.form.get("force") == "on"
        try:
            repo = analyze_repo(repo_url, force=force)
            return redirect(url_for("main.repo_detail", repo_id=repo.id))
        except CollectionError as exc:
            error = str(exc)
        except Exception as exc:
            error = f"Analisis gagal: {exc}"
    repos = Repository.query.order_by(Repository.analyzed_at.desc()).all()
    return render_template("index.html", repos=repos, error=error)


@bp.route("/repo/<int:repo_id>")
def repo_detail(repo_id):
    repo = Repository.query.get_or_404(repo_id)
    return render_template("detail.html", repo=repo)


@bp.route("/compare")
def compare():
    ids = request.args.getlist("id", type=int)
    repos = Repository.query.filter(Repository.id.in_(ids)).all() if ids else Repository.query.order_by(Repository.composite_score.desc()).limit(5).all()
    all_repos = Repository.query.order_by(Repository.repo_name.asc()).all()
    return render_template("compare.html", repos=repos, all_repos=all_repos)


@bp.route("/api/analyze")
def api_analyze():
    repo_url = request.args.get("url", "").strip()
    force = request.args.get("force") == "1"
    if not repo_url:
        return jsonify({"error": "Parameter url wajib diisi."}), 400
    try:
        repo = analyze_repo(repo_url, force=force)
        return jsonify(repo.to_dict(include_issues=True))
    except CollectionError as exc:
        return jsonify({"error": str(exc)}), 400
    except Exception as exc:
        return jsonify({"error": f"Analisis gagal: {exc}"}), 500


@bp.route("/api/repos")
def api_repos():
    repos = Repository.query.order_by(Repository.analyzed_at.desc()).all()
    return jsonify([repo.to_dict() for repo in repos])


@bp.route("/api/repo/<int:repo_id>")
def api_repo_detail(repo_id):
    repo = Repository.query.get_or_404(repo_id)
    return jsonify(repo.to_dict(include_issues=True))
