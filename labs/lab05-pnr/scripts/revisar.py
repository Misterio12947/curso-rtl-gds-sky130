#!/usr/bin/env python3
"""
revisar.py · Herramientas y revisores del lab05 (place & route · Tres leches)

Se usa a través del Makefile, desde labs/lab05-pnr:
    make check        herramientas, PDK, netlist y rama
    make netlist      trae (o regenera) el netlist del lab04
    make floorplan    etapa 1   ┐
    make pdn          etapa 2   │  cada una abre el .odb de la anterior y
    make place        etapa 3   │  guarda el suyo en build/u<UTIL>/
    make cts          etapa 4   │  (UTIL=35 por omisión)
    make route        etapa 5   │
    make salidas      etapa 6   ┘  SPEF, DEF, netlist ruteado y timing
    make gds          GDS con Magic + DRC de Magic
    make gui          abre una etapa en la GUI de OpenROAD (ETAPA=3_place)
    make capturas     una imagen por etapa en entrega/capturas/
    make util         la corrida completa con otra utilización (UTIL=60)
    make librelane    el flujo automático con librelane/config.json
    make respuestas | tabla | comparacion | entrega

Cada objetivo imprime el comando real que corre: cópialo y pruébalo a mano.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent          # labs/lab05-pnr
BUILD = LAB / "build"

# Rutas relativas a la carpeta del lab: así se imprimen y así se corren.
RTL = "../../common/rtl/semaphore/rtl/semaphore.v"
SDC = "../../common/sdc/semaforo.sdc"
LAB04 = "../lab04-sintesis"
NETLIST = f"{LAB04}/build/semaforo_netlist.v"
CONFIG = "librelane/config.json"
TABLA = "entrega/tabla_utilizacion.md"
COMPARA = "entrega/comparacion.md"
METRICAS_LL = "entrega/librelane_metrics.json"
CAPTURAS = "entrega/capturas"
FOTOS = ["1_floorplan", "2_pdn", "3_place", "4_cts", "5_route", "5_congestion"]

ETAPAS = ["1_floorplan", "2_pdn", "3_place", "4_cts", "5_route", "6_salidas"]
ALIAS = {e.split("_", 1)[1]: e for e in ETAPAS}
ALIAS.update({e.split("_", 1)[0]: e for e in ETAPAS})
ALIAS.update({e: e for e in ETAPAS})
UTIL_BASE = 35
UTILS_TABLA = [35, 60, 85]

# Huellas de los archivos del curso que no se tocan (make entrega las compara).
HUELLAS = {
    "pnr/1_floorplan.tcl": "dd0a7a08315f1cd3e3c98be624c39e62083b8f133dfcb3e402ca4cd2608c806b",
    "pnr/2_pdn.tcl": "bb658c8efdbeb454ae5f279004e8e37cccf9c600aee20073b7d8668c6e9899f1",
    "pnr/3_place.tcl": "ad137e06eec874d90d4ce82eab4e63f66d9624026f36f02738a67990ff8c327d",
    "pnr/4_cts.tcl": "fbb7d30956eac25ffb0556ecb5e9b72b7ec17781404ad754c6addb975edaeda8",
    "pnr/5_route.tcl": "232ec67c52dd47e60ced790e82a9184b8dde98ab6afa140d786c97d1116a1fc0",
    "pnr/6_salidas.tcl": "b550464af6fc6697d648f110fd49de7a62fb539b67a07be308b6b3fdd333481c",
    "pnr/capturas.tcl": "b66611d0f09594ea78e8e43a888006b29f2fa7bb85ab1c5d856e5c31b23145cf",
    "pnr/comun.tcl": "28f1c2e592a3ce01128c79272477ef7aee3206f5de3b612efd8d42ad30d91a1f",
    "pnr/def2gds.tcl": "b2260c219403862f88e356e7b5eee373c7ecb9699fe6a391912c9fc49c1a093a",
    "pnr/drc_magic.tcl": "69588ada54e7388bae58fd8db88dba4b698b63e87bc80085b1867b41fb7c0923",
    "pnr/gui.tcl": "29fe64b9656dcee90189927ef752d8c42e1ee4ac5a327c15fb90f2c70a3d93ef",
}

V, R, A, N = "\033[32m", "\033[31m", "\033[33m", "\033[0m"
if not sys.stdout.isatty():
    V = R = A = N = ""
OK, MAL, AV = f"{V}[ OK ]{N}", f"{R}[MAL ]{N}", f"{A}[ ?? ]{N}"


def correr(cmd, cwd=LAB, mostrar=True, timeout=1800, env=None):
    """Corre una lista de argumentos e imprime antes el comando (en relativo)."""
    if mostrar:
        print(f"$ {' '.join(map(str, cmd))}")
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
    except FileNotFoundError:
        return 127, "", f"no encuentro '{cmd[0]}': ¿estás dentro del contenedor iic-osic-tools?"
    except subprocess.TimeoutExpired:
        return 124, "", "se tardó demasiado"
    return r.returncode, r.stdout, r.stderr


def git(*args):
    r = subprocess.run(["git", *args], cwd=LAB, capture_output=True, text=True)
    return r.returncode, r.stdout.strip()


def sha(p):
    p = LAB / p
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else ""


# ---------------------------------------------------------------------
#  PDK: las rutas las da scripts/env.sh (igual que en el lab01)
# ---------------------------------------------------------------------
_PDK = None


def pdk():
    global _PDK
    if _PDK is None:
        r = subprocess.run(["bash", "-c", "source ../../scripts/env.sh >/dev/null && env"],
                           cwd=LAB, capture_output=True, text=True)
        if r.returncode != 0:
            print(r.stderr.strip())
            print(f"{R}== No encuentro el PDK: revisa  source ../../scripts/env.sh  (lab01) =={N}")
            sys.exit(1)
        _PDK = dict(l.split("=", 1) for l in r.stdout.splitlines() if "=" in l)
        tech = Path(_PDK["PDK_ROOT"]) / _PDK.get("PDK", "sky130A") / "libs.tech"
        rcx = tech / "librelane" / "rules.openrcx.sky130A.nom.calibre"
        if not rcx.exists():
            rcx = tech / "openlane" / "rules.openrcx.sky130A.nom.calibre"
        _PDK["RCX_RULES"] = str(rcx)
        _PDK["KLAYOUT_LYT"] = str(Path(_PDK.get("KLAYOUT_LYP", "")).with_suffix(".lyt"))
    return _PDK


def entorno(run, util, **extra):
    env = dict(os.environ)
    env.update(pdk())
    env.update({"RUN": str(run), "UTIL": str(util), "NETLIST": NETLIST, "SDC": SDC})
    env.update({k: str(v) for k, v in extra.items()})
    return env


# ---------------------------------------------------------------------
#  El netlist viene del lab04 (no se copia: se usa ahí mismo)
# ---------------------------------------------------------------------
def asegura_netlist(mostrar=True):
    """Regenera el netlist con el lab04 si falta o si el RTL es más nuevo."""
    nl, rtl = LAB / NETLIST, LAB / RTL
    if nl.exists() and nl.stat().st_mtime >= rtl.stat().st_mtime:
        return True
    if mostrar:
        print(f"{A}   (el netlist del lab04 falta o es más viejo que tu RTL: lo regenero){N}")
    rc, out, err = correr(["python3", f"{LAB04}/scripts/revisar.py", "netlist"], mostrar=mostrar)
    if rc != 0 or not nl.exists():
        print(out + err)
        print(f"{R}== No pude generar el netlist: cd {LAB04} && make netlist =={N}")
        return False
    return True


def cmd_netlist():
    print("== Netlist del lab04 (la entrada del place & route) ==")
    if not asegura_netlist():
        return 1
    txt = (LAB / NETLIST).read_text()
    n = len(re.findall(r"^\s*sky130_fd_sc_hd__\w+\s+\S+\s*\(", txt, re.M))
    print(f"   {NETLIST}: {n} celdas")
    print(f"   SDC: {SDC}")
    print(f"{V}== Listo: sigue con  make floorplan =={N}")
    return 0


# ---------------------------------------------------------------------
#  Etapas de OpenROAD
# ---------------------------------------------------------------------
def run_dir(util, base="build"):
    return Path(base) / f"u{util}"


def util_arg():
    v = (os.environ.get("UTIL") or str(UTIL_BASE)).strip()
    if not re.fullmatch(r"\d{1,2}", v) or not 5 <= int(v) <= 95:
        print(f"{R}UTIL={v} no sirve: usa un número entre 5 y 95, sin espacios (UTIL=60){N}")
        sys.exit(2)
    return int(v)


def interesante(l):
    """Las líneas del log de OpenROAD que vale la pena ver en pantalla."""
    return (l.startswith("==>") or l.startswith("  · ") or "[ERROR" in l or l.startswith("Error")
            or "Number of violations" in l)


def corre_etapa(etapa, run, util, mostrar=True):
    """Corre una etapa (y las anteriores que falten). Regresa True si terminó."""
    i = ETAPAS.index(etapa)
    d = LAB / run
    d.mkdir(parents=True, exist_ok=True)
    if i > 0:
        previa = ETAPAS[i - 1]
        if not etapa_al_dia(d, previa):
            if not corre_etapa(previa, run, util, mostrar):
                return False
    elif not asegura_netlist(mostrar):
        return False
    # lo que venía después ya no corresponde: se borra
    for e in ETAPAS[i:]:
        for ext in (".odb", ".json"):
            (d / f"{e}{ext}").unlink(missing_ok=True)
    if etapa == "6_salidas":
        for f in ("semaforo.def", "semaforo.spef", "semaforo.gds"):
            (d / f).unlink(missing_ok=True)
    log = f"{run}/{etapa}.log"
    cmd = ["openroad", "-no_init", "-no_splash", "-exit", "-log", log, f"pnr/{etapa}.tcl"]
    t0 = time.time()
    if mostrar:
        print(f"$ {' '.join(cmd)}")
    try:
        p = subprocess.Popen(cmd, cwd=LAB, env=entorno(run, util), stdout=subprocess.PIPE,
                             stderr=subprocess.STDOUT, text=True)
    except FileNotFoundError:
        print(f"{R}no encuentro openroad: ¿estás dentro del contenedor iic-osic-tools?{N}")
        return False
    for l in p.stdout:
        if mostrar and interesante(l.rstrip()):
            print(l.rstrip())
    p.wait()
    ok = p.returncode == 0 and (d / f"{etapa}.json").exists()
    if ok and etapa == "5_route":
        completa_route(d, LAB / log, mostrar)
    if mostrar:
        if ok:
            print(f"   ({time.time() - t0:.0f} s · log completo: {log})")
        else:
            errores = [l for l in (LAB / log).read_text(errors="replace").splitlines()
                       if "ERROR" in l] if (LAB / log).exists() else []
            print("\n".join(errores[-5:]))
            print(f"{R}== {etapa} falló: lee {log} =={N}")
    return ok


def completa_route(d, log, mostrar):
    """Del log del routing: uso del routing global (%) y largo total de cable (µm)."""
    txt = log.read_text(errors="replace")
    m = json.loads((d / "5_route.json").read_text())
    uso = re.findall(r"^Total\s+\d+\s+\d+\s+([\d.]+)%\s+(\d+)\s*/\s*(\d+)\s*/\s*(\d+)", txt, re.M)
    cable = re.findall(r"^Total wire length = ([\d.]+) um", txt, re.M)
    viol = re.findall(r"Number of violations = (\d+)", txt)
    if viol:
        m["drc_inicial"] = int(viol[0])
        m["pasadas"] = len(viol)
    if uso:
        m["uso_grt"] = float(uso[0][0])
        m["overflow_grt"] = int(uso[0][3])
    if cable:
        m["cable_um"] = float(cable[-1])
    (d / "5_route.json").write_text(json.dumps(m, indent=1))
    if mostrar:
        print(f"  · routing global: {m.get('uso_grt')} % de las pistas usadas, overflow {m.get('overflow_grt')}")
        print(f"  · routing detallado: violaciones en la 1.ª pasada = {m.get('drc_inicial')} · "
              f"pasadas = {m.get('pasadas')} · al final = {m.get('drc')}")
        print(f"  · largo total de cable: {m.get('cable_um')} µm")


def etapa_al_dia(d, etapa):
    """Una etapa sirve si su .odb es más nuevo que el netlist, el SDC y su script."""
    odb = d / (f"{etapa}.odb" if etapa != "6_salidas" else "6_salidas.json")
    if not odb.exists():
        return False
    if not (d / f"{etapa}.json").exists():
        return False
    t = odb.stat().st_mtime
    fuentes = [LAB / NETLIST, LAB / SDC, LAB / f"pnr/{etapa}.tcl", LAB / "pnr/comun.tcl"]
    i = ETAPAS.index(etapa)
    if i > 0:
        previa = ETAPAS[i - 1]
        if not etapa_al_dia(d, previa):
            return False
        fuentes.append(d / f"{previa}.odb")
    return all(not f.exists() or f.stat().st_mtime <= t for f in fuentes)


def lee_json(run, etapa):
    f = LAB / run / f"{etapa}.json"
    try:
        return json.loads(f.read_text())
    except (OSError, ValueError):
        return {}


def gds(run, mostrar=True):
    """Magic: DEF -> GDS y conteo del DRC. Regresa (ok, drc)."""
    p = pdk()
    d = LAB / run
    if not (d / "semaforo.def").exists() or not etapa_al_dia(d, "6_salidas"):
        if not corre_etapa("6_salidas", run, int(str(run).rsplit("u", 1)[-1]), mostrar):
            return False, None
    (d / "semaforo.gds").unlink(missing_ok=True)
    cmd = ["magic", "-dnull", "-noconsole", "-rcfile", p["MAGICRC"], "pnr/def2gds.tcl"]
    rc, out, err = correr(cmd, env=entorno(run, 0), mostrar=mostrar, timeout=900)
    log = out + err
    if (d / "semaforo.gds").exists():
        cmd = ["magic", "-dnull", "-noconsole", "-rcfile", p["MAGICRC"], "pnr/drc_magic.tcl"]
        rc, out, err = correr(cmd, env=entorno(run, 0), mostrar=mostrar, timeout=900)
        log += out + err
    (d / "magic.log").write_text(log)
    m = re.search(r"DRC_MAGIC\s+(\d+)", out)
    drc = int(m.group(1)) if m else None
    ok = (d / "semaforo.gds").exists()
    if mostrar:
        if ok:
            print(f"    GDS: {run}/semaforo.gds ({(d / 'semaforo.gds').stat().st_size // 1024} KB)")
            print(f"    DRC de Magic: {drc if drc is not None else '?'} errores   (log: {run}/magic.log)")
        else:
            print("\n".join((out + err).splitlines()[-8:]))
            print(f"{R}== Magic no escribió el GDS: lee {run}/magic.log =={N}")
    return ok, drc


def cmd_etapa(nombre):
    etapa = ALIAS[nombre]
    util = util_arg()
    run = run_dir(util)
    print(f"== Etapa {etapa} · utilización {util} % · {run}/ ==")
    ok = corre_etapa(etapa, run, util)
    if ok and etapa != "6_salidas":
        print(f"{V}== Listo. Míralo:  make gui ETAPA={etapa}" + (f" UTIL={util}" if util != UTIL_BASE else "") + f" =={N}")
    elif ok:
        print(f"{V}== Listo. Sigue con  make gds =={N}")
    return 0 if ok else 1


def cmd_gds():
    util = util_arg()
    run = run_dir(util)
    print(f"== GDS con Magic · {run}/ ==")
    ok, drc = gds(run)
    if ok:
        print(f"{V}== Listo. Ábrelo:  make klayout =={N}")
    return 0 if ok else 1


def cmd_pnr():
    util = util_arg()
    run = run_dir(util)
    print(f"== Place & route completo · utilización {util} % · {run}/ ==")
    for e in ETAPAS:
        if not corre_etapa(e, run, util):
            return 1
    ok, _ = gds(run)
    return 0 if ok else 1


def cmd_gui():
    util = util_arg()
    run = run_dir(util)
    etapa = ALIAS.get((os.environ.get("ETAPA") or "5_route").strip())
    if etapa is None or etapa == "6_salidas":
        print(f"{R}ETAPA no existe: usa 1_floorplan, 2_pdn, 3_place, 4_cts o 5_route{N}")
        return 2
    if not etapa_al_dia(LAB / run, etapa) and not corre_etapa(etapa, run, util):
        return 1
    cmd = ["openroad", "-no_init", "-gui", "pnr/gui.tcl"]
    print(f"$ ETAPA={etapa} {' '.join(cmd)}")
    print("   (cierra la ventana para regresar a la terminal)")
    return subprocess.call(cmd, cwd=LAB, env=entorno(run, util, ETAPA=etapa))


def cmd_capturas():
    run = run_dir(UTIL_BASE)
    print(f"== Capturas de cada etapa ({run}/ -> {CAPTURAS}/) ==")
    for e in ETAPAS[:5]:
        if not etapa_al_dia(LAB / run, e):
            if not corre_etapa("5_route", run, UTIL_BASE):
                return 1
            break
    (LAB / CAPTURAS).mkdir(parents=True, exist_ok=True)
    for f in FOTOS:
        (LAB / CAPTURAS / f"{f}.png").unlink(missing_ok=True)
    log = ""
    for f in FOTOS:
        env = entorno(run, UTIL_BASE, SALIDA=CAPTURAS, FOTO=f, QT_QPA_PLATFORM="offscreen")
        if f == FOTOS[0]:
            print(f"$ FOTO=<etapa> QT_QPA_PLATFORM=offscreen openroad -no_init -no_splash -exit pnr/capturas.tcl   (x{len(FOTOS)})")
        rc, out, err = correr(["openroad", "-no_init", "-no_splash", "-exit", "pnr/capturas.tcl"],
                              env=env, timeout=300, mostrar=False)
        log += out + err
    (LAB / run / "capturas.log").write_text(log)
    faltan = [f for f in FOTOS if not (LAB / CAPTURAS / f"{f}.png").exists()]
    for f in FOTOS:
        print(f"  {AV if f in faltan else OK} {CAPTURAS}/{f}.png")
    if faltan:
        print(f"{R}== Faltan capturas: lee {run}/capturas.log =={N}")
        return 1
    print(f"{V}== Listo: ábrelas con  eog {CAPTURAS}/1_floorplan.png &  (flechas para pasar) =={N}")
    return 0


def corre_util(util, base="build", mostrar=True):
    """Floorplan a routing con otra utilización. Regresa (etapa_que_falló | None, datos)."""
    run = run_dir(util, base)
    for e in ETAPAS[:5]:
        if etapa_al_dia(LAB / run, e):
            continue
        if not corre_etapa(e, run, util, mostrar):
            return e, None
    fp, pl, rt = lee_json(run, "1_floorplan"), lee_json(run, "3_place"), lee_json(run, "5_route")
    return None, {"core": fp.get("core_um2"), "filas": fp.get("filas"),
                  "util_real": pl.get("util_real"), "uso_grt": rt.get("uso_grt"),
                  "drc_inicial": rt.get("drc_inicial"), "drc": rt.get("drc"), "cable": rt.get("cable_um")}


def cmd_util():
    util = util_arg()
    print(f"== Experimento: utilización {util} % · {run_dir(util)}/ ==")
    fallo, d = corre_util(util)
    if fallo:
        print(f"{A}== Con {util} % se rompió en la etapa {fallo}: anótalo en tu tabla =={N}")
        return 0
    print(f"   core {d['core']:.2f} µm² · {d['filas']} filas · utilización real {d['util_real']:.1f} % · "
          f"routing global {d['uso_grt']} % · cable {d['cable']} µm · DRC final {d['drc']}")
    print(f"{V}== Anota el renglón de {util} % en {TABLA} =={N}")
    return 0


# ---------------------------------------------------------------------
#  Respuestas (parte A) · R1-R3 se recalculan con TU corrida
# ---------------------------------------------------------------------
PREGUNTAS = {
    "R1": ("numero", None, "make floorplan imprime 'filas:'"),
    "R2": ("numero", None, "make place imprime 'tapcells:' (los endcaps van aparte)"),
    "R3": ("numero", None, "make cts imprime 'buffers de reloj que agregó CTS'"),
    "R4": ("letra", "b1de748f33ee971c", "compara el hold que imprime make cts antes y después del árbol"),
    "R5": ("letra", "583f98290a7b8117", "make util UTIL=85: ¿en qué etapa se detuvo y qué dice el ERROR?"),
}


def normaliza(tipo, texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    if tipo == "letra":
        m = re.fullmatch(r"\W*([a-d])\W*", t)
        return m.group(1) if m else t.strip()
    m = re.search(r"\d+", t)
    return str(int(m.group(0))) if m else ""


def huella(clave, valor):
    return hashlib.sha256(f"lab05:{clave}:{valor}".encode()).hexdigest()[:16]


def esperado_corrida(run, mostrar=False):
    """R1-R3 a partir de una corrida al 35 % (la corre si falta)."""
    if not etapa_al_dia(LAB / run, "4_cts"):
        if not corre_etapa("4_cts", run, UTIL_BASE, mostrar):
            return {}
    return {"R1": str(lee_json(run, "1_floorplan").get("filas")),
            "R2": str(lee_json(run, "3_place").get("tapcells")),
            "R3": str(lee_json(run, "4_cts").get("buffers_reloj"))}


def respuestas_datos(run=None, mostrar=False):
    texto = (LAB / "respuestas.txt").read_text(encoding="utf-8")
    resp = dict(re.findall(r"^(R\d):[ \t]*(.*)$", texto, re.M))
    esperado = esperado_corrida(run or run_dir(UTIL_BASE), mostrar)
    res = []
    for k, (tipo, h, pista) in PREGUNTAS.items():
        r = resp.get(k, "").strip()
        n = normaliza(tipo, r)
        ok = bool(r) and (n == esperado.get(k) if h is None else huella(k, n) == h)
        res.append((k, r, ok, pista))
    return res


def cmd_respuestas():
    print("== Respuestas (respuestas.txt) ==")
    datos = respuestas_datos(mostrar=True)
    for k, r, ok, pista in datos:
        if ok:
            print(f"  {OK} {k}: {r}")
        elif not r:
            print(f"  {AV} {k}: (vacía)\n         pista: {pista}")
        else:
            print(f"  {MAL} {k}: {r}\n         pista: {pista}")
    print(f"== {sum(1 for d in datos if d[2])}/{len(datos)} ==")
    return 0


# ---------------------------------------------------------------------
#  Tabla de utilización (parte A.6) · se recalcula con TU netlist
# ---------------------------------------------------------------------
def numero(texto):
    t = texto.strip().replace(",", ".").replace("µm²", "").replace("um2", "").replace("%", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


COLS_T = ["core", "filas", "util_real", "uso_grt", "cable", "drc"]
TOL = {"core": 0.01, "filas": 0, "util_real": 0.15, "uso_grt": 0.01, "cable": 0.5, "drc": 0}


def tabla_datos(base="build", mostrar=False):
    texto = (LAB / TABLA).read_text(encoding="utf-8")
    filas = {}
    for u, resto in re.findall(r"^\|\s*(\d+)\s*\|(.*)\|\s*$", texto, re.M):
        filas[int(u)] = [c.strip() for c in resto.split("|")]
    res = []
    for u in UTILS_TABLA:
        et = f"Tabla {u} %"
        if u not in filas:
            res.append((False, f"{et}: no encuentro el renglón", f"no borres la línea | {u} | de {TABLA}"))
            continue
        fallo, d = corre_util(u, base, mostrar)
        if fallo:
            # si la corrida se rompe, el alumno escribe la etapa donde se rompió
            txt = " ".join(filas[u]).lower()
            ok = fallo.split("_", 1)[1] in txt
            res.append((ok, f"{et}: se rompe en {fallo.split('_', 1)[1]}" if ok
                        else f"{et}: con tu netlist esta corrida se rompe en una etapa",
                        f"make util UTIL={u} dice en qué etapa: escríbela en el renglón"))
            continue
        v = [numero(x) for x in filas[u][:len(COLS_T)]]
        if len(v) < len(COLS_T) or None in v:
            res.append((False, f"{et}: falta llenar algún número", f"make util UTIL={u}"))
            continue
        malos = [k for k, x in zip(COLS_T, v) if d[k] is None or abs(x - d[k]) > TOL[k] + 1e-9]
        if malos:
            res.append((False, f"{et}: no cuadra {', '.join(malos)} con tu corrida", f"make util UTIL={u}"))
        else:
            res.append((True, f"{et}: core {v[0]} µm², {int(v[1])} filas, cable {v[4]} µm, DRC {int(v[5])}", ""))
    obs = texto.split("## Qué se rompió primero", 1)[-1] if "## Qué se rompió primero" in texto else ""
    obs = re.sub(r"<!--.*?-->", "", obs, flags=re.S).strip()
    res.append((len(obs) >= 40, "Tabla: escribiste qué se rompió primero",
                f"2 o 3 renglones en tus palabras bajo '## Qué se rompió primero' de {TABLA}"))
    return res


def cmd_tabla():
    print(f"== Tabla de utilización ({TABLA}) · se recalcula con TU netlist ==")
    datos = tabla_datos(mostrar=False)
    for bien, msg, pista in datos:
        print(f"  {OK if bien else MAL} {msg}" + ("" if bien or not pista else f"\n         -> {pista}"))
    print(f"== {sum(1 for d in datos if d[0])}/{len(datos)} ==")
    return 0


# ---------------------------------------------------------------------
#  LibreLane (parte B)
# ---------------------------------------------------------------------
CLAVES_LL = {
    "design__instance__count": "celdas",
    "design__die__area": "die_um2",
    "design__core__area": "core_um2",
    "route__drc_errors": "drc_ruteo",
    "magic__drc_error__count": "drc_magic",
    "klayout__drc_error__count": "drc_klayout",
    "design__lvs_error__count": "lvs",
    "timing__setup__ws": "wns_ns",
    "timing__hold__ws": "hold_ns",
}


def config_datos():
    """[(bien, msg, pista)] del config.json del alumno."""
    try:
        cfg = json.loads((LAB / CONFIG).read_text(encoding="utf-8"))
    except ValueError as e:
        return [(False, f"{CONFIG} no es JSON válido: {e}", "revisa comas y comillas (la última línea no lleva coma)")], None
    res = []
    esperado = {"DESIGN_NAME": "semaforo", "CLOCK_PORT": "clk"}
    for k, v in esperado.items():
        res.append((cfg.get(k) == v, f"config.json: {k} = {cfg.get(k)!r}", "el nombre exacto del módulo/puerto en tu RTL"))
    vf = cfg.get("VERILOG_FILES")
    vf = [vf] if isinstance(vf, str) else (vf or [])
    rtl_ok = any(isinstance(x, str) and x.startswith("dir::") and x.endswith("rtl/semaphore.v") for x in vf)
    res.append((rtl_ok, "config.json: VERILOG_FILES apunta a tu RTL con dir:: (ruta relativa)",
                "\"dir::../../../common/rtl/semaphore/rtl/semaphore.v\""))
    if rtl_ok:
        rel = next(x for x in vf if x.endswith("rtl/semaphore.v"))[5:]
        res.append(((LAB / "librelane" / rel).resolve() == (LAB / RTL).resolve(),
                    "config.json: esa ruta existe", "cuenta los ../ desde la carpeta librelane/"))
    res.append((cfg.get("CLOCK_PERIOD") in (20, 20.0), f"config.json: CLOCK_PERIOD = {cfg.get('CLOCK_PERIOD')!r}",
                "el mismo periodo del SDC, como número (sin comillas)"))
    u = cfg.get("FP_CORE_UTIL")
    res.append((isinstance(u, (int, float)) and 5 <= u <= 95, f"config.json: FP_CORE_UTIL = {u!r}",
                "un número (sin comillas), como el de tu parte A"))
    return res, cfg


def ultimo_run():
    runs = sorted((LAB / "librelane/runs").glob("*/final/metrics.json"), key=lambda p: p.stat().st_mtime)
    return runs[-1].parent.parent if runs else None


def cmd_librelane():
    print(f"== LibreLane (flujo Classic) con {CONFIG} ==")
    datos, cfg = config_datos()
    malos = [d for d in datos if not d[0]]
    for bien, msg, pista in datos:
        print(f"  {OK if bien else MAL} {msg}" + ("" if bien else f"\n         -> {pista}"))
    if malos:
        print(f"{R}== Arregla {CONFIG} antes de correr LibreLane =={N}")
        return 1
    p = pdk()
    cmd = ["librelane", "--manual-pdk", "--pdk-root", p["PDK_ROOT"], "--pdk", p.get("PDK", "sky130A"),
           "--scl", p.get("STD_CELL_LIBRARY", "sky130_fd_sc_hd"), "--run-tag", "lab05", "--overwrite", CONFIG]
    print(f"$ {' '.join(cmd)}")
    print("   (tarda unos minutos; el avance sale abajo. Los reportes quedan en librelane/runs/lab05/)")
    t0 = time.time()
    rc = subprocess.call(cmd, cwd=LAB)
    print(f"   ({(time.time() - t0) / 60:.1f} min)")
    return cmd_librelane_resumen() if rc == 0 else (print(f"{R}== LibreLane falló (rc={rc}): lee el error de arriba =={N}") or 1)


def cmd_librelane_resumen():
    run = ultimo_run()
    if run is None:
        print(f"{R}== No hay ningún run terminado en librelane/runs/: corre  make librelane =={N}")
        return 1
    m = json.loads((run / "final/metrics.json").read_text())
    res = {"run": str(run.relative_to(LAB))}
    res.update({v: m.get(k) for k, v in CLAVES_LL.items()})
    # lógicas = celdas estándar menos las tapcells (LibreLane cuenta las taps como stdcell)
    try:
        res["celdas_logicas"] = m["design__instance__count__stdcell"] - m.get("design__instance__count__class:tap_cell", 0)
        res["area_logica_um2"] = round(m["design__instance__area__stdcell"]
                                       - m.get("design__instance__area__class:tap_cell", 0), 4)
    except (KeyError, TypeError):
        res["celdas_logicas"] = res["area_logica_um2"] = None
    for k in ("wns_ns", "hold_ns"):
        if isinstance(res.get(k), float):
            res[k] = round(res[k], 3)
    orden = ["run", "celdas_logicas", "area_logica_um2", "die_um2", "drc_ruteo", "wns_ns"]
    res = {k: res[k] for k in orden + [k for k in res if k not in orden]}
    (LAB / METRICAS_LL).write_text(json.dumps(res, indent=2) + "\n")
    gds_ll = next(iter((run / "final/gds").glob("*.gds")), None)
    print(f"   run: {res['run']}   GDS: {gds_ll.relative_to(LAB) if gds_ll else '(no encontré el GDS)'}")
    for k, v in res.items():
        if k != "run":
            print(f"   {k:16} {v}")
    print(f"{V}== Copiado a {METRICAS_LL}: úsalo para {COMPARA} (ábrelo con  make klayout GDS=librelane) =={N}")
    return 0


def cmd_klayout():
    p = pdk()
    cual = (os.environ.get("GDS") or "manual").strip()
    if cual == "librelane":
        run = ultimo_run()
        g = next(iter((run / "final/gds").glob("*.gds")), None) if run else None
    else:
        g = LAB / run_dir(UTIL_BASE) / "semaforo.gds"
    if not g or not g.exists():
        print(f"{R}== No hay GDS {cual}: corre antes  " + ("make librelane" if cual == "librelane" else "make gds") + f" =={N}")
        return 1
    cmd = ["klayout", "-nn", p["KLAYOUT_LYT"], "-l", p["KLAYOUT_LYP"], str(g.relative_to(LAB))]
    # Mismo entorno que 'sak-pdk sky130A': si el contenedor arrancó con otro PDK (IHP),
    # KLayout carga sus librerías y macros en lugar de las de sky130.
    pdk_dir = Path(p["PDK_ROOT"]) / p.get("PDK", "sky130A")
    env = dict(os.environ, PDK_ROOT=p["PDK_ROOT"], PDK=pdk_dir.name, PDKPATH=str(pdk_dir),
               STD_CELL_LIBRARY="sky130_fd_sc_hd",
               KLAYOUT_PATH=f"{Path.home() / '.klayout'}:{pdk_dir / 'libs.tech' / 'klayout'}")
    print(f"$ KLAYOUT_PATH=... {' '.join(cmd)}")
    return subprocess.call(cmd, cwd=LAB, env=env)


# ---------------------------------------------------------------------
#  Comparación A contra B
# ---------------------------------------------------------------------
COLS = ["celdas_logicas", "area_logica_um2", "die_um2", "drc", "wns_ns"]


def compara_datos(run=None, mostrar=False):
    texto = (LAB / COMPARA).read_text(encoding="utf-8")
    filas = {}
    for nombre, resto in re.findall(r"^\|\s*(A|B)\b[^|]*\|(.*)\|\s*$", texto, re.M):
        filas[nombre] = [numero(c) for c in resto.split("|")]
    res = []
    run = run or run_dir(UTIL_BASE)
    if not etapa_al_dia(LAB / run, "6_salidas") and not corre_etapa("6_salidas", run, UTIL_BASE, mostrar):
        return [(False, "Comparación: tu corrida al 35 % falló", "make salidas")]
    s, r = lee_json(run, "6_salidas"), lee_json(run, "5_route")
    a = {c: s.get(c) for c in COLS}
    a["drc"] = r.get("drc")
    tol = {"celdas_logicas": 0, "area_logica_um2": 0.01, "die_um2": 0.01, "drc": 0, "wns_ns": 0.01}
    for fila, ref, pista in (("A", a, "make salidas imprime estos números (y make route el DRC)"),):
        v = filas.get(fila)
        if not v or len(v) < 5 or None in v[:5]:
            res.append((False, f"Comparación {fila}: falta llenar", pista))
            continue
        malos = [c for c, x in zip(COLS, v) if ref[c] is None or abs(x - ref[c]) > tol[c] + 1e-9]
        res.append((not malos, "Comparación A (OpenROAD a mano): " + ("cuadra con tu corrida" if not malos else f"no cuadra {', '.join(malos)}"), pista))
    try:
        m = json.loads((LAB / METRICAS_LL).read_text())
    except (OSError, ValueError):
        m = None
    if m is None:
        res.append((False, f"Comparación B: falta {METRICAS_LL}", "make librelane (o make librelane-resumen si ya terminó)"))
    else:
        b = {c: m.get(c) for c in COLS}
        b["drc"] = m.get("drc_ruteo")
        v = filas.get("B")
        if not v or len(v) < 5 or None in v[:5]:
            res.append((False, "Comparación B: falta llenar", f"copia los números de {METRICAS_LL}"))
        else:
            malos = [c for c, x in zip(COLS, v) if b[c] is None or abs(x - float(b[c])) > tol[c] + 1e-9]
            res.append((not malos, "Comparación B (LibreLane): " + ("cuadra con tu run" if not malos else f"no cuadra {', '.join(malos)}"),
                        f"copia los números de {METRICAS_LL}"))
        limpio = all(m.get(k) == 0 for k in ("drc_ruteo", "drc_magic", "drc_klayout", "lvs") if m.get(k) is not None)
        res.append((limpio, "LibreLane terminó limpio (DRC y LVS en 0)", "lee librelane/runs/lab05/ y pregunta"))
    obs = texto.split("## Qué cambia", 1)[-1] if "## Qué cambia" in texto else ""
    obs = re.sub(r"<!--.*?-->", "", obs, flags=re.S).strip()
    res.append((len(obs) >= 40, "Comparación: escribiste qué cambia", f"2 o 3 renglones bajo '## Qué cambia' de {COMPARA}"))
    return res


def cmd_comparacion():
    print(f"== Comparación A contra B ({COMPARA}) ==")
    datos = compara_datos(mostrar=True)
    for bien, msg, pista in datos:
        print(f"  {OK if bien else MAL} {msg}" + ("" if bien or not pista else f"\n         -> {pista}"))
    print(f"== {sum(1 for d in datos if d[0])}/{len(datos)} ==")
    return 0


# ---------------------------------------------------------------------
#  check y entrega
# ---------------------------------------------------------------------
def cmd_check():
    def ver(nombre, cmd, obligatorio=True):
        if shutil.which(cmd[0]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            v = [l for l in (r.stdout + r.stderr).strip().splitlines() if l.strip()]
            print(f"  {OK} {nombre:10} {v[0][:70] if v else ''}")
        else:
            print(f"  {MAL if obligatorio else AV} {nombre:10} no está" + ("" if obligatorio else " (opcional)"))
    ver("openroad", ["openroad", "-version"])
    ver("magic", ["magic", "--version"])
    ver("klayout", ["klayout", "-v"])
    ver("librelane", ["librelane", "--version"])
    ver("yosys", ["yosys", "-V"])
    p = pdk()
    for v in ("TECHLEF", "CELLLEF", "LIB_TT", "CELLGDS", "MAGICRC", "KLAYOUT_LYP", "RCX_RULES"):
        ruta = p.get(v, "")
        print(f"  {OK if ruta and Path(ruta).exists() else MAL} {v:12} {ruta}")
    tiene = re.search(r"input\s+(wire\s+)?ped_req", (LAB / RTL).read_text(encoding="utf-8"))
    print(f"  {OK if tiene else MAL} tu RTL tiene ped_req (lab02)")
    sdc = (LAB / SDC).read_text(encoding="utf-8")
    con_delay = re.search(r"^\s*set_input_delay.*ped_req", sdc, re.M)
    print(f"  {OK if con_delay else MAL} tu SDC tiene el set_input_delay de ped_req (lab02)")
    nl = LAB / NETLIST
    print(f"  {OK if nl.exists() else AV} netlist del lab04 " + ("" if nl.exists() else "(falta: make netlist lo genera)"))
    _, rama = git("branch", "--show-current")
    print(f"  {OK if rama.startswith('alumno/') else AV} rama       {rama}")
    return 0


fallas = 0


def rep(bien, msg, pista=""):
    global fallas
    if bien:
        print(f"  {OK} {msg}")
    else:
        fallas += 1
        print(f"  {MAL} {msg}" + (f"\n         -> {pista}" if pista else ""))


def cmd_entrega():
    print("== Entrega lab05 ==")
    t0 = time.time()
    rtl = (LAB / RTL).read_text(encoding="utf-8")
    rep(bool(re.search(r"input\s+(wire\s+)?ped_req", rtl)), "Tu RTL tiene ped_req (lab02)",
        "git pull upstream main desde tu rama y revisa el lab02")
    for f, h in HUELLAS.items():
        rep(sha(f) == h, f"{f} sin cambios", f"regrésalo al original:  git restore --source=upstream/main {f}")

    base = "build/revision"
    shutil.rmtree(LAB / base, ignore_errors=True)
    run = run_dir(UTIL_BASE, base)
    print(f"  ... place & route completo de tu netlist al {UTIL_BASE} % ({run}/)")
    rep(asegura_netlist(mostrar=False), "Netlist del lab04 generado con tu RTL", f"cd {LAB04} && make netlist")
    ok = all(corre_etapa(e, run, UTIL_BASE, mostrar=False) for e in ETAPAS)
    rep(ok, "Place & route por etapas: las 6 etapas terminan", f"make salidas y lee el log en build/u{UTIL_BASE}/")
    if ok:
        rt = lee_json(run, "5_route")
        rep(rt.get("drc") == 0, f"DRC del routing: {rt.get('drc')} violaciones", "make route y lee build/u35/route_drc.rpt")
        g, drc = gds(run, mostrar=False)
        rep(g, "GDS de la parte A (Magic)", "make gds")
        rep(drc == 0, f"DRC de Magic sobre tu GDS: {drc}", "make gds y lee build/u35/magic.log")
        s = lee_json(run, "6_salidas")
        rep(s.get("wns_ns", -1) >= 0 and s.get("hold_ns", -1) >= 0,
            f"Timing con parásitos reales: setup {s.get('wns_ns', 0):.3f} ns · hold {s.get('hold_ns', 0):.3f} ns",
            "make salidas")

    datos = respuestas_datos(run)
    bien = sum(1 for d in datos if d[2])
    rep(bien == len(datos), f"Respuestas: {bien}/{len(datos)}", "corre  make respuestas")

    print("  ... recalculando tu tabla de utilización (make tabla muestra el detalle)")
    for b, msg, pista in tabla_datos(base=base):
        rep(b, msg, pista)

    datos, _ = config_datos()
    for b, msg, pista in datos:
        rep(b, msg, pista)
    for b, msg, pista in compara_datos(run):
        rep(b, msg, pista)
    for f in FOTOS:
        p = LAB / CAPTURAS / f"{f}.png"
        rep(p.exists() and p.read_bytes()[:4] == b"\x89PNG", f"Captura {f}.png", "make capturas")

    _, rama = git("branch", "--show-current")
    rep(rama.startswith("alumno/"), f"Rama: {rama}", "git switch alumno/<tu-nombre>")
    for f in ("respuestas.txt", TABLA, COMPARA, CONFIG, METRICAS_LL, CAPTURAS):
        rc, _ = git("ls-files", "--error-unmatch", f)
        _, cambios = git("status", "--porcelain", "--", f)
        rep(rc == 0 and not cambios, f"{f} con commit", f"git add {f} && git commit")
    _, comun = git("status", "--porcelain", "--", "../../common")
    rep(not comun, "../../common sin cambios pendientes", "todo se recalcula con el RTL y el SDC del commit")
    rc, _ = git("rev-parse", "-q", "--verify", "@{u}")
    if rc == 0:
        _, pend = git("rev-list", "--count", "@{u}..HEAD")
        rep(pend == "0", "Todo subido a GitHub", "git push")
    else:
        rep(False, "Tu rama no está en GitHub", "git push -u origin $(git branch --show-current)")

    print(f"   ({time.time() - t0:.0f} s)")
    print(f"== {'LISTO para entregar' if fallas == 0 else f'{fallas} punto(s) por corregir'} ==")
    return 1 if fallas else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    acciones = {
        "check": cmd_check, "netlist": cmd_netlist, "gds": cmd_gds, "pnr": cmd_pnr, "gui": cmd_gui,
        "capturas": cmd_capturas, "util": cmd_util, "respuestas": cmd_respuestas, "tabla": cmd_tabla,
        "librelane": cmd_librelane, "librelane-resumen": cmd_librelane_resumen, "klayout": cmd_klayout,
        "comparacion": cmd_comparacion, "entrega": cmd_entrega,
    }
    for nombre in ("floorplan", "pdn", "place", "cts", "route", "salidas"):
        acciones[nombre] = (lambda n: lambda: cmd_etapa(n))(nombre)
    if len(a) != 1 or a[0] not in acciones:
        print(f"uso: {sys.argv[0]} {{{'|'.join(acciones)}}}")
        sys.exit(2)
    sys.exit(acciones[a[0]]())
