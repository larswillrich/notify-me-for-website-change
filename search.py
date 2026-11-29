"""Checks configured URLs for an HTML element that contains a given text."""
import datetime
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup

from sendMail import sendmail

REQUEST_TIMEOUT = 30  # seconds per HTTP request
USER_AGENT = "notify-me-for-website-change/1.0"
IP_CHECK_URL = "http://httpbin.org/ip"
LOCAL_TZ = ZoneInfo("Europe/Berlin")


def make_session(proxy=None):
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    if proxy:
        session.proxies = {"http": proxy, "https": proxy}
    return session


def _notify_if_matching(soup, url, data):
    search = data["search"]
    attr = search["attr"]
    for snippet in soup.find_all(attrs={attr["Name"]: attr["Value"]}):
        if search["contains"] in str(snippet):
            sendmail(data["smtp"], str(snippet), url)
            print("match found: {}".format(url))
            return True
    return False


def is_available(html, url, data):
    soup = BeautifulSoup(html, "html.parser")
    inside = data["search"].get("insideAttr")
    if inside:
        for container in soup.find_all(attrs={inside["Name"]: inside["Value"]}):
            if _notify_if_matching(container, url, data):
                return True
        return False
    return _notify_if_matching(soup, url, data)


def check_exit_ip(session):
    try:
        r = session.get(IP_CHECK_URL, timeout=REQUEST_TIMEOUT)
        print(r.text.strip())
    except Exception as exc:
        print("IP check failed: {}".format(exc))


def do_it(session, data):
    """Runs one check over all URLs. Returns True as soon as a match was found and mailed."""
    print(datetime.datetime.now(LOCAL_TZ))
    check_exit_ip(session)

    for url in data["URLs"]:
        print(url)
        try:
            response = session.get(url, timeout=REQUEST_TIMEOUT)
            print("response code: {}".format(response.status_code))
            if is_available(response.text, url, data):
                return True
        except Exception as exc:
            print("Oops! Try again next time. {0}".format(exc))

    return False
