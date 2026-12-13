"""The four tools: search, read, summarize, cite.

Every tool returns a plain string. Failures are returned as text (not raised) so
that the LLM can read the problem and try something else.
"""
import math
import re
from collections import Counter
from datetime import date, datetime

import requests
from langchain_core.tools import tool

from . import config

API_URL = "https://en.wikipedia.org/w/api.php"


def _api(params: dict) -> dict:
    """Send one request to the MediaWiki Action API."""
    response = requests.get(
        API_URL,
        params={**params, "format": "json", "formatversion": 2},
        headers={"User-Agent": config.USER_AGENT},
        timeout=20,
    )
    response.raise_for_status()
    return response.json()


def _page(title: str) -> dict | None:
    """Fetch plain text and revision metadata of one article (redirects followed)."""
    data = _api({
        "action": "query", "titles": title, "redirects": 1,
        "prop": "extracts|info|revisions", "explaintext": 1,
        "inprop": "url", "rvprop": "ids|timestamp",
    })
    page = data["query"]["pages"][0]
    return None if page.get("missing") or page.get("invalid") else page


def _clean(text: str) -> str:
    """Cut reference sections and remove section headings."""
    text = re.split(r"\n==+\s*(See also|References|External links|Notes)\s*==+", text)[0]
    text = re.sub(r"==+[^=\n]+==+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@tool
def wikipedia_search(query: str) -> str:
    """Search Wikipedia and list the best matching article titles with short snippets.
    Use this first when the exact article title is not known."""
    try:
        data = _api({"action": "query", "list": "search", "srsearch": query, "srlimit": 5})
        hits = data["query"]["search"]
    except (requests.RequestException, KeyError, ValueError) as error:
        return f"Search failed: {error}"
    if not hits:
        return f"No Wikipedia articles found for '{query}'."
    return "\n".join(
        f"- {h['title']}: {re.sub(r'<[^>]+>', '', h['snippet'])}" for h in hits
    )


@tool
def wikipedia_article(title: str) -> str:
    """Read the opening part of a Wikipedia article. Pass an exact title."""
    try:
        page = _page(title)
    except (requests.RequestException, KeyError, ValueError) as error:
        return f"Could not read the article: {error}"
    if page is None:
        return f"No article titled '{title}'. Use wikipedia_search first."
    text = _clean(page.get("extract", ""))[: config.ARTICLE_CHARS]
    return f"TITLE: {page['title']}\nURL: {page['fullurl']}\n\n{text}"


STOPWORDS = set(
    "a an and are as at be been but by can for from had has have he her his in into is it "
    "its may more most not of on one or other she such than that the their them there these "
    "they this to was were which who will with would also between used using use".split()
)


def extractive_summary(text: str, sentences: int = 5) -> str:
    """Frequency-based extractive summary (after Luhn, 1958).

    Each sentence is scored by how frequent its content words are in the whole
    text, with a small bonus for early sentences. The best ones are returned in
    their original order.
    """
    parts = [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"(])", text) if len(s.split()) > 5]
    if len(parts) <= sentences:
        return " ".join(parts) or text

    def words(s):
        return [w for w in re.findall(r"[a-z]+", s.lower()) if w not in STOPWORDS and len(w) > 2]

    freq = Counter(words(text))

    def score(i):
        tokens = words(parts[i])
        if not tokens:
            return 0.0
        base = sum(freq[w] for w in tokens) / math.sqrt(len(tokens))
        return base * (1 + 0.5 / (1 + i))

    best = sorted(sorted(range(len(parts)), key=score, reverse=True)[:sentences])
    return " ".join(parts[i] for i in best)


@tool
def summarize_text(title: str = "", text: str = "", sentences: int = 5) -> str:
    """Summarize a whole Wikipedia article (pass `title`) or any passage (pass `text`)
    into the given number of key sentences."""
    url = ""
    if title:
        try:
            page = _page(title)
        except (requests.RequestException, KeyError, ValueError) as error:
            return f"Could not read the article: {error}"
        if page is None:
            return f"No article titled '{title}'. Use wikipedia_search first."
        text, url = _clean(page.get("extract", "")), page["fullurl"]
    if not text.strip():
        return "Nothing to summarize: give a title or some text."
    summary = extractive_summary(text, max(1, min(sentences, 10)))
    header = f"SUMMARY ({len(text.split())} words reduced to {len(summary.split())} words)"
    return f"{header}\n{summary}" + (f"\nSOURCE: {url}" if url else "")


def format_citation(title: str, url: str, revised: datetime, accessed: date, style: str) -> str:
    """Format a Wikipedia article reference in APA 7, IEEE or MLA 9 style.
    `url` should be the permanent link to the revision that was read."""
    style = style.lower()
    if style == "ieee":
        return (f'"{title}," Wikipedia. Accessed: {accessed.strftime("%b")}. {accessed.day}, '
                f"{accessed.year}. [Online]. Available: {url}")
    if style == "mla":
        return (f'"{title}." Wikipedia, Wikimedia Foundation, {revised.day} '
                f'{revised.strftime("%B %Y")}, {url}. Accessed {accessed.day} {accessed.strftime("%B %Y")}.')
    return (f"{title}. ({revised.year}, {revised.strftime('%B')} {revised.day}). "
            f"In Wikipedia. {url}")


@tool
def generate_citation(title: str, style: str = "apa") -> str:
    """Create a reference for a Wikipedia article. style is 'apa', 'ieee' or 'mla'.
    Always use this tool for references; never write one from memory."""
    try:
        page = _page(title)
        if page is None:
            return f"No article titled '{title}', so it cannot be cited."
        revision = page["revisions"][0]
        permalink = ("https://en.wikipedia.org/w/index.php?title="
                     f"{requests.utils.quote(page['title'].replace(' ', '_'))}&oldid={revision['revid']}")
        revised = datetime.fromisoformat(revision["timestamp"].replace("Z", "+00:00"))
    except (requests.RequestException, KeyError, ValueError) as error:
        return f"Citation failed: {error}"
    return format_citation(page["title"], permalink, revised, date.today(), style)


TOOLS = [wikipedia_search, wikipedia_article, summarize_text, generate_citation]
