"""Offline tests for the command line entry point."""
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

import cli
from test_config import VALID


def _write_config(data):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump(data, f)
    f.close()
    return f.name


class CliTest(unittest.TestCase):
    def setUp(self):
        self.path = _write_config(VALID)

    def tearDown(self):
        os.unlink(self.path)

    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_match_returns_exit_code_1(self):
        with mock.patch("search.requests.Session.get") as get, mock.patch.object(cli.search, "sendmail") as send:
            get.return_value = mock.Mock(status_code=200, text='<div class="please-find-me">I am inside the tag</div>')
            code, out, _ = self._run(["--config", self.path])
        self.assertEqual(code, 1)
        self.assertIn("result: match", out)
        send.assert_called_once()

    def test_dry_run_match_does_not_send_mail(self):
        with mock.patch("search.requests.Session.get") as get, mock.patch.object(cli.search, "sendmail") as send:
            get.return_value = mock.Mock(status_code=200, text='<div class="please-find-me">I am inside the tag</div>')
            code, out, _ = self._run(["--config", self.path, "--dry-run"])
        self.assertEqual(code, 1)
        self.assertIn("dry run", out)
        send.assert_not_called()

    def test_no_match_returns_exit_code_0(self):
        with mock.patch("search.requests.Session.get") as get:
            get.return_value = mock.Mock(status_code=200, text="<div>nothing</div>")
            code, out, _ = self._run(["--config", self.path])
        self.assertEqual(code, 0)
        self.assertIn("result: no match", out)

    def test_invalid_config_returns_exit_code_2(self):
        bad = _write_config({"URLs": []})
        try:
            code, _, err = self._run(["--config", bad])
        finally:
            os.unlink(bad)
        self.assertEqual(code, 2)
        self.assertIn("configuration error", err)

    def test_proxy_option_is_passed_to_session(self):
        with mock.patch.object(cli.search, "make_session") as make, \
                mock.patch.object(cli.search, "do_it", return_value=False):
            self._run(["--config", self.path, "--proxy", "socks5h://localhost:9050"])
        make.assert_called_once_with("socks5h://localhost:9050")


if __name__ == "__main__":
    unittest.main()
