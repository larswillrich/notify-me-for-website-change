"""Runs the check in a loop, routing all traffic through a local Tor SOCKS proxy."""
import time

import search
from config import load_config

TOR_PROXY = "socks5h://localhost:9050"
CHECK_INTERVAL_SECONDS = 40


def main():
    config = load_config()
    session = search.make_session(TOR_PROXY)
    while True:
        if search.do_it(session, config):
            print("match found and mail sent, exiting")
            break
        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
