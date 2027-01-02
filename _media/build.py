#!/usr/bin/env python3
"""記事メディアの生成。fortune / taishokudaiko / pharma / fudosan / aga で同じファイルを使う（直すときは5つとも同じ内容にする）。

  python3 _media/build.py        記事、記事一覧、トップの新着、sitemap.xml、robots.txt、llms.txt を作り直す

_media/site*.json          サイトの設定（名前、計測タグ、申込リンク、分類）
_media/articles*/<slug>.src 記事の原稿。先頭にJSON、<!--body--> のあとに本文
"""
import json, re, html, pathlib, sys
M = pathlib.Path(__file__).resolve().parent
R = M.parent
T = {
 'ja': dict(pr='広告｜本ページはアフィリエイト広告（PR）を含みます', ans='先に答え', faq='よくある質問', rel='次に読む記事', src='出典', upd='{y}年{m}月{d}日更新', chk='{y}年{m}月{d}日に確認', toc='この記事の目次（{n}項目）', all='記事をぜんぶ見る', new='新しい記事', lst='記事一覧', pr_s='（PR）'),
 'en': dict(pr='Advertising: this page contains affiliate links.', ans='Short answer', faq='Quick answers', rel='Read next', src='Sources', upd='Updated {y}-{m:02d}-{d:02d}', chk='checked {y}-{m:02d}-{d:02d}', toc='On this page ({n})', all='All guides', new='New guides', lst='All guides', pr_s=''),
}
e = html.escape


def day(s, f):
    y, m, d = map(int, s.split('-'))
    return f.format(y=y, m=m, d=d)


def button(S, k, label, small='', cls='btn', pos=''):
    o = S['offers'][k]
    a = f' class="{cls}"' if cls else ''
    sm = f'<small>{small}</small>' if small else ''
    pr = T[S['lang']]['pr_s'] if o.get('ad') else ''
    return f'<a{a} href="{o["url"]}" {o["attr"]} data-cta="{pos}">{label}{pr}{sm}</a>'


def head(S, title, desc, url, ld=None, home=False):
    meta = S['head'].replace('__PT__', 'list' if home else 'article')  # GA4の「ページの種類」
    css = ''.join(f'<link rel="stylesheet" href="{c}">' for c in S['css'])
    j = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ''
    og = f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:type" content="{"website" if home else "article"}"><meta property="og:url" content="{url}">'
    return (f'<!DOCTYPE html>\n<html lang="{S["lang"]}"{S.get("html_attr", "")}><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{e(title)}</title><meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}">{og}{css}{meta}{j}</head>')


def topbar(S):
    nav = ''.join(f'<a href="/{S["dir"]}/#{c["id"]}">{c["nav"]}</a>' for c in S['cats'] if c['id'] in S['shown'])
    return (f'<p class="pr">{T[S["lang"]]["pr"]}</p>\n<div class="top"><div class="w"><b><a href="{S["home"]}" style="color:inherit;text-decoration:none">{S["name"]}</a></b>{S["tag"]}</div></div>'
            f'<nav class="gn" aria-label="{T[S["lang"]]["lst"]}"><div>{nav}</div></nav>')


def foot(S, extra=''):
    nav = ''.join(f'<a href="{h}">{t}</a>' for h, t in S['footer_nav'])
    return f'<footer><div class="w"><nav>{nav}</nav><div class="n">{extra}<p>{S["writer"]}</p><p>{S["ad_note"]}</p><p>{S["credit"]}</p></div></div></footer>'


def toc(S, body):
    """本文の h2 に id を振り、5項目以上なら目次を返す"""
    items, n = [], 0

    def sub(x):
        nonlocal n
        tag, rest = x[1], x[2]
        h = re.search(r'<h2[^>]*>(.*?)</h2>', rest, re.S)
        if not h:
            return x[0]
        i = re.search(r' id="([^"]+)"', tag)
        if not i:
            n += 1
            tag = tag[:-1] + f' id="s{n}">'
            i = re.search(r' id="([^"]+)"', tag)
        items.append((i[1], re.sub(r'<[^>]+>', '', h[1])))
        return tag + rest
    body = re.sub(r'(<section[^>]*>)(.*?</section>)', sub, body, flags=re.S)
    if len(items) < 5:
        return body, ''
    li = ''.join(f'<li><a href="#{a}">{b}</a></li>' for a, b in items)
    return body, f'<details class="toc"><summary>{T[S["lang"]]["toc"].format(n=len(items))}</summary><ol>{li}</ol></details>\n'


def page(S, m, body):
    t = T[S['lang']]
    url = f'{S["base"]}/{S["dir"]}/{m["slug"]}/'
    cat = next(c for c in S['cats'] if c['id'] == m['cat'])
    k = m['offer']
    used = [k] + [x for x in S['offers'] if x != k and '{{' + x + ':' in body]
    body = re.sub(r'\{\{(\w+):(.*?)\}\}', lambda x: button(S, x[1], x[2], cls='', pos=f'{m["slug"]}_text'), body)
    body, tc = toc(S, body.strip())
    facts = ''.join(f'<div><dt>{a}</dt><dd>{b}</dd></div>' for a, b in m['facts'])
    faq = ''.join(f'<details><summary>{q}</summary><p>{a}</p></details>' for q, a in m['faq'])
    rel = ''.join(f'<li><a href="{h}"><b>{b}</b>{s}</a></li>' for h, b, s in m['related'])
    src = ''.join(f'<li><a href="{u}" target="_blank" rel="noopener">{b}</a></li>' for b, u in m['sources'])
    org = {'@type': 'Organization', 'name': S['name'], 'url': S['base'] + S['home']}
    ld = [{'@context': 'https://schema.org', '@type': 'Article', 'headline': m['h1'], 'description': m['desc'], 'inLanguage': S['lang'],
           'datePublished': m['published'], 'dateModified': m['updated'], 'mainEntityOfPage': url, 'author': org, 'publisher': org,
           'citation': [u for _, u in m['sources']]},
          {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
              {'@type': 'ListItem', 'position': 1, 'name': S['name'], 'item': S['base'] + S['home']},
              {'@type': 'ListItem', 'position': 2, 'name': cat['title'], 'item': f'{S["base"]}/{S["dir"]}/#{cat["id"]}'},
              {'@type': 'ListItem', 'position': 3, 'name': m['short'], 'item': url}]}]
    i = m['img']
    tall = ' class="t"' if i[2] > i[1] * 1.3 else ''
    px = ''.join(S['offers'][x].get('pixel', '') for x in used)
    return f'''{head(S, m['title'] + S['sep'] + S['name'], m['desc'], url, ld)}<body class="ar">
{topbar(S)}<main>
<section class="fv"><div class="w hero"><div><p class="upd"><a href="/{S['dir']}/#{cat['id']}">{cat['title']}</a>　<time datetime="{m['updated']}">{day(m['updated'], t['upd'])}</time></p><h1>{m['h1']}</h1><p>{m['lead']}</p></div><img src="{i[0]}" alt="" width="{i[1]}" height="{i[2]}"{tall}></div><div class="w"><div class="ans"><h2>{t['ans']}</h2><p>{m['answer']}</p><dl>{facts}</dl></div></div></section>
{tc}{body}
<section class="pale" id="faq"><div class="w"><h2>{t['faq']}</h2>{faq}</div></section>
<section id="next"><div class="w"><h2>{t['rel']}</h2><ul class="al">{rel}</ul><p style="margin:0"><a href="/{S['dir']}/">{t['all']}</a></p></div></section>
<section class="end"><div class="w"><h2>{m['end_h2']}</h2><p>{m['end_p']}</p>{button(S, k, m['cta'], m.get('cta_small', ''), pos=m['slug'] + '_final')}</div></section></main>
{foot(S, f'<p><b>{t["src"]}</b>（{day(m["updated"], t["chk"])}）</p><ul class="src">{src}</ul>' if S['lang'] == 'ja' else f'<p><b>{t["src"]}</b> ({day(m["updated"], t["chk"])})</p><ul class="src">{src}</ul>')}{px}</body></html>'''


def listing(S, arts):
    """記事一覧。S['list_page'] があるサイトは、そのページの目印の間だけを書き換える"""
    sec = ''
    shown = [c for c in S['cats'] if any(a['cat'] == c['id'] for a in arts)]
    for n, c in enumerate(shown):
        li = ''.join(f'<li><a href="/{S["dir"]}/{a["slug"]}/"><b>{a["short"]}</b>{a["sub"]}</a></li>' for a in arts if a['cat'] == c['id'])
        sec += f'<section{" class=" + chr(34) + "pale" + chr(34) if n % 2 else ""} id="{c["id"]}"><div class="w"><h2>{c["title"]}</h2><p>{c["lead"]}</p><ul class="al">{li}</ul></div></section>\n'
    if S.get('list_page'):
        p = R / S['list_page']
        s = p.read_text(encoding='utf-8')
        assert '<!--media-->' in s, f'{p}: 目印がない'
        p.write_text(re.sub(r'<!--media-->.*?<!--/media-->', lambda _: '<!--media-->\n' + sec + '<!--/media-->', s, flags=re.S), encoding='utf-8')
        return
    url = f'{S["base"]}/{S["dir"]}/'
    p = R / S['dir'] / 'index.html'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f'''{head(S, S['list_title'] + S['sep'] + S['name'], S['list_desc'], url, home=True)}<body class="ar">
{topbar(S)}<main>
<section class="fv"><div class="w"><h1>{S['list_title']}</h1><p style="margin:0">{S['list_lead']}</p></div></section>
{sec}</main>
{foot(S)}</body></html>''', encoding='utf-8')


def home(S, arts):
    """トップページの目印の間に、新しい記事を4本まで出す"""
    p = R / S['home_page']
    s = p.read_text(encoding='utf-8')
    if '<!--new-->' not in s:
        return
    li = ''.join(f'<li><a href="/{S["dir"]}/{a["slug"]}/"><b>{a["short"]}</b>{a["sub"]}</a></li>' for a in arts[:4])
    t = T[S['lang']]
    x = f'<section id="articles"><div class="w"><h2>{t["new"]}</h2><ul class="al">{li}</ul><p style="margin:0"><a href="/{S["dir"]}/">{t["all"]}</a></p></div></section>'
    p.write_text(re.sub(r'<!--new-->.*?<!--/new-->', lambda _: '<!--new-->' + x + '<!--/new-->', s, flags=re.S), encoding='utf-8')


def check(S, m, out):
    """公開前の機械チェック。問題があれば文で返す"""
    ng = []
    s = out.read_text(encoding='utf-8')
    for h in re.findall(r'(?:href|src)="(/[^"#?]*)', s):
        q = R / h.lstrip('/')
        if not (q.is_file() or (q / 'index.html').is_file()):
            ng.append(f'リンク切れ {h}')
    if '{{' in s:
        ng.append('置きかえ前の {{ }} が残っている')
    if not m['sources']:
        ng.append('出典がない')
    for a in re.findall(r'href="(https://(?:px\.a8\.net|h\.accesstrade\.net)[^"]+)"', s):
        if a not in [o['url'] for o in S['offers'].values()]:
            ng.append(f'設定にない広告リンク {a}')
    if len(m['title']) > (70 if S['lang'] == 'en' else 45):
        ng.append(f'題名が長い（{len(m["title"])}字）')
    for w in S.get('ng_words', []):
        if w in re.sub(r'<[^>]+>', '', s):
            ng.append(f'使わない言葉「{w}」')
    return [f'{m["slug"]}: {x}' for x in ng]


def main():
    ng, urls, llms = [], {}, []
    for f in sorted(M.glob('site*.json')):
        S = json.loads(f.read_text(encoding='utf-8'))
        arts = []
        for a in sorted((M / S['src']).glob('*.src')):
            j, b = a.read_text(encoding='utf-8').split('<!--body-->', 1)
            m = json.loads(j)
            m['slug'] = a.stem
            arts.append((m, b))
        S['shown'] = {m['cat'] for m, _ in arts}
        for m, b in arts:
            o = R / S['dir'] / m['slug'] / 'index.html'
            o.parent.mkdir(parents=True, exist_ok=True)
            o.write_text(page(S, m, b), encoding='utf-8')
        ms = sorted((m for m, _ in arts), key=lambda m: (m['published'], m['slug']), reverse=True)
        listing(S, ms)
        home(S, ms)
        for m in ms:
            ng += check(S, m, R / S['dir'] / m['slug'] / 'index.html')
            urls[f'{S["base"]}/{S["dir"]}/{m["slug"]}/'] = m['updated']
        if ms:
            urls[f'{S["base"]}/{S["dir"]}/'] = max(m['updated'] for m in ms)
        for u in S.get('pages', []):
            urls.setdefault(S['base'] + u, '')
        base = S['base']
        llms.append(f'# {S["name"]}\n\n> {S["about"]}\n\n' + ''.join(f'- [{m["short"]}]({S["base"]}/{S["dir"]}/{m["slug"]}/): {m["desc"]}\n' for m in ms))
        print(S['name'], len(ms), '本')
    sm = R / 'sitemap.xml'
    old = dict(re.findall(r'<loc>([^<]+)</loc>\s*(?:<lastmod>([\d-]+)</lastmod>)?', sm.read_text(encoding='utf-8'))) if sm.exists() else {}
    old.update({u: d or old.get(u, '') for u, d in urls.items()})
    sm.write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(
        f'<url><loc>{u}</loc>{f"<lastmod>{d}</lastmod>" if d else ""}</url>\n' for u, d in old.items()) + '</urlset>\n', encoding='utf-8')
    (R / 'robots.txt').write_text(f'User-agent: *\nDisallow: /_media/\nAllow: /\n\nSitemap: {base}/sitemap.xml\n', encoding='utf-8')
    (R / 'llms.txt').write_text('\n'.join(llms), encoding='utf-8')
    print('確認', ng or 'OK')
    sys.exit(1 if ng else 0)


if __name__ == '__main__':
    main()
