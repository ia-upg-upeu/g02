import argparse, hashlib, json, zipfile
from pathlib import Path

def audit(root, manifest):
    rows=[]
    seen=set()
    for spec in manifest:
        name=spec['file']
        if not isinstance(name,str) or not name or name in ('.','..') or any(c in name for c in ('/',chr(92),':')) or Path(name).name!=name: raise ValueError('invalid manifest name')
        if name.casefold() in seen: raise ValueError('duplicate manifest name')
        seen.add(name.casefold())
        path=root/name; row={'file':name,'match':False,'crc_ok':False}
        try:
            with path.open('rb') as f: row['match']=hashlib.file_digest(f,'sha256').hexdigest()==spec['sha256']
            with zipfile.ZipFile(path) as z: row['crc_ok']=z.testzip() is None; row['entries']=len(z.infolist())
        except (OSError,zipfile.BadZipFile) as e: row['error']=type(e).__name__
        rows.append(row)
    return rows
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('--manifest',type=Path,default=Path(__file__).resolve().parents[1]/'docs/verificacion_fuentes.json');args=parser.parse_args()
    if not args.manifest.is_file(): parser.error('Manifiesto local no disponible; use --manifest con una copia autorizada')
    spec=json.loads(args.manifest.read_text(encoding='utf-8')); rows=audit(args.root,spec); print(json.dumps(rows,indent=2));raise SystemExit(0 if len(rows)==6 and all(r['match'] and r['crc_ok'] for r in rows) else 1)
