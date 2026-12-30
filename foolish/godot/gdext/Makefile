CC := clang
C_DIR := ../../c
SHARED_DIR := ../../../shared/c
OUT_DIR := ../bin

CFLAGS := -std=c11 -O2 -ffp-contract=off -Wall -Wextra -Wno-unused-parameter -Wno-deprecated-declarations -fPIC \
	-I$(C_DIR)/src -I$(SHARED_DIR) -I. \
	-DACCELERATE_NEW_LAPACK -DCD_LEAFBOOK -DMAX_LOG_PAIRS=64 -DMAX_LEGAL_MOVES=4096 -DMAX_MOVE_CARDS=28 -DMAX_BATTLES=64

UNAME_S := $(shell uname -s)
ifeq ($(UNAME_S),Darwin)
	SHARED_EXT := dylib
	SHARED_FLAGS := -dynamiclib -install_name @rpath/libfoolish_gdext.dylib
	LDFLAGS := -lm -framework Accelerate -ldl
else
	SHARED_EXT := so
	SHARED_FLAGS := -shared
	LDFLAGS := -lm -ldl -lpthread
endif

STRATEGY_SRC := $(sort $(wildcard $(C_DIR)/src/*_strategy.c))
# The takes that soundgen rendered. $(C_DIR)/Makefile makes the table with the files.
CUE_TAKES := $(C_DIR)/build/gen/cue_takes.c
KERNEL_SRC := \
	$(C_DIR)/src/game.c \
	$(SHARED_DIR)/deal_rng.c \
	$(SHARED_DIR)/b32.c \
	$(SHARED_DIR)/sha256.c \
	$(C_DIR)/src/legal.c \
	$(C_DIR)/src/replay.c \
	$(C_DIR)/src/replay_steps.c \
	$(C_DIR)/src/replay_extras.c \
	$(C_DIR)/src/view.c \
	$(C_DIR)/src/awire.c \
	$(C_DIR)/src/evwire.c \
	$(STRATEGY_SRC) \
	$(C_DIR)/src/cordite_sim.c \
	$(C_DIR)/src/bot_common.c \
	$(C_DIR)/src/bot_memory.c \
	$(C_DIR)/src/fm_exp.c \
	$(C_DIR)/src/distill_feat.c \
	$(C_DIR)/src/bots.c \
	$(C_DIR)/src/bot_knobs.c \
	$(C_DIR)/src/bot_roster.c \
	$(C_DIR)/src/bot_drive.c \
	$(C_DIR)/src/card.c \
	$(C_DIR)/src/ask.c \
	$(C_DIR)/src/roster.c \
	$(C_DIR)/src/move_list.c \
	$(C_DIR)/src/table.c \
	$(C_DIR)/src/table_wire.c \
	$(C_DIR)/src/anim_plan.c \
	$(C_DIR)/src/cue_voice.c \
	$(C_DIR)/src/cue_voice_table.c \
	$(CUE_TAKES) \
	$(C_DIR)/src/client_table.c \
	$(C_DIR)/src/hand_layout.c \
	$(C_DIR)/src/netwire.c \
	$(C_DIR)/src/netclient.c \
	$(C_DIR)/src/achievements.c

BRIDGE_SRC := foolish_bridge.c ach_watch.c role_coins.c key_play.c steam_bridge.c net_host.c server_lists.c qr.c i18n_table.c $(sort $(wildcard $(C_DIR)/i18n/strings_*.c))
BRIDGE_HDR := foolish_bridge.h ach_watch.h role_coins.h key_play.h steam_bridge.h net_host.h server_lists.h qr.h i18n_table.h
GDEXT_LIB := $(OUT_DIR)/libfoolish_gdext.$(SHARED_EXT)
TEST_BIN := build/foolish_bridge_test

.PHONY: all test clean

all: $(GDEXT_LIB)

$(OUT_DIR):
	mkdir -p $(OUT_DIR)

build:
	mkdir -p build

$(GDEXT_LIB): $(KERNEL_SRC) $(BRIDGE_SRC) $(BRIDGE_HDR) gdext_entry.c | $(OUT_DIR)
	$(CC) $(CFLAGS) $(SHARED_FLAGS) $(KERNEL_SRC) $(BRIDGE_SRC) gdext_entry.c -o $@.new $(LDFLAGS)
	mv -f $@.new $@   # a new inode: a running Godot keeps the library it mapped

$(TEST_BIN): $(KERNEL_SRC) $(BRIDGE_SRC) $(BRIDGE_HDR) foolish_bridge_test.c | build
	$(CC) $(CFLAGS) $(KERNEL_SRC) $(BRIDGE_SRC) foolish_bridge_test.c -o $@ $(LDFLAGS)

test: $(TEST_BIN)
	./$(TEST_BIN)

clean:
	rm -rf build $(GDEXT_LIB)

$(CUE_TAKES):
	$(MAKE) -C $(C_DIR) build/gen/cue_takes.c
