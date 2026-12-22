#!/usr/bin/env python3
"""
bib2data.py — 将 user_data/bib/jinsheng.bib 增量合并到 _data/publications.json

使用方法 / Usage:
    python3 scripts/bib2data.py                  # 默认安全合并模式（保留 JSON 中已有条目与手工字段）
    python3 scripts/bib2data.py --dry-run        # 仅预览变更，不写入文件
    python3 scripts/bib2data.py --force-overwrite  # 强制以 bib 完全覆盖（会丢失 JSON 中手工维护的 summary / news_items 等字段）

说明：
- _data/publications.json 为当前主数据源，包含手工维护的 summary、news_items、
  featured_in_physics 等扩展字段。
- 默认模式下，脚本仅将 jinsheng.bib 中新增的 key 合并写入 publications.json，
  不会覆盖已有条目，并自动重算编号与总数。
- 幻灯片配置请直接编辑 _data/slides.yml。
"""
import argparse
import json
import os
import re
import sys

# ── 路径配置 ─────────────────────────────────────────────────────
REPO      = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIB_PATH  = os.path.join(REPO, 'user_data', 'bib', 'jinsheng.bib')
DATA_DIR  = os.path.join(REPO, '_data')
PUB_OUT   = os.path.join(DATA_DIR, 'publications.json')
PDF_URL   = '/user_data/pdf'   # web path for PDF links


# ── bib 解析器 ────────────────────────────────────────────────────
def parse_bib(filepath):
    with open(filepath, encoding='utf-8') as f:
        text = f.read()
    entries = []
    i = 0
    while i < len(text):
        at = text.find('@', i)
        if at == -1:
            break
        m = re.match(r'@(\w+)\s*\{', text[at:], re.IGNORECASE)
        if not m:
            i = at + 1
            continue
        etype = m.group(1).lower()
        if etype == 'comment':
            i = at + m.end()
            continue
        start = at + m.end()
        depth, j = 1, start
        while j < len(text) and depth:
            if text[j] == '{':
                depth += 1
            elif text[j] == '}':
                depth -= 1
            j += 1
        body = text[start:j - 1]
        km = re.match(r'\s*([^\s,]+)\s*,', body)
        if km:
            key = km.group(1)
            fields = parse_fields(body[km.end():])
            fields['_key'] = key
            fields['_type'] = etype
            entries.append(fields)
        i = j
    return entries


def parse_fields(text):
    fields = {}
    i = 0
    while i < len(text):
        fm = re.match(r'\s*(\w+)\s*=\s*', text[i:])
        if not fm:
            i += 1
            continue
        name = fm.group(1).lower()
        i += fm.end()
        if i >= len(text):
            break
        c = text[i]
        if c == '{':
            depth, j = 1, i + 1
            while j < len(text) and depth:
                if text[j] == '{':
                    depth += 1
                elif text[j] == '}':
                    depth -= 1
                j += 1
            value = text[i + 1:j - 1]
        elif c == '"':
            j = i + 1
            while j < len(text) and text[j] != '"':
                j += 1
            value = text[i + 1:j]
            j += 1
        else:
            vm = re.match(r'[\w\d]+', text[i:])
            if vm:
                value = vm.group(0)
                j = i + vm.end()
            else:
                i += 1
                continue
        value = re.sub(r'\{([^{}]*)\}', r'\1', value)
        value = re.sub(r'\s+', ' ', value).strip()
        fields[name] = value
        i = j
        while i < len(text) and text[i] in ' \t\n\r,':
            i += 1
    return fields


def format_authors(raw):
    """Convert BibTeX 'Last*, First and ...' into 'First Last*, ...'."""
    cleaned = re.sub(r'\s+', ' ', raw or '').strip()
    if not cleaned:
        return ''
    parts = re.split(r'\s+and\s+', cleaned)
    formatted = []
    for part in parts:
        part = part.strip()
        if not part:
            continue
        if ',' in part:
            last, first = [p.strip() for p in part.split(',', 1)]
            formatted.append(f'{first} {last}'.strip())
        else:
            formatted.append(part)
    return ', '.join(formatted)


def bib_entry_to_obj(e):
    t = e.get('_type', '')
    file_val = e.get('file', '')
    obj = {
        'key':    e.get('_key', ''),
        'year':   int(e.get('year', 0) or 0),
        'title':  e.get('title', ''),
        'author': format_authors(e.get('author', '')),
        'doi':    e.get('doi', ''),
        'url':    e.get('url', ''),
        'file':   f'{PDF_URL}/{file_val}' if file_val else '',
        'news':   e.get('news', ''),
        'editors_suggestion': 'editorsuggestion' in e,
        'featured_in_physics': 'featuredinphysics' in e,
        'cover':  e.get('cover', ''),
    }
    if e.get('summary'):
        obj['summary'] = e['summary']
    if t == 'article':
        obj.update({
            'journal': e.get('journal', ''),
            'volume':  e.get('volume', ''),
            'number':  e.get('number', ''),
            'pages':   e.get('pages', '').replace('--', '–'),
        })
        return 'article', obj
    if t == 'inproceedings':
        obj.update({
            'booktitle': e.get('booktitle', ''),
            'pages':     e.get('pages', '').replace('--', '–'),
            'publisher': e.get('publisher', ''),
        })
        return 'conference', obj
    return None, None


def finalize_lists(articles, confs):
    # Python sort is stable, so existing in-year ordering is preserved.
    articles.sort(key=lambda x: x.get('year', 0), reverse=True)
    confs.sort(key=lambda x: x.get('year', 0), reverse=True)

    total = len(articles)
    for i, a in enumerate(articles):
        a['num'] = total - i

    ctotal = len(confs)
    for i, c in enumerate(confs):
        c['num'] = ctotal - i

    return {
        'articles': articles,
        'conferences': confs,
        'total_articles': total,
        'total_conferences': ctotal,
    }


def build_output(entries, existing=None, force_overwrite=False):
    if existing and not force_overwrite:
        articles = list(existing.get('articles', []))
        confs = list(existing.get('conferences', []))
        existing_art_keys = {a.get('key') for a in articles}
        existing_conf_keys = {c.get('key') for c in confs}
        added_articles, added_confs = [], []

        for e in entries:
            kind, obj = bib_entry_to_obj(e)
            if kind == 'article' and obj['key'] not in existing_art_keys:
                articles.insert(0, obj)
                existing_art_keys.add(obj['key'])
                added_articles.append(obj['key'])
            elif kind == 'conference' and obj['key'] not in existing_conf_keys:
                confs.insert(0, obj)
                existing_conf_keys.add(obj['key'])
                added_confs.append(obj['key'])

        return finalize_lists(articles, confs), added_articles, added_confs

    articles, confs = [], []
    for e in entries:
        kind, obj = bib_entry_to_obj(e)
        if kind == 'article':
            articles.append(obj)
        elif kind == 'conference':
            confs.append(obj)
    return finalize_lists(articles, confs), [a['key'] for a in articles], [c['key'] for c in confs]


# ── 主程序 ────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description='将 user_data/bib/jinsheng.bib 安全合并到 _data/publications.json'
    )
    parser.add_argument(
        '--dry-run', action='store_true',
        help='仅检查差异，不写入 _data/publications.json'
    )
    parser.add_argument(
        '--force-overwrite', action='store_true',
        help='忽略现有 publications.json，完全用 bib 重建（会丢失手工维护字段）'
    )
    args = parser.parse_args()

    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(BIB_PATH):
        print(f'⚠ 未找到 bib 文件：{BIB_PATH}', file=sys.stderr)
        sys.exit(1)

    existing = None
    if os.path.exists(PUB_OUT):
        with open(PUB_OUT, encoding='utf-8') as f:
            existing = json.load(f)

    entries = parse_bib(BIB_PATH)
    output, added_art, added_conf = build_output(
        entries, existing=existing, force_overwrite=args.force_overwrite
    )

    mode = '强制覆盖' if args.force_overwrite else '安全合并'
    print(f'模式：{mode}')
    print(f'期刊论文 {output["total_articles"]} 篇 | 会议论文 {output["total_conferences"]} 篇')
    if not args.force_overwrite:
        print(f'新增期刊：{added_art if added_art else "无"}')
        print(f'新增会议：{added_conf if added_conf else "无"}')

    if args.dry_run:
        print('（--dry-run 模式，未写入文件）')
        return

    with open(PUB_OUT, 'w', encoding='utf-8') as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('✓ 论文数据已更新：_data/publications.json')


if __name__ == '__main__':
    main()
