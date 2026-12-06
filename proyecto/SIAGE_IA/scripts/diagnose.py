import json, platform, shutil, struct, sys, os
from pathlib import Path

def report():
    result = {'python': platform.python_version(), 'python_bits': struct.calcsize('P') * 8, 'os': platform.system(), 'release': platform.release(), 'logical_cpus': os.cpu_count(), 'processor': platform.processor(), 'free_disk_gib': round(shutil.disk_usage(Path.cwd()).free / 2**30, 2), 'git_available': bool(shutil.which('git')), 'vscode_available': bool(shutil.which('code'))}
    try:
        import psutil
        result.update(ram_total_gib=round(psutil.virtual_memory().total/2**30,2),ram_available_gib=round(psutil.virtual_memory().available/2**30,2))
    except ImportError:
        if platform.system()=='Windows':
            import ctypes
            class MemoryStatus(ctypes.Structure):
                _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(n,ctypes.c_ulonglong) for n in ('total_phys','avail_phys','total_page','avail_page','total_virtual','avail_virtual','avail_extended')]
            status=MemoryStatus();status.length=ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)): result.update(ram_total_gib=round(status.total_phys/2**30,2),ram_available_gib=round(status.avail_phys/2**30,2))
            else: result['ram_status']='Windows API returned failure'
        else: result['ram_status']='psutil not installed; verify RAM manually'
    return result
if __name__=='__main__':
    r=report(); print(json.dumps(r,indent=2)); raise SystemExit(0 if sys.version_info[:2]==(3,11) and r['python_bits']==64 else 1)
