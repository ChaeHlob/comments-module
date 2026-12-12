import logging
import psycopg2
from flask import Blueprint, jsonify, redirect, render_template, request, url_for
from .auth import require_auth
from .db import run
from .validators import validate, validate_object_id

bp = Blueprint("api", __name__)
log = logging.getLogger("comments")
PAGE_SIZE = 20
PER_PAGE = 5

metrics = {
    "added": 0,
    "deleted": 0,
    "validation_errors": 0,
    "db_errors": 0,
}


def save_comment(data):
    """Повертає (row, errors). Якщо дані некоректні, row = None."""
    errors = validate(data)
    if errors:
        metrics["validation_errors"] += 1
        log.warning("event=validation_failed fields=%s", ",".join(errors))
        return None, errors
    try:
        row = run(
            "INSERT INTO comments (object_id, author, text) VALUES (%s,%s,%s) "
            "RETURNING id, created_at",
            (data["object_id"].strip(), data["author"].strip(), data["text"].strip()),
            one=True,
        )
    except psycopg2.Error:
        metrics["db_errors"] += 1
        log.exception("event=save_failed")
        raise

    result = dict(row)
    if hasattr(result.get("created_at"), "isoformat"):
        result["created_at"] = result["created_at"].isoformat()

    metrics["added"] += 1
    log.info("event=comment_created comment_id=%s", result["id"])
    return result, {}


@bp.get("/health")
def health():
    try:
        run("SELECT 1;")
        return jsonify({"status": "ok", "db": "connected"}), 200
    except Exception as exc:
        log.error("event=health_check_failed error=%s", exc)
        return jsonify({"status": "error", "db": "disconnected"}), 503


@bp.post("/api/comments")
def add_comment():
    try:
        row, errors = save_comment(request.get_json(silent=True) or {})
    except psycopg2.Error:
        return jsonify(error="Не вдалося зберегти коментар"), 500
    if errors:
        return jsonify(errors=errors), 400
    return jsonify(row), 201


@bp.get("/api/comments")
def list_comments():
    object_id, err = validate_object_id(request.args.get("object_id", ""))
    if err:
        return jsonify({"error": err}), 400

    try:
        page = max(1, int(request.args.get("page", 1)))
    except ValueError:
        return jsonify({"error": "page must be a positive integer"}), 400

    offset = (page - 1) * PAGE_SIZE
    rows = run(
        "SELECT id, object_id, author, text, created_at FROM comments "
        "WHERE object_id = %s ORDER BY created_at DESC, id DESC LIMIT %s OFFSET %s",
        (object_id, PAGE_SIZE, offset),
    )
    items = []
    for row in rows:
        item = dict(row)
        if hasattr(item.get("created_at"), "isoformat"):
            item["created_at"] = item["created_at"].isoformat()
        items.append(item)

    return jsonify({"object_id": object_id, "page": page, "items": items}), 200


@bp.get("/api/comments/count")
def count_comments():
    object_id, err = validate_object_id(request.args.get("object_id", ""))
    if err:
        return jsonify({"error": err}), 400

    row = run(
        "SELECT COUNT(*) AS n FROM comments WHERE object_id = %s",
        (object_id,),
        one=True,
    )
    return jsonify({"object_id": object_id, "count": row["n"]}), 200


@bp.delete("/api/comments/<int:cid>")
@require_auth
def delete_comment(cid):
    row = run("DELETE FROM comments WHERE id = %s RETURNING id", (cid,), one=True)
    if not row:
        return jsonify({"error": "Comment not found"}), 404
    metrics["deleted"] += 1
    log.info("event=comment_deleted comment_id=%s", cid)
    return "", 204


def render_page(oid, page, errors=None, form=None, status=200):
    total = run("SELECT COUNT(*) AS n FROM comments WHERE object_id=%s", (oid,), one=True)["n"]
    overall = run("SELECT COUNT(*) AS n FROM comments", one=True)["n"]
    items = run(
        "SELECT id, author, text, created_at FROM comments WHERE object_id=%s "
        "ORDER BY created_at DESC LIMIT %s OFFSET %s",
        (oid, PER_PAGE, (page - 1) * PER_PAGE),
    )
    pages = max((total + PER_PAGE - 1) // PER_PAGE, 1)
    return (
        render_template(
            "index.html",
            oid=oid,
            page=page,
            pages=pages,
            items=items,
            total=total,
            overall=overall,
            errors=errors or {},
            form=form or {},
        ),
        status,
    )


@bp.get("/")
def index():
    oid = request.args.get("object_id", "post1")
    page = max(request.args.get("page", 1, type=int), 1)
    return render_page(oid, page)


@bp.post("/comments")
def add_from_form():
    row, errors = save_comment(request.form)
    oid = request.form.get("object_id", "post1")
    if errors:
        return render_page(oid, 1, errors, request.form, 400)
    return redirect(url_for("api.index", object_id=oid))


@bp.post("/comments/<int:cid>/delete")
@require_auth
def delete_from_form(cid):
    row = run("DELETE FROM comments WHERE id=%s RETURNING id, object_id", (cid,), one=True)
    if row:
        metrics["deleted"] += 1
        log.info("event=comment_deleted comment_id=%s", cid)
    return redirect(url_for("api.index", object_id=row["object_id"] if row else "post1"))
