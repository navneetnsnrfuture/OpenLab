"""Optional local hardware capacity report. No network, shell, identifiers, GPU probing or performance claim."""
from __future__ import annotations
import ctypes
import json
import os
import platform
from typing import Any

def physical_memory_bytes(system: str):
    if system=="Windows":
        try:
            class MemoryStatus(ctypes.Structure):
                _fields_=[("length",ctypes.c_ulong),("memory_load",ctypes.c_ulong),
                    ("total_phys",ctypes.c_ulonglong),("avail_phys",ctypes.c_ulonglong),
                    ("total_page_file",ctypes.c_ulonglong),("avail_page_file",ctypes.c_ulonglong),
                    ("total_virtual",ctypes.c_ulonglong),("avail_virtual",ctypes.c_ulonglong),
                    ("avail_extended_virtual",ctypes.c_ulonglong)]
            state=MemoryStatus()
            state.length=ctypes.sizeof(state)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state)):
                return int(state.total_phys) if state.total_phys>0 else None
        except (AttributeError,OSError,ValueError):
            return None
    if system in {"Linux","Darwin","FreeBSD"} and hasattr(os,"sysconf"):
        try:
            pages=os.sysconf("SC_PHYS_PAGES");size=os.sysconf("SC_PAGE_SIZE")
            if isinstance(pages,int) and isinstance(size,int) and pages>0 and size>0:
                return pages*size
        except (OSError,ValueError,TypeError):
            return None
    return None

def report()->dict[str,Any]:
    system=platform.system()
    family=system if system in {"Windows","Linux","Darwin","FreeBSD"} else "Other / unknown"
    arch=platform.machine().lower()
    architecture=arch if arch in {"amd64","x86_64","arm64","aarch64","i386","i686","riscv64"} else "Other / unknown"
    cores=os.cpu_count()
    if not isinstance(cores,int) or cores<1: cores=None
    mem=physical_memory_bytes(system)
    if not isinstance(mem,int) or mem<1: mem=None
    return {
        "kind":"local_hardware_capacity_snapshot",
        "os_family":family,
        "architecture":architecture,
        "logical_cpu_count":cores,
        "physical_memory_bytes":str(mem) if mem is not None else None,
        "gpu_model":None,"gpu_vram_bytes":None,"disk_capacity_bytes":None,"measured_average_watts":None,
        "limitations":[
            "Only local OS-reported logical CPU count and physical-memory capacity when available. Container/cgroup limits, actual available memory and usable performance can differ; not a load test.",
            "No GPU enumeration, disk inspection, network, internet/public IP, machine serial, hostname, hardware identifiers, environment credentials, benchmarks or electricity measurement.",
            "Missing fields are unknown. Enter independently measured average system watts, runtime, tariff and incremental expenses in Personal Cloud. This report cannot establish local AI model fit or deployment capacity.",
        ],
    }

def main(): print(json.dumps(report(),indent=2))
if __name__=="__main__": main()
