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
VULKAN_DEVICE = "src/video_core/vulkan_common/vulkan_device.cpp"
VK_TEXTURE_CACHE = "src/video_core/renderer_vulkan/vk_texture_cache.cpp"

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

# --- Version: v0.3-mali (workflow env still says 0.1; pin it here) -----------
patch(GRADLE, "versionName = getGitVersion()",
      'versionName = "0.3-mali"')

# --- v0.2 fix: serialize pipeline compilation on ARM Mali -------------------
# Real-device test (Mali-G610, driver 25.0.0): Pokemon Sword lost the Vulkan
# device in the first 3D cutscene, right after a storm of >=640 new pipelines
# compiled by 2 workers in parallel. The base has a has_broken_parallel_
# compiling flag (yuzu heritage) that is never set anywhere; set it for the
# ARM proprietary driver so PipelineCache uses exactly 1 worker. This is a
# code decision by driver, so it applies even with a saved config.ini from
# v0.1 (installing over keeps the old settings; defaults alone would not).
# Async shaders stay on: draws are skipped until their pipeline is ready
# instead of stalling on the single worker.
patch(VULKAN_DEVICE,
      """    has_broken_compute =
        CheckBrokenCompute(properties.driver.driverID, properties.properties.driverVersion) &&
        !Settings::values.enable_compute_pipelines.GetValue();
""",
      """    has_broken_compute =
        CheckBrokenCompute(properties.driver.driverID, properties.properties.driverVersion) &&
        !Settings::values.enable_compute_pipelines.GetValue();

    // Citron Reborn: the ARM Mali driver lost the device under parallel
    // pipeline compilation in the first 3D scene of Pokemon Sword
    // (Mali-G610). Serialize compilation to a single worker.
    has_broken_parallel_compiling = driver_id == VK_DRIVER_ID_ARM_PROPRIETARY;
    if (has_broken_parallel_compiling) {
        LOG_WARNING(Render_Vulkan,
                    "ARM Mali: serializing pipeline compilation (1 worker)");
    }
""")

# --- v0.3 fix: BCn->ASTC/EAC recompression off on ARM Mali ------------------
# v0.2 test (Mali-G610): serializing pipeline compilation removed the
# "Device loss" signature, but Pokemon Sword still crashed twice in the same
# first 3D cutscene (Wooloo), which loads a new heavy texture set. Next
# suspect, one at a time: the GPU compute passes that recompress BCn
# textures to ASTC and BC4/BC5 to EAC. Disable both at the point of use for
# the ARM proprietary driver, regardless of the saved bcn_astc_recompression
# setting (installing over v0.2 keeps the old config; a default change alone
# would not apply). Textures then take the plain BCn decode path that already
# exists for devices without native BCn (bcn_decode_pass), at the cost of
# more texture memory. Async shaders stay on; that is the next test if this
# one still crashes.
patch(VK_TEXTURE_CACHE,
      """    VideoCore::Surface::SetBcnAstcRecompression(
        !device.IsOptimalBcnSupported() && device.IsOptimalAstcSupported() &&
        Settings::values.bcn_astc_recompression.GetValue());
""",
      """    // Citron Reborn: BCn->ASTC/EAC recompression off on ARM Mali (see the
    // v0.3 note in patches/apply_citron_reborn.py). One suspect at a time.
    const bool citron_bcn_recompression_allowed =
        device.GetDriverID() != VK_DRIVER_ID_ARM_PROPRIETARY;
    if (!citron_bcn_recompression_allowed) {
        LOG_WARNING(Render_Vulkan,
                    "ARM Mali: BCn to ASTC/EAC recompression disabled");
    }
    VideoCore::Surface::SetBcnAstcRecompression(
        citron_bcn_recompression_allowed && !device.IsOptimalBcnSupported() &&
        device.IsOptimalAstcSupported() &&
        Settings::values.bcn_astc_recompression.GetValue());
""")
patch(VK_TEXTURE_CACHE,
      """    VideoCore::Surface::SetBcnEacRecompression(
        !device.IsOptimalBcnSupported() && device.IsOptimalEtc2Supported() &&
        Settings::values.bcn_astc_recompression.GetValue());
""",
      """    VideoCore::Surface::SetBcnEacRecompression(
        citron_bcn_recompression_allowed && !device.IsOptimalBcnSupported() &&
        device.IsOptimalEtc2Supported() &&
        Settings::values.bcn_astc_recompression.GetValue());
""")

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
