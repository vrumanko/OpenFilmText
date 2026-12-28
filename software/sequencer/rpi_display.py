#!/usr/bin/env python3
"""Fullscreen 1:1 display output for the Raspberry Pi HDMI backend.

Two drivers:

* ``fbdev`` (default): writes RGB images directly into the Linux framebuffer
  (``/dev/fb0``). Resolution and bit depth are read from
  ``/sys/class/graphics/<fb name>/``; 32-bit (BGRA/XRGB8888) and 16-bit
  (RGB565) framebuffers are supported. Images must match the framebuffer
  resolution exactly, so pixels are shown 1:1 without scaling. On Raspberry
  Pi OS Bookworm the vc4 KMS framebuffer of the natively portrait Waveshare
  16103 panel stays 1080x1920 even when the console is rotated
  (drm_client_rotation() only supports 0/180 degrees), so landscape
  1920x1080 frames are rotated by 90 degrees in software (rotate="auto",
  or 90/270 explicitly). Rotation by a multiple of 90 degrees is lossless.
* ``pygame``: fullscreen SDL2 window (KMSDRM, X11 or Wayland) with hidden
  mouse cursor and 1:1 blit.

Both drivers can show a true black (#000000) screen and restore the console
state on close.

SPDX-License-Identifier: MIT
Copyright (c) 2026 Vladimir Rumanko / BLUEGEM
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    sys.exit("Pillow is required: pip install -r software/requirements.txt")

TARGET_SIZE = (1920, 1080)


class DisplayError(RuntimeError):
    """Display could not be initialised or an image cannot be shown 1:1."""


def _read_sysfs(path: Path) -> str | None:
    try:
        return path.read_text().strip()
    except OSError:
        return None


class FbdevDisplay:
    """Direct Linux framebuffer writer."""

    driver = "fbdev"

    def __init__(self, device: str = "/dev/fb0", sysfs_dir: str | None = None,
                 width: int | None = None, height: int | None = None,
                 bpp: int | None = None, stride: int | None = None,
                 manage_console: bool = True, rotate: str | int = "auto",
                 frame_size: tuple[int, int] | None = None):
        self.device = device
        name = os.path.basename(device)
        self.sysfs = Path(sysfs_dir) if sysfs_dir else Path("/sys/class/graphics") / name

        vsize = _read_sysfs(self.sysfs / "virtual_size")
        sys_w = sys_h = None
        if vsize and "," in vsize:
            try:
                sys_w, sys_h = (int(v) for v in vsize.split(",")[:2])
            except ValueError:
                sys_w = sys_h = None
        sys_bpp = _read_sysfs(self.sysfs / "bits_per_pixel")
        sys_stride = _read_sysfs(self.sysfs / "stride")

        self.width = width or sys_w
        self.height = height or sys_h
        self.bpp = bpp or (int(sys_bpp) if sys_bpp and sys_bpp.isdigit() else None)
        if not (self.width and self.height and self.bpp):
            raise DisplayError(
                f"cannot determine framebuffer geometry for {device} from {self.sysfs}; "
                "check the device or pass explicit width/height/bpp overrides")
        if self.bpp not in (16, 32):
            raise DisplayError(f"unsupported framebuffer bit depth {self.bpp}; expected 16 (RGB565) or 32 (BGRA)")
        self.bytes_per_pixel = self.bpp // 8
        self.stride = stride or (int(sys_stride) if sys_stride and sys_stride.isdigit() else
                                 self.width * self.bytes_per_pixel)
        if self.stride < self.width * self.bytes_per_pixel:
            raise DisplayError(f"framebuffer stride {self.stride} is smaller than a pixel row")
        self.rotate = self._resolve_rotation(rotate, frame_size)
        self.logical_size = ((self.width, self.height) if self.rotate in (0, 180)
                             else (self.height, self.width))

        try:
            self._fd = os.open(device, os.O_RDWR)
        except OSError as exc:
            raise DisplayError(f"cannot open framebuffer {device}: {exc}") from exc

        self._console_saved = False
        self.manage_console = manage_console
        if manage_console:
            self._hide_console()
        self.display_black()

    def _resolve_rotation(self, rotate, frame_size) -> int:
        if rotate in (None, "auto"):
            portrait = self.height > self.width
            if frame_size is not None:
                fw, fh = frame_size
                if (fw, fh) != (self.width, self.height) and (fh, fw) == (self.width, self.height):
                    return 90
                return 0
            # Frames are landscape (1920x1080); a portrait framebuffer needs a quarter turn.
            return 90 if portrait else 0
        try:
            value = int(rotate)
        except (TypeError, ValueError):
            value = -1
        if value not in (0, 90, 180, 270):
            raise DisplayError(f"invalid rotation {rotate!r}; expected auto, 0, 90, 180 or 270")
        return value

    # -- console cursor / blanking -------------------------------------
    def _tty_write(self, data: bytes) -> None:
        for tty in ("/dev/tty0", "/dev/tty1"):
            try:
                fd = os.open(tty, os.O_WRONLY)
            except OSError:
                continue
            try:
                os.write(fd, data)
                return
            except OSError:
                pass
            finally:
                os.close(fd)

    def _hide_console(self) -> None:
        # Hide the text cursor and disable console blanking.
        self._tty_write(b"\033[?25l\033[9;0]")
        try:
            (self.sysfs / "blank").write_text("0")
        except OSError:
            pass
        self._console_saved = True

    def _restore_console(self) -> None:
        if self._console_saved:
            self._tty_write(b"\033[?25h")
            self._console_saved = False

    # -- pixel conversion ----------------------------------------------
    def _oriented(self, img: Image.Image) -> Image.Image:
        """Check the 1:1 size and apply the clockwise rotation (lossless)."""
        rgb = img.convert("RGB")
        if rgb.size != tuple(self.logical_size):
            raise DisplayError(
                f"image size {rgb.size[0]}x{rgb.size[1]} does not match framebuffer "
                f"{self.width}x{self.height} (rotation {self.rotate}, expects "
                f"{self.logical_size[0]}x{self.logical_size[1]}); refusing to scale (1:1 output required)")
        if self.rotate == 90:
            rgb = rgb.transpose(Image.Transpose.ROTATE_270)  # PIL rotates counter-clockwise
        elif self.rotate == 180:
            rgb = rgb.transpose(Image.Transpose.ROTATE_180)
        elif self.rotate == 270:
            rgb = rgb.transpose(Image.Transpose.ROTATE_90)
        return rgb

    def _encode(self, img: Image.Image) -> bytes:
        rgb = self._oriented(img)
        row_bytes = self.width * self.bytes_per_pixel
        if self.bpp == 32:
            raw = rgb.tobytes("raw", "BGRX")
        else:
            import numpy  # optional fast path
            arr = numpy.frombuffer(rgb.tobytes(), dtype=numpy.uint8).reshape(-1, 3).astype(numpy.uint16)
            v = ((arr[:, 0] >> 3) << 11) | ((arr[:, 1] >> 2) << 5) | (arr[:, 2] >> 3)
            raw = v.astype("<u2").tobytes()
        if self.stride == row_bytes:
            return raw
        pad = b"\x00" * (self.stride - row_bytes)
        return b"".join(raw[y * row_bytes:(y + 1) * row_bytes] + pad for y in range(self.height))

    def _write(self, data: bytes) -> None:
        view = memoryview(data)
        offset = 0
        while offset < len(view):
            n = os.pwrite(self._fd, view[offset:], offset)
            if n <= 0:
                raise DisplayError("short write to framebuffer")
            offset += n

    # -- public API -----------------------------------------------------
    def show(self, img: Image.Image) -> None:
        self._write(self._encode(img))

    def display_frame(self, path: str | Path) -> None:
        with Image.open(path) as im:
            im.load()
            self.show(im)

    def display_black(self) -> None:
        self._write(b"\x00" * (self.stride * self.height))

    def close(self) -> None:
        if getattr(self, "_fd", None) is None:
            return
        try:
            self.display_black()
        except (OSError, DisplayError):
            pass
        self._restore_console()
        os.close(self._fd)
        self._fd = None


def _encode_rgb565_python(rgb: Image.Image) -> bytes:
    out = bytearray()
    data = rgb.tobytes()
    for i in range(0, len(data), 3):
        r, g, b = data[i], data[i + 1], data[i + 2]
        v = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
        out += v.to_bytes(2, "little")
    return bytes(out)


# Use numpy for RGB565 if available; otherwise pure Python.
try:  # pragma: no cover
    import numpy  # noqa: F401
except ImportError:  # pragma: no cover
    def _encode_no_numpy(self, img):
        rgb = self._oriented(img)
        row_bytes = self.width * self.bytes_per_pixel
        raw = rgb.tobytes("raw", "BGRX") if self.bpp == 32 else _encode_rgb565_python(rgb)
        if self.stride == row_bytes:
            return raw
        pad = b"\x00" * (self.stride - row_bytes)
        return b"".join(raw[y * row_bytes:(y + 1) * row_bytes] + pad for y in range(self.height))
    FbdevDisplay._encode = _encode_no_numpy


class PygameDisplay:
    """Fullscreen SDL2 display via pygame."""

    driver = "pygame"

    def __init__(self, size: tuple[int, int] = TARGET_SIZE):
        try:
            import pygame
        except ImportError as exc:
            raise DisplayError(
                "pygame is not installed; install it with 'pip install pygame' "
                "or use --display-driver fbdev") from exc
        self.pygame = pygame
        try:
            pygame.display.init()
            self.screen = pygame.display.set_mode(size, pygame.FULLSCREEN)
        except pygame.error as exc:
            raise DisplayError(f"cannot open fullscreen pygame display: {exc}") from exc
        pygame.mouse.set_visible(False)
        pygame.display.set_caption("OpenFilmText")
        self.width, self.height = self.screen.get_size()
        self.display_black()

    def _check(self, img: Image.Image) -> Image.Image:
        rgb = img.convert("RGB")
        if rgb.size != (self.width, self.height):
            raise DisplayError(
                f"image size {rgb.size[0]}x{rgb.size[1]} does not match display "
                f"{self.width}x{self.height}; refusing to scale (1:1 output required)")
        return rgb

    def show(self, img: Image.Image) -> None:
        rgb = self._check(img)
        surf = self.pygame.image.frombuffer(rgb.tobytes(), rgb.size, "RGB")
        self.screen.blit(surf, (0, 0))
        self.pygame.display.flip()
        self.pygame.event.pump()

    def display_frame(self, path: str | Path) -> None:
        with Image.open(path) as im:
            im.load()
            self.show(im)

    def display_black(self) -> None:
        self.screen.fill((0, 0, 0))
        self.pygame.display.flip()
        self.pygame.event.pump()

    def close(self) -> None:
        try:
            self.display_black()
        except Exception:
            pass
        self.pygame.quit()


def open_display(driver: str = "fbdev", fb_device: str = "/dev/fb0", **kwargs):
    """Open a display driver. Falls back with a clear error if unavailable."""
    if driver == "fbdev":
        try:
            return FbdevDisplay(fb_device, **kwargs)
        except DisplayError as exc:
            raise DisplayError(f"fbdev display unavailable: {exc}. "
                               "Try --display-driver pygame if a desktop/KMSDRM session is available.") from exc
    if driver == "pygame":
        return PygameDisplay()
    raise DisplayError(f"unknown display driver '{driver}' (expected fbdev or pygame)")


class RPiDisplay:
    """Public display facade used by the Raspberry Pi backend.

    driver: "fbdev" (default, direct /dev/fb0 writes) or "pygame" (fullscreen SDL2).
    Extra keyword arguments are passed to the fbdev driver (sysfs_dir, width,
    height, bpp, stride, manage_console) and are meant for tests.
    """

    def __init__(self, driver: str = "fbdev", fb_device: str = "/dev/fb0", **kwargs):
        self.driver_name = driver
        self._impl = open_display(driver, fb_device, **kwargs)
        self.width = self._impl.width
        self.height = self._impl.height
        self.logical_size = tuple(getattr(self._impl, "logical_size", (self.width, self.height)))

    def show(self, img) -> None:
        self._impl.show(img)

    def display_frame(self, path) -> None:
        self._impl.display_frame(path)

    def display_black(self) -> None:
        self._impl.display_black()

    def close(self) -> None:
        self._impl.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()
        return False
