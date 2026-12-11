"""Comprueba consistencia de evidencia agregada; no reproduce modelos ni episodios."""
import hashlib, json
from pathlib import Path
e = Path(__file__).resolve().parents[1] / "evidencias"
for name, digest in json.loads((e / "SHA256.json").read_text(encoding="utf-8")).items():
    assert hashlib.sha256((e / name).read_bytes()).hexdigest() == digest, name
r = json.loads((e / "agregados.json").read_text(encoding="utf-8"))
d = r["dataset"]
assert d["historical"] - d["quarantine"] + d["new"] == d["train"] + d["validation"] == 334
assert sum(d["train_by_capacity"].values()) == 282
assert sum(d["validation_by_capacity"].values()) == 52
for name, b in r["baseline"].items():
    assert sum(b["counts"].values()) == b["n"]
    print(f"{name}: {b['counts']['correcta']}/{b['n']} = {b['counts']['correcta']/b['n']:.2%}")
print("Agregados y hashes incluidos: OK. No equivale a validacion clinica.")
