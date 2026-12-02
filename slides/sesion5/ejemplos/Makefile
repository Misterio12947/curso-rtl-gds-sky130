# =====================================================================
#  Ejemplos de la teoría de la sesión 5 (Tres leches) · contador de churros
#  Desde esta carpeta:  make help
#  El PDK lo encuentra ../../../scripts/env.sh (igual que en los labs).
# =====================================================================
SHELL := /bin/bash
W     ?= 8
UTIL  ?= 40
ETAPA ?= 5_route
ENV   := source ../../../scripts/env.sh >/dev/null 2>&1 &&
PDKV  := $(shell bash -c '$(ENV) echo $$PDK_ROOT/$$PDK')
RCX   := $(PDKV)/libs.tech/librelane/rules.openrcx.sky130A.nom.calibre
NOUSO := -dont_use *lpflow* -dont_use *probe*
export RCX_RULES := $(RCX)
export UTIL ETAPA

.DEFAULT_GOAL := help
.PHONY: help synth pnr gui gds klayout librelane klayout-ll clean

help:
	@echo "Ejemplos de place & route (sesión 5) con contador_churros.v (W=$(W))"
	@echo "  make synth          Yosys + SKY130: build/netlist.v (lo mismo que en la sesión 4)"
	@echo "  make pnr            OpenROAD de un jalón: un .odb por etapa en build/   (UTIL=$(UTIL))"
	@echo "  make gui            abre una etapa en la GUI  (ETAPA=1_floorplan ... 5_route)"
	@echo "  make gds            Magic: DEF -> GDS y su DRC"
	@echo "  make klayout        abre el GDS en KLayout"
	@echo "  make librelane      el mismo contador con LibreLane (config.json, unos minutos)"
	@echo "  make klayout-ll     abre el GDS de LibreLane"
	@echo "  make clean"

build:
	@mkdir -p build

synth: | build
	@bash -c '$(ENV) yosys -q -l build/yosys.log -p "read_verilog contador_churros.v; \
	  chparam -set W $(W) contador_churros; synth -top contador_churros -flatten; \
	  dfflibmap -liberty $$LIB_TT $(NOUSO); abc -liberty $$LIB_TT $(NOUSO); \
	  setundef -zero; hilomap -singleton -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO; \
	  splitnets -ports; opt_clean -purge; tee -q -o build/stat.txt stat -liberty $$LIB_TT; \
	  write_verilog -noattr -noexpr -nohex -nodec build/netlist.v"'
	@grep -E "cells$$|Chip area" build/stat.txt | sed 's/^ */   /'

pnr: synth
	@bash -c '$(ENV) openroad -no_init -no_splash -exit -log build/pnr.log pnr_churros.tcl' | grep -E "^==>|^  · "

gui:
	@test -f build/$(ETAPA).odb || $(MAKE) --no-print-directory pnr
	@bash -c '$(ENV) openroad -no_init -gui <(printf "read_db build/$(ETAPA).odb\nread_liberty $$LIB_TT\nread_sdc churros.sdc\n")'

gds:
	@test -f build/contador_churros.def || $(MAKE) --no-print-directory pnr
	@bash -c '$(ENV) magic -dnull -noconsole -rcfile $$MAGICRC def2gds.tcl' 2>&1 | grep -E "^GDS|^DRC de"

klayout:
	@bash -c '$(ENV) KLAYOUT_PATH=$$HOME/.klayout:$(PDKV)/libs.tech/klayout \
	  klayout -nn $${KLAYOUT_LYP%.lyp}.lyt -l $$KLAYOUT_LYP build/contador_churros.gds'

librelane:
	@bash -c '$(ENV) librelane --manual-pdk --pdk-root $$PDK_ROOT --pdk $$PDK --scl sky130_fd_sc_hd \
	  --run-tag churros --overwrite config.json'
	@python3 -c "import json; m=json.load(open('runs/churros/final/metrics.json')); \
	  [print(f'   {k:28} {m.get(k)}') for k in ('design__instance__count__stdcell','design__die__area', \
	  'route__drc_errors','magic__drc_error__count','klayout__drc_error__count','design__lvs_error__count','timing__setup__ws')]"

klayout-ll:
	@bash -c '$(ENV) KLAYOUT_PATH=$$HOME/.klayout:$(PDKV)/libs.tech/klayout \
	  klayout -nn $${KLAYOUT_LYP%.lyp}.lyt -l $$KLAYOUT_LYP runs/churros/final/gds/contador_churros.gds'

clean:
	rm -rf build runs
