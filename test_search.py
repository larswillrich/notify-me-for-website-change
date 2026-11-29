"""Offline unit tests: run with `python3 -m unittest` (needs requirements.txt installed)."""
import unittest
from unittest import mock

import search
import sendMail
from config import load_config, REQUIRED_FIELDS

HTML = """
<html><body>
  <div class="please-find-me">I am inside the tag</div>
  <div class="other">nothing here</div>
</body></html>
"""

CONFIG = {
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


class IsAvailableTest(unittest.TestCase):
    def test_match_sends_mail_and_returns_true(self):
        with mock.patch.object(search, "sendmail") as send:
            self.assertTrue(search.is_available(HTML, "https://example.com/", CONFIG))
            send.assert_called_once()

    def test_no_match_returns_false_and_sends_nothing(self):
        cfg = dict(CONFIG, search={"attr": {"Name": "class", "Value": "please-find-me"}, "contains": "sold out"})
        with mock.patch.object(search, "sendmail") as send:
            self.assertFalse(search.is_available(HTML, "https://example.com/", cfg))
            send.assert_not_called()

    def test_insideattr_restricts_search_to_container(self):
        html = '<div id="cal"><span class="please-find-me">I am inside the tag</span></div><span class="please-find-me">I am inside the tag</span>'
        cfg = dict(CONFIG, search=dict(CONFIG["search"], insideAttr={"Name": "id", "Value": "cal"}))
        with mock.patch.object(search, "sendmail") as send:
            self.assertTrue(search.is_available(html, "u", cfg))
            send.assert_called_once()
        other = '<div id="x"><span class="please-find-me">I am inside the tag</span></div>'
        with mock.patch.object(search, "sendmail") as send:
            self.assertFalse(search.is_available(other, "u", cfg))
            send.assert_not_called()


class DoItTest(unittest.TestCase):
    def test_stops_after_first_match(self):
        session = mock.Mock()
        session.get.return_value = mock.Mock(text=HTML, status_code=200)
        cfg = dict(CONFIG, URLs=["https://a/", "https://b/"])
        with mock.patch.object(search, "sendmail"):
            self.assertTrue(search.do_it(session, cfg))
        urls = [c.args[0] for c in session.get.call_args_list]
        self.assertNotIn("https://b/", urls)

    def test_request_error_is_not_fatal(self):
        session = mock.Mock()
        session.get.side_effect = ConnectionError("down")
        self.assertFalse(search.do_it(session, CONFIG))


class SendMailTest(unittest.TestCase):
    def test_message_has_headers_and_body_separated(self):
        with mock.patch.object(sendMail.smtplib, "SMTP_SSL") as ssl_cls:
            server = ssl_cls.return_value.__enter__.return_value
            sendMail.sendmail(CONFIG["smtp"], "<div>I am inside the tag</div>", "https://example.com/")
            sent = server.send_message.call_args.args[0]
        self.assertEqual(sent["Subject"], "Found it")
        self.assertEqual(sent["To"], "b@example.com")
        body = sent.get_body(preferencelist=("plain",)).get_content()
        self.assertIn("<div>I am inside the tag</div>", body)
        self.assertIn("URL: https://example.com/", body)


class ConfigTest(unittest.TestCase):
    def test_password_from_env_overrides_file(self):
        import json, os, tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(dict(CONFIG, smtp=dict(CONFIG["smtp"], password="")), f)
        try:
            with mock.patch.dict(os.environ, {"NOTIFY_SMTP_PASSWORD": "from-env"}):
                self.assertEqual(load_config(f.name)["smtp"]["password"], "from-env")
        finally:
            os.unlink(f.name)

    def test_missing_keys_are_reported_by_name(self):
        import json, os, tempfile
        broken = {"URLs": []}
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(broken, f)
        try:
            with self.assertRaises(ValueError) as ctx:
                load_config(f.name)
            self.assertIn("smtp.senderEmail", str(ctx.exception))
            self.assertIn("search.attr.Name", str(ctx.exception))
        finally:
            os.unlink(f.name)


if __name__ == "__main__":
    unittest.main()
