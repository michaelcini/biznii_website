"""Validate Odoo page routes, fragments, local assets and release/legal invariants."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

ROOT = Path(__file__).resolve().parents[1]
PAGES = ['odoo-mobile.html', 'odoo-mobile-support.html', 'odoo-mobile-privacy.html', 'odoo-mobile-showcase.html', 'index.html', 'privacy.html', 'afterhours.html', 'afterhours-privacy.html', 'odoo/early-access/index.html', 'odoo/early-access/privacy/index.html', 'odoo/terms/index.html']

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path, self.ids, self.links, self.duplicates = path, set(), [], []
        self.feed(path.read_text(encoding='utf-8'))
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs:
            if attrs['id'] in self.ids:
                self.duplicates.append(attrs['id'])
            self.ids.add(attrs['id'])
        for key in ('href', 'src', 'poster'):
            if key in attrs:
                self.links.append(attrs[key])

errors, checked = [], 0
for name in PAGES:
    page = Page(ROOT / name)
    errors.extend(f'{name}: duplicate id {value}' for value in page.duplicates)
    for link in page.links:
        url = urlsplit(link)
        if url.scheme or url.netloc:
            continue
        target = (ROOT / unquote(url.path.lstrip('/'))) if url.path.startswith('/') else (page.path.parent / unquote(url.path)) if url.path else page.path
        if target.is_dir():
            target /= 'index.html'
        checked += 1
        if not target.is_file():
            errors.append(f'{name}: missing {link}')
        elif url.fragment and target.suffix == '.html' and url.fragment not in Page(target).ids:
            errors.append(f'{name}: missing fragment {link}')

product = (ROOT / PAGES[0]).read_text(encoding='utf-8')
terms = (ROOT / PAGES[-1]).read_text(encoding='utf-8')
assert 'free, full-access 3-day trial' in product.lower() and '72 hours' in product and 'one-time purchase for lifetime access' in product
store_url = 'https://play.google.com/store/apps/details?id=com.biznii.bizniiforodoo'
for name in ('index.html', 'odoo-mobile.html', 'odoo-mobile-support.html'):
    store_links = [link for link in Page(ROOT / name).links if urlsplit(link).hostname == 'play.google.com']
    expected = {store_url}
    if name == 'index.html':
        expected.add('https://play.google.com/store/apps/details?id=com.biznii.afterhours')
    assert set(store_links) == expected, name
for name in ('odoo-mobile.html', 'odoo-mobile-support.html', 'odoo-mobile-privacy.html'):
    copy = (ROOT / name).read_text(encoding='utf-8').lower()
    assert all(term not in copy for term in ('coming soon', 'before launch', 'at launch', 'join our early access', 'production rollout', 'register for early access')), name
registration = (ROOT / 'odoo/early-access/index.html').read_text(encoding='utf-8')
assert '<form' not in registration and '/odoo-mobile.html#trial' in registration
assert 'enabled: false' in (ROOT / 'odoo/early-access/config.js').read_text(encoding='utf-8')
for name in ['index.html', *PAGES]:
    public_copy = (ROOT / name).read_text(encoding='utf-8').lower()
    assert all(term not in public_copy for term in ('internal testing', 'prerelease', 'production availability', 'eligible tester', 'audited release', 'instrumented large-account', 'fully durable offline file composition remains deferred', 'data loss is not categorically excluded')), name
assert 'v0.29.18' not in product and 'Show overdue summary now' in product
assert product.count('/odoo/terms/') >= 2
assert len([i for i in Page(ROOT / PAGES[-1]).ids if i not in ('main','menu-toggle','navigation')]) == 16
assert 'mandatory consumer rights' in terms and 'data-protection obligations' in terms
assert 'data loss is not categorically excluded' not in terms
assert 'Google Play billing and promo redemption' in (ROOT / PAGES[2]).read_text(encoding='utf-8')
import xml.etree.ElementTree as ET
import re
locations = [node.text for node in ET.parse(ROOT / 'sitemap.xml').iterfind('.//{*}loc')]
assert len(locations) == len(set(locations))
for url in locations:
    assert url.startswith('https://biznii.com/')
    path = ROOT / urlsplit(url).path.lstrip('/')
    page = (path / 'index.html' if path.is_dir() else path).read_text(encoding='utf-8')
    assert re.findall(r'<link rel="canonical" href="([^"]+)"', page) == [url], url
    assert 'noindex' not in page and 'http-equiv="refresh"' not in page, url
if errors:
    raise SystemExit('\n'.join(errors))
print(f'PASS: {len(PAGES)} public pages, {checked} local asset/route/fragment references, release and legal checks.')
