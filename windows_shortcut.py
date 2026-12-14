"""Unicode Windows shortcuts using IShellLinkW and IPersistFile (stdlib only).

https://learn.microsoft.com/windows/win32/api/shobjidl_core/nn-shobjidl_core-ishelllinkw
https://learn.microsoft.com/windows/win32/api/objidl/nn-objidl-ipersistfile
"""
import ctypes as c
from pathlib import Path
import uuid


def guid(value):
    return (c.c_ubyte * 16).from_buffer_copy(uuid.UUID(value).bytes_le)


def check(result):
    if result < 0:
        raise OSError(f'Windows shortcut API failed: HRESULT 0x{result & 0xffffffff:08x}')


class Link:
    def __init__(self):
        self.ole = c.OleDLL('ole32')
        self.ole.CoInitializeEx.argtypes = [c.c_void_p, c.c_ulong]
        self.ole.CoInitializeEx.restype = c.c_long
        check(self.ole.CoInitializeEx(None, 2))
        self.link = c.c_void_p()
        self.persist = c.c_void_p()
        try:
            self.ole.CoCreateInstance.argtypes = [c.c_void_p, c.c_void_p, c.c_ulong, c.c_void_p, c.POINTER(c.c_void_p)]
            self.ole.CoCreateInstance.restype = c.c_long
            clsid = guid('00021401-0000-0000-c000-000000000046')
            iid = guid('000214f9-0000-0000-c000-000000000046')
            check(self.ole.CoCreateInstance(c.byref(clsid), None, 1, c.byref(iid), c.byref(self.link)))
            persist_iid = guid('0000010b-0000-0000-c000-000000000046')
            self.call(self.link, 0, [c.c_void_p, c.POINTER(c.c_void_p)], c.byref(persist_iid), c.byref(self.persist))
        except Exception:
            self.close()
            raise

    @staticmethod
    def call(obj, index, types, *args):
        table = c.cast(obj, c.POINTER(c.POINTER(c.c_void_p))).contents
        method = c.WINFUNCTYPE(c.c_long, c.c_void_p, *types)(table[index])
        check(method(obj, *args))

    def close(self):
        for obj in [self.persist, self.link]:
            if obj:
                table = c.cast(obj, c.POINTER(c.POINTER(c.c_void_p))).contents
                c.WINFUNCTYPE(c.c_ulong, c.c_void_p)(table[2])(obj)
        self.ole.CoUninitialize()


def read_shortcut(path):
    link = Link()
    try:
        link.call(link.persist, 5, [c.c_wchar_p, c.c_ulong], str(path), 0)
        target = c.create_unicode_buffer(32768)
        working = c.create_unicode_buffer(32768)
        icon = c.create_unicode_buffer(32768)
        index = c.c_int()
        link.call(link.link, 3, [c.c_wchar_p, c.c_int, c.c_void_p, c.c_ulong], target, len(target), None, 4)
        link.call(link.link, 8, [c.c_wchar_p, c.c_int], working, len(working))
        link.call(link.link, 16, [c.c_wchar_p, c.c_int, c.POINTER(c.c_int)], icon, len(icon), c.byref(index))
        return {'TargetPath': target.value, 'WorkingDirectory': working.value, 'IconLocation': icon.value + ',' + str(index.value)}
    finally:
        link.close()


def write_shortcut(path, target, working_directory, icon):
    path = Path(path)
    if path.exists() and Path(read_shortcut(path)['TargetPath']).resolve() != Path(target).resolve():
        raise ValueError('An unrelated Codex RTL shortcut already exists; nothing was replaced. Start-RTL.cmd still works.')
    link = Link()
    try:
        for index, value in [(20, target), (9, working_directory), (7, 'Codex RTL 0.3.2 - separate local copy')]:
            link.call(link.link, index, [c.c_wchar_p], str(value))
        link.call(link.link, 17, [c.c_wchar_p, c.c_int], str(icon), 0)
        link.call(link.link, 15, [c.c_int], 1)
        link.call(link.persist, 6, [c.c_wchar_p, c.c_int], str(path), 1)
    finally:
        link.close()
