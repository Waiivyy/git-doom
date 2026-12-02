# Builds the headless engine and fetches the Freedoom game data.
#
#   make          engine + wad
#   make test     unit tests, determinism test and a smoke game
#   make clean

CC ?= cc
OPT ?= -O2

BUILD := build
BIN := $(BUILD)/doom-headless
WAD := wad/freedoom1.wad

DOOM_DIR := engine/doomgeneric
HEADLESS_DIR := engine/headless

DOOM_SRC := dummy am_map doomdef doomstat dstrings d_event d_items d_iwad \
	d_loop d_main d_mode d_net f_finale f_wipe g_game hu_lib hu_stuff info \
	i_cdmus i_endoom i_joystick i_scale i_sound i_system i_timer memio \
	m_argv m_bbox m_cheat m_config m_controls m_fixed m_menu m_misc m_random \
	p_ceilng p_doors p_enemy p_floor p_inter p_lights p_map p_maputl p_mobj \
	p_plats p_pspr p_saveg p_setup p_sight p_spec p_switch p_telept p_tick \
	p_user r_bsp r_data r_draw r_main r_plane r_segs r_sky r_things sha1 \
	sounds statdump st_lib st_stuff s_sound tables v_video wi_stuff \
	w_checksum w_file w_main w_wad z_zone w_file_stdc i_input i_video \
	doomgeneric

DOOM_OBJ := $(patsubst %,$(BUILD)/doom/%.o,$(DOOM_SRC))
HEADLESS_OBJ := $(patsubst %,$(BUILD)/headless/%.o,main png gif)

DEFS := -DDG_HEADLESS -DCMAP256 -DNORMALUNIX -DLINUX -D_DEFAULT_SOURCE
DOOM_CFLAGS := $(OPT) $(DEFS) -w
HEADLESS_CFLAGS := $(OPT) $(DEFS) -Wall -Wextra -I$(DOOM_DIR)
LIBS := -lz -lm

.PHONY: all engine wad test clean

all: engine wad

engine: $(BIN)

wad: $(WAD)

$(BIN): $(DOOM_OBJ) $(HEADLESS_OBJ)
	$(CC) -o $@ $^ $(LIBS)

$(BUILD)/doom/%.o: $(DOOM_DIR)/%.c $(wildcard $(DOOM_DIR)/*.h)
	@mkdir -p $(dir $@)
	$(CC) $(DOOM_CFLAGS) -c $< -o $@

$(BUILD)/headless/%.o: $(HEADLESS_DIR)/%.c $(wildcard $(HEADLESS_DIR)/*.h)
	@mkdir -p $(dir $@)
	$(CC) $(HEADLESS_CFLAGS) -c $< -o $@

$(WAD):
	scripts/fetch-freedoom.sh

test: all
	python3 -m unittest discover -s runner/tests -t runner

clean:
	rm -rf $(BUILD)
