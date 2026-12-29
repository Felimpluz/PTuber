"""Optional local streaming speech recognition, no audio or transcripts saved."""
from dataclasses import dataclass
from pathlib import Path
import json, queue, threading, unicodedata
import numpy as np

@dataclass(frozen=True)
class WordEvent:
    phrase: str
    confidence: float

def normalized(text):
    text=unicodedata.normalize("NFD",text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c))

def extract_events(raw_result, phrases, confidence=.65):
    """Use finalized recognized tokens, not substrings or unstable partials."""
    try:
        result=json.loads(raw_result) if isinstance(raw_result,str) else raw_result
        words=result.get("result",[])
    except (ValueError,TypeError,AttributeError):return []
    if not isinstance(words,list):return []
    actual=[str(t.get("word","")).casefold() for t in words if isinstance(t,dict)]
    try:scores=[float(t.get("conf",0)) for t in words if isinstance(t,dict)]
    except (ValueError,TypeError):return []
    plain=[normalized(w) for w in actual]
    events=[]
    for i in range(len(plain)):
        for phrase in phrases:
            target=normalized(phrase).split()
            j=i+len(target)
            if plain[i:j]!=target:continue
            # Unaccented "no se puede" is generally not "no sé".
            if target==["no","se"] and actual[i+1]!="sé" and j<len(actual):
                if plain[j] not in ("si","que","como","porque","bien","nada","eh"):continue
            score=min(scores[i:j])
            if score>=confidence:events.append(WordEvent(phrase,score))
    return events

class FastWordEvents:
    """Experimental low-latency keyword decoder; accepts provisional words.
    Each occurrence is emitted once per recognizer segment, even if revised.
    """
    def __init__(self, phrases):
        self.phrases=tuple(phrases)
        self.emitted={}
    def reset(self):
        self.emitted.clear()
    def push(self, raw, final=False):
        try:
            obj=json.loads(raw) if isinstance(raw,str) else raw
            tokens=normalized(obj.get("text" if final else "partial","")).split()
        except (ValueError,TypeError,AttributeError):
            return []
        counts={}
        events=[]
        for i in range(len(tokens)):
            for phrase in self.phrases:
                target=normalized(phrase).split()
                if tokens[i:i+len(target)]!=target:continue
                counts[phrase]=counts.get(phrase,0)+1
                if counts[phrase]>self.emitted.get(phrase,0):
                    self.emitted[phrase]=counts[phrase]
                    events.append(WordEvent(phrase,1.0))
        if final:self.reset()
        return events


def low_confidence_intervals(result, threshold=.65):
    try:
        data=json.loads(result) if isinstance(result,str) else result
        return [(float(w["start"]),float(w["end"])) for w in data.get("result",[])
                if float(w.get("conf",0))<threshold and w["end"]>w["start"]]
    except (ValueError,TypeError,KeyError,AttributeError):
        return []


def validated_bonis(full_result, focused_results):
    """A focused grammar can force a word; require time overlap with a
    low-confidence interval in unrestricted dictation before accepting it."""
    low=low_confidence_intervals(full_result)
    if not low:return None
    for result in focused_results:
        try:
            for w in json.loads(result).get("result",[]):
                if normalized(w.get("word",""))!="bonis" or float(w.get("conf",0))<.85:
                    continue
                start,end=float(w["start"]),float(w["end"])
                duration=end-start
                if not .20<=duration<=1.2:continue
                if any(max(0,min(end,b)-max(start,a))/duration>=.40 for a,b in low):
                    return WordEvent("bonis",min(.89,float(w["conf"])))
        except (ValueError,TypeError,KeyError,AttributeError):
            continue
    return None


def bonis_second_pass(model, pcm, full_result):
    if not low_confidence_intervals(full_result) or len(pcm)>192000:return None
    from vosk import KaldiRecognizer
    rec=KaldiRecognizer(model,16000,json.dumps(["bonis","[unk]"]))
    rec.SetWords(True);results=[]
    for i in range(0,len(pcm),3200):
        if rec.AcceptWaveform(pcm[i:i+3200]):results.append(rec.Result())
    results.append(rec.FinalResult())
    return validated_bonis(full_result,results)


class StreamingResampler:
    """Sample position is preserved across arbitrary callback block sizes."""
    def __init__(self,source_rate,target_rate=16000):
        if source_rate<8000:raise ValueError("Sample rate too low")
        self.source_rate=source_rate
        self.step=source_rate/target_rate
        self.count=0
        self.next_pos=0.0
        self.last=None
    def push(self,samples):
        y=np.asarray(samples,dtype=np.float32).reshape(-1)
        if not len(y):return b""
        width=max(1,int(self.step))
        if width>1 and len(y)>width:
            pad=np.pad(y,(width//2,width-1-width//2),mode="edge")
            y=np.convolve(pad,np.ones(width,dtype=np.float32)/width,mode="valid")
        start=self.count
        if self.last is None:
            xp=np.arange(start,start+len(y),dtype=np.float64);yp=y
        else:
            xp=np.arange(start-1,start+len(y),dtype=np.float64);yp=np.concatenate([[self.last],y])
        end=start+len(y)-1
        n=max(0,int(np.floor((end-self.next_pos)/self.step))+1)
        pos=self.next_pos+self.step*np.arange(n,dtype=np.float64)
        value=np.interp(pos,xp,yp)
        self.next_pos+=n*self.step;self.count+=len(y);self.last=float(y[-1])
        return (np.clip(value,-1,1)*32767).astype("<i2").tobytes()

class SpeechWorker:
    """Bounded worker; accepts only short in-memory sample blocks."""
    def __init__(self,model_path,phrases,confidence=.60,fast=False):
        self.model_path=Path(model_path);self.phrases=tuple(phrases);self.confidence=confidence;self.fast=fast
        self.audio=queue.Queue(maxsize=30);self.events=queue.Queue(maxsize=12)
        self.stop_event=threading.Event();self.reset_event=threading.Event()
        self.thread=None;self.status="Palabras desactivadas";self.error=None
        self.vocabulary={};self.enabled=False
    def submit(self,samples,rate):
        if not self.enabled or self.stop_event.is_set():return
        try:self.audio.put_nowait((samples,rate))
        except queue.Full:self.reset_event.set()
    def pause(self):
        self.enabled=False;self.reset_event.set();self._clear(self.events)
    def resume(self):
        self._clear(self.audio);self.reset_event.set();self.enabled=True
    @staticmethod
    def _clear(q):
        while True:
            try:q.get_nowait()
            except queue.Empty:break
    def start(self):
        if self.thread and self.thread.is_alive():return
        self.stop_event.clear();self.status="Cargando reconocimiento local…";self.error=None
        self.thread=threading.Thread(target=self._run,daemon=True,name="PTuber-ASR")
        self.thread.start()
    def stop(self):
        self.enabled=False;self.stop_event.set();self._clear(self.audio)
        if self.thread:self.thread.join(timeout=2)
        self._clear(self.events)
    def poll(self):
        out=[]
        while True:
            try:out.append(self.events.get_nowait())
            except queue.Empty:break
        return out
    def _run(self):
        try:
            from vosk import Model,KaldiRecognizer,SetLogLevel
            SetLogLevel(-1)
            if not (self.model_path/"am/final.mdl").is_file():
                raise RuntimeError("Modelo español no encontrado; ejecuta Preparar-Palabras.bat")
            model=Model(str(self.model_path))
            self.vocabulary={p:all(model.vosk_model_find_word(w)>=0 or
                                   model.vosk_model_find_word(normalized(w))>=0 for w in p.split())
                             for p in self.phrases}
            def new_rec():
                if self.fast:
                    recognizer=KaldiRecognizer(model,16000,json.dumps(list(self.phrases)+["[unk]"],ensure_ascii=False))
                else:
                    recognizer=KaldiRecognizer(model,16000)
                recognizer.SetWords(True);return recognizer
            rec=new_rec()
            fast_events=FastWordEvents(self.phrases)
            segment=bytearray();overflow=False
            resampler=None;self.status="Reconocimiento local listo · rápido (experimental)" if self.fast else "Reconocimiento local listo"
            while not self.stop_event.is_set():
                if self.reset_event.is_set():
                    self._clear(self.audio)
                    if self.fast:rec.Reset()
                    else:rec=new_rec()
                    fast_events.reset();segment.clear();overflow=False;resampler=None;self.reset_event.clear()
                try:y,rate=self.audio.get(timeout=.1)
                except queue.Empty:continue
                if self.stop_event.is_set() or not self.enabled:continue
                if resampler is None or resampler.source_rate!=rate:
                    resampler=StreamingResampler(rate)
                    if self.fast:rec.Reset()
                    else:rec=new_rec()
                    fast_events.reset();segment.clear();overflow=False
                pcm=resampler.push(y)
                if not pcm:continue
                if self.fast:
                    final=rec.AcceptWaveform(pcm)
                    raw=rec.Result() if final else rec.PartialResult()
                    for event in fast_events.push(raw,final=final):
                        if not self.enabled or self.reset_event.is_set():break
                        try:self.events.put_nowait(event)
                        except queue.Full:break
                    # Result() closes the segment; AcceptWaveform starts the next one.
                    # Keep the grammar and decoder instead of rebuilding each phrase.
                    continue
                if not overflow:
                    if len(segment)+len(pcm)<=192000:segment.extend(pcm)
                    else:segment.clear();overflow=True
                if rec.AcceptWaveform(pcm):
                    full=rec.Result()
                    events=extract_events(full,self.phrases,self.confidence)
                    if ("bonis" in self.phrases and not overflow and
                        not any(e.phrase=="bonis" for e in events) and
                        self.enabled and not self.reset_event.is_set()):
                        extra=bonis_second_pass(model,bytes(segment),full)
                        if extra is not None:events.append(extra)
                    # Release transient PCM immediately: no file or transcript.
                    segment.clear();overflow=False;rec=new_rec()
                    for event in events:
                        if not self.enabled or self.reset_event.is_set():break
                        try:self.events.put_nowait(event)
                        except queue.Full:break
            self.status="Palabras detenidas"
        except Exception as e:
            self.error=str(e);self.status="Reconocimiento no disponible"
