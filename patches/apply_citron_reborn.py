#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Citron Reborn patches applied on top of the public Lemon base.

Run from the root of a Lemon checkout (pinned commit). Every replacement is
exact and fails loudly if the base changed, so a silent half-patch is
impossible. No game files, keys or firmware are involved.
"""
import pathlib
import re
import sys

ROOT = pathlib.Path.cwd()
failures = []


def patch(relpath, old, new, count=1):
    p = ROOT / relpath
    text = p.read_text(encoding="utf-8")
    if old not in text:
        failures.append(f"{relpath}: pattern not found: {old[:80]!r}")
        return
    p.write_text(text.replace(old, new, count), encoding="utf-8")
    print(f"patched {relpath}")


def remove_menu_item(relpath, item_id):
    # Hide, do not delete: Kotlin code still references R.id.<item_id>, so
    # deleting the item breaks compilation (build #1 failure). visible=false
    # keeps the id while removing it from the menu.
    p = ROOT / relpath
    text = p.read_text(encoding="utf-8")
    pattern = re.compile(
        r"(    <item\n        android:id=\"@\+id/" + item_id + r"\")"
    )
    new_text, n = pattern.subn(r'\1\n        android:visible="false"', text)
    if n != 1:
        failures.append(f"{relpath}: menu item {item_id} hidden {n} times")
        return
    p.write_text(new_text, encoding="utf-8")
    print(f"hid {item_id} in {relpath}")


GRADLE = "src/android/app/build.gradle.kts"
SETTINGS = "src/common/settings.h"
STRINGS = "src/android/app/src/main/res/values/strings.xml"
MENU = "src/android/app/src/main/res/menu/menu_in_game.xml"
ONLINE = "src/android/app/src/main/java/dev/lemon/lemon_emu/online/OnlineSession.kt"
LIBRARY = "src/android/app/src/main/java/dev/lemon/lemon_emu/ui/modern/ModernLibraryScreen.kt"

# --- Identity: Citron Reborn -------------------------------------------------
patch(GRADLE, 'applicationId = "dev.lemon.lemon_emulator"',
      'applicationId = "dev.citronreborn.emulator"')
patch(GRADLE, 'manifestPlaceholders += mapOf("appNameBase" to "Lemon")',
      'manifestPlaceholders += mapOf("appNameBase" to "Citron Reborn")')
patch(GRADLE, 'resValue("string", "app_name_suffixed", "Lemon")',
      'resValue("string", "app_name_suffixed", "Citron Reborn")')
patch(GRADLE, 'resValue("string", "app_name", "Lemon$suffix")',
      'resValue("string", "app_name", "Citron Reborn$suffix")')
patch(STRINGS, '<string name="app_name" translatable="false">Lemon</string>',
      '<string name="app_name" translatable="false">Citron Reborn</string>')
patch(SETTINGS, 'linkage, "Lemon", "device_name"',
      'linkage, "Citron Reborn", "device_name"')
# Source link must point at this fork (GPL); upstream credits stay untouched.
patch(STRINGS, "https://git.lemon-emu.org/lemon/Lemon-Project",
      "https://github.com/thaynansusyt-jpg/Citron-Reborn")

# --- No phone-home: updater off ---------------------------------------------
patch(GRADLE, '"-DENABLE_UPDATE_CHECKER=ON"', '"-DENABLE_UPDATE_CHECKER=OFF"')
patch(GRADLE, 'arguments.add("-DENABLE_UPDATE_CHECKER=ON")',
      'arguments.add("-DENABLE_UPDATE_CHECKER=OFF")')

# --- Mali-G610 default profile (the base's own "Speed" values as defaults) --
# 0.75x internal resolution: the single biggest GPU saving on Mali.
patch(SETTINGS, "ResolutionSetup::Res1X", "ResolutionSetup::Res3_4X")
# Bilinear upscale instead of nearest (0.75x looks much better smoothed).
patch(SETTINGS, "ScalingFilter::NearestNeighbor", "ScalingFilter::Bilinear")
# Low GPU accuracy: what Speed mode uses; High is tuned for strong Adreno.
patch(SETTINGS, "GpuAccuracy::High,\n                                                      \"gpu_accuracy\"",
      "GpuAccuracy::Low,\n                                                      \"gpu_accuracy\"")
# Async shader building: less stutter while shaders compile on Mali.
patch(SETTINGS, 'use_asynchronous_shaders{linkage, false, "use_asynchronous_shaders"',
      'use_asynchronous_shaders{linkage, true, "use_asynchronous_shaders"')
# Frame pacing targeted at 30 fps games (Pokemon Sword) instead of Auto/120.
patch(SETTINGS,
      "FramePacingMode::Target_Auto,\n                                                               FramePacingMode::Target_Auto,\n                                                               FramePacingMode::Target_120,",
      "FramePacingMode::Target_30,\n                                                               FramePacingMode::Target_30,\n                                                               FramePacingMode::Target_120,")

# --- Lemon Online + Lemon Cheater: hidden and neutralized -------------------
remove_menu_item(MENU, "menu_lemon_online")
remove_menu_item(MENU, "menu_lemon_cheater")
patch(LIBRARY, "        OnlineButton(LocalFriendsPlaying.current, actions.onOnline)\n", "")
patch(ONLINE, "    fun start() {\n        OnlineRoom.bind()",
      "    fun start() {\n        // Citron Reborn: Lemon Online disabled, never reaches the service.\n        if (true) return\n        OnlineRoom.bind()")
patch(ONLINE, "    fun enable() {\n        if (_busy.value) return",
      "    fun enable() {\n        // Citron Reborn: Lemon Online disabled.\n        if (true) return\n        if (_busy.value) return")

if failures:
    print("\nPATCH FAILURES:", file=sys.stderr)
    for f in failures:
        print(" -", f, file=sys.stderr)
    sys.exit(1)
print("All Citron Reborn patches applied.")
