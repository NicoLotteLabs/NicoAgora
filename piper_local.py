"""Piper French neural voice, played on an explicit physical WASAPI output."""
import json,sys,io,wave,time
from pathlib import Path
import numpy as np,sounddevice as sd
from piper import PiperVoice
from debate_voice import clean_speech
def read_payload(stream):
    return json.loads(stream.read().decode("utf-8",errors="strict"))
def main():
    data=read_payload(sys.stdin.buffer)
    text=clean_speech(data['text'][:800])
    voice=PiperVoice.load(str(Path(__file__).parent/'voices'/'fr_FR-siwis-medium.onnx'))
    buf=io.BytesIO()
    with wave.open(buf,'wb') as wav:voice.synthesize_wav(text,wav)
    buf.seek(0)
    with wave.open(buf,'rb') as wav:
        if wav.getsampwidth()!=2:raise ValueError('unsupported audio')
        rate=wav.getframerate()
        signal=np.frombuffer(wav.readframes(wav.getnframes()),dtype='<i2').astype('float32')/32768
    if not len(signal) or not np.any(signal):raise ValueError('empty audio')
    devices=sd.query_devices()
    candidates=[(i,x) for i,x in enumerate(devices) if x['max_output_channels']>=2 and 'wasapi' in sd.query_hostapis(x['hostapi'])['name'].lower() and 'realtek' in x['name'].lower() and not any(w in x['name'].lower() for w in ('cable','virtual','bluetooth','hands-free'))]
    if not candidates:raise RuntimeError('physical output unavailable')
    i,device=candidates[0];target=int(device['default_samplerate'])
    if target!=rate:signal=np.interp(np.arange(round(len(signal)*target/rate))*rate/target,np.arange(len(signal)),signal).astype('float32')
    stereo=np.repeat((signal*.75)[:,None],2,axis=1)
    # Render the full utterance before playback; use buffered writes to avoid callback starvation.
    block=max(1024,int(target*.10)); underflows=0
    with sd.OutputStream(device=i,samplerate=target,channels=2,dtype='float32',latency=0.25,blocksize=block) as stream:
        for start in range(0,len(stereo),block):
            if stream.write(np.ascontiguousarray(stereo[start:start+block])):underflows+=1
    if underflows:raise RuntimeError('audio underflows: '+str(underflows))
    print(json.dumps({'voice':'Piper SIWIS','output':device['name'],'duration':round(len(stereo)/target,2)}),flush=True)
if __name__=='__main__':main()
