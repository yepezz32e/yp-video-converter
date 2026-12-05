import hashlib, pathlib, platform, subprocess, urllib.request, tempfile, sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
BASE='https://github.com/eugeneware/ffmpeg-static/releases/download/b6.1.1/'
HASHES={
 'darwin-arm64':('a90e3db6a3fd35f6074b013f948b1aa45b31c6375489d39e572bea3f18336584','bb2db6f5d8cef919da12fbf592119a987202a8c060a886f3cab091f9cab90b64'),
 'darwin-x64':('ebdddc936f61e14049a2d4b549a412b8a40deeff6540e58a9f2a2da9e6b18894','fa3add0ce901f7241abe0dfc0155d958fc834aca3f8ce61f87cc712ae669c1e0'),
 'win32-x64':('04e1307997530f9cf2fe35cba2ca7e8875ca91da02f89d6c7243df819c94ad00','3a7e2dc003dc2cd1472827e4c7c4f056ae1ae0ae7c5bbc580c99b49827351ba4')}
def download(name,dest,digest=None):
    if digest and dest.exists() and hashlib.file_digest(dest.open('rb'),'sha256').hexdigest()==digest: return
    tmp=dest.with_suffix(dest.suffix+'.part')
    print('Descargando',name,flush=True)
    with urllib.request.urlopen(BASE+name,timeout=120) as response,tmp.open('wb') as out:
        import shutil
        shutil.copyfileobj(response,out)
    if digest:
        with tmp.open('rb') as f: actual=hashlib.file_digest(f,'sha256').hexdigest()
        if actual!=digest: tmp.unlink(); raise RuntimeError('SHA256 incorrecto: '+name)
    tmp.replace(dest)
def main():
    arch=platform.machine().lower()
    key=('win32-x64' if sys.platform=='win32' and arch in ('amd64','x86_64') else 'darwin-'+('arm64' if arch=='arm64' else 'x64') if sys.platform=='darwin' else '')
    if key not in HASHES: raise RuntimeError('Plataforma no soportada')
    folder=ROOT/'vendor'; folder.mkdir(exist_ok=True)
    ext='.exe' if sys.platform=='win32' else ''
    for tool,digest in zip(('ffmpeg','ffprobe'),HASHES[key]):
        p=folder/(tool+ext); download(tool+'-'+key,p,digest); p.chmod(0o755)
        subprocess.run([str(p),'-version'],check=True)
    for suffix in ('LICENSE','README'): download(key+'.'+suffix,folder/('FFmpeg_'+suffix+'.txt'))
    (folder/'FFmpeg_ORIGEN.txt').write_text(BASE+'\nhttps://ffmpeg.org/legal.html\nConsultar README para fuentes correspondientes y dependencias.\n',encoding='utf-8')
    sys.path.insert(0,str(ROOT)); from yp_converter import command
    ff=folder/('ffmpeg'+ext); probe=folder/('ffprobe'+ext)
    cfg=subprocess.check_output([str(ff),'-buildconf'],stderr=subprocess.STDOUT,text=True)
    if '--enable-nonfree' in cfg: raise RuntimeError('Binario no redistribuible; seleccionar otro build')
    with tempfile.TemporaryDirectory() as d:
        d=pathlib.Path(d); src=d/'sample.mp4'
        subprocess.run([str(ff),'-v','error','-f','lavfi','-i','testsrc2=size=160x120:rate=15','-f','lavfi','-i','sine=frequency=440','-t','1','-c:v','libx264','-c:a','aac',str(src)],check=True)
        for fmt in ('MP4','MKV','MOV','AVI','WMV','WEBM','MP3','WAV'):
            dst=d/('out.'+fmt.lower())
            subprocess.run([str(ff)]+command(src,dst,fmt,'Original','Original','Equilibrada'),check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            subprocess.run([str(probe),'-v','error','-show_format',str(dst)],check=True,stdout=subprocess.DEVNULL)
            print('OK',fmt)
if __name__=='__main__': main()
