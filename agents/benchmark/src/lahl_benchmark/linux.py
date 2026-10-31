"""Private Linux process identity/listener checks. No process identifiers are exported."""

import os
from pathlib import Path


def process_state(pid: int) -> tuple[str, int, int]:
    # comm can contain spaces and ')' characters. Fields after its LAST ')' are numeric.
    raw = Path(f"/proc/{pid}/stat").read_bytes()
    if len(raw) > 8192:
        raise ValueError("invalid_process_stat")
    fields = raw[raw.rindex(b")") + 2 :].split()
    return fields[0].decode("ascii"), int(fields[19]), int(fields[21])


def owned_listener(pid: int, identity: int, port: int) -> bool:
    state, created, _ = process_state(pid)
    if state == "Z" or created != identity:
        return False
    inodes = set()
    for line in Path(f"/proc/{pid}/net/tcp").read_text().splitlines()[1:]:
        fields = line.split()
        if fields[1] == f"0100007F:{port:04X}" and fields[3] == "0A":
            inodes.add(fields[9])
    for entry in Path(f"/proc/{pid}/fd").iterdir():
        try:
            if os.readlink(entry) in {f"socket:[{inode}]" for inode in inodes}:
                return True
        except FileNotFoundError:
            continue
    return False


def has_children(pid: int) -> bool:
    for task in Path(f"/proc/{pid}/task").iterdir():
        try:
            if (task / "children").read_text().strip():
                return True
        except FileNotFoundError:
            continue
    return False
