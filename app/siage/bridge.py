"""Mantiene el entorno de la API separado del CP3; proceso hijo de solo inferencia."""
from pathlib import Path
import subprocess, threading, queue, json, atexit, os
class WorkerModel:
    def __init__(self,root,base=None,start_timeout=600,request_timeout=300):
        root=Path(root).resolve();py=root/'.venv'/'Scripts'/'python.exe'
        if not py.is_file():raise RuntimeError('No se encontró el intérprete CP3: '+str(py))
        worker=Path(__file__).resolve().parents[1]/'qlora_worker.py'
        cmd=[str(py),str(worker),'--root',str(root)]
        if base:cmd+=['--base',str(Path(base).resolve())]
        self._launch(cmd,start_timeout,request_timeout)
    def _launch(self,cmd,start_timeout,request_timeout):
        self.timeout=request_timeout;self.lock=threading.Lock();self.results=queue.Queue(maxsize=8)
        self.proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=None,text=True,encoding='utf-8',bufsize=1,env={**os.environ,'PYTHONIOENCODING':'utf-8','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'})
        self.reader=threading.Thread(target=self._reader,daemon=True);self.reader.start()
        atexit.register(self.close)
        try:
            first=self._receive(start_timeout)
            if first.get('status')!='ready':raise RuntimeError(first.get('detail','No se pudo iniciar QLoRA.'))
        except Exception:
            self.close();raise
    def _reader(self):
        try:
            for line in self.proc.stdout:
                try:obj=json.loads(line)
                except ValueError: continue
                try:self.results.put(obj,timeout=2)
                except queue.Full:break
        finally:
            try:self.results.put_nowait({'status':'closed'})
            except queue.Full:pass
    def _receive(self,timeout):
        try:r=self.results.get(timeout=timeout)
        except queue.Empty:self.close();raise RuntimeError('Tiempo máximo de inferencia superado.')
        if not isinstance(r,dict) or r.get('status')=='closed':raise RuntimeError('Proceso QLoRA desconectado.')
        return r
    @property
    def available(self):
        return self.proc.poll() is None
    def choose(self,question,hits):
        with self.lock:
            if self.proc.poll() is not None:raise RuntimeError('Proceso QLoRA no disponible.')
            self.proc.stdin.write(json.dumps({'question':question,'hits':hits},ensure_ascii=True)+'\n');self.proc.stdin.flush()
            r=self._receive(self.timeout)
            if r.get('status')!='ok' or not isinstance(r.get('answer'),str):raise RuntimeError('Inferencia local no válida.')
            return r['answer']
    def close(self):
        if self.proc.poll() is None:
            self.proc.terminate()
            try:self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()
        for x in (self.proc.stdin,self.proc.stdout):
            if x and not x.closed:x.close()
