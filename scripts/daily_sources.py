"""Collect public source material for the daily technology digest."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html import unescape
from html.parser import HTMLParser
import json
import re
from urllib.error import URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree


TECH_FEEDS = {
    "BBC 科技": "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
    "Google AI": "https://blog.google/innovation-and-ai/rss/",
    "OpenAI": "https://openai.com/news/rss.xml",
    "NVIDIA Developer": "https://developer.nvidia.com/blog/feed/",
    "CNCF": "https://www.cncf.io/feed/",
}
KUBERNETES_BLOG = "https://kubernetes.io/feed.xml"
KUBERNETES_CVES = "https://kubernetes.io/docs/reference/issues-security/official-cve-feed/feed.xml"
HN_API = "https://hacker-news.firebaseio.com/v0"
GITHUB_API = "https://api.github.com"
TRENDING_URL = "https://github.com/trending?since=daily"
MAX_RESPONSE_BYTES = 3_000_000
SIG_LABELS = {"sig/network", "sig/node", "sig/scheduling", "sig/api-machinery"}
SOURCE_ERRORS = (OSError, URLError, ValueError, ElementTree.ParseError)


def fetch(url, token=""):
    headers = {"User-Agent": "clyi-tech-daily/1.0"}
    is_github_api = urlsplit(url).netloc == "api.github.com"
    if is_github_api:
        headers["Accept"] = "application/vnd.github+json"
    request = Request(url, headers=headers)
    if is_github_api and token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    with urlopen(request, timeout=12) as response:
        data = response.read(MAX_RESPONSE_BYTES + 1)
    if len(data) > MAX_RESPONSE_BYTES:
        raise ValueError("Response exceeds source size limit")
    return data


def fetch_json(url, token=""):
    return json.loads(fetch(url, token))


def clean_text(value, limit=440):
    value = re.sub(r"<!--.*?-->|<(script|style)\b[^>]*>.*?</\1\s*>", " ", value, flags=re.I | re.S)
    value = re.sub(r"</?[A-Za-z][^>]*>", " ", value)
    value = " ".join(unescape(value).split())
    if len(value) <= limit:
        return value
    return value[:limit].rsplit(" ", 1)[0] + "…"


def secure_link(value):
    if not isinstance(value, str) or any(character.isspace() for character in value):
        return ""
    try:
        parsed = urlsplit(value)
    except ValueError:
        return ""
    if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password:
        return value
    return ""


def source_date(value):
    if not value:
        return None
    try:
        result = datetime.fromisoformat(value)
    except ValueError:
        try:
            result = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
    if result and result.tzinfo is not None:
        return result.astimezone(timezone.utc)
    return None


def utc_string(value):
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def entry_text(element, *names):
    for name in names:
        child = element.find(f"{{*}}{name}")
        if child is not None:
            return "".join(child.itertext()).strip()
    return ""


def read_feed(url, name, start, end, status="", limit=5):
    document = ElementTree.fromstring(fetch(url))
    kind = document.tag.rsplit("}", 1)[-1]
    if kind not in {"rss", "feed", "RDF"}:
        raise ValueError("Expected an RSS or Atom feed")
    entries = document.findall(".//{*}item") + document.findall("{*}entry")
    rows = []
    for entry in entries:
        # Atom updated dates can reflect edits to old stories. Prefer publication dates.
        published = source_date(entry_text(entry, "published", "pubDate", "date", "updated"))
        if not published or not start <= published < end:
            continue
        link = entry_text(entry, "link")
        for candidate in entry.findall("{*}link"):
            if candidate.get("rel", "alternate") == "alternate" and candidate.get("href"):
                link = candidate.get("href")
                break
        if name == "arXiv" and link.startswith("http://arxiv.org/abs/"):
            link = "https://" + link.removeprefix("http://")
        title = clean_text(entry_text(entry, "title"), 200)
        link = secure_link(urljoin(url, link)) if link else ""
        if link and title:
            if name == "Ars Technica" and urlsplit(link).path.startswith("/shopping/"):
                continue
            rows.append({
                "title": title,
                "url": link,
                "detail": clean_text(entry_text(entry, "description", "summary", "content")),
                "source": name,
                "status": status,
                "published": utc_string(published),
            })
    return sorted(rows, key=lambda row: row["published"], reverse=True)[:limit]


def github_search(repo, kind, start, end, token):
    start_date = start.astimezone(timezone.utc).isoformat(timespec="seconds")
    end_date = end.astimezone(timezone.utc).isoformat(timespec="seconds")
    date_field = "merged" if kind == "merged" else "created"
    state = "is:merged" if kind == "merged" else "is:open draft:false"
    query = f"repo:{repo} is:pr {state} {date_field}:{start_date}..{end_date}"
    search = urlencode({"q": query, "sort": "updated", "per_page": 100})
    response = fetch_json(f"{GITHUB_API}/search/issues?{search}", token)
    raw_items = response.get("items")
    if not isinstance(raw_items, list):
        raise ValueError("GitHub returned an invalid PR search result")

    ranked = []
    for item in raw_items:
        pull_request = item.get("pull_request") or {}
        date = pull_request.get("merged_at") if kind == "merged" else item.get("created_at")
        published = source_date(date)
        if not published or not start <= published < end or item.get("draft"):
            continue
        if (item.get("user") or {}).get("type") == "Bot":
            continue
        link = secure_link(item.get("html_url"))
        title = clean_text(item.get("title") or "", 200)
        if not link or not title:
            continue
        labels = {label["name"] for label in item.get("labels", []) if "name" in label}
        focus = sorted(labels & SIG_LABELS)
        score = 3 * bool(focus) + 2 * bool({"kind/bug", "kind/feature"} & labels)
        if "kind/cleanup" in labels or "kind/documentation" in labels:
            score -= 2
        if re.match(r"^(?:\[?automated\b|bump\b|update dependencies\b)", title, re.I):
            score -= 3
        if re.match(r"^(?:\[release-[^\]]+\]\s*)?(?:manual\s+)?cherry[ -]pick\b", title, re.I):
            score -= 4
        body = re.sub(r"(?s)<!--.*?-->", "", item.get("body") or "")
        summary = re.search(
            r"(?ims)^#{2,6}[ \t]+what this pr does[^\n]*\n(.*?)(?=^#{2,6}[ \t]|\Z)",
            body,
        )
        if summary:
            detail = clean_text(summary.group(1))
        elif repo == "kubernetes/enhancements":
            detail = clean_text(body)
        else:
            detail = ""
        if focus:
            detail = f"{'、'.join(focus)} · {detail}".rstrip(" ·")
        status = "PR 已合并，版本收录待查" if kind == "merged" else "PR 开放，待合并"
        ranked.append((score, {
            "title": title,
            "url": link,
            "detail": detail,
            "source": repo,
            "status": status,
            "published": utc_string(published),
        }))

    ranked.sort(key=lambda item: (item[0], item[1]["published"]), reverse=True)
    selected = [row for score, row in ranked if score >= 0][:4]
    incomplete = response.get("incomplete_results") or response.get("total_count", 0) > len(raw_items)
    notes = [f"{repo} 的部分 PR 超出检索覆盖范围。"] if incomplete else []
    return selected, notes


def kubernetes_releases(start, end, token):
    url = f"{GITHUB_API}/repos/kubernetes/kubernetes/releases?per_page=30"
    releases = fetch_json(url, token)
    if not isinstance(releases, list):
        raise ValueError("GitHub returned an invalid release list")
    rows = []
    for release in releases:
        published = source_date(release.get("published_at"))
        title = clean_text(release.get("name") or release.get("tag_name") or "", 200)
        link = secure_link(release.get("html_url"))
        if not published or not start <= published < end or not title or not link or release.get("draft"):
            continue
        rows.append({
            "title": f"Kubernetes {title}" if not title.startswith("Kubernetes") else title,
            "url": link,
            "detail": "",
            "source": "Kubernetes Releases",
            "status": "预发布版本" if release.get("prerelease") else "正式发布",
            "published": utc_string(published),
        })
    return sorted(rows, key=lambda row: row["published"], reverse=True)[:5]


def kubernetes_advisories(start, end):
    advisories = read_feed(KUBERNETES_CVES, "Kubernetes 官方 CVE 公告", start, end, "安全公告")
    for entry in advisories:
        entry["detail"] = ""
    return advisories


def collect_hn():
    ids = fetch_json(f"{HN_API}/topstories.json")
    if not isinstance(ids, list) or not ids:
        raise ValueError("Hacker News returned no ranked stories")

    def read_item(rank, item_id):
        try:
            item = fetch_json(f"{HN_API}/item/{int(item_id)}.json")
            if not item or item.get("deleted") or item.get("dead"):
                return None
            discussion = f"https://news.ycombinator.com/item?id={int(item_id)}"
            title = clean_text(item.get("title") or "", 200)
            if not title:
                return None
            return {
                "title": title,
                "url": secure_link(item.get("url")) or discussion,
                "discussion_url": discussion,
                "detail": "",
                "source": "Hacker News",
                "status": "",
                "rank": rank,
            }
        except SOURCE_ERRORS:
            return None

    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = [pool.submit(read_item, rank, item_id) for rank, item_id in enumerate(ids[:10], 1)]
        rows = [row for future in futures if (row := future.result()) is not None]
    return rows, (["Hacker News 首页部分条目未能读取。"] if len(rows) < 10 else [])


class TrendingPage(HTMLParser):
    """Read repository links and descriptions inside GitHub's trending cards."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.card = None
        self.in_heading = False
        self.in_description = False

    def handle_starttag(self, tag, attr_list):
        attrs = dict(attr_list)
        if tag == "article" and "Box-row" in (attrs.get("class") or "").split():
            self.card = {"repo": "", "description": []}
        if self.card is None:
            return
        if tag == "h2":
            self.in_heading = True
        if tag == "a" and self.in_heading:
            href = attrs.get("href") or ""
            if re.fullmatch(r"/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?", href):
                self.card["repo"] = href.strip("/")
        if tag == "p":
            self.in_description = True

    def handle_data(self, value):
        if self.card is not None and self.in_description:
            self.card["description"].append(value)

    def handle_endtag(self, tag):
        if tag == "h2":
            self.in_heading = False
        if tag == "p":
            self.in_description = False
        if tag == "article" and self.card is not None:
            repo = self.card["repo"]
            if repo:
                self.rows.append({
                    "title": repo,
                    "url": f"https://github.com/{repo}",
                    "detail": clean_text("".join(self.card["description"])),
                    "source": "GitHub Trending",
                    "status": "",
                    "rank": len(self.rows) + 1,
                })
            self.card = None
            self.in_heading = False
            self.in_description = False


def collect_trending():
    parser = TrendingPage()
    parser.feed(fetch(TRENDING_URL).decode("utf-8"))
    parser.close()
    if not parser.rows:
        raise ValueError("GitHub Trending returned no readable repository cards")
    return parser.rows[:5]


def collect_science(start, end):
    utc_start = start.astimezone(timezone.utc).strftime("%Y%m%d%H%M")
    utc_end = end.astimezone(timezone.utc).strftime("%Y%m%d%H%M")
    research = (
        '((cat:math.* AND (abs:"Lean theorem prover" OR abs:"large language model"))'
        ' OR ((cat:gr-qc OR cat:hep-th OR cat:astro-ph.CO)'
        ' AND (abs:"large language model" OR abs:"machine learning")))'
    )
    query = urlencode({
        "search_query": f"{research} AND submittedDate:[{utc_start} TO {utc_end}]",
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": 18,
    })
    return read_feed(
        f"https://export.arxiv.org/api/query?{query}",
        "arXiv",
        start,
        end,
        status="arXiv 预印本",
        limit=4,
    )


def collect_sources(start: datetime, end: datetime, github_token: str = "") -> dict:
    """Return ordered source rows and Chinese diagnostics for incomplete coverage."""
    if start.tzinfo is None or end.tzinfo is None or start >= end:
        raise ValueError("The coverage window must have ordered timezone-aware endpoints")

    result = {key: [] for key in ("headlines", "kubernetes", "science", "hn", "trending", "notes")}
    with ThreadPoolExecutor(max_workers=10) as pool:
        requests = [
            ("headlines", name, pool.submit(read_feed, url, name, start, end))
            for name, url in TECH_FEEDS.items()
        ]
        requests.extend([
            ("kubernetes", "Kubernetes Releases", pool.submit(kubernetes_releases, start, end, github_token)),
            ("kubernetes", "Kubernetes 官方 CVE 公告", pool.submit(kubernetes_advisories, start, end)),
            ("kubernetes", "Kubernetes 官方博客", pool.submit(
                read_feed, KUBERNETES_BLOG, "Kubernetes 官方博客", start, end, "官方文章"
            )),
            ("science", "arXiv", pool.submit(collect_science, start, end)),
            ("hn", "Hacker News 首页", pool.submit(collect_hn)),
            ("trending", "GitHub Trending", pool.submit(collect_trending)),
        ])
        for repo in ("kubernetes/kubernetes", "kubernetes/enhancements"):
            for kind, label in (("merged", "已合并 PR"), ("open", "新开 PR")):
                future = pool.submit(github_search, repo, kind, start, end, github_token)
                requests.append(("kubernetes", f"{repo} {label}", future))

        for key, name, future in requests:
            try:
                rows = future.result()
                if isinstance(rows, tuple):
                    rows, notes = rows
                    result["notes"].extend(notes)
                result[key].extend(rows)
            except SOURCE_ERRORS as error:
                print(f"Source unavailable: {name} ({type(error).__name__})")
                result["notes"].append(f"{name} 本期未能读取。")

    for key in ("headlines", "kubernetes", "science"):
        unique = {}
        for row in result[key]:
            unique.setdefault(row["url"], row)
        result[key] = list(unique.values())
    result["headlines"].sort(key=lambda row: row["published"], reverse=True)
    result["headlines"] = result["headlines"][:24]
    result["notes"] = list(dict.fromkeys(result["notes"]))
    return result
