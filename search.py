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


def find_matching_snippets(html, data):
    """Returns the HTML of every element that matches the search rule (empty list if none).

    If `search.insideAttr` is set, only elements inside a matching container are considered.
    """
    search = data["search"]
    attr = search["attr"]
    soup = BeautifulSoup(html, "html.parser")

    inside = search.get("insideAttr")
    if inside:
        scopes = soup.find_all(attrs={inside["Name"]: inside["Value"]})
    else:
        scopes = [soup]

    snippets = []
    for scope in scopes:
        for element in scope.find_all(attrs={attr["Name"]: attr["Value"]}):
            if search["contains"] in str(element):
                snippets.append(str(element))
    return snippets


def is_available(html, url, data, dry_run=False):
    """Returns True if the page matches. Sends one mail for the first match, unless dry_run is set."""
    snippets = find_matching_snippets(html, data)
    if not snippets:
        return False

    if dry_run:
        print("dry run, no mail sent. match found: {}".format(url))
        print(snippets[0])
    else:
        sendmail(data["smtp"], snippets[0], url)
        print("match found: {}".format(url))
    return True


def check_exit_ip(session):
    try:
        r = session.get(IP_CHECK_URL, timeout=REQUEST_TIMEOUT)
        print(r.text.strip())
    except Exception as exc:
        print("IP check failed: {}".format(exc))


def do_it(session, data, dry_run=False):
    """Runs one check over all URLs. Returns True as soon as a match was found (and mailed)."""
    print(datetime.datetime.now(LOCAL_TZ))
    check_exit_ip(session)

    for url in data["URLs"]:
        print(url)
        try:
            response = session.get(url, timeout=REQUEST_TIMEOUT)
            print("response code: {}".format(response.status_code))
            if response.status_code >= 400:
                # Error pages must not be parsed: they can contain the same markup by accident.
                continue
            if is_available(response.text, url, data, dry_run=dry_run):
                return True
        except Exception as exc:
            print("Oops! Try again next time. {0}".format(exc))

    return False
