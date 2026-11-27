"""Formats a whole drive as one FAT32 partition (MBR).

Linux:   one pkexec password prompt, then umount -> wipefs -> sfdisk -> mkfs.vfat -F 32.
Windows: PowerShell clears and partitions the disk. Drives up to 32 GB are formatted by Windows
         (Format-Volume); bigger ones by fat32.py, because Windows refuses FAT32 above 32 GB.
"""
import json
import os
import shutil
import subprocess
import sys
import time

from PySide6.QtCore import QThread, Signal

import fat32
from drives import IS_WINDOWS, powershell

WINDOWS_FAT32_LIMIT = 32 * 1024 ** 3


class FormatJob(QThread):
    progress = Signal(int, str)        # percent (-1 = busy, no percentage), text
    finished_ok = Signal(str)          # message
    failed = Signal(str)               # message

    def __init__(self, drive, label, cluster_bytes=0, check_bad_blocks=False, parent=None):
        super().__init__(parent)
        self.drive = drive
        self.label = fat32.clean_label(label)
        self.cluster = cluster_bytes
        self.check = check_bad_blocks

    def run(self):
        if self.drive.system:
            self.failed.emit("This is your system drive. It can't be formatted.")
            return
        try:
            msg = self._windows() if IS_WINDOWS else self._linux()
        except Exception as e:                                  # report anything, never crash the UI
            self.failed.emit(str(e) or e.__class__.__name__)
            return
        if msg is not None:
            self.finished_ok.emit(msg)

    # ------------------------------------------------------------------ Linux
    def _linux(self):
        cmd = ["/bin/bash", "-c", LINUX_SCRIPT, "fat32-format", self.drive.id, self.label,
               str(self.cluster), "1" if self.check else "0"]
        if os.geteuid() != 0:
            pkexec = shutil.which("pkexec")
            if not pkexec:
                raise RuntimeError("pkexec is missing. Install it with: sudo apt install pkexec")
            cmd = [pkexec] + cmd
            self.progress.emit(-1, "Waiting for your password...")
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
        error, part, other = None, None, []
        for line in proc.stdout:
            line = line.rstrip("\n")
            if line.startswith("@P "):
                pct, _, text = line[3:].partition(" ")
                self.progress.emit(int(pct), text)
            elif line.startswith("@I "):
                self.progress.emit(-1, line[3:])
            elif line.startswith("@E "):
                error = line[3:]
            elif line.startswith("@OK "):
                part = line[4:]
            elif line.strip():
                other.append(line)
        rc = proc.wait()
        if rc in (126, 127) and part is None and error is None:
            self.failed.emit("Canceled - the password prompt was closed." if rc == 126
                             else "Not authorized to format drives.")
            return None
        if error or rc != 0 or not part:
            raise RuntimeError(error or (other[-1] if other else f"Formatting failed (exit code {rc})."))
        # Mount it as the normal user so it shows up in Files right away (not required).
        if shutil.which("udisksctl"):
            subprocess.run(["udisksctl", "mount", "-b", part, "--no-user-interaction"],
                           capture_output=True, timeout=20)
        return f"{os.path.basename(self.drive.id)} is now FAT32" + (f" ({self.label})." if self.label else ".")

    # ------------------------------------------------------------------ Windows
    def _windows(self):
        n = int(self.drive.id)
        self.progress.emit(5, "Clearing the drive...")
        info = self._win_partition(n)
        part, size = int(info["Partition"]), int(info["Size"])
        sector = int(info.get("Sector") or self.drive.sector_size or 512)
        label_ps = self.label.replace("'", "''")

        if size <= WINDOWS_FAT32_LIMIT:
            self.progress.emit(-1, "Formatting (Windows)...")
            unit = f" -AllocationUnitSize {self.cluster}" if self.cluster else ""
            r = powershell(f"""$ErrorActionPreference='Stop'
Get-Partition -DiskNumber {n} -PartitionNumber {part} |
  Format-Volume -FileSystem FAT32 -NewFileSystemLabel '{label_ps}'{unit} -Force -Confirm:$false | Out-Null""",
                           timeout=3600)
            if r.returncode != 0:
                raise RuntimeError(_ps_error(r) or "Windows couldn't format the drive.")
        else:
            lay = fat32.plan(size, sector, self.cluster, int(info["Offset"]) // sector)
            path = info.get("Volume") or ""
            if path:
                path = "\\\\.\\" + path.rstrip("\\")[4:]        # \\?\Volume{..}\  ->  \\.\Volume{..}
            else:
                path = "\\\\.\\" + self._win_letter(n, part)
            dev = WinVolume(path)
            try:
                fat32.write_fat32(dev, lay, self.label,
                                  lambda p, t: self.progress.emit(10 + p * 85 // 100, t))
            finally:
                dev.close()
        self.progress.emit(97, "Assigning a drive letter...")
        letter = self._win_letter(n, part)
        self.progress.emit(100, "Done")
        return f"{letter} is now FAT32" + (f" ({self.label})." if self.label else ".")

    def _win_partition(self, n):
        r = powershell(PS_PARTITION.replace("{n}", str(n)), timeout=300)
        if r.returncode != 0 or not r.stdout.strip():
            # Some card readers and old sticks don't like the Storage cmdlets - fall back to diskpart.
            first_error = _ps_error(r)
            script = f"select disk {n}\nclean\ncreate partition primary id=0c\n"
            path = os.path.join(os.environ.get("TEMP", "."), "fat32_diskpart.txt")
            with open(path, "w") as f:
                f.write(script)
            d = subprocess.run(["diskpart", "/s", path], capture_output=True, text=True, timeout=300,
                               creationflags=0x08000000)
            os.remove(path)
            if d.returncode != 0:
                raise RuntimeError(first_error or d.stdout.strip().splitlines()[-1])
            time.sleep(2)
            r = powershell(PS_PARTITION_INFO.replace("{n}", str(n)), timeout=60)
            if r.returncode != 0 or not r.stdout.strip():
                raise RuntimeError(first_error or _ps_error(r) or "Couldn't create the partition.")
        return json.loads(r.stdout.strip())

    def _win_letter(self, n, part):
        r = powershell(f"""$ErrorActionPreference='Stop'
$p = Get-Partition -DiskNumber {n} -PartitionNumber {part}
if (-not $p.DriveLetter) {{ Add-PartitionAccessPath -DiskNumber {n} -PartitionNumber {part} -AssignDriveLetter }}
"$((Get-Partition -DiskNumber {n} -PartitionNumber {part}).DriveLetter):" """, timeout=60)
        letter = r.stdout.strip()
        return letter if len(letter) == 2 else f"Disk {n}"


def _ps_error(r):
    lines = [l.strip() for l in (r.stderr or "").splitlines() if l.strip()]
    for l in lines:                                    # first line of a PowerShell error is the message
        if not l.startswith(("At line", "+", "CategoryInfo", "FullyQualifiedErrorId")):
            return l
    return lines[0] if lines else ""


PS_PARTITION = r"""
$ErrorActionPreference = 'Stop'
$n = {n}
$d = Get-Disk -Number $n
if ($d.IsSystem -or $d.IsBoot) { throw 'This is the system disk.' }
if ($d.IsOffline) { Set-Disk -Number $n -IsOffline $false }
if ($d.IsReadOnly) { Set-Disk -Number $n -IsReadOnly $false }
if ($d.PartitionStyle -ne 'RAW') { Clear-Disk -Number $n -RemoveData -RemoveOEM -Confirm:$false }
Start-Sleep -Milliseconds 500
$d = Get-Disk -Number $n
if ($d.PartitionStyle -eq 'RAW') { Initialize-Disk -Number $n -PartitionStyle MBR }
$p = New-Partition -DiskNumber $n -UseMaximumSize -MbrType FAT32
$vol = @($p.AccessPaths | Where-Object { $_ -like '\\?\Volume*' }) | Select-Object -First 1
[pscustomobject]@{ Partition = $p.PartitionNumber; Offset = [int64]$p.Offset; Size = [int64]$p.Size;
                   Volume = "$vol"; Sector = [int]$d.LogicalSectorSize } | ConvertTo-Json -Compress
"""

PS_PARTITION_INFO = r"""
$ErrorActionPreference = 'Stop'
$d = Get-Disk -Number {n}
$p = Get-Partition -DiskNumber {n} | Sort-Object PartitionNumber | Select-Object -First 1
$vol = @($p.AccessPaths | Where-Object { $_ -like '\\?\Volume*' }) | Select-Object -First 1
[pscustomobject]@{ Partition = $p.PartitionNumber; Offset = [int64]$p.Offset; Size = [int64]$p.Size;
                   Volume = "$vol"; Sector = [int]$d.LogicalSectorSize } | ConvertTo-Json -Compress
"""


# ---------------------------------------------------------------------- Windows raw volume access
class WinVolume:
    """Opens a volume for raw writing: lock, dismount, allow writes to the whole partition."""
    GENERIC_RW = 0x80000000 | 0x40000000
    SHARE_RW = 0x1 | 0x2
    OPEN_EXISTING = 3
    FSCTL_LOCK_VOLUME = 0x00090018
    FSCTL_UNLOCK_VOLUME = 0x0009001C
    FSCTL_DISMOUNT_VOLUME = 0x00090020
    FSCTL_ALLOW_EXTENDED_DASD_IO = 0x00090083

    def __init__(self, path):
        import ctypes
        from ctypes import wintypes
        self.ct, self.wt = ctypes, wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.restype = wintypes.HANDLE
        k.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
                                  wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
        k.DeviceIoControl.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD,
                                      wintypes.LPVOID, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
                                      wintypes.LPVOID]
        k.SetFilePointerEx.argtypes = [wintypes.HANDLE, ctypes.c_longlong, ctypes.POINTER(ctypes.c_longlong),
                                       wintypes.DWORD]
        k.WriteFile.argtypes = [wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD,
                                ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID]
        k.FlushFileBuffers.argtypes = [wintypes.HANDLE]
        k.CloseHandle.argtypes = [wintypes.HANDLE]
        self.k = k
        self.h = k.CreateFileW(path, self.GENERIC_RW, self.SHARE_RW, None, self.OPEN_EXISTING, 0, None)
        if self.h in (None, wintypes.HANDLE(-1).value):
            raise OSError(f"Couldn't open {path} (error {ctypes.get_last_error()}).")
        for _ in range(20):
            if self._ioctl(self.FSCTL_LOCK_VOLUME):
                break
            time.sleep(0.5)
        else:
            self.close()
            raise OSError("The drive is in use. Close any windows or programs using it and try again.")
        self._ioctl(self.FSCTL_DISMOUNT_VOLUME)
        self._ioctl(self.FSCTL_ALLOW_EXTENDED_DASD_IO)

    def _ioctl(self, code):
        ret = self.wt.DWORD(0)
        return bool(self.k.DeviceIoControl(self.h, code, None, 0, None, 0, self.ct.byref(ret), None))

    def write(self, offset, data):
        if not self.k.SetFilePointerEx(self.h, offset, None, 0):
            raise OSError(f"Seek failed (error {self.ct.get_last_error()}).")
        done = self.wt.DWORD(0)
        if not self.k.WriteFile(self.h, data, len(data), self.ct.byref(done), None) or done.value != len(data):
            raise OSError(f"Write failed at {offset:,} (error {self.ct.get_last_error()}).")

    def flush(self):
        self.k.FlushFileBuffers(self.h)

    def close(self):
        if self.h:
            self._ioctl(self.FSCTL_UNLOCK_VOLUME)
            self.k.CloseHandle(self.h)
            self.h = None


def is_admin():
    if not IS_WINDOWS:
        return True
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin():
    """Start this program again with the UAC prompt. Returns True if it started."""
    import ctypes
    if getattr(sys, "frozen", False):
        exe, args = sys.executable, sys.argv[1:]
    else:
        exe = sys.executable.replace("python.exe", "pythonw.exe")
        if not os.path.exists(exe):
            exe = sys.executable
        args = [os.path.abspath(sys.argv[0])] + sys.argv[1:]
    params = subprocess.list2cmdline(args)
    return ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, os.getcwd(), 1) > 32


# ---------------------------------------------------------------------- Linux root script
LINUX_SCRIPT = r'''
set -u
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
DEV="$1"; LABEL="$2"; CLUSTER="$3"; CHECK="$4"
fail() { echo "@E $*"; exit 1; }

[ -b "$DEV" ] || fail "$DEV is not a drive."
[ "$(lsblk -dno TYPE "$DEV")" = "disk" ] || fail "$DEV is not a whole drive."
while read -r m; do
  case "$m" in
    /|/boot|/boot/efi|/efi|/home|/usr|/var|/opt|/srv|"[SWAP]") fail "$DEV holds your system ($m). It can't be formatted." ;;
  esac
done < <(lsblk -nro MOUNTPOINT "$DEV")

echo "@P 10 Unmounting the drive..."
for p in $(lsblk -nrpo NAME "$DEV" | tac); do
  if findmnt -rn -S "$p" >/dev/null 2>&1; then
    umount "$p" 2>/dev/null || fail "Couldn't unmount $p. Close any windows or programs using the drive and try again."
  fi
done

echo "@P 25 Erasing old partitions..."
for p in $(lsblk -nrpo NAME "$DEV" | tac); do wipefs -a -f "$p" >/dev/null 2>&1 || true; done

echo "@P 40 Creating the partition..."
OUT=$(printf 'label: dos\ntype=c\n' | sfdisk --wipe always --wipe-partitions always "$DEV" 2>&1) \
  || fail "Partitioning failed: $(echo "$OUT" | tail -n 1)"
partprobe "$DEV" >/dev/null 2>&1 || blockdev --rereadpt "$DEV" >/dev/null 2>&1 || true
udevadm settle >/dev/null 2>&1 || true
PART=""
for i in $(seq 1 30); do
  PART=$(lsblk -nrpo NAME,TYPE "$DEV" | awk '$2=="part"{print $1; exit}')
  [ -n "$PART" ] && [ -b "$PART" ] && break
  PART=""; [ "$i" = 6 ] && partx -u "$DEV" >/dev/null 2>&1; sleep 0.5
done
[ -n "$PART" ] || fail "The new partition didn't appear. Unplug the drive, plug it back in and try again."
findmnt -rn -S "$PART" >/dev/null 2>&1 && umount "$PART" 2>/dev/null

MKFS=$(command -v mkfs.vfat || command -v mkfs.fat || true)
[ -n "$MKFS" ] || fail "mkfs.vfat is missing. Install it with: sudo apt install dosfstools"
SS=$(blockdev --getss "$DEV")
ARGS=(-F 32 -I)
[ -n "$LABEL" ] && ARGS+=(-n "$LABEL")
[ "$CLUSTER" -gt 0 ] && ARGS+=(-s $(( CLUSTER / SS )))
if [ "$CHECK" = 1 ]; then
  echo "@I Checking for bad blocks - this can take a long time..."
  ARGS+=(-c)
else
  echo "@P 60 Creating the FAT32 file system..."
fi
OUT=$("$MKFS" "${ARGS[@]}" "$PART" 2>&1) || fail "$(echo "$OUT" | grep -v '^mkfs' | tail -n 2 | tr '\n' ' ')"

echo "@P 90 Finishing..."
sync
udevadm settle >/dev/null 2>&1 || true
echo "@P 100 Done"
echo "@OK $PART"
'''
