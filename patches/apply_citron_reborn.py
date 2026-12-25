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


def write_new_file(relpath, content):
    p = ROOT / relpath
    if p.exists():
        failures.append(f"{relpath}: already exists, refusing to overwrite")
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print(f"created {relpath}")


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
VK_SWAPCHAIN = "src/video_core/renderer_vulkan/vk_swapchain.cpp"
VK_PRESENT_MANAGER = "src/video_core/renderer_vulkan/vk_present_manager.cpp"
VK_SCHEDULER = "src/video_core/renderer_vulkan/vk_scheduler.cpp"
NVHOST_GPU = "src/core/hle/service/nvdrv/devices/nvhost_gpu.cpp"
EMULATION_FRAGMENT = (
    "src/android/app/src/main/java/dev/lemon/lemon_emu/fragments/EmulationFragment.kt"
)
CITRON_DIAG = "src/common/citron_diag.h"
SYNCPOINT_MANAGER_H = "src/video_core/host1x/syncpoint_manager.h"
SYNCPOINT_MANAGER_CPP = "src/video_core/host1x/syncpoint_manager.cpp"
NVHOST_CTRL = "src/core/hle/service/nvdrv/devices/nvhost_ctrl.cpp"
VK_MASTER_SEMAPHORE = "src/video_core/renderer_vulkan/vk_master_semaphore.cpp"
VK_FENCE_MANAGER = "src/video_core/renderer_vulkan/vk_fence_manager.cpp"
GPU_CPP = "src/video_core/gpu.cpp"
PULLER = "src/video_core/engines/puller.cpp"
APPLET_MANAGER = "src/core/hle/service/am/applet_manager.cpp"
ACC_CPP = "src/core/hle/service/acc/acc.cpp"
APP_FUNCTIONS = "src/core/hle/service/am/service/application_functions.cpp"
SVC_SYNC = "src/core/hle/kernel/svc/svc_synchronization.cpp"
VSYNC_MANAGER = "src/core/hle/service/vi/vsync_manager.cpp"
BQ_PRODUCER = "src/core/hle/service/nvnflinger/buffer_queue_producer.cpp"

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

# --- Version: v0.8-mali (workflow env still says 0.1; pin it here) -----------
patch(GRADLE, "versionName = getGitVersion()",
      'versionName = "0.8-mali"')

# --- v0.2 fix: serialize pipeline compilation on ARM Mali -------------------
# Real-device test (Mali-G610, driver 25.0.0): Pokemon Sword lost the Vulkan
# device in the first 3D cutscene, right after a storm of >=640 new pipelines
# compiled by 2 workers in parallel. The base has a has_broken_parallel_
# compiling flag (yuzu heritage) that is never set anywhere; set it for the
# ARM proprietary driver so PipelineCache uses exactly 1 worker. This is a
# code decision by driver, so it applies even with a saved config.ini from
# v0.1 (installing over keeps the old settings; defaults alone would not).
# v0.5 (Emboar plan, Smash focus): v0.4 hung identically on Smash with BCn
# on, killing BCn as the suspect. Next suspect is this single serialized
# worker (with async shaders off since v0.4, compilation can stall the
# loading screen). Relax it in a controlled way: exactly 2 workers on ARM
# Mali (the base default, capped here regardless of the saved
# pipeline_worker_count, which can go up to 8), async stays off, counter
# stays. If the counter moves and the screen advances, serialization was
# it; if it hangs with the counter moving, the suspect shifts to
# synchronization/presentation.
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
    // (Mali-G610). v0.2 serialized to 1 worker; v0.5 relaxes to a low cap
    // of 2 workers (Smash hang suspect, see patch notes).
    has_broken_parallel_compiling = driver_id == VK_DRIVER_ID_ARM_PROPRIETARY;
    if (has_broken_parallel_compiling) {
        LOG_WARNING(Render_Vulkan,
                    "ARM Mali: capping pipeline compilation (2 workers)");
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

# --- v0.4/v0.5: async off, pipeline counter, worker cap ---------------------
# Emboar plan: async stays off, a counter logs every 128 graphics pipelines
# created so the device log shows exactly how far compilation got before a
# hang, and v0.5 caps ARM Mali pipeline workers at exactly 2 (relaxing the
# v0.2 single-worker serialization in a controlled way; the saved
# pipeline_worker_count can otherwise reach 8).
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
    if (citron_count % 128 == 0) {
        LOG_WARNING(Render_Vulkan, "Citron Reborn: {} graphics pipelines created",
                    citron_count);
    }
""")
patch(VK_PIPELINE_CACHE, "#include <algorithm>\n",
      "#include <algorithm>\n#include <atomic>\n")
patch(VK_PIPELINE_CACHE,
      "      workers(device.HasBrokenParallelShaderCompiling() ? 1ULL : GetTotalPipelineWorkers(),",
      """      // Citron Reborn v0.5: low cap of 2 pipeline workers on ARM Mali
      // (relaxing the v0.2 single-worker serialization, see patch notes).
      workers(device.HasBrokenParallelShaderCompiling() ? 2ULL : GetTotalPipelineWorkers(),""")

# --- v0.6: watchdog + on-screen diagnosis (Smash hang before pipeline 1) ----
# v0.5 device log (Thaynan, SSB Ultimate): 2 workers active, BCn allowed for
# Smash, async off, but Total Pipeline Count 0 and no graphics pipeline was
# ever created; last useful lines were NVDRV init, then ~40s of silence.
# Serialisation and BCn are dead as suspects at this point. v0.6 changes no
# behaviour (workers stay 2, BCn per game, async off): it only names where
# execution stops. A header-only stage tracker + watchdog thread logs
# BEGIN/END of the candidate calls (NVDRV GPFIFO submit, scheduler queue
# submit, swapchain acquire/present, present-manager copy, pipeline-cache
# disk load), a heartbeat every 10s while no frame has presented, and
# WATCHDOG lines at 30s/60s naming the stuck stage. The loading screen
# shows elapsed time, shader progress/queue and the effective values, so a
# photo of the screen plus the log identifies the stuck call. Success for
# v0.6 is naming the stuck call, even if Smash still does not open.
write_new_file(CITRON_DIAG, '''// SPDX-License-Identifier: GPL-3.0-or-later
// Citron Reborn v0.6 diagnostic stage tracker + watchdog (header-only).
// Behaviour-neutral: it only records which candidate call is in flight so
// the device log names where the Smash hang stops (before pipeline 1).
#pragma once

#include <atomic>
#include <chrono>
#include <cstdint>
#include <thread>

#include "common/common_types.h"
#include "common/logging.h"

namespace Citron::Diag {

inline std::int64_t NowMs() {
    return std::chrono::duration_cast<std::chrono::milliseconds>(
               std::chrono::steady_clock::now().time_since_epoch())
        .count();
}

inline std::atomic<const char*>& StageRef() {
    static std::atomic<const char*> stage{"boot"};
    return stage;
}
inline std::atomic<const char*>& LastCompletedRef() {
    static std::atomic<const char*> last{"none"};
    return last;
}
inline std::atomic<std::int64_t>& StageStartMsRef() {
    static std::atomic<std::int64_t> start{NowMs()};
    return start;
}
inline std::atomic<std::uint64_t>& PipelinesCreatedRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& SubmissionsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& QueueSubmitsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& AcquiresRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& FramesPresentedRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}

inline void SetStage(const char* stage) {
    StageRef().store(stage, std::memory_order_relaxed);
    StageStartMsRef().store(NowMs(), std::memory_order_relaxed);
}

inline void Begin(const char* stage) {
    SetStage(stage);
    LOG_WARNING(Render_Vulkan, "Citron diag: BEGIN {}", stage);
}

inline void End(const char* stage) {
    const std::int64_t age_ms = NowMs() - StageStartMsRef().load(std::memory_order_relaxed);
    LastCompletedRef().store(stage, std::memory_order_relaxed);
    LOG_WARNING(Render_Vulkan,
                "Citron diag: END {} age_ms={} pipelines={} gpfifo_submits={} "
                "queue_submits={} acquires={} frames={}",
                stage, age_ms, PipelinesCreatedRef().load(std::memory_order_relaxed),
                SubmissionsRef().load(std::memory_order_relaxed),
                QueueSubmitsRef().load(std::memory_order_relaxed),
                AcquiresRef().load(std::memory_order_relaxed),
                FramesPresentedRef().load(std::memory_order_relaxed));
    SetStage("idle");
}

// --- v0.7: synchronisation-wait registry ----------------------------------
// v0.6 device log (Smash): 9 GPFIFO submits, queue_submits=1, acquires=0,
// frames=0, pipelines=0, watchdog idle. The game waits for a signal that
// never arrives. v0.7 names that signal: every fence/syncpoint wait that
// is not already satisfied logs kind/id/expected/current, pending guest
// actions are logged at registration, and the heartbeat/watchdog carry
// the most recent wait with its live current value. No signal is forced.
inline std::atomic<const char*>& SyncKindRef() {
    static std::atomic<const char*> kind{"none"};
    return kind;
}
inline std::atomic<std::uint64_t>& SyncIdRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& SyncExpectedRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::int64_t>& SyncStartMsRef() {
    static std::atomic<std::int64_t> value{0};
    return value;
}
inline std::atomic<const std::atomic<std::uint32_t>*>& SyncCurrentPtrRef() {
    static std::atomic<const std::atomic<std::uint32_t>*> value{nullptr};
    return value;
}
inline std::atomic<std::uint64_t>& SyncWaitsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& SyncPendingRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
// --- v0.8: guest (kernel) wait registry + vsync/present counters --------
// v0.7 proved every graphics synchronisation is satisfied (syncpoint to
// 15, NVDRV waits served) and Smash then stops calling services after
// PopLaunchParameter/GetTouchScreenMode/SetPollingMode, frames=0. The
// wait is inside the guest: WaitSynchronization on a kernel event, a
// vsync/present event, or a thread that never wakes. v0.8 registers every
// unsatisfied guest wait (thread id, handles, timeout, start) and the
// watchdog dumps the still-active ones, so the log names the exact guest
// wait. Vsync signals and guest QueueBuffer calls are counted too.
inline std::atomic<std::uint64_t>& VsyncsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& QueueBuffersRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& GuestWaitsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
struct GuestWaitSlot {
    std::atomic<bool> active{false};
    std::atomic<std::uint64_t> thread_id{0};
    std::atomic<std::uint64_t> handle0{0};
    std::atomic<std::uint64_t> handle1{0};
    std::atomic<std::int64_t> num_handles{0};
    std::atomic<std::int64_t> timeout_ns{0};
    std::atomic<std::int64_t> start_ms{0};
};
inline GuestWaitSlot* GuestWaitSlots() {
    static GuestWaitSlot slots[64];
    return slots;
}
inline int NoteGuestWaitBegin(std::uint64_t thread_id, std::uint64_t handle0,
                              std::uint64_t handle1, std::int64_t num_handles,
                              std::int64_t timeout_ns) {
    GuestWaitSlot* slots = GuestWaitSlots();
    for (int i = 0; i < 64; ++i) {
        bool expected = false;
        if (slots[i].active.compare_exchange_strong(expected, true,
                                                    std::memory_order_relaxed)) {
            slots[i].thread_id.store(thread_id, std::memory_order_relaxed);
            slots[i].handle0.store(handle0, std::memory_order_relaxed);
            slots[i].handle1.store(handle1, std::memory_order_relaxed);
            slots[i].num_handles.store(num_handles, std::memory_order_relaxed);
            slots[i].timeout_ns.store(timeout_ns, std::memory_order_relaxed);
            slots[i].start_ms.store(NowMs(), std::memory_order_relaxed);
            ++GuestWaitsRef();
            if (timeout_ns < 0 || timeout_ns > 1000000000LL) {
                LOG_WARNING(Render_Vulkan,
                            "Citron diag GUEST WAIT begin slot={} thread={} handles=[{:#x},{:#x}] "
                            "num_handles={} timeout_ns={} vsyncs={} queue_buffers={} frames={}",
                            i, thread_id, handle0, handle1, num_handles, timeout_ns,
                            VsyncsRef().load(std::memory_order_relaxed),
                            QueueBuffersRef().load(std::memory_order_relaxed),
                            FramesPresentedRef().load(std::memory_order_relaxed));
            }
            return i;
        }
    }
    return -1;
}
inline void NoteGuestWaitEnd(int slot, std::int64_t result, std::int64_t out_index) {
    if (slot < 0 || slot >= 64) {
        return;
    }
    GuestWaitSlot& s = GuestWaitSlots()[slot];
    const std::int64_t age_ms = NowMs() - s.start_ms.load(std::memory_order_relaxed);
    if (age_ms >= 1000 || s.timeout_ns.load(std::memory_order_relaxed) < 0) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag GUEST WAIT end slot={} thread={} handles=[{:#x},{:#x}] "
                    "num_handles={} timeout_ns={} age_ms={} result={:#x} out_index={}",
                    slot, s.thread_id.load(std::memory_order_relaxed),
                    s.handle0.load(std::memory_order_relaxed),
                    s.handle1.load(std::memory_order_relaxed),
                    s.num_handles.load(std::memory_order_relaxed),
                    s.timeout_ns.load(std::memory_order_relaxed), age_ms, result, out_index);
    }
    s.active.store(false, std::memory_order_relaxed);
}
inline void DumpGuestWaits() {
    GuestWaitSlot* slots = GuestWaitSlots();
    int active = 0;
    for (int i = 0; i < 64; ++i) {
        if (slots[i].active.load(std::memory_order_relaxed)) {
            ++active;
            LOG_ERROR(Render_Vulkan,
                      "Citron diag GUEST WAIT ACTIVE slot={} thread={} handles=[{:#x},{:#x}] "
                      "num_handles={} timeout_ns={} age_ms={}",
                      i, slots[i].thread_id.load(std::memory_order_relaxed),
                      slots[i].handle0.load(std::memory_order_relaxed),
                      slots[i].handle1.load(std::memory_order_relaxed),
                      slots[i].num_handles.load(std::memory_order_relaxed),
                      slots[i].timeout_ns.load(std::memory_order_relaxed),
                      NowMs() - slots[i].start_ms.load(std::memory_order_relaxed));
        }
    }
    LOG_ERROR(Render_Vulkan,
              "Citron diag GUEST WAITS summary active={} total={} vsyncs={} queue_buffers={} "
              "acquires={} frames={}",
              active, GuestWaitsRef().load(std::memory_order_relaxed),
              VsyncsRef().load(std::memory_order_relaxed),
              QueueBuffersRef().load(std::memory_order_relaxed),
              AcquiresRef().load(std::memory_order_relaxed),
              FramesPresentedRef().load(std::memory_order_relaxed));
}

inline std::atomic<std::uint64_t>& SyncLogBudgetRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}

inline bool SyncLogAllowed() {
    return ++SyncLogBudgetRef() <= 512;
}

inline std::int64_t NoteSyncWait(const char* kind, std::uint64_t id, std::uint64_t expected,
                                 const std::atomic<std::uint32_t>* current_ptr) {
    const std::int64_t start = NowMs();
    SyncKindRef().store(kind, std::memory_order_relaxed);
    SyncIdRef().store(id, std::memory_order_relaxed);
    SyncExpectedRef().store(expected, std::memory_order_relaxed);
    SyncStartMsRef().store(start, std::memory_order_relaxed);
    SyncCurrentPtrRef().store(current_ptr, std::memory_order_relaxed);
    const std::uint64_t waits = ++SyncWaitsRef();
    if (SyncLogAllowed()) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag SYNC WAIT kind={} id={} expected={} current={} waits={} "
                    "gpfifo_submits={} queue_submits={} acquires={} frames={}",
                    kind, id, expected,
                    current_ptr ? current_ptr->load(std::memory_order_acquire) : 0, waits,
                    SubmissionsRef().load(std::memory_order_relaxed),
                    QueueSubmitsRef().load(std::memory_order_relaxed),
                    AcquiresRef().load(std::memory_order_relaxed),
                    FramesPresentedRef().load(std::memory_order_relaxed));
    }
    return start;
}

inline void NoteSyncWaitDone(const char* kind, std::uint64_t id, std::uint64_t expected,
                             std::int64_t start_ms) {
    if (SyncLogAllowed()) {
        LOG_WARNING(Render_Vulkan, "Citron diag SYNC WAIT DONE kind={} id={} expected={} age_ms={}",
                    kind, id, expected, NowMs() - start_ms);
    }
}

inline void NoteSyncPending(const char* kind, std::uint64_t id, std::uint64_t expected,
                            std::uint64_t current) {
    const std::uint64_t pending = ++SyncPendingRef();
    SyncKindRef().store(kind, std::memory_order_relaxed);
    SyncIdRef().store(id, std::memory_order_relaxed);
    SyncExpectedRef().store(expected, std::memory_order_relaxed);
    SyncStartMsRef().store(NowMs(), std::memory_order_relaxed);
    if (SyncLogAllowed()) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag SYNC PENDING kind={} id={} expected={} current={} pending={} "
                    "gpfifo_submits={} queue_submits={} acquires={} frames={}",
                    kind, id, expected, current, pending,
                    SubmissionsRef().load(std::memory_order_relaxed),
                    QueueSubmitsRef().load(std::memory_order_relaxed),
                    AcquiresRef().load(std::memory_order_relaxed),
                    FramesPresentedRef().load(std::memory_order_relaxed));
    }
}

inline void NoteSyncIncrement(const char* kind, std::uint64_t id, std::uint64_t new_value) {
    if (SyncLogAllowed()) {
        LOG_WARNING(Render_Vulkan, "Citron diag SYNC INC kind={} id={} value={}", kind, id,
                    new_value);
    }
}

inline std::uint64_t SyncCurrentValue() {
    const auto* ptr = SyncCurrentPtrRef().load(std::memory_order_relaxed);
    return ptr ? ptr->load(std::memory_order_acquire) : 0;
}

inline void StartWatchdog() {
    static std::atomic<bool> started{false};
    if (started.exchange(true, std::memory_order_relaxed)) {
        return;
    }
    std::thread([] {
        std::int64_t reported_30_start = -1;
        std::int64_t reported_60_start = -1;
        for (std::uint64_t tick = 1;; ++tick) {
            std::this_thread::sleep_for(std::chrono::seconds(5));
            const char* stage = StageRef().load(std::memory_order_relaxed);
            const std::int64_t start = StageStartMsRef().load(std::memory_order_relaxed);
            const std::int64_t age_ms = NowMs() - start;
            const std::uint64_t frames =
                FramesPresentedRef().load(std::memory_order_relaxed);
            if (age_ms >= 30000 && reported_30_start != start) {
                reported_30_start = start;
                LOG_ERROR(Render_Vulkan,
                          "Citron diag WATCHDOG 30s: stuck in stage={} age_ms={} "
                          "last_completed={} pipelines={} gpfifo_submits={} "
                          "queue_submits={} acquires={} frames={} sync_kind={} sync_id={} "
                          "sync_expected={} sync_current={} sync_age_ms={} sync_waits={} "
                          "sync_pending={}",
                          stage, age_ms,
                          LastCompletedRef().load(std::memory_order_relaxed),
                          PipelinesCreatedRef().load(std::memory_order_relaxed),
                          SubmissionsRef().load(std::memory_order_relaxed),
                          QueueSubmitsRef().load(std::memory_order_relaxed),
                          AcquiresRef().load(std::memory_order_relaxed), frames,
                          SyncKindRef().load(std::memory_order_relaxed),
                          SyncIdRef().load(std::memory_order_relaxed),
                          SyncExpectedRef().load(std::memory_order_relaxed), SyncCurrentValue(),
                          NowMs() - SyncStartMsRef().load(std::memory_order_relaxed),
                          SyncWaitsRef().load(std::memory_order_relaxed),
                          SyncPendingRef().load(std::memory_order_relaxed));
                DumpGuestWaits();
            }
            if (age_ms >= 60000 && reported_60_start != start) {
                reported_60_start = start;
                LOG_ERROR(Render_Vulkan,
                          "Citron diag WATCHDOG 60s: stuck in stage={} age_ms={} "
                          "last_completed={} pipelines={} gpfifo_submits={} "
                          "queue_submits={} acquires={} frames={} sync_kind={} sync_id={} "
                          "sync_expected={} sync_current={} sync_age_ms={} sync_waits={} "
                          "sync_pending={}",
                          stage, age_ms,
                          LastCompletedRef().load(std::memory_order_relaxed),
                          PipelinesCreatedRef().load(std::memory_order_relaxed),
                          SubmissionsRef().load(std::memory_order_relaxed),
                          QueueSubmitsRef().load(std::memory_order_relaxed),
                          AcquiresRef().load(std::memory_order_relaxed), frames,
                          SyncKindRef().load(std::memory_order_relaxed),
                          SyncIdRef().load(std::memory_order_relaxed),
                          SyncExpectedRef().load(std::memory_order_relaxed), SyncCurrentValue(),
                          NowMs() - SyncStartMsRef().load(std::memory_order_relaxed),
                          SyncWaitsRef().load(std::memory_order_relaxed),
                          SyncPendingRef().load(std::memory_order_relaxed));
                DumpGuestWaits();
            }
            if (tick % 2 == 0 && (frames == 0 || age_ms >= 10000)) {
                LOG_WARNING(Render_Vulkan,
                            "Citron diag heartbeat: stage={} age_ms={} "
                            "last_completed={} pipelines={} gpfifo_submits={} "
                            "queue_submits={} acquires={} frames={} sync_kind={} sync_id={} "
                            "sync_expected={} sync_current={} sync_age_ms={} sync_waits={} "
                            "sync_pending={}",
                            stage, age_ms,
                            LastCompletedRef().load(std::memory_order_relaxed),
                            PipelinesCreatedRef().load(std::memory_order_relaxed),
                            SubmissionsRef().load(std::memory_order_relaxed),
                            QueueSubmitsRef().load(std::memory_order_relaxed),
                            AcquiresRef().load(std::memory_order_relaxed), frames,
                            SyncKindRef().load(std::memory_order_relaxed),
                            SyncIdRef().load(std::memory_order_relaxed),
                            SyncExpectedRef().load(std::memory_order_relaxed), SyncCurrentValue(),
                            NowMs() - SyncStartMsRef().load(std::memory_order_relaxed),
                            SyncWaitsRef().load(std::memory_order_relaxed),
                            SyncPendingRef().load(std::memory_order_relaxed));
                if (frames == 0) {
                    DumpGuestWaits();
                }
            }
        }
    }).detach();
}

} // namespace Citron::Diag
''')

# GPU identity + effective async values + watchdog start (device creation).
patch(VULKAN_DEVICE, '#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/settings.h"\n')
patch(VULKAN_DEVICE,
      "    const VkDriverId driver_id = properties.driver.driverID;\n",
      """    const VkDriverId driver_id = properties.driver.driverID;

    // Citron Reborn v0.6: name the GPU/driver and the effective async
    // values in the log, and start the hang watchdog (see patch notes).
    Citron::Diag::StartWatchdog();
    Citron::Diag::Begin("vulkan-device-init");
    LOG_WARNING(Render_Vulkan,
                "Citron diag GPU: name={} vendor={:#x} device={:#x} driver_id={} "
                "driver_version={:#x} api={}.{}.{} async_gpu_setting={} "
                "async_shaders_setting={} async_shaders_effective=false "
                "async_presentation_setting={} workers_mali=2",
                properties.properties.deviceName, properties.properties.vendorID,
                properties.properties.deviceID, static_cast<int>(driver_id),
                properties.properties.driverVersion,
                VK_VERSION_MAJOR(properties.properties.apiVersion),
                VK_VERSION_MINOR(properties.properties.apiVersion),
                VK_VERSION_PATCH(properties.properties.apiVersion),
                Settings::values.use_asynchronous_gpu_emulation.GetValue(),
                Settings::values.use_asynchronous_shaders.GetValue(),
                Settings::values.async_presentation.GetValue());
""")

# Pipeline cache: shared counter + disk-load begin/end.
patch(VK_PIPELINE_CACHE, '#include "common/alignment.h"\n',
      '#include "common/alignment.h"\n#include "common/citron_diag.h"\n')
patch(VK_PIPELINE_CACHE,
      """    // Citron Reborn v0.4: pipeline counter for hang diagnosis.
    static std::atomic<u64> citron_pipeline_count{0};
    const u64 citron_count = ++citron_pipeline_count;
""",
      """    // Citron Reborn v0.4/v0.6: pipeline counter for hang diagnosis,
    // shared with the watchdog heartbeat.
    const u64 citron_count = ++Citron::Diag::PipelinesCreatedRef();
    if (citron_count == 1) {
        LOG_WARNING(Render_Vulkan, "Citron diag: FIRST graphics pipeline created");
    }
""")
patch(VK_PIPELINE_CACHE,
      """void PipelineCache::LoadDiskResources(u64 title_id, std::stop_token stop_loading,
                                      const VideoCore::DiskResourceLoadCallback& callback) {
    if (title_id == 0) {
        return;
    }
""",
      """void PipelineCache::LoadDiskResources(u64 title_id, std::stop_token stop_loading,
                                      const VideoCore::DiskResourceLoadCallback& callback) {
    // Citron Reborn v0.6: name this stage for the watchdog.
    Citron::Diag::Begin("pipeline-cache-load-disk");
    if (title_id == 0) {
        Citron::Diag::End("pipeline-cache-load-disk");
        return;
    }
""")
patch(VK_PIPELINE_CACHE,
      """    if (state.statistics) {
        state.statistics->Report();
    }
}
""",
      """    if (state.statistics) {
        state.statistics->Report();
    }
    Citron::Diag::End("pipeline-cache-load-disk");
}
""")

# Swapchain acquire/present: first-call naming, counters after that.
patch(VK_SWAPCHAIN, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(VK_SWAPCHAIN,
      """bool Swapchain::AcquireNextImage() {
    const VkResult result = device.GetLogical().AcquireNextImageKHR(
""",
      """bool Swapchain::AcquireNextImage() {
    // Citron Reborn v0.6: name the acquire wait for the watchdog.
    if (++Citron::Diag::AcquiresRef() == 1) {
        Citron::Diag::Begin("swapchain-acquire-next-image-first");
    } else {
        Citron::Diag::SetStage("swapchain-acquire-next-image");
    }
    const VkResult result = device.GetLogical().AcquireNextImageKHR(
""")
patch(VK_SWAPCHAIN,
      """    resource_ticks[image_index] = scheduler.CurrentTick();

    return is_suboptimal || is_outdated;
}
""",
      """    resource_ticks[image_index] = scheduler.CurrentTick();

    if (Citron::Diag::AcquiresRef().load(std::memory_order_relaxed) == 1) {
        Citron::Diag::End("swapchain-acquire-next-image-first");
    } else {
        Citron::Diag::SetStage("idle");
    }
    return is_suboptimal || is_outdated;
}
""")
patch(VK_SWAPCHAIN,
      """void Swapchain::Present(VkSemaphore render_semaphore) {
    const auto present_queue{device.GetPresentQueue()};
""",
      """void Swapchain::Present(VkSemaphore render_semaphore) {
    // Citron Reborn v0.6: name the present call for the watchdog.
    if (Citron::Diag::FramesPresentedRef().load(std::memory_order_relaxed) == 0) {
        Citron::Diag::Begin("swapchain-present-first");
    } else {
        Citron::Diag::SetStage("swapchain-present");
    }
    const auto present_queue{device.GetPresentQueue()};
""")
patch(VK_SWAPCHAIN,
      """    ++frame_index;
    if (frame_index >= image_count) {
        frame_index = 0;
    }
}
""",
      """    ++frame_index;
    if (frame_index >= image_count) {
        frame_index = 0;
    }
    if (++Citron::Diag::FramesPresentedRef() == 1) {
        Citron::Diag::End("swapchain-present-first");
    } else {
        Citron::Diag::SetStage("idle");
    }
}
""")

# Present manager: effective async presentation + copy stage.
patch(VK_PRESENT_MANAGER, '#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/settings.h"\n')
patch(VK_PRESENT_MANAGER,
      """    , use_present_thread{Settings::values.async_presentation.GetValue()}
{
    SetImageCount();
""",
      """    , use_present_thread{Settings::values.async_presentation.GetValue()}
{
    // Citron Reborn v0.6: effective presentation mode in the log.
    LOG_WARNING(Render_Vulkan,
                "Citron diag: async_presentation_effective={} use_present_thread={}",
                Settings::values.async_presentation.GetValue(), use_present_thread);
    Citron::Diag::Begin("present-manager-init");
    SetImageCount();
""")
patch(VK_PRESENT_MANAGER,
      """void PresentManager::CopyToSwapchainImpl(Frame* frame) {

    // If the size of the incoming frames has changed, recreate the swapchain
""",
      """void PresentManager::CopyToSwapchainImpl(Frame* frame) {
    // Citron Reborn v0.6: name the copy/present stage for the watchdog.
    if (Citron::Diag::FramesPresentedRef().load(std::memory_order_relaxed) == 0) {
        Citron::Diag::Begin("present-copy-to-swapchain-first");
    } else {
        Citron::Diag::SetStage("present-copy-to-swapchain");
    }

    // If the size of the incoming frames has changed, recreate the swapchain
""")
patch(VK_PRESENT_MANAGER,
      """    // Present
    swapchain.Present(render_semaphore);
}
""",
      """    // Present
    swapchain.Present(render_semaphore);
    if (Citron::Diag::FramesPresentedRef().load(std::memory_order_relaxed) <= 1) {
        Citron::Diag::End("present-copy-to-swapchain-first");
    } else {
        Citron::Diag::SetStage("idle");
    }
}
""")

# Scheduler: worker execution + first queue submit.
patch(VK_SCHEDULER, '#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/settings.h"\n')
patch(VK_SCHEDULER,
      """            const bool has_submit = work->HasSubmit();
            work->ExecuteAll(current_cmdbuf, current_upload_cmdbuf);
""",
      """            const bool has_submit = work->HasSubmit();
            // Citron Reborn v0.6: name worker execution for the watchdog.
            if (Citron::Diag::QueueSubmitsRef().load(std::memory_order_relaxed) == 0) {
                Citron::Diag::Begin("scheduler-worker-execute-first");
            } else {
                Citron::Diag::SetStage("scheduler-worker-execute");
            }
            work->ExecuteAll(current_cmdbuf, current_upload_cmdbuf);
            if (Citron::Diag::QueueSubmitsRef().load(std::memory_order_relaxed) == 0) {
                Citron::Diag::End("scheduler-worker-execute-first");
            } else {
                Citron::Diag::SetStage("idle");
            }
""")
patch(VK_SCHEDULER,
      """        std::scoped_lock lock{submit_mutex};
        switch (const VkResult result = master_semaphore->SubmitQueue(
""",
      """        std::scoped_lock lock{submit_mutex};
        // Citron Reborn v0.6: name the first queue submission.
        if (++Citron::Diag::QueueSubmitsRef() == 1) {
            Citron::Diag::Begin("scheduler-queue-submit-first");
        } else {
            Citron::Diag::SetStage("scheduler-queue-submit");
        }
        switch (const VkResult result = master_semaphore->SubmitQueue(
""")

# NVDRV: first GPFIFO submission (guest -> GPU) naming.
patch(NVHOST_GPU, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(NVHOST_GPU,
      """NvResult nvhost_gpu::SubmitGPFIFOImpl(IoctlSubmitGpfifo& params, Tegra::CommandList&& entries) {
    LOG_TRACE(Service_NVDRV, "called, gpfifo={:X}, num_entries={:X}, flags={:X}", params.address,
              params.num_entries, params.flags.raw);
""",
      """NvResult nvhost_gpu::SubmitGPFIFOImpl(IoctlSubmitGpfifo& params, Tegra::CommandList&& entries) {
    // Citron Reborn v0.6: name the guest GPU submission for the watchdog.
    if (++Citron::Diag::SubmissionsRef() == 1) {
        Citron::Diag::Begin("nvdrv-submit-gpfifo-first");
        LOG_WARNING(Render_Vulkan,
                    "Citron diag: FIRST NVDRV GPFIFO submit num_entries={} flags={:#x}",
                    params.num_entries, params.flags.raw);
    } else {
        Citron::Diag::SetStage("nvdrv-submit-gpfifo");
    }
    LOG_TRACE(Service_NVDRV, "called, gpfifo={:X}, num_entries={:X}, flags={:X}", params.address,
              params.num_entries, params.flags.raw);
""")
patch(NVHOST_GPU,
      """    flags.raw = 0;

    return NvResult::Success;
}
""",
      """    flags.raw = 0;

    if (Citron::Diag::SubmissionsRef().load(std::memory_order_relaxed) == 1) {
        Citron::Diag::End("nvdrv-submit-gpfifo-first");
    } else {
        Citron::Diag::SetStage("idle");
    }
    return NvResult::Success;
}
""")

# Loading-screen diagnosis (Kotlin): elapsed, shader progress/queue and the
# effective values, refreshed every second while the loading card is up, so
# a photo of the screen carries the diagnosis. No new JNI.
patch(EMULATION_FRAGMENT,
      """        binding.loadingTitle.isSelected = true
        binding.loadingText.isSelected = true
""",
      """        binding.loadingTitle.isSelected = true
        binding.loadingText.isSelected = true
        // Citron Reborn v0.6: on-screen diagnosis while loading. Shows
        // elapsed time, shader progress/queue and the effective values so
        // a photo of this screen plus the log names where it is stuck.
        val citronDiagStart = SystemClock.elapsedRealtime()
        val citronDiagRunnable = object : Runnable {
            override fun run() {
                val b = _binding ?: return
                // Keep ticking even if the card is not up yet; only write
                // while it is visible and emulation is not stopping.
                if (b.loadingIndicator.visibility == View.VISIBLE &&
                    !emulationViewModel.isEmulationStopping.value
                ) {
                val elapsedSec = (SystemClock.elapsedRealtime() - citronDiagStart) / 1000
                val building = try {
                    NativeLibrary.getShadersBuilding()
                } catch (e: Exception) {
                    -1
                }
                val progress = emulationViewModel.shaderProgress.value
                val total = emulationViewModel.totalShaders.value
                val stage = emulationViewModel.shaderMessage.value
                b.loadingText.text =
                    "Citron diag v0.8 | tempo ${elapsedSec}s | shaders $progress/$total" +
                        " | fila $building | etapa: $stage" +
                        " | workers=2 BCn=Smash-on async=off"
                }
                handler.postDelayed(this, 1000)
            }
        }
        handler.postDelayed(citronDiagRunnable, 1000)
""")

# --- v0.7: instrument synchronisation waits (signal that never arrives) ----
# v0.6 device log (Thaynan, SSB Ultimate): watchdog idle after 9 GPFIFO
# submits, queue_submits=1, acquires=0, frames=0, pipelines=0. Emboar
# triage: the game waits for a synchronisation signal that never fires.
# v0.7 changes no behaviour and forces no signal: it logs every unsatisfied
# fence/syncpoint wait (kind/id/expected/current), every pending guest/host
# action registration, NVDRV event waits, timeline-semaphore waits and GPU
# sync-operation waits, so the log names exactly which signal is awaited.
# The applet session (which works, 128/256 pipelines) is the comparison.
# Workers stay 2, BCn per game, async off. Success: name the awaited
# synchronisation; v0.8 tests the workaround.

# Syncpoint manager: pending actions (header wrappers) + waits/increments.
patch(SYNCPOINT_MANAGER_H, '#include "common/common_types.h"\n',
      '#include "common/citron_diag.h"\n#include "common/common_types.h"\n')
patch(SYNCPOINT_MANAGER_H,
      """    template <typename Func>
    ActionHandle RegisterGuestAction(u32 syncpoint_id, u32 expected_value, Func&& action) {
        return RegisterAction(syncpoints_guest[syncpoint_id], guest_action_storage[syncpoint_id],
                              expected_value, std::move(action));
    }
""",
      """    template <typename Func>
    ActionHandle RegisterGuestAction(u32 syncpoint_id, u32 expected_value, Func&& action) {
        // Citron Reborn v0.7: name pending guest syncpoint actions.
        if (!IsReadyGuest(syncpoint_id, expected_value)) {
            Citron::Diag::NoteSyncPending("syncpoint-guest-action", syncpoint_id, expected_value,
                                          GetGuestSyncpointValue(syncpoint_id));
        }
        return RegisterAction(syncpoints_guest[syncpoint_id], guest_action_storage[syncpoint_id],
                              expected_value, std::move(action));
    }
""")
patch(SYNCPOINT_MANAGER_H,
      """    template <typename Func>
    ActionHandle RegisterHostAction(u32 syncpoint_id, u32 expected_value, Func&& action) {
        return RegisterAction(syncpoints_host[syncpoint_id], host_action_storage[syncpoint_id],
                              expected_value, std::move(action));
    }
""",
      """    template <typename Func>
    ActionHandle RegisterHostAction(u32 syncpoint_id, u32 expected_value, Func&& action) {
        // Citron Reborn v0.7: name pending host syncpoint actions.
        if (!IsReadyHost(syncpoint_id, expected_value)) {
            Citron::Diag::NoteSyncPending("syncpoint-host-action", syncpoint_id, expected_value,
                                          GetHostSyncpointValue(syncpoint_id));
        }
        return RegisterAction(syncpoints_host[syncpoint_id], host_action_storage[syncpoint_id],
                              expected_value, std::move(action));
    }
""")
patch(SYNCPOINT_MANAGER_CPP, '#include "video_core/host1x/syncpoint_manager.h"\n',
      '#include "common/citron_diag.h"\n#include "video_core/host1x/syncpoint_manager.h"\n')
patch(SYNCPOINT_MANAGER_CPP,
      """void SyncpointManager::IncrementGuest(u32 syncpoint_id) {
    Increment(syncpoints_guest[syncpoint_id], wait_guest_cv, guest_action_storage[syncpoint_id]);
}

void SyncpointManager::IncrementHost(u32 syncpoint_id) {
    Increment(syncpoints_host[syncpoint_id], wait_host_cv, host_action_storage[syncpoint_id]);
}
""",
      """void SyncpointManager::IncrementGuest(u32 syncpoint_id) {
    Increment(syncpoints_guest[syncpoint_id], wait_guest_cv, guest_action_storage[syncpoint_id]);
    Citron::Diag::NoteSyncIncrement("syncpoint-guest", syncpoint_id,
                                    GetGuestSyncpointValue(syncpoint_id));
}

void SyncpointManager::IncrementHost(u32 syncpoint_id) {
    Increment(syncpoints_host[syncpoint_id], wait_host_cv, host_action_storage[syncpoint_id]);
    Citron::Diag::NoteSyncIncrement("syncpoint-host", syncpoint_id,
                                    GetHostSyncpointValue(syncpoint_id));
}
""")
patch(SYNCPOINT_MANAGER_CPP,
      """void SyncpointManager::WaitGuest(u32 syncpoint_id, u32 expected_value) {
    Wait(syncpoints_guest[syncpoint_id], wait_guest_cv, expected_value);
}

void SyncpointManager::WaitHost(u32 syncpoint_id, u32 expected_value) {
    Wait(syncpoints_host[syncpoint_id], wait_host_cv, expected_value);
}
""",
      """void SyncpointManager::WaitGuest(u32 syncpoint_id, u32 expected_value) {
    // Citron Reborn v0.7: name unsatisfied syncpoint waits.
    std::int64_t diag_start = 0;
    if (!IsReadyGuest(syncpoint_id, expected_value)) {
        diag_start = Citron::Diag::NoteSyncWait("syncpoint-guest-wait", syncpoint_id,
                                                expected_value, &syncpoints_guest[syncpoint_id]);
    }
    Wait(syncpoints_guest[syncpoint_id], wait_guest_cv, expected_value);
    if (diag_start != 0) {
        Citron::Diag::NoteSyncWaitDone("syncpoint-guest-wait", syncpoint_id, expected_value,
                                       diag_start);
    }
}

void SyncpointManager::WaitHost(u32 syncpoint_id, u32 expected_value) {
    std::int64_t diag_start = 0;
    if (!IsReadyHost(syncpoint_id, expected_value)) {
        diag_start = Citron::Diag::NoteSyncWait("syncpoint-host-wait", syncpoint_id,
                                                expected_value, &syncpoints_host[syncpoint_id]);
    }
    Wait(syncpoints_host[syncpoint_id], wait_host_cv, expected_value);
    if (diag_start != 0) {
        Citron::Diag::NoteSyncWaitDone("syncpoint-host-wait", syncpoint_id, expected_value,
                                       diag_start);
    }
}
""")

# NVDRV event wait ioctl: what the guest asks to wait on, with live values.
patch(NVHOST_CTRL, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(NVHOST_CTRL,
      """    const u32 fence_id = static_cast<u32>(params.fence.id);

    if (fence_id >= MaxSyncPoints) {
""",
      """    const u32 fence_id = static_cast<u32>(params.fence.id);

    // Citron Reborn v0.7: name every guest event wait with live values.
    if (fence_id < MaxSyncPoints) {
        auto& diag_syncpoints = system.Host1x().GetSyncpointManager();
        Citron::Diag::NoteSyncPending(
            is_allocation ? "nvdrv-event-wait-alloc" : "nvdrv-event-wait", fence_id,
            params.fence.value, diag_syncpoints.GetHostSyncpointValue(fence_id));
        if (Citron::Diag::SyncLogAllowed()) {
            LOG_WARNING(Render_Vulkan,
                        "Citron diag NVDRV event wait syncpt={} threshold={} timeout={} "
                        "host_value={} guest_value={} is_allocation={}",
                        fence_id, params.fence.value, params.timeout,
                        diag_syncpoints.GetHostSyncpointValue(fence_id),
                        diag_syncpoints.GetGuestSyncpointValue(fence_id), is_allocation);
        }
    }

    if (fence_id >= MaxSyncPoints) {
""")

# Timeline semaphore wait (host GPU fence): tick awaited vs GPU tick.
patch(VK_MASTER_SEMAPHORE, '#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/settings.h"\n')
patch(VK_MASTER_SEMAPHORE,
      """    // No need to wait if the GPU is ahead of the tick
    if (IsFree(tick)) {
        return;
    }

    // Update the GPU tick and try again
    Refresh();

    if (IsFree(tick)) {
        return;
    }

    // If none of the above is hit, fallback to a regular wait
    while (!semaphore.Wait(tick)) {
    }

    Refresh();
}
""",
      """    // No need to wait if the GPU is ahead of the tick
    if (IsFree(tick)) {
        return;
    }

    // Update the GPU tick and try again
    Refresh();

    if (IsFree(tick)) {
        return;
    }

    // Citron Reborn v0.7: name the timeline tick being awaited.
    const std::int64_t diag_start =
        Citron::Diag::NoteSyncWait("vulkan-timeline-wait", tick, tick, nullptr);
    if (Citron::Diag::SyncLogAllowed()) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag timeline wait tick={} gpu_tick={} current_tick={}", tick,
                    gpu_tick.load(std::memory_order_acquire),
                    current_tick.load(std::memory_order_acquire));
    }
    // If none of the above is hit, fallback to a regular wait
    while (!semaphore.Wait(tick)) {
    }

    Refresh();
    Citron::Diag::NoteSyncWaitDone("vulkan-timeline-wait", tick, tick, diag_start);
}
""")

# Inner fence wait: scheduler tick awaited vs current tick.
patch(VK_FENCE_MANAGER, '#include <memory>\n',
      '#include <memory>\n\n#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(VK_FENCE_MANAGER,
      """void InnerFence::Wait() {
    if (is_stubbed) {
        return;
    }
    scheduler.Wait(wait_tick);
}
""",
      """void InnerFence::Wait() {
    if (is_stubbed) {
        return;
    }
    // Citron Reborn v0.7: name unsatisfied fence waits.
    std::int64_t diag_start = 0;
    if (!scheduler.IsFree(wait_tick)) {
        diag_start = Citron::Diag::NoteSyncWait("vulkan-fence-wait", wait_tick, wait_tick, nullptr);
        if (Citron::Diag::SyncLogAllowed()) {
            LOG_WARNING(Render_Vulkan, "Citron diag fence wait wait_tick={} current_tick={}",
                        wait_tick, scheduler.CurrentTick());
        }
    }
    scheduler.Wait(wait_tick);
    if (diag_start != 0) {
        Citron::Diag::NoteSyncWaitDone("vulkan-fence-wait", wait_tick, wait_tick, diag_start);
    }
}
""")

# GPU sync-operation wait (host-side fence queue) + puller fence acquire.
patch(GPU_CPP, '#include "video_core/host1x/syncpoint_manager.h"\n',
      '#include "common/citron_diag.h"\n#include "video_core/host1x/syncpoint_manager.h"\n')
patch(GPU_CPP,
      """    void WaitForSyncOperation(const u64 fence) {
        std::unique_lock lck{sync_request_mutex};
        sync_request_cv.wait(lck, [this, fence] { return CurrentSyncRequestFence() >= fence; });
    }
""",
      """    void WaitForSyncOperation(const u64 fence) {
        // Citron Reborn v0.7: name unsatisfied GPU sync-operation waits.
        std::int64_t diag_start = 0;
        if (CurrentSyncRequestFence() < fence) {
            diag_start =
                Citron::Diag::NoteSyncWait("gpu-sync-operation-wait", fence, fence, nullptr);
            if (Citron::Diag::SyncLogAllowed()) {
                LOG_WARNING(Render_Vulkan,
                            "Citron diag gpu sync wait fence={} current_fence={}", fence,
                            CurrentSyncRequestFence());
            }
        }
        std::unique_lock lck{sync_request_mutex};
        sync_request_cv.wait(lck, [this, fence] { return CurrentSyncRequestFence() >= fence; });
        if (diag_start != 0) {
            Citron::Diag::NoteSyncWaitDone("gpu-sync-operation-wait", fence, fence, diag_start);
        }
    }
""")
patch(PULLER, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(PULLER,
      """        auto& syncpoints = dma_pusher.system.GPU().Host1x().GetSyncpointManager();
        if (!syncpoints.IsReadyGuest(regs.fence_action.syncpoint_id, regs.fence_value)) {
            dma_pusher.rasterizer->ReleaseFences();
        }
""",
      """        auto& syncpoints = dma_pusher.system.GPU().Host1x().GetSyncpointManager();
        if (!syncpoints.IsReadyGuest(regs.fence_action.syncpoint_id, regs.fence_value)) {
            // Citron Reborn v0.7: guest stream fence acquire not ready.
            Citron::Diag::NoteSyncPending(
                "puller-fence-acquire", regs.fence_action.syncpoint_id, regs.fence_value,
                syncpoints.GetGuestSyncpointValue(regs.fence_action.syncpoint_id));
            dma_pusher.rasterizer->ReleaseFences();
        }
""")


# Applet/service waits (Emboar adjustment, Thaynan Mii hypothesis): the v0.6
# log has NO Mii/applet launch call near the end (only mii_edit_applet_mode
# config lines, an ACC InitializeApplicationInfoBase warning at 13.674s
# followed by AM PopLaunchParameter, SET and HID SetPollingMode, then
# silence) -- the Mii hypothesis dies with that evidence unless a launch
# appears. Still, name applet/service entry+exit so any unreturned call
# shows in the v0.7 log next to the sync waits.
patch(APPLET_MANAGER, '#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/settings.h"\n')
patch(APPLET_MANAGER,
      """    applet->program_id = params.program_id;
    applet->applet_id = params.applet_id;
""",
      """    applet->program_id = params.program_id;
    applet->applet_id = params.applet_id;
    // Citron Reborn v0.7: name every applet launch (incl. MiiEdit).
    Citron::Diag::NoteSyncPending("applet-launch", static_cast<u64>(params.applet_id),
                                  params.program_id, 0);
    if (Citron::Diag::SyncLogAllowed()) {
        LOG_WARNING(Render_Vulkan, "Citron diag applet launch applet_id={} program_id={:#x}",
                    static_cast<u64>(params.applet_id), params.program_id);
    }
""")
patch(ACC_CPP, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(ACC_CPP,
      """Result Module::Interface::InitializeApplicationInfoBase() {
    if (application_info) {
""",
      """Result Module::Interface::InitializeApplicationInfoBase() {
    // Citron Reborn v0.7: account service entry/exit naming.
    Citron::Diag::NoteSyncPending("acc-initialize-application-info", 0, 0, 0);
    if (application_info) {
""")
patch(APP_FUNCTIONS, '#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/settings.h"\n')
patch(APP_FUNCTIONS,
      """Result IApplicationFunctions::EnsureSaveData(Out<u64> out_size, Common::UUID user_id) {
    LOG_INFO(Service_AM, "called, uid={}", user_id.FormattedString());
""",
      """Result IApplicationFunctions::EnsureSaveData(Out<u64> out_size, Common::UUID user_id) {
    LOG_INFO(Service_AM, "called, uid={}", user_id.FormattedString());
    // Citron Reborn v0.7: save-data service entry naming.
    Citron::Diag::NoteSyncPending("am-ensure-save-data", m_applet->program_id, 0, 0);
""")

# --- v0.8: instrument guest waits (WaitSynchronization/vsync/present) ------
# v0.7 device log (Thaynan, SSB Ultimate): every graphics synchronisation
# satisfied (syncpoint guest/host to 15, NVDRV thresholds 3 and 11 served,
# timeline wait only in the applet), no Mii/ACC/save call; Smash stops
# after PopLaunchParameter/GetTouchScreenMode/SetPollingMode (~17.673s),
# frames=0, acquires=0. Emboar triage: the wait is inside the guest.
# v0.8 changes no behaviour and forces no signal: it registers every
# unsatisfied WaitSynchronization (thread id, handles, timeout), counts
# vsync signals and guest QueueBuffer (present) calls with first-call
# naming, and the watchdog dumps still-active guest waits at 30s/60s and
# on heartbeat while no frame presented. Workers stay 2, BCn per game,
# async off. Success: name the guest wait where Smash stays.
patch(SVC_SYNC, '#include "common/scope_exit.h"\n',
      '#include "common/citron_diag.h"\n#include "common/scope_exit.h"\n')
patch(SVC_SYNC,
      """    // Wait on the objects.
    Result res = KSynchronizationObject::Wait(system.Kernel(), out_index, objs.data(), num_handles, timeout);
""",
      """    // Citron Reborn v0.8: register unsatisfied guest waits by thread/handle.
    int citron_guest_slot = -1;
    {
        bool citron_any_signaled = false;
        for (auto i = 0; i < num_handles; ++i) {
            if (objs[i]->IsSignaled(system.Kernel())) {
                citron_any_signaled = true;
                break;
            }
        }
        if (!citron_any_signaled && num_handles > 0) {
            citron_guest_slot = Citron::Diag::NoteGuestWaitBegin(
                GetCurrentThread(system.Kernel()).GetThreadId(),
                static_cast<std::uint64_t>(handles.data()[0]),
                num_handles > 1 ? static_cast<std::uint64_t>(handles.data()[1]) : 0,
                num_handles, timeout_ns);
        }
    }
    // Wait on the objects.
    Result res = KSynchronizationObject::Wait(system.Kernel(), out_index, objs.data(), num_handles, timeout);
    Citron::Diag::NoteGuestWaitEnd(citron_guest_slot, static_cast<std::int64_t>(res.raw),
                                   out_index ? *out_index : -1);
""")
patch(VSYNC_MANAGER, '#include "core/hle/service/os/event.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "core/hle/service/os/event.h"\n')
patch(VSYNC_MANAGER,
      """void VsyncManager::SignalVsync(Kernel::KernelCore& kernel) {
    for (auto* event : m_vsync_events) {
""",
      """void VsyncManager::SignalVsync(Kernel::KernelCore& kernel) {
    // Citron Reborn v0.8: count vsync signals (first one named).
    if (++Citron::Diag::VsyncsRef() == 1) {
        LOG_WARNING(Render_Vulkan, "Citron diag: FIRST vsync signal events={}",
                    m_vsync_events.size());
    }
    for (auto* event : m_vsync_events) {
""")
patch(BQ_PRODUCER, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(BQ_PRODUCER,
      """Status BufferQueueProducer::QueueBuffer(s32 slot, const QueueBufferInput& input, QueueBufferOutput* output) {
    s64 timestamp{};
""",
      """Status BufferQueueProducer::QueueBuffer(s32 slot, const QueueBufferInput& input, QueueBufferOutput* output) {
    // Citron Reborn v0.8: count guest present (QueueBuffer) calls.
    if (++Citron::Diag::QueueBuffersRef() == 1) {
        LOG_WARNING(Render_Vulkan, "Citron diag: FIRST guest QueueBuffer slot={}", slot);
    }
    s64 timestamp{};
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
