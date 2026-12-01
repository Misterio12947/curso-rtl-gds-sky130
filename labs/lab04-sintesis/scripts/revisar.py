#!/usr/bin/env python3
"""
revisar.py · Herramientas y revisores del lab04 (síntesis · Polvorón)

Se usa a través del Makefile, desde labs/lab04-sintesis:
    make check        herramientas, PDK y rama
    make synth        sintetiza tu RTL (CW=8 CORNER=tt por omisión) y muestra stat
    make netlist      el netlist que va a place & route -> build/semaforo_netlist.v
    make respuestas   revisa respuestas.txt
    make tabla        revisa entrega/tabla_area.md contra lo que da TU RTL
    make gls          simulación gate-level: TB base y tb_ped_req sobre el netlist
    make gls-cocotb   (opcional) tus tests de cocotb del lab03 sobre el netlist
    make equiv        (opcional) equivalencia RTL contra netlist con SymbiYosys
    make equiv-bug    (opcional) lo mismo con un mutante del lab03 -> contraejemplo
    make eqy          (opcional) lo mismo con eqy, si tu imagen lo trae
    make entrega      todo junto + git

Cada objetivo imprime el comando real que corre: cópialo y pruébalo a mano.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent          # labs/lab04-sintesis
BUILD = LAB / "build"

# Rutas relativas a la carpeta del lab: así se imprimen y así se corren.
RTL = "../../common/rtl/semaphore/rtl/semaphore.v"
TB_BASE = "../../common/rtl/semaphore/tb/tb_semaphore.v"
TB_PED = "../lab02-rtl/tb/tb_ped_req.v"
MUTANTE = "../lab03-verif/scripts/mutantes/m4_boton_ignorado.v"
COCOTB_DIR = "../lab03-verif/cocotb"
PLANTILLA = "syn/sintesis.ys"
TRAZA = "gls/traza.v"
EQ_TOP = "equiv/eq_top.v"
TABLA = "entrega/tabla_area.md"
NETLIST = "build/semaforo_netlist.v"

CORNERS = {"tt": "LIB_TT", "ss": "LIB_SS", "ff": "LIB_FF"}
# Renglones de la tabla que se entregan (corner, CW).
RENGLONES = [("tt", 8), ("tt", 16), ("tt", 32), ("ss", 8), ("ff", 8)]
TOL_AREA = 0.01                                   # µm²

# Huellas de los archivos del curso que no se tocan (make entrega las compara).
HUELLAS = {
    "syn/sintesis.ys": "3b9a912663e02b6df070a35bd56033347bee1845562e2e4d7b9cc0988211b13f",
    "gls/traza.v": "c930b085aa0007882e7b37d121e01d9e6b10d98e19f48dd2fe070bc7f533c705",
    "gls/run_gls.py": "0dd9b61a5d21766333e6adc6a145652c7500666d9acb582bba72af1d6429fbb1",
    "equiv/eq_top.v": "947ace02dc3bca9d7aa4ead79718504a7754e0b2dd71f15e5c82b65ee355f262",
    "../lab02-rtl/tb/tb_ped_req.v": "2a613fca175d053d520deaa337f278a1b1e02075ae22088c6fa5af1ef4393f67",
}

V, R, A, N = "\033[32m", "\033[31m", "\033[33m", "\033[0m"
if not sys.stdout.isatty():
    V = R = A = N = ""
OK, MAL, AV = f"{V}[ OK ]{N}", f"{R}[MAL ]{N}", f"{A}[ ?? ]{N}"


def correr(cmd, cwd=LAB, mostrar=True, timeout=600):
    """Corre una lista de argumentos e imprime antes el comando (en relativo)."""
    if mostrar:
        print(f"$ {' '.join(map(str, cmd))}")
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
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
    """Variables de env.sh (LIB_TT, LIB_SS, LIB_FF, CELL_VERILOG, CELL_PRIMITIVES)."""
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


def lib(corner):
    if corner not in CORNERS:
        print(f"{R}CORNER={corner} no existe: usa tt, ss o ff{N}")
        sys.exit(2)
    return pdk()[CORNERS[corner]]


# ---------------------------------------------------------------------
#  Síntesis
# ---------------------------------------------------------------------
def sintetiza(carpeta, params, corner="tt", rtl=RTL, mostrar=True):
    """Llena la plantilla, corre Yosys y regresa (ok, stat, netlist, log)."""
    d = BUILD / carpeta
    d.mkdir(parents=True, exist_ok=True)
    rel = d.relative_to(LAB)
    chparam = " ".join(f"-set {k} {v}" for k, v in params.items())
    script = (LAB / PLANTILLA).read_text(encoding="utf-8")
    for k, v in {"@RTL@": rtl, "@PARAMS@": chparam, "@LIB@": lib(corner),
                 "@STAT@": f"{rel}/stat.txt", "@NETLIST@": f"{rel}/semaforo.v"}.items():
        script = script.replace(k, v)
    (d / "sintesis.ys").write_text(script, encoding="utf-8")
    (d / "stat.txt").unlink(missing_ok=True)
    rc, out, err = correr(["yosys", "-q", "-l", f"{rel}/yosys.log", "-s", f"{rel}/sintesis.ys"],
                          mostrar=mostrar)
    stat = (d / "stat.txt").read_text(errors="replace") if (d / "stat.txt").exists() else ""
    if rc != 0 or not stat:
        msg = [l for l in (out + err).splitlines() if l.strip()]
        log = (d / "yosys.log").read_text(errors="replace").splitlines() if (d / "yosys.log").exists() else []
        errs = [l for l in log if "ERROR" in l] or msg[-6:]
        return False, "\n".join(errs), None, rel / "yosys.log"
    return True, stat, rel / "semaforo.v", rel / "yosys.log"


def lee_stat(stat):
    """(celdas, ff, area, {celda: n}) del reporte stat de Yosys 0.69."""
    celdas = {}
    for n, nombre in re.findall(r"^\s*(\d+)\s+[\d.Ee+-]+\s+(sky130_\S+)\s*$", stat, re.M):
        celdas[nombre] = int(n)
    m = re.search(r"^\s*(\d+)\s+\S+\s+cells\s*$", stat, re.M)
    total = int(m.group(1)) if m else sum(celdas.values())
    m = re.search(r"Chip area for (?:module|top module) \S+:\s*([\d.]+)", stat)
    area = float(m.group(1)) if m else None
    ff = sum(n for c, n in celdas.items() if re.search(r"__(s?e?df|dl)", c))
    return total, ff, area, celdas


def cw_arg(v):
    try:
        cw = int(v)
    except ValueError:
        cw = 0
    if not 2 <= cw <= 64:
        print(f"{R}CW={v}: usa un número entre 2 y 64 (por ejemplo CW=16){N}")
        sys.exit(2)
    return cw


def aviso_ped_req():
    if not re.search(r"input\s+(wire\s+)?ped_req", (LAB / RTL).read_text(encoding="utf-8")):
        print(f"{A}   Ojo: tu RTL NO tiene ped_req (lab02). Sintetizo lo que hay, pero tus números no van a")
        print(f"   cuadrar con los del grupo y make entrega no pasa: termina el lab02 en tu rama.{N}")


def cmd_synth(cw="8", corner="tt"):
    cw = cw_arg(cw)
    aviso_ped_req()
    print(f"== Síntesis de tu RTL · CW={cw} · corner {corner} ==")
    print(f"   liberty: {lib(corner)}")
    ok, stat, _, log = sintetiza(f"synth_{corner}_cw{cw}", {"CW": cw}, corner)
    if not ok:
        print(stat)
        print(f"{R}== Yosys falló: lee {log} =={N}")
        return 1
    bloque = stat[stat.find("==="):] if "===" in stat else stat
    print(bloque.rstrip())
    print()
    print(f"{V}== Listo · reporte: build/synth_{corner}_cw{cw}/stat.txt · script: build/synth_{corner}_cw{cw}/sintesis.ys =={N}")
    print("   Los flip-flops son las celdas que empiezan con df (dfrtp, dfstp...): súmalas.")
    return 0


def cmd_netlist():
    print("== Netlist para place & route (parámetros por omisión del RTL, CW=8, tt) ==")
    aviso_ped_req()
    ok, stat, nl, log = sintetiza("netlist", {"CW": 8}, "tt")
    if not ok:
        print(stat)
        print(f"{R}== Yosys falló: lee {log} =={N}")
        return 1
    shutil.copy(LAB / nl, LAB / NETLIST)
    shutil.copy(LAB / "build/netlist/stat.txt", LAB / "build/semaforo_netlist.stat")
    texto = (LAB / NETLIST).read_text()
    total, ff, area, _ = lee_stat(stat)
    print(f"$ cp {nl} {NETLIST}")
    print()
    print("  Primeras líneas (los puertos del módulo siguen ahí; el comportamiento ya no):")
    for l in texto.splitlines()[2:10]:
        print("    " + l)
    print(f"  ... {len(texto.splitlines())} líneas, {total} instancias de celdas SKY130")
    print()
    print(f"{V}== Listo: {NETLIST} (es la entrada de la sesión 5, junto con el SDC) =={N}")
    print(f"   Para buscar los flip-flops:  grep -A5 'sky130_fd_sc_hd__df' {NETLIST}")
    return 0


def netlist_al_dia(mostrar=False):
    """Regenera build/semaforo_netlist.v en silencio si falta o es más viejo que el RTL."""
    nl = LAB / NETLIST
    if nl.exists() and nl.stat().st_mtime >= (LAB / RTL).stat().st_mtime:
        return True
    ok, _, p, _ = sintetiza("netlist", {"CW": 8}, "tt", mostrar=mostrar)
    if ok:
        shutil.copy(LAB / p, nl)
        shutil.copy(LAB / "build/netlist/stat.txt", LAB / "build/semaforo_netlist.stat")
    return ok


def ff_de_cnt(netlist_txt):
    """FF cuyo Q es un bit de cnt (en el netlist con -noattr de Yosys)."""
    n = 0
    for inst in re.findall(r"sky130_fd_sc_hd__s?e?df\w*\s+\S+\s*\((.*?)\);", netlist_txt, re.S):
        if re.search(r"\.Q\(\s*\\?cnt\[", inst):
            n += 1
    return n


# ---------------------------------------------------------------------
#  Respuestas (parte 2) · R1 y R2 se recalculan con TU netlist
# ---------------------------------------------------------------------
PREGUNTAS = {
    "R1": ("numero", None, "cuenta las celdas que empiezan con df en el stat de make netlist (súmalas todas)"),
    "R2": ("numero", None, "grep -A5 'sky130_fd_sc_hd__df' build/semaforo_netlist.v y cuenta los que tienen .Q(\\cnt[...])"),
    "R3": ("letra", "fa597b47a8df2945", "mira el .Q() del dfstp en el netlist y piensa: ¿qué luz debe estar prendida justo después del reset?"),
    "R4": ("letra", "892b2a7dcf083a52", "compara los renglones tt, ss y ff con CW=8 de tu tabla: ¿qué cambia de un corner a otro dentro del .lib?"),
}


def normaliza(tipo, texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    if tipo == "letra":
        m = re.fullmatch(r"\W*([a-d])\W*", t)
        return m.group(1) if m else t.strip()
    m = re.search(r"\d+", t)
    return str(int(m.group(0))) if m else ""


def huella(clave, valor):
    return hashlib.sha256(f"lab04:{clave}:{valor}".encode()).hexdigest()[:16]


def respuestas_datos():
    texto = (LAB / "respuestas.txt").read_text(encoding="utf-8")
    resp = dict(re.findall(r"^(R\d):[ \t]*(.*)$", texto, re.M))
    esperado = {}
    if netlist_al_dia():
        stat = (LAB / "build/semaforo_netlist.stat").read_text()
        esperado["R1"] = str(lee_stat(stat)[1])
        esperado["R2"] = str(ff_de_cnt((LAB / NETLIST).read_text()) or 8)
    res = []
    for k, (tipo, h, pista) in PREGUNTAS.items():
        r = resp.get(k, "").strip()
        n = normaliza(tipo, r)
        if h is None:
            ok = bool(r) and n == esperado.get(k)
        else:
            ok = bool(r) and huella(k, n) == h
        res.append((k, r, ok, pista))
    return res


def cmd_respuestas():
    print("== Respuestas (respuestas.txt) ==")
    datos = respuestas_datos()
    for k, r, ok, pista in datos:
        if ok:
            print(f"  {OK} {k}: {r}")
        elif not r:
            print(f"  {AV} {k}: (vacía)\n         pista: {pista}")
        else:
            print(f"  {MAL} {k}: {r}\n         pista: {pista}")
    bien = sum(1 for d in datos if d[2])
    print(f"== {bien}/{len(datos)} ==")
    return 0


# ---------------------------------------------------------------------
#  Tabla de área (parte 3) · se recalcula con TU RTL
# ---------------------------------------------------------------------
def numero(texto):
    t = texto.strip().replace(",", ".").replace("µm²", "").replace("um2", "").strip()
    try:
        return float(t)
    except ValueError:
        return None


def tabla_datos(mostrar=True):
    """[(bien, mensaje, pista)] por renglón + observación."""
    texto = (LAB / TABLA).read_text(encoding="utf-8")
    filas = {}
    for c, cw, cel, ff, area in re.findall(
            r"^\|\s*(tt|ss|ff)\s*\|\s*(\d+)\s*\|([^|\n]*)\|([^|\n]*)\|([^|\n]*)\|", texto, re.M):
        filas[(c, int(cw))] = (numero(cel), numero(ff), numero(area))
    res = []
    for c, cw in RENGLONES:
        etiqueta = f"Tabla {c} CW={cw}"
        if (c, cw) not in filas:
            res.append((False, f"{etiqueta}: no encuentro el renglón", f"no borres la línea | {c} | {cw} | de {TABLA}"))
            continue
        cel, ff, area = filas[(c, cw)]
        if None in (cel, ff, area):
            res.append((False, f"{etiqueta}: falta llenar (celdas, FF y área)", f"make synth CW={cw} CORNER={c}"))
            continue
        ok, stat, _, _ = sintetiza(f"revisor_{c}_cw{cw}", {"CW": cw}, c, mostrar=False)
        if not ok:
            res.append((False, f"{etiqueta}: Yosys falló con tu RTL", f"make synth CW={cw} CORNER={c}"))
            continue
        t_cel, t_ff, t_area, _ = lee_stat(stat)
        malos = []
        if int(cel) != t_cel:
            malos.append("celdas")
        if int(ff) != t_ff:
            malos.append("FF")
        if t_area is None or abs(area - t_area) > TOL_AREA:
            malos.append("área")
        if malos:
            res.append((False, f"{etiqueta}: no cuadra {', '.join(malos)} con lo que da tu RTL",
                        f"make synth CW={cw} CORNER={c}  (área con 2 decimales o más; FF = suma de las celdas df...)"))
        else:
            res.append((True, f"{etiqueta}: {int(cel)} celdas, {int(ff)} FF, {area} µm²", ""))
    obs = texto.split("## Qué observas", 1)[-1] if "## Qué observas" in texto else ""
    obs = re.sub(r"<!--.*?-->", "", obs, flags=re.S).strip()
    res.append((len(obs) >= 40, "Tabla: escribiste qué observas",
                f"2 o 3 renglones en tus palabras bajo '## Qué observas' de {TABLA}"))
    return res


def cmd_tabla():
    print(f"== Tabla de área ({TABLA}) · se recalcula cada renglón con TU RTL ==")
    datos = tabla_datos()
    for bien, msg, pista in datos:
        print(f"  {OK if bien else MAL} {msg}" + ("" if bien or not pista else f"\n         -> {pista}"))
    n = sum(1 for d in datos if d[0])
    print(f"== {n}/{len(datos)} ==")
    return 0


# ---------------------------------------------------------------------
#  Simulación gate-level (parte 4)
# ---------------------------------------------------------------------
def tb_parametros(tb_txt):
    """Parámetros con que el TB instancia semaforo: {'T_GREEN': 3, ...}."""
    m = re.search(r"\bsemaforo\s*#\s*\(((?:[^()]|\([^()]*\))*)\)", tb_txt)
    if not m:
        return {}
    locales = {k: int(v) for k, v in re.findall(r"\b(\w+)\s*=\s*(\d+)\b", tb_txt)}
    params = {}
    for nombre, expr in re.findall(r"\.(\w+)\s*\(\s*([^()]*?)\s*\)", m.group(1)):
        if expr.isdigit():
            params[nombre] = int(expr)
        elif expr in locales:
            params[nombre] = locales[expr]
    return params


def tb_sin_parametros(tb_txt):
    """El mismo TB, pero instanciando semaforo SIN #(...): el netlist ya no tiene parámetros."""
    return re.sub(r"(\bsemaforo\s*)#\s*\((?:[^()]|\([^()]*\))*\)\s*", r"\1", tb_txt, count=1)


def ruido(l):
    return ("$finish called" in l or "timescale" in l.lower() or "-Wtimescale" in l
            or l.startswith("VCD info") or not l.strip())


def simula(cmd, d, exe):
    rel = d.relative_to(LAB)
    rc, out, err = correr(cmd, mostrar=True)
    msgs = list(dict.fromkeys(l for l in (out + err).splitlines() if not ruido(l)))
    if rc != 0:
        return False, msgs
    rc, out, err = correr(["vvp", "-n", exe], cwd=d, mostrar=False)
    print(f"$ cd {rel} && vvp -n {exe}")
    return True, [l for l in (out + err).splitlines() if not ruido(l)]


def gls_una(nombre, tb, top, mostrar=True):
    """RTL y netlist con el mismo TB. Regresa dict con rtl, gls, trazas."""
    d = BUILD / "gls" / top
    d.mkdir(parents=True, exist_ok=True)
    rel = d.relative_to(LAB)
    tb_txt = (LAB / tb).read_text(encoding="utf-8")
    params = tb_parametros(tb_txt)
    r = {"nombre": nombre, "params": params,
         "sin_ped_req": not re.search(r"\.ped_req\s*\(", tb_sin_parametros(tb_txt))}
    print(f"-- {nombre}: el TB instancia semaforo con {params or 'los valores por omisión'}")

    # 1) el TB con tu RTL (como en el lab02/lab03), dejando la bitácora rtl.txt
    for f in ("rtl.txt", "gls.txt"):
        (d / f).unlink(missing_ok=True)
    ok, sal = simula(["iverilog", "-g2012", f"-DTB={top}", '-DTRAZA="rtl.txt"', "-o", f"{rel}/sim_rtl",
                      RTL, tb, TRAZA], d, "sim_rtl")
    r["rtl"] = "PASS" if ok and any(">>> PASS" in l for l in sal) else ("NO COMPILA" if not ok else "FAIL")
    r["rtl_sal"] = sal

    # 2) el netlist con LOS MISMOS parámetros que usa el TB
    sp = dict(params) or {"CW": 8}
    ok_s, stat, nl, log = sintetiza(f"gls/{top}/syn", sp, "tt", mostrar=mostrar)
    if not ok_s:
        r["gls"], r["gls_sal"], r["iguales"] = "SÍNTESIS FALLÓ", [stat], None
        return r
    shutil.copy(LAB / nl, d / "semaforo_gls.v")
    (d / "tb_gls.v").write_text(tb_sin_parametros(tb_txt), encoding="utf-8")
    print(f"$ cp {nl} {rel}/semaforo_gls.v")
    print(f"   ({rel}/tb_gls.v = {Path(tb).name} con 'semaforo dut' en lugar de 'semaforo #(...) dut')")

    # 3) el mismo TB con el netlist y los modelos Verilog de las celdas
    p = pdk()
    ok, sal = simula(["iverilog", "-g2012", "-DFUNCTIONAL", "-DUNIT_DELAY=#1", f"-DTB={top}",
                      '-DTRAZA="gls.txt"', "-o", f"{rel}/sim_gls", f"{rel}/tb_gls.v", TRAZA,
                      f"{rel}/semaforo_gls.v", p["CELL_PRIMITIVES"], p["CELL_VERILOG"]], d, "sim_gls")
    r["gls"] = "PASS" if ok and any(">>> PASS" in l for l in sal) else ("NO COMPILA" if not ok else "FAIL")
    r["gls_sal"] = sal

    # 4) ¿las luces son iguales ciclo a ciclo?
    a, b = d / "rtl.txt", d / "gls.txt"
    if a.exists() and b.exists():
        la, lb = a.read_text().splitlines(), b.read_text().splitlines()
        dif = next((i for i, (x, y) in enumerate(zip(la, lb)) if x != y), None)
        if dif is None and len(la) == len(lb) and la:
            r["iguales"], r["ciclos"] = True, len(la)
        else:
            r["iguales"] = False
            i = dif if dif is not None else min(len(la), len(lb))
            r["primera_dif"] = (la[i] if i < len(la) else "(fin)", lb[i] if i < len(lb) else "(fin)")
    else:
        r["iguales"] = None
    return r


def gls_todo(mostrar=True):
    return [gls_una("TB base (tb_semaphore.v)", TB_BASE, "tb_semaphore", mostrar),
            gls_una("Revisor del botón (tb_ped_req.v)", TB_PED, "tb_ped_req", mostrar)]


def cmd_gls():
    print("== Simulación gate-level: el MISMO testbench, primero con tu RTL y luego con el netlist ==")
    res = gls_todo()
    print()
    bien = True
    for r in res:
        print(f"  {r['nombre']}")
        print(f"     RTL:     {r['rtl']}")
        print(f"     netlist: {r['gls']}")
        if r["gls"] != "PASS":
            for l in r["gls_sal"][:8]:
                print("        " + l)
        if r.get("iguales"):
            print(f"     luces:   {OK} iguales en los {r['ciclos']} ciclos (build/gls/*/rtl.txt y gls.txt)")
        elif r.get("iguales") is False:
            x, y = r["primera_dif"]
            print(f"     luces:   {MAL} primera diferencia (tiempo rst_n ryg)\n              RTL: {x}\n              GLS: {y}")
        bien &= r["rtl"] == "PASS" and r["gls"] == "PASS" and bool(r.get("iguales"))
    print()
    if bien:
        print(f"{V}== GLS: PASS · el netlist simula igual que tu RTL =={N}")
    else:
        print(f"{R}== GLS: hay diferencias (detalle arriba) =={N}")
        if any(r["sin_ped_req"] for r in res):
            print("   En tu TB base ped_req quedó SIN conectar: en el RTL pasó de suerte, pero en el netlist")
            print("   la entrada flota (z) y las celdas propagan x. Conecta .ped_req(1'b0) en tb_semaphore.v (lab02).")
    return 0


def cmd_gls_cocotb():
    params = {"T_GREEN": 4, "T_YELLOW": 3, "T_RED": 5, "CW": 8}      # los de run.py del lab03
    print(f"== (opcional) Tus tests de cocotb del lab03 sobre el netlist · parámetros {params} ==")
    ok, stat, nl, log = sintetiza("gls/cocotb/syn", params, "tt")
    if not ok:
        print(stat)
        return 1
    p = pdk()
    rc, out, err = correr([sys.executable, "gls/run_gls.py", "--netlist", str(nl),
                           "--celdas", p["CELL_VERILOG"], "--primitivas", p["CELL_PRIMITIVES"]],
                          timeout=1800)
    print("\n".join(l for l in (out + err).splitlines() if l.strip())[-3000:])
    return rc


# ---------------------------------------------------------------------
#  Equivalencia (parte 5, opcional)
# ---------------------------------------------------------------------
SBY = """# {nombre}.sby · generado por make {objetivo} (no se edita: se regenera cada vez)
[tasks]
prove
bmc

[options]
prove: mode prove
bmc: mode bmc
bmc: depth 40

[engines]
prove: abc pdr
bmc: smtbmc

[script]
read_verilog {gold}
rename semaforo semaforo_rtl
read_liberty -ignore_miss_func celdas.lib
read_verilog semaforo_netlist.v
read -formal eq_top.v
prep -flatten -top eq_top

[files]
eq_top.v ../../equiv/eq_top.v
{gold} {gold_rel}
semaforo_netlist.v ../semaforo_netlist.v
celdas.lib {lib}
"""


def cmd_equiv(bug=False, modo="prove"):
    if modo not in ("prove", "bmc"):
        print(f"{R}MODO={modo}: usa prove o bmc{N}")
        return 2
    gold = MUTANTE if bug else RTL
    nombre = "equiv_bug" if bug else "equiv"
    print(f"== Equivalencia: {'MUTANTE m4 del lab03' if bug else 'tu RTL'} contra tu netlist ({modo}) ==")
    if not netlist_al_dia(mostrar=True):
        print(f"{R}== no pude generar el netlist: corre  make netlist  y lee el error =={N}")
        return 1
    d = BUILD / "equiv"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{nombre}.sby").write_text(SBY.format(
        nombre=nombre, objetivo="equiv-bug" if bug else "equiv", gold=Path(gold).name,
        gold_rel="../../" + gold, lib=lib("tt")), encoding="utf-8")
    rc, out, err = correr(["sby", "-f", f"{nombre}.sby", modo], cwd=d, mostrar=False, timeout=1800)
    print(f"$ cd build/equiv && sby -f {nombre}.sby {modo}")
    lineas = (out + err).splitlines()
    for l in lineas[-8:]:
        print("  " + l)
    print()
    if rc == 0:
        if modo == "prove":
            print(f"{V}== EQUIVALENTES: las luces del RTL y del netlist son iguales para CUALQUIER secuencia de entradas =={N}")
        else:
            print(f"{V}== Sin diferencias en 40 ciclos desde el reset (bmc: acotado, no es demostración) =={N}")
    elif rc == 2:
        print(f"{R}== DIFERENTES: el solver encontró un contraejemplo =={N}")
        print(f"   Onda: build/equiv/{nombre}_{modo}/engine_0/trace.vcd  (gtkwave ... &; mira ped_req y las luces de rtl y net)")
    elif rc == 16 and any("yosys-abc" in l and "not found" in l for l in lineas):
        print(f"{A}== tu imagen no trae yosys-abc: prueba  make {'equiv-bug' if bug else 'equiv'} MODO=bmc =={N}")
    else:
        print(f"{A}== sby terminó con código {rc}: lee build/equiv/{nombre}_{modo}/logfile.txt =={N}")
    return 0


EQY = """# semaforo.eqy · generado por make eqy (en iic-osic-tools 2026.09 eqy no corre: le falta eqy_combine.so)
[gold]
read_verilog {rtl}
prep -top semaforo

[gate]
read_liberty -ignore_miss_func {lib}
read_verilog {netlist}
prep -flatten -top semaforo

[strategy sby]
use sby
engine abc pdr
"""


def cmd_eqy():
    print("== (opcional) Equivalencia con eqy ==")
    if not shutil.which("eqy"):
        print(f"{A}== tu imagen no trae eqy: usa  make equiv  (mismo chequeo, armado a mano con sby) =={N}")
        return 0
    if not netlist_al_dia(mostrar=True):
        return 1
    d = BUILD / "eqy"
    d.mkdir(parents=True, exist_ok=True)
    (d / "semaforo.eqy").write_text(EQY.format(rtl=(LAB / RTL).resolve(), lib=lib("tt"),
                                               netlist=(LAB / NETLIST).resolve()), encoding="utf-8")
    rc, out, err = correr(["eqy", "-f", "semaforo.eqy"], cwd=d, mostrar=False, timeout=1800)
    print("$ cd build/eqy && eqy -f semaforo.eqy")
    lineas = (out + err).splitlines()
    for l in lineas[-10:]:
        print("  " + l)
    print()
    if any("eqy_combine.so" in l for l in lineas):
        print(f"{A}== la eqy de tu imagen viene incompleta (le falta su plugin eqy_combine.so) ==")
        print(f"   make equiv hace el mismo chequeo armado a mano con sby: úsalo.{N}")
    elif rc == 0:
        print(f"{V}== eqy: EQUIVALENTES =={N}")
    return 0


# ---------------------------------------------------------------------
#  check y entrega
# ---------------------------------------------------------------------
def cmd_check():
    def ver(nombre, cmd, obligatorio=True):
        if shutil.which(cmd[0]):
            r = subprocess.run(cmd, capture_output=True, text=True)
            v = (r.stdout + r.stderr).strip().splitlines()
            print(f"  {OK} {nombre:9} {v[0] if v else ''}")
        else:
            print(f"  {MAL if obligatorio else AV} {nombre:9} no está" + ("" if obligatorio else " (opcional)"))
    ver("yosys", ["yosys", "-V"])
    ver("iverilog", ["iverilog", "-V"])
    ver("sby", ["sby", "--help"], False)
    ver("eqy", ["eqy", "--help"], False)
    p = pdk()
    for v in ("LIB_TT", "LIB_SS", "LIB_FF", "CELL_VERILOG", "CELL_PRIMITIVES"):
        ruta = p.get(v, "")
        print(f"  {OK if ruta and Path(ruta).exists() else MAL} {v:15} {ruta}")
    tiene = re.search(r"input\s+(wire\s+)?ped_req", (LAB / RTL).read_text(encoding="utf-8"))
    print(f"  {OK if tiene else MAL} tu RTL tiene ped_req (lab02)")
    _, rama = git("branch", "--show-current")
    print(f"  {OK if rama.startswith('alumno/') else AV} rama      {rama}")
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
    print("== Entrega lab04 ==")
    rtl = (LAB / RTL).read_text(encoding="utf-8")
    rep(bool(re.search(r"input\s+(wire\s+)?ped_req", rtl)), "Tu RTL tiene ped_req (lab02)",
        "git pull upstream main desde tu rama y revisa el lab02")

    for f, h in HUELLAS.items():
        rep(sha(f) == h, f"{f} sin cambios", f"regrésalo al original:  git restore --source=upstream/main {f}")

    datos = respuestas_datos()
    bien = sum(1 for d in datos if d[2])
    rep(bien == len(datos), f"Respuestas: {bien}/{len(datos)}", "corre  make respuestas")

    print("  ... recalculando tu tabla con tu RTL (make tabla muestra el detalle)")
    for b, msg, pista in tabla_datos(mostrar=False):
        rep(b, msg, pista)

    print("  ... simulación gate-level (make gls muestra el detalle)")
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        res = gls_todo(mostrar=False)
    for r in res:
        rep(r["rtl"] == "PASS", f"{r['nombre']} con tu RTL: {r['rtl']}", "make gls y lee el error")
        rep(r["gls"] == "PASS", f"{r['nombre']} con el netlist: {r['gls']}",
            "conecta .ped_req(1'b0) en tb_semaphore.v (lab02)" if r["sin_ped_req"] else "make gls y lee el error")
        rep(bool(r.get("iguales")), f"{r['nombre']}: luces iguales RTL vs netlist",
            "make gls muestra la primera diferencia")

    _, rama = git("branch", "--show-current")
    rep(rama.startswith("alumno/"), f"Rama: {rama}", "git switch alumno/<tu-nombre>")
    for f in ("respuestas.txt", TABLA):
        rc, _ = git("ls-files", "--error-unmatch", f)
        _, cambios = git("status", "--porcelain", "--", f)
        rep(rc == 0 and not cambios, f"{Path(f).name} con commit", f"git add {f} && git commit")
    _, comun = git("status", "--porcelain", "--", "../../common")
    rep(not comun, "../../common sin cambios pendientes",
        "tu tabla se recalcula con el RTL del commit: git status ../../common")
    rc, _ = git("rev-parse", "-q", "--verify", "@{u}")
    if rc == 0:
        _, pend = git("rev-list", "--count", "@{u}..HEAD")
        rep(pend == "0", "Todo subido a GitHub", "git push")
    else:
        rep(False, "Tu rama no está en GitHub", "git push -u origin $(git branch --show-current)")

    print(f"== {'LISTO para entregar' if fallas == 0 else f'{fallas} punto(s) por corregir'} ==")
    return 1 if fallas else 0


if __name__ == "__main__":
    a = sys.argv[1:]
    acciones = {
        "check": cmd_check, "netlist": cmd_netlist, "respuestas": cmd_respuestas,
        "tabla": cmd_tabla, "gls": cmd_gls, "gls-cocotb": cmd_gls_cocotb,
        "equiv-bug": lambda: cmd_equiv(True, os.environ.get("MODO") or "prove"),
        "equiv": lambda: cmd_equiv(False, os.environ.get("MODO") or "prove"),
        "eqy": cmd_eqy, "entrega": cmd_entrega,
        "synth": lambda: cmd_synth(os.environ.get("CW") or "8", os.environ.get("CORNER") or "tt"),
    }
    if len(a) != 1 or a[0] not in acciones:
        print(f"uso: {sys.argv[0]} {{{'|'.join(acciones)}}}")
        sys.exit(2)
    sys.exit(acciones[a[0]]())
