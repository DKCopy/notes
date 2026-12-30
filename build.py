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
TITLE = 'DKCopy 技术笔记'
TOPIC_INFO = [('01', 'DPDK、VPP 与数据面'), ('02', '协议、DNS 与运维'), ('03', 'Linux 内核、性能与硬件'), ('04', '语言、编译与工具链'), ('05', '媒体处理与 SIP')]
TOPICS = ['高性能网络', '网络协议与运维', '系统与硬件', '语言与构建', '多媒体与通信']
esc = html.escape

def page(title, prefix, content, *, home=False, description='关于 Linux、网络与软件工程的实践笔记。'):
    css = prefix + 'ui/style.css'
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{esc(description)}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(description)}">
<title>{esc(title)}</title><link rel="icon" type="image/svg+xml" href="{prefix}ui/favicon.svg">
<script src="{prefix}ui/theme.js"></script><link rel="stylesheet" href="{css}">
{f'<script src="{prefix}ui/search.js" defer></script>' if home else ''}
</head><body>
<a class="skip" href="#main">跳到正文</a>
<header class="bar"><div class="wrap"><a class="brand" href="{prefix}"><span>DK</span> DKCopy <small> / Notes</small></a>
<nav aria-label="站点导航"><a href="{prefix}#topics">主题</a><a href="{prefix}#archive">归档</a><a href="https://github.com/DKCopy/notes">GitHub ↗</a><button type="button" data-theme-switch hidden aria-label="切换深色模式" aria-pressed="false">◐</button></nav></div></header>
<main id="main" class="wrap">{content}</main>
<footer class="wrap footer"><span>DKCopy / Technical Notes</span><nav aria-label="页脚"><a href="https://blog.csdn.net/force_eagle">CSDN 原博客 ↗</a><a href="#main">回到顶部 ↑</a></nav></footer>
</body></html>'''

def render_markdown(body, row, published, used):
    md = MarkdownIt('commonmark', {'html': False}).enable(['table', 'strikethrough'])
    tokens = md.parse(body)
    headings = []
    for index, block in enumerate(tokens):
        if block.type == 'heading_open':
            level = min(int(block.tag[1]) + 1, 6)
            block.tag = f'h{level}'
            if level <= 4 and tokens[index + 1].type == 'inline':
                section = f'section-{len(headings) + 1}'
                block.attrSet('id', section)
                headings.append((level, section, tokens[index + 1].content))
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
                elif row.get('source') and href and not parsed.scheme and not parsed.netloc and not href.startswith('#'):
                    # Preserve unresolved relative targets in their original context.
                    from urllib.parse import urljoin
                    token.attrSet('href', urljoin(row['source'], href))
    return md.renderer.render(tokens, md.options, {}), headings

def write(path, body):
    dest = DIST / path
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(body, encoding='utf-8')

def main():
    catalog = json.loads((ROOT / 'catalog.json').read_text())
    published = {row['id'] for row in catalog}
    assert len(published) == len(catalog)
    assert all(re.fullmatch(r'(?:[0-9]+|note-[a-z0-9]+(?:-[a-z0-9]+)*)', i) for i in published)
    assert {p.stem for p in (ROOT / 'articles').glob('*.md')} == published
    for row in catalog:
        assert row['topic'] in TOPICS
        if row['id'].startswith('note-'):
            assert row.get('source') is None
        else:
            assert row['source'] == f"https://blog.csdn.net/force_eagle/article/details/{row['id']}"
        date.fromisoformat(row['date'])
    catalog.sort(key=lambda row: (row['date'], int(row['id']) if row['id'].isdigit() else 0, row['id']), reverse=True)
    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(ROOT / 'ui', DIST / 'ui')
    used, cards = set(), []
    counts = Counter(row['topic'] for row in catalog)
    years = sorted({row['date'][:4] for row in catalog}, reverse=True)
    for slot, row in enumerate(catalog):
        i, title, topic, stamp = (esc(row[k]) for k in ['id', 'title', 'topic', 'date'])
        origin = (f'<a href="{esc(row["source"])}">CSDN 原文 ↗</a><span>示例与配置以发布时的版本为准。</span>'
                  if row.get('source') else '<span>个人笔记整理稿 · 日期为本站整理发布日</span>')
        if row.get('revision'):
            origin = f'<a href="{esc(row["source"])}">CSDN 原文 ↗</a><span>原文日期见上 · 本站修订于 {date.fromisoformat(row["revision"])}</span>'
        body, headings = render_markdown((ROOT / 'articles' / f'{i}.md').read_text(), row, published, used)
        toc_items = ''.join(f'<li class="depth-{level}"><a href="#{section}">{esc(label)}</a></li>'
                            for level, section, label in headings)
        toc = (f'<aside class="toc"><nav aria-label="本文目录"><h2>本文目录</h2><ul>{toc_items}</ul></nav></aside>'
               if headings else '')
        adjacent = []
        for offset, label in [(-1, '较新'), (1, '较早')]:
            if 0 <= slot + offset < len(catalog):
                other = catalog[slot + offset]
                adjacent.append(f'<a href="../{other["id"]}/"><small>{label}文章</small>{esc(other["title"])}</a>')
        write(f'posts/{i}/index.html', page(f'{row["title"]} | {TITLE}', '../../', f'''
<a class="back" href="../../#archive">← 文章归档</a>
<div class="reader">
<article class="article"><header><p class="eyebrow">{topic} <span> / </span> <time datetime="{stamp}">{stamp}</time></p>
<h1>{title}</h1><p class="note">{origin}</p></header>
<div class="prose">{body}</div>
<nav class="adjacent" aria-label="相邻文章">{''.join(adjacent)}</nav></article>
{toc}</div>''', description=f'{row["topic"]} · {row["title"]}'))
        # Search the title, topic, date and source identifier without loading article bodies.
        cards.append(f'''<li data-topic="{topic}" data-year="{stamp[:4]}" data-id="{i}">
<time datetime="{stamp}">{stamp}</time><a href="posts/{i}/">{title}</a><span>{topic}</span><i aria-hidden="true">↗</i></li>''')
    for rel in used:
        dest = DIST / 'assets' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / 'assets' / rel, dest)
    archive = json.loads((ROOT / 'csdn-index.json').read_text())
    indexed = {r['id'] for r in archive}
    assert len(indexed) == len(archive) and all(i.isdigit() for i in indexed)
    local = {r['id']:r['title'] for r in catalog if r.get('source')}
    links = []
    for item in sorted(archive, key=lambda x:x['date'], reverse=True):
        key = item['id']
        label = '本站正文' if key in local else 'CSDN 原文 ↗'
        url = f'../posts/{key}/' if key in local else f'https://blog.csdn.net/force_eagle/article/details/{key}'
        title = esc(local.get(key, item['title']))
        links.append(f'<li><time>{date.fromisoformat(item["date"])}</time><a href="{url}">{title}</a><span>{label}</span></li>')
    count = len(indexed.intersection(local))
    write('csdn/index.html', page('历年博客索引 | ' + TITLE, '../',
        f'<section class="section"><h1>历年博客索引</h1><p>共 {len(links)} 篇 · 本站正文 {count} 篇 · 仅原文链接 {len(links)-count} 篇</p>'
        f'<ul class="entries">{"".join(links)}</ul></section>'))
    topic_options = ''.join(f'<option value="{esc(t)}">{esc(t)} ({counts[t]})</option>' for t in TOPICS)
    year_options = ''.join(f'<option value="{y}">{y}</option>' for y in years)
    tiles = ''.join(
        f'<a class="topic-card" data-filter-topic="{esc(t)}" href="?topic={quote(t)}#archive">'
        f'<span class="topic-number">{num} / {counts[t]} 篇</span><strong>{esc(t)}</strong>'
        f'<span>{esc(desc)}</span><i aria-hidden="true">↗</i></a>'
        for t, (num, desc) in zip(TOPICS, TOPIC_INFO)
    )
    write('index.html', page(TITLE, './', f'''
<section class="hero" aria-labelledby="site-title">
<div class="hero-copy"><p class="eyebrow"><i></i> DKCopy / Technical Notes</p><h1 id="site-title">技术笔记<span>.</span></h1>
<p class="intro">记录 Linux、网络与软件工程中的问题、实验和解法。</p>
<a class="primary" href="#archive">浏览文章 <span aria-hidden="true">↓</span></a></div>
<svg class="hero-art" viewBox="0 0 380 280" aria-hidden="true">
<defs><pattern id="grid" width="24" height="24" patternUnits="userSpaceOnUse"><path d="M24 0H0V24" fill="none" stroke="currentColor" opacity=".2"/></pattern></defs>
<rect x="1" y="1" width="378" height="278" rx="14" fill="url(#grid)"/>
<path d="M30 208H90L144 153H213L260 104H349M90 208V245H208L242 210H349M144 153V75H220L253 41H349M260 104H291L320 131H349" class="trace"/>
<path d="M30 165H69L107 127V40H170M213 153V182H292L320 157H349" class="trace faint"/>
<g class="nodes"><circle cx="90" cy="208" r="5"/><circle cx="144" cy="153" r="5"/><circle cx="213" cy="153" r="8"/><circle cx="260" cy="104" r="5"/><circle cx="349" cy="41" r="4"/><circle cx="349" cy="210" r="4"/><circle cx="349" cy="104" r="4"/></g>
<text x="28" y="33">FIG 01 / SIGNAL PATH</text><text x="265" y="260">SYSTEMS · NET</text></svg>
<div class="stats"><span><strong>{len(catalog)}</strong> 篇文章</span><span><strong>{len(counts)}</strong> 个主题</span><span><strong>{years[-1]}–{years[0]}</strong> 收录年份</span></div>
</section>
<section id="topics" class="section" aria-labelledby="topics-title"><p class="eyebrow">01 / TOPICS</p>
<h2 id="topics-title">按主题浏览</h2><div class="topics">{tiles}</div></section>
<section id="archive" class="section" aria-labelledby="archive-title"><p class="eyebrow">02 / ARCHIVE</p><h2 id="archive-title">文章归档</h2><p><a href="csdn/">历年博客索引（含未迁移的 CSDN 原文链接）→</a></p>
<form id="filters" role="search" hidden>
<label>搜索标题<input id="query" type="search" placeholder="例如：DPDK、Linux、Go"></label>
<label>主题<select id="topic"><option value="">全部主题</option>{topic_options}</select></label>
<label>年份<select id="year"><option value="">全部年份</option>{year_options}</select></label>
<button type="reset">清除筛选</button>
</form><p id="result" aria-live="polite">{len(catalog)} 篇 · 按发布时间倒序</p>
<ul class="entries">{''.join(cards)}</ul></section>''', home=True))
    write('404.html', '''<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>页面未找到 | DKCopy 技术笔记</title>
<style>:root{color-scheme:light dark;font:1rem/1.7 system-ui}body{margin:4rem auto;padding:0 1.2rem;max-width:40rem}small{font-family:monospace;letter-spacing:.08em}</style>
<body><small>DKCopy / NOTES · 404</small>
<h1>页面未找到</h1><p><a href="https://dkcopy.github.io/notes/">返回技术笔记首页</a></p>
</body></html>''')
    write('.nojekyll', '')
    print(f'Built {len(catalog)} articles and {len(used)} local images into {DIST.name}/')

if __name__ == '__main__':
    main()
