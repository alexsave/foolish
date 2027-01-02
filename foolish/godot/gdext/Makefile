# The C library of the Steam client, for each platform that it ships on.
#
#   make all        the library of this machine, into ../bin
#   make test       the C tests
#   make ship       the release libraries: macOS (arm64 + x86_64), Windows and Linux (x86_64)
#
# `ship` builds Windows and Linux with zig: ZIG=<path> names it when it is not in ~/.local/opt.
MAKEFLAGS += -j$(shell sysctl -n hw.ncpu 2>/dev/null || nproc)

C_DIR := ../../c
SHARED_DIR := ../../../shared/c
OUT_DIR := ../bin
ZIG ?= $(firstword $(wildcard $(HOME)/.local/opt/zig-*/zig) zig)

CFLAGS := -std=c11 -D_GNU_SOURCE -O2 -ffp-contract=off -Wall -Wextra -Wno-unused-parameter -Wno-deprecated-declarations -MMD -MP \
	-I$(C_DIR)/src -I$(SHARED_DIR) -I. \
	-DACCELERATE_NEW_LAPACK -DCD_LEAFBOOK -DMAX_LOG_PAIRS=64 -DMAX_LEGAL_MOVES=4096 -DMAX_MOVE_CARDS=28 -DMAX_BATTLES=64

STRATEGY_SRC := $(sort $(wildcard $(C_DIR)/src/*_strategy.c))
# The takes that soundgen rendered. $(C_DIR)/Makefile makes the table with the files.
CUE_TAKES := $(C_DIR)/build/gen/cue_takes.c
KERNEL_SRC := $(addprefix $(C_DIR)/src/, \
	game.c legal.c replay.c replay_steps.c replay_extras.c view.c awire.c evwire.c \
	cordite_sim.c bot_common.c bot_memory.c fm_exp.c distill_feat.c bots.c bot_knobs.c bot_roster.c bot_drive.c \
	card.c ask.c roster.c move_list.c table.c table_wire.c anim_plan.c cue_voice.c cue_voice_table.c \
	client_table.c hand_layout.c netwire.c netclient.c achievements.c) \
	$(STRATEGY_SRC) $(addprefix $(SHARED_DIR)/, deal_rng.c b32.c sha256.c) $(CUE_TAKES)
BRIDGE_SRC := foolish_bridge.c ach_watch.c role_coins.c key_play.c steam_bridge.c net_host.c server_lists.c qr.c i18n_table.c
I18N_SRC := $(sort $(wildcard $(C_DIR)/i18n/strings_*.c))
LIB_SRC := $(KERNEL_SRC) $(BRIDGE_SRC) $(I18N_SRC)

vpath %.c $(C_DIR)/src $(SHARED_DIR) $(C_DIR)/build/gen $(C_DIR)/i18n .

# One build of the sources: $(call platform,<name>,<compiler and its flags>,<library>,<link flags>)
define platform
OBJ_$(1) := $$(addprefix build/$(1)/,$$(notdir $$(LIB_SRC:.c=.o)))
build/$(1)/%.o: %.c | build/$(1)
	@$(2) $$(CFLAGS) -c $$< -o $$@
build/$(1):
	@mkdir -p $$@
$(3): $$(OBJ_$(1)) build/$(1)/gdext_entry.o | $$(OUT_DIR) build/ship
	@$(2) -shared $$^ -o $$@.new $(4)
	@mv -f $$@.new $$@   # a new inode: a running Godot keeps the library it mapped
	@echo built $$@
-include $$(wildcard build/$(1)/*.d)
endef

UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Darwin)
HOST_LIB := $(OUT_DIR)/libfoolish_gdext.dylib
HOST_LINK := -install_name @rpath/libfoolish_gdext.dylib -lm
FAKE_STEAM := build/fake_steam/libsteam_api.dylib
else
HOST_LIB := $(OUT_DIR)/libfoolish_gdext.so
HOST_LINK := -lm -ldl -lpthread
FAKE_STEAM := build/fake_steam/libsteam_api.so
endif
MAC_LIB := build/ship/libfoolish_gdext.dylib
WIN_LIB := build/ship/libfoolish_gdext.dll
LINUX_LIB := build/ship/libfoolish_gdext.so

$(eval $(call platform,host,clang -fPIC,$(HOST_LIB),$(HOST_LINK)))
$(eval $(call platform,macos,clang -DFOOLISH_SHIP -fPIC -arch arm64 -arch x86_64 -mmacosx-version-min=11.0,$(MAC_LIB),-install_name @rpath/libfoolish_gdext.dylib -lm))
$(eval $(call platform,windows,$(ZIG) cc -target x86_64-windows-gnu -DFOOLISH_SHIP,$(WIN_LIB),))
# glibc 2.28 is older than the Steam Linux Runtime's.
$(eval $(call platform,linux,$(ZIG) cc -target x86_64-linux-gnu.2.28 -DFOOLISH_SHIP -fPIC,$(LINUX_LIB),-lm -ldl -lpthread))

TEST_BIN := build/foolish_bridge_test
STEAM_TEST_BIN := build/steam_bridge_test

.PHONY: all test ship
.DEFAULT_GOAL := all

all: $(HOST_LIB)

ship: $(MAC_LIB) $(WIN_LIB) $(LINUX_LIB)
	cp $(WIN_LIB) $(LINUX_LIB) $(OUT_DIR)/
	cp $(MAC_LIB) $(OUT_DIR)/libfoolish_gdext.dylib.new
	mv -f $(OUT_DIR)/libfoolish_gdext.dylib.new $(OUT_DIR)/libfoolish_gdext.dylib

$(OUT_DIR) build/ship build/fake_steam:
	mkdir -p $@

$(TEST_BIN): $(OBJ_host) foolish_bridge_test.c
	@clang $(CFLAGS) $^ -o $@ -lm

# The Steam tests load a fake libsteam_api, which has the calls that the bridge makes.
$(FAKE_STEAM): fake_steam.c | build/fake_steam
	@clang -std=c11 -O1 -Wall -Wextra -fPIC -shared $< -o $@
$(STEAM_TEST_BIN): build/host/steam_bridge.o steam_bridge_test.c $(FAKE_STEAM)
	@clang $(CFLAGS) build/host/steam_bridge.o steam_bridge_test.c -o $@

test: $(TEST_BIN) $(STEAM_TEST_BIN)
	./$(TEST_BIN)
	FOOLISH_STEAM_LIB=$(abspath $(FAKE_STEAM)) ./$(STEAM_TEST_BIN)

$(CUE_TAKES):
	$(MAKE) -C $(C_DIR) build/gen/cue_takes.c
