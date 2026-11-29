"""Runs one check from the command line, e.g. to test the configuration before deploying.

Examples:
  python3 cli.py --dry-run                       # check once, do not send mail
  python3 cli.py --config my.json                # check once with another config file
  python3 cli.py --proxy socks5h://localhost:9050

Exit codes: 0 = check finished without a match, 1 = match found, 2 = configuration error.
"""
import argparse
import sys

import search
from config import load_config


def build_parser():
    parser = argparse.ArgumentParser(description="Check the configured URLs once.")
    parser.add_argument("--config", help="path to the config file (default: config.json or $NOTIFY_CONFIG)")
    parser.add_argument("--dry-run", action="store_true", help="report matches on stdout instead of sending mail")
    parser.add_argument("--proxy", help="proxy URL for all requests, e.g. socks5h://localhost:9050")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        config = load_config(args.config)
    except (OSError, ValueError) as exc:
        print("configuration error: {}".format(exc), file=sys.stderr)
        return 2

    session = search.make_session(args.proxy)
    found = search.do_it(session, config, dry_run=args.dry_run)
    print("result: {}".format("match" if found else "no match"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
