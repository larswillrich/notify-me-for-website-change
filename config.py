"""Loads config.json and applies environment overrides.

Environment variables:
  NOTIFY_CONFIG           path to the config file (default: config.json next to this file)
  NOTIFY_SMTP_PASSWORD    SMTP password; takes precedence over smtp.password in the file
"""
import json
import os
from urllib.parse import urlparse

DEFAULT_CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")

# Dotted paths of all keys that must be present (values are never printed).
REQUIRED_FIELDS = [
    ("smtp", "senderEmail"),
    ("smtp", "password"),
    ("smtp", "endpoint"),
    ("smtp", "receiverEmail"),
    ("smtp", "message"),
    ("URLs",),
    ("search", "attr", "Name"),
    ("search", "attr", "Value"),
    ("search", "contains"),
]


def _missing_fields(data):
    missing = []
    for path in REQUIRED_FIELDS:
        node = data
        for key in path:
            if not isinstance(node, dict) or key not in node:
                missing.append(".".join(path))
                break
            node = node[key]
    return missing


def _invalid_values(data):
    """Returns human-readable problems with values that are present but unusable."""
    problems = []

    urls = data["URLs"]
    if not isinstance(urls, list) or not urls:
        problems.append("URLs must be a non-empty list")
    else:
        for url in urls:
            parsed = urlparse(url) if isinstance(url, str) else None
            if not parsed or parsed.scheme not in ("http", "https") or not parsed.netloc:
                problems.append("URLs contains an invalid entry (http:// or https:// required): {!r}".format(url))

    port = data["smtp"].get("port")
    if port is not None and (not isinstance(port, int) or isinstance(port, bool) or not 1 <= port <= 65535):
        problems.append("smtp.port must be an integer between 1 and 65535")

    inside = data["search"].get("insideAttr")
    if inside is not None and not (isinstance(inside, dict) and "Name" in inside and "Value" in inside):
        problems.append("search.insideAttr must contain Name and Value")

    return problems


def load_config(path=None):
    path = path or os.environ.get("NOTIFY_CONFIG") or DEFAULT_CONFIG_PATH
    with open(path, encoding="utf-8") as f:
        data = json.load(f)

    if not isinstance(data.get("smtp"), dict):
        data["smtp"] = {}
    env_password = os.environ.get("NOTIFY_SMTP_PASSWORD")
    if env_password:
        data["smtp"]["password"] = env_password

    missing = _missing_fields(data)
    if missing:
        raise ValueError("config is missing required keys: " + ", ".join(missing))

    problems = _invalid_values(data)
    if problems:
        raise ValueError("config is invalid: " + "; ".join(problems))
    return data
