import re

OBJECT_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


def validate_object_id(object_id):
    if not isinstance(object_id, str) or not OBJECT_ID_RE.match(object_id.strip()):
        return None, "object_id must be 1-64 characters (letters, digits, _, -)"
    return object_id.strip(), None


def validate_comment_payload(data):
    if not isinstance(data, dict):
        return None, "JSON body is required"

    object_id, err = validate_object_id(data.get("object_id", ""))
    if err:
        return None, err

    author = data.get("author")
    if not isinstance(author, str) or not (1 <= len(author.strip()) <= 50):
        return None, "author must be 1-50 characters"

    text = data.get("text")
    if not isinstance(text, str) or not (1 <= len(text.strip()) <= 1000):
        return None, "text must be 1-1000 characters"

    return {
        "object_id": object_id,
        "author": author.strip(),
        "text": text.strip(),
    }, None