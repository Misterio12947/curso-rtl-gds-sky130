#!/usr/bin/env python3
"""
run_gls.py · (opcional) Tus tests de cocotb del lab03, ahora sobre el NETLIST (lab04)
NO LO MODIFIQUES: make entrega revisa que esté igual que en el curso.

Se usa a través del Makefile (make gls-cocotb), que primero sintetiza un netlist
con los parámetros de run.py del lab03 (verde 4, amarillo 3, rojo 5, CW=8).
Usa el mismo banco (semaforo_tb.py) y tus mismos tests (test_semaforo.py) de
../lab03-verif/cocotb: no se copia nada.

El netlist no tiene parámetros: el banco los lee de variables de entorno
(T_GREEN, T_YELLOW, T_RED), que este script fija.

Imprime una línea por test:  RESULTADO <test> PASS|FAIL|SKIP
"""
import argparse
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LAB = Path(__file__).resolve().parent.parent
COCOTB = LAB.parent / "lab03-verif" / "cocotb"
TESTS = ("test_dirigido", "test_aleatorio")
PARAMETROS = {"T_GREEN": 4, "T_YELLOW": 3, "T_RED": 5}


def resultados(xml):
    res = {}
    if not xml.exists():
        return res
    for caso in ET.parse(xml).iter("testcase"):
        if caso.find("skipped") is not None:
            res[caso.get("name")] = "SKIP"
        elif caso.find("failure") is not None or caso.find("error") is not None:
            res[caso.get("name")] = "FAIL"
        else:
            res[caso.get("name")] = "PASS"
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--netlist", required=True)
    ap.add_argument("--celdas", required=True, help="sky130_fd_sc_hd.v del PDK")
    ap.add_argument("--primitivas", required=True, help="primitives.v del PDK")
    ap.add_argument("--build", default="build/gls/cocotb")
    a = ap.parse_args()

    os.chdir(LAB)
    try:
        from cocotb_tools.runner import get_runner
    except ImportError:
        print("no encuentro cocotb 2.x (cocotb_tools): ¿estás dentro del contenedor?")
        return 2

    build = Path(a.build)
    build.mkdir(parents=True, exist_ok=True)
    xml = build / "results.xml"
    xml.unlink(missing_ok=True)

    sim = get_runner("icarus")
    print(f"$ iverilog -DFUNCTIONAL -DUNIT_DELAY=#1 ... {a.netlist} primitives.v sky130_fd_sc_hd.v   (cocotb, SIM=icarus)")
    try:
        sim.build(sources=[a.netlist, a.primitivas, a.celdas], hdl_toplevel="semaforo",
                  defines={"FUNCTIONAL": 1, "UNIT_DELAY": "#1"}, build_dir=build,
                  always=True, waves=True, timescale=("1ns", "1ps"), log_file=build / "build.log")
    except Exception as e:
        print((build / "build.log").read_text(errors="replace")[-1500:])
        print(f"RESULTADO compilacion FAIL ({e.__class__.__name__})")
        return 1

    env = {k: str(v) for k, v in PARAMETROS.items()}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.path.insert(0, str(COCOTB))          # el runner arma PYTHONPATH con sys.path
    try:
        sim.test(test_module="test_semaforo", hdl_toplevel="semaforo", test_dir=build,
                 build_dir=build, results_xml=str(xml.resolve()), seed=1, waves=True,
                 extra_env=env, log_file=build / "sim.log")
    except Exception as e:
        print(f"(cocotb terminó con {e.__class__.__name__})")

    log = (build / "sim.log").read_text(errors="replace") if (build / "sim.log").exists() else ""
    for l in log.splitlines():
        if "cobertura" in l or "PASS" in l or "FAIL" in l or "Error" in l:
            print("  " + l.strip()[:160])
    res = resultados(xml)
    for t in TESTS:
        print(f"RESULTADO {t} {res.get(t, 'FAIL')}")
    return 0 if res and all(res.get(t) == "PASS" for t in TESTS) else 1


if __name__ == "__main__":
    sys.exit(main())
