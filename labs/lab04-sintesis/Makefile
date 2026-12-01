# =====================================================================
#  Lab 04 · Síntesis (Polvorón): Yosys + SKY130, área, netlist y GLS
#  Se corre DESDE ESTA CARPETA:  cd labs/lab04-sintesis && make help
#  Regla del curso: solo rutas relativas (el PDK lo encuentra scripts/env.sh).
# =====================================================================
SHELL  := /bin/bash
PY     := python3 scripts/revisar.py
CW     ?= 8
CORNER ?= tt
MODO   ?= prove
export CW CORNER MODO

.DEFAULT_GOAL := help
.PHONY: help humo check synth netlist respuestas tabla gls gls-cocotb equiv equiv-bug eqy entrega clean

help:
	@echo "Lab 04 · Síntesis   (tu RTL: ../../common/rtl/semaphore/rtl/semaphore.v)"
	@echo "  Parte 1  make synth             sintetiza tu RTL y muestra stat (CW=8 CORNER=tt)"
	@echo "  Parte 2  make netlist           el netlist para place & route -> build/semaforo_netlist.v"
	@echo "           make respuestas        revisa respuestas.txt"
	@echo "  Parte 3  make synth CW=16 CORNER=ss   (CORNER = tt, ss o ff)"
	@echo "           make tabla             revisa entrega/tabla_area.md contra TU RTL"
	@echo "  Parte 4  make gls               el MISMO TB con tu RTL y con el netlist (+ tb_ped_req)"
	@echo "           make gls-cocotb        (opcional) tus tests de cocotb del lab03 sobre el netlist"
	@echo "  Parte 5  make equiv             (opcional) ¿RTL == netlist? con SymbiYosys (MODO=bmc si falla)"
	@echo "           make equiv-bug         (opcional) un mutante del lab03 contra tu netlist"
	@echo "           make eqy               (opcional) lo mismo con eqy (en la imagen 2026.09 no corre)"
	@echo "  Final    make entrega           ¿está lista tu entrega?"
	@echo "           make check             herramientas, PDK y rama"
	@echo "           make clean             borra build/"

check humo:
	@$(PY) check

synth:
	@$(PY) synth

netlist:
	@$(PY) netlist

respuestas:
	@$(PY) respuestas

tabla:
	@$(PY) tabla

gls:
	@$(PY) gls

gls-cocotb:
	@$(PY) gls-cocotb

equiv:
	@$(PY) equiv

equiv-bug:
	@$(PY) equiv-bug

eqy:
	@$(PY) eqy

entrega:
	@$(PY) entrega

clean:
	rm -rf build
