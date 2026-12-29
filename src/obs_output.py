"""Private local browser-source output. Only rendered PNG frames, never audio."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from io import BytesIO
import queue,threading,time
import pygame

PAGE='''<!doctype html><html><head><meta charset="utf-8"><title>PTuber - OBS</title>
<style>html,body{margin:0;width:100%;height:100%;background:transparent;overflow:hidden}canvas{display:block;width:100%;height:100%;object-fit:contain}</style></head>
<body><canvas id="avatar"></canvas><script>
const canvas=document.getElementById("avatar"),ctx=canvas.getContext("2d",{alpha:true});
let seq=-1,last=0;
async function frame(){
  try{
    const res=await fetch("/frame.png?after="+seq,{cache:"no-store"});
    if(res.status===200){
      const blob=await res.blob(), n=Number(res.headers.get("X-Frame"));
      let image;
      if(typeof createImageBitmap==="function") image=await createImageBitmap(blob);
      else {
        image=await new Promise((resolve,reject)=>{const img=new Image(),u=URL.createObjectURL(blob);
          img.onload=()=>{URL.revokeObjectURL(u);resolve(img)};img.onerror=()=>{URL.revokeObjectURL(u);reject()};img.src=u;});
      }
      if(canvas.width!==image.width||canvas.height!==image.height){canvas.width=image.width;canvas.height=image.height;}
      ctx.clearRect(0,0,canvas.width,canvas.height);ctx.drawImage(image,0,0);
      if(image.close)image.close();seq=n;last=performance.now();
    }
    if(performance.now()-last>2500){ctx.clearRect(0,0,canvas.width,canvas.height);seq=-1;}
    setTimeout(frame,res.status===204?80:0);
  }catch(e){if(performance.now()-last>1500){ctx.clearRect(0,0,canvas.width,canvas.height);seq=-1;}setTimeout(frame,350);}
}
frame();
</script></body></html>'''.encode("utf8")

class FrameHub:
    def __init__(self,fps=20):
        self.period=1/max(1,min(30,fps));self.queue=queue.Queue(maxsize=1)
        self.free=queue.Queue(maxsize=2);self.allocated=0
        self.condition=threading.Condition()
        self.seq=0;self.frame=None;self.last_request=0.;self.last_submit=-999.
        self.closed=False;self.worker=None;self.error=None
    def start(self):
        self.worker=threading.Thread(target=self._encode,daemon=True,name="PTuber-FrameEncoder")
        self.worker.start()
    def submit(self,surface):
        now=time.monotonic()
        if self.closed or now-self.last_submit<self.period:return False
        if self.frame is not None and now-self.last_request>3.0:return False
        self.last_submit=now
        # At most two native surfaces: one encoded and one queued. Recycle
        # dropped frames immediately. Never write into an encoder-owned buffer.
        try:slot=self.queue.get_nowait()
        except queue.Empty:
            try:slot=self.free.get_nowait()
            except queue.Empty:
                if self.allocated>=2:return False
                slot=surface.copy();self.allocated+=1
        if slot.get_size()!=surface.get_size() or slot.get_masks()!=surface.get_masks():
            slot=surface.copy()
        else:
            dst=pygame.surfarray.pixels2d(slot);src=pygame.surfarray.pixels2d(surface)
            try:dst[:]=src
            finally:del src,dst
        try:self.queue.put_nowait(slot)
        except queue.Full:
            self.free.put_nowait(slot);return False
        return True
    def _encode(self):
        while not self.closed:
            try:surface=self.queue.get(timeout=.2)
            except queue.Empty:continue
            try:
                buf=BytesIO()
                pygame.image.save(surface,buf,"frame.png")
                png=buf.getvalue()
                with self.condition:
                    self.frame=png;self.seq+=1;self.condition.notify_all()
            except Exception as e:
                self.error=str(e)
            finally:
                try:self.free.put_nowait(surface)
                except queue.Full:pass
    def get(self,after,timeout=1.0):
        with self.condition:
            self.last_request=time.monotonic()
            self.condition.wait_for(lambda:self.closed or (self.frame is not None and self.seq!=after),timeout=timeout)
            if self.closed or self.frame is None or self.seq==after:return None
            return self.seq,self.frame
    def stop(self):
        with self.condition:
            self.closed=True;self.condition.notify_all()
        if self.worker:self.worker.join(timeout=1)

class LocalBrowserOutput:
    def __init__(self,port=8765,fps=20):
        self.hub=FrameHub(fps)
        hub=self.hub
        class Handler(BaseHTTPRequestHandler):
            protocol_version="HTTP/1.1"
            def log_message(self,*args):pass
            def do_GET(self):
                path=urlsplit(self.path)
                if path.path=="/":
                    self.respond(200,"text/html; charset=utf-8",PAGE)
                elif path.path=="/frame.png":
                    try:after=int(parse_qs(path.query).get("after",["-1"])[0])
                    except ValueError:after=-1
                    data=hub.get(after)
                    if data is None:self.respond(204,"image/png",b"")
                    else:self.respond(200,"image/png",data[1],data[0])
                else:self.respond(404,"text/plain",b"Not found")
            def respond(self,status,kind,body,seq=None):
                try:
                    self.send_response(status)
                    self.send_header("Content-Type",kind)
                    self.send_header("Content-Length",str(len(body)))
                    self.send_header("Cache-Control","no-store")
                    self.send_header("X-Content-Type-Options","nosniff")
                    if seq is not None:self.send_header("X-Frame",str(seq))
                    self.end_headers()
                    if body:self.wfile.write(body)
                except (BrokenPipeError,ConnectionResetError,OSError):pass
        self.http=ThreadingHTTPServer(("127.0.0.1",port),Handler)
        self.http.daemon_threads=True
        self.port=self.http.server_address[1]
        self.thread=None
    @property
    def url(self):return f"http://127.0.0.1:{self.port}/"
    def start(self):
        self.hub.start()
        self.thread=threading.Thread(target=self.http.serve_forever,daemon=True,name="PTuber-OBS-HTTP")
        self.thread.start()
    def submit(self,surface):return self.hub.submit(surface)
    def stop(self):
        self.hub.stop()
        if self.thread:
            self.http.shutdown();self.thread.join(timeout=1)
        self.http.server_close()
