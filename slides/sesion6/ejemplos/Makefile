# =====================================================================
#  Ejemplos de la teoría de la sesión 6 (Cajeta) · contador de churros
#  Desde esta carpeta:  make help
#  Usa el layout de la demo de la sesión 5 (../../sesion5/ejemplos): si no
#  está, lo genera con su make pnr. El PDK lo encuentra scripts/env.sh.
# =====================================================================
SHELL   := /bin/bash
CORNER  ?= tt
PERIODO ?= 20
RUTA    ?= todas
ENV     := source ../../../scripts/env.sh >/dev/null 2>&1 &&
S5      := ../../sesion5/ejemplos
STA     := $(shell command -v sta >/dev/null && echo sta || echo openroad)
LIB_tt  := LIB_TT
LIB_ss  := LIB_SS
LIB_ff  := LIB_FF

.DEFAULT_GOAL := help
.PHONY: help entradas sta barrido corners clean

help:
	@echo "Ejemplos de STA (sesión 6) con el contador de churros de la sesión 5"
	@echo "  make entradas                 netlist ruteado + SPEF (corre el PnR de la sesión 5 si falta)"
	@echo "  make sta                      la ruta crítica completa en tt a 20 ns"
	@echo "  make sta CORNER=ss PERIODO=5  otro corner y otro periodo (en una copia del SDC)"
	@echo "  make sta RUTA=reg             la peor ruta registro -> registro"
	@echo "  make barrido                  20 -> 10 -> 5 -> 2 -> 1 ns: ¿dónde se rompe?"
	@echo "  make corners                  tt, ss y ff a 20 ns"
	@echo "  make clean"

build:
	@mkdir -p build

entradas: build/churros_pnr.v

build/churros_pnr.v: | build
	@test -f $(S5)/build/5_route.odb || $(MAKE) --no-print-directory -C $(S5) pnr
	@bash -c '$(ENV) openroad -no_init -no_splash -exit salidas_churros.tcl' | grep "^==>"

# La copia del SDC: mismo archivo con otro periodo y el I/O al 20 %
build/churros_T%.sdc: churros.sdc | build
	@io=$$(python3 -c "print(round($*/5, 4))"); \
	sed -E "s/^(set CLK_PERIOD +)[0-9.]+/\1$*/; s/^(set IO_DELAY +)[0-9.]+/\1$$io/" churros.sdc > $@

sta: entradas build/churros_T$(PERIODO).sdc
	@echo "$$ LIB=<$(CORNER)> SDC=build/churros_T$(PERIODO).sdc $(STA) -no_init -exit sta_churros.tcl"
	@bash -c '$(ENV) LIB=$${$(LIB_$(CORNER))} SDC=build/churros_T$(PERIODO).sdc REPORTE=1 RUTA=$(RUTA) \
	  $(STA) -no_init -no_splash -exit sta_churros.tcl' | grep -v "^\[\|^$$\|^Warning 198"

barrido: entradas
	@for p in 20 10 5 2 1; do \
	  $(MAKE) -s --no-print-directory build/churros_T$$p.sdc; \
	  bash -c '$(ENV) LIB=$$LIB_TT SDC=build/churros_T'$$p'.sdc REPORTE=0 RUTA=todas \
	    $(STA) -no_init -no_splash -exit sta_churros.tcl' | grep "^RESUMEN" | sed 's/^RESUMEN/   tt/'; \
	done

corners: entradas build/churros_T20.sdc
	@for c in tt ss ff; do \
	  v=LIB_$$(echo $$c | tr a-z A-Z); \
	  bash -c '$(ENV) LIB=$${'$$v'} SDC=build/churros_T20.sdc REPORTE=0 RUTA=todas \
	    $(STA) -no_init -no_splash -exit sta_churros.tcl' | grep "^RESUMEN" | sed "s/^RESUMEN/   $$c/"; \
	done

clean:
	rm -rf build
