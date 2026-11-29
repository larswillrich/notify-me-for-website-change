"""Offline unit tests for the matching logic and the e-mail format.

Run with `python3 -m unittest` (requirements.txt must be installed). HTTP and SMTP are mocked.
"""
import unittest
from unittest import mock

import search
import sendMail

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


def _response(text, status=200):
    return mock.Mock(text=text, status_code=status)


class FindMatchingSnippetsTest(unittest.TestCase):
    def test_returns_html_of_matching_elements(self):
        snippets = search.find_matching_snippets(HTML, CONFIG)
        self.assertEqual(snippets, ['<div class="please-find-me">I am inside the tag</div>'])

    def test_no_text_match_returns_empty_list(self):
        cfg = dict(CONFIG, search=dict(CONFIG["search"], contains="sold out"))
        self.assertEqual(search.find_matching_snippets(HTML, cfg), [])

    def test_insideattr_restricts_search_to_container(self):
        html = ('<div id="cal"><span class="please-find-me">I am inside the tag</span></div>'
                '<span class="please-find-me">I am inside the tag</span>')
        cfg = dict(CONFIG, search=dict(CONFIG["search"], insideAttr={"Name": "id", "Value": "cal"}))
        self.assertEqual(len(search.find_matching_snippets(html, cfg)), 1)

    def test_insideattr_without_container_finds_nothing(self):
        html = '<div id="x"><span class="please-find-me">I am inside the tag</span></div>'
        cfg = dict(CONFIG, search=dict(CONFIG["search"], insideAttr={"Name": "id", "Value": "cal"}))
        self.assertEqual(search.find_matching_snippets(html, cfg), [])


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

    def test_dry_run_does_not_send_mail(self):
        with mock.patch.object(search, "sendmail") as send:
            self.assertTrue(search.is_available(HTML, "https://example.com/", CONFIG, dry_run=True))
            send.assert_not_called()


class DoItTest(unittest.TestCase):
    def test_stops_after_first_match(self):
        session = mock.Mock()
        session.get.return_value = _response(HTML)
        cfg = dict(CONFIG, URLs=["https://a/", "https://b/"])
        with mock.patch.object(search, "sendmail"):
            self.assertTrue(search.do_it(session, cfg))
        urls = [c.args[0] for c in session.get.call_args_list if c.args]
        self.assertNotIn("https://b/", urls)

    def test_request_error_is_not_fatal(self):
        session = mock.Mock()
        session.get.side_effect = ConnectionError("down")
        with mock.patch.object(search, "sendmail") as send:
            self.assertFalse(search.do_it(session, CONFIG))
            send.assert_not_called()

    def test_error_status_page_is_not_parsed(self):
        session = mock.Mock()
        session.get.return_value = _response(HTML, status=404)
        with mock.patch.object(search, "sendmail") as send:
            self.assertFalse(search.do_it(session, CONFIG))
            send.assert_not_called()

    def test_dry_run_is_passed_through(self):
        session = mock.Mock()
        session.get.return_value = _response(HTML)
        with mock.patch.object(search, "sendmail") as send:
            self.assertTrue(search.do_it(session, CONFIG, dry_run=True))
            send.assert_not_called()


class MakeSessionTest(unittest.TestCase):
    def test_user_agent_and_proxy(self):
        session = search.make_session("socks5h://localhost:9050")
        self.assertEqual(session.headers["User-Agent"], search.USER_AGENT)
        self.assertEqual(session.proxies["https"], "socks5h://localhost:9050")

    def test_no_proxy_by_default(self):
        self.assertFalse(search.make_session().proxies)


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

    def test_default_port_is_465_and_custom_port_is_used(self):
        with mock.patch.object(sendMail.smtplib, "SMTP_SSL") as ssl_cls:
            sendMail.sendmail(CONFIG["smtp"], "x", "u")
            self.assertEqual(ssl_cls.call_args.args[1], 465)
        with mock.patch.object(sendMail.smtplib, "SMTP_SSL") as ssl_cls:
            sendMail.sendmail(dict(CONFIG["smtp"], port=587), "x", "u")
            self.assertEqual(ssl_cls.call_args.args[1], 587)


if __name__ == "__main__":
    unittest.main()
