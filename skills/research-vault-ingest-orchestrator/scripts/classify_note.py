"""Incrementally register one validated Analytical Note in a classified Vault."""
import argparse
from datetime import date
from pathlib import Path
import os
import re
import tempfile
import yaml

T, M, L = '研究主题索引', '研究方法索引', '文献索引'
LINK = r'\[\[(02vault/(?!_index/)[^|\]]+)\|([^\]]+)\]\]'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def section(lines, title, depth=2):
    heading = '#' * depth + ' ' + title
    require(lines.count(heading) == 1, '缺少或重复标题 ' + heading)
    start = lines.index(heading) + 1
    end = next((i for i in range(start, len(lines))
                if re.match(r'^#{1,%d} ' % depth, lines[i])), len(lines))
    return start, end


def links(lines):
    return re.findall(LINK, '\n'.join(lines))


def save(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        f.write(data)
    try:
        os.replace(f.name, path)
    finally:
        Path(f.name).unlink(missing_ok=True)


def update(root, rel, topic, methods, check=False):
    root = root.resolve()
    base = root / '02vault'
    idx = base / '_index'
    note = (root / rel).resolve()
    require(note.is_relative_to(base) and not note.is_relative_to(idx)
            and note.suffix == '.md', '精读路径错误')
    target = note.relative_to(root).with_suffix('').as_posix()
    require(not re.search(r'[|#\[\]\r\n]', target), '路径含 Wikilink 特殊字符')
    pages = [idx / (k + '.md') for k in (T, M, L)] + [root / '欢迎.md']
    require(all(p.resolve().is_relative_to(root) for p in pages), '索引越界')
    old = {p: p.read_bytes() for p in pages + [note]}

    def read(p):
        return old[p].decode('utf-8-sig').replace('\r\n', '\n')

    t, m, l, home = [read(p).split('\n') for p in pages]
    groups = [x[3:] for x in t if x.startswith('## ')]
    choices = [x[3:] for x in m if x.startswith('## ')]
    group, sub = topic.split('/')
    require(group in groups and methods and set(methods) <= set(choices), '主题或方法不在当前索引')
    methods = list(dict.fromkeys(methods))
    a, b = section(t, group)
    i, j = section(t, sub, 3)
    require(a <= i <= j <= b, '小类与方向不匹配')
    text = read(note)
    match = re.match(r'\A---\n(.*?)\n---(?:\n|$)', text, re.S)
    require(match, '缺少 YAML')
    meta = yaml.safe_load(match[1])
    key = meta.get('zotero_key')
    year = str(meta.get('year'))
    require(meta.get('type') == 'literature-note' and key and re.fullmatch(r'\d{4}', year), '缺少身份或年份')
    ft = (root / meta['fulltext_path']).resolve()
    require(ft.is_relative_to(root / '03fulltext') and ft.is_file(), '全文缺失')
    with ft.open(encoding='utf-8-sig') as stream:
        require(stream.readline().strip() == '---', '全文缺少元数据')
        header = []
        for line in stream:
            if line.strip() == '---':
                break
            header.append(line)
    require(str(yaml.safe_load(''.join(header)).get('zotero_key')) == str(key), '全文身份不符')
    for p in base.rglob('*.md'):
        if p != note and not p.is_relative_to(idx):
            head = p.read_text('utf-8-sig').partition('\n---')[0]
            if head.startswith('---\n') and str(key) in head:
                require((yaml.safe_load(head) or {}).get('zotero_key') != key, '重复主稿 ' + str(p))
    tags = meta.get('tags') or []
    require(isinstance(tags, list), 'tags 必须是列表')
    wanted = ['文献主题/' + topic] + ['研究方法/' + k for k in methods]
    present = [x for x in tags if x.startswith(('文献主题/', '研究方法/'))]
    require(set(present) <= set(wanted) and len(set(present)) == len(present), '已有分类冲突，请复核')
    missing = [x for x in wanted if x not in tags]
    if missing:
        newtags = tags + missing
        field = yaml.compose(match[1])
        nodes = [v for k, v in field.value if k.value == 'tags']
        require(len(nodes) <= 1, '重复 tags')
        if nodes:
            node = nodes[0]
            start, end = node.start_mark.index, node.end_mark.index
            raw = match[1][start:end]
            require('#' not in raw and '&' not in raw, '标签含注释或锚点，请保留后人工合并')
            entry = yaml.safe_dump(newtags, allow_unicode=True, default_flow_style=True, width=10000).strip()
            if raw.startswith('- '):
                entry = raw.rstrip('\n') + ''.join('\n' + ' ' * node.start_mark.column + '- ' + tag for tag in missing)
            elif not raw:
                entry = ' ' + entry
            head = match[1][:start] + entry + ('\n' if raw.endswith('\n') else '') + match[1][end:]
        else:
            head = match[1] + '\ntags: ' + yaml.safe_dump(newtags, allow_unicode=True, default_flow_style=True, width=10000).strip()
        require(yaml.safe_load(head) == dict(meta, tags=newtags), '标签写入异常')
        text = text[:match.start(1)] + head + text[match.end(1):]

    def found(lines, start, end):
        return [x for x in range(start, end) if '[[' + target + '|' in lines[x]]

    def ensure(lines, start, end, row):
        hits = found(lines, 0, len(lines))
        require(not hits or (len(hits) == 1 and start <= hits[0] < end), '索引位置冲突')
        if not hits:
            pos = max([x + 1 for x in range(start, end) if links([lines[x]])] or [start])
            lines.insert(pos, row)

    alias = next((v for k, v in links(t + l) if k == target), note.stem)
    link = '[[' + target + '|' + alias + ']]'
    ensure(t, i, j, '- ' + year + '　' + link)
    for method in choices:
        a, b = section(m, method)
        hits = found(m, a, b)
        prefix = '- **' + group + '**　'
        if hits:
            require(method in methods and len(hits) == 1 and m[hits[0]].startswith(prefix), '方法索引冲突')
        elif method in methods:
            rows = [x for x in range(a, b) if m[x].startswith(prefix)]
            if rows:
                m[rows[0]] += '、' + link
            else:
                m.insert(a + 1, prefix + link)
    years = [x[3:-2] for x in l if re.fullmatch(r'## \d{4} 年', x)]
    if year not in years:
        years = sorted(years + [year], reverse=True)
        pos = next(x for x, line in enumerate(l) if line == '## 专题清单与待补材料'
                   or (re.fullmatch(r'## \d{4} 年', line) and line[3:-2] < year))
        l[pos:pos] = ['## ' + year + ' 年', '', '']
        nav, = [x for x, line in enumerate(l) if re.match(r'^\[\[#\d{4} 年', line)]
        l[nav] = ' · '.join('[[#' + y + ' 年|' + y + ']]' for y in years)
    a, b = section(l, year + ' 年')
    rank = [x[4:] for x in t if x.startswith('### ')]
    if not found(l, 0, len(l)):
        pos = next((x for x in range(a, b) if links([l[x]]) and l[x].split('　· ')[-1] in rank
                    and rank.index(l[x].split('　· ')[-1]) > rank.index(sub)), b - 1)
        l.insert(pos, '- ' + link + '　· ' + sub)
    a, b = section(l, year + ' 年')
    hit, = found(l, 0, len(l))
    require(a <= hit < b and l[hit].endswith('　· ' + sub), '年份索引冲突')
    a, b = section(t, sub, 3)
    hit, = found(t, a, b)
    require(t[hit].startswith('- ' + year + '　'), '主题年份冲突')
    total = 0
    for g in groups:
        a, b = section(t, g)
        count = len(links(t[a:b]))
        total += count
        for lines in (t, home):
            x, = [x for x, line in enumerate(lines) if line.startswith('- [[02vault/_index/' + T + '#' + g + '|')]
            lines[x], n = re.subn(r'（\d+ 篇）', f'（{count} 篇）', lines[x], count=1)
            require(n, '首页计数格式异常')
    end = l.index('## 专题清单与待补材料')
    ids = [k for k, _ in links(l[:end])]
    require(len(set(ids)) == len(ids) == total and set(ids) == {k for k, _ in links(t)}
            == {k for k, _ in links(m)}, '三份索引覆盖不一致')
    x, = [x for x, line in enumerate(l) if re.match(r'^\d+ 篇精读 · ', line)]
    if not l[x].startswith(str(total) + ' 篇精读'):
        l[x] = re.sub(r'^\d+ 篇精读 · [\d-]+', f'{total} 篇精读 · {date.today()}', l[x])
    new = {}
    for p, value in zip([note] + pages, [text] + ['\n'.join(lines) for lines in (t, m, l, home)]):
        if value != read(p):
            bom = b'\xef\xbb\xbf' if old[p].startswith(b'\xef\xbb\xbf') else b''
            new[p] = bom + (value.replace('\n', '\r\n') if b'\r\n' in old[p] else value).encode()
    require(not check or not new, '尚未完成分类或索引更新')
    done = []
    try:
        for p, data in new.items():
            require(all(q.read_bytes() == (new[q] if q in done else orig) for q, orig in old.items()), '并发修改')
            save(p, data)
            done.append(p)
        require(all(p.read_bytes() == new.get(p, raw) for p, raw in old.items()), '读回不一致')
    except Exception:
        for p in reversed(done):
            if p.read_bytes() == new[p]:
                save(p, old[p])
        raise
    return len(new)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--vault', type=Path, required=True)
    parser.add_argument('--note', required=True)
    parser.add_argument('--topic', required=True)
    parser.add_argument('--method', action='append', required=True)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    print('changed:', update(args.vault, args.note, args.topic, args.method, args.check))
