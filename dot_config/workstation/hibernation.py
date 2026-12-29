"""Read the Ubuntu swap-file resume state without blocking the menu on D-Bus."""

import os
import re
import time
from pathlib import Path


def _read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def changed_since_boot(path):
    try:
        boot_time = time.time() - time.clock_gettime(time.CLOCK_BOOTTIME)
        return Path(path).stat().st_mtime > boot_time
    except OSError:
        return False


def state():
    if "disk" not in _read("/sys/power/state").split():
        return "unsupported"
    if not any(line.split()[:1] == ["/swap.img"] for line in _read("/proc/swaps").splitlines()):
        return "inactive"
    try:
        device = Path("/swap.img").stat().st_dev
    except OSError:
        return "inactive"
    target = f"{os.major(device)}:{os.minor(device)}"
    grub = _read("/etc/default/grub")
    match = re.search(r'^GRUB_CMDLINE_LINUX_DEFAULT="([^"]*)"', grub, re.M)
    saved = match.group(1).split() if match else []
    resume = next((arg for arg in saved if arg.startswith("resume=UUID=")), "")
    offset = next((arg.split("=", 1)[1] for arg in saved if arg.startswith("resume_offset=")), "")
    boot = _read("/proc/cmdline").split()
    if not resume and not offset:
        return "setup" if not any(arg.startswith("resume=") for arg in boot) else "check"
    if not resume or not offset.isdecimal() or int(offset) == 0:
        return "check"
    if "RESUME=" + resume.split("=", 1)[1] not in _read(
        "/etc/initramfs-tools/conf.d/resume"
    ).splitlines():
        return "check"
    if resume not in boot or f"resume_offset={offset}" not in boot:
        # A reboot only helps if the boot configuration changed since startup.
        return "restart" if changed_since_boot("/etc/default/grub") else "check"
    if (_read("/sys/power/resume") != target
            or _read("/sys/power/resume_offset") != offset or "noresume" in boot):
        # A repaired initramfs can be newer than the kernel even when the
        # kernel's command-line options already match the saved configuration.
        image = f"/boot/initrd.img-{os.uname().release}"
        if "noresume" not in boot and changed_since_boot(image):
            return "restart"
        return "check"
    return "ready"


def menu_hint():
    return {
        "ready": "",
        "restart": "Restart required",
        "setup": "Set up…",
        "inactive": "Swap inactive",
        "unsupported": "Unavailable",
        "check": "Check resume settings",
    }[state()]


if __name__ == "__main__":
    print(state())
