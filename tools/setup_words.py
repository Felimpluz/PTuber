"""Install the official, checksum-pinned offline Spanish ASR model."""
from pathlib import Path
import hashlib
import tempfile
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[1]
NAME="vosk-model-small-es-0.42"
URL=f"https://alphacephei.com/vosk/models/{NAME}.zip"
SHA256="09b239888f633ef2f0b4e09736e3d9936acfd810bc65d53fad45261762c6511f"
SIZE=39817833

def install():
    folder=ROOT/"models"
    folder.mkdir(exist_ok=True)
    dest=folder/NAME
    marker=dest/".ptuber_verified"
    if dest.exists():
        if marker.exists() and marker.read_text().strip()==SHA256 and (dest/"am/final.mdl").is_file():
            print("Modelo español ya preparado.")
            return
        raise RuntimeError(f"Existe un modelo sin marca de PTuber: {dest}. No se sobrescribe.")
    with tempfile.TemporaryDirectory(prefix="vosk-setup-",dir=folder) as tmp:
        temp=Path(tmp)
        archive=temp/"model.zip"
        h=hashlib.sha256();count=0
        with urllib.request.urlopen(URL,timeout=60) as r,archive.open("wb") as f:
            while True:
                b=r.read(1024*1024)
                if not b:break
                count+=len(b)
                if count>SIZE:raise RuntimeError("El modelo excede el tamaño esperado")
                f.write(b);h.update(b)
        if count!=SIZE or h.hexdigest()!=SHA256:
            raise RuntimeError("Verificación SHA-256 del modelo fallida")
        with zipfile.ZipFile(archive) as z:
            if z.testzip() is not None:raise RuntimeError("ZIP corrupto")
            for item in z.infolist():
                p=Path(item.filename)
                if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0]!=NAME or ((item.external_attr>>16)&0o170000)==0o120000:
                    raise RuntimeError("Ruta no segura en el ZIP")
            z.extractall(temp)
        staged=temp/NAME
        if not (staged/"am/final.mdl").is_file():raise RuntimeError("Modelo incompleto")
        (staged/".ptuber_verified").write_text(SHA256+"\n")
        staged.rename(dest)
    print("Modelo español instalado y verificado; ahora funciona sin internet.")

if __name__=="__main__":install()
