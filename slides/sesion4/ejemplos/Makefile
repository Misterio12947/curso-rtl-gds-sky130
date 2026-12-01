# =====================================================================
#  Ejemplos de la teoría de la sesión 4 (Polvorón) · contador de churros
#  Desde esta carpeta:  make help
#  El PDK lo encuentra ../../../scripts/env.sh (igual que en los labs).
# =====================================================================
SHELL := /bin/bash
W     ?= 4
LIB   := $(shell bash -c 'source ../../../scripts/env.sh >/dev/null 2>&1 && echo $$LIB_TT')
CELLS := $(shell bash -c 'source ../../../scripts/env.sh >/dev/null 2>&1 && echo $$CELL_VERILOG')
PRIMS := $(shell bash -c 'source ../../../scripts/env.sh >/dev/null 2>&1 && echo $$CELL_PRIMITIVES')
NOUSO := -dont_use *lpflow* -dont_use *probe*

.DEFAULT_GOAL := help
.PHONY: help synth sim gls equiv equiv-bug clean

help:
	@echo "Ejemplos de síntesis (sesión 4) con contador_churros.v"
	@echo "  make synth          Yosys + SKY130 tt: stat y build/netlist_w$(W).v   (W=8 para crecerlo)"
	@echo "  make sim            el TB con el RTL (Icarus)"
	@echo "  make gls            el MISMO TB con el netlist (W=4) y los modelos de las celdas"
	@echo "  make equiv          ¿RTL == netlist? (SymbiYosys, abc pdr)"
	@echo "  make equiv-bug      contador_bug.v (avisa con el churro 11) contra el netlist"
	@echo "  make clean"

build:
	@mkdir -p build

synth: | build
	yosys -q -l build/yosys_w$(W).log -p "read_verilog contador_churros.v; \
	  chparam -set W $(W) contador_churros; synth -top contador_churros -flatten; \
	  dfflibmap -liberty $(LIB) $(NOUSO); abc -liberty $(LIB) $(NOUSO); \
	  setundef -zero; hilomap -singleton -hicell sky130_fd_sc_hd__conb_1 HI -locell sky130_fd_sc_hd__conb_1 LO; \
	  opt_clean -purge; tee -o build/stat_w$(W).txt stat -liberty $(LIB); \
	  write_verilog -noattr -noexpr -nohex -nodec build/netlist_w$(W).v"
	@sed -n '/===/,$$p' build/stat_w$(W).txt

sim: | build
	iverilog -g2012 -o build/sim_rtl contador_churros.v tb_contador.v
	cd build && vvp -n sim_rtl | grep '>>>'

gls:
	@$(MAKE) --no-print-directory synth W=4 >/dev/null
	iverilog -g2012 -DFUNCTIONAL -DUNIT_DELAY=#1 -o build/sim_gls tb_contador.v build/netlist_w4.v $(PRIMS) $(CELLS)
	cd build && vvp -n sim_gls | grep '>>>'

build/equiv_%.sby: | build
	@printf '[options]\nmode prove\n\n[engines]\nabc pdr\n\n[script]\nread_verilog gold.v\nrename contador_churros contador_rtl\nread_liberty -ignore_miss_func celdas.lib\nread_verilog netlist.v\nread -formal eq_contador.v\nprep -flatten -top eq_contador\n\n[files]\neq_contador.v ../eq_contador.v\ngold.v ../%s\nnetlist.v netlist_w4.v\nceldas.lib %s\n' \
	  $(if $(filter bug,$*),contador_bug.v,contador_churros.v) $(LIB) > $@

equiv: build/equiv_ok.sby
	@$(MAKE) --no-print-directory synth W=4 >/dev/null
	cd build && sby -f equiv_ok.sby | tail -n 3

equiv-bug: build/equiv_bug.sby
	@$(MAKE) --no-print-directory synth W=4 >/dev/null
	cd build && sby -f equiv_bug.sby | tail -n 4

clean:
	rm -rf build
