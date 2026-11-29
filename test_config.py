"""Offline tests for config loading and validation."""
import json
import os
import tempfile
import unittest
from unittest import mock

from config import load_config, REQUIRED_FIELDS

VALID = {
    "smtp": {
        "senderEmail": "a@example.com",
        "password": "secret",
        "endpoint": "smtp.example.com",
        "receiverEmail": "b@example.com",
        "message": "Found it",
    },
    "URLs": ["https://example.com/"],
    "search": {"attr": {"Name": "class", "Value": "please-find-me"}, "contains": "I am inside the tag"},
}


def _load(data, env=None):
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(data, f)
    try:
        with mock.patch.dict(os.environ, env or {}, clear=False):
            return load_config(f.name)
    finally:
        os.unlink(f.name)


class LoadConfigTest(unittest.TestCase):
    def test_valid_config_is_returned(self):
        self.assertEqual(_load(VALID)["URLs"], ["https://example.com/"])

    def test_password_from_env_overrides_file(self):
        cfg = _load(dict(VALID, smtp=dict(VALID["smtp"], password="")), {"NOTIFY_SMTP_PASSWORD": "from-env"})
        self.assertEqual(cfg["smtp"]["password"], "from-env")

    def test_missing_keys_are_reported_by_name(self):
        with self.assertRaises(ValueError) as ctx:
            _load({"URLs": ["https://example.com/"]})
        self.assertIn("smtp.senderEmail", str(ctx.exception))
        self.assertIn("search.attr.Name", str(ctx.exception))

    def test_values_are_not_printed_in_errors(self):
        broken = dict(VALID, URLs=["ftp://example.com/"], smtp=dict(VALID["smtp"], password="topsecret"))
        with self.assertRaises(ValueError) as ctx:
            _load(broken)
        self.assertNotIn("topsecret", str(ctx.exception))

    def test_empty_url_list_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-empty list"):
            _load(dict(VALID, URLs=[]))

    def test_non_http_url_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "invalid entry"):
            _load(dict(VALID, URLs=["example.com"]))

    def test_port_must_be_valid_integer(self):
        with self.assertRaisesRegex(ValueError, "smtp.port"):
            _load(dict(VALID, smtp=dict(VALID["smtp"], port="465")))
        with self.assertRaisesRegex(ValueError, "smtp.port"):
            _load(dict(VALID, smtp=dict(VALID["smtp"], port=70000)))

    def test_valid_port_is_accepted(self):
        self.assertEqual(_load(dict(VALID, smtp=dict(VALID["smtp"], port=587)))["smtp"]["port"], 587)

    def test_insideattr_needs_name_and_value(self):
        bad = dict(VALID, search=dict(VALID["search"], insideAttr={"Name": "id"}))
        with self.assertRaisesRegex(ValueError, "insideAttr"):
            _load(bad)

    def test_required_fields_list_is_complete(self):
        self.assertIn(("URLs",), REQUIRED_FIELDS)


if __name__ == "__main__":
    unittest.main()
