#-------------------------------------------------------------------------------
# Demo UVM de la máquina de churros con QUESTA (sesión 3 · Flan)
# El mismo ambiente UVM de ../tb que corre con VCS en ../sim; solo cambia esta carpeta.
# Se corre DESDE esta carpeta:  cd slides/sesion3/ejemplos/uvm_churros/questa
#
#   make comp opt                     vlib + vlog + vopt (con cobertura)
#   make sim TEST=churros_random_test SEED=7
#   make regress                      dirigido + aleatorio con 3 semillas + vcover
#   make bug                          los mismos tests sobre el RTL con bug
#   make visualizer                   onda en Visualizer (correr antes con WAVE=qwavedb)
#   make wave                         onda clásica (correr antes con WAVE=wlf)
#-------------------------------------------------------------------------------
TEST     ?= churros_random_test
SEED     ?= 1
FILELIST ?= filelist.f
LIB      ?= work
UVM_VERB ?= UVM_LOW
WAVE     ?= none
TOP       = top
OPT       = $(TOP)_opt

# UVM 1.2 precompilada de Questa (paridad con -ntb_opts uvm-1.2 de VCS).
# QUESTA_ROOT = la primera de estas carpetas que tenga uvm-1.2 adentro:
#   $QUESTA_HOME, $MTI_HOME, junto a vsim (si vsim no es un wrapper), /opt/siemens/questasim*/questasim
# Si ninguna sirve, pásalo:  make ... QUESTA_ROOT=/opt/siemens/questasim-2025.3/questasim
UVM_VER     ?= uvm-1.2
VSIM_BIN    := $(realpath $(shell which vsim 2>/dev/null))
QUESTA_CAND := $(QUESTA_HOME) $(MTI_HOME) $(if $(VSIM_BIN),$(abspath $(dir $(VSIM_BIN))/..)) \
               $(sort $(wildcard /opt/siemens/questasim*/questasim))
QUESTA_ROOT ?= $(patsubst %/$(UVM_VER),%,$(firstword $(foreach d,$(QUESTA_CAND),$(wildcard $(d)/$(UVM_VER)))))
UVM_LIB      = -L $(QUESTA_ROOT)/$(UVM_VER)

# Cobertura de código (s b c f t = line branch cond fsm toggle; = VCS -cm ...),
# solo en el DUT y el top (las clases UVM no cuentan).
COVER       = sbcft
COVER_INSTR = +cover=$(COVER)+maquina_churros. +cover=$(COVER)+$(TOP).

ifeq ($(WAVE),qwavedb)
    VOPT_DBG  = -debug -designfile design.bin
    VSIM_WAVE = -visualizer -qwavedb=+signal+class
else ifeq ($(WAVE),wlf)
    VOPT_DBG  = +acc
    VSIM_WAVE =
else
    VOPT_DBG  =
    VSIM_WAVE =
endif

UCDB       = $(LIB)_$(TEST)_$(SEED)
VLOG_FLAGS = -sv -timescale "1ns/1ps" -work $(LIB) $(UVM_LIB)
VOPT_FLAGS = -work $(LIB) $(UVM_LIB) $(COVER_INSTR) $(VOPT_DBG) -o $(OPT)
VSIM_FLAGS = -c -coverage -lib $(LIB) $(UVM_LIB) $(VSIM_WAVE) \
             +UVM_TESTNAME=$(TEST) +UVM_VERBOSITY=$(UVM_VERB) +UVM_NO_RELNOTES -sv_seed $(SEED)

.PHONY: help comp opt sim regress cov bug visualizer wave clean

help:
	@sed -n '2,13p' Makefile
	@echo "  QUESTA_ROOT = $(QUESTA_ROOT)"

comp:
	@test -n "$(QUESTA_ROOT)" -a -d "$(QUESTA_ROOT)/$(UVM_VER)" || { echo "No encuentro la UVM de Questa: pasa QUESTA_ROOT=<raiz de questasim> (la carpeta que tiene $(UVM_VER) adentro)"; exit 1; }
	@test -d $(LIB) || vlib $(LIB)
	vlog $(VLOG_FLAGS) -f $(FILELIST) -l comp_$(LIB).log

opt:
	vopt $(VOPT_FLAGS) $(TOP) -l opt_$(LIB).log

sim:
	vsim $(VSIM_FLAGS) $(OPT) \
	     -do "set wave_mode $(WAVE); set ucdb_name $(UCDB); do run.do" \
	     -l sim_$(UCDB).log
	@echo "----- resumen: sim_$(UCDB).log -----"
	@grep -m1 "UVM_ERROR .*\[SCB\]" sim_$(UCDB).log || true
	@grep -m1 "\[COV\] cobertura" sim_$(UCDB).log || true
	@grep -m1 "\[SCB\] .*ciclos revisados" sim_$(UCDB).log || true
	@grep -m1 "\*\*\* TEST " sim_$(UCDB).log || true

regress: comp opt
	$(MAKE) sim TEST=churros_directed_test SEED=1
	$(MAKE) sim TEST=churros_random_test   SEED=1
	$(MAKE) sim TEST=churros_random_test   SEED=2
	$(MAKE) sim TEST=churros_random_test   SEED=3
	$(MAKE) cov

# Equivale a urg de VCS: junta los UCDB de la regresión y saca HTML + texto.
cov:
	vcover merge -64 merged.ucdb work_churros_*.ucdb
	vcover report -html -output covhtml -details merged.ucdb
	vcover report -cvg -details merged.ucdb > cov_cvg.txt
	@echo "=== HTML: covhtml/index.html · funcional: cov_cvg.txt ==="

bug:
	$(MAKE) comp opt LIB=work_bug FILELIST=filelist_bug.f
	$(MAKE) sim LIB=work_bug TEST=churros_directed_test SEED=1
	$(MAKE) sim LIB=work_bug TEST=churros_random_test   SEED=1

visualizer:
	visualizer -designfile design.bin -wavefile qwave.db &

wave:
	vsim -view vsim.wlf &

clean:
	rm -rf work work_bug transcript *.log *.wlf *.ucdb covhtml cov_cvg.txt \
	       design.bin qwave.db qwave.db.dir *.vstf $(OPT)
