import re
from urllib.parse import urlsplit
from rapidfuzz import process, fuzz

def normalize(name):
    return " ".join(re.findall(r"\w+", name.casefold().replace("&", " and ")))

def hostname(value):
    try:
        parsed = urlsplit(value if "://" in value else "//" + value)
        if parsed.username is not None or parsed.scheme not in ("", "http", "https"):
            return ""
        if parsed.port is not None:
            return ""
        host = (parsed.hostname or "").rstrip(".")
        if len(host) <= 253 and re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}",host):
            return host
    except ValueError:
        pass
    return ""

def suggestions(query, names):
    matches = process.extract(normalize(query), list(names), scorer=fuzz.ratio, score_cutoff=88, limit=3)
    return [names[key] for key, score, _ in matches if score < 100]
