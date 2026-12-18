"""Verifica huellas y coherencia descriptiva de evidencias agregadas; no reentrena."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
ev = root / "evidencias"
for line in (ev / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
    digest, filename = line.split("  ", 1)
    assert hashlib.sha256((ev / filename).read_bytes()).hexdigest() == digest, filename
r = json.loads((ev / "resultados_agregados.json").read_text(encoding="utf-8"))
c = json.loads((ev / "cierre_local_agregado.json").read_text(encoding="utf-8"))
assert r["training"]["steps"] == 108
assert r["training"]["microbatches"] == 846
assert c["entrenamiento"] == 282 and c["validacion"] == 52
assert c["recarga_inferencia_minima"] == "PASS"
for metric, a, b in (("correct", 16, 19), ("critical", 15, 27)):
    p = r["paired"][metric]
    assert p["n"] == 60 and p["E01"] == a and p["E03"] == b
    assert p["both"] + p["E01_only"] == a
    assert p["both"] + p["E03_only"] == b
    assert sum(p[k] for k in ("both", "neither", "E01_only", "E03_only")) == 60
assert r["training"]["loss"][2][2] < r["training"]["loss"][0][2]
print("PASS: integridad y coherencia de agregados CP3; no equivale a validacion independiente.")
