"""Beleefd ophalen: robots.txt, wachttijd per site en herhalen bij storingen."""
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

from .config import DELAY, UA

_robots, _last = {}, {}


def allowed(url):
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(fetch(base + "/robots.txt", check=False).splitlines())
        except Exception:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def fetch(url, check=True):
    if check and not allowed(url):
        raise PermissionError(f"robots.txt verbiedt {url}")
    host = urllib.parse.urlparse(url).netloc
    wait = DELAY - (time.time() - _last.get(host, 0))
    if wait > 0:
        time.sleep(wait)
    err = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "nl"})
            with urllib.request.urlopen(req, timeout=30) as r:
                _last[host] = time.time()
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            _last[host] = time.time()
            if e.code == 404 and not check:
                return ""
            if e.code < 500 and e.code != 429:
                raise
            err = e
        except Exception as e:  # netwerkfout: opnieuw proberen
            err = e
        time.sleep(3 * (attempt + 1))
    raise err


def haal(url):
    """fetch(), en wacht langer als robots.txt een Crawl-delay noemt."""
    allowed(url)  # leest robots.txt van deze site in
    p = urllib.parse.urlparse(url)
    rp = _robots.get(f"{p.scheme}://{p.netloc}")
    delay = float((rp.crawl_delay(UA) if rp else None) or 0)
    wacht = delay - (time.time() - _last.get(p.netloc, 0))
    if delay and wacht > 0:
        time.sleep(wacht)
    return fetch(url)
