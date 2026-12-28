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
TEXTURE_CACHE_H = "src/video_core/texture_cache/texture_cache.h"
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
LIFECYCLE_MANAGER = "src/core/hle/service/am/lifecycle_manager.cpp"
LIFECYCLE_MANAGER_H = "src/core/hle/service/am/lifecycle_manager.h"
COMMON_STATE_GETTER = "src/core/hle/service/am/service/common_state_getter.cpp"
SELF_CONTROLLER = "src/core/hle/service/am/service/self_controller.cpp"
APPLET_CPP = "src/core/hle/service/am/applet.cpp"
SVC_EVENT = "src/core/hle/kernel/svc/svc_event.cpp"
K_READABLE_EVENT = "src/core/hle/kernel/k_readable_event.cpp"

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
# Async shader building: OFF from v0.4 to v2.0 (suspect in the Smash hang
# on v0.3). v2.1 turns it ON (default and point-of-use force below): the
# v2.0 device test showed the boot waiting for every disk pipeline with
# FPS 0, so draws whose pipeline is still compiling must be skipped for a
# frame instead of blocking the first frame.
patch(SETTINGS, 'use_asynchronous_shaders{linkage, false, "use_asynchronous_shaders"',
      'use_asynchronous_shaders{linkage, true, "use_asynchronous_shaders"')
# Frame pacing targeted at 30 fps games (Pokemon Sword) instead of Auto/120.
patch(SETTINGS,
      "FramePacingMode::Target_Auto,\n                                                               FramePacingMode::Target_Auto,\n                                                               FramePacingMode::Target_120,",
      "FramePacingMode::Target_30,\n                                                               FramePacingMode::Target_30,\n                                                               FramePacingMode::Target_120,")

# --- Version ---------------------------------------------------------------
patch(GRADLE, "versionName = getGitVersion()",
      'versionName = "2.1-mali"')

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
      """      // Citron Reborn v2.1: async shaders forced on (see patch notes).
      use_asynchronous_shaders{true},""")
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
#include <deque>
#include <mutex>
#include <string>
#include <thread>
#include <unordered_map>
#include <utility>
#include <vector>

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
inline std::atomic<std::uint64_t>& DrawsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& ClearsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& BlitsRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
inline std::atomic<std::uint64_t>& ShaderErrorsRef() {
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
// --- v0.9: event-owner registry -------------------------------------------
// v0.8 named the wait (thread 80, handle 0x381fa, infinite, from 16.059s
// right after AM focus calls) but not whose event it is. v0.9 registers
// every AM-owned readable event by object pointer (name + program/applet)
// when it is created/handed to the guest, so the wait resolution line and
// the Signal/Clear transition lines can name the owner and who should
// have signaled. Guest-created events register too. No signal is forced.
struct EventOwner {
    const char* name{"unregistered"};
    std::uint64_t program_id{0};
    std::uint64_t applet_id{0};
};
inline std::mutex& EventOwnersMutex() {
    static std::mutex mutex;
    return mutex;
}
inline std::unordered_map<std::uintptr_t, EventOwner>& EventOwners() {
    static std::unordered_map<std::uintptr_t, EventOwner> owners;
    return owners;
}
inline const char* InternEventName(const std::string& name) {
    // v1.3: service event names are dynamic strings; intern them so the
    // const char* owner registry stays valid for the process lifetime.
    static std::deque<std::string> pool;
    static std::unordered_map<std::string, const char*> interned;
    std::lock_guard lock{EventOwnersMutex()};
    const auto it = interned.find(name);
    if (it != interned.end()) {
        return it->second;
    }
    pool.push_back(name);
    const char* stable = pool.back().c_str();
    interned.emplace(pool.back(), stable);
    return stable;
}
inline void NoteEventOwner(const void* readable_event, const char* name,
                           std::uint64_t program_id, std::uint64_t applet_id) {
    if (readable_event == nullptr) {
        return;
    }
    const auto ptr = reinterpret_cast<std::uintptr_t>(readable_event);
    {
        std::lock_guard lock{EventOwnersMutex()};
        EventOwners()[ptr] = EventOwner{name, program_id, applet_id};
    }
    LOG_WARNING(Render_Vulkan,
                "Citron diag EVENT OWNER ptr={:#x} name={} program_id={:#x} applet_id={}",
                ptr, name, program_id, applet_id);
}
inline void NoteEventOwner(const void* readable_event, const std::string& name,
                           std::uint64_t program_id, std::uint64_t applet_id) {
    NoteEventOwner(readable_event, InternEventName(name), program_id, applet_id);
}
inline EventOwner LookupEventOwner(const void* readable_event) {
    if (readable_event == nullptr) {
        return EventOwner{};
    }
    const auto ptr = reinterpret_cast<std::uintptr_t>(readable_event);
    std::lock_guard lock{EventOwnersMutex()};
    const auto it = EventOwners().find(ptr);
    return it == EventOwners().end() ? EventOwner{} : it->second;
}
inline std::atomic<std::uint64_t>& EventTransitionBudgetRef() {
    static std::atomic<std::uint64_t> value{0};
    return value;
}
// AM-owned transitions always log (few, decisive); everything else is
// capped so a 60 Hz vsync event cannot flood the log.
inline bool EventTransitionLogAllowed(const char* owner_name, const void* readable_event = nullptr) {
    if (owner_name != nullptr && owner_name[0] == 'a' && owner_name[1] == 'm' &&
        owner_name[2] == '-') {
        return true;
    }
    // v1.3: per-handle cap, so one 60 Hz vsync/audren event cannot eat the
    // whole budget and hide the decisive transition of another event.
    static std::unordered_map<std::uintptr_t, std::uint64_t> per_ptr;
    const auto ptr = reinterpret_cast<std::uintptr_t>(readable_event);
    {
        std::lock_guard lock{EventOwnersMutex()};
        if (++per_ptr[ptr] > 64) {
            return false;
        }
    }
    return ++EventTransitionBudgetRef() <= 4096;
}
struct GuestWaitSlot {
    std::atomic<bool> active{false};
    std::atomic<std::uint64_t> thread_id{0};
    std::atomic<std::uint64_t> handle0{0};
    std::atomic<std::uint64_t> handle1{0};
    std::atomic<std::int64_t> num_handles{0};
    std::atomic<std::int64_t> timeout_ns{0};
    std::atomic<std::int64_t> start_ms{0};
    // v0.9: resolved identity of the first waited object.
    std::atomic<std::uintptr_t> obj0{0};
    std::atomic<const char*> type0{"?"};
    std::atomic<const char*> owner0{"unregistered"};
};
inline GuestWaitSlot* GuestWaitSlots() {
    static GuestWaitSlot slots[64];
    return slots;
}
inline int NoteGuestWaitBegin(std::uint64_t thread_id, std::uint64_t handle0,
                              std::uint64_t handle1, std::int64_t num_handles,
                              std::int64_t timeout_ns, std::uintptr_t obj0 = 0,
                              const char* type0 = "?", const char* owner0 = "unregistered") {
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
            slots[i].obj0.store(obj0, std::memory_order_relaxed);
            slots[i].type0.store(type0, std::memory_order_relaxed);
            slots[i].owner0.store(owner0, std::memory_order_relaxed);
            ++GuestWaitsRef();
            if (timeout_ns < 0 || timeout_ns > 1000000000LL) {
                LOG_WARNING(Render_Vulkan,
                            "Citron diag GUEST WAIT begin slot={} thread={} handles=[{:#x},{:#x}] "
                            "num_handles={} timeout_ns={} obj0={:#x} type0={} owner0={} "
                            "vsyncs={} queue_buffers={} frames={}",
                            i, thread_id, handle0, handle1, num_handles, timeout_ns, obj0, type0,
                            owner0, VsyncsRef().load(std::memory_order_relaxed),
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
                      "num_handles={} timeout_ns={} age_ms={} obj0={:#x} type0={} owner0={}",
                      i, slots[i].thread_id.load(std::memory_order_relaxed),
                      slots[i].handle0.load(std::memory_order_relaxed),
                      slots[i].handle1.load(std::memory_order_relaxed),
                      slots[i].num_handles.load(std::memory_order_relaxed),
                      slots[i].timeout_ns.load(std::memory_order_relaxed),
                      NowMs() - slots[i].start_ms.load(std::memory_order_relaxed),
                      slots[i].obj0.load(std::memory_order_relaxed),
                      slots[i].type0.load(std::memory_order_relaxed),
                      slots[i].owner0.load(std::memory_order_relaxed));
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

// --- v1.3: thread registry, map deltas, condvar budget --------------------
// Guest thread names are set by the guest in its own memory and are not in
// KThread; the registry names threads by creation site/entry instead, which
// is enough to tell main/user/service threads apart in the map.
struct ThreadInfo {
    std::string name{"unregistered"};
    std::uint64_t entry{0};
    std::uint64_t arg{0};
    std::int64_t priority{0};
    std::int64_t core{0};
    std::uint64_t creator_thread{0};
    std::uint64_t program_id{0};
    bool started{false};
};
inline std::mutex& ThreadInfoMutex() {
    static std::mutex mutex;
    return mutex;
}
inline std::unordered_map<std::uint64_t, ThreadInfo>& ThreadInfos() {
    static std::unordered_map<std::uint64_t, ThreadInfo> infos;
    return infos;
}
inline void NoteThreadCreated(std::uint64_t thread_id, const std::string& name,
                              std::uint64_t entry, std::uint64_t arg, std::int64_t priority,
                              std::int64_t core, std::uint64_t creator_thread,
                              std::uint64_t program_id) {
    {
        std::lock_guard lock{ThreadInfoMutex()};
        ThreadInfos()[thread_id] =
            ThreadInfo{name, entry, arg, priority, core, creator_thread, program_id, false};
    }
    LOG_WARNING(Render_Vulkan,
                "Citron diag THREAD CREATE id={} name={} entry={:#x} arg={:#x} prio={} "
                "core={} creator={} program={:#x}",
                thread_id, name, entry, arg, priority, core, creator_thread, program_id);
}
inline void NoteThreadStarted(std::uint64_t thread_id) {
    ThreadInfo info;
    {
        std::lock_guard lock{ThreadInfoMutex()};
        auto& stored = ThreadInfos()[thread_id];
        stored.started = true;
        info = stored;
    }
    LOG_WARNING(Render_Vulkan,
                "Citron diag THREAD START id={} name={} entry={:#x} prio={} core={} "
                "creator={} program={:#x}",
                thread_id, info.name, info.entry, info.priority, info.core,
                info.creator_thread, info.program_id);
}
inline ThreadInfo LookupThreadInfo(std::uint64_t thread_id) {
    std::lock_guard lock{ThreadInfoMutex()};
    const auto it = ThreadInfos().find(thread_id);
    return it == ThreadInfos().end() ? ThreadInfo{} : it->second;
}
struct ThreadMapDelta {
    std::int64_t cpu_time{0};
    std::int64_t sched_count{0};
    bool first{true};
};
inline ThreadMapDelta NoteThreadMapSample(std::uint64_t thread_id, std::int64_t cpu_time,
                                          std::int64_t sched_count) {
    static std::unordered_map<std::uint64_t, std::pair<std::int64_t, std::int64_t>> previous;
    std::lock_guard lock{ThreadInfoMutex()};
    const auto it = previous.find(thread_id);
    ThreadMapDelta delta;
    if (it != previous.end()) {
        delta.cpu_time = cpu_time - it->second.first;
        delta.sched_count = sched_count - it->second.second;
        delta.first = false;
    }
    previous[thread_id] = {cpu_time, sched_count};
    return delta;
}
inline bool CondvarLogAllowed(std::uint64_t cv_key) {
    static std::unordered_map<std::uint64_t, std::uint64_t> per_key;
    static std::atomic<std::uint64_t> total{0};
    {
        std::lock_guard lock{ThreadInfoMutex()};
        if (++per_key[cv_key] > 128) {
            return false;
        }
    }
    return ++total <= 4096;
}
inline bool GuestWaitResolveLogAllowed(std::uint64_t thread_id, std::int64_t timeout_ns) {
    if (timeout_ns < 0 || timeout_ns > 1000000000LL) {
        return true;
    }
    static std::unordered_map<std::uint64_t, std::uint64_t> per_thread;
    std::lock_guard lock{ThreadInfoMutex()};
    return ++per_thread[thread_id] <= 32;
}
struct GuestWaitSnapshot {
    bool active{false};
    std::int64_t age_ms{-1};
    std::int64_t timeout_ns{0};
    std::int64_t num_handles{0};
    std::uint64_t handle0{0};
    std::uint64_t handle1{0};
    std::uintptr_t obj0{0};
    // v1.4: inactive waits must not carry a phantom owner in the map.
    const char* type0{"none"};
    const char* owner0{"none"};
};
inline GuestWaitSnapshot LookupGuestWait(std::uint64_t thread_id) {
    GuestWaitSlot* slots = GuestWaitSlots();
    for (int i = 0; i < 64; ++i) {
        if (slots[i].active.load(std::memory_order_relaxed) &&
            slots[i].thread_id.load(std::memory_order_relaxed) == thread_id) {
            GuestWaitSnapshot snap;
            snap.active = true;
            snap.age_ms = NowMs() - slots[i].start_ms.load(std::memory_order_relaxed);
            snap.timeout_ns = slots[i].timeout_ns.load(std::memory_order_relaxed);
            snap.num_handles = slots[i].num_handles.load(std::memory_order_relaxed);
            snap.handle0 = slots[i].handle0.load(std::memory_order_relaxed);
            snap.handle1 = slots[i].handle1.load(std::memory_order_relaxed);
            snap.obj0 = slots[i].obj0.load(std::memory_order_relaxed);
            snap.type0 = slots[i].type0.load(std::memory_order_relaxed);
            snap.owner0 = slots[i].owner0.load(std::memory_order_relaxed);
            return snap;
        }
    }
    return GuestWaitSnapshot{};
}

// --- v1.2: per-thread last service call + thread-map timing ---------------
// v1.1: all AM candidates consumed, Smash still waits on am-system-event,
// frames=0; Pikmin 3 runs with a single focus message and its thread 80
// waits on am-gpu-error-event while other threads present. So thread 80 is
// probably a normal message loop and the real stall is another thread that
// stopped before EnsureSaveData/pipelines. v1.2 records the last HLE
// service call of every guest thread (service/function/command/time/count)
// and the vsync hook dumps every kernel thread (state, wait reason, last
// SVC, PC/LR, priority, core, program, last service call) at ~20s and then
// every 30s while no frame presented (once if presenting, for comparison).
struct ThreadServiceCall {
    const char* service{"none"};
    const char* function{"none"};
    std::uint64_t command{0};
    std::int64_t time_ms{0};
    std::uint64_t count{0};
};
inline std::mutex& ThreadServiceMutex() {
    static std::mutex mutex;
    return mutex;
}
inline std::unordered_map<std::uint64_t, ThreadServiceCall>& ThreadServiceCalls() {
    static std::unordered_map<std::uint64_t, ThreadServiceCall> calls;
    return calls;
}
inline void NoteThreadServiceCall(std::uint64_t thread_id, const char* service,
                                  const char* function, std::uint64_t command) {
    std::lock_guard lock{ThreadServiceMutex()};
    auto& call = ThreadServiceCalls()[thread_id];
    call.service = service ? service : "?";
    call.function = function ? function : "?";
    call.command = command;
    call.time_ms = NowMs();
    ++call.count;
}
inline ThreadServiceCall LookupThreadServiceCall(std::uint64_t thread_id) {
    std::lock_guard lock{ThreadServiceMutex()};
    const auto it = ThreadServiceCalls().find(thread_id);
    return it == ThreadServiceCalls().end() ? ThreadServiceCall{} : it->second;
}
// --- v1.4: IPC request in flight -------------------------------------------
// v1.3 map: 10 threads wait_reason=2 (IPC) and only 2 active guest waits
// (total 3), so the stall is service replies that never return, not AM
// events. NoteThreadServiceCall fires at dispatch; this registry clears
// when the handler returns, so the map can tell "handler still running"
// from "guest never called again".
struct IpcInFlight {
    bool active{false};
    const char* service{"none"};
    const char* function{"none"};
    std::uint64_t command{0};
    std::int64_t start_ms{0};
};
inline std::unordered_map<std::uint64_t, IpcInFlight>& IpcInFlights() {
    static std::unordered_map<std::uint64_t, IpcInFlight> flights;
    return flights;
}
inline void NoteIpcBegin(std::uint64_t thread_id, const char* service, const char* function,
                         std::uint64_t command) {
    std::lock_guard lock{ThreadServiceMutex()};
    IpcInFlights()[thread_id] = IpcInFlight{true, service ? service : "?",
                                            function ? function : "?", command, NowMs()};
}
inline void NoteIpcEnd(std::uint64_t thread_id) {
    IpcInFlight flight;
    {
        std::lock_guard lock{ThreadServiceMutex()};
        const auto it = IpcInFlights().find(thread_id);
        if (it == IpcInFlights().end()) {
            return;
        }
        flight = it->second;
        IpcInFlights().erase(it);
    }
    const std::int64_t age_ms = NowMs() - flight.start_ms;
    if (age_ms >= 1000) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag IPC END thread={} service={} function={} cmd={} age_ms={}",
                    thread_id, flight.service, flight.function, flight.command, age_ms);
    }
}
inline IpcInFlight LookupIpcInFlight(std::uint64_t thread_id) {
    std::lock_guard lock{ThreadServiceMutex()};
    const auto it = IpcInFlights().find(thread_id);
    return it == IpcInFlights().end() ? IpcInFlight{} : it->second;
}
inline const char* WaitReasonName(std::uint32_t reason) {
    switch (reason) {
    case 0:
        return "none";
    case 1:
        return "sleep";
    case 2:
        return "ipc";
    case 3:
        return "synchronization";
    case 4:
        return "condition-var";
    case 5:
        return "arbitration";
    case 6:
        return "suspended";
    default:
        return "?";
    }
}
inline bool ThreadMapDue() {
    static std::atomic<std::int64_t> first_ms{0};
    static std::atomic<std::int64_t> last_dump_ms{0};
    const std::int64_t now = NowMs();
    std::int64_t first = first_ms.load(std::memory_order_relaxed);
    if (first == 0) {
        first_ms.store(now, std::memory_order_relaxed);
        return false;
    }
    const std::int64_t elapsed = now - first;
    const std::int64_t last = last_dump_ms.load(std::memory_order_relaxed);
    if (elapsed < 20000) {
        return false;
    }
    if (last != 0 && elapsed - last < 30000) {
        return false;
    }
    if (last != 0 && FramesPresentedRef().load(std::memory_order_relaxed) > 0) {
        return false;
    }
    last_dump_ms.store(elapsed, std::memory_order_relaxed);
    return true;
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
                "async_shaders_setting={} async_shaders_effective=true "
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
                    "Citron diag v2.1 | tempo ${elapsedSec}s | shaders $progress/$total" +
                        " | fila $building | etapa: $stage" +
                        " | workers=2 BCn=Smash-on async=on"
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
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n'
      '#include "common/scope_exit.h"\n#include "core/hle/kernel/k_event.h"\n'
      '#include "core/hle/kernel/k_process.h"\n'
      '#include "core/hle/kernel/k_scheduler.h"\n')
patch(SVC_SYNC,
      """    // Wait on the objects.
    Result res = KSynchronizationObject::Wait(system.Kernel(), out_index, objs.data(), num_handles, timeout);
""",
      """    // Citron Reborn v0.8/v0.9: register unsatisfied guest waits and
    // resolve each handle to its object type/owner. The signaled check
    // runs under the scheduler lock: v0.8 called IsSignaled unlocked,
    // which is what fired the k_readable_event assert in the v0.8 log
    // (instrumentation artifact, not the hang itself).
    int citron_guest_slot = -1;
    {
        KScopedSchedulerLock citron_lock{system.Kernel()};
        bool citron_any_signaled = false;
        for (auto i = 0; i < num_handles; ++i) {
            if (objs[i]->IsSignaled(system.Kernel())) {
                citron_any_signaled = true;
                break;
            }
        }
        if (!citron_any_signaled && num_handles > 0) {
            const auto citron_thread = GetCurrentThread(system.Kernel()).GetThreadId();
            const char* citron_type0 = "?";
            const char* citron_owner0 = "unregistered";
            for (auto i = 0; i < num_handles; ++i) {
                auto* citron_obj = objs[i];
                const auto citron_owner = Citron::Diag::LookupEventOwner(citron_obj);
                if (i == 0) {
                    citron_type0 = citron_obj->GetTypeName();
                    citron_owner0 = citron_owner.name;
                }
                std::uintptr_t citron_parent = 0;
                std::uint64_t citron_parent_owner_program = 0;
                if (auto* citron_readable = citron_obj->DynamicCast<KReadableEvent*>();
                    citron_readable != nullptr && citron_readable->GetParent() != nullptr) {
                    citron_parent =
                        reinterpret_cast<std::uintptr_t>(citron_readable->GetParent());
                    if (auto* citron_parent_owner = citron_readable->GetParent()->GetOwner();
                        citron_parent_owner != nullptr) {
                        citron_parent_owner_program = citron_parent_owner->GetProgramId();
                    }
                }
                std::uint64_t citron_owner_program = 0;
                std::uint64_t citron_owner_pid = 0;
                if (auto* citron_obj_owner = citron_obj->GetOwner();
                    citron_obj_owner != nullptr) {
                    citron_owner_program = citron_obj_owner->GetProgramId();
                    citron_owner_pid = citron_obj_owner->GetProcessId();
                }
                if (Citron::Diag::GuestWaitResolveLogAllowed(citron_thread, timeout_ns))
                LOG_WARNING(Render_Vulkan,
                            "Citron diag GUEST WAIT resolve thread={} handle={:#x} type={} "
                            "obj={:#x} parent={:#x} parent_owner_program={:#x} "
                            "owner_program={:#x} owner_pid={} registered_owner={} "
                            "registered_program={:#x} registered_applet={} timeout_ns={}",
                            citron_thread, static_cast<std::uint64_t>(handles.data()[i]),
                            citron_obj->GetTypeName(),
                            reinterpret_cast<std::uintptr_t>(citron_obj), citron_parent,
                            citron_parent_owner_program, citron_owner_program, citron_owner_pid,
                            citron_owner.name, citron_owner.program_id, citron_owner.applet_id,
                            timeout_ns);
            }
            citron_guest_slot = Citron::Diag::NoteGuestWaitBegin(
                citron_thread, static_cast<std::uint64_t>(handles.data()[0]),
                num_handles > 1 ? static_cast<std::uint64_t>(handles.data()[1]) : 0, num_handles,
                timeout_ns, reinterpret_cast<std::uintptr_t>(objs[0]), citron_type0,
                citron_owner0);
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

# --- v0.9: identify the owner of the waited event (AM focus) --------------
# v0.8 device log (Thaynan, SSB Ultimate 13.0.5 + DLC, clean game): one
# single guest wait in the whole log -- thread 80, handle 0x381fa, infinite
# timeout, from 16.059s right after AM SetFocusHandlingMode(notify=true) /
# SetOutOfFocusSuspendingEnabled / SetGamePlayRecordingState, age growing
# to 64s, queue_buffers=0, frames=0, vsyncs counting. Criterion met, but
# the event owner is still unknown, and the k_readable_event assert in that
# log was our own unlocked IsSignaled check (fixed above with the scheduler
# lock). v0.9 changes no behaviour and forces no signal: it registers every
# AM-owned readable event by pointer (Applet ctor + the getters that hand
# them to the guest, with applet/program ids, so the working system applet
# is the comparison), logs AM focus/message flow (SignalSystemEventIfNeeded
# decision, Push/PopMessage, ReceiveMessage, SetFocusHandlingMode), logs
# readable-event Signal/Clear/Reset transitions for AM-owned events, and
# registers guest-created events. Success: name whose event thread 80 waits
# on and who failed to signal it; v1.0 tests the surgical workaround.
# Workers stay 2, BCn per game, async off.

# Applet ctor: register every AM-owned event by readable pointer.
patch(APPLET_CPP, '#include "core/core.h"\n',
      '#include "common/citron_diag.h"\n#include "core/core.h"\n')
patch(APPLET_CPP,
      """    aruid.pid = process->GetProcessId();
    program_id = process->GetProgramId();
}
""",
      """    aruid.pid = process->GetProcessId();
    program_id = process->GetProgramId();
    // Citron Reborn v0.9: register AM-owned events for wait resolution.
    Citron::Diag::NoteEventOwner(lifecycle_manager.GetSystemEvent().GetHandle(),
                                 "am-system-event", program_id, 0);
    Citron::Diag::NoteEventOwner(
        lifecycle_manager.GetOperationModeChangedSystemEvent().GetHandle(),
        "am-operation-mode-event", program_id, 0);
    Citron::Diag::NoteEventOwner(lifecycle_manager.GetHDCPStateChangedEvent().GetHandle(),
                                 "am-hdcp-event", program_id, 0);
    Citron::Diag::NoteEventOwner(overlay_event.GetHandle(), "am-overlay-event", program_id, 0);
    Citron::Diag::NoteEventOwner(gpu_error_detected_event.GetHandle(),
                                 "am-gpu-error-event", program_id, 0);
    Citron::Diag::NoteEventOwner(friend_invitation_storage_channel_event.GetHandle(),
                                 "am-friend-invitation-event", program_id, 0);
    Citron::Diag::NoteEventOwner(notification_storage_channel_event.GetHandle(),
                                 "am-notification-event", program_id, 0);
    Citron::Diag::NoteEventOwner(health_warning_disappeared_system_event.GetHandle(),
                                 "am-health-warning-event", program_id, 0);
    Citron::Diag::NoteEventOwner(unknown_event.GetHandle(), "am-unknown-event", program_id, 0);
    Citron::Diag::NoteEventOwner(acquired_sleep_lock_event.GetHandle(),
                                 "am-acquired-sleep-lock-event", program_id, 0);
    Citron::Diag::NoteEventOwner(pop_from_general_channel_event.GetHandle(),
                                 "am-pop-general-channel-event", program_id, 0);
    Citron::Diag::NoteEventOwner(library_applet_launchable_event.GetHandle(),
                                 "am-library-applet-launchable-event", program_id, 0);
    Citron::Diag::NoteEventOwner(accumulated_suspended_tick_changed_event.GetHandle(),
                                 "am-suspended-tick-event", program_id, 0);
    Citron::Diag::NoteEventOwner(sleep_lock_event.GetHandle(), "am-sleep-lock-event",
                                 program_id, 0);
    Citron::Diag::NoteEventOwner(state_changed_event.GetHandle(), "am-state-changed-event",
                                 program_id, 0);
}
""")

# Lifecycle manager: log the focus/message signalling decision.
patch(LIFECYCLE_MANAGER, '#include "common/assert.h"\n',
      '#include "common/assert.h"\n#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(LIFECYCLE_MANAGER,
      """void LifecycleManager::PushUnorderedMessage(Kernel::KernelCore& kernel, AppletMessage message) {
    m_unordered_messages.push_back(message);
    this->SignalSystemEventIfNeeded(kernel);
}
""",
      """void LifecycleManager::PushUnorderedMessage(Kernel::KernelCore& kernel, AppletMessage message) {
    // Citron Reborn v0.9: name AM messages pushed to the guest.
    LOG_WARNING(Render_Vulkan,
                "Citron diag AM PushUnorderedMessage message={} is_application={} "
                "system_event={:#x}",
                static_cast<u32>(message), m_is_application,
                reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
    m_unordered_messages.push_back(message);
    this->SignalSystemEventIfNeeded(kernel);
}
""")
patch(LIFECYCLE_MANAGER,
      """void LifecycleManager::SignalSystemEventIfNeeded(Kernel::KernelCore& kernel) {
    // Check our cached value for the system event.
    const bool applet_message_available = m_applet_message_available;

    // If it's not current, we need to do an update, either clearing or signaling.
    if (applet_message_available != this->ShouldSignalSystemEvent()) {
        if (!applet_message_available) {
            m_system_event.Signal(kernel);
            m_applet_message_available = true;
        } else {
            m_system_event.Clear(kernel);
            m_applet_message_available = false;
        }
    }
}
""",
      """void LifecycleManager::SignalSystemEventIfNeeded(Kernel::KernelCore& kernel) {
    // Check our cached value for the system event.
    const bool applet_message_available = m_applet_message_available;
    const bool should_signal = this->ShouldSignalSystemEvent();
    // Citron Reborn v0.9: log every AM focus/message signalling decision.
    LOG_WARNING(Render_Vulkan,
                "Citron diag AM SignalSystemEventIfNeeded is_application={} cached={} "
                "should={} action={} focus_notif_enabled={} has_focus_changed={} "
                "requested_focus={} ack_focus={} unordered={} system_event={:#x}",
                m_is_application, applet_message_available, should_signal,
                applet_message_available == should_signal
                    ? "none"
                    : (should_signal ? "signal" : "clear"),
                m_focus_state_changed_notification_enabled, m_has_focus_state_changed,
                static_cast<u32>(m_requested_focus_state),
                static_cast<u32>(m_acknowledged_focus_state), m_unordered_messages.size(),
                reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));

    // If it's not current, we need to do an update, either clearing or signaling.
    if (applet_message_available != should_signal) {
        if (!applet_message_available) {
            m_system_event.Signal(kernel);
            m_applet_message_available = true;
        } else {
            m_system_event.Clear(kernel);
            m_applet_message_available = false;
        }
    }
}
""")
patch(LIFECYCLE_MANAGER,
      """bool LifecycleManager::PopMessage(Kernel::KernelCore& kernel, AppletMessage* out_message) {
    const auto message = this->PopMessageInOrderOfPriority();
    this->SignalSystemEventIfNeeded(kernel);
""",
      """bool LifecycleManager::PopMessage(Kernel::KernelCore& kernel, AppletMessage* out_message) {
    const auto message = this->PopMessageInOrderOfPriority();
    // Citron Reborn v0.9: name AM messages popped by the guest.
    LOG_WARNING(Render_Vulkan,
                "Citron diag AM PopMessage message={} is_application={} system_event={:#x}",
                static_cast<u32>(message), m_is_application,
                reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
    this->SignalSystemEventIfNeeded(kernel);
""")

# Common state getter: register/log the events handed to the guest.
patch(COMMON_STATE_GETTER, '#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/settings.h"\n')
patch(COMMON_STATE_GETTER,
      """Result ICommonStateGetter::GetEventHandle(OutCopyHandle<Kernel::KReadableEvent> out_event) {
    LOG_DEBUG(Service_AM, "called");
    *out_event = m_applet->lifecycle_manager.GetSystemEvent().GetHandle();
    R_SUCCEED();
}
""",
      """Result ICommonStateGetter::GetEventHandle(OutCopyHandle<Kernel::KReadableEvent> out_event) {
    LOG_DEBUG(Service_AM, "called");
    *out_event = m_applet->lifecycle_manager.GetSystemEvent().GetHandle();
    // Citron Reborn v0.9: this is the AM message/focus event handle.
    Citron::Diag::NoteEventOwner(*out_event, "am-system-event", m_applet->program_id,
                                 static_cast<u64>(m_applet->applet_id));
    R_SUCCEED();
}
""")
patch(COMMON_STATE_GETTER,
      """    LOG_DEBUG(Service_AM, "called, returning message={} to applet_id={}",
             static_cast<u32>(*out_applet_message), static_cast<u32>(m_applet->applet_id));
""",
      """    LOG_DEBUG(Service_AM, "called, returning message={} to applet_id={}",
             static_cast<u32>(*out_applet_message), static_cast<u32>(m_applet->applet_id));
    // Citron Reborn v0.9: name AM messages received by the guest.
    LOG_WARNING(Render_Vulkan,
                "Citron diag AM ReceiveMessage message={} applet_id={} program_id={:#x}",
                static_cast<u32>(*out_applet_message), static_cast<u32>(m_applet->applet_id),
                m_applet->program_id);
""")
patch(COMMON_STATE_GETTER,
      """    *out_event = m_applet->sleep_lock_event.GetHandle();
    R_SUCCEED();
}

Result ICommonStateGetter::GetReaderLockAccessorEx(
""",
      """    *out_event = m_applet->sleep_lock_event.GetHandle();
    Citron::Diag::NoteEventOwner(*out_event, "am-sleep-lock-event", m_applet->program_id,
                                 static_cast<u64>(m_applet->applet_id));
    R_SUCCEED();
}

Result ICommonStateGetter::GetReaderLockAccessorEx(
""")
patch(COMMON_STATE_GETTER,
      """    *out_event = m_applet->lifecycle_manager.GetOperationModeChangedSystemEvent().GetHandle();
    R_SUCCEED();
}
""",
      """    *out_event = m_applet->lifecycle_manager.GetOperationModeChangedSystemEvent().GetHandle();
    Citron::Diag::NoteEventOwner(*out_event, "am-operation-mode-event", m_applet->program_id,
                                 static_cast<u64>(m_applet->applet_id));
    R_SUCCEED();
}
""")
patch(COMMON_STATE_GETTER,
      """    *out_event = m_applet->lifecycle_manager.GetHDCPStateChangedEvent().GetHandle();
    R_SUCCEED();
}
""",
      """    *out_event = m_applet->lifecycle_manager.GetHDCPStateChangedEvent().GetHandle();
    Citron::Diag::NoteEventOwner(*out_event, "am-hdcp-event", m_applet->program_id,
                                 static_cast<u64>(m_applet->applet_id));
    R_SUCCEED();
}
""")

# Self controller: focus mode entry with the system event pointer.
patch(SELF_CONTROLLER, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(SELF_CONTROLLER,
      """    m_applet->library_applet_launchable_event.Signal(system.Kernel());
    *out_event = m_applet->library_applet_launchable_event.GetHandle();
""",
      """    m_applet->library_applet_launchable_event.Signal(system.Kernel());
    *out_event = m_applet->library_applet_launchable_event.GetHandle();
    Citron::Diag::NoteEventOwner(*out_event, "am-library-applet-launchable-event",
                                 m_applet->program_id, static_cast<u64>(m_applet->applet_id));
""")
patch(SELF_CONTROLLER,
      """    std::scoped_lock lk{m_applet->lock};
    m_applet->lifecycle_manager.SetFocusStateChangedNotificationEnabled(system.Kernel(), notify);
    m_applet->lifecycle_manager.SetFocusHandlingMode(suspend);
    m_applet->UpdateSuspensionStateLocked(true);
""",
      """    std::scoped_lock lk{m_applet->lock};
    // Citron Reborn v0.9: focus entry with the AM system event pointer.
    LOG_WARNING(Render_Vulkan,
                "Citron diag AM SetFocusHandlingMode notify={} background={} suspend={} "
                "applet_id={} program_id={:#x} system_event={:#x}",
                notify, background, suspend, static_cast<u32>(m_applet->applet_id),
                m_applet->program_id,
                reinterpret_cast<std::uintptr_t>(
                    m_applet->lifecycle_manager.GetSystemEvent().GetHandle()));
    m_applet->lifecycle_manager.SetFocusStateChangedNotificationEnabled(system.Kernel(), notify);
    m_applet->lifecycle_manager.SetFocusHandlingMode(suspend);
    m_applet->UpdateSuspensionStateLocked(true);
""")

# Guest-created events + guest Signal/Clear entry points.
patch(SVC_EVENT, '#include "common/scope_exit.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/scope_exit.h"\n'
      '#include "core/hle/kernel/k_thread.h"\n')
patch(SVC_EVENT,
      """    // Add the readable event to the handle table.
    R_RETURN(handle_table.Add(system.Kernel(), out_read, std::addressof(event->GetReadableEvent())));
""",
      """    // Add the readable event to the handle table.
    const Result citron_add_result =
        handle_table.Add(system.Kernel(), out_read, std::addressof(event->GetReadableEvent()));
    if (citron_add_result.IsSuccess()) {
        // Citron Reborn v0.9: guest-created event, signalled by the guest.
        Citron::Diag::NoteEventOwner(
            std::addressof(event->GetReadableEvent()), "guest-created-event",
            GetCurrentProcess(system.Kernel()).GetProgramId(),
            GetCurrentThread(system.Kernel()).GetThreadId());
        LOG_WARNING(Render_Vulkan,
                    "Citron diag CreateEvent write_handle={:#x} read_handle={:#x} "
                    "readable={:#x} thread={}",
                    static_cast<std::uint64_t>(*out_write),
                    static_cast<std::uint64_t>(*out_read),
                    reinterpret_cast<std::uintptr_t>(
                        std::addressof(event->GetReadableEvent())),
                    GetCurrentThread(system.Kernel()).GetThreadId());
    }
    R_RETURN(citron_add_result);
""")

# Readable event transitions: who actually signals/clears, by owner name.
patch(K_READABLE_EVENT, '#include "common/assert.h"\n',
      '#include "common/assert.h"\n#include "common/citron_diag.h"\n#include "common/logging.h"\n')
patch(K_READABLE_EVENT,
      """Result KReadableEvent::Signal(KernelCore& kernel) {
    KScopedSchedulerLock lk{kernel};
    if (!m_is_signaled) {
        m_is_signaled = true;
        this->NotifyAvailable(kernel);
    }
    R_SUCCEED();
}
""",
      """Result KReadableEvent::Signal(KernelCore& kernel) {
    KScopedSchedulerLock lk{kernel};
    // Citron Reborn v0.9: log signal transitions by registered owner.
    const auto citron_owner = Citron::Diag::LookupEventOwner(this);
    if (Citron::Diag::EventTransitionLogAllowed(citron_owner.name, this)) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag EVENT Signal ptr={:#x} owner={} program_id={:#x} "
                    "applet_id={} was_signaled={}",
                    reinterpret_cast<std::uintptr_t>(this), citron_owner.name,
                    citron_owner.program_id, citron_owner.applet_id, m_is_signaled);
    }
    if (!m_is_signaled) {
        m_is_signaled = true;
        this->NotifyAvailable(kernel);
    }
    R_SUCCEED();
}
""")
patch(K_READABLE_EVENT,
      """Result KReadableEvent::Reset(KernelCore& kernel) {
    KScopedSchedulerLock lk{kernel};

    R_UNLESS(m_is_signaled, ResultInvalidState);

    m_is_signaled = false;
    R_SUCCEED();
}
""",
      """Result KReadableEvent::Reset(KernelCore& kernel) {
    KScopedSchedulerLock lk{kernel};
    // Citron Reborn v0.9: log clear/reset transitions by registered owner.
    const auto citron_owner = Citron::Diag::LookupEventOwner(this);
    if (Citron::Diag::EventTransitionLogAllowed(citron_owner.name, this)) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag EVENT Reset ptr={:#x} owner={} program_id={:#x} "
                    "applet_id={} was_signaled={}",
                    reinterpret_cast<std::uintptr_t>(this), citron_owner.name,
                    citron_owner.program_id, citron_owner.applet_id, m_is_signaled);
    }

    R_UNLESS(m_is_signaled, ResultInvalidState);

    m_is_signaled = false;
    R_SUCCEED();
}
""")

# --- v1.0: surgical focus re-arm workaround --------------------------------
# v0.9 device log (Thaynan, SSB Ultimate 13.0.5 + DLC, clean game) named the
# owner and the failure: the waited event is the AM system event of Smash
# itself. The AM signalled focus at 15.146s, the game consumed
# FocusStateChanged (message=15) at 15.214s and acknowledged focus
# (ack_focus=1), turned notification off, then re-armed it
# (SetFocusHandlingMode notify=true) at 15.237s. The lifecycle manager then
# decided should=false/action=none -- requested focus already equals
# acknowledged focus and m_has_focus_state_changed was already consumed --
# so no second message was queued and thread 80 waited forever on the
# system event (frames=0, queue_buffers=0, vsyncs counting).
# Emboar plan: on re-arming notify=true with focus already acknowledged,
# queue one FocusStateChanged message (set m_has_focus_state_changed, the
# same flag PopMessageInOrderOfPriority turns into message=15 -- merely
# signalling the event would wake the guest with no message to pop), once
# per false->true re-arm, guarded to exactly that state: application only,
# notification transitioning off->on, no focus change already pending, and
# requested == acknowledged == InFocus. Every firing is logged. All v0.9
# diagnostics stay, so the log shows the workaround firing, thread 80
# waking, and frames/pipelines if it works -- or the next named suspect if
# it hangs elsewhere. Workers stay 2, BCn per game, async off.
patch(LIFECYCLE_MANAGER_H,
      """    void SetFocusStateChangedNotificationEnabled(Kernel::KernelCore& kernel, bool enabled) {
        m_focus_state_changed_notification_enabled = enabled;
        this->SignalSystemEventIfNeeded(kernel);
    }
""",
      """    void SetFocusStateChangedNotificationEnabled(Kernel::KernelCore& kernel, bool enabled);
""")
patch(LIFECYCLE_MANAGER,
      """void LifecycleManager::PushUnorderedMessage(Kernel::KernelCore& kernel, AppletMessage message) {
    // Citron Reborn v0.9: name AM messages pushed to the guest.
""",
      """void LifecycleManager::SetFocusStateChangedNotificationEnabled(Kernel::KernelCore& kernel,
                                                               bool enabled) {
    const bool was_enabled = m_focus_state_changed_notification_enabled;
    m_focus_state_changed_notification_enabled = enabled;
    // Citron Reborn v1.0: surgical focus re-arm workaround (see patch notes).
    // The game consumed the first FocusStateChanged, acknowledged focus and
    // re-armed notification; without a queued message it waits forever on
    // the system event. Queue exactly one FocusStateChanged per re-arm.
    if (enabled && !was_enabled && m_is_application && !m_has_focus_state_changed &&
        m_requested_focus_state == FocusState::InFocus &&
        m_acknowledged_focus_state == FocusState::InFocus) {
        m_has_focus_state_changed = true;
        LOG_WARNING(Render_Vulkan,
                    "Citron diag AM FOCUS REARM workaround fired: queued FocusStateChanged "
                    "requested_focus={} ack_focus={} system_event={:#x}",
                    static_cast<u32>(m_requested_focus_state),
                    static_cast<u32>(m_acknowledged_focus_state),
                    reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
    }
    this->SignalSystemEventIfNeeded(kernel);
}

void LifecycleManager::PushUnorderedMessage(Kernel::KernelCore& kernel, AppletMessage message) {
    // Citron Reborn v0.9: name AM messages pushed to the guest.
""")

# --- v1.1: AM candidate messages, one at a time (Smash only) ----------------
# v1.0 device log (Thaynan, two boots, identical): the focus re-arm
# workaround fired, Smash consumed the second FocusStateChanged
# (message=15) and went straight back to waiting on the same AM system
# event, timeout infinite, frames=0, queue_buffers=0, pipelines=0. So the
# missing message is not a second FocusStateChanged; it is another system
# message on the same channel (or the message thread is simply parked and
# the real stall is elsewhere -- the candidate sequence distinguishes
# those: if every candidate is consumed and it waits again with frames
# still 0, no AM message was the missing one).
# Emboar plan: compare the full AM message sequence of a game that runs
# (Sword/Brilliant Diamond/Pikmin 3 regression logs carry the same
# PopMessage/ReceiveMessage diagnostics) with Smash, and queue the missing
# candidates one at a time, each logged. There is no DisplayPowerState
# AppletMessage in am_types.h, so RequestToDisplay (51) is the display
# candidate; StartupLogoDisappeared (95) closes the sequence.
# Mechanics: the v1.0 re-arm workaround arms stage 1 (Smash title only, so
# the regression games see no behaviour change beyond v1.0). Each time the
# guest pops the previous message, PopMessage queues exactly the next
# candidate and re-signals the system event:
#   FocusStateChanged(15, v1.0) -> OperationModeChanged(30)
#   -> PerformanceModeChanged(31) -> Resume(16) -> RequestToDisplay(51)
#   -> StartupLogoDisappeared(95) -> exhausted (logged).
# Every queueing logs name/message/stage plus frames/pipelines/
# queue_buffers counters, so the log names the consumed candidate and the
# next wait. Workers stay 2, BCn per game, async off.
patch(LIFECYCLE_MANAGER_H,
      """    bool IsApplication() {
        return m_is_application;
    }
""",
      """    bool IsApplication() {
        return m_is_application;
    }

    // Citron Reborn v1.1: AM candidate-message experiment (Smash only).
    void SetCitronCandidateMode(bool enabled) {
        m_citron_candidate_mode = enabled;
    }
""")
patch(LIFECYCLE_MANAGER_H,
      "    bool m_is_application{};\n",
      """    bool m_is_application{};
    // Citron Reborn v1.1: candidate-message stage (0 = idle/exhausted).
    bool m_citron_candidate_mode{};
    int m_citron_candidate_stage{};
""")
patch(APPLET_CPP,
      """    Citron::Diag::NoteEventOwner(state_changed_event.GetHandle(), "am-state-changed-event",
                                 program_id, 0);
}
""",
      """    Citron::Diag::NoteEventOwner(state_changed_event.GetHandle(), "am-state-changed-event",
                                 program_id, 0);
    // Citron Reborn v1.1: candidate messages only for Smash Ultimate, so
    // the regression games keep exactly the v1.0 behaviour.
    lifecycle_manager.SetCitronCandidateMode(program_id == 0x01006A800016E000ULL);
}
""")
patch(LIFECYCLE_MANAGER,
      """        m_has_focus_state_changed = true;
        LOG_WARNING(Render_Vulkan,
                    "Citron diag AM FOCUS REARM workaround fired: queued FocusStateChanged "
""",
      """        m_has_focus_state_changed = true;
        // Citron Reborn v1.1: arm the candidate sequence; PopMessage queues
        // one candidate per consumed message from here.
        if (m_citron_candidate_mode) {
            m_citron_candidate_stage = 1;
            LOG_WARNING(Render_Vulkan,
                        "Citron diag AM CANDIDATE sequence armed stage=1 "
                        "next=OperationModeChanged message=30 system_event={:#x}",
                        reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
        }
        LOG_WARNING(Render_Vulkan,
                    "Citron diag AM FOCUS REARM workaround fired: queued FocusStateChanged "
""")
patch(LIFECYCLE_MANAGER,
      """bool LifecycleManager::PopMessage(Kernel::KernelCore& kernel, AppletMessage* out_message) {
    const auto message = this->PopMessageInOrderOfPriority();
    // Citron Reborn v0.9: name AM messages popped by the guest.
    LOG_WARNING(Render_Vulkan,
                "Citron diag AM PopMessage message={} is_application={} system_event={:#x}",
                static_cast<u32>(message), m_is_application,
                reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
    this->SignalSystemEventIfNeeded(kernel);
""",
      """bool LifecycleManager::PopMessage(Kernel::KernelCore& kernel, AppletMessage* out_message) {
    const auto message = this->PopMessageInOrderOfPriority();
    // Citron Reborn v0.9: name AM messages popped by the guest.
    LOG_WARNING(Render_Vulkan,
                "Citron diag AM PopMessage message={} is_application={} system_event={:#x}",
                static_cast<u32>(message), m_is_application,
                reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
    this->SignalSystemEventIfNeeded(kernel);
    // Citron Reborn v1.1: queue exactly one AM candidate message per
    // consumed message (Smash only, armed by the v1.0 focus re-arm), so
    // the log names each consumed candidate and the next wait. See the
    // v1.1 note in patches/apply_citron_reborn.py.
    if (m_citron_candidate_mode && m_citron_candidate_stage != 0) {
        const char* citron_candidate_name = nullptr;
        AppletMessage citron_candidate_message = AppletMessage::None;
        if (m_citron_candidate_stage == 1 && message == AppletMessage::FocusStateChanged) {
            m_has_operation_mode_changed = true;
            m_operation_mode_changed_system_event.Signal(kernel);
            citron_candidate_name = "OperationModeChanged";
            citron_candidate_message = AppletMessage::OperationModeChanged;
            m_citron_candidate_stage = 2;
        } else if (m_citron_candidate_stage == 2 &&
                   message == AppletMessage::OperationModeChanged) {
            m_has_performance_mode_changed = true;
            citron_candidate_name = "PerformanceModeChanged";
            citron_candidate_message = AppletMessage::PerformanceModeChanged;
            m_citron_candidate_stage = 3;
        } else if (m_citron_candidate_stage == 3 &&
                   message == AppletMessage::PerformanceModeChanged) {
            m_has_resume = true;
            citron_candidate_name = "Resume";
            citron_candidate_message = AppletMessage::Resume;
            m_citron_candidate_stage = 4;
        } else if (m_citron_candidate_stage == 4 && message == AppletMessage::Resume) {
            m_requested_request_to_display_state = true;
            m_acknowledged_request_to_display_state = false;
            citron_candidate_name = "RequestToDisplay";
            citron_candidate_message = AppletMessage::RequestToDisplay;
            m_citron_candidate_stage = 5;
        } else if (m_citron_candidate_stage == 5 &&
                   message == AppletMessage::RequestToDisplay) {
            m_unordered_messages.push_back(AppletMessage::StartupLogoDisappeared);
            citron_candidate_name = "StartupLogoDisappeared";
            citron_candidate_message = AppletMessage::StartupLogoDisappeared;
            m_citron_candidate_stage = 6;
        } else if (m_citron_candidate_stage == 6 &&
                   message == AppletMessage::StartupLogoDisappeared) {
            m_citron_candidate_stage = 0;
            LOG_WARNING(Render_Vulkan,
                        "Citron diag AM CANDIDATE sequence exhausted: all candidates "
                        "consumed frames={} pipelines={} queue_buffers={} "
                        "system_event={:#x}",
                        Citron::Diag::FramesPresentedRef().load(std::memory_order_relaxed),
                        Citron::Diag::PipelinesCreatedRef().load(std::memory_order_relaxed),
                        Citron::Diag::QueueBuffersRef().load(std::memory_order_relaxed),
                        reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
        }
        if (citron_candidate_name != nullptr) {
            LOG_WARNING(Render_Vulkan,
                        "Citron diag AM CANDIDATE queued name={} message={} stage={} "
                        "frames={} pipelines={} queue_buffers={} system_event={:#x}",
                        citron_candidate_name, static_cast<u32>(citron_candidate_message),
                        m_citron_candidate_stage,
                        Citron::Diag::FramesPresentedRef().load(std::memory_order_relaxed),
                        Citron::Diag::PipelinesCreatedRef().load(std::memory_order_relaxed),
                        Citron::Diag::QueueBuffersRef().load(std::memory_order_relaxed),
                        reinterpret_cast<std::uintptr_t>(m_system_event.GetHandle()));
            this->SignalSystemEventIfNeeded(kernel);
        }
    }
""")

# --- v1.2: thread map (all guest threads, last call/wait) ------------------
# v1.1 device logs (Thaynan): Smash consumed focus x2 + all five AM
# candidates and went back to waiting on am-system-event, frames=0, never
# reaching EnsureSaveData/pipelines. Pikmin 3 Deluxe runs with a single
# focus message, never re-arms, frames=42, and its thread 80 waits on
# am-gpu-error-event while other threads present -- so Smash thread 80 is
# probably a normal message loop and the real stall is another thread.
# v1.2 changes no behaviour and adds no message: it records the last HLE
# service call per guest thread at IPC dispatch, and the vsync hook dumps
# every kernel thread (id/type/state/wait-reason/last SVC/PC/LR/priority/
# core/program/address+condvar keys/last service call+age) at ~20s and
# every 30s while no frame presented (once if presenting, comparison).
# Contorno/candidatas v1.0/v1.1 mantidos; workers/BCn/async iguais.
# Critério: nomear thread/chamada onde o Smash realmente para.
SERVICE_CPP = "src/core/hle/service/service.cpp"
patch(SERVICE_CPP, '#include "common/logging.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n'
      '#include "core/hle/kernel/k_thread.h"\n')
patch(SERVICE_CPP,
      """    LOG_TRACE(Service, "{}", MakeFunctionString(info->name, GetServiceName(), ctx.CommandBuffer()));
    handler_invoker(this, info->handler_callback, ctx);
}

void ServiceFrameworkBase::InvokeRequestTipc(HLERequestContext& ctx) {""",
      """    LOG_TRACE(Service, "{}", MakeFunctionString(info->name, GetServiceName(), ctx.CommandBuffer()));
    // Citron Reborn v1.2/v1.4: last call + in-flight handler (thread map).
    Citron::Diag::NoteThreadServiceCall(ctx.GetThread().GetThreadId(), service_name, info->name,
                                        static_cast<std::uint64_t>(ctx.GetCommand()));
    Citron::Diag::NoteIpcBegin(ctx.GetThread().GetThreadId(), service_name, info->name,
                               static_cast<std::uint64_t>(ctx.GetCommand()));
    handler_invoker(this, info->handler_callback, ctx);
    Citron::Diag::NoteIpcEnd(ctx.GetThread().GetThreadId());
}

void ServiceFrameworkBase::InvokeRequestTipc(HLERequestContext& ctx) {""")
patch(SERVICE_CPP,
      """    LOG_TRACE(Service, "{}", MakeFunctionString(info->name, GetServiceName(), ctx.CommandBuffer()));
    handler_invoker(this, info->handler_callback, ctx);
}

Result ServiceFrameworkBase::HandleSyncRequest""",
      """    LOG_TRACE(Service, "{}", MakeFunctionString(info->name, GetServiceName(), ctx.CommandBuffer()));
    // Citron Reborn v1.2/v1.4: last call + in-flight handler (thread map).
    Citron::Diag::NoteThreadServiceCall(ctx.GetThread().GetThreadId(), service_name, info->name,
                                        static_cast<std::uint64_t>(ctx.GetCommand()));
    Citron::Diag::NoteIpcBegin(ctx.GetThread().GetThreadId(), service_name, info->name,
                               static_cast<std::uint64_t>(ctx.GetCommand()));
    handler_invoker(this, info->handler_callback, ctx);
    Citron::Diag::NoteIpcEnd(ctx.GetThread().GetThreadId());
}

Result ServiceFrameworkBase::HandleSyncRequest""")
# v1.4: name service-lock contention (a handler holding LockService forever
# queues every later request to that service behind it).
patch(SERVICE_CPP,
      """Result ServiceFrameworkBase::HandleSyncRequest(Kernel::KServerSession& session,
                                               HLERequestContext& ctx) {
    const auto guard = LockService();
""",
      """Result ServiceFrameworkBase::HandleSyncRequest(Kernel::KServerSession& session,
                                               HLERequestContext& ctx) {
    const std::int64_t citron_lock_start = Citron::Diag::NowMs();
    const auto guard = LockService();
    const std::int64_t citron_lock_age = Citron::Diag::NowMs() - citron_lock_start;
    if (citron_lock_age >= 100) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag IPC LOCK service={} thread={} cmd={} lock_wait_ms={}",
                    service_name, ctx.GetThread().GetThreadId(), ctx.GetCommand(),
                    citron_lock_age);
    }
""")
patch(VSYNC_MANAGER, '#include "core/hle/service/os/event.h"\n',
      '#include "core/hle/kernel/global_scheduler_context.h"\n'
      '#include "core/hle/kernel/k_process.h"\n'
      '#include "core/hle/kernel/k_scheduler.h"\n'
      '#include "core/hle/kernel/k_thread.h"\n'
      '#include "core/hle/kernel/kernel.h"\n'
      '#include "core/hle/service/os/event.h"\n')
patch(VSYNC_MANAGER,
      """    for (auto* event : m_vsync_events) {
        event->Signal(kernel);
    }
}""",
      """    // Citron Reborn v1.2: thread map dump (see patch notes). Runs under
    // the scheduler lock, before signaling this vsync; PC/LR of a running
    // thread may be stale, waiting threads are exact.
    if (Citron::Diag::ThreadMapDue()) {
        Kernel::KScopedSchedulerLock citron_lock{kernel};
        const auto& citron_threads = kernel.GlobalSchedulerContext().GetThreadList();
        LOG_ERROR(Render_Vulkan,
                  "Citron diag THREAD MAP begin threads={} frames={} queue_buffers={} "
                  "pipelines={} vsyncs={}",
                  citron_threads.size(),
                  Citron::Diag::FramesPresentedRef().load(std::memory_order_relaxed),
                  Citron::Diag::QueueBuffersRef().load(std::memory_order_relaxed),
                  Citron::Diag::PipelinesCreatedRef().load(std::memory_order_relaxed),
                  Citron::Diag::VsyncsRef().load(std::memory_order_relaxed));
        for (auto* citron_thread : citron_threads) {
            if (citron_thread == nullptr) {
                continue;
            }
            const auto citron_call =
                Citron::Diag::LookupThreadServiceCall(citron_thread->GetThreadId());
            const auto citron_info =
                Citron::Diag::LookupThreadInfo(citron_thread->GetThreadId());
            const auto citron_delta = Citron::Diag::NoteThreadMapSample(
                citron_thread->GetThreadId(), citron_thread->GetCpuTime(),
                citron_thread->GetYieldScheduleCount());
            const auto citron_wait =
                Citron::Diag::LookupGuestWait(citron_thread->GetThreadId());
            const auto citron_ipc =
                Citron::Diag::LookupIpcInFlight(citron_thread->GetThreadId());
            const auto* citron_owner = citron_thread->GetOwnerProcess();
            const auto& citron_ctx = citron_thread->GetContext();
            LOG_ERROR(Render_Vulkan,
                      "Citron diag THREAD id={} name={} entry={:#x} creator={} started={} "
                      "type={} state={} raw_state={} wait_reason={} wait_reason_name={} "
                      "svc_id={} svc_id_hex={:#x} calling_svc={} pc={:#x} lr={:#x} sp={:#x} prio={} "
                      "base_prio={} core={} current_core={} program={:#x} addr_key={:#x} "
                      "condvar_key={:#x} cpu_time={} last_sched_tick={} sched_count={} "
                      "suspended={} cpu_delta={} sched_delta={} delta_first={} "
                      "wait_active={} wait_age_ms={} wait_timeout_ns={} wait_num={} "
                      "wait_handle0={:#x} wait_handle1={:#x} wait_obj0={:#x} wait_type0={} "
                      "wait_owner0={} last_service={} last_function={} last_cmd={} "
                      "last_call_age_ms={} service_calls={} ipc_in_flight={} ipc_service={} "
                      "ipc_function={} ipc_cmd={} ipc_age_ms={}",
                      citron_thread->GetThreadId(), citron_info.name, citron_info.entry,
                      citron_info.creator_thread, citron_info.started,
                      static_cast<std::uint32_t>(citron_thread->GetThreadType()),
                      static_cast<std::uint32_t>(citron_thread->GetState()),
                      static_cast<std::uint32_t>(citron_thread->GetRawState()),
                      static_cast<std::uint32_t>(citron_thread->GetWaitReasonForDebugging()),
                      Citron::Diag::WaitReasonName(static_cast<std::uint32_t>(
                          citron_thread->GetWaitReasonForDebugging())),
                      static_cast<std::uint32_t>(citron_thread->GetSvcId()),
                      static_cast<std::uint32_t>(citron_thread->GetSvcId()),
                      citron_thread->IsCallingSvc(), citron_ctx.pc, citron_ctx.lr, citron_ctx.sp,
                      citron_thread->GetPriority(), citron_thread->GetBasePriority(),
                      citron_thread->GetActiveCore(), citron_thread->GetCurrentCore(),
                      citron_owner ? citron_owner->GetProgramId() : 0,
                      citron_thread->GetAddressKey().GetValue(),
                      citron_thread->GetConditionVariableKey(), citron_thread->GetCpuTime(),
                      citron_thread->GetLastScheduledTick(),
                      citron_thread->GetYieldScheduleCount(), citron_thread->IsSuspended(),
                      citron_delta.cpu_time, citron_delta.sched_count, citron_delta.first,
                      citron_wait.active, citron_wait.age_ms, citron_wait.timeout_ns,
                      citron_wait.num_handles, citron_wait.handle0, citron_wait.handle1,
                      citron_wait.obj0, citron_wait.type0, citron_wait.owner0,
                      citron_call.service, citron_call.function, citron_call.command,
                      citron_call.time_ms ? Citron::Diag::NowMs() - citron_call.time_ms : -1,
                      citron_call.count, citron_ipc.active, citron_ipc.service,
                      citron_ipc.function, citron_ipc.command,
                      citron_ipc.active ? Citron::Diag::NowMs() - citron_ipc.start_ms : -1);
        }
        LOG_ERROR(Render_Vulkan, "Citron diag THREAD MAP end");
        Citron::Diag::DumpGuestWaits();
    }
    for (auto* event : m_vsync_events) {
        event->Signal(kernel);
    }
}""")


# --- v1.3: name every wait owner + condvar + thread creation (internal) ----
# VSPhone v1.2 log (Smash, update 13.0.5 activated): hang ~4.7s after load,
# right after HID sixaxis init; frames=0, pipelines=3; 11 guest threads,
# 10 in nn::os::WaitEvent at the same PC, thread 82 in
# WaitProcessWideKeyAtomic (condvar). AM system event already consumed,
# vi-vsync cycling. Hypothesis: job dispatch signal lost/never sent, or an
# HLE service event that never signals. v1.2 could not name the WaitEvent
# owners (service events were "unregistered": ServiceContext::CreateEvent
# receives a name and discards it) nor any condvar Signal.
# v1.3 is diagnostic only, zero behaviour change, internal VSPhone test
# build -- delivery still requires the game opening 100% with screen shown:
#  * ServiceContext::CreateEvent registers svc-<name> for every HLE service
#    event (HID/vi/audren/nvdrv/fs/...), AM names overwrite as before, and
#    GetDisplayVsyncEvent registers vi-vsync-event with the display id.
#  * Event Signal/Reset log budget is per handle (64) under a global cap.
#  * Guest waits: every unsatisfied WaitSynchronization registers a slot
#    (finite timeouts too); resolve lines capped per thread for finite
#    waits. THREAD MAP joins thread -> active wait handle/obj/type/owner,
#    prints registered name/entry/creator, svc_id decimal+hex separate from
#    calling_svc, and cpu_time/sched_count deltas since the previous dump.
#  * Condvar: Wait/Signal/SignalImpl log address/cv_key/tag/count/waiters/
#    prev_tag/owner, capped per cv_key.
#  * CreateThread/StartThread log id/entry/arg/prio/core/creator/program.
KERNEL_HELPERS_CPP = "src/core/hle/service/kernel_helpers.cpp"
patch(KERNEL_HELPERS_CPP, '#include "core/core.h"\n',
      '#include "common/citron_diag.h"\n#include "core/core.h"\n')
patch(KERNEL_HELPERS_CPP,
      """    // Register the event.
    Kernel::KEvent::Register(kernel, event);

    return event;
""",
      """    // Register the event.
    Kernel::KEvent::Register(kernel, event);

    // Citron Reborn v1.3: the name was received and discarded; register it
    // so guest waits on HID/vi/audren/nvdrv/fs events name their owner.
    Citron::Diag::NoteEventOwner(
        std::addressof(event->GetReadableEvent()), "svc-" + name,
        process != nullptr ? process->GetProgramId() : 0, 0);

    return event;
""")
APP_DISPLAY_CPP = "src/core/hle/service/vi/application_display_service.cpp"
patch(APP_DISPLAY_CPP, '#include "core/hle/service/cmif_serialization.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n'
      '#include "core/hle/service/cmif_serialization.h"\n')
patch(APP_DISPLAY_CPP,
      """    m_container->LinkVsyncEvent(display_id, &it->second);
    *out_vsync_event = it->second.GetHandle();
""",
      """    m_container->LinkVsyncEvent(display_id, &it->second);
    *out_vsync_event = it->second.GetHandle();
    // Citron Reborn v1.3: name the vsync event handed to the guest.
    Citron::Diag::NoteEventOwner(*out_vsync_event, "vi-vsync-event", 0, display_id);
""")
SVC_CONDVAR = "src/core/hle/kernel/svc/svc_condition_variable.cpp"
patch(SVC_CONDVAR, '#include "core/core.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "core/core.h"\n'
      '#include "core/hle/kernel/k_thread.h"\n')
patch(SVC_CONDVAR,
      """    // Wait on the condition variable.
    R_RETURN(
        GetCurrentProcess(system.Kernel())
            .WaitConditionVariable(address, Common::AlignDown(cv_key, sizeof(u32)), tag, timeout));
""",
      """    // Citron Reborn v1.3: condvar wait entry/exit (capped per cv_key).
    const std::uint64_t citron_cv_key = Common::AlignDown(cv_key, sizeof(u32));
    const std::uint64_t citron_thread = GetCurrentThread(system.Kernel()).GetThreadId();
    const std::int64_t citron_start = Citron::Diag::NowMs();
    if (Citron::Diag::CondvarLogAllowed(citron_cv_key)) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag CONDVAR WAIT begin thread={} address={:#x} cv_key={:#x} "
                    "tag={:#x} timeout_ns={} mutex_word={:#x} cv_word={:#x} program={:#x}",
                    citron_thread, address, citron_cv_key, tag, timeout_ns,
                    GetCurrentMemory(system.Kernel()).Read32(address),
                    GetCurrentMemory(system.Kernel()).Read32(citron_cv_key),
                    GetCurrentProcess(system.Kernel()).GetProgramId());
    }
    const Result citron_result = GetCurrentProcess(system.Kernel())
                                     .WaitConditionVariable(address, citron_cv_key, tag, timeout);
    if (Citron::Diag::CondvarLogAllowed(citron_cv_key)) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag CONDVAR WAIT end thread={} address={:#x} cv_key={:#x} "
                    "tag={:#x} age_ms={} result={:#x}",
                    citron_thread, address, citron_cv_key, tag,
                    Citron::Diag::NowMs() - citron_start,
                    static_cast<std::uint32_t>(citron_result.raw));
    }
    R_RETURN(citron_result);
""")
patch(SVC_CONDVAR,
      """void SignalProcessWideKey(Core::System& system, u64 cv_key, s32 count) {
    LOG_TRACE(Kernel_SVC, "called, cv_key={:#x}, count={:#08x}", cv_key, count);
""",
      """void SignalProcessWideKey(Core::System& system, u64 cv_key, s32 count) {
    LOG_TRACE(Kernel_SVC, "called, cv_key={:#x}, count={:#08x}", cv_key, count);
    // Citron Reborn v1.3: who signals which condvar, and how many.
    if (Citron::Diag::CondvarLogAllowed(Common::AlignDown(cv_key, sizeof(u32)))) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag CONDVAR SIGNAL caller_thread={} cv_key={:#x} count={} "
                    "cv_word={:#x} caller_pc={:#x} caller_lr={:#x} program={:#x}",
                    GetCurrentThread(system.Kernel()).GetThreadId(),
                    Common::AlignDown(cv_key, sizeof(u32)), count,
                    GetCurrentMemory(system.Kernel())
                        .Read32(Common::AlignDown(cv_key, sizeof(u32))),
                    GetCurrentThread(system.Kernel()).GetContext().pc,
                    GetCurrentThread(system.Kernel()).GetContext().lr,
                    GetCurrentProcess(system.Kernel()).GetProgramId());
    }
""")
K_CONDVAR = "src/core/hle/kernel/k_condition_variable.cpp"
patch(K_CONDVAR, '#include "core/arm/exclusive_monitor.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n'
      '#include "core/arm/exclusive_monitor.h"\n')
patch(K_CONDVAR,
      """    if (can_access) {
        if (prev_tag == Svc::InvalidHandle) {
""",
      """    // Citron Reborn v1.3: signalled waiter reacquiring the mutex.
    if (Citron::Diag::CondvarLogAllowed(thread->GetConditionVariableKey())) {
        LOG_WARNING(Render_Vulkan,
                    "Citron diag CONDVAR SIGNALIMPL thread={} address={:#x} cv_key={:#x} "
                    "tag={:#x} prev_tag={:#x} can_access={}",
                    thread->GetThreadId(), GetInteger(address),
                    thread->GetConditionVariableKey(), own_tag, prev_tag, can_access);
    }
    if (can_access) {
        if (prev_tag == Svc::InvalidHandle) {
""")
patch(K_CONDVAR,
      """        // If we have no waiters, clear the has waiter flag.
        if (it == m_tree.end() || it->GetConditionVariableKey() != cv_key) {
""",
      """        // Citron Reborn v1.3: how many waiters this signal actually woke.
        if (Citron::Diag::CondvarLogAllowed(cv_key)) {
            LOG_WARNING(Render_Vulkan,
                        "Citron diag CONDVAR SIGNAL done cv_key={:#x} count={} "
                        "waiters_signaled={} has_more_waiters={}",
                        cv_key, count, num_waiters,
                        it != m_tree.end() && it->GetConditionVariableKey() == cv_key);
        }
        // If we have no waiters, clear the has waiter flag.
        if (it == m_tree.end() || it->GetConditionVariableKey() != cv_key) {
""")
patch(K_CONDVAR,
      """        // Begin waiting.
        wait_queue.SetHardwareTimer(timer);
        cur_thread->BeginWait(m_system.Kernel(), std::addressof(wait_queue));
""",
      """        // Citron Reborn v1.3: waiter inserted on the condvar tree.
        if (Citron::Diag::CondvarLogAllowed(key)) {
            LOG_WARNING(Render_Vulkan,
                        "Citron diag CONDVAR WAIT inserted thread={} address={:#x} "
                        "cv_key={:#x} tag={:#x} timeout={}",
                        cur_thread->GetThreadId(), GetInteger(addr), key, value, timeout);
        }
        // Begin waiting.
        wait_queue.SetHardwareTimer(timer);
        cur_thread->BeginWait(m_system.Kernel(), std::addressof(wait_queue));
""")
SVC_THREAD = "src/core/hle/kernel/svc/svc_thread.cpp"
patch(SVC_THREAD, '#include "common/scope_exit.h"\n',
      '#include "common/citron_diag.h"\n#include "common/scope_exit.h"\n')
patch(SVC_THREAD,
      """    // Pass the thread handle to the thread local region.
    process.GetMemory().Write32(GetInteger(thread->GetTlsAddress()) + 0x110, *out_handle);
""",
      """    // Pass the thread handle to the thread local region.
    process.GetMemory().Write32(GetInteger(thread->GetTlsAddress()) + 0x110, *out_handle);

    // Citron Reborn v1.3: thread creation registry for the thread map.
    Citron::Diag::NoteThreadCreated(
        thread->GetThreadId(), "user-thread", entry_point, arg, priority, core_id,
        GetCurrentThread(kernel).GetThreadId(), process.GetProgramId());
""")
patch(SVC_THREAD,
      """    // Try to start the thread.
    R_TRY(thread->Run(system.Kernel()));
""",
      """    // Citron Reborn v1.3: thread start registry for the thread map.
    Citron::Diag::NoteThreadStarted(thread->GetThreadId());
    // Try to start the thread.
    R_TRY(thread->Run(system.Kernel()));
""")

# --- v1.4: IPC in flight + service lock + condvar words (internal) --------
# v1.3 VSPhone log: frames=0 pipelines=3 queue_buffers=0; only 2 active
# guest waits (total 3: thread 81 am-gpu-error, 82 am-system, the normal
# AM message loop pair), 10 threads wait_reason=2. In Lemon's enum
# ThreadWaitReasonForDebugging 1=Sleep 2=IPC 3=Synchronization
# 4=ConditionVar, so the ten are waiting for HLE service replies, not AM
# events; any alternating am-gpu/am-system owner list for them cannot come
# from the map (inactive snapshot owner was a default) and v1.4 prints
# wait_owner0=none for inactive waits. Condvar key signalled 231x with
# waiters 0/1 and never unstuck the predicate. v1.4 diagnostic only:
#  * IPC in-flight registry around every handler (HIPC+TIPC); map prints
#    ipc_in_flight/service/function/cmd/age and wait_reason_name, handler
#    returns >=1s log IPC END. A handler that never returns names itself.
#  * HandleSyncRequest logs LockService waits >=100ms (service/thread/cmd).
#  * Condvar WAIT/SIGNAL log mutex_word/cv_word and caller pc/lr.
# Delivery still requires Smash opening 100% with screen shown.

# --- v1.5: shared framebuffer stride in pixels + compose diag (internal) ---
# v1.4 VSPhone log: Smash presents (frames/queue_buffers 12438, pipelines
# 302) but screen black, FPS 0; no IPC in flight, no service lock. The
# shared-buffer layer is created via CreateStrayLayer and can sit opaque
# over the game. MakeGraphicBuffer set stride to
# SharedBufferBlockLinearStride (1280*4=5120, bytes), while the rest of
# Lemon treats FramebufferConfig/HwcLayer stride as pixels
# (AccelerateDisplay pixel_stride, Layer::GetSizeInBytes =
# stride*height*bpp): size quadruples, texture lookup misses and the raw
# deswizzle reads past the slot, producing black. v1.5 single behaviour
# change: stride = SharedBufferWidth (1280 pixels). Capped COMPOSE/SHARED
# logs name which layer is black if it stays black. Internal test only;
# delivery still requires Smash image visible, FPS > 0, screen shown.
SHARED_BUFFER_CPP = "src/core/hle/service/vi/shared_buffer_manager.cpp"
patch(SHARED_BUFFER_CPP,
      "    buffer->stride = SharedBufferBlockLinearStride;\n",
      "    // Citron Reborn v1.5: stride in pixels, not bytes (see patch notes).\n"
      "    buffer->stride = SharedBufferWidth;\n")
patch(SHARED_BUFFER_CPP,
      """        // Assign outputs.
        *out_buffer_id = m_buffer_id;
        *out_layer_handle = session.layer_id;
""",
      """        // Assign outputs.
        *out_buffer_id = m_buffer_id;
        *out_layer_handle = session.layer_id;
        LOG_WARNING(Service_VI,
                    "Citron diag SHARED CreateSession layer_id={} display_id={} "
                    "enable_blending={} slot_base={} buffer_id={}",
                    session.layer_id, display_id, enable_blending,
                    session.presentation_slot_base, m_buffer_id);
""")
patch(SHARED_BUFFER_CPP,
      """        *out_target_slot = static_cast<s64>(
            GetPresentationSlot(session->presentation_slot_base, static_cast<u32>(slot)));
    }
""",
      """        *out_target_slot = static_cast<s64>(
            GetPresentationSlot(session->presentation_slot_base, static_cast<u32>(slot)));
    }
    {
        static int citron_shared_acquire_logs = 0;
        if (citron_shared_acquire_logs < 32) {
            citron_shared_acquire_logs++;
            LOG_WARNING(Service_VI,
                        "Citron diag SHARED Acquire layer_id={} producer_slot={} "
                        "target_slot={}",
                        layer_id, slot, *out_target_slot);
        }
    }
""")
patch(SHARED_BUFFER_CPP,
      """    R_UNLESS(producer->QueueBuffer(producer_slot, input, std::addressof(output)) ==
                 android::Status::NoError,
             VI::ResultOperationFailed);

    // We succeeded.
    R_SUCCEED();
}

Result SharedBufferManager::CancelSharedFrameBuffer""",
      """    R_UNLESS(producer->QueueBuffer(producer_slot, input, std::addressof(output)) ==
                 android::Status::NoError,
             VI::ResultOperationFailed);

    {
        static int citron_shared_present_logs = 0;
        if (citron_shared_present_logs < 32) {
            citron_shared_present_logs++;
            LOG_WARNING(Service_VI,
                        "Citron diag SHARED Present layer_id={} slot={} "
                        "producer_slot={} transform={} swap_interval={}",
                        layer_id, slot, producer_slot, transform, swap_interval);
        }
    }
    // We succeeded.
    R_SUCCEED();
}

Result SharedBufferManager::CancelSharedFrameBuffer""")
patch(SHARED_BUFFER_CPP,
      """    // Cancel.
    producer->CancelBuffer(producer_slot, android::Fence::NoFence());
""",
      """    // Cancel.
    producer->CancelBuffer(producer_slot, android::Fence::NoFence());
    LOG_WARNING(Service_VI, "Citron diag SHARED Cancel layer_id={} slot={} producer_slot={}",
                layer_id, slot, producer_slot);
""")
HARDWARE_COMPOSER_CPP = "src/core/hle/service/nvnflinger/hardware_composer.cpp"
patch(HARDWARE_COMPOSER_CPP, '#include <optional>\n',
      '#include <optional>\n\n#include "common/logging.h"\n')
patch(HARDWARE_COMPOSER_CPP,
      """        const auto& buffer = m_framebuffers[consumer_id];
        const auto& item = buffer.item;
        const auto& igbp_buffer = *item.graphic_buffer;
""",
      """        const auto& buffer = m_framebuffers[consumer_id];
        const auto& item = buffer.item;
        const auto& igbp_buffer = *item.graphic_buffer;

        // Citron Reborn v1.5: capped layer-stack dump (first frames, then
        // every 600) naming which layer could cover the game black.
        if (m_frame_number < 5 || m_frame_number % 600 == 0) {
            LOG_WARNING(Service_Nvnflinger,
                        "Citron diag COMPOSE frame={} consumer_id={} z_index={} "
                        "blending={:#x} visible={} is_overlay={} buffer_handle={} "
                        "offset={} format={} width={} height={} stride={} "
                        "crop=({},{},{},{}) transform={} layer_stack_mask={:#x}",
                        m_frame_number, consumer_id, layer->z_index,
                        static_cast<u32>(layer->blending), layer->visible, layer->is_overlay,
                        igbp_buffer.BufferId(), igbp_buffer.Offset(),
                        static_cast<u32>(igbp_buffer.ExternalFormat()), igbp_buffer.Width(),
                        igbp_buffer.Height(), igbp_buffer.Stride(), item.crop.left,
                        item.crop.top, item.crop.right, item.crop.bottom,
                        static_cast<u32>(item.transform),
                        layer->layer_stack_mask);
        }
""")

# --- v1.6: present-source pixel diag (internal, zero behaviour) -----------
# v1.5 VSPhone: Smash FPS 59.5, COMPOSE 1280x720 visible alpha255
# content_present, SHARED acquire/compose ~57fps, but image black. Stride
# fix unstuck FPS; black origin unknown: guest framebuffer pixels zero,
# shared opaque layer over game, accelerated texture black, or raw
# deswizzle/format. v1.6 samples guest memory per presented layer in
# Layer::ConfigureDraw (sparse nonzero/checksum + centre u32, capped) and
# logs accelerated vs raw + full config. Nonzero guest + black screen =
# present/blending/driver; zero guest = rendering/BCn/shader upstream.
PRESENT_LAYER_CPP = "src/video_core/renderer_vulkan/present/layer.cpp"
patch(PRESENT_LAYER_CPP, '#include "common/settings.h"\n',
      '#include "common/logging.h"\n#include "common/settings.h"\n')
patch(PRESENT_LAYER_CPP,
      """    const bool use_accelerated = texture_info.has_value();
""",
      """    const bool use_accelerated = texture_info.has_value();

    // Citron Reborn v1.6: capped present-source pixel sample per layer.
    {
        static u64 citron_present_calls = 0;
        const u64 citron_call = citron_present_calls++;
        if (citron_call < 10 || citron_call % 600 == 0) {
            const u64 citron_size = static_cast<u64>(framebuffer.stride) *
                                    framebuffer.height * GetBytesPerPixel(framebuffer);
            const u8* citron_ptr =
                device_memory.GetPointer<u8>(framebuffer.address + framebuffer.offset);
            u32 citron_nonzero = 0;
            u32 citron_samples = 0;
            u64 citron_checksum = 0;
            u32 citron_centre = 0;
            if (citron_ptr && citron_size >= 4) {
                const u64 citron_words = citron_size / 4;
                const u64 citron_step = citron_words > 4096 ? citron_words / 4096 : 1;
                const u32* citron_words_ptr = reinterpret_cast<const u32*>(citron_ptr);
                for (u64 i = 0; i < citron_words; i += citron_step) {
                    const u32 citron_word = citron_words_ptr[i];
                    citron_samples++;
                    citron_checksum += citron_word;
                    if (citron_word != 0 && citron_word != 0xFF000000) {
                        citron_nonzero++;
                    }
                }
                citron_centre = citron_words_ptr[citron_words / 2];
            }
            LOG_WARNING(Render_Vulkan,
                        "Citron diag PRESENT call={} accelerated={} addr={:#x} offset={} "
                        "width={} height={} stride={} format={} blending={} mask={:#x} "
                        "crop=({},{},{},{}) tex={}x{} scaled={}x{} ptr={} samples={} "
                        "guest_cpu_nonzero={} guest_cpu_checksum={:#x} guest_cpu_centre={:#010x}",
                        citron_call, use_accelerated, framebuffer.address, framebuffer.offset,
                        framebuffer.width, framebuffer.height, framebuffer.stride,
                        static_cast<u32>(framebuffer.pixel_format),
                        static_cast<u32>(framebuffer.blending), framebuffer.layer_stack_mask,
                        framebuffer.crop_rect.left, framebuffer.crop_rect.top,
                        framebuffer.crop_rect.right, framebuffer.crop_rect.bottom,
                        texture_width, texture_height, scaled_width, scaled_height,
                        citron_ptr != nullptr, citron_samples, citron_nonzero, citron_checksum,
                        citron_centre);
        }
    }
""")
# COMPOSE: also name total stack size so a missing game layer is visible.
patch(HARDWARE_COMPOSER_CPP,
      '"Citron diag COMPOSE frame={} consumer_id={} z_index={} "',
      '"Citron diag COMPOSE frame={} stack_layers={} consumer_id={} z_index={} "')
patch(HARDWARE_COMPOSER_CPP,
      "                        m_frame_number, consumer_id, layer->z_index,",
      "                        m_frame_number, display.stack.layers.size(), consumer_id,\n"
      "                        layer->z_index,")

# --- v1.7: GPU readback + draw counters (internal, zero behaviour) -------
# v1.6 guest-CPU sample was zero, but accelerated image lives in Vulkan
# texture and need not be in guest memory. v1.7 copies presented image to
# staging (capped, Finish stall only on sampled calls), samples GPU pixels,
# logs guest format/swizzle/layout, driver, BCn setting, draws/clears/
# blits/shader-errors counters. GPU nonzero + black = present/driver;
# GPU zero + draws = render black; GPU zero + no draws = no content yet.
VK_RASTERIZER_CPP = "src/video_core/renderer_vulkan/vk_rasterizer.cpp"
patch(VK_RASTERIZER_CPP, '#include "common/assert.h"\n',
      '#include "common/assert.h"\n#include "common/citron_diag.h"\n')
patch(VK_RASTERIZER_CPP,
      "void RasterizerVulkan::Draw(bool is_indexed, u32 instance_count) {\n",
      "void RasterizerVulkan::Draw(bool is_indexed, u32 instance_count) {\n"
      "    Citron::Diag::DrawsRef().fetch_add(1, std::memory_order_relaxed);\n")
patch(VK_RASTERIZER_CPP,
      "void RasterizerVulkan::DrawTexture() {\n",
      "void RasterizerVulkan::DrawTexture() {\n"
      "    Citron::Diag::DrawsRef().fetch_add(1, std::memory_order_relaxed);\n")
patch(VK_RASTERIZER_CPP,
      "            blit_image.ClearColor(framebuffer, color_mask, regs.clear_color, dst_region);\n",
      "            Citron::Diag::ClearsRef().fetch_add(1, std::memory_order_relaxed);\n"
      "            blit_image.ClearColor(framebuffer, color_mask, regs.clear_color, dst_region);\n")
patch(VK_RASTERIZER_CPP,
      "    return texture_cache.BlitImage(dst, src, copy_config);\n",
      "    Citron::Diag::BlitsRef().fetch_add(1, std::memory_order_relaxed);\n"
      "    return texture_cache.BlitImage(dst, src, copy_config);\n")
patch(VK_RASTERIZER_CPP,
      """    info.scaled_width = scaled ? resolution.ScaleUp(info.width) : info.width;
    info.scaled_height = scaled ? resolution.ScaleUp(info.height) : info.height;
    return info;""",
      """    info.scaled_width = scaled ? resolution.ScaleUp(info.width) : info.width;
    info.scaled_height = scaled ? resolution.ScaleUp(info.height) : info.height;
    info.guest_format = static_cast<u32>(image_view->format);
    info.swizzle_r = static_cast<u32>(image_view->Swizzle().r);
    info.swizzle_g = static_cast<u32>(image_view->Swizzle().g);
    info.swizzle_b = static_cast<u32>(image_view->Swizzle().b);
    info.swizzle_a = static_cast<u32>(image_view->Swizzle().a);
    return info;""")
VK_BLIT_SCREEN_H = "src/video_core/renderer_vulkan/vk_blit_screen.h"
patch(VK_BLIT_SCREEN_H,
      """    u32 scaled_width{};
    u32 scaled_height{};
};""",
      """    u32 scaled_width{};
    u32 scaled_height{};
    u32 guest_format{};
    u32 swizzle_r{};
    u32 swizzle_g{};
    u32 swizzle_b{};
    u32 swizzle_a{};
};""")
VK_PIPELINE_CACHE_CPP = "src/video_core/renderer_vulkan/vk_pipeline_cache.cpp"
patch(VK_PIPELINE_CACHE_CPP, '#include "common/alignment.h"\n#include "common/citron_diag.h"\n',
      '#include "common/alignment.h"\n#include "common/citron_diag.h"\n')
patch(VK_PIPELINE_CACHE_CPP,
      '    LOG_ERROR(Render_Vulkan, "{}", exception.what());\n    return nullptr;\n}\n\nstd::unique_ptr<GraphicsPipeline> PipelineCache::CreateGraphicsPipeline() {',
      '    Citron::Diag::ShaderErrorsRef().fetch_add(1, std::memory_order_relaxed);\n'
      '    LOG_ERROR(Render_Vulkan, "Citron diag SHADER_ERROR {}", exception.what());\n'
      '    return nullptr;\n}\n\nstd::unique_ptr<GraphicsPipeline> PipelineCache::CreateGraphicsPipeline() {')
patch(PRESENT_LAYER_CPP, '#include "common/logging.h"\n#include "common/settings.h"\n',
      '#include "common/citron_diag.h"\n#include "common/logging.h"\n#include "common/settings.h"\n'
      '#include "video_core/vulkan_common/vulkan_device.h"\n')
patch(PRESENT_LAYER_CPP,
      """    UpdateDescriptorSet(device, source_image_view, sampler, image_index);
    *out_descriptor_set = descriptor_sets[image_index];
}""",
      """    UpdateDescriptorSet(device, source_image_view, sampler, image_index);
    *out_descriptor_set = descriptor_sets[image_index];

    // Citron Reborn v1.7: capped GPU readback of presented image.
    {
        static u64 citron_readback_calls = 0;
        const u64 citron_rb = citron_readback_calls++;
        if ((citron_rb < 10 || citron_rb % 600 == 0) && buffer && scaled_width > 0 &&
            scaled_height > 0) {
            const VkBufferImageCopy citron_copy{
                .bufferOffset = 0,
                .bufferRowLength = 0,
                .bufferImageHeight = 0,
                .imageSubresource = {.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT,
                                     .mipLevel = 0,
                                     .baseArrayLayer = 0,
                                     .layerCount = 1},
                .imageOffset = {.x = 0, .y = 0, .z = 0},
                .imageExtent = {.width = scaled_width, .height = scaled_height, .depth = 1},
            };
            const VkImage citron_image = source_image;
            const VkBuffer citron_buffer = *buffer;
            scheduler.Record([citron_image, citron_buffer, citron_copy](vk::CommandBuffer cmdbuf) {
                const VkImageMemoryBarrier citron_base{
                    .sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,
                    .pNext = nullptr,
                    .srcAccessMask = VK_ACCESS_SHADER_READ_BIT,
                    .dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT,
                    .oldLayout = VK_IMAGE_LAYOUT_GENERAL,
                    .newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                    .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
                    .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
                    .image = citron_image,
                    .subresourceRange = {.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT,
                                         .baseMipLevel = 0,
                                         .levelCount = 1,
                                         .baseArrayLayer = 0,
                                         .layerCount = 1},
                };
                cmdbuf.PipelineBarrier(VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT |
                                           VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                                       VK_PIPELINE_STAGE_TRANSFER_BIT, 0, citron_base);
                cmdbuf.CopyImageToBuffer(citron_image, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                                         citron_buffer, citron_copy);
                VkImageMemoryBarrier citron_back = citron_base;
                citron_back.srcAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
                citron_back.dstAccessMask = VK_ACCESS_SHADER_READ_BIT;
                citron_back.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
                citron_back.newLayout = VK_IMAGE_LAYOUT_GENERAL;
                cmdbuf.PipelineBarrier(VK_PIPELINE_STAGE_TRANSFER_BIT,
                                       VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT |
                                           VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                                       0, citron_back);
            });
            scheduler.Finish();
            buffer.Invalidate();
            const std::span<const u8> citron_mapped = buffer.Mapped();
            const u64 citron_words_total =
                std::min<u64>(citron_mapped.size() / 4,
                              static_cast<u64>(scaled_width) * scaled_height);
            u32 citron_gpu_nonzero = 0;
            u32 citron_gpu_samples = 0;
            u64 citron_gpu_checksum = 0;
            u32 citron_gpu_centre = 0;
            u32 citron_dark161616 = 0;
            u32 citron_black = 0;
            u32 citron_min_ch = 255;
            u32 citron_max_ch = 0;
            bool citron_seen[4096]{};
            u32 citron_unique_buckets = 0;
            if (citron_words_total > 0) {
                const u32* citron_wp = reinterpret_cast<const u32*>(citron_mapped.data());
                const u64 citron_step = citron_words_total > 4096 ? citron_words_total / 4096 : 1;
                for (u64 i = 0; i < citron_words_total; i += citron_step) {
                    const u32 citron_word = citron_wp[i];
                    citron_gpu_samples++;
                    citron_gpu_checksum += citron_word;
                    if (citron_word != 0 && citron_word != 0xFF000000) {
                        citron_gpu_nonzero++;
                    }
                    if (citron_word == 0xFF161616 || citron_word == 0x161616FF) {
                        citron_dark161616++;
                    }
                    if (citron_word == 0 || citron_word == 0xFF000000 ||
                        citron_word == 0x000000FF) {
                        citron_black++;
                    }
                    for (u32 citron_ch = 0; citron_ch < 3; citron_ch++) {
                        const u32 citron_v = (citron_word >> (citron_ch * 8)) & 0xFF;
                        citron_min_ch = std::min(citron_min_ch, citron_v);
                        citron_max_ch = std::max(citron_max_ch, citron_v);
                    }
                    const u32 citron_bucket =
                        ((citron_word ^ (citron_word >> 16)) * 2654435761u) >> 20;
                    if (!citron_seen[citron_bucket]) {
                        citron_seen[citron_bucket] = true;
                        citron_unique_buckets++;
                    }
                }
                citron_gpu_centre = citron_wp[citron_words_total / 2];
            }
            LOG_WARNING(Render_Vulkan,
                        "Citron diag READBACK call={} accelerated={} extent={}x{} "
                        "guest_format={} swizzle=({},{},{},{}) layout=GENERAL "
                        "gpu_nonzero={} gpu_samples={} gpu_checksum={:#x} "
                        "gpu_centre={:#010x} dark161616={} black={} min_ch={} "
                        "max_ch={} unique_buckets={} draws={} clears={} blits={} "
                        "shader_errors={} pipelines={} bcn_astc_setting={} driver={}",
                        citron_rb, use_accelerated, scaled_width, scaled_height,
                        texture_info ? texture_info->guest_format : 0,
                        texture_info ? texture_info->swizzle_r : 0,
                        texture_info ? texture_info->swizzle_g : 0,
                        texture_info ? texture_info->swizzle_b : 0,
                        texture_info ? texture_info->swizzle_a : 0, citron_gpu_nonzero,
                        citron_gpu_samples, citron_gpu_checksum, citron_gpu_centre,
                        citron_dark161616, citron_black, citron_min_ch, citron_max_ch,
                        citron_unique_buckets,
                        Citron::Diag::DrawsRef().load(std::memory_order_relaxed),
                        Citron::Diag::ClearsRef().load(std::memory_order_relaxed),
                        Citron::Diag::BlitsRef().load(std::memory_order_relaxed),
                        Citron::Diag::ShaderErrorsRef().load(std::memory_order_relaxed),
                        Citron::Diag::PipelinesCreatedRef().load(std::memory_order_relaxed),
                        Settings::values.bcn_astc_recompression.GetValue(),
                        device.GetDriverName());
        }
    }
}""")


# --- v1.9 variante A: Smash present direto da textura renderizada -------
# Emboar aprovou com travas. Causa: TryFindFramebufferImageView exigia
# cpu_addr exato via page_table; no Smash o endereco apresentado
# (address+offset) nao bate com a base da imagem renderizada, o present
# caia no unswizzle da memoria guest zerada (preto/cinza a FPS cheio,
# textura GPU com imagem, readback nonzero). Magenta v1.8 removido.
# Travas do fallback (so Smash, so quando lookup exato falha):
#  - offset respeitado: delta (cpu_addr - image.cpu_addr) so 0 ou
#    exatamente config.offset; qualquer outro deslocamento rejeita.
#  - tamanho exato do framebuffer e faixa guest contendo cpu_addr.
#  - desempate deterministico, nesta ordem: inicio exato (delta 0)
#    primeiro, menor faixa guest, modification_tick mais recente,
#    menor image id. So o vencedor entra (tick nao sobrescreve trava).
#  - log do fallback uma unica vez, com delta/faixa/tick.
# Outros jogos: lookup exato inalterado.
patch(TEXTURE_CACHE_H, "#include <limits>\n",
      "#include <atomic>\n#include <limits>\n")
patch(TEXTURE_CACHE_H,
      '    // TODO: Properly implement this\n    const auto it = page_table.find(cpu_addr >> YUZU_PAGEBITS);\n    if (it == page_table.end()) {\n        return {};\n    }\n    const auto& image_map_ids = it->second;\n    boost::container::small_vector<ImageId, 4> valid_image_ids;\n    for (const ImageMapId map_id : image_map_ids) {\n        const ImageMapView& map = slot_map_views[map_id];\n        const ImageBase& image = slot_images[map.image_id];\n        if (image.cpu_addr != cpu_addr) {\n            continue;\n        }\n        if (image.image_view_ids.empty()) {\n            continue;\n        }\n        valid_image_ids.push_back(map.image_id);\n    }\n\n',
      "    // TODO: Properly implement this\n    const auto it = page_table.find(cpu_addr >> YUZU_PAGEBITS);\n    boost::container::small_vector<ImageId, 4> valid_image_ids;\n    if (it != page_table.end()) {\n        const auto& image_map_ids = it->second;\n        for (const ImageMapId map_id : image_map_ids) {\n            const ImageMapView& map = slot_map_views[map_id];\n            const ImageBase& image = slot_images[map.image_id];\n            if (image.cpu_addr != cpu_addr) {\n                continue;\n            }\n            if (image.image_view_ids.empty()) {\n                continue;\n            }\n            valid_image_ids.push_back(map.image_id);\n        }\n    }\n\n    // Citron Reborn v1.9 variante A (Smash only, guards in patch notes):\n    // present the rendered texture directly when the exact lookup misses.\n    if (valid_image_ids.empty() &&\n        Settings::GetCurrentProgramID() == 0x01006A800016E000ULL) {\n        bool have_best = false;\n        bool best_exact_start = false;\n        u64 best_range = 0;\n        u64 best_tick = 0;\n        u64 best_delta = 0;\n        ImageId best_id{};\n        for (auto [image_id, image] : slot_images) {\n            if (image->image_view_ids.empty()) {\n                continue;\n            }\n            if (image->info.size.width != config.width ||\n                image->info.size.height != config.height) {\n                continue;\n            }\n            if (cpu_addr < image->cpu_addr || cpu_addr >= image->cpu_addr_end) {\n                continue;\n            }\n            const u64 delta = static_cast<u64>(cpu_addr - image->cpu_addr);\n            if (delta != 0 && delta != config.offset) {\n                continue;\n            }\n            const bool exact_start = delta == 0;\n            const u64 range =\n                static_cast<u64>(image->cpu_addr_end - image->cpu_addr);\n            const u64 tick = image->modification_tick;\n            const bool better =\n                !have_best || (exact_start != best_exact_start ? exact_start\n                              : range != best_range        ? range < best_range\n                              : tick != best_tick          ? tick > best_tick\n                                                           : image_id.index < best_id.index);\n            if (better) {\n                have_best = true;\n                best_exact_start = exact_start;\n                best_range = range;\n                best_tick = tick;\n                best_delta = delta;\n                best_id = image_id;\n            }\n        }\n        if (have_best) {\n            static std::atomic<bool> citron_fallback_logged{false};\n            if (!citron_fallback_logged.exchange(true)) {\n                LOG_WARNING(HW_GPU,\n                            \"Citron variante A fallback: cpu_addr={:#x} offset={} \"\n                            \"delta={} exact_start={} range={} tick={} size={}x{}\",\n                            cpu_addr, config.offset, best_delta, best_exact_start,\n                            best_range, best_tick, config.width, config.height);\n            }\n            valid_image_ids.push_back(best_id);\n        }\n    }\n    if (valid_image_ids.empty()) {\n        return {};\n    }\n\n")


# --- v2.0 B+C: Smash present por copia (blit/staging -> raw) -------------
# v1.9 (variante A) sem imagem: lookup acha textura, amostrar direto no
# Mali-G610 sai preto/cinza, readback GPU nonzero. v2.0 nao amostra a
# textura renderizada: copia para raw_images[index] (caminho dos outros
# jogos) e amostra a copia. B: vkCmdBlitImage textura->raw. C: se formato
# raw sem blit dst, CopyImageToBuffer staging -> CopyBufferToImage raw.
# So Smash + accelerated; outros jogos inalterados. Log uma vez B ou C.
patch(PRESENT_LAYER_CPP,
      """    if (!use_accelerated) {
        UpdateRawImage(framebuffer, image_index);
    }

    VkImage source_image = texture_info ? texture_info->image : *raw_images[image_index];
    VkImageView source_image_view =
        texture_info ? texture_info->image_view : *raw_image_views[image_index];
""",
      """    const bool citron_smash_copy =
        use_accelerated && Settings::GetCurrentProgramID() == 0x01006A800016E000ULL;
    if (!use_accelerated) {
        UpdateRawImage(framebuffer, image_index);
    } else if (citron_smash_copy) {
        const VkFormat citron_raw_format = GetFormat(framebuffer);
        const VkFormatProperties citron_props =
            device.GetPhysical().GetFormatProperties(citron_raw_format);
        const bool citron_can_blit =
            (citron_props.optimalTilingFeatures & VK_FORMAT_FEATURE_BLIT_DST_BIT) != 0 &&
            (citron_props.optimalTilingFeatures & VK_FORMAT_FEATURE_BLIT_SRC_BIT) != 0;
        {
            static std::atomic<bool> citron_bc_logged{false};
            if (!citron_bc_logged.exchange(true)) {
                LOG_WARNING(Render_Vulkan,
                            "Citron v2.1 present copy path={} src={}x{} dst={}x{}",
                            citron_can_blit ? "B-blit" : "C-staging", scaled_width,
                            scaled_height, framebuffer.width, framebuffer.height);
            }
        }
        const VkImage citron_src = texture_info->image;
        const VkImage citron_dst = *raw_images[image_index];
        const VkBuffer citron_staging = *buffer;
        const u32 citron_sw = scaled_width;
        const u32 citron_sh = scaled_height;
        const u32 citron_dw = framebuffer.width;
        const u32 citron_dh = framebuffer.height;
        scheduler.Record([citron_src, citron_dst, citron_staging, citron_sw, citron_sh,
                          citron_dw, citron_dh, citron_can_blit](vk::CommandBuffer cmdbuf) {
            const VkImageSubresourceRange citron_range{
                .aspectMask = VK_IMAGE_ASPECT_COLOR_BIT,
                .baseMipLevel = 0,
                .levelCount = 1,
                .baseArrayLayer = 0,
                .layerCount = 1,
            };
            const VkImageMemoryBarrier citron_src_barrier{
                .sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,
                .pNext = nullptr,
                .srcAccessMask = VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT,
                .dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT,
                .oldLayout = VK_IMAGE_LAYOUT_GENERAL,
                .newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
                .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
                .image = citron_src,
                .subresourceRange = citron_range,
            };
            VkImageMemoryBarrier citron_dst_barrier = citron_src_barrier;
            citron_dst_barrier.srcAccessMask = 0;
            citron_dst_barrier.dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
            citron_dst_barrier.oldLayout = VK_IMAGE_LAYOUT_UNDEFINED;
            citron_dst_barrier.newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
            citron_dst_barrier.image = citron_dst;
            cmdbuf.PipelineBarrier(VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,
                                   VK_PIPELINE_STAGE_TRANSFER_BIT, 0, citron_src_barrier);
            cmdbuf.PipelineBarrier(VK_PIPELINE_STAGE_ALL_COMMANDS_BIT,
                                   VK_PIPELINE_STAGE_TRANSFER_BIT, 0, citron_dst_barrier);
            if (citron_can_blit) {
                const VkImageBlit citron_blit{
                    .srcSubresource = {.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT,
                                       .mipLevel = 0,
                                       .baseArrayLayer = 0,
                                       .layerCount = 1},
                    .srcOffsets = {{0, 0, 0},
                                   {static_cast<s32>(citron_sw), static_cast<s32>(citron_sh), 1}},
                    .dstSubresource = {.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT,
                                       .mipLevel = 0,
                                       .baseArrayLayer = 0,
                                       .layerCount = 1},
                    .dstOffsets = {{0, 0, 0},
                                   {static_cast<s32>(citron_dw), static_cast<s32>(citron_dh), 1}},
                };
                cmdbuf.BlitImage(citron_src, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, citron_dst,
                                 VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
                                 std::array{citron_blit}, VK_FILTER_LINEAR);
            } else {
                const VkBufferImageCopy citron_to_buf{
                    .bufferOffset = 0,
                    .bufferRowLength = 0,
                    .bufferImageHeight = 0,
                    .imageSubresource = {.aspectMask = VK_IMAGE_ASPECT_COLOR_BIT,
                                         .mipLevel = 0,
                                         .baseArrayLayer = 0,
                                         .layerCount = 1},
                    .imageOffset = {.x = 0, .y = 0, .z = 0},
                    .imageExtent = {.width = citron_dw, .height = citron_dh, .depth = 1},
                };
                cmdbuf.CopyImageToBuffer(citron_src, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL,
                                         citron_staging, citron_to_buf);
                const VkMemoryBarrier citron_mem{
                    .sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
                    .pNext = nullptr,
                    .srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT,
                    .dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT,
                };
                cmdbuf.PipelineBarrier(VK_PIPELINE_STAGE_TRANSFER_BIT,
                                       VK_PIPELINE_STAGE_TRANSFER_BIT, 0, citron_mem);
                cmdbuf.CopyBufferToImage(citron_staging, citron_dst,
                                         VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL, citron_to_buf);
            }
            VkImageMemoryBarrier citron_src_back = citron_src_barrier;
            citron_src_back.srcAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
            citron_src_back.dstAccessMask =
                VK_ACCESS_SHADER_READ_BIT | VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT;
            citron_src_back.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
            citron_src_back.newLayout = VK_IMAGE_LAYOUT_GENERAL;
            VkImageMemoryBarrier citron_dst_back = citron_dst_barrier;
            citron_dst_back.srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT;
            citron_dst_back.dstAccessMask = VK_ACCESS_SHADER_READ_BIT;
            citron_dst_back.oldLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL;
            citron_dst_back.newLayout = VK_IMAGE_LAYOUT_GENERAL;
            cmdbuf.PipelineBarrier(VK_PIPELINE_STAGE_TRANSFER_BIT,
                                   VK_PIPELINE_STAGE_ALL_COMMANDS_BIT, 0, citron_src_back);
            cmdbuf.PipelineBarrier(VK_PIPELINE_STAGE_TRANSFER_BIT,
                                   VK_PIPELINE_STAGE_FRAGMENT_SHADER_BIT |
                                       VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,
                                   0, citron_dst_back);
        });
    }

    VkImage source_image =
        (texture_info && !citron_smash_copy) ? texture_info->image : *raw_images[image_index];
    VkImageView source_image_view = (texture_info && !citron_smash_copy)
                                        ? texture_info->image_view
                                        : *raw_image_views[image_index];
""")
patch(PRESENT_LAYER_CPP, '#include <variant>\n', '#include <array>\n#include <atomic>\n#include <variant>\n')

# --- v2.1: boot nao espera todos os shaders do disco ----------------------
# v2.0 device test (VSPhone, Smash): FPS 0, "criando shaders" 63s+,
# pipelines=305, frames=0. LoadDiskResources enfileira todos os pipelines
# salvos em 2 workers Background/Low e WaitForRequests bloqueia o boot
# ate o ultimo; async estava forcado off, entao nem o primeiro frame sai.
# O present B+C da v2.0 nem foi exercitado. v2.1:
#  - espera no maximo 8s pelos pipelines do disco; o resto continua nos
#    workers em segundo plano (estado em shared_ptr, callback copiado e
#    desligado apos o retorno para nao chamar UI morta);
#  - async shaders forcado ON (acima): draw sem pipeline pronto pula um
#    frame em vez de travar;
#  - workers em prioridade normal (Default), teto de 2 no Mali mantido;
#  - cache de pipelines do driver Vulkan forcado ON no ponto de uso;
#  - cache_mutex protege graphics/compute_cache: workers do disco inserem
#    enquanto o runtime consulta/cria (iterador nunca atravessa unlock);
#  - flush do cache do driver nao serializa com load do disco em voo;
#    destrutor e um novo LoadDiskResources esperam os workers antes.
VK_PIPELINE_CACHE_H = "src/video_core/renderer_vulkan/vk_pipeline_cache.h"
patch(VK_PIPELINE_CACHE_H, "#include <memory>\n",
      "#include <memory>\n#include <mutex>\n")
patch(VK_PIPELINE_CACHE_H,
      """    ::Common::unordered_map<ComputePipelineCacheKey, std::unique_ptr<ComputePipeline>> compute_cache;
    ::Common::unordered_map<GraphicsPipelineCacheKey, std::unique_ptr<GraphicsPipeline>> graphics_cache;
""",
      """    // Citron Reborn v2.1: disk-load workers insert into these caches
    // while the runtime thread looks up/creates pipelines (boot no
    // longer waits for every disk pipeline). Declared before the caches
    // so it outlives them; workers are destroyed before both.
    std::mutex cache_mutex;
    std::atomic_bool disk_load_in_flight{};
    ::Common::unordered_map<ComputePipelineCacheKey, std::unique_ptr<ComputePipeline>> compute_cache;
    ::Common::unordered_map<GraphicsPipelineCacheKey, std::unique_ptr<GraphicsPipeline>> graphics_cache;
""")
patch(VK_PIPELINE_CACHE, "#include <chrono>\n",
      "#include <chrono>\n#include <condition_variable>\n")
patch(VK_PIPELINE_CACHE,
      "      use_vulkan_pipeline_cache{Settings::values.use_vulkan_driver_pipeline_cache.GetValue()},\n",
      "      // Citron Reborn v2.1: driver pipeline cache forced on.\n"
      "      use_vulkan_pipeline_cache{true},\n")
patch(VK_PIPELINE_CACHE,
      """      workers(device.HasBrokenParallelShaderCompiling() ? 2ULL : GetTotalPipelineWorkers(),
              "VkPipelineBuilder", {}, Common::ThreadPlacement::Background),
""",
      """      workers(device.HasBrokenParallelShaderCompiling() ? 2ULL : GetTotalPipelineWorkers(),
              "VkPipelineBuilder", {}, Common::ThreadPlacement::Default),
""")
patch(VK_PIPELINE_CACHE,
      """PipelineCache::~PipelineCache() {
    if (use_vulkan_pipeline_cache && !vulkan_pipeline_cache_filename.empty()) {
""",
      """PipelineCache::~PipelineCache() {
    // Citron Reborn v2.1: background disk pipelines capture `this`; wait
    // for them (and queued serialization) before serializing/destroying.
    workers.WaitForRequests();
    serialization_thread.WaitForRequests();
    if (use_vulkan_pipeline_cache && !vulkan_pipeline_cache_filename.empty()) {
""")
patch(VK_PIPELINE_CACHE,
      """    const auto [pair, is_new]{compute_cache.try_emplace(key)};
    auto& pipeline{pair->second};
    if (is_new) {
        pipeline = CreateComputePipeline(key, shader);
    }
    // Deliberately never skipped while still compiling, unlike graphics (BuiltPipeline()): a
    // skipped draw only drops an object for a frame, but a skipped dispatch leaves its output
    // buffer stale or uninitialized for every later draw/dispatch that reads it (culling, indirect
    // args, particles, lighting) - and a one-shot dispatch would never run at all.
    return pipeline.get();
""",
      """    // Citron Reborn v2.1: cache_mutex vs background disk-load inserts.
    // The iterator never crosses the unlock (rehash would invalidate it);
    // creation itself runs unlocked so disk inserts are not stalled.
    bool is_new = false;
    ComputePipeline* existing = nullptr;
    {
        std::scoped_lock lock{cache_mutex};
        const auto [pair, inserted]{compute_cache.try_emplace(key)};
        is_new = inserted;
        existing = pair->second.get();
    }
    if (!is_new) {
        return existing;
    }
    auto created = CreateComputePipeline(key, shader);
    std::scoped_lock lock{cache_mutex};
    const auto it = compute_cache.find(key);
    if (it == compute_cache.end()) {
        return nullptr;
    }
    if (!it->second) {
        it->second = std::move(created);
    }
    // Deliberately never skipped while still compiling, unlike graphics:
    // a skipped dispatch leaves its output buffer stale for later draws.
    return it->second.get();
""")
patch(VK_PIPELINE_CACHE,
      """GraphicsPipeline* PipelineCache::CurrentGraphicsPipelineSlowPath() {
    const auto [pair, is_new]{graphics_cache.try_emplace(graphics_key)};
    auto& pipeline{pair->second};
    if (is_new) {
        pipeline = CreateGraphicsPipeline();
    }
    if (!pipeline) {
        return nullptr;
    }
""",
      """GraphicsPipeline* PipelineCache::CurrentGraphicsPipelineSlowPath() {
    // Citron Reborn v2.1: same cache_mutex discipline as compute above.
    bool is_new = false;
    GraphicsPipeline* pipeline = nullptr;
    {
        std::scoped_lock lock{cache_mutex};
        const auto [pair, inserted]{graphics_cache.try_emplace(graphics_key)};
        is_new = inserted;
        pipeline = pair->second.get();
    }
    if (is_new) {
        auto created = CreateGraphicsPipeline();
        std::scoped_lock lock{cache_mutex};
        const auto it = graphics_cache.find(graphics_key);
        if (it == graphics_cache.end()) {
            return nullptr;
        }
        if (!it->second) {
            it->second = std::move(created);
        }
        pipeline = it->second.get();
    }
    if (!pipeline) {
        return nullptr;
    }
""")
patch(VK_PIPELINE_CACHE,
      """    if (current_pipeline) {
        current_pipeline->AddTransition(pipeline.get());
    }
    current_pipeline = pipeline.get();
""",
      """    if (current_pipeline) {
        current_pipeline->AddTransition(pipeline);
    }
    current_pipeline = pipeline;
""")
# LoadDiskResources: shared state + copied callback + bounded wait.
patch(VK_PIPELINE_CACHE,
      """    // Citron Reborn v0.6: name this stage for the watchdog.
    Citron::Diag::Begin("pipeline-cache-load-disk");
""",
      """    // Citron Reborn v0.6: name this stage for the watchdog.
    Citron::Diag::Begin("pipeline-cache-load-disk");
    // Citron Reborn v2.1: a previous title may still be compiling disk
    // pipelines in the background; finish it before reusing the caches
    // and the driver pipeline cache for a new title.
    if (disk_load_in_flight.load(std::memory_order_acquire)) {
        LOG_WARNING(Render_Vulkan,
                    "Citron v2.1 waiting previous disk pipelines before new load");
        workers.WaitForRequests();
        disk_load_in_flight.store(false, std::memory_order_release);
    }
""")
patch(VK_PIPELINE_CACHE,
      """    struct {
        std::mutex mutex;
        size_t total{};
        size_t built{};
        bool has_loaded{};
        std::unique_ptr<PipelineStatistics> statistics;
    } state;
""",
      """    // Citron Reborn v2.1: shared so background workers outlive the
    // bounded boot wait below; callback copied for the same reason.
    struct CitronDiskLoadState {
        std::mutex mutex;
        std::condition_variable done_cv;
        size_t total{};
        size_t built{};
        bool has_loaded{};
        bool report_progress{true};
        bool timed_out{};
        std::unique_ptr<PipelineStatistics> statistics;
    };
    auto state = std::make_shared<CitronDiskLoadState>();
    const auto callback_copy = callback;
""")
patch(VK_PIPELINE_CACHE,
      "        state.statistics = std::make_unique<PipelineStatistics>(device);\n",
      "        state->statistics = std::make_unique<PipelineStatistics>(device);\n")
patch(VK_PIPELINE_CACHE,
      """        workers.QueueWork([this, key, env_ = std::move(env), &state, &callback]() mutable {
            ShaderPools pools;
            auto pipeline{CreateComputePipeline(pools, key, env_, state.statistics.get(), false)};
            std::scoped_lock lock{state.mutex};
            if (pipeline) {
                compute_cache.emplace(key, std::move(pipeline));
            }
            ++state.built;
            if (state.has_loaded) {
                callback(VideoCore::LoadCallbackStage::Build, state.built, state.total);
            }
        });
        ++state.total;
""",
      """        workers.QueueWork([this, key, env_ = std::move(env), state, callback_copy]() mutable {
            ShaderPools pools;
            auto pipeline{CreateComputePipeline(pools, key, env_, state->statistics.get(), false)};
            if (pipeline) {
                std::scoped_lock cache_lock{cache_mutex};
                compute_cache.emplace(key, std::move(pipeline));
            }
            bool citron_last = false;
            bool citron_report_stats = false;
            size_t citron_built = 0;
            size_t citron_total = 0;
            {
                std::scoped_lock lock{state->mutex};
                ++state->built;
                citron_built = state->built;
                citron_total = state->total;
                citron_last = state->has_loaded && state->built >= state->total;
                citron_report_stats = citron_last && state->timed_out;
                if (state->has_loaded && state->report_progress) {
                    callback_copy(VideoCore::LoadCallbackStage::Build, state->built,
                                  state->total);
                }
            }
            state->done_cv.notify_all();
            if (citron_last) {
                disk_load_in_flight.store(false, std::memory_order_release);
                LOG_WARNING(Render_Vulkan, "Citron v2.1 disk pipelines done built={} total={}",
                            citron_built, citron_total);
            }
            if (citron_report_stats && state->statistics) {
                state->statistics->Report();
            }
        });
        ++state->total;
""")
patch(VK_PIPELINE_CACHE,
      """        workers.QueueWork([this, key, envs_ = std::move(envs), &state, &callback]() mutable {
            ShaderPools pools;
            boost::container::static_vector<Shader::Environment*, 5> env_ptrs;
            for (auto& env : envs_) {
                env_ptrs.push_back(&env);
            }
            auto pipeline{CreateGraphicsPipeline(pools, key, MakeSpan(env_ptrs),
                                                 state.statistics.get(), false)};

            std::scoped_lock lock{state.mutex};
            if (pipeline) {
                graphics_cache.emplace(key, std::move(pipeline));
            }
            ++state.built;
            if (state.has_loaded) {
                callback(VideoCore::LoadCallbackStage::Build, state.built, state.total);
            }
        });
        ++state.total;
""",
      """        workers.QueueWork([this, key, envs_ = std::move(envs), state, callback_copy]() mutable {
            ShaderPools pools;
            boost::container::static_vector<Shader::Environment*, 5> env_ptrs;
            for (auto& env : envs_) {
                env_ptrs.push_back(&env);
            }
            auto pipeline{CreateGraphicsPipeline(pools, key, MakeSpan(env_ptrs),
                                                 state->statistics.get(), false)};
            if (pipeline) {
                std::scoped_lock cache_lock{cache_mutex};
                graphics_cache.emplace(key, std::move(pipeline));
            }
            bool citron_last = false;
            bool citron_report_stats = false;
            size_t citron_built = 0;
            size_t citron_total = 0;
            {
                std::scoped_lock lock{state->mutex};
                ++state->built;
                citron_built = state->built;
                citron_total = state->total;
                citron_last = state->has_loaded && state->built >= state->total;
                citron_report_stats = citron_last && state->timed_out;
                if (state->has_loaded && state->report_progress) {
                    callback_copy(VideoCore::LoadCallbackStage::Build, state->built,
                                  state->total);
                }
            }
            state->done_cv.notify_all();
            if (citron_last) {
                disk_load_in_flight.store(false, std::memory_order_release);
                LOG_WARNING(Render_Vulkan, "Citron v2.1 disk pipelines done built={} total={}",
                            citron_built, citron_total);
            }
            if (citron_report_stats && state->statistics) {
                state->statistics->Report();
            }
        });
        ++state->total;
""")
patch(VK_PIPELINE_CACHE,
      """    VideoCommon::LoadPipelines(stop_loading, pipeline_cache_filename, CACHE_VERSION, load_compute,
                               load_graphics);
""",
      """    disk_load_in_flight.store(true, std::memory_order_release);
    VideoCommon::LoadPipelines(stop_loading, pipeline_cache_filename, CACHE_VERSION, load_compute,
                               load_graphics);
""")
patch(VK_PIPELINE_CACHE,
      """    LOG_INFO(Render_Vulkan, "Total Pipeline Count: {}", state.total);

    std::unique_lock lock{state.mutex};
    callback(VideoCore::LoadCallbackStage::Build, 0, state.total);
    state.has_loaded = true;
    lock.unlock();

    workers.WaitForRequests(stop_loading);
""",
      """    LOG_INFO(Render_Vulkan, "Total Pipeline Count: {}", state->total);

    {
        std::scoped_lock lock{state->mutex};
        callback(VideoCore::LoadCallbackStage::Build, 0, state->total);
        state->has_loaded = true;
    }

    // Citron Reborn v2.1: bounded boot wait. After 8s the game starts
    // (async shaders skip unbuilt draws) and the remaining disk
    // pipelines keep compiling on the workers. report_progress is
    // cleared under the same mutex workers hold while calling the
    // callback, so no callback fires after this function returns.
    bool citron_completed = false;
    size_t citron_built = 0;
    {
        std::unique_lock lock{state->mutex};
        citron_completed = state->done_cv.wait_for(lock, std::chrono::seconds{8}, [&] {
            return state->built >= state->total || stop_loading.stop_requested();
        });
        citron_built = state->built;
        if (!citron_completed) {
            state->report_progress = false;
            state->timed_out = true;
        }
    }
    if (!citron_completed) {
        disk_load_in_flight.store(true, std::memory_order_release);
        LOG_WARNING(Render_Vulkan,
                    "Citron v2.1 disk pipelines continue in background built={} total={} "
                    "async=on workers=2",
                    citron_built, state->total);
        Citron::Diag::End("pipeline-cache-load-disk");
        return;
    }
    disk_load_in_flight.store(false, std::memory_order_release);
    workers.WaitForRequests(stop_loading);
""")
patch(VK_PIPELINE_CACHE,
      """    if (state.statistics) {
        state.statistics->Report();
    }
""",
      """    if (state->statistics) {
        state->statistics->Report();
    }
""")
patch(VK_PIPELINE_CACHE,
      """void PipelineCache::QueueVulkanPipelineCacheFlush() {
    if (!use_vulkan_pipeline_cache || vulkan_pipeline_cache_filename.empty()) {
""",
      """void PipelineCache::QueueVulkanPipelineCacheFlush() {
    // Citron Reborn v2.1: never serialize the driver cache while
    // background disk pipelines are still being created with it.
    if (disk_load_in_flight.load(std::memory_order_acquire)) {
        return;
    }
    if (!use_vulkan_pipeline_cache || vulkan_pipeline_cache_filename.empty()) {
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
