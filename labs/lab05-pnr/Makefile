# =====================================================================
#  Lab 05 · Place & Route (Tres leches): OpenROAD por etapas + LibreLane
#  Se corre DESDE ESTA CARPETA:  cd labs/lab05-pnr && make help
#  Regla del curso: solo rutas relativas (el PDK lo encuentra scripts/env.sh).
# =====================================================================
SHELL := /bin/bash
PY    := python3 scripts/revisar.py
UTIL  ?= 35
ETAPA ?= 5_route
GDS   ?= manual
export UTIL ETAPA GDS

.DEFAULT_GOAL := help
ETAPAS := floorplan pdn place cts route salidas
.PHONY: help humo check netlist $(ETAPAS) gds pnr gui capturas util klayout \
        respuestas tabla librelane librelane-resumen comparacion entrega clean

help:
	@echo "Lab 05 · Place & Route   (entra: ../lab04-sintesis/build/semaforo_netlist.v + ../../common/sdc/semaforo.sdc)"
	@echo "  Arranque  make check            herramientas, PDK, netlist y rama"
	@echo "            make netlist          trae (o regenera) el netlist del lab04"
	@echo "  Parte A   make floorplan        1 · die, core, filas y pines        -> build/u35/1_floorplan.odb"
	@echo "            make pdn              2 · malla de power (pdngen)         -> 2_pdn.odb"
	@echo "            make place            3 · tapcells + placement            -> 3_place.odb"
	@echo "            make cts              4 · árbol de reloj + hold           -> 4_cts.odb"
	@echo "            make route            5 · routing global y detallado      -> 5_route.odb"
	@echo "            make salidas          6 · SPEF, DEF y timing con cables reales"
	@echo "            make gds              el GDS con Magic + su DRC"
	@echo "            make gui ETAPA=3_place   abre una etapa en la GUI de OpenROAD"
	@echo "            make klayout          abre tu GDS en KLayout (GDS=librelane para el de la parte B)"
	@echo "            make respuestas       revisa respuestas.txt"
	@echo "            make capturas         una imagen por etapa -> entrega/capturas/"
	@echo "  A.6       make util UTIL=60     floorplan a routing con otra utilización (build/u60/)"
	@echo "            make tabla            revisa entrega/tabla_utilizacion.md contra TU netlist"
	@echo "  Parte B   make librelane        el flujo automático con librelane/config.json"
	@echo "            make comparacion      revisa entrega/comparacion.md (A contra B)"
	@echo "  Final     make entrega          ¿está lista tu entrega? (tarda un par de minutos)"
	@echo "            make pnr              las 6 etapas + GDS de un jalón"
	@echo "            make clean            borra build/ (no toca librelane/runs/)"

check humo:
	@$(PY) check

netlist gds pnr gui capturas util klayout respuestas tabla librelane librelane-resumen comparacion entrega:
	@$(PY) $@

$(ETAPAS):
	@$(PY) $@

clean:
	rm -rf build
