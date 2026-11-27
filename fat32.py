"""FAT32 file system writer.

Windows' own format tools refuse to make FAT32 volumes larger than 32 GB, so on Windows this
module writes the FAT32 structures directly (the same way fat32format / guiformat do).
It works on anything with a write(offset, data) method, so it is tested against image files.

Layout written (Microsoft FAT32 spec):
    reserved sectors  - boot sector (0), FSInfo (1), backup boot (6), backup FSInfo (7)
    FAT #1, FAT #2    - cluster 0/1 reserved, cluster 2 = root directory (end of chain)
    data region       - cluster 2 holds the root directory with the volume label entry
"""
import struct
import time

MIN_CLUSTERS = 65525          # fewer clusters than this is FAT16 by definition
MAX_CLUSTERS = 0x0FFFFFF5     # 268,435,445
RESERVED_SECTORS = 32
NUM_FATS = 2
ALIGN_BYTES = 1024 * 1024     # start the data region on a 1 MiB boundary (flash-friendly)
ZERO_CHUNK = 4 * 1024 * 1024

KB = 1024
MB = 1024 * KB
GB = 1024 * MB


class Fat32Error(Exception):
    pass


def default_cluster_size(volume_bytes):
    """Microsoft's default FAT32 cluster sizes."""
    if volume_bytes <= 64 * MB:
        return 512
    if volume_bytes <= 128 * MB:
        return 1 * KB
    if volume_bytes <= 256 * MB:
        return 2 * KB
    if volume_bytes <= 8 * GB:
        return 4 * KB
    if volume_bytes <= 16 * GB:
        return 8 * KB
    if volume_bytes <= 32 * GB:
        return 16 * KB
    if volume_bytes <= 2048 * GB:
        return 32 * KB
    return 64 * KB


class Layout:
    """Where everything goes on a volume of total_sectors sectors."""

    def __init__(self, total_sectors, bytes_per_sector, sectors_per_cluster, hidden_sectors=0):
        self.bps = bytes_per_sector
        self.spc = sectors_per_cluster
        self.total_sectors = total_sectors
        self.hidden = hidden_sectors
        self.reserved = RESERVED_SECTORS
        align = max(ALIGN_BYTES // self.bps, self.spc)
        for _ in range(8):                       # grow reserved so the data region is aligned
            self.fat_sectors = self._fat_size(self.reserved)
            extra = (-(self.hidden + self.reserved + NUM_FATS * self.fat_sectors)) % align
            if extra == 0 or self.reserved + extra > 0xFFFF:
                break
            self.reserved += extra
        self.fat_sectors = self._fat_size(self.reserved)
        self.data_start = self.reserved + NUM_FATS * self.fat_sectors
        if self.data_start >= total_sectors:
            raise Fat32Error("The drive is too small for FAT32.")
        self.clusters = (total_sectors - self.data_start) // self.spc
        while self.fat_sectors * self.bps // 4 < self.clusters + 2:     # never true with the formula, but be sure
            self.fat_sectors += 1
            self.data_start = self.reserved + NUM_FATS * self.fat_sectors
            self.clusters = (total_sectors - self.data_start) // self.spc

    def _fat_size(self, reserved):
        # Microsoft's formula, as used by fat32format.
        numerator = 4 * (self.total_sectors - reserved)
        denominator = self.spc * self.bps + 4 * NUM_FATS
        return numerator // denominator + 1

    @property
    def cluster_bytes(self):
        return self.spc * self.bps

    def valid(self):
        return MIN_CLUSTERS <= self.clusters <= MAX_CLUSTERS


def plan(volume_bytes, bytes_per_sector=512, cluster_bytes=0, hidden_sectors=0):
    """Choose a layout. cluster_bytes=0 picks the default (and smaller ones if the drive is small)."""
    if bytes_per_sector not in (512, 1024, 2048, 4096):
        raise Fat32Error(f"Unsupported sector size: {bytes_per_sector} bytes.")
    total = volume_bytes // bytes_per_sector
    if total > 0xFFFFFFFF:
        raise Fat32Error("FAT32 volumes can't be larger than 2 TB with this sector size (MBR limit).")
    if cluster_bytes:
        candidates = [cluster_bytes]
    else:
        start = default_cluster_size(volume_bytes)
        candidates = [c for c in (64 * KB, 32 * KB, 16 * KB, 8 * KB, 4 * KB, 2 * KB, 1 * KB, 512) if c <= start]
    last = None
    for c in candidates:
        spc = c // bytes_per_sector
        if spc < 1 or spc > 128 or spc & (spc - 1):
            last = f"A {c // KB if c >= KB else c} {'KB' if c >= KB else 'byte'} cluster isn't possible with " \
                   f"{bytes_per_sector}-byte sectors."
            continue
        lay = Layout(total, bytes_per_sector, spc, hidden_sectors)
        if lay.valid():
            return lay
        if lay.clusters < MIN_CLUSTERS:
            last = "The drive is too small for FAT32 with this cluster size. Choose a smaller cluster size."
        else:
            last = "Too many clusters for FAT32. Choose a larger cluster size."
    raise Fat32Error(last or "No valid FAT32 layout for this drive.")


def clean_label(text):
    """FAT volume labels: 11 characters, upper case, no special characters."""
    bad = set('"*+,./:;<=>?[\\]|')
    out = "".join(ch for ch in text.upper() if ch not in bad and 32 <= ord(ch) < 127)
    return out.strip()[:11]


def _boot_code():
    msg = b"\r\nThis drive is not bootable. Remove it and press any key.\r\n\0"
    head = bytes([0xFA, 0x31, 0xC0, 0x8E, 0xD8, 0x31, 0xDB])           # cli; ds=0; bx=0
    loop = bytes([0xFC, 0xAC, 0x84, 0xC0, 0x74, 0x06, 0xB4, 0x0E, 0xCD, 0x10, 0xEB, 0xF5,
                  0xF4, 0xEB, 0xFD])                                     # print si until 0, then hlt
    msg_addr = 0x7C00 + 0x5A + len(head) + 3 + len(loop)
    code = head + bytes([0xBE]) + struct.pack("<H", msg_addr) + loop + msg
    return code


def boot_sector(lay, label, volume_id):
    b = bytearray(lay.bps)
    b[0:3] = b"\xEB\x58\x90"
    b[3:11] = b"MSWIN4.1"
    struct.pack_into("<HBHBHHBHHHII", b, 11,
                     lay.bps, lay.spc, lay.reserved, NUM_FATS, 0, 0, 0xF8, 0, 63, 255,
                     lay.hidden & 0xFFFFFFFF, lay.total_sectors)
    struct.pack_into("<IHHIHH", b, 36, lay.fat_sectors, 0, 0, 2, 1, 6)
    struct.pack_into("<BBBI", b, 64, 0x80, 0, 0x29, volume_id)
    b[71:82] = (label or "NO NAME").encode("ascii").ljust(11, b" ")[:11]
    b[82:90] = b"FAT32   "
    code = _boot_code()
    b[90:90 + len(code)] = code
    b[510] = 0x55
    b[511] = 0xAA
    return bytes(b)


def fsinfo_sector(lay):
    b = bytearray(lay.bps)
    struct.pack_into("<I", b, 0, 0x41615252)
    struct.pack_into("<III", b, 484, 0x61417272, lay.clusters - 1, 3)
    struct.pack_into("<I", b, 508, 0xAA550000)
    return bytes(b)


def first_fat_sector(lay):
    b = bytearray(lay.bps)
    struct.pack_into("<III", b, 0, 0x0FFFFFF8, 0x0FFFFFFF, 0x0FFFFFFF)   # media, reserved, root = EOC
    return bytes(b)


def root_cluster(lay, label):
    b = bytearray(lay.cluster_bytes)
    if label:
        t = time.localtime()
        ftime = (t.tm_hour << 11) | (t.tm_min << 5) | (t.tm_sec // 2)
        fdate = ((t.tm_year - 1980) << 9) | (t.tm_mon << 5) | t.tm_mday
        b[0:11] = label.encode("ascii").ljust(11, b" ")
        b[11] = 0x08                                                       # ATTR_VOLUME_ID
        struct.pack_into("<HH", b, 22, ftime, fdate)
    return bytes(b)


def write_fat32(dev, lay, label="", progress=None, volume_id=None):
    """Write an empty FAT32 file system. progress(percent, text) is called along the way."""
    label = clean_label(label)
    if volume_id is None:
        volume_id = (int(time.time() * 1000) ^ 0x5A3C96E1) & 0xFFFFFFFF
    bps = lay.bps
    report = progress or (lambda p, s: None)

    # 1. Clear the reserved area (old boot sectors go first, so a half-done format isn't mistaken for valid).
    report(1, "Clearing the boot area...")
    _zero(dev, 0, lay.reserved * bps)

    # 2. Clear both FATs - this is the slow part on big drives.
    fat_bytes = lay.fat_sectors * bps
    total = fat_bytes * NUM_FATS
    done = 0
    for n in range(NUM_FATS):
        base = (lay.reserved + n * lay.fat_sectors) * bps
        pos = 0
        while pos < fat_bytes:
            size = min(ZERO_CHUNK, fat_bytes - pos)
            dev.write(base + pos, bytes(size))
            pos += size
            done += size
            report(2 + int(90 * done / total), f"Writing file allocation tables... {done * 100 // total}%")

    # 3. Root directory.
    report(93, "Creating the root directory...")
    dev.write(lay.data_start * bps, root_cluster(lay, label))

    # 4. FAT entries for clusters 0-2.
    first = first_fat_sector(lay)
    for n in range(NUM_FATS):
        dev.write((lay.reserved + n * lay.fat_sectors) * bps, first)

    # 5. FSInfo and boot sectors (main and backup) last.
    report(97, "Writing the boot sector...")
    boot = boot_sector(lay, label, volume_id)
    info = fsinfo_sector(lay)
    for base in (6, 0):                                  # backup first, main last
        dev.write((base + 1) * bps, info)
        dev.write(base * bps, boot)
    if hasattr(dev, "flush"):
        dev.flush()
    report(100, "Done")
    return lay


def _zero(dev, offset, length):
    pos = 0
    while pos < length:
        size = min(ZERO_CHUNK, length - pos)
        dev.write(offset + pos, bytes(size))
        pos += size


class FileDevice:
    """A regular file or block device opened for writing (used for tests and image files)."""

    def __init__(self, path):
        self.f = open(path, "r+b", buffering=0)

    def write(self, offset, data):
        self.f.seek(offset)
        self.f.write(data)

    def flush(self):
        self.f.flush()

    def close(self):
        self.f.close()
