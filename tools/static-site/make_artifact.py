"""Turn the generated site into the shape the Artifact tool publishes: a body-only root page with the CSS and the two
scripts (page.js, contribute.js) inlined, and every subpage with them inlined too, so nothing depends on a same-origin
file. The forms an Add link builds are fetched from the site, so in this variant each one opens on GitHub.
    python3 make_artifact.py site/ site_artifact/
"""
import os, re, shutil, sys
src, dst = sys.argv[1], sys.argv[2]
if os.path.isdir(dst): shutil.rmtree(dst)
os.makedirs(os.path.join(dst, 'p')); os.makedirs(os.path.join(dst, 'data'))
css = open(os.path.join(src, 'ise.css')).read()
style = '<style>' + css + '</style>'
scripts = {fn: '<script>' + open(os.path.join(src, fn), encoding='utf-8').read() + '</script>' for fn in ('page.js', 'contribute.js')}


def inlined(h, up=''):
    """A page with its styles in its head and its scripts at the end of its body, where the page is all there."""
    h, last = h.replace(f'<link rel="stylesheet" href="{up}ise.css">', style), ''
    for fn, script in scripts.items():
        tag = f'<script src="{up}{fn}" defer></script>'
        if tag in h: h, last = h.replace(tag, ''), last + script
    at = h.rindex('</body>')
    return h[:at] + last + h[at:]


for fn in os.listdir(os.path.join(src, 'p')):
    if not fn.endswith('.html'): continue        # the per-page JSON belongs to the site, not to the artifact
    with open(os.path.join(src, 'p', fn)) as fh:
        h = inlined(fh.read(), '../')
    with open(os.path.join(dst, 'p', fn), 'w') as fh: fh.write(h)
for fn in ('method.html', 'reading.html'):        # the pages every belief page's headings link
    path = os.path.join(src, fn)
    if not os.path.exists(path): continue
    with open(path) as fh:
        h = inlined(fh.read())
    with open(os.path.join(dst, fn), 'w') as fh: fh.write(h)
idx = inlined(open(os.path.join(src, 'index.html')).read())
idx = idx[idx.index('<title>'):]                         # drop doctype, html, head opening, metas
idx = idx.replace('</head><body>', '')
idx = idx.replace('</body></html>', '')
open(os.path.join(dst, 'index.html'), 'w').write(idx)
shutil.copy(os.path.join(src, 'data', 'ise.json'), os.path.join(dst, 'data', 'ise.json'))
print('artifact variant:', len([f for f in os.listdir(os.path.join(dst, 'p')) if f.endswith('.html')]), 'pages')
