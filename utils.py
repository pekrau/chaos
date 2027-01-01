"Various utility functions."

import datetime as dt
from http import HTTPStatus as HTTP
import json
import time
import unicodedata

import requests
import yaml

import constants


def iso_from_timestamp(timestamp=None, tz=dt.UTC):
    "Convert timestamp to ISO format string in UTC timezone."
    return dt.datetime.fromtimestamp(timestamp or time.time(), tz=tz).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def get_datetime(year, month, day=1):
    "Return the datetime instance for the given day."
    return dt.datetime(year, month, day)


def to_datetime(date, hour=0, minute=0):
    "Convert the date instance to datetime."
    if isinstance(date, dt.datetime):
        return date
    return dt.datetime.combine(date, dt.time(hour, minute))


def normalize(s):
    "Normalize string to ASCII, fold case, replace non-file characters with '-'."
    result = unicodedata.normalize("NFKD", s).encode("ASCII", "ignore")
    result = "".join(
        [
            c if c in constants.FILENAME_CHARACTERS else "-"
            for c in result.decode("utf-8")
        ]
    )
    return result.casefold()


def get_total_pages(total_items):
    "Return the total number of table pages for the given number of items."
    return (total_items - 1) // constants.MAX_PAGE_ITEMS + 1


def split_markdown(content):
    "Split the Markdown file content into frontmatter and text."
    m = constants.FRONTMATTER.match(content)
    if not m:
        raise ValueError
    frontmatter = yaml.safe_load(m.group(1))
    try:
        frontmatter["tags"] = set(frontmatter["tags"])
    except KeyError:
        pass
    return (frontmatter, content[m.start(2) :])


class Timer:
    "Return elapsed time and CPU time since creation of the instance."

    def __init__(self):
        self.time = time.time()
        self.process_time = time.process_time()

    def __str__(self):
        return ", ".join([f"{t[0]}: {t[1]}" for t in self.current.items()])

    @property
    def elapsed(self):
        return time.time() - self.time

    @property
    def cputime(self):
        return time.process_time() - self.process_time

    @property
    def current(self):
        return {
            "Elapsed time": f"{self.elapsed:.3f}",
            "CPU time": f"{self.cputime:.3f}",
        }

    @property
    def now(self):
        return time.strftime("%Y-%m-%d %H:%M:%S")


class Server:
    """Interface to the remote server, given URL and password.

    Methods:
    `get`: HTTP GET
    `post`: HTTP POST
    """

    def __init__(self, url, password):
        self.server = url.rstrip("/")
        self.password = password

    def url(self, path):
        return f"{self.server}{path}"

    @property
    def headers(self):
        return dict(password=self.password)

    def get(self, path=None):
        "GET call to the server. Return the JSON data."
        response = requests.get(self.url(path), headers=self.headers)
        if response.status_code in (HTTP.BAD_GATEWAY, HTTP.SERVICE_UNAVAILABLE):
            sys.exit(f"Error: {response.status_code=}")
        elif response.status_code == HTTP.NOT_FOUND:
            sys.exit(f"Error: no such URL '{response.url}'")
        elif response.status_code != HTTP.OK:
            sys.exit(f"Error: {response.status_code=} {response.content=}")
        return response.json()

    def post(self, path, data, as_content=False):
        """POST call to the server.

        If `as_content` is True, then return the binary content, else the JSON data.
        """
        response = requests.post(
            self.url(path), headers=self.headers, data=json.dumps(data)
        )
        if response.status_code in (HTTP.BAD_GATEWAY, HTTP.SERVICE_UNAVAILABLE):
            sys.exit(f"Error: {response.status_code=}")
        elif response.status_code == HTTP.NOT_FOUND:
            sys.exit(f"Error: no such URL '{response.url}'")
        elif response.status_code != HTTP.OK:
            sys.exit(f"Error: {response.status_code=} {response.content=}")
        if as_content:
            return response.content
        else:
            return response.json()
