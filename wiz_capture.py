"""
Compatibility mode capture: DXGI Desktop Duplication, called straight through ctypes (no extra packages).

The normal capture (mss) copies the Windows desktop with GDI. Some games skip the desktop and hand their
frames straight to the display (flip model / independent flip), so GDI keeps seeing the last frame and the
lights freeze. Desktop Duplication reads what the display itself is showing, so it still sees those games.
It always gives 8-bit color, so HDR displays come through clipped, like other apps' compatibility modes.

Windows only. Everything here runs on the screen sync thread.
"""
import ctypes as C
import time
import uuid

import numpy as np

DXGI_ERROR_NOT_FOUND = 0x887A0002
DXGI_ERROR_WAIT_TIMEOUT = 0x887A0027
DXGI_ERROR_ACCESS_LOST = 0x887A0026
ERRORS = {
    0x887A0001: "DXGI_ERROR_INVALID_CALL",
    0x887A0004: "DXGI_ERROR_UNSUPPORTED (the display is driven by another graphics chip)",
    0x887A0022: "DXGI_ERROR_NOT_CURRENTLY_AVAILABLE (too many apps are capturing this display)",
    0x887A0026: "DXGI_ERROR_ACCESS_LOST",
    0x80070005: "E_ACCESSDENIED (a secure screen, such as a UAC prompt, is showing)",
    0x80070057: "E_INVALIDARG",
    0x80004002: "E_NOINTERFACE",
}


class GUID(C.Structure):
    _fields_ = [("d1", C.c_uint32), ("d2", C.c_uint16), ("d3", C.c_uint16), ("d4", C.c_ubyte * 8)]


def _guid(text):
    return GUID.from_buffer_copy(uuid.UUID(text).bytes_le)


IID_IDXGIFactory1 = _guid("770aae78-f26f-4dba-a829-253c83d1b387")
IID_IDXGIOutput1 = _guid("00cddea8-939b-4b83-a340-a685226666cc")
IID_ID3D11Texture2D = _guid("6f15aaf2-d208-4e89-9ab4-489535d34f9c")


class RECT(C.Structure):
    _fields_ = [("left", C.c_long), ("top", C.c_long), ("right", C.c_long), ("bottom", C.c_long)]


class DXGI_OUTPUT_DESC(C.Structure):
    _fields_ = [("DeviceName", C.c_wchar * 32), ("DesktopCoordinates", RECT), ("AttachedToDesktop", C.c_int),
                ("Rotation", C.c_uint), ("Monitor", C.c_void_p)]


class DXGI_MODE_DESC(C.Structure):
    _fields_ = [("Width", C.c_uint), ("Height", C.c_uint), ("RefreshNum", C.c_uint), ("RefreshDen", C.c_uint),
                ("Format", C.c_uint), ("ScanlineOrdering", C.c_uint), ("Scaling", C.c_uint)]


class DXGI_OUTDUPL_DESC(C.Structure):
    _fields_ = [("ModeDesc", DXGI_MODE_DESC), ("Rotation", C.c_uint), ("DesktopImageInSystemMemory", C.c_int)]


class DXGI_OUTDUPL_FRAME_INFO(C.Structure):
    _fields_ = [("LastPresentTime", C.c_longlong), ("LastMouseUpdateTime", C.c_longlong),
                ("AccumulatedFrames", C.c_uint), ("RectsCoalesced", C.c_int), ("ProtectedContentMaskedOut", C.c_int),
                ("PointerX", C.c_long), ("PointerY", C.c_long), ("PointerVisible", C.c_int),
                ("TotalMetadataBufferSize", C.c_uint), ("PointerShapeBufferSize", C.c_uint)]


class D3D11_TEXTURE2D_DESC(C.Structure):
    _fields_ = [("Width", C.c_uint), ("Height", C.c_uint), ("MipLevels", C.c_uint), ("ArraySize", C.c_uint),
                ("Format", C.c_uint), ("SampleCount", C.c_uint), ("SampleQuality", C.c_uint), ("Usage", C.c_uint),
                ("BindFlags", C.c_uint), ("CPUAccessFlags", C.c_uint), ("MiscFlags", C.c_uint)]


class D3D11_MAPPED_SUBRESOURCE(C.Structure):
    _fields_ = [("pData", C.c_void_p), ("RowPitch", C.c_uint), ("DepthPitch", C.c_uint)]


DXGI_FORMAT_B8G8R8A8_UNORM = 87
D3D11_USAGE_STAGING = 3
D3D11_CPU_ACCESS_READ = 0x20000
D3D11_MAP_READ = 1
D3D11_SDK_VERSION = 7
D3D_DRIVER_TYPE_UNKNOWN = 0

# vtable slots (IUnknown 0-2, IDXGIObject 3-6)
QUERY_INTERFACE, RELEASE = 0, 2
FACTORY1_ENUM_ADAPTERS1 = 12
ADAPTER_ENUM_OUTPUTS = 7
OUTPUT_GET_DESC = 7
OUTPUT1_DUPLICATE_OUTPUT = 22
DUPL_GET_DESC, DUPL_ACQUIRE_NEXT_FRAME, DUPL_RELEASE_FRAME = 7, 8, 14
DEVICE_CREATE_TEXTURE2D = 5
TEXTURE2D_GET_DESC = 10          # IUnknown 0-2, ID3D11DeviceChild 3-6, ID3D11Resource 7-9
CONTEXT_MAP, CONTEXT_UNMAP, CONTEXT_COPY_RESOURCE = 14, 15, 47

_protos = {}


def _call(obj, slot, *args, argtypes=()):
    """Call method number `slot` of a COM object, returning the HRESULT as an unsigned number."""
    vtable = C.cast(obj, C.POINTER(C.POINTER(C.c_void_p)))[0]
    key = (slot, argtypes)
    proto = _protos.get(key) or _protos.setdefault(key, C.WINFUNCTYPE(C.c_long, C.c_void_p, *argtypes))
    return proto(vtable[slot])(obj, *args) & 0xFFFFFFFF


def _release(obj):
    if obj:
        _call(obj, RELEASE)


class CaptureError(Exception):
    def __init__(self, what, code):
        super().__init__(f"{what} failed: {ERRORS.get(code, hex(code))}")
        self.code = code


def _check(code, what):
    if code & 0x80000000:
        raise CaptureError(what, code)


class _Display:
    """One display's duplication: a D3D11 device on the graphics chip that drives it, and a staging copy."""

    def __init__(self, owner, adapter, output_index, rect):
        self.owner, self.adapter, self.output_index, self.rect = owner, adapter, output_index, rect
        self.device = self.context = self.dupl = self.staging = None
        self.size, self.rotation = None, 1
        self.frames = {}              # sample step -> last frame at that step
        self.retry_at = 0.0
        self.error = None
        self.full_shape = None

    def _open(self):
        dev, ctx = C.c_void_p(), C.c_void_p()
        level = C.c_int()
        _check(self.owner.d3d.D3D11CreateDevice(self.adapter, D3D_DRIVER_TYPE_UNKNOWN, None, 0, None, 0,
                                                 D3D11_SDK_VERSION, C.byref(dev), C.byref(level), C.byref(ctx))
               & 0xFFFFFFFF, "Creating the DirectX device")
        self.device, self.context = dev, ctx
        out, out1, dupl = C.c_void_p(), C.c_void_p(), C.c_void_p()
        try:
            _check(_call(self.adapter, ADAPTER_ENUM_OUTPUTS, self.output_index, C.byref(out),
                         argtypes=(C.c_uint, C.POINTER(C.c_void_p))), "Finding the display")
            _check(_call(out, QUERY_INTERFACE, C.byref(IID_IDXGIOutput1), C.byref(out1),
                         argtypes=(C.POINTER(GUID), C.POINTER(C.c_void_p))), "Reading the display")
            _check(_call(out1, OUTPUT1_DUPLICATE_OUTPUT, dev, C.byref(dupl),
                         argtypes=(C.c_void_p, C.POINTER(C.c_void_p))), "Starting the capture")
        finally:
            _release(out1)
            _release(out)
        self.dupl = dupl
        desc = DXGI_OUTDUPL_DESC()
        _call(dupl, DUPL_GET_DESC, C.byref(desc), argtypes=(C.POINTER(DXGI_OUTDUPL_DESC),))
        self.rotation = desc.Rotation

    def _make_staging(self, tex):
        """A CPU-readable copy buffer the same size and format as the frames this display gives."""
        d = D3D11_TEXTURE2D_DESC()
        _call(tex, TEXTURE2D_GET_DESC, C.byref(d), argtypes=(C.POINTER(D3D11_TEXTURE2D_DESC),))
        if d.Format != DXGI_FORMAT_B8G8R8A8_UNORM:
            raise CaptureError("Reading the frame format", 0x887A0004)
        d.MipLevels, d.ArraySize, d.SampleCount, d.SampleQuality = 1, 1, 1, 0
        d.Usage, d.BindFlags, d.CPUAccessFlags, d.MiscFlags = D3D11_USAGE_STAGING, 0, D3D11_CPU_ACCESS_READ, 0
        staging = C.c_void_p()
        _check(_call(self.device, DEVICE_CREATE_TEXTURE2D, C.byref(d), None, C.byref(staging),
                     argtypes=(C.POINTER(D3D11_TEXTURE2D_DESC), C.c_void_p, C.POINTER(C.c_void_p))),
               "Making the copy buffer")
        self.staging, self.size = staging, (d.Width, d.Height)

    def close(self):
        for name in ("dupl", "staging", "context", "device"):
            _release(getattr(self, name))
            setattr(self, name, None)

    def grab(self, step):
        """The display's newest frame as BGRA, every `step`-th pixel. Repeats the last one if nothing changed."""
        now = time.monotonic()
        # while this display cannot be duplicated, return None so the normal method keeps the lights moving
        if self.dupl is None:
            if now < self.retry_at:
                return None
            self.frames = {}
            try:
                self._open()
                self.error = None
            except CaptureError as exc:
                self.close()
                self.error, self.retry_at = str(exc), now + 2.0
                return None
        info, res = DXGI_OUTDUPL_FRAME_INFO(), C.c_void_p()
        code = _call(self.dupl, DUPL_ACQUIRE_NEXT_FRAME, 0, C.byref(info), C.byref(res),
                     argtypes=(C.c_uint, C.POINTER(DXGI_OUTDUPL_FRAME_INFO), C.POINTER(C.c_void_p)))
        if code == DXGI_ERROR_WAIT_TIMEOUT:
            if step not in self.frames and self.frames:          # nothing new, but this step was never read
                return self._resample(step)
            return self.frames.get(step)
        if code & 0x80000000:
            # lost: display mode changed, a game switched to exclusive fullscreen, or a secure screen opened
            self.close()
            self.error = str(CaptureError("Reading the display", code))
            self.retry_at = now + (0.2 if code == DXGI_ERROR_ACCESS_LOST else 2.0)
            return None
        copied = False
        tex = C.c_void_p()
        try:
            if info.LastPresentTime or not self.frames:              # skip frames where only the mouse moved
                _check(_call(res, QUERY_INTERFACE, C.byref(IID_ID3D11Texture2D), C.byref(tex),
                             argtypes=(C.POINTER(GUID), C.POINTER(C.c_void_p))), "Reading the frame")
                if self.staging is None:
                    self._make_staging(tex)
                _call(self.context, CONTEXT_COPY_RESOURCE, self.staging, tex, argtypes=(C.c_void_p, C.c_void_p))
                copied = True
        finally:
            _release(tex)
            _release(res)
            _call(self.dupl, DUPL_RELEASE_FRAME)
        if copied:
            self._read(step)
        return self.frames.get(step)

    def _read(self, step):
        m = D3D11_MAPPED_SUBRESOURCE()
        _check(_call(self.context, CONTEXT_MAP, self.staging, 0, D3D11_MAP_READ, 0, C.byref(m),
                     argtypes=(C.c_void_p, C.c_uint, C.c_uint, C.c_uint, C.POINTER(D3D11_MAPPED_SUBRESOURCE))),
               "Reading the copy")
        try:
            w, h = self.size
            raw = (C.c_ubyte * (m.RowPitch * h)).from_address(m.pData)
            full = np.frombuffer(raw, np.uint8).reshape(h, m.RowPitch // 4, 4)[:, :w]
            if self.rotation in (2, 3, 4):        # the image comes in the display's native orientation
                full = np.rot90(full, k=self.rotation - 1)
            self.full_shape = full.shape
            self.frames = {step: np.ascontiguousarray(full[::step, ::step])}
        finally:
            _call(self.context, CONTEXT_UNMAP, self.staging, 0, argtypes=(C.c_void_p, C.c_uint))

    def _resample(self, step):
        # the sample step changed while the picture stood still: read the copy again at the new step
        try:
            self._read(step)
        except CaptureError:
            pass
        return self.frames.get(step)


class DxgiCapture:
    """Grabs displays by their desktop rectangle, the same dicts mss uses (left, top, width, height)."""

    def __init__(self):
        self.dxgi = C.WinDLL("dxgi")
        self.d3d = C.WinDLL("d3d11")
        self.d3d.D3D11CreateDevice.restype = C.c_long
        self.d3d.D3D11CreateDevice.argtypes = [C.c_void_p, C.c_int, C.c_void_p, C.c_uint, C.c_void_p, C.c_uint,
                                               C.c_uint, C.POINTER(C.c_void_p), C.POINTER(C.c_int),
                                               C.POINTER(C.c_void_p)]
        self.dxgi.CreateDXGIFactory1.restype = C.c_long
        factory = C.c_void_p()
        _check(self.dxgi.CreateDXGIFactory1(C.byref(IID_IDXGIFactory1), C.byref(factory)) & 0xFFFFFFFF,
               "Starting DirectX")
        self.factory = factory
        self.adapters = []
        self.displays = {}            # (left, top, width, height) -> _Display
        i = 0
        while True:
            adapter = C.c_void_p()
            code = _call(factory, FACTORY1_ENUM_ADAPTERS1, i, C.byref(adapter),
                         argtypes=(C.c_uint, C.POINTER(C.c_void_p)))
            if code == DXGI_ERROR_NOT_FOUND:
                break
            _check(code, "Listing graphics chips")
            self.adapters.append(adapter)
            j = 0
            while True:
                out = C.c_void_p()
                code = _call(adapter, ADAPTER_ENUM_OUTPUTS, j, C.byref(out),
                             argtypes=(C.c_uint, C.POINTER(C.c_void_p)))
                if code == DXGI_ERROR_NOT_FOUND:
                    break
                _check(code, "Listing displays")
                desc = DXGI_OUTPUT_DESC()
                _call(out, OUTPUT_GET_DESC, C.byref(desc), argtypes=(C.POINTER(DXGI_OUTPUT_DESC),))
                _release(out)
                r = desc.DesktopCoordinates
                if desc.AttachedToDesktop:
                    rect = (r.left, r.top, r.right - r.left, r.bottom - r.top)
                    self.displays.setdefault(rect, _Display(self, adapter, j, rect))
                j += 1
            i += 1
        if not self.displays:
            raise CaptureError("Finding displays", DXGI_ERROR_NOT_FOUND)

    def grab(self, monitor, step):
        """BGRA frame of an mss monitor dict at every `step`-th pixel, or None if this method cannot see it."""
        d = self.displays.get((monitor["left"], monitor["top"], monitor["width"], monitor["height"]))
        if d is None:
            return None
        try:
            frame = d.grab(step)
        except CaptureError as exc:     # give up on this display for a moment; the normal method covers it
            d.close()
            d.error, d.retry_at, d.frames = str(exc), time.monotonic() + 2.0, {}
            return None
        if frame is not None and d.full_shape[:2] != (monitor["height"], monitor["width"]):
            return None               # scaled or rotated in a way we do not expect: let the normal method do it
        return frame

    def problems(self):
        return [d.error for d in self.displays.values() if d.error]

    def close(self):
        for d in self.displays.values():
            d.close()
        self.displays = {}
        for a in self.adapters:
            _release(a)
        self.adapters = []
        _release(self.factory)
        self.factory = None
