#!/usr/bin/env python3
"""Idempotent clean-up of the cloned WordPress pages in public/.

- Drops the sidebar "Meta" widget (its Log in / feed links were already dead
  and removed; only an empty list and a WordPress.org link were left).
- Drops "Proudly powered by WordPress" from the theme footer: the site is no
  longer on WordPress.
- Renames the FFC footer's "Cookie settings" link to "Cookie Preferences" and
  adds the "Do Not Sell or Share My Personal Information" opt-out link, which
  the privacy and cookie policies tell readers to find in the footer.

Run: python3 scripts/mmfix.py public
"""
import pathlib
import re
import sys

root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "public")

META_RE = re.compile(r'<section id="meta-2" class="widget widget_meta">.*?</section>', re.S)
SITE_INFO_RE = re.compile(r'<div class="site-info">\s*<a href="https://wordpress\.org/" class="imprint">\s*Proudly powered by WordPress\s*</a>\s*</div><!-- \.site-info -->', re.S)
LINK_STYLE = 'style="color:inherit;text-decoration:underline"'
OLD_SETTINGS = f'<a href="#" id="ffc-cookie-settings" {LINK_STYLE}>Cookie settings</a>'
NEW_SETTINGS = (
    f'<a href="#" id="ffc-cookie-settings" {LINK_STYLE}>Cookie Preferences</a> | '
    f'<a href="#" id="ffc-do-not-sell" {LINK_STYLE}>Do Not Sell or Share My Personal Information</a>'
)
OLD_JS = 'if(s)s.addEventListener("click",function(e){e.preventDefault();n.hidden=false;});'
NEW_JS = OLD_JS + (
    'var d=document.getElementById("ffc-do-not-sell");'
    'if(d)d.addEventListener("click",function(e){e.preventDefault();set(false);'
    'd.textContent="You have opted out of sale and sharing";});'
)

# Head tags the FFC post-deploy smoke check expects on every site (the Next
# layout adds them to template pages; the cloned WordPress pages lack them).
# The CSP is deliberately permissive enough for the theme's inline scripts.
CSP = (
    "default-src 'self' https: data: blob: 'unsafe-inline'; "
    "script-src 'self' https: 'unsafe-inline'; object-src 'none'; base-uri 'self'; "
    "form-action 'self' https:"
)
HEAD_MARK = "ffc-head-meta"


def head_tags(rel: str) -> str:
    return (
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}" data-{HEAD_MARK}>'
        '<meta name="referrer" content="strict-origin-when-cross-origin">'
        '<meta name="theme-color" content="#222222">'
        f'<link rel="manifest" href="{rel}manifest.webmanifest">'
    )


changed = 0
for p in sorted(root.rglob("*.html")):
    t = p.read_text(encoding="utf-8")
    o = t
    if HEAD_MARK not in t and "wp-theme-twentyseventeen" in t:
        depth = len(p.relative_to(root).parts) - 1
        rel = "../" * depth if depth else "./"
        t = re.sub(r"(<meta charset=[^>]*>)", lambda m: m.group(1) + head_tags(rel), t, count=1)
    # Three photos are missing on the live site too (no Wayback copy); their
    # <img> tags point at saved WordPress 404 pages and render as broken icons.
    t = re.sub(
        r'<img[^>]*src="[^"]*wp-content/uploads/20\d\d/\d\d/'
        r'(?:chevak-o|chevak-at-DuckDuckGo|lake-2665086_960_720)\.html"[^>]*/?>',
        "",
        t,
    )
    # Monthly archives: WordPress printed the crawl date as the <title>
    # ("December 6, 2026") instead of the month. Use the month the page lists.
    am = re.fullmatch(r"(20\d\d)/(\d\d)/index\.html", p.relative_to(root).as_posix())
    if am:
        import calendar
        month = f"{calendar.month_name[int(am.group(2))]} {am.group(1)}"
        t = re.sub(r"<title>[^<|]*\|", f"<title>{month} |", t, count=1)
        t = re.sub(r'(<meta property="og:title" content=")[^"|]*\|', rf"\g<1>{month} |", t, count=1)
    # The live menu links the donation page over plain http.
    t = t.replace("http://sam.givingfuel.com/", "https://sam.givingfuel.com/")
    # Hummingbird's dns-prefetch hints for Google Analytics/APIs/Gravatar:
    # nothing on the copy loads from those hosts.
    t = re.sub(r"<link rel='dns-prefetch' href='http://[^']*' />\n?", "", t)
    # A 2018 Facebook profile photo hotlinked from fbcdn; the signed URL
    # expired in 2018 (oe=5B492135), so it is broken on the live site too.
    t = re.sub(r'<img[^>]*src="https://scontent[^"]*\.fbcdn\.net/[^"]*"[^>]*/?>', "", t)
    t = META_RE.sub("", t)
    t = SITE_INFO_RE.sub("", t)
    if "ffc-do-not-sell" not in t:
        t = t.replace(OLD_SETTINGS, NEW_SETTINGS)
        t = t.replace(OLD_JS, NEW_JS)
    if t != o:
        p.write_text(t, encoding="utf-8", newline="")
        changed += 1
print(f"[mmfix] {changed} file(s) changed")
