#!/usr/bin/env python3
"""Turn the WordPress theme's <footer class="site-footer"> into a <div>.

The page has two <footer> elements: the old theme footer first, then the FFC
standard footer with the policy links. Tools that read the first <footer> (the
post-deploy smoke test, screen readers' contentinfo landmark) found the theme
one and missed the policy links. The class stays, so the theme CSS still applies.
"""
import pathlib, sys

OPEN = b'<footer id="colophon" class="site-footer'
root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else 'public')
changed = 0
for f in root.rglob('*.html'):
    b = f.read_bytes()
    i = b.find(OPEN)
    if i < 0:
        continue
    j = b.find(b'</footer>', i)
    if j < 0:
        continue
    b = b[:i] + b'<div id="colophon" class="site-footer' + b[i + len(OPEN):j] + b'</div>' + b[j + len(b'</footer>'):]
    f.write_bytes(b)
    changed += 1
print(f'{changed} files changed')
