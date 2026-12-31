"""Validación offline de integridad y coherencia de los artefactos CP3 R12."""
import csv, hashlib, json, math
from pathlib import Path
root = Path(__file__).resolve().parents[1]
ev = root / "eval"
def require(ok, message):
    if not ok:
        raise ValueError(message)
for line in (ev / "SHA256SUMS.txt").read_text(encoding="utf-8").splitlines():
    digest, name = line.split("  ", 1)
    require(hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name)
r = json.loads((root / "CP3/evidencias/resultados_agregados.json").read_text(encoding="utf-8"))
c = json.loads((root / "configs/cp3_r6.json").read_text(encoding="utf-8"))
def rows(name):
    with (ev / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))
v = rows("curvas_validacion.csv")
require(len(v) == 3, "numero de epocas")
for row, (e, tr, val) in zip(v, r["training"]["loss"]):
    require(int(row["epoca"]) == e and int(row["paso"]) == e*36 and int(row["n_validacion"]) == 52, "epoca/paso/n")
    require(float(row["perdida_entrenamiento_media_paso"]) == tr and float(row["perdida_validacion_media_ejemplo"]) == val, "perdida")
require(c["checkpoint"] == r["training"]["best"], "checkpoint")
require(c["checkpoint"]["epoch"] == int(min(v,key=lambda x:float(x["perdida_validacion_media_ejemplo"]))["epoca"]), "seleccion validacion")
require(c["n_train"] == 282 and c["n_validation"] == 52 and c["seed"] == 42, "configuracion")
m = {x["indicador"]: x for x in rows("metricas.csv")}
for name, key in (("exactitud_estricta","correct"),("alerta_critica","critical")):
    p = r["paired"][key]
    require(int(m[name]["n_por_brazo"]) == p["n"], "n")
    for a in ("E01","E03"):
        require(math.isclose(float(m[name][a]),100*p[a]/p["n"]), name+a)
    require(float(m[name]["delta_E03_menos_E01"]) == p["delta_pp"], "delta")
for name,key in (("latencia_media","mean_seconds"),("tokens_salida_media","mean_output_tokens")):
    for a in ("E01","E03"):
        require(float(m[name][a]) == r["latency"][a][key], name+a)
    require(math.isclose(float(m[name]["delta_E03_menos_E01"]),r["latency"]["E03"][key]-r["latency"]["E01"][key]),name)
for row in rows("tabla_errores_agregada.csv"):
    cat=r["categories"][row["tema"]]
    require(int(row["n"])==cat["correct"]["n"], "n tema")
    for a in ("E01","E03"):
        require(int(row["correctas_"+a])==cat["correct"][a] and int(row["alertas_"+a])==cat["critical"][a],"tema"+a)
errors=rows("errores_cp3.csv")
require(len(errors)==6 and len({x["id_artificial"] for x in errors})==6,"casos")
require(sum(x["clasificacion"]=="Corregido" and x["veredicto_E03"]=="Correcta" and x["veredicto_E01"]!="Correcta" for x in errors)==3,"corregidos")
require(sum(x["clasificacion"]=="Persistente" and x["veredicto_E03"]!="Correcta" and x["veredicto_E01"]!="Correcta" for x in errors)==3,"persistentes")
print("PASS: integridad y coherencia R12; sin nueva inferencia ni validacion independiente.")
