"""Offline document generation, image boundaries and ZIP inclusion; no credentials."""
import base64
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import zipfile

import pytest

pytest.importorskip('markdown', reason='Install requirements-dev.txt to test guide generation')
from tools.build_guide import build_guide


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(); self.images=[];self.ids=set();self.fragments=[];self.text=[]
        self.feed(text)
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if tag=='img': self.images.append(attrs['src'])
        if 'id' in attrs:self.ids.add(attrs['id'])
        if tag=='a' and attrs.get('href','').startswith('#'):self.fragments.append(attrs['href'][1:])
    def handle_data(self,text):self.text.append(text)


def sample(root):
    image=root/'docs/img/hero.png';image.parent.mkdir(parents=True)
    image.write_bytes(bytes.fromhex('89504e470d0a1a0a'))
    (root/'README.md').write_text('''<div align="center">

# LimitLock

![Python](https://example.invalid/badge.svg)

</div>

## Hướng dẫn nhanh

[Mở mục](#hướng-dẫn-nhanh)

> [!TIP]
> **Giải nén**, rồi chạy.

<p><img src="docs/img/hero.png" alt="Hero"></p>

| Phần | Ý nghĩa |
|---|---|
| Một | Hai |

```mermaid
graph LR
A --> B
```
''',encoding='utf-8')
    return image


def test_html_has_embedded_images_alerts_tables_and_working_fragments(tmp_path):
    original=sample(tmp_path).read_bytes()
    output=build_guide(tmp_path).read_text(encoding='utf-8')
    parsed=Document(output)
    assert parsed.images and all(src.startswith('data:image/png;base64,') for src in parsed.images)
    assert base64.b64decode(parsed.images[0].partition(',')[2])==original
    assert set(parsed.fragments)<=parsed.ids
    assert '<h1 id="limitlock">LimitLock</h1>' in output
    assert 'alert-tip' in output and '<table>' in output
    text=''.join(parsed.text)
    assert '[!TIP]' not in text and '**Giải nén**' not in text and 'graph LR' not in text
    assert '<script' not in output and '<link' not in output
    assert build_guide(tmp_path).read_text(encoding='utf-8')==output


def test_reject_image_outside_allowed_folder_before_reading(tmp_path,monkeypatch):
    sample(tmp_path)
    (tmp_path/'README.md').write_text('<img src="outside.png">',encoding='utf-8')
    monkeypatch.setattr(Path,'read_bytes',lambda *args:pytest.fail('Outside image must not be read'))
    with pytest.raises(ValueError,match='docs/img'):
        build_guide(tmp_path)


def test_reject_broken_fragment(tmp_path):
    sample(tmp_path)
    (tmp_path/'README.md').write_text('[Sai mục](#khong-co)',encoding='utf-8')
    with pytest.raises(ValueError,match='mục lục'):
        build_guide(tmp_path)


def test_submission_rebuilds_guide_before_audit_and_includes_root_documents(tmp_path,monkeypatch):
    from tools import make_submission as packaging
    root=tmp_path/'project';root.mkdir();sample(root)
    (root/'HUONG_DAN.html').write_text('stale',encoding='utf-8')
    (root/'DOC_TOI_TRUOC.txt').write_text('Đọc hướng dẫn trước.',encoding='utf-8')
    for name in ('data/hct_demo.db','out/official_real_20261117_23_01/summary.json'):
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.touch()
    def audited(stage,**kwargs):
        assert '<h1' in (stage/'HUONG_DAN.html').read_text(encoding='utf-8')
        return {'status':'PASS','issues':[]}
    monkeypatch.setattr(packaging,'audit',audited)
    commands=[]
    def validate(command,**kwargs):
        commands.append(command)
        if 'pytest' in command:
            base=Path(command[command.index('--basetemp')+1])
            assert base.parent==kwargs['cwd']
            assert Path(kwargs['env']['TEMP']).parent==kwargs['cwd']
        return subprocess.CompletedProcess(command,0)
    monkeypatch.setattr(packaging.subprocess,'run',validate)
    manifest=packaging.make_submission('Test',tmp_path/'zip',root=root)
    with zipfile.ZipFile(tmp_path/'zip'/manifest['archive']) as bundle:
        assert {'HUONG_DAN.html','DOC_TOI_TRUOC.txt'}<=set(bundle.namelist())
        assert b'stale' not in bundle.read('HUONG_DAN.html')
    assert any('pytest' in command for command in commands)
