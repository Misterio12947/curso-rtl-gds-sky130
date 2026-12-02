# =====================================================================
#  Lab 06 · STA y signoff (Cajeta): ruta crítica, fmax, corners y checklist
#  Se corre DESDE ESTA CARPETA:  cd labs/lab06-sta && make help
#  Regla del curso: solo rutas relativas (el PDK lo encuentra scripts/env.sh).
#  Tu SDC NO se edita: el periodo se cambia en una copia (PERIODO=10).
# =====================================================================
SHELL     := /bin/bash
PY        := python3 scripts/revisar.py
CORNER    ?= tt
PERIODO   ?=
PARASITOS ?= spef
export CORNER PERIODO PARASITOS

.DEFAULT_GOAL := help
.PHONY: help humo check entradas sta guardado signoff respuestas tabla checklist entrega clean

help:
	@echo "Lab 06 · STA y signoff   (entra: ../lab05-pnr/build/u35/ + ../lab05-pnr/librelane/runs/)"
	@echo "  Arranque  make check                 herramientas, corners, salidas del lab05 y rama"
	@echo "            make entradas              trae (o regenera) el netlist ruteado y el SPEF del lab05"
	@echo "  Parte 1   make sta                   STA en tt a 20 ns con tu SPEF -> build/sta/tt_T20/"
	@echo "            make sta PARASITOS=no      lo mismo, sin parásitos (para comparar)"
	@echo "            make respuestas            revisa respuestas.txt"
	@echo "  Parte 2   make guardado              paso 0: ¿tu SDC está en un commit?"
	@echo "            make sta PERIODO=10        el mismo STA con otro periodo (en una COPIA del SDC)"
	@echo "  Parte 3   make sta CORNER=ss         ss (lento: setup) · CORNER=ff (rápido: hold)"
	@echo "            make tabla                 revisa entrega/tabla_corners.md contra TU diseño"
	@echo "  Parte 4   make signoff               lee el run de LibreLane del lab05 -> entrega/signoff_librelane.json"
	@echo "            make checklist             revisa entrega/checklist_signoff.md"
	@echo "  Final     make entrega               ¿está lista tu entrega? (~1 min)"
	@echo "            make clean                 borra build/ (no toca el lab05)"

check humo:
	@$(PY) check

entradas sta guardado signoff respuestas tabla checklist entrega:
	@$(PY) $@

clean:
	rm -rf build
