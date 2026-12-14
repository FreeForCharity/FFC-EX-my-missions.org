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

changed = 0
for p in sorted(root.rglob("*.html")):
    t = p.read_text(encoding="utf-8")
    o = t
    t = META_RE.sub("", t)
    t = SITE_INFO_RE.sub("", t)
    if "ffc-do-not-sell" not in t:
        t = t.replace(OLD_SETTINGS, NEW_SETTINGS)
        t = t.replace(OLD_JS, NEW_JS)
    if t != o:
        p.write_text(t, encoding="utf-8", newline="")
        changed += 1
print(f"[mmfix] {changed} file(s) changed")
