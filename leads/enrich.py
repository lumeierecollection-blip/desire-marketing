"""Scrapy contact crawl plus email verification."""
import json
import os
import re
import urllib.request

from email_validator import EmailNotValidError, validate_email

from . import ledger

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
JUNK = ("example.", "sentry", "wixpress", "domain.com", "email.com", ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
ROLES = ("info", "bookings", "reservations", "admin", "hello", "enquiries", "office", "contact", "reception", "sales", "accounts")
SOCIAL = ("facebook.com/", "instagram.com/", "linkedin.com/company", "twitter.com/", "x.com/", "tiktok.com/@")


def extract_emails(text):
    found = []
    for match in EMAIL_RE.findall(text or ""):
        email = match.strip(".").lower()
        if not any(j in email for j in JUNK) and email not in found:
            found.append(email)
    return found


def best_email(candidates, website):
    """candidates: {email: source_url}. Business-domain role addresses first; unrelated domains rejected."""
    site = ledger.domain(website)

    def rank(email):
        local, _, host = email.partition("@")
        own = bool(site) and (host == site or site.endswith("." + host) or host.endswith("." + site))
        return (own, local in ROLES, host in ledger.FREEMAIL)

    usable = [e for e in candidates if rank(e)[0] or rank(e)[2]]
    return max(usable, key=rank) if usable else None


def crawl(targets, max_pages=4):
    """targets: [(id, url)] -> {id: {emails, contact_page, socials}}. Obeys robots.txt."""
    import scrapy
    from scrapy.crawler import CrawlerProcess

    results = {pid: {"emails": {}, "contact_page": None, "socials": []} for pid, _ in targets}

    class ContactSpider(scrapy.Spider):
        name = "contacts"

        async def start(self):
            for pid, url in targets:
                url = url if "://" in url else "http://" + url
                yield scrapy.Request(url, self.parse, meta={"pid": pid, "home": True}, dont_filter=True)

        def parse(self, response):
            if not isinstance(response, scrapy.http.TextResponse):
                return
            out = results[response.meta["pid"]]
            mailtos = " ".join(response.css('a[href^="mailto:"]::attr(href)').getall())
            visible = " ".join(response.xpath("//body//text()[not(ancestor::script) and not(ancestor::style)]").getall())
            for email in extract_emails(mailtos + " " + visible):
                out["emails"].setdefault(email, response.url)
            links = []
            for href in response.css("a::attr(href)").getall():
                try:
                    links.append(response.urljoin(href))
                except ValueError:
                    pass
            out["socials"] = sorted(set(out["socials"]) | {u for u in links if any(s in u for s in SOCIAL)})[:8]
            if not response.meta["home"]:
                return
            site = ledger.domain(response.url)
            pages = [u for u in dict.fromkeys(links)
                     if u.startswith("http") and ledger.domain(u) == site and re.search(r"contact|about", u, re.I)]
            pages.sort(key=lambda u: "contact" not in u.lower())
            out["contact_page"] = next((u for u in pages if "contact" in u.lower()), None)
            for url in pages[:max_pages - 1]:
                yield scrapy.Request(url, self.parse, meta={"pid": response.meta["pid"], "home": False}, dont_filter=True)

    process = CrawlerProcess(settings={
        "ROBOTSTXT_OBEY": True, "DOWNLOAD_DELAY": 1, "DOWNLOAD_TIMEOUT": 15, "RETRY_TIMES": 1,
        "DOWNLOAD_MAXSIZE": 2_000_000, "LOG_LEVEL": "CRITICAL", "TELNETCONSOLE_ENABLED": False,
        "USER_AGENT": "DesireLeadBot/1.0 (+mailto:desiredetergents@gmail.com)"})
    process.crawl(ContactSpider)
    process.start()
    return results


def reacher_status(result):
    if (result.get("smtp") or {}).get("is_catch_all"):
        return "catch-all"
    return {"safe": "verified", "risky": "risky", "invalid": "invalid"}.get(result.get("is_reachable"), "unknown")


def verify(email, check_dns=True):
    """invalid = bad syntax or no mail server. Without Reacher (needs port 25) nothing is ever 'verified'."""
    try:
        validate_email(email, check_deliverability=check_dns)
    except EmailNotValidError:
        return "invalid"
    url = os.environ.get("REACHER_URL")
    if not url:
        return "unknown"
    req = urllib.request.Request(url.rstrip("/") + "/v0/check_email", data=json.dumps({"to_email": email}).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return reacher_status(json.load(resp))
    except (OSError, ValueError):
        return "unknown"


def enrich(db, limit=150):
    rows = db.execute("SELECT id, website FROM prospects WHERE enriched_at IS NULL AND website != '' "
                      "AND website IS NOT NULL LIMIT ?", (limit,)).fetchall()
    if not rows:
        return {"crawled": 0, "with_email": 0}
    results = crawl([(r["id"], r["website"]) for r in rows])
    found = 0
    for r in rows:
        data = results[r["id"]]
        fields = {"enriched_at": ledger.now(), "contact_page": data["contact_page"], "socials": data["socials"]}
        email = best_email(data["emails"], r["website"])
        if email:
            found += 1
            fields.update(email=email, email_status=verify(email), email_source_url=data["emails"][email],
                          email_found_at=ledger.now())
        ledger.update(db, r["id"], **fields)
    db.commit()
    return {"crawled": len(rows), "with_email": found}
