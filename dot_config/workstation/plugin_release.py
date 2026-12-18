"""Install verified release binaries without invoking a compiler."""

import hashlib
import json
import os
import platform
import re
import shutil
import subprocess as sp
import tarfile
import tempfile
from pathlib import Path


def curl(url, path=None, head=False):
    args = [
        "curl",
        "--fail",
        "--location",
        "--silent",
        "--show-error",
        "--proto",
        "=https",
        "--proto-redir",
        "=https",
        "--connect-timeout",
        "10",
        "--max-time",
        "180",
        "--retry",
        "1",
    ]
    if head:
        args += ["--head", "--output", "/dev/null", "--write-out", "%{url_effective}"]
    else:
        args += ["--max-filesize", "268435456", "--output", str(path)]
    result = sp.run(args + [url], check=False, capture_output=True, text=True)
    if result.returncode:
        raise ValueError("Release download failed: " + result.stderr.strip()[-250:])
    return result.stdout.strip()


def install(entry, force=False):
    release = entry["release"]
    repo = release["repository"].rstrip("/").removesuffix(".git")
    if not re.fullmatch("https://github.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid release repository")
    arch = {"x86_64": "x86_64", "aarch64": "aarch64", "arm64": "aarch64"}.get(
        platform.machine()
    )
    if not arch or platform.system() != "Linux":
        raise ValueError(
            "No release binary for this platform. Use the explicit build command if supported."
        )
    asset = release["asset"].replace("{arch}", arch)
    if not re.fullmatch("[A-Za-z0-9_.-]+", asset):
        raise ValueError("Invalid release asset name")
    names = release["binaries"]
    if not names or not all(re.fullmatch("[A-Za-z0-9_-]+", name) for name in names):
        raise ValueError("Invalid binary names")
    output = Path(entry["path"]) / "runtime"
    bins = output / "bin"
    metadata = output / "release.json"
    if not force and all((bins / name).is_file() for name in names):
        return
    latest = curl(repo + "/releases/latest", head=True)
    if not latest.startswith(repo + "/releases/tag/"):
        raise ValueError("Could not resolve published release")
    tag = latest.rsplit("/", 1)[-1]
    if not re.fullmatch("[A-Za-z0-9_.-]+", tag):
        raise ValueError("Invalid release tag")
    if (
        metadata.exists()
        and json.loads(metadata.read_text()).get("tag") == tag
        and all((bins / name).is_file() for name in names)
    ):
        return
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output, prefix="release-") as folder:
        work = Path(folder)
        archive = work / asset
        checksum = work / "checksum"
        base = repo + "/releases/download/" + tag + "/"
        print("Downloading " + entry["name"] + " " + tag + " (prebuilt)", flush=True)
        curl(base + asset, archive)
        curl(base + asset + ".sha256", checksum)
        expected = checksum.read_text().split()[0].lower()
        if (
            not re.fullmatch("[a-f0-9]{64}", expected)
            or hashlib.sha256(archive.read_bytes()).hexdigest() != expected
        ):
            raise ValueError("Release checksum verification failed")
        with tarfile.open(archive, "r:gz") as tar:
            for name in names:
                matches = [
                    item
                    for item in tar.getmembers()
                    if item.isfile() and item.name in (name, "./" + name)
                ]
                if len(matches) != 1 or not 0 < matches[0].size < 268435456:
                    raise ValueError("Required binary is missing: " + name)
                with (
                    tar.extractfile(matches[0]) as source,
                    (work / name).open("wb") as dest,
                ):
                    shutil.copyfileobj(source, dest)
                if (work / name).read_bytes()[:4] != b"\x7fELF":
                    raise ValueError(
                        "Release does not contain a Linux executable: " + name
                    )
                (work / name).chmod(0o755)
        # All required programs must verify before replacing installed files.
        bins.mkdir(parents=True, exist_ok=True)
        for name in names:
            os.replace(work / name, bins / name)
        temp = work / "release.json"
        temp.write_text(json.dumps({"tag": tag, "sha256": expected}))
        os.replace(temp, metadata)
