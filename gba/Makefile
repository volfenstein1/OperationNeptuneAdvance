PROJECT_DIR := $(dir $(abspath $(firstword $(MAKEFILE_LIST))))
BUTANO_ROOT ?= $(PROJECT_DIR).deps/butano
ifeq ($(strip $(DEVKITARM)$(WONDERFUL_TOOLCHAIN)),)
export DEVKITPRO ?= $(PROJECT_DIR).deps/devkitpro
export DEVKITARM := $(DEVKITPRO)/devkitARM
endif
TARGET := OperationNeptuneAdvance
BUILD := build
SOURCES := src
DATA := generated/data
GRAPHICS := generated/graphics
AUDIO := generated/dos_audio
AUDIOBACKEND := maxmod
DMGAUDIOBACKEND := null
# Keep the cartridge header identical to the verified build.
ROMTITLE := DRAGON REEF
ROMCODE := ONRE
PYTHON := python3
export LIBBUTANOABS := $(abspath $(BUTANO_ROOT)/butano)
INCLUDES := $(shell realpath --relative-to="$(PROJECT_DIR)" "$(BUTANO_ROOT)/common/include")
INCLUDES += $(shell realpath --relative-to="$(PROJECT_DIR)" "$(LIBBUTANOABS)/hw/3rd_party/maxmod/src/gba")
ifneq ($(notdir $(CURDIR)),$(BUILD))
.DEFAULT_GOAL := all
ASSET_STAMP := generated/.built
$(ASSET_STAMP): src/ui.cpp src/calculator.h tools/education.py tools/presentation.py $(filter-out presentation/instruments.xz,$(wildcard presentation/*)) tools/build_assets.py tools/dos_assets.py tools/room_art.py tools/mission_data.py tools/dos_audio.py tools/bridge_usage.csv tools/check_dos_vga.py tools/inspect_dos.py tools/reef_rooms.py ../Operation-Neptune_DOS_EN.zip $(BUTANO_ROOT)/common/graphics/common_variable_8x8_font.bmp $(BUTANO_ROOT)/common/graphics/common_variable_8x8_font.json
	$(PYTHON) -B tools/build_assets.py "$(BUTANO_ROOT)"
	touch $@
generated/data/station_dials.bin generated/lesson_bank.h generated/transmissions.h &: tools/education.py tools/transmissions.py tools/mission_data.py tools/question_banks.py tools/first_voyage.csv tools/inspect_dos.py ../Operation-Neptune_DOS_EN.zip
	$(PYTHON) -B tools/education.py
generated/explanations.h: tools/explanations.py tools/education.py tools/transmissions.py tools/mission_data.py tools/question_banks.py tools/inspect_dos.py ../Operation-Neptune_DOS_EN.zip
	$(PYTHON) -B tools/explanations.py
generated/readers.h: tools/readers.py tools/education.py tools/transmissions.py tools/inspect_dos.py ../Operation-Neptune_DOS_EN.zip
	$(PYTHON) -B tools/readers.py
generated/data/monitors.bin generated/monitors.h &: tools/instruments.py tools/presentation.py tools/question_banks.py tools/inspect_dos.py tools/education.py presentation/instruments.xz $(wildcard presentation/instrument_*.png) ../Operation-Neptune_DOS_EN.zip
	$(PYTHON) -B tools/instruments.py
all: generated/data/monitors.bin generated/monitors.h generated/readers.h generated/explanations.h $(ASSET_STAMP) generated/data/station_dials.bin generated/lesson_bank.h generated/transmissions.h
endif
include $(LIBBUTANOABS)/butano.mak
