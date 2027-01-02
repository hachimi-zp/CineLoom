"""Per-export resource budgets. Never change the Flask process or a user's browser."""
from __future__ import annotations

import asyncio
from contextvars import ContextVar
import logging
import os
import subprocess

import psutil

MODES = ("balanced", "fast", "background")
# Each worker inherits its export context, including concurrent web jobs.
active_job = ContextVar("render_job", default=None)


def gpu_pressure():
    """Peak combined usage of any 3D engine. Missing counters are not a zero reading."""
    if os.name != "nt":
        return None
    query = (
        "$ErrorActionPreference='Stop'; "
        "$rows=Get-CimInstance Win32_PerfFormattedData_GPUPerformanceCounters_GPUEngine "
        "| Where-Object {$_.Name -like '*engtype_3D'}; "
        "$rows | Group-Object {$_.Name -replace '^pid_[0-9]+_', ''} | "
        "ForEach-Object {($_.Group | Measure-Object UtilizationPercentage -Sum).Sum} | "
        "Measure-Object -Maximum | Select-Object -ExpandProperty Maximum"
    )
    try:
        out = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", query],
                             capture_output=True, timeout=2.5, check=True,
                             creationflags=subprocess.CREATE_NO_WINDOW)
        return min(100, max(0, int(out.stdout)))
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def worker_budget(mode, requested, resolved, stats):
    if mode not in MODES:
        raise ValueError("未知渲染模式")
    if mode == "background":
        return 1
    if requested and requested > 0:
        return resolved
    if mode == "balanced":
        resolved = min(2, resolved)
    if resolved > 1:
        load = gpu_pressure()
        stats["gpu_3d_load_pct"] = load
        if load is not None and load >= 80:
            return 1
    return resolved


def lower_priority(proc):
    """Restrict only this spawned worker. Its descendants inherit the CPU mask."""
    try:
        child = psutil.Process(proc.pid)
        if hasattr(child, "cpu_affinity"):
            allowed = sorted(child.cpu_affinity())
            limit = max(1, (os.cpu_count() or 1)//4)
            child.cpu_affinity(allowed[-limit:])
        if os.name == "nt":
            child.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if "ffmpeg" in child.name().lower()
                       else psutil.IDLE_PRIORITY_CLASS)
        else:
            child.nice(15)
    except (psutil.Error, OSError, ValueError, NotImplementedError) as exc:
        logging.warning("Cannot lower worker priority: %s", exc)


def lower_browser_children(browser):
    """Chromium can independently promote its renderers after launch."""
    try:
        root = psutil.Process(browser.pid)
        for child in root.children(recursive=True):
            try:
                if child.name() == root.name():
                    lower_priority(child)
            except psutil.Error:
                continue
    except psutil.Error as exc:
        logging.debug("Browser process tree unavailable: %s", exc)


def background():
    job = active_job.get()
    return job is not None and job["mode"] == "background"


async def record_adapter(session, port, worker_id, requested):
    """Read the actual Chromium GPU process status, not just the command-line flags."""
    job = active_job.get()
    if job is None:
        return
    details = {"requested": bool(requested), "canvas": "unknown", "adapter": "unknown"}
    try:
        async def query():
            async with session.get(f"http://127.0.0.1:{port}/json/version") as response:
                url = (await response.json())["webSocketDebuggerUrl"]
            async with session.ws_connect(url) as ws:
                await ws.send_json({"id": 1, "method": "SystemInfo.getInfo"})
                return (await ws.receive_json())["result"]["gpu"]

        gpu = await asyncio.wait_for(query(), timeout=3)
        details["adapter"] = gpu.get("auxAttributes", {}).get("glRenderer") or "unknown"
        details["canvas"] = gpu.get("featureStatus", {}).get("2d_canvas", "unknown")
    except Exception as exc:
        logging.debug("CDP device diagnostics unavailable: %s", exc)
    job.setdefault("browsers", {})[str(worker_id)] = details
