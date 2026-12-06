"""Local readiness report. No downloads, installation or network access."""
import json
from pathlib import Path
from diagnose import report


def assess(r):
    ram=r.get('ram_available_gib')
    return {
        'python_311_x64':r['python'].split('.')[:2]==['3','11'] and r['python_bits']==64,
        'disk_at_least_20_gib':r['free_disk_gib']>=20,
        'ram_available_at_least_12_gib':None if ram is None else ram>=12,
        'git_available':r['git_available'],
        'vscode_available':r['vscode_available'],
    }

if __name__=='__main__':
    r=report(); checks=assess(r)
    required=['python_311_x64','disk_at_least_20_gib','ram_available_at_least_12_gib']
    result={'environment':r,'checks':checks,'preflight_passed':all(checks[k] is True for k in required),'note':'Thresholds are proposed screening criteria only. No training or compatibility certification. Git and VS Code are optional for ZIP execution.'}
    out=Path('outputs');out.mkdir(exist_ok=True)
    (out/'preflight.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['preflight_passed'] else 1)
