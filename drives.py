"""Lists the drives that can be formatted (Linux: lsblk, Windows: PowerShell Get-Disk).

The disk your system runs from is always marked protected and can never be formatted.
"""
import json
import os
import subprocess
import sys

IS_WINDOWS = sys.platform.startswith("win")
SYSTEM_MOUNTS = {"/", "/boot", "/boot/efi", "/efi", "/home", "/usr", "/var", "/opt", "/srv", "[SWAP]"}


class Drive:
    def __init__(self, id, name, size, bus="", removable=False, system=False, volumes=None, sector_size=512):
        self.id = id                    # Linux: /dev/sdb   Windows: disk number (str)
        self.name = name or "Unknown drive"
        self.size = int(size or 0)
        self.bus = bus
        self.removable = removable
        self.system = system
        self.volumes = volumes or []    # list of (mount/letter, label, fstype)
        self.sector_size = sector_size

    @property
    def title(self):
        where = (self.letters or f"Disk {self.id}") if IS_WINDOWS else os.path.basename(self.id)
        return f"{where}  —  {self.name}  ({human_size(self.size)})"

    @property
    def letters(self):
        return " ".join(v[0] for v in self.volumes if v[0])

    def key(self):
        return (self.id, self.size)


def human_size(n):
    n = float(n)
    for unit in ("bytes", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.0f} {unit}" if unit == "bytes" else f"{n:.1f} {unit}".replace(".0 ", " ")
        n /= 1000.0


def list_drives(show_all=False):
    drives = _list_windows() if IS_WINDOWS else _list_linux()
    if not show_all:
        drives = [d for d in drives if d.removable and not d.system]
    return drives


# ------------------------------------------------------------------ Linux
def _bool(v):
    return v in (True, 1, "1", "true", "True")


def _walk(node):
    yield node
    for c in node.get("children") or []:
        yield from _walk(c)


def _mounts(node):
    out = []
    if node.get("mountpoints") is not None:
        out = [m for m in node["mountpoints"] if m]
    elif node.get("mountpoint"):
        out = [node["mountpoint"]]
    return out


def parse_lsblk(text):
    data = json.loads(text)
    drives = []
    for dev in data.get("blockdevices", []):
        if dev.get("type") != "disk":
            continue
        name = (dev.get("name") or "")
        if name.startswith(("zram", "loop", "ram", "sr")):
            continue
        size = int(dev.get("size") or 0)
        if size <= 0:
            continue
        path = dev.get("path") or "/dev/" + name
        tran = (dev.get("tran") or "").lower()
        removable = _bool(dev.get("rm")) or _bool(dev.get("hotplug")) or tran in ("usb", "mmc") \
            or name.startswith("mmcblk")
        system = False
        volumes = []
        for n in _walk(dev):
            ms = _mounts(n)
            if any(m in SYSTEM_MOUNTS for m in ms):
                system = True
            if n is not dev or not dev.get("children"):
                if n.get("type") in ("part", "disk", "crypt", "lvm") and (ms or n.get("fstype")):
                    volumes.append((ms[0] if ms else "", n.get("label") or "", n.get("fstype") or ""))
        model = " ".join(x for x in ((dev.get("vendor") or "").strip(), (dev.get("model") or "").strip()) if x)
        drives.append(Drive(path, model, size, tran.upper(), removable, system, volumes,
                            int(dev.get("log-sec") or 512)))
    return drives


def _list_linux():
    cols = "NAME,PATH,SIZE,TYPE,RM,HOTPLUG,TRAN,MODEL,VENDOR,LABEL,FSTYPE,LOG-SEC"
    for mcol in ("MOUNTPOINTS", "MOUNTPOINT"):          # MOUNTPOINTS needs util-linux 2.37+
        try:
            r = subprocess.run(["lsblk", "-J", "-b", "-o", f"{cols},{mcol}"], capture_output=True, text=True,
                               timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            return []
        if r.returncode == 0:
            return parse_lsblk(r.stdout)
    return []


# ------------------------------------------------------------------ Windows
PS_LIST = r"""
$ErrorActionPreference = 'SilentlyContinue'
$out = @(Get-Disk | ForEach-Object {
  $d = $_
  $vols = @(Get-Partition -DiskNumber $d.Number | ForEach-Object {
     $v = $_ | Get-Volume
     [pscustomobject]@{ Letter = $(if ($_.DriveLetter) { "$($_.DriveLetter):" } else { "" });
                        Label = "$($v.FileSystemLabel)"; FS = "$($v.FileSystem)" } })
  [pscustomobject]@{ Number = $d.Number; Name = "$($d.FriendlyName)"; Size = [int64]$d.Size;
     Bus = "$($d.BusType)"; System = [bool]($d.IsSystem -or $d.IsBoot);
     Sector = [int]$d.LogicalSectorSize; Volumes = $vols }
})
ConvertTo-Json -InputObject $out -Depth 4 -Compress
"""


def powershell(script, timeout=120):
    """Run a PowerShell script hidden; returns CompletedProcess."""
    flags = 0x08000000 if IS_WINDOWS else 0                        # CREATE_NO_WINDOW
    return subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                           "-Command", script], capture_output=True, text=True, timeout=timeout,
                          creationflags=flags)


def parse_windows(text):
    data = json.loads(text or "[]")
    if isinstance(data, dict):
        data = [data]
    drives = []
    for d in data:
        vols = d.get("Volumes") or []
        if isinstance(vols, dict):
            vols = [vols]
        volumes = [(v.get("Letter") or "", v.get("Label") or "", v.get("FS") or "") for v in vols]
        bus = d.get("Bus") or ""
        drives.append(Drive(str(d.get("Number")), d.get("Name"), d.get("Size"), bus,
                            bus.upper() in ("USB", "SD", "MMC", "1394"), bool(d.get("System")), volumes,
                            int(d.get("Sector") or 512)))
    return drives


def _list_windows():
    try:
        r = powershell(PS_LIST, timeout=60)
    except (OSError, subprocess.TimeoutExpired):
        return []
    try:
        return parse_windows(r.stdout.strip())
    except ValueError:
        return []
