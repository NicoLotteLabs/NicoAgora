"""Daisy AI Debate worker: local inference only, no action execution."""
import argparse, json, time, msvcrt
from pathlib import Path
from debate_core import atomic,generate,valid
from debate_voice import speak
def cycle(share,model):
    if not share.is_dir():return
    for p in share.glob('*.request.json'):
        ident=p.name.split('.')[0]
        if len(ident)!=32 or any(x not in '0123456789abcdef' for x in ident):continue
        claim=share/(ident+'.working.json'); out=share/(ident+'.response.json'); stop=share/(ident+'.cancel')
        if claim.exists() or out.exists():continue
        try:p.rename(claim)
        except OSError:continue
        try:
            if stop.exists() or claim.stat().st_size>8192:continue
            req=json.loads(claim.read_text(encoding='utf-8'))
            if req.get('id')!=ident or not valid(req):continue
            try:
                ans=generate(req,'Daisy',model,stop.exists)
                if not stop.exists() and time.time()<req['deadline']:
                    atomic(out,{'id':ident,'ok':True,'answer':ans})
                    if req.get('speak',False):
                        status=speak(ans['text'],'Daisy',req['deadline'],stop.exists)
                        if not stop.exists():atomic(share/(ident+'.spoken.json'),{'id':ident,'status':status})
            except Exception:
                if not stop.exists() and time.time()<req['deadline']:atomic(out,{'id':ident,'ok':False,'error':'generation_failed'})
        finally:claim.unlink(missing_ok=True)
        return
    # Delete only stale cancellation markers and abandoned protocol files.
    for pattern in ('*.cancel','*.working.json','*.response.json','*.request.json','*.spoken.json'):
        for p in share.glob(pattern):
            try:
                if time.time()-p.stat().st_mtime>900:p.unlink(missing_ok=True)
            except OSError:pass
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--share',required=True,type=Path);parser.add_argument('--model',default='qwen3:8b');args=parser.parse_args()
    with Path(__file__).with_name('debate-worker.lock').open('a+b') as lock:
        lock.seek(0)
        if not lock.read(1):lock.write(b'0');lock.flush()
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return
        while True:
            try:cycle(args.share,args.model)
            except Exception:pass
            time.sleep(.5)
if __name__=='__main__':main()
