import re
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

SITEMAP_URL = "https://sterlites.com/sitemap.xml"
NS = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
ACRONYMS = ("Ai", "Llm", "Rag", "Mcp", "X402", "Go", "Api", "Sse", "Bm25", "Os")


def fetch_xml(url: str) -> ET.Element:
    req = urllib.request.Request(url, headers={"User-Agent": "SterlitesProfileSync/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return ET.fromstring(resp.read())


def collect_urls(url: str) -> list[tuple[str, str]]:
    root = fetch_xml(url)
    entries: list[tuple[str, str]] = []
    if root.tag.endswith("sitemapindex"):
        for sm in root.findall("sm:sitemap", NS):
            loc = sm.findtext("sm:loc", default="", namespaces=NS).strip()
            if loc:
                entries.extend(collect_urls(loc))
    else:
        for u in root.findall("sm:url", NS):
            loc = u.findtext("sm:loc", default="", namespaces=NS).strip()
            mod = u.findtext("sm:lastmod", default="", namespaces=NS).strip()
            if "/blog/" in loc and not loc.rstrip("/").endswith("/blog"):
                entries.append((mod, loc))
    return entries


def main() -> None:
    entries = sorted(set(collect_urls(SITEMAP_URL)), key=lambda x: x[0], reverse=True)
    posts = []
    for _, url in entries[:5]:
        title = url.rstrip("/").split("/")[-1].replace("-", " ").title()
        for ac in ACRONYMS:
            title = re.sub(rf"\b{ac}\b", "x402" if ac == "X402" else ac.upper(), title)
        posts.append(f"- [{title}]({url})")

    if not posts:
        print("No blog URLs found; leaving README untouched.")
        return

    readme = Path("README.md")
    content = readme.read_text(encoding="utf-8")
    block = "<!-- BLOG-POST-LIST:START -->\n" + "\n".join(posts) + "\n<!-- BLOG-POST-LIST:END -->"
    updated = re.sub(r"<!-- BLOG-POST-LIST:START -->.*?<!-- BLOG-POST-LIST:END -->", block, content, flags=re.DOTALL)
    if updated != content:
        readme.write_text(updated, encoding="utf-8")
        print(f"Synced {len(posts)} essays.")


if __name__ == "__main__":
    main()
