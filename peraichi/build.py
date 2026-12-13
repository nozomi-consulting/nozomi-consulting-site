import re, tinycss2, sys
SHA = sys.argv[1]
CDN = f"https://cdn.jsdelivr.net/gh/nozomi-consulting/nozomi-consulting-site@{SHA}/"
src = open('/home/claude/nozomi-consulting-site/index.html', encoding='utf-8').read()

head = src[src.index('<head>'):src.index('</head>')]
body = src[src.index('<body>') + 6:src.index('</body>')]

# collect all <style> blocks (head + inline in body)
styles = re.findall(r'<style>(.*?)</style>', head + body, flags=re.S)
body = re.sub(r'<style>.*?</style>', '', body, flags=re.S)

P = '#nzc'
def scope_sel(sel):
    out = []
    for s in sel.split(','):
        s = s.strip()
        if not s:
            continue
        s2 = re.sub(r'^(html|body|:root)\b', P, s)
        if s2.startswith(P):
            out.append(s2)
        elif s.startswith('*'):
            out.append(f'{P} {s}, {P}')
        else:
            out.append(f'{P} {s}')
    return ', '.join(out)

def imp(content):
    decls = tinycss2.parse_declaration_list(content, skip_comments=True, skip_whitespace=True)
    out = []
    for d in decls:
        if d.type != 'declaration':
            continue
        out.append(f"{d.name}:{tinycss2.serialize(d.value).strip()}!important")
    return ';'.join(out)

def scope_rules(rules):
    res = []
    for r in rules:
        if r.type == 'qualified-rule':
            sel = tinycss2.serialize(r.prelude)
            res.append(scope_sel(sel) + '{' + imp(r.content) + '}')
        elif r.type == 'at-rule':
            kw = r.lower_at_keyword
            pre = tinycss2.serialize(r.prelude)
            if kw in ('media', 'supports'):
                inner = tinycss2.parse_rule_list(r.content, skip_comments=True, skip_whitespace=True)
                res.append(f'@{kw}{pre}{{' + ''.join(scope_rules(inner)) + '}')
            else:
                res.append(tinycss2.serialize([r]))
    return res

css = f'{P} .btn{{background:transparent!important;border-radius:0!important;box-shadow:none!important;text-shadow:none!important;line-height:1.5!important;height:auto!important;min-width:0!important}}{P} a:hover,{P} a:focus{{text-decoration:none!important}}{P} small{{display:inline!important}}\n'
for st in styles:
    rules = tinycss2.parse_stylesheet(st, skip_comments=True, skip_whitespace=True)
    css += ''.join(scope_rules(rules)) + '\n'

# peraichi-specific tweaks
tw = f'''
{P}{{font-family:"Noto Sans JP",sans-serif;color:#222832;line-height:1.85;font-size:15.5px;letter-spacing:.03em;text-align:left}}
{P} header{{position:relative}}
{P} img{{height:auto}}
{P} a{{text-decoration:none}}
{P} .mtoggle-cb{{display:none}}
@media(max-width:900px){{{P} .mtoggle-cb:checked ~ nav{{display:flex;position:absolute;top:60px;left:0;right:0;background:#fff;flex-direction:column;align-items:stretch;gap:0;border-bottom:1px solid #e1e6ee;z-index:60}}{P} .mtoggle-cb:checked ~ nav a{{padding:14px 20px;border-top:1px solid #e1e6ee}}}}
{P} .pdfband{{background:#13284a;color:#fff;padding:56px 0}}
{P} .pdfband .in{{display:flex;align-items:center;justify-content:space-between;gap:24px;flex-wrap:wrap}}
{P} .pdfband p{{margin:0;color:rgba(255,255,255,.88)}}
{P} .pdfband .btn{{border:2px solid #fff;color:#fff}}
'''
css += ''.join(scope_rules(tinycss2.parse_stylesheet(tw.replace(P+' ',''), skip_comments=True, skip_whitespace=True)))

# remove footer & our contact section, replace with pdf band
body = re.sub(r'<footer>.*?</footer>', '', body, flags=re.S)
i = body.index('<section class="contact" id="contact">'); j = body.index('</section>', i) + len('</section>')
pdf_href = CDN + 'docs/nozomi-consulting-profile.pdf'
band = f'''<section class="pdfband" id="contact"><div class="wrap in"><p>セミナー・研修のご検討や社内でのご共有に、会社案内と講師プロフィールの資料をご用意しています。<br>ご相談・ご依頼は、下記のお問い合わせフォームからお送りください。</p><a class="btn" href="{pdf_href}" target="_blank" rel="noopener">会社案内・講師プロフィール（PDF）</a></div></section>'''
body = body[:i] + band + body[j:]

# menu toggle without JS
body = body.replace('''<button class="mtoggle" aria-label="メニュー" onclick="document.getElementById('gnav').classList.toggle('open')"><span></span></button>''',
                    '''<input type="checkbox" id="nz-mt" class="mtoggle-cb"><label class="mtoggle" for="nz-mt" aria-label="メニュー"><span></span></label>''')
# move toggle before nav so ~ works
m = re.search(r'(<nav id="gnav">.*?</nav>)\s*(<input type="checkbox" id="nz-mt" class="mtoggle-cb"><label class="mtoggle" for="nz-mt" aria-label="メニュー"><span></span></label>)', body, flags=re.S)
body = body.replace(m.group(0), m.group(2) + '\n    ' + m.group(1))
# asset urls
body = body.replace('src="img/', f'src="{CDN}img/').replace('url(img/', f'url({CDN}img/')
css = css.replace('url(img/', f'url({CDN}img/')
body = re.sub(r'style="background-image:([^"]*)"', r'style="background-image:\1 !important"', body)
body = body.replace('href="docs/', f'href="{CDN}docs/')
assert 'onclick' not in body and 'url(img/' not in css and 'src="img/' not in body

fonts = '<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="https://fonts.googleapis.com/css2?family=Shippori+Mincho+B1:wght@500;600;700&family=Noto+Sans+JP:wght@400;500;700&family=Jost:wght@400;500&display=swap" rel="stylesheet">'
out = fonts + '<style>' + css + '</style>\n<div id="nzc">' + body.strip() + '</div>'
open('/home/claude/peraichi/embed.html', 'w', encoding='utf-8').write(out)
test = '<!doctype html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><style>body{margin:0;font-family:serif;color:red;line-height:1}section{padding:0}h2{font-size:10px}</style></head><body>' + out + '<div style="padding:40px;background:#eee">【ペライチのお問い合わせフォーム】</div></body></html>'
open('/home/claude/peraichi/test.html', 'w', encoding='utf-8').write(test)
print(len(out))
