"""Check generated article inventory and local links without network access."""
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parent
dist = root / 'dist'

class Document(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attrs):
        self.links.extend((tag, v) for k, v in attrs if k in {'href', 'src'} and v)

def main():
    catalog = json.loads((root / 'catalog.json').read_text())
    expected = {f'posts/{row["id"]}/index.html' for row in catalog}
    actual = {p.relative_to(dist).as_posix() for p in (dist / 'posts').glob('*/index.html')}
    assert actual == expected, (actual - expected, expected - actual)
    home = Document(dist / 'index.html')
    assert {href + 'index.html' for tag, href in home.links if tag == 'a' and href.startswith('posts/')} == expected
    for row in catalog:
        doc = Document(dist / 'posts' / row['id'] / 'index.html')
        if row.get('source'):
            assert ('a', row['source']) in doc.links
    archive = json.loads((root / 'csdn-index.json').read_text())
    listing = Document(dist / 'csdn/index.html')
    targets = {href for tag, href in listing.links if tag == 'a'}
    for item in archive:
        key = item['id']
        url = f'../posts/{key}/' if f'posts/{key}/index.html' in actual else f'https://blog.csdn.net/force_eagle/article/details/{key}'
        assert url in targets, url
    errors = []
    for path in dist.rglob('*.html'):
        for tag, href in Document(path).links:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            if parts.path.startswith('/'):
                errors.append((path, href, 'root-relative link'))
                continue
            dest = (path.parent / unquote(parts.path)).resolve()
            if not dest.is_relative_to(dist) or not (dest / 'index.html' if dest.is_dir() else dest).is_file():
                errors.append((path, href, 'missing target'))
    assert not errors, errors
    print(f'Verified {len(expected)} articles, source backlinks and relative link targets')

if __name__ == '__main__':
    main()
