"""Render README into one offline HTML document. Never fetch URLs or read credentials."""
import argparse
import base64
import html
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
CSS = '''
:root{color-scheme:light;--ink:#293247;--purple:#6c3fd1;--line:#ded7e9}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#f5f2f8;color:var(--ink);font:16px/1.7 system-ui,"Segoe UI",sans-serif}
main{max-width:1120px;margin:24px auto;padding:32px 40px;background:#fffdfa;border:1px solid var(--line);border-radius:18px;box-shadow:0 6px 28px #35224d0b}
h1,h2,h3{line-height:1.35;color:#3c2b59;scroll-margin-top:20px}h1{font-size:2.5rem}h2{margin-top:2rem;padding-bottom:8px;border-bottom:1px solid var(--line)}
a{color:#6335aa;overflow-wrap:anywhere}p{margin:12px 0}img{max-width:100%;height:auto;border-radius:8px}table{width:100%;border-collapse:collapse;margin:18px 0;font-size:.94rem}th,td{padding:10px 12px;border:1px solid var(--line);text-align:left;vertical-align:top}th{background:#eee7f7}tbody tr:nth-child(even){background:#faf8fd}
pre{padding:16px;border-radius:10px;overflow:auto;background:#292336;color:#f7f2ff;font-size:.9rem}code{font-family:Consolas,monospace;overflow-wrap:anywhere}p code,li code,td code{background:#eee8f5;padding:2px 5px;border-radius:4px}
blockquote,.alert{padding:14px 18px;margin:18px 0;border-left:4px solid #9572c7;border-radius:8px;background:#f1ebf8}.alert p:first-child{margin-top:0}.alert p:last-child{margin-bottom:0}.alert-tip{background:#edf7f0;border-color:#4f9670}.alert-note{background:#eef3fb;border-color:#6a87b7}.alert-warning,.alert-important{background:#fff4df;border-color:#c08c32}
.badge{display:inline-block;margin:3px;padding:3px 10px;background:#eee7f7;border:1px solid #d5c8e7;border-radius:20px;font-size:12px;font-weight:600}.table-scroll{overflow:auto}summary{cursor:pointer;font-weight:600;color:#583b7d}details{margin:16px 0}hr{border:0;border-top:1px solid var(--line);margin:24px 0}
@media(max-width:700px){body{font-size:15px}main{margin:0;padding:20px 16px;border-radius:0;border:0}h1{font-size:2rem}th,td{padding:7px}table img{min-width:100px}pre{white-space:pre-wrap}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
'''


def slugify(text, separator):
    text = unicodedata.normalize('NFC', html.unescape(text)).lower()
    return re.sub(r'\s+', separator, re.sub(r'[^\w\s-]', '', text).strip())


class EmbedImages(HTMLParser):
    def __init__(self, root):
        super().__init__(convert_charrefs=False)
        self.root = Path(root).resolve()
        self.parts = []
        self.ids, self.fragments = set(), []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get('id'): self.ids.add(values['id'])
        if tag == 'a' and values.get('href', '').startswith('#'):
            self.fragments.append(unquote(values['href'][1:]))
        if tag == 'img':
            src = values.get('src', '')
            if urlsplit(src).scheme:
                # Badges must not require network access when the file is opened.
                self.parts.append('<span class="badge">' + html.escape(values.get('alt', '')) + '</span>')
                return
            path = (self.root / unquote(urlsplit(src).path)).resolve()
            if not path.is_relative_to(self.root / 'docs/img') or path.suffix.lower() != '.png':
                raise ValueError('Ảnh hướng dẫn chỉ được lấy từ docs/img/*.png.')
            values['src'] = 'data:image/png;base64,' + base64.b64encode(path.read_bytes()).decode('ascii')
            attrs = list(values.items())
        self.parts.append('<' + tag + ''.join(' ' + k + ('="' + html.escape(v, quote=True) + '"' if v is not None else '') for k, v in attrs) + '>')

    def handle_startendtag(self, tag, attrs): self.handle_starttag(tag, attrs)
    def handle_endtag(self, tag): self.parts.append('</' + tag + '>')
    def handle_data(self, data): self.parts.append(data)
    def handle_entityref(self, name): self.parts.append('&' + name + ';')
    def handle_charref(self, name): self.parts.append('&#' + name + ';')
    # Comments are intentionally omitted from the reader-facing document.


def build_guide(root=ROOT):
    try:
        import markdown
    except ImportError as error:
        raise ValueError('Cần cài requirements-dev.txt để sinh hướng dẫn HTML; người xem không cần cài thêm.') from error
    root = Path(root).resolve()
    source = (root / 'README.md').read_text(encoding='utf-8')
    source = re.sub(r'^```mermaid\s*\n.*?^```\s*$', '', source, flags=re.M | re.S)
    source = re.sub(r'<(div|details)(\s[^>]*?)?>', lambda m: m.group(0)[:-1] + ' markdown="1">', source)

    def alert(match):
        kind = match[1].lower()
        title = {'tip':'Gợi ý', 'note':'Lưu ý', 'warning':'Chú ý', 'important':'Quan trọng'}[kind]
        body = re.sub(r'^> ?', '', match[2], flags=re.M).strip()
        return f'<aside class="alert alert-{kind}" markdown="1">\n\n**{title}**\n\n{body}\n\n</aside>\n'

    source = re.sub(r'^> \[!(TIP|NOTE|WARNING|IMPORTANT)\]\s*\n((?:>[^\n]*(?:\n|$))+)', alert, source, flags=re.M)
    body = markdown.markdown(source, extensions=['extra', 'toc'], extension_configs={'toc':{'slugify':slugify}})
    embedded = EmbedImages(root)
    embedded.feed(body); embedded.close()
    missing = set(embedded.fragments) - embedded.ids
    if missing: raise ValueError('Có liên kết mục lục chưa trỏ đúng trong hướng dẫn HTML.')
    body = ''.join(embedded.parts)
    body = re.sub(r'(<table\b[^>]*>.*?</table>)', r'<div class="table-scroll">\1</div>', body, flags=re.S)
    output = '<!doctype html>\n<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>LimitLock — Hướng dẫn sử dụng</title><style>' + CSS + '</style></head><body><main>' + body + '</main></body></html>\n'
    path = root / 'HUONG_DAN.html'
    path.write_text(output, encoding='utf-8', newline='\n')
    return path


def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Sinh hướng dẫn HTML đọc offline từ README.')
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        path = build_guide(args.root)
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + '\n')
    print('PASS: ' + path.name + ' — ' + str(path.stat().st_size) + ' byte, ảnh và CSS được nhúng.')


if __name__ == '__main__':
    main()
