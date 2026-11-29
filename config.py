"""Loads config.json and applies environment overrides.

Environment variables:
  NOTIFY_CONFIG           path to the config file (default: config.json next to this file)
  NOTIFY_SMTP_PASSWORD    SMTP password; takes precedence over smtp.password in the file
"""
import json
import os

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
    return data
