import logging
from flask import Blueprint, jsonify, request
from .auth import require_admin
from .db import run
from .validators import validate_comment_payload, validate_object_id

bp = Blueprint("comments", __name__)
logger = logging.getLogger("comments")
PAGE_SIZE = 20


@bp.get("/health")
def health():
    try:
        run("SELECT 1;")
        return jsonify({"status": "ok", "db": "connected"}), 200
    except Exception as exc:
        logger.error("event=health_check_failed error=%s", exc)
        return jsonify({"status": "error", "db": "disconnected"}), 503


@bp.post("/api/comments")
def create_comment():
    data = request.get_json(silent=True)
    cleaned, err = validate_comment_payload(data)
    if err:
        logger.warning("event=validation_failed reason=%s", err)
        return jsonify({"error": err}), 400

    rows = run(
        """
        INSERT INTO comments (object_id, author, text)
        VALUES (%s, %s, %s)
        RETURNING id, object_id, author, text, created_at;
        """,
        (cleaned["object_id"], cleaned["author"], cleaned["text"]),
    )
    created = dict(rows[0])
    created["created_at"] = created["created_at"].isoformat()
    logger.info("event=comment_created id=%s object_id=%s", created["id"], created["object_id"])
    return jsonify(created), 201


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
        """
        SELECT id, object_id, author, text, created_at
        FROM comments
        WHERE object_id = %s
        ORDER BY created_at DESC, id DESC
        LIMIT %s OFFSET %s;
        """,
        (object_id, PAGE_SIZE, offset),
    )
    items = []
    for row in rows:
        item = dict(row)
        item["created_at"] = item["created_at"].isoformat()
        items.append(item)

    return jsonify({"object_id": object_id, "page": page, "items": items}), 200


@bp.get("/api/comments/count")
def count_comments():
    object_id, err = validate_object_id(request.args.get("object_id", ""))
    if err:
        return jsonify({"error": err}), 400

    rows = run(
        "SELECT COUNT(*) AS total FROM comments WHERE object_id = %s;",
        (object_id,),
    )
    return jsonify({"object_id": object_id, "count": rows[0]["total"]}), 200


@bp.delete("/api/comments/<int:comment_id>")
@require_admin
def delete_comment(comment_id):
    deleted = run(
        "DELETE FROM comments WHERE id = %s;",
        (comment_id,),
        fetch=False,
    )
    if not deleted:
        return jsonify({"error": "Comment not found"}), 404

    logger.info("event=comment_deleted id=%s", comment_id)
    return jsonify({"deleted": comment_id}), 200