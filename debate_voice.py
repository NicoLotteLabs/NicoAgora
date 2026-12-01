"""Local Windows speech: no cloud service or telephone audio routing."""
import subprocess,time
from pathlib import Path
PS=r"""
$ErrorActionPreference='Stop'
[Console]::InputEncoding=[System.Text.UTF8Encoding]::new($false)
$payload=[Console]::In.ReadToEnd() | ConvertFrom-Json
$v=New-Object -ComObject SAPI.SpVoice
$voices=@($v.GetVoices() | Where-Object {$_.GetDescription() -match 'Hortense|French|Francais'})
if(!$voices.Count){throw 'French voice unavailable'}
$v.Voice=$voices[0]
$outputs=@($v.GetAudioOutputs() | Where-Object {$_.GetDescription() -notmatch 'CABLE|Virtual|Hands.Free|Bluetooth|Hulotte'})
$physical=@($outputs | Where-Object {$_.GetDescription() -match 'Realtek|Speaker|Haut.parleur|Casque|Headphone'})
if(!$physical.Count){throw 'Physical audio output unavailable'}
$v.AudioOutput=$physical[0]
$v.Rate=[int]$payload.rate
$v.Volume=75
[void]$v.Speak([string]$payload.text,16)
"""
def speak(text,speaker,deadline,cancel=lambda:False):
    import json
    if cancel() or time.time()>=deadline:return 'stopped'
    p=None
    try:
        local=Path(__file__).resolve().parent
        piper=local/'.voice-venv'/'Scripts'/'python.exe'
        if speaker=='Daisy' and piper.is_file() and (local/'piper_local.py').is_file():
            cmd=[str(piper),str(local/'piper_local.py')]
        else:cmd=['powershell.exe','-NoProfile','-NonInteractive','-Command',PS]
        p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        p.stdin.write(json.dumps({'text':text[:800],'rate':0 if speaker=='Catherine' else -1},ensure_ascii=False).encode('utf-8'));p.stdin.close()
        while p.poll() is None:
            if cancel() or time.time()>=deadline:
                p.terminate();p.wait(timeout=3);return 'stopped'
            time.sleep(.1)
        return 'played' if p.returncode==0 else 'unavailable'
    except Exception:return 'unavailable'
    finally:
        if p is not None and p.poll() is None:
            try:p.kill();p.wait(timeout=3)
            except Exception:pass
