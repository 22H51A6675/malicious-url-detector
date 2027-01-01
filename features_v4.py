"""Extract structural features without the dataset's scheme and www prefix shortcuts."""
import ipaddress
from urllib.parse import urlsplit


LABELS = ["Hostname length", "Path length", "First directory length", "Hyphens",
          "At signs", "Question marks", "Percent signs", "Dots", "Equals signs",
          "Query length", "Longest label", "Hostname digits", "Digits", "Letters",
          "Path slashes", "IP literal"]


def extract_features(url):
    raw = url.strip()
    parsed = urlsplit(raw if raw.lower().startswith(("http://", "https://", "ftp://"))
                      else "//" + raw.removeprefix("//"))
    host = (parsed.hostname or "").lower().rstrip(".").removeprefix("www.")
    try:
        ipaddress.ip_address(host)
        is_ip = 1
    except ValueError:
        is_ip = 0
    path = "" if parsed.path == "/" else parsed.path
    credentials = parsed.netloc.rpartition("@")[0] + "@" if "@" in parsed.netloc else ""
    text = credentials + host + path
    if parsed.query:
        text += "?" + parsed.query
    if parsed.fragment:
        text += "#" + parsed.fragment
    return [len(host), len(path), len(path.lstrip("/").split("/")[0]),
            *(text.count(char) for char in "-@?%.="), len(parsed.query),
            max(map(len, host.split("."))), sum(c.isdigit() for c in host),
            sum(c.isdigit() for c in text), sum(c.isalpha() for c in text),
            path.count("/"), is_ip]
