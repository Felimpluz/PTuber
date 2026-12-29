"""Windows commit headroom without an extra dependency; unavailable elsewhere."""
import sys

def commit_headroom_mib():
    if sys.platform!="win32":return None
    try:
        import ctypes
        class MemoryStatus(ctypes.Structure):
            _fields_=[("dwLength",ctypes.c_ulong),("dwMemoryLoad",ctypes.c_ulong),
                *[(n,ctypes.c_ulonglong) for n in ("ullTotalPhys","ullAvailPhys",
                   "ullTotalPageFile","ullAvailPageFile","ullTotalVirtual",
                   "ullAvailVirtual","ullAvailExtendedVirtual")]]
        m=MemoryStatus();m.dwLength=ctypes.sizeof(m)
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):return None
        return m.ullAvailPageFile/(1024*1024)
    except (OSError,AttributeError):return None

def enough_for_words(headroom):
    return headroom is None or headroom>=650

def critically_low(headroom):
    return headroom is not None and headroom<128
