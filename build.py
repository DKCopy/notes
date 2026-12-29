"""Build a portable GitHub Pages site from editorially selected Markdown."""
import html
import json
import re
import shutil
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parent
DIST = ROOT / 'dist'
TITLE = '力鹰 · 技术笔记'
TOPICS = ['高性能网络', '网络协议与运维', '系统与硬件', '语言与构建', '多媒体与通信']
esc = html.escape

def page(title, prefix, content, *, home=False):
    css = prefix + 'ui/style.css'
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="force_eagle 的系统、网络与软件工程技术笔记。">
<title>{esc(title)}</title><link rel="stylesheet" href="{css}">
{f'<script src="{prefix}ui/search.js" defer></script>' if home else ''}
</head><body>
<a class="skip" href="#main">跳到正文</a>
<header class="bar"><div class="wrap"><a class="brand" href="{prefix}"><span>FE</span> 力鹰笔记</a>
<nav aria-label="站点导航"><a href="{prefix}#archive">文章归档</a><a href="https://blog.csdn.net/force_eagle">CSDN 原博客 ↗</a></nav></div></header>
<main id="main" class="wrap">{content}</main>
<footer class="wrap footer"><span>FORCE_EAGLE / TECH NOTES</span><a href="{prefix}">返回首页 ↑</a></footer>
</body></html>'''

def render_markdown(body, row, published, used):
    md = MarkdownIt('commonmark', {'html': False}).enable(['table', 'strikethrough'])
    tokens = md.parse(body)
    for block in tokens:
        if block.type == 'heading_open':
            level = min(int(block.tag[1]) + 1, 6)
            block.tag = f'h{level}'
        if block.type == 'heading_close':
            block.tag = f'h{min(int(block.tag[1]) + 1, 6)}'
        for token in block.children or []:
            if token.type == 'image':
                src = token.attrGet('src') or ''
                if not src.startswith('../assets/'):
                    token.type = 'text'
                    token.content = '[外部图片未迁移，请参阅 CSDN 原文]'
                    token.children = None
                    continue
                rel = Path(unquote(src.removeprefix('../assets/')))
                if len(rel.parts) != 2 or not rel.parts[0].isdigit() or rel.name in ('..', '.') or not (ROOT / 'assets' / rel).is_file():
                    raise ValueError(f'{row["id"]}: invalid image {src}')
                used.add(rel)
                token.attrSet('src', '../../assets/' + quote(rel.as_posix()))
                token.attrSet('loading', 'lazy')
            elif token.type == 'link_open':
                href = token.attrGet('href') or ''
                parsed = urlsplit(href)
                match = re.fullmatch(r'/force_eagle/article/details/(\d+)/?', parsed.path)
                if parsed.hostname == 'blog.csdn.net' and match and match[1] in published and not parsed.fragment:
                    token.attrSet('href', f'../{match[1]}/')
                elif href and not parsed.scheme and not parsed.netloc and not href.startswith('#'):
                    # Preserve unresolved relative targets in their original context.
                    from urllib.parse import urljoin
                    token.attrSet('href', urljoin(row['source'], href))
    return md.renderer.render(tokens, md.options, {})

def write(path, body):
    dest = DIST / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(body, encoding='utf-8')

def main():
    catalog = json.loads((ROOT / 'catalog.json').read_text())
    published = {row['id'] for row in catalog}
    assert len(published) == len(catalog)
    assert all(re.fullmatch(r'\d+', i) for i in published)
    assert {p.stem for p in (ROOT / 'articles').glob('*.md')} == published
    for row in catalog:
        assert row['topic'] in TOPICS
        assert row['source'] == f"https://blog.csdn.net/force_eagle/article/details/{row['id']}"
        date.fromisoformat(row['date'])
    catalog.sort(key=lambda row: (row['date'], int(row['id'])), reverse=True)
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / 'ui', DIST / 'ui')
    used, cards = set(), []
    counts = Counter(row['topic'] for row in catalog)
    years = sorted({row['date'][:4] for row in catalog}, reverse=True)
    for slot, row in enumerate(catalog):
        i, title, topic, stamp, source = (esc(row[k]) for k in ['id', 'title', 'topic', 'date', 'source'])
        body = render_markdown((ROOT / 'articles' / f'{i}.md').read_text(), row, published, used)
        adjacent = []
        for offset, label in [(-1, '较新'), (1, '较早')]:
            if 0 <= slot + offset < len(catalog):
                other = catalog[slot + offset]
                adjacent.append(f'<a href="../{other["id"]}/">{label} · {esc(other["title"])}</a>')
        write(f'posts/{i}/index.html', page(f'{row["title"]} | {TITLE}', '../../', f'''
<a class="back" href="../../#archive">← 返回文章归档</a>
<article class="article"><header><p class="eyebrow">{topic} <span>·</span> <time datetime="{stamp}">{stamp}</time></p>
<h1>{title}</h1><p class="note">历史文章 · 示例和配置以原文发布时的版本为准。<br>
<a href="{source}">查看 CSDN 原文 ↗</a></p></header>
<div class="prose">{body}</div></article>
<nav class="adjacent" aria-label="相邻文章">{''.join(adjacent)}</nav>'''))
        # Search the title, topic, date and source identifier without loading article bodies.
        cards.append(f'''<li data-topic="{topic}" data-year="{stamp[:4]}" data-id="{i}">
<time datetime="{stamp}">{stamp}</time><a href="posts/{i}/">{title}</a><span>{topic}</span></li>''')
    for rel in used:
        dest = DIST / 'assets' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'assets' / rel, dest)
    topic_options = ''.join(f'<option value="{esc(t)}">{esc(t)} ({counts[t]})</option>' for t in TOPICS)
    year_options = ''.join(f'<option value="{y}">{y}</option>' for y in years)
    write('index.html', page(TITLE, './', f'''
<section class="hero">
<p class="eyebrow">FORCE_EAGLE / 技术档案</p><h1>力鹰技术笔记<span>。</span></h1>
<p>从 Linux 内核、网络协议到 DPDK 实践。<br>这里是从 CSDN 迁移的技术文章选集，保留原始日期和出处。</p>
<div class="stats"><strong>{len(catalog)}</strong> 篇文章 <b>·</b> <strong>{len(counts)}</strong> 个主题 <b>·</b> {years[-1]}—{years[0]}</div>
</section>
<section id="archive" aria-labelledby="archive-title"><h2 id="archive-title">文章归档</h2>
<form id="filters" role="search" hidden>
<label>搜索标题<input id="query" type="search" placeholder="例如：DPDK、Linux、Go"></label>
<label>主题<select id="topic"><option value="">全部主题</option>{topic_options}</select></label>
<label>年份<select id="year"><option value="">全部年份</option>{year_options}</select></label>
</form><p id="result" aria-live="polite">{len(catalog)} 篇 · 按发布时间倒序</p>
<ul class="entries">{''.join(cards)}</ul></section>''', home=True))
    write('404.html', '''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>页面未找到</title>
<body style="font:1rem/1.7 system-ui;margin:3rem auto;padding:0 1rem;max-width:40rem">
<h1>页面未找到</h1><p>请检查文章地址，或访问 <a href="https://blog.csdn.net/force_eagle">CSDN 原博客</a>。</p>
</body></html>''')
    write('.nojekyll', '')
    print(f'Built {len(catalog)} articles and {len(used)} local images into {DIST.name}/')

if __name__ == '__main__':
    main()
