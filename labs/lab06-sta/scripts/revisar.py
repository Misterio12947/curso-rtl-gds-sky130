#!/usr/bin/env python3
"""
revisar.py · Herramientas y revisores del lab06 (STA y signoff · Cajeta)

Se usa a través del Makefile, desde labs/lab06-sta:
    make check        herramientas, PDK, salidas del lab05 y rama
    make entradas     trae (o regenera) el netlist ruteado y el SPEF del lab05
    make sta          STA con tu netlist y tu SPEF (CORNER=tt PERIODO=20 PARASITOS=spef)
    make guardado     paso 0: ¿tu SDC está en un commit?
    make signoff      lee el run de LibreLane del lab05 -> entrega/signoff_librelane.json
    make respuestas | tabla | checklist | entrega

Cada objetivo imprime el comando real que corre: cópialo y pruébalo a mano.
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent          # labs/lab06-sta

# Rutas relativas a la carpeta del lab: así se imprimen y así se corren.
RTL = "../../common/rtl/semaphore/rtl/semaphore.v"
SDC = "../../common/sdc/semaforo.sdc"
LAB05 = "../lab05-pnr"
RUN05 = "build/u35"                                   # relativo al lab05
UTIL05 = 35
TABLA = "entrega/tabla_corners.md"
CHECKLIST = "entrega/checklist_signoff.md"
SIGNOFF = "entrega/signoff_librelane.json"
CORNERS = {"tt": "LIB_TT", "ss": "LIB_SS", "ff": "LIB_FF"}
NOMBRE_LIB = {"tt": "tt_025C_1v80", "ss": "ss_100C_1v60", "ff": "ff_n40C_1v95"}
IO_FRACCION = 0.2                                     # el I/O delay es el 20 % del periodo

HUELLAS = {
    "sta/sta.tcl": "34259d1b88fc4122a0fcdbffd0d8b8bb579eedbbe25197c68db11c37b124e343",
}

V, R, A, N = "\033[32m", "\033[31m", "\033[33m", "\033[0m"
if not sys.stdout.isatty():
    V = R = A = N = ""
OK, MAL, AV = f"{V}[ OK ]{N}", f"{R}[MAL ]{N}", f"{A}[ ?? ]{N}"


def correr(cmd, cwd=LAB, mostrar=True, timeout=600, env=None):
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
    return _PDK


# ---------------------------------------------------------------------
#  Las entradas vienen del lab05 (no se copian: se usan ahí mismo)
# ---------------------------------------------------------------------
_L5 = None


def lab05():
    """El revisar.py del lab05 como módulo: sabe correr y fechar sus etapas."""
    global _L5
    if _L5 is None:
        spec = importlib.util.spec_from_file_location("lab05", LAB / LAB05 / "scripts/revisar.py")
        _L5 = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_L5)
    return _L5


def rutas05(run=RUN05):
    return {"netlist": f"{LAB05}/{run}/semaforo_pnr.v", "spef": f"{LAB05}/{run}/semaforo.spef"}


def asegura_entradas(run=RUN05, mostrar=True):
    """Netlist ruteado + SPEF del lab05; si faltan o están viejos, corre el lab05."""
    l5 = lab05()
    r = rutas05(run)
    al_dia = l5.etapa_al_dia(LAB / LAB05 / run, "6_salidas")
    if al_dia and all((LAB / f).exists() for f in r.values()):
        return True
    if mostrar:
        print(f"{A}   (faltan las salidas del lab05 o tu RTL/SDC cambió: corro el place & route del lab05, ~25 s){N}")
        print(f"$ cd {LAB05} && make salidas" + (f"   (en {run}/)" if run != RUN05 else ""))
    ok = l5.corre_etapa("6_salidas", Path(run), UTIL05, mostrar)
    if not ok or not all((LAB / f).exists() for f in r.values()):
        print(f"{R}== No pude generar las salidas del lab05: cd {LAB05} && make salidas =={N}")
        return False
    return True


def cmd_entradas():
    print("== Entradas del STA (las dejó el lab05) ==")
    if not asegura_entradas():
        return 1
    r = rutas05()
    txt = (LAB / r["netlist"]).read_text()
    n = len(re.findall(r"^\s*sky130_fd_sc_hd__\w+\s+\S+\s*\(", txt, re.M))
    print(f"   netlist ruteado: {r['netlist']}  ({n} celdas, con los buffers del PnR)")
    print(f"   SPEF:            {r['spef']}  ({(LAB / r['spef']).stat().st_size // 1024} KB)")
    print(f"   SDC:             {SDC}")
    print(f"{V}== Listo: sigue con  make sta =={N}")
    return 0


# ---------------------------------------------------------------------
#  La copia del SDC con otro periodo (tu SDC no se toca)
# ---------------------------------------------------------------------
RE_PER = re.compile(r"^(\s*set\s+CLK_PERIOD\s+)([\d.]+)", re.M)
RE_IO = re.compile(r"^(\s*set\s+IO_DELAY\s+)([\d.]+)", re.M)


def fmt(x):
    return f"{x:.3f}".rstrip("0").rstrip(".")


def sdc_copia(periodo, base="build"):
    """build/sdc/semaforo_T<periodo>.sdc: tu SDC con CLK_PERIOD = periodo e IO_DELAY = 20 %."""
    txt = (LAB / SDC).read_text(encoding="utf-8")
    if not RE_PER.search(txt) or not RE_IO.search(txt):
        return None
    txt = RE_PER.sub(lambda m: m.group(1) + fmt(periodo), txt, count=1)
    txt = RE_IO.sub(lambda m: m.group(1) + fmt(periodo * IO_FRACCION), txt, count=1)
    d = LAB / base / "sdc"
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"semaforo_T{fmt(periodo)}.sdc"
    f.write_text(f"# COPIA generada por make sta (tu SDC no se toca): periodo {fmt(periodo)} ns,"
                 f" I/O {fmt(periodo * IO_FRACCION)} ns\n" + txt, encoding="utf-8")
    return f.relative_to(LAB)


def periodo_sdc():
    m = RE_PER.search((LAB / SDC).read_text(encoding="utf-8"))
    return float(m.group(2)) if m else None


def periodo_arg():
    v = (os.environ.get("PERIODO") or "").strip()
    if not v:
        return periodo_sdc() or 20.0
    try:
        p = float(v)
    except ValueError:
        p = -1
    if not 0.2 <= p <= 100:
        print(f"{R}PERIODO={v} no sirve: un número de ns entre 0.2 y 100, sin espacios (PERIODO=10){N}")
        sys.exit(2)
    return p


def corner_arg():
    c = (os.environ.get("CORNER") or "tt").strip().lower()
    if c not in CORNERS:
        print(f"{R}CORNER={c} no existe: usa tt, ss o ff (en minúsculas){N}")
        sys.exit(2)
    return c


def parasitos_arg():
    v = (os.environ.get("PARASITOS") or "spef").strip().lower()
    if v not in ("spef", "no"):
        print(f"{R}PARASITOS={v}: usa spef o no{N}")
        sys.exit(2)
    return v == "spef"


# ---------------------------------------------------------------------
#  Una corrida de STA
# ---------------------------------------------------------------------
def sta(corner, periodo, spef=True, run05=RUN05, base="build", revision=False, mostrar=True):
    """Corre sta/sta.tcl. Regresa (ok, resumen, carpeta)."""
    p = pdk()
    copia = sdc_copia(periodo, base)
    if copia is None:
        if mostrar:
            print(f"{R}== Tu SDC no tiene  set CLK_PERIOD <n>  y  set IO_DELAY <n>: regrésalo al del curso =={N}")
        return False, {}, None
    r = rutas05(run05)
    nombre = f"{corner}_T{fmt(periodo)}" + ("" if spef else "_sinspef")
    out = Path(base) / "sta" / nombre
    (LAB / out).mkdir(parents=True, exist_ok=True)
    for f in ("resumen.json", "tmin.json"):
        (LAB / out / f).unlink(missing_ok=True)
    env = dict(os.environ)
    env.update(p)
    env.update({"LIB": p[CORNERS[corner]], "NETLIST": r["netlist"], "SDC": str(copia),
                "SPEF": r["spef"] if spef else "", "OUT": str(out), "REVISION": "1" if revision else "0"})
    herramienta = "sta" if shutil.which("sta") else "openroad"
    cmd = [herramienta, "-no_init", "-no_splash", "-exit", "sta/sta.tcl"]
    if mostrar:
        print(f"$ LIB=<{NOMBRE_LIB[corner]}.lib> SDC={copia} SPEF={'<spef del lab05>' if spef else '(ninguno)'} "
              f"OUT={out} {' '.join(cmd)}")
    t0 = time.time()
    rc, so, se = correr(cmd, env=env, mostrar=False)
    (LAB / out / "sta.log").write_text(so + se)
    try:
        res = json.loads((LAB / out / "resumen.json").read_text())
    except (OSError, ValueError):
        res = {}
    if revision:
        try:
            res.update({k + "_min": v for k, v in json.loads((LAB / out / "tmin.json").read_text()).items()})
        except (OSError, ValueError):
            pass
    ok = rc == 0 and isinstance(res.get("setup_ns"), (int, float))
    if mostrar and not ok:
        errores = [l for l in (so + se).splitlines() if "Error" in l or "ERROR" in l]
        print("\n".join(errores[-6:]))
        print(f"{R}== El STA falló: lee {out}/sta.log =={N}")
    if mostrar and ok:
        print(f"   ({time.time() - t0:.1f} s · reportes en {out}/)")
    return ok, res, out


TIPOS = {"in-reg": "entrada -> registro", "reg-reg": "registro -> registro",
         "reg-out": "registro -> salida", "in-out": "entrada -> salida"}


def cmd_sta():
    corner, periodo, spef = corner_arg(), periodo_arg(), parasitos_arg()
    print(f"== STA · corner {corner} ({NOMBRE_LIB[corner]}) · periodo {fmt(periodo)} ns "
          f"({1000 / periodo:.1f} MHz) · {'con SPEF' if spef else 'SIN parásitos'} ==")
    if not asegura_entradas():
        return 1
    ok, s, out = sta(corner, periodo, spef)
    if not ok:
        return 1
    print(f"   setup: peor slack {s['setup_ns']:8.3f} ns   TNS {s['tns_ns']:.3f} ns")
    print(f"          ruta: {s['inicio']}  ->  {s['fin']}   ({TIPOS.get(s['tipo'], s['tipo'])})")
    print(f"   hold : peor slack {s['hold_ns']:8.3f} ns   ({s['hold_inicio']}  ->  {s['hold_fin']})")
    viola = s["setup_ns"] < 0 or s["hold_ns"] < 0
    if viola:
        print(f"{R}== VIOLA el timing a {fmt(periodo)} ns: slack negativo =={N}")
    else:
        print(f"{V}== CUMPLE a {fmt(periodo)} ns: los dos slacks son positivos =={N}")
    estimado = periodo - s["setup_ns"]
    if 0 <= s["setup_ns"] <= 0.005:
        print(f"{V}   Slack entre 0 y 0.005: {fmt(periodo)} ns es tu periodo mínimo en {corner} "
              f"(fmax = 1000 / {fmt(periodo)} = {1000 / periodo:.1f} MHz){N}")
    else:
        print(f"   Periodo mínimo estimado = T - WNS = {fmt(periodo)} - ({s['setup_ns']:.3f}) = {estimado:.3f} ns. Pruébalo:")
        print(f"   make sta " + (f"CORNER={corner} " if corner != "tt" else "") + f"PERIODO={estimado:.3f}")
    print(f"   Lee el reporte:  gedit {out}/setup.rpt &    (hold: {out}/hold.rpt)")
    return 0


# ---------------------------------------------------------------------
#  Paso 0 · guardado
# ---------------------------------------------------------------------
def cmd_guardado():
    print("== Paso 0: ¿tu SDC está en un commit? (en la parte 2 se rompe el timing) ==")
    print("$ git status --short ../../common")
    _, cambios = git("status", "--short", "--", "../../common")
    _, rama = git("branch", "--show-current")
    bien = True
    if rama.startswith("alumno/"):
        print(f"  {OK} rama {rama}")
    else:
        bien = False
        print(f"  {MAL} rama {rama}\n         -> git switch alumno/<tu-nombre>")
    per = periodo_sdc()
    if per == 20:
        print(f"  {OK} tu SDC pide 20 ns (set CLK_PERIOD 20.0)")
    else:
        bien = False
        print(f"  {MAL} tu SDC pide {per} ns\n         -> git restore {SDC}  (el periodo se cambia con PERIODO=, no en el archivo)")
    if cambios and per != 20 and "semaforo.sdc" in cambios:
        bien = False                                    # ya se le dijo: git restore
    elif cambios:
        bien = False
        print(f"  {MAL} hay cambios SIN commit:")
        print("\n".join("         " + l for l in cambios.splitlines()))
        print("         -> git add ../../common && git commit -m \"cambios pendientes\"")
    else:
        _, ult = git("log", "--oneline", "-1", "--", SDC)
        print(f"  {OK} nada sin commit en ../../common   (tu SDC: {ult})")
    if bien:
        print(f"{V}== Listo. En la parte 2 el periodo va en una COPIA: make sta PERIODO=10 =={N}")
    return 0 if bien else 1


# ---------------------------------------------------------------------
#  Respuestas
# ---------------------------------------------------------------------
PREGUNTAS = {
    "R1": ("pin", None, "el Startpoint de make sta (tt, 20 ns, con SPEF): primera línea del reporte de setup"),
    "R2": ("pin", None, "el Endpoint del mismo reporte"),
    "R3": ("letra", None, "¿empieza en un puerto (ped_req) o en un flip-flop? ¿termina en un flip-flop o en una salida?"),
    "R4": ("letra", None, "mira el Startpoint y el Endpoint de make sta con tu periodo mínimo (tt)"),
    "R5": ("letra", "42e9820c10f538dd", "mira el Startpoint del hold a 1 ns: ¿es un flip-flop o un puerto?"),
    "R6": ("letra", "0c91909a6b1bbed0", "piensa en cuándo es más lenta una celda y cuándo más rápida"),
}
LETRA_TIPO = {"in-reg": "a", "reg-reg": "b", "reg-out": "c", "in-out": "d"}


def normaliza(tipo, texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower().strip()
    if tipo == "letra":
        m = re.fullmatch(r"\W*([a-d])\W*", t)
        return m.group(1) if m else t
    if tipo == "pin":
        t = t.replace("\\", "").replace('"', "").replace("'", "").replace("`", "")
        t = re.sub(r"\s*\(.*$", "", t).strip()            # quita "(input port clocked by clk)"
        return t
    m = re.search(r"\d+", t)
    return str(int(m.group(0))) if m else ""


def instancia(pin):
    """_52_/CLK -> _52_ ; ped_req -> ped_req"""
    return pin.split("/")[0].replace("\\", "").lower()


def huella(clave, valor):
    return hashlib.sha256(f"lab06:{clave}:{valor}".encode()).hexdigest()[:16]


def esperado(run05=RUN05, base="build", mostrar=False):
    """R1-R4 con la corrida del alumno (tt, 20 ns y periodo mínimo)."""
    if not asegura_entradas(run05, mostrar):
        return {}
    ok, s, _ = sta("tt", 20.0, True, run05, base, revision=True, mostrar=mostrar)
    if not ok:
        return {}
    return {"R1": s["inicio"], "R2": s["fin"], "R3": LETRA_TIPO.get(s["tipo"], "?"),
            "R4": LETRA_TIPO.get(s.get("tipo_min"), "?")}


def respuestas_datos(esp=None, mostrar=False):
    texto = (LAB / "respuestas.txt").read_text(encoding="utf-8")
    resp = dict(re.findall(r"^(R\d):[ \t]*(.*)$", texto, re.M))
    esp = esp if esp is not None else esperado(mostrar=mostrar)
    res = []
    for k, (tipo, h, pista) in PREGUNTAS.items():
        r = resp.get(k, "").strip()
        n = normaliza(tipo, r)
        if h is not None:
            ok = bool(r) and huella(k, n) == h
        elif tipo == "pin":
            e = esp.get(k, "")
            ok = bool(r) and bool(e) and (n == e.lower().replace("\\", "") or n == instancia(e))
        else:
            ok = bool(r) and n == esp.get(k)
        res.append((k, r, ok, pista))
    return res


def cmd_respuestas():
    print("== Respuestas (respuestas.txt) ==")
    datos = respuestas_datos(mostrar=False)
    for k, r, ok, pista in datos:
        if ok:
            print(f"  {OK} {k}: {r}")
        elif not r:
            print(f"  {AV} {k}: (vacía)")
        else:
            print(f"  {MAL} {k}: {r}\n         -> pista: {pista}")
    bien = sum(1 for d in datos if d[2])
    print(f"== {bien}/{len(datos)} correctas ==")
    return 0 if bien == len(datos) else 1


# ---------------------------------------------------------------------
#  Tabla: fmax y slack por corner (se recalcula con TU netlist y TU SPEF)
# ---------------------------------------------------------------------
def numero(texto):
    t = texto.strip().replace(",", ".").replace("−", "-")
    m = re.fullmatch(r"\**\s*(-?\d+(?:\.\d+)?)\s*(?:ns|mhz)?\s*\**", t, re.I)
    return float(m.group(1)) if m else None


TOL = {"setup": 0.005, "hold": 0.005, "tmin": 0.01}


def calcula_corners(run05=RUN05, base="build", mostrar=False):
    """{corner: {setup, hold, tmin}} con el periodo del curso (20 ns) y el SPEF del lab05."""
    res = {}
    for c in CORNERS:
        ok, s, _ = sta(c, 20.0, True, run05, base, revision=True, mostrar=mostrar)
        if ok:
            res[c] = {"setup": s["setup_ns"], "hold": s["hold_ns"], "tmin": s.get("tmin_ns_min"),
                      "tipo_min": s.get("tipo_min"), "fin_min": s.get("fin_min")}
    return res


def tabla_datos(calc=None, mostrar=False):
    texto = (LAB / TABLA).read_text(encoding="utf-8")
    filas = {c.lower(): [x for x in resto.split("|")]
             for c, resto in re.findall(r"^\|\s*(tt|ss|ff)\b[^|]*\|(.*)\|\s*$", texto, re.M | re.I)}
    calc = calc if calc is not None else calcula_corners(mostrar=mostrar)
    res = []
    for c in CORNERS:
        v = filas.get(c)
        e = calc.get(c)
        if e is None:
            res.append((False, f"Tabla {c}: no pude correr tu STA", f"make sta CORNER={c}"))
            continue
        if not v or len(v) < 4:
            res.append((False, f"Tabla {c}: falta el renglón", "no borres los renglones tt, ss y ff"))
            continue
        nums = [numero(x) for x in v[:4]]
        if None in nums:
            res.append((False, f"Tabla {c}: faltan números", "setup, hold, periodo mínimo y fmax, solo números"))
            continue
        setup, hold, tmin, fmax = nums
        malos = []
        if abs(setup - e["setup"]) > TOL["setup"]:
            malos.append(("setup", f"make sta CORNER={c}"))
        if abs(hold - e["hold"]) > TOL["hold"]:
            malos.append(("hold", f"make sta CORNER={c}"))
        if e["tmin"] is None or abs(tmin - e["tmin"]) > TOL["tmin"]:
            pista = "más grande: con ese periodo todavía viola" if e["tmin"] and tmin < e["tmin"] else \
                    "más chico: todavía te sobra slack"
            malos.append(("periodo mínimo", f"{pista} (make sta CORNER={c} PERIODO=<n>, hasta que el slack quede entre 0 y 0.005)"))
        if tmin > 0 and abs(fmax - 1000 / tmin) > max(1.0, 0.005 * fmax):
            malos.append(("fmax", "fmax (MHz) = 1000 / periodo mínimo (ns)"))
        if malos:
            res.append((False, f"Tabla {c}: no cuadra {', '.join(m for m, _ in malos)}", malos[0][1]))
        else:
            res.append((True, f"Tabla {c}: setup {setup:.3f} · hold {hold:.3f} · Tmin {tmin:.3f} ns · {fmax:.1f} MHz", ""))
    obs = re.search(r"##\s*Qué observas\s*\n(.*)", texto, re.S | re.I)
    txt = re.sub(r"<!--.*?-->", "", obs.group(1), flags=re.S).strip() if obs else ""
    res.append((len(txt) >= 40, "Tabla: escribiste qué observas", "dos o tres frases debajo de '## Qué observas'"))
    return res


def cmd_tabla():
    print(f"== Tabla fmax y slack por corner ({TABLA}) · se recalcula con tu netlist y tu SPEF ==")
    if not asegura_entradas():
        return 1
    datos = tabla_datos(mostrar=False)
    for b, msg, pista in datos:
        print(f"  {OK if b else MAL} {msg}" + ("" if b else f"\n         -> {pista}"))
    bien = sum(1 for d in datos if d[0])
    print(f"== {bien}/{len(datos)} ==")
    return 0 if bien == len(datos) else 1


# ---------------------------------------------------------------------
#  Signoff: los reportes de LibreLane del lab05
# ---------------------------------------------------------------------
def ultimo_run():
    runs = sorted((LAB / LAB05 / "librelane/runs").glob("*/final/metrics.json"), key=lambda p: p.stat().st_mtime)
    return runs[-1].parent.parent if runs else None


def primero(m, *claves):
    for k in claves:
        if k in m and m[k] is not None:
            return m[k]
    return None


def por_corner(m, prefijo):
    """{corner: valor} de las claves  <prefijo>__corner:<corner>"""
    return {k.split("__corner:", 1)[1]: v for k, v in m.items()
            if k.startswith(prefijo + "__corner:") and isinstance(v, (int, float))}


def signoff_de(m, run):
    setup, hold = por_corner(m, "timing__setup__ws"), por_corner(m, "timing__hold__ws")
    peor = lambda d: (min(d, key=d.get), d[min(d, key=d.get)]) if d else (None, None)
    cs, vs = peor(setup)
    ch, vh = peor(hold)
    if vs is None:
        vs = primero(m, "timing__setup__ws")
    if vh is None:
        vh = primero(m, "timing__hold__ws")
    r = lambda x: round(x, 3) if isinstance(x, float) else x
    return {
        "run": run,
        "corners": len(setup),
        "setup_ns": r(vs), "setup_corner": cs,
        "hold_ns": r(vh), "hold_corner": ch,
        "setup_vio": primero(m, "timing__setup_vio__count"),
        "hold_vio": primero(m, "timing__hold_vio__count"),
        "max_slew": primero(m, "design__max_slew_violation__count"),
        "max_cap": primero(m, "design__max_cap_violation__count"),
        "max_fanout": primero(m, "design__max_fanout_violation__count"),
        "drc_magic": primero(m, "magic__drc_error__count"),
        "drc_klayout": primero(m, "klayout__drc_error__count"),
        "lvs": primero(m, "design__lvs_error__count"),
        "antenas": primero(m, "route__antenna_violation__count", "antenna__violating__nets"),
    }


def reportes_ll(run):
    """Dónde están los reportes de cada revisión dentro del run (el último de cada paso)."""
    def paso(p):                                  # 9-xxx antes que 10-xxx
        m = re.match(r"(\d+)-", p.relative_to(run).parts[0])
        return int(m.group(1)) if m else 0

    def uno(patron):
        f = sorted(run.glob(patron), key=paso)
        return str(f[-1].relative_to(LAB)) if f else None
    return {
        "STA por corner": uno("*-openroad-stapostpnr/summary.rpt"),
        "DRC de Magic": uno("*-magic-drc/reports/drc.magic.rpt"),
        "DRC de KLayout": uno("*-klayout-drc/reports/drc.klayout.json"),
        "LVS de Netgen": uno("*-netgen-lvs/reports/lvs.netgen.rpt"),
        "Antenas": uno("*-openroad-checkantennas*/reports/antenna_summary.rpt"),
    }


def cmd_signoff():
    print("== Signoff · el run de LibreLane del lab05 ==")
    run = ultimo_run()
    if run is None:
        print(f"{R}== No hay ningún run terminado en {LAB05}/librelane/runs/: cd {LAB05} && make librelane (~5 min) =={N}")
        return 1
    rel = str(run.relative_to(LAB))
    print(f"   run: {rel}   ({rel}/final/metrics.json)")
    m = json.loads((run / "final/metrics.json").read_text())
    s = signoff_de(m, rel)
    (LAB / SIGNOFF).write_text(json.dumps(s, indent=2) + "\n")
    filas = [
        ("Setup, peor corner", f"{s['setup_ns']} ns ({s['setup_corner']}) · {s['corners']} corners"),
        ("Hold, peor corner", f"{s['hold_ns']} ns ({s['hold_corner']})"),
        ("Violaciones setup / hold", f"{s['setup_vio']} / {s['hold_vio']}"),
        ("max slew / cap / fanout", f"{s['max_slew']} / {s['max_cap']} / {s['max_fanout']}"),
        ("DRC de Magic", s["drc_magic"]), ("DRC de KLayout", s["drc_klayout"]),
        ("LVS (Netgen)", s["lvs"]), ("Antenas", s["antenas"]),
    ]
    for k, v in filas:
        print(f"   {k:26} {v}")
    print("   Los reportes, para que los abras:")
    for k, f in reportes_ll(run).items():
        print(f"     {k:16} {f or '(no lo encontré)'}")
    print(f"{V}== Copiado a {SIGNOFF}: con eso llenas {CHECKLIST} =={N}")
    return 0


# ---------------------------------------------------------------------
#  Checklist de signoff
# ---------------------------------------------------------------------
def es_si(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().strip(" *`_")
    return t in ("si", "yes", "ok", "pasa", "x")


def es_no(t):
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower().strip(" *`_")
    return t in ("no", "falla", "no pasa")


def nums(t):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", t.replace(",", "."))]


def checklist_datos(calc=None, mostrar=False):
    """(bien, msg, pista) de entrega/checklist_signoff.md."""
    res = []
    try:
        s = json.loads((LAB / SIGNOFF).read_text())
    except (OSError, ValueError):
        return [(False, f"Checklist: falta {SIGNOFF}", "make signoff (y commit del json)")]
    texto = (LAB / CHECKLIST).read_text(encoding="utf-8")
    filas = {int(n): [x.strip() for x in resto.split("|")]
             for n, resto in re.findall(r"^\|\s*(\d+)\s*\|(.*)\|\s*$", texto, re.M)}
    calc = calc if calc is not None else calcula_corners(mostrar=mostrar)
    ss, ff = calc.get("ss", {}), calc.get("ff", {})
    # (número, qué, valores esperados, ¿pasa?)
    esperado = {
        1: ("Setup en todos los corners de LibreLane", [s["setup_ns"]], (s["setup_ns"] or -1) >= 0),
        2: ("Hold en todos los corners de LibreLane", [s["hold_ns"]], (s["hold_ns"] or -1) >= 0),
        3: ("max slew / cap / fanout", [s["max_slew"], s["max_cap"], s["max_fanout"]],
            not any(s[k] for k in ("max_slew", "max_cap", "max_fanout"))),
        4: ("DRC de Magic", [s["drc_magic"]], s["drc_magic"] == 0),
        5: ("DRC de KLayout", [s["drc_klayout"]], s["drc_klayout"] == 0),
        6: ("LVS (Netgen)", [s["lvs"]], s["lvs"] == 0),
        7: ("Antenas", [s["antenas"]], s["antenas"] == 0),
        8: ("Tu STA: setup en ss y hold en ff a 20 ns", [ss.get("setup"), ff.get("hold")],
            (ss.get("setup") or -1) >= 0 and (ff.get("hold") or -1) >= 0),
    }
    todos = True
    for n, (que, vals, pasa) in esperado.items():
        todos = todos and pasa
        f = filas.get(n)
        if not f or len(f) < 3:
            res.append((False, f"Checklist {n} · {que}: falta el renglón", "no borres los renglones 1 a 8"))
            continue
        valor, marca = f[1], f[2]
        leidos = nums(valor)
        vals_ok = [v for v in vals if v is not None]
        cuadra = len(leidos) >= len(vals_ok) and all(
            any(abs(l - v) <= 0.005 for l in leidos) for v in vals_ok)
        marca_ok = es_si(marca) if pasa else es_no(marca)
        if not cuadra:
            res.append((False, f"Checklist {n} · {que}: el valor no cuadra",
                        "cópialo de make signoff" if n < 8 else "make sta CORNER=ss y make sta CORNER=ff (20 ns)"))
        elif not marca_ok:
            res.append((False, f"Checklist {n} · {que}: ¿pasa o no pasa?", "escribe sí o no en la última columna"))
        else:
            res.append((True, f"Checklist {n} · {que}: {valor} · {marca}", ""))
    m = re.search(r"^\W*listo para fabricar\W*?(s[ií]|no)\b", unicodedata.normalize("NFC", texto), re.I | re.M)
    dec = m.group(1).lower() if m else ""
    ok_dec = bool(m) and ((dec in ("si", "sí")) == todos)
    res.append((ok_dec, f"Checklist: ¿listo para fabricar? {dec or '(sin contestar)'}",
                "sí solo si los 8 renglones pasan" if m else "escribe sí o no después de '¿Listo para fabricar?'"))
    return res


def cmd_checklist():
    print(f"== Checklist de signoff ({CHECKLIST}) ==")
    if not asegura_entradas():
        return 1
    datos = checklist_datos()
    for b, msg, pista in datos:
        print(f"  {OK if b else MAL} {msg}" + ("" if b else f"\n         -> {pista}"))
    bien = sum(1 for d in datos if d[0])
    print(f"== {bien}/{len(datos)} ==")
    return 0 if bien == len(datos) else 1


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
    ver("sta", ["sta", "-version"])
    ver("openroad", ["openroad", "-version"])
    p = pdk()
    for c, v in CORNERS.items():
        ruta = p.get(v, "")
        print(f"  {OK if ruta and Path(ruta).exists() else MAL} {v:8} {ruta}")
    tiene = re.search(r"input\s+(wire\s+)?ped_req", (LAB / RTL).read_text(encoding="utf-8"))
    print(f"  {OK if tiene else MAL} tu RTL tiene ped_req (lab02)")
    sdc = (LAB / SDC).read_text(encoding="utf-8")
    con_delay = re.search(r"^\s*set_input_delay.*ped_req", sdc, re.M)
    print(f"  {OK if con_delay else MAL} tu SDC tiene el set_input_delay de ped_req (lab02)")
    print(f"  {OK if periodo_sdc() == 20 else MAL} tu SDC pide 20 ns")
    r = rutas05()
    al_dia = all((LAB / f).exists() for f in r.values()) and lab05().etapa_al_dia(LAB / LAB05 / RUN05, "6_salidas")
    print(f"  {OK if al_dia else AV} salidas del lab05 (netlist ruteado + SPEF)" + ("" if al_dia else "   -> make entradas las regenera (~25 s)"))
    run = ultimo_run()
    print(f"  {OK if run else AV} run de LibreLane del lab05" + (f" ({run.relative_to(LAB)})" if run else f"   -> cd {LAB05} && make librelane (~5 min)"))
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
    print("== Entrega lab06 ==")
    t0 = time.time()
    for f, h in HUELLAS.items():
        rep(sha(f) == h, f"{f} sin cambios", f"regrésalo al original:  git restore --source=upstream/main {f}")
    rep(periodo_sdc() == 20, f"Tu SDC sigue en 20 ns", f"git restore {SDC}: el periodo se cambia con PERIODO=")

    run05 = "build/lab06"                               # dentro de ../lab05-pnr/build/
    shutil.rmtree(LAB / LAB05 / run05, ignore_errors=True)
    base = "build/revision"
    shutil.rmtree(LAB / base, ignore_errors=True)
    print(f"  ... place & route del lab05 con tu netlist ({LAB05}/{run05}/) y STA en tt, ss y ff")
    ok = asegura_entradas(run05, mostrar=False)
    rep(ok, "Netlist ruteado y SPEF regenerados con tu RTL (lab05)", f"cd {LAB05} && make salidas")
    calc = calcula_corners(run05, base) if ok else {}
    rep(len(calc) == 3, f"STA con SPEF en {len(calc)}/3 corners", "make sta CORNER=ss")
    tt = calc.get("tt", {})
    if tt:
        rep(tt["setup"] >= 0 and tt["hold"] >= 0,
            f"tt a 20 ns: setup {tt['setup']:.3f} ns · hold {tt['hold']:.3f} ns", "make sta")

    esp = esperado(run05, base) if ok else {}
    datos = respuestas_datos(esp)
    bien = sum(1 for d in datos if d[2])
    rep(bien == len(datos), f"Respuestas: {bien}/{len(datos)}", "corre  make respuestas")
    for b, msg, pista in tabla_datos(calc):
        rep(b, msg, pista)
    for b, msg, pista in checklist_datos(calc):
        rep(b, msg, pista)

    _, rama = git("branch", "--show-current")
    rep(rama.startswith("alumno/"), f"Rama: {rama}", "git switch alumno/<tu-nombre>")
    for f in ("respuestas.txt", TABLA, CHECKLIST, SIGNOFF):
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
    shutil.rmtree(LAB / LAB05 / run05, ignore_errors=True)
    print(f"   ({time.time() - t0:.0f} s)")
    print(f"== {'LISTO para entregar' if fallas == 0 else f'{fallas} punto(s) por corregir'} ==")
    return 1 if fallas else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    acciones = {
        "check": cmd_check, "entradas": cmd_entradas, "sta": cmd_sta, "guardado": cmd_guardado,
        "signoff": cmd_signoff, "respuestas": cmd_respuestas, "tabla": cmd_tabla,
        "checklist": cmd_checklist, "entrega": cmd_entrega,
    }
    if len(a) != 1 or a[0] not in acciones:
        print(f"uso: {sys.argv[0]} {{{'|'.join(acciones)}}}")
        sys.exit(2)
    sys.exit(acciones[a[0]]())
