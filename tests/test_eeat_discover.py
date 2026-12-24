"""Tests E-E-A-T and Google Discover signals for Gangaka blog posts and news."""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


def test_blog_post_jsonld_uses_person_author():
    blog_dir = SITE / "blog"
    post_pages = [p for p in blog_dir.glob("*/index.html") if p.is_file()]
    assert post_pages, "No built blog posts found under site/blog/"

    html = post_pages[0].read_text(encoding="utf-8")
    blocks = re.findall(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    )
    article_blocks = [
        json.loads(b)
        for b in blocks
        if json.loads(b).get("@type") in ("BlogPosting", "NewsArticle")
    ]
    assert article_blocks, f"No BlogPosting/NewsArticle JSON-LD in {post_pages[0]}"
    author = article_blocks[0]["author"]
    assert author["@type"] == "Person"
    assert author["name"]
    assert author["url"].endswith("/como-verificamos/")


def test_blog_post_has_visible_author_bio_and_disclosure():
    blog_dir = SITE / "blog"
    post_pages = [p for p in blog_dir.glob("*/index.html") if p.is_file()]
    assert post_pages, "No built blog posts found under site/blog/"

    html = post_pages[0].read_text(encoding="utf-8")
    assert 'class="author-bio"' in html
    assert 'href="/como-verificamos/"' in html
    assert "Divulgación:" in html
    assert "Cassiel" in html
