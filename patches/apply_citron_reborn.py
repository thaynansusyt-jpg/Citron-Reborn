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
VK_PIPELINE_CACHE = "src/video_core/renderer_vulkan/vk_pipeline_cache.cpp"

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
# Async shader building stays OFF (v0.4, Emboar plan): it is a suspect in
# the Smash hang on v0.3, and the point-of-use force below applies even
# with a saved config. Default kept false to match.
patch(SETTINGS, 'use_asynchronous_shaders{linkage, false, "use_asynchronous_shaders"',
      'use_asynchronous_shaders{linkage, false, "use_asynchronous_shaders"')
# Frame pacing targeted at 30 fps games (Pokemon Sword) instead of Auto/120.
patch(SETTINGS,
      "FramePacingMode::Target_Auto,\n                                                               FramePacingMode::Target_Auto,\n                                                               FramePacingMode::Target_120,",
      "FramePacingMode::Target_30,\n                                                               FramePacingMode::Target_30,\n                                                               FramePacingMode::Target_120,")

# --- Version: v0.5-mali ------------------------------------------------------
patch(GRADLE, "versionName = getGitVersion()",
      'versionName = "0.5-mali"')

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

# --- v0.3/v0.4: BCn->ASTC/EAC recompression per game on ARM Mali ------------
# v0.2 test (Mali-G610): Pokemon Sword crashed twice in the Wooloo cutscene;
# v0.3 turned BCn recompression off on ARM Mali entirely. v0.4 (Emboar plan,
# after Smash hung on v0.3): per game. Recompression ON for Super Smash
# Bros. Ultimate (01006A800016E000), OFF for Pokemon Sword/Shield
# (0100ABF008968000 / 01008DB008C2C000) and every other title on ARM Mali,
# keeping the v0.3 behavior as the default. Decided at the point of use via
# Settings::GetCurrentProgramID(), regardless of the saved setting
# (installing over keeps the old config). Textures without recompression
# take the plain BCn decode path (bcn_decode_pass), at more texture memory.
patch(VK_TEXTURE_CACHE,
      """    VideoCore::Surface::SetBcnAstcRecompression(
        !device.IsOptimalBcnSupported() && device.IsOptimalAstcSupported() &&
        Settings::values.bcn_astc_recompression.GetValue());
""",
      """    // Citron Reborn v0.4: BCn recompression per game on ARM Mali (see the
    // v0.4 note in patches/apply_citron_reborn.py). Smash on, Pokemon off.
    const u64 citron_program_id = Settings::GetCurrentProgramID();
    const bool citron_is_smash = citron_program_id == 0x01006A800016E000ULL;
    const bool citron_bcn_recompression_allowed =
        device.GetDriverID() != VK_DRIVER_ID_ARM_PROPRIETARY || citron_is_smash;
    LOG_WARNING(Render_Vulkan,
                "Citron Reborn: program {:016X}, BCn recompression {} on this driver",
                citron_program_id,
                citron_bcn_recompression_allowed ? "allowed" : "disabled");
    VideoCore::Surface::SetBcnAstcRecompression(
        citron_bcn_recompression_allowed && !device.IsOptimalBcnSupported() &&
        device.IsOptimalAstcSupported() &&
        (citron_is_smash || Settings::values.bcn_astc_recompression.GetValue()));
    LOG_WARNING(Render_Vulkan,
                "Citron Reborn v0.5 profile: BCn={} async_shaders=off async_gpu=off "
                "workers=1 resolution={} GPU={} driver={} {:#x}",
                citron_is_smash ? "on(Smash forced)" : "per-game",
                static_cast<int>(Settings::values.resolution_setup.GetValue()),
                device.GetModelName(), device.GetDriverName(),
                device.GetDriverVersion());
""")
patch(VK_TEXTURE_CACHE,
      """    VideoCore::Surface::SetBcnEacRecompression(
        !device.IsOptimalBcnSupported() && device.IsOptimalEtc2Supported() &&
        Settings::values.bcn_astc_recompression.GetValue());
""",
      """    VideoCore::Surface::SetBcnEacRecompression(
        citron_bcn_recompression_allowed && !device.IsOptimalBcnSupported() &&
        device.IsOptimalEtc2Supported() &&
        (citron_is_smash || Settings::values.bcn_astc_recompression.GetValue()));
""")

# --- v0.4: async shaders off + pipeline counter in the log ------------------
# Emboar plan: async stays off (suspect in the Smash hang), pipeline workers
# stay at the serialized minimum from v0.2 (1 worker on ARM Mali; "pipeline
# em 0" = no extra parallel workers, never literally zero, which would
# deadlock), and a counter logs every 128 graphics pipelines created so the
# next device log shows exactly how far compilation got before a hang.
patch(VK_PIPELINE_CACHE,
      "      use_asynchronous_shaders{Settings::values.use_asynchronous_shaders.GetValue()},",
      """      // Citron Reborn v0.4: async shaders forced off (see patch notes).
      use_asynchronous_shaders{false},""")
patch(VK_PIPELINE_CACHE,
      """    bool build_in_parallel) try {
    auto hash = key.Hash();
""",
      """    bool build_in_parallel) try {
    auto hash = key.Hash();
    // Citron Reborn v0.4: pipeline counter for hang diagnosis.
    static std::atomic<u64> citron_pipeline_count{0};
    const u64 citron_count = ++citron_pipeline_count;
    if (citron_count % 32 == 0) {
        LOG_WARNING(Render_Vulkan, "Citron Reborn: {} graphics pipelines created",
                    citron_count);
    }
""")
patch(VK_PIPELINE_CACHE, "#include <algorithm>\n",
      "#include <algorithm>\n#include <atomic>\n")


# --- v0.5: Smash-only diagnosis (1 worker KEPT for isolation) ----------------
# v0.4 (BCn on for Smash, async off, 1 worker) still hung in "Criando
# shaders". Suspect #1 is now a driver deadlock inside the first pipeline
# creation; more workers would only amplify it, so v0.5 keeps exactly
# 1 worker and instead fences vkCreateGraphicsPipelines with before/after
# logs, a watchdog naming the stuck call, and an on-screen diagnostic line
# (ready/building/queue, current hash + elapsed, last stage, no-progress
# time, BCn/async/workers/resolution/GPU/driver). Async GPU is forced off
# at both points of use so the effective profile cannot drift from config.
VK_GRAPHICS_PIPELINE = "src/video_core/renderer_vulkan/vk_graphics_pipeline.cpp"
SHADER_NOTIFY = "src/video_core/shader_notify.h"
NATIVE_CPP = "src/android/app/src/main/jni/native.cpp"
NATIVE_KT = "src/android/app/src/main/java/dev/lemon/lemon_emu/NativeLibrary.kt"
EMULATION_KT = ("src/android/app/src/main/java/dev/lemon/lemon_emu/"
                "fragments/EmulationFragment.kt")

patch("src/video_core/video_core.cpp",
      "    const bool use_async = Settings::values.use_asynchronous_gpu_emulation.GetValue();",
      "    const bool use_async = false; // Citron Reborn v0.5: async GPU forced off")
patch("src/core/core.cpp",
      "        auto const is_async_gpu = Settings::values.use_asynchronous_gpu_emulation.GetValue();",
      "        auto const is_async_gpu = false; // Citron Reborn v0.5: async GPU forced off")

# Diagnostic state shared with the Android overlay via JNI.
patch(SHADER_NOTIFY, "#include <atomic>\n#include <chrono>\n",
      "#include <atomic>\n#include <chrono>\n#include <mutex>\n#include <string>\n")
patch(SHADER_NOTIFY, """    void MarkShaderBuilding() noexcept {
        ++num_building;
    }
""",
      """    void MarkShaderBuilding() noexcept {
        ++num_building;
    }

    [[nodiscard]] int CompleteCount() const noexcept {
        return num_complete.load(std::memory_order::relaxed);
    }
    [[nodiscard]] int BuildingCount() const noexcept {
        return num_building.load(std::memory_order::relaxed);
    }

    // Citron Reborn v0.5: free-form diagnostic line for the stats overlay.
    static void SetCitronDiag(std::string text) {
        std::scoped_lock lock{CitronDiagMutex()};
        CitronDiagStorage() = std::move(text);
    }
    static std::string CitronDiag() {
        std::scoped_lock lock{CitronDiagMutex()};
        return CitronDiagStorage();
    }

private:
    static std::mutex& CitronDiagMutex() {
        static std::mutex mutex;
        return mutex;
    }
    static std::string& CitronDiagStorage() {
        static std::string text{"Citron v0.5 diag: aguardando pipeline"};
        return text;
    }

public:
""")

# Watchdog + before/after logs around vkCreateGraphicsPipelines.
patch(VK_GRAPHICS_PIPELINE, "#include <algorithm>\n#include <cstring>\n",
      "#include <algorithm>\n#include <atomic>\n#include <chrono>\n#include <cstring>\n"
      "#include <memory>\n#include <thread>\n")
patch(VK_GRAPHICS_PIPELINE, "    pipeline = device.GetLogical().CreateGraphicsPipeline({",
      """    // Citron Reborn v0.5: fence the driver call suspected of deadlocking
    // on Mali. Log before/after, watchdog names the stuck call, and the
    // overlay diagnostic shows hash/elapsed/last stage while it runs.
    static std::atomic<u64> citron_vk_started{0};
    static std::atomic<u64> citron_vk_done{0};
    const u64 citron_seq = ++citron_vk_started;
    const auto citron_t0 = std::chrono::steady_clock::now();
    auto citron_finished = std::make_shared<std::atomic<bool>>(false);
    LOG_WARNING(Render_Vulkan,
                "Citron v0.5: vkCreateGraphicsPipelines START #{} hash={:016X} "
                "stages={} done={}",
                citron_seq, key.Hash(), shader_stages.size(), citron_vk_done.load());
    VideoCore::ShaderNotify::SetCitronDiag(
        fmt::format("Citron v0.5 | pipelines prontos {} construindo #{} fila {} | "
                    "hash {:016X} | estagio vkCreateGraphicsPipelines | BCn on "
                    "async off workers 1 | GPU {} driver {}",
                    citron_vk_done.load(), citron_seq,
                    citron_vk_started.load() - citron_vk_done.load(), key.Hash(),
                    device.GetModelName(), device.GetDriverName()));
    std::thread([citron_finished, citron_seq, hash = key.Hash(), citron_t0] {
        for (const int wait_s : {5, 10, 15, 30, 60}) {
            std::this_thread::sleep_for(std::chrono::seconds(wait_s == 5 ? 5 : wait_s - (wait_s == 10 ? 5 : wait_s == 15 ? 10 : wait_s == 30 ? 15 : 30)));
            if (citron_finished->load()) {
                return;
            }
            const auto elapsed = std::chrono::duration_cast<std::chrono::seconds>(
                                     std::chrono::steady_clock::now() - citron_t0)
                                     .count();
            LOG_CRITICAL(Render_Vulkan,
                         "Citron v0.5 WATCHDOG: sem progresso ha {}s, preso em "
                         "vkCreateGraphicsPipelines #{} hash={:016X}",
                         elapsed, citron_seq, hash);
            VideoCore::ShaderNotify::SetCitronDiag(
                fmt::format("Citron v0.5 SEM PROGRESSO {}s | preso em "
                            "vkCreateGraphicsPipelines #{} hash {:016X} | "
                            "BCn on async off workers 1",
                            elapsed, citron_seq, hash));
        }
    }).detach();
    pipeline = device.GetLogical().CreateGraphicsPipeline({""")
patch(VK_GRAPHICS_PIPELINE, """    }, *pipeline_cache);

    // Log graphics pipeline creation""",
      """    }, *pipeline_cache);
    citron_finished->store(true);
    ++citron_vk_done;
    {
        const auto citron_ms = std::chrono::duration_cast<std::chrono::milliseconds>(
                                   std::chrono::steady_clock::now() - citron_t0)
                                   .count();
        LOG_WARNING(Render_Vulkan,
                    "Citron v0.5: vkCreateGraphicsPipelines DONE #{} hash={:016X} "
                    "em {}ms (done={})",
                    citron_seq, key.Hash(), citron_ms, citron_vk_done.load());
        VideoCore::ShaderNotify::SetCitronDiag(
            fmt::format("Citron v0.5 | pipelines prontos {} construindo {} fila {} | "
                        "ultimo hash {:016X} {}ms | estagio ok | BCn on async off "
                        "workers 1 | GPU {} driver {}",
                        citron_vk_done.load(), citron_seq,
                        citron_vk_started.load() - citron_vk_done.load(), key.Hash(),
                        citron_ms, device.GetModelName(), device.GetDriverName()));
    }

    // Log graphics pipeline creation""")

# JNI + Kotlin + overlay line (always shown, updated with the stats poll).
patch(NATIVE_CPP, "jstring Java_dev_lemon_lemon_1emu_NativeLibrary_getCpuBackend",
      """jstring Java_dev_lemon_lemon_1emu_NativeLibrary_getCitronDiag(JNIEnv* env, jclass clazz) {
    return Common::Android::ToJString(env, VideoCore::ShaderNotify::CitronDiag());
}

jstring Java_dev_lemon_lemon_1emu_NativeLibrary_getCpuBackend""")
patch(NATIVE_KT, "    external fun getShadersBuilding(): Int",
      "    external fun getShadersBuilding(): Int\n    external fun getCitronDiag(): String")
patch(EMULATION_KT, "                    binding.showStatsOverlayText.text = sb.toString()",
      """                    if (sb.isNotEmpty()) sb.append("\n")
                    sb.append(NativeLibrary.getCitronDiag())
                    binding.showStatsOverlayText.text = sb.toString()""")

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
