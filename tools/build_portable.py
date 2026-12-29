"""Create an offline Windows x64 portable ZIP from the project's own venv.
Run on Windows with the project's Python. Do not copy user site packages,
credentials, configuration, git history or personal files.
"""
import hashlib,importlib.metadata as metadata,os,sys,zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=Path(sys.base_prefix)
VENV=Path(sys.prefix)
DIST=VENV/'Lib'/'site-packages'
MODEL=ROOT/'models'/'vosk-model-small-es-0.42'
ALLOW={"pygame","numpy","sounddevice","vosk","cffi","pycparser","requests","certifi","charset-normalizer","idna","urllib3","srt","tqdm","websockets","colorama"}
REQUIRED={"pygame","numpy","sounddevice","vosk"}
def normalize(name):return name.lower().replace("_","-")
def valid(path):return path.is_file() and "__pycache__" not in path.parts and path.suffix not in (".pyc",".pyo")
def tree(folder):
    for p in sorted(folder.rglob("*")):
        if valid(p):yield p
def launcher(flags):
    return ('@echo off\r\nsetlocal\r\ncd /d "%~dp0"\r\nset "PYTHONHOME=%CD%\\runtime"\r\nset "PYTHONPATH="\r\nset "PYTHONNOUSERSITE=1"\r\n"%CD%\\runtime\\python.exe" -s -B "%CD%\\app\\main.py" '+flags+'\r\nif errorlevel 1 pause\r\nendlocal\r\n').encode("ascii")
def build(out):
    if os.name!="nt" or VENV==BASE or sys.maxsize<2**32:
        raise RuntimeError("Ejecuta con el entorno virtual Windows x64 de PTuber.")
    if not (MODEL/'am/final.mdl').exists():
        raise RuntimeError("Falta el modelo de voz local.")
    out=Path(out).resolve()
    if out.exists():raise FileExistsError(out)
    out.parent.mkdir(parents=True,exist_ok=True)
    entries={}
    def add(file,dest):
        p=Path(file)
        if not valid(p):return
        key="PTuber/"+Path(dest).as_posix()
        if key in entries and entries[key]!=p:raise RuntimeError("Duplicado "+key)
        entries[key]=p
    # Own Python interpreter binaries and standard library, never global site-packages.
    for f in [BASE/'python.exe',BASE/'pythonw.exe',*BASE.glob('python*.dll'),*BASE.glob('vcruntime*.dll'),BASE/'LICENSE.txt',BASE/'NEWS.txt']:
        add(f,Path('runtime')/f.name)
    for d in ['DLLs','Lib']:
        for f in tree(BASE/d):
            rel=f.relative_to(BASE)
            if d=='Lib' and len(rel.parts)>1 and rel.parts[1] in ('site-packages','test','ensurepip','idlelib','tkinter'):
                continue
            add(f,Path('runtime')/rel)
    # Use wheel RECORD metadata, not the entire virtual environment.
    found=set()
    for dist in metadata.distributions(path=[str(DIST)]):
        n=normalize(dist.metadata['Name'])
        if n not in ALLOW:continue
        found.add(n)
        for rel in dist.files or []:
            rel=Path(str(rel))
            if rel.is_absolute() or '..' in rel.parts:continue
            f=(DIST/rel).resolve()
            if not f.is_relative_to(DIST.resolve()):continue
            add(f,Path('runtime/Lib/site-packages')/rel)
    if not REQUIRED<=found:raise RuntimeError("Faltan dependencias: "+str(REQUIRED-found))
    add(ROOT/'main.py','app/main.py')
    for f in tree(ROOT/'src'):add(f,'app'/f.relative_to(ROOT))
    for avatar in ('Suki','SukiClean'):
        folder=ROOT/'assets/avatars'/avatar
        for name in ('rig.json','gestures.json','gestures-full.json'):
            f=folder/name;add(f,'app'/f.relative_to(ROOT))
        for f in tree(folder/'parts'):add(f,'app'/f.relative_to(ROOT))
        if (folder/'vectors').exists():
            for f in tree(folder/'vectors'):add(f,'app'/f.relative_to(ROOT))
    for f in tree(MODEL):add(f,'app'/f.relative_to(ROOT))
    for f in tree(ROOT/'licenses'):add(f,f.relative_to(ROOT))
    add(ROOT/'ENTREGA-PTUBER.md','LEEME.md')
    add(ROOT/'PRUEBA-FINAL.md','PRUEBA-FINAL.md')
    # No live mic data and no third-party accounts/configuration are copied.
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
        for name,file in entries.items():z.write(file,name)
        for name,flags in {'PTuber.bat':'--full','PTuber-OBS.bat':'--full --background green --hide-hud',
                           'PTuber-OBS-Navegador.bat':'--full --browser-output --background green', 'Demo.bat':'--full --demo','PTuber-Ligero.bat':'--full --background green --hide-hud --low-cpu',
                           'PTuber-Original.bat':'--full --original-art'}.items():
            z.writestr('PTuber/'+name,launcher(flags))
        z.writestr('PTuber/COMPONENTES.txt','Python '+sys.version+"\nPaquetes: "+", ".join(sorted(found))+"\n")
    with zipfile.ZipFile(out) as z:
        if z.testzip():raise RuntimeError("ZIP corrupto")
        print("Archivos:",len(z.namelist()))
    print("ZIP:",out,"bytes:",out.stat().st_size)
    print("SHA256:",hashlib.sha256(out.read_bytes()).hexdigest())
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit("Uso: python tools/build_portable.py RUTA.zip")
    build(sys.argv[1])
