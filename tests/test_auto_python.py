"""Launcher branches are stubbed: never download, install globally or read keys."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
from tools.make_submission import payload

ROOT=Path(__file__).resolve().parents[1]


def powershell(tmp_path, body):
    executable=shutil.which('powershell') or shutil.which('pwsh')
    if not executable:
        pytest.skip('PowerShell is unavailable on this platform')
    launcher=str(ROOT/'tools/launch.ps1').replace("'","''")
    script=tmp_path/'test.ps1'
    script.write_text(". '"+launcher+"' -FunctionsOnly\n"+body,encoding='utf-8-sig')
    return subprocess.run([executable,'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(script)],
                          capture_output=True,timeout=45)


@pytest.mark.parametrize('found,install_success,expected_install,expected_start,expected_exit',[
    (True,True,0,1,7), (False,True,1,1,7), (False,False,1,0,1)])
def test_windows_detect_install_and_failure(tmp_path,found,install_success,expected_install,expected_start,expected_exit):
    # Fake interpreter strings are never executed: Start-Application is stubbed.
    body=f'''
$script:installed=0; $script:started=0
function Find-CompatiblePython {{ {'return "existing-python"' if found else 'return $null'} }}
function Install-LocalPython {{ $script:installed++; {'return "local-python"' if install_success else 'throw "network-failure"'} }}
function Start-Application([string]$Python,[string[]]$Arguments) {{
 $script:started++; if ($Arguments[0] -ne '--check') {{ throw 'lost-arguments' }}; return 7
}}
$code=Invoke-LimitLock @('--check')
Write-Output ("RESULT:" + (@{{installed=$script:installed;started=$script:started;code=$code}} | ConvertTo-Json -Compress))
'''
    result=powershell(tmp_path,body)
    assert result.returncode==0,result.stderr.decode(errors='replace')
    record=next(line.partition(b'RESULT:')[2] for line in result.stdout.splitlines() if line.startswith(b'RESULT:'))
    assert json.loads(record)=={'installed':expected_install,'started':expected_start,'code':expected_exit}
    assert b'network-failure' not in result.stdout+result.stderr


def test_windows_reuses_compatible_python_without_downloading(tmp_path):
    interpreter=sys.executable.replace("'","''")
    body=f'''
$script:probes=0
function Test-CompatiblePython([string]$Executable) {{ $script:probes++; return $true }}
function Install-LocalPython {{ throw 'must-not-download' }}
function Start-Application([string]$Python,[string[]]$Arguments) {{ return 0 }}
$code=Invoke-LimitLock @('--check')
if ($code -ne 0 -or $script:probes -ne 1) {{ exit 1 }}
'''
    result=powershell(tmp_path,body)
    assert result.returncode==0 and b'must-not-download' not in result.stdout+result.stderr


def test_windows_real_probe_and_store_alias(tmp_path):
    interpreter=sys.executable.replace("'","''")
    result=powershell(tmp_path,fr'''
if (-not (Test-CompatiblePython '{interpreter}')) {{ exit 1 }}
if (Test-CompatiblePython 'C:\Users\example\AppData\Local\Microsoft\WindowsApps\python.exe') {{ exit 2 }}
''')
    assert result.returncode==0,result.stderr.decode(errors='replace')


def test_runtime_is_local_ignored_and_launcher_shipped(tmp_path):
    text=(ROOT/'tools/launch.ps1').read_text(encoding='utf-8-sig')
    assert (ROOT/'tools/launch.ps1').read_bytes().startswith(b'\xef\xbb\xbf')
    batch=(ROOT/'run.bat').read_bytes()
    assert b'\r\n' in batch and b'\n' not in batch.replace(b'\r\n',b'')
    for name in ('UV_UNMANAGED_INSTALL','UV_PYTHON_INSTALL_DIR','UV_PYTHON_NO_REGISTRY'):
        assert name in text
    assert 'https://astral.sh/uv/install.ps1' in text
    assert '.runtime/' in (ROOT/'.gitignore').read_text(encoding='utf-8')
    assert 'launch.ps1' in (ROOT/'run.bat').read_text(encoding='utf-8')
    for name in ('data/hct_demo.db','out/official_real_20261117_23_01/summary.json','tools/launch.ps1',
                 '.runtime/python/private.exe'):
        path=tmp_path/name;path.parent.mkdir(parents=True,exist_ok=True);path.touch()
    files={path.as_posix() for path in payload(tmp_path)}
    assert 'tools/launch.ps1' in files
    assert not any(name.startswith('.runtime/') for name in files)


def test_bootstrap_keeps_backup_of_incompatible_environment(tmp_path,monkeypatch):
    from tools import bootstrap
    old=tmp_path/'.venv'
    binary=old/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    binary.parent.mkdir(parents=True);binary.touch()
    (old/'sentinel').write_text('previous environment',encoding='utf-8')
    class Probe: returncode=1
    monkeypatch.setattr(bootstrap.subprocess,'run',lambda *args,**kwargs:Probe())
    created=[]
    class Builder:
        def __init__(self,**kwargs): assert kwargs=={'with_pip':True}
        def create(self,folder): created.append(folder);folder.mkdir()
    monkeypatch.setattr(bootstrap.venv,'EnvBuilder',Builder)
    assert bootstrap.prepare_environment(tmp_path)==binary
    assert created==[old]
    backups=list(tmp_path.glob('.venv-old-*'))
    assert len(backups)==1 and (backups[0]/'sentinel').read_text()=='previous environment'


@pytest.mark.parametrize('pip_exit',[0,1])
def test_requirements_always_checked_before_streamlit_even_with_stamp(tmp_path,monkeypatch,pip_exit):
    from tools import bootstrap
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(bootstrap,'ROOT',tmp_path)
    monkeypatch.setenv('PYTHONUTF8','1')
    monkeypatch.setenv('PIP_CACHE_DIR',str(tmp_path/'cache'))
    folder=tmp_path/'.venv';folder.mkdir()
    (folder/'.limitlock-ready').write_text('already installed',encoding='utf-8')
    (tmp_path/'requirements.txt').touch()
    (tmp_path/'data').mkdir();(tmp_path/'data/hct_demo.db').touch()
    monkeypatch.setattr(bootstrap,'prepare_environment',lambda root:Path(sys.executable))
    calls=[]
    class Completed: returncode=pip_exit
    def pip(command,**kwargs): calls.append(command);return Completed()
    def application(command,**kwargs): calls.append(command);return 0
    monkeypatch.setattr(bootstrap.subprocess,'run',pip)
    monkeypatch.setattr(bootstrap.subprocess,'call',application)
    assert bootstrap.main(['--headless','--port','8548'])==pip_exit
    assert calls[0][1:4]==['-m','pip','install']
    assert '-r' in calls[0] and str(tmp_path/'requirements.txt') in calls[0]
    if pip_exit:
        assert len(calls)==1
    else:
        assert calls[1][1:4]==['-m','streamlit','run']
        assert '8548' in calls[1]


@pytest.mark.skipif(os.name=='nt',reason='Unix launcher is integration-tested on Unix')
def test_unix_existing_python_skips_download(tmp_path):
    shutil.copyfile(ROOT/'run.sh',tmp_path/'run.sh')
    bin_dir=tmp_path/'.venv/bin';bin_dir.mkdir(parents=True)
    interpreter=bin_dir/'python'
    interpreter.write_text('#!/bin/sh\nif [ "$1" = "-c" ]; then exit 0; fi\nprintf "%s\\n" "$@" > arguments.txt\n',encoding='utf-8')
    interpreter.chmod(0o755)
    result=subprocess.run(['sh',str(tmp_path/'run.sh'),'--check'],cwd=tmp_path,capture_output=True)
    assert result.returncode==0
    assert (tmp_path/'arguments.txt').read_text().splitlines()==['tools/bootstrap.py','--check']
    assert not (tmp_path/'.runtime').exists()
