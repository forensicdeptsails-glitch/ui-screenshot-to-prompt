"""Reusable C99 and C89 screenshot-memory implementations.

The C sources in this module are intentionally dependency-free.  They model a
row-major, interleaved RGB/RGBA screenshot buffer and can be saved, compiled,
or embedded by applications that need native memory reuse.
"""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Literal, Sequence


C99_SOURCE = r"""/*
 * Reusable screenshot memory implementation (C99).
 */
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    unsigned char *pixels;
    size_t width;
    size_t height;
    size_t channels;
    size_t row_stride;
} UIScreenshotMemory;

static int ui_screenshot_init(
    UIScreenshotMemory *memory,
    size_t width,
    size_t height,
    size_t channels
) {
    size_t row_stride;

    if (memory == NULL || width == 0 || height == 0 ||
        (channels != 3 && channels != 4)) {
        return 0;
    }

    if (width > (size_t)-1 / channels) {
        return 0;
    }
    row_stride = width * channels;
    if (height > (size_t)-1 / row_stride) {
        return 0;
    }

    memory->pixels = (unsigned char *)calloc(row_stride, height);
    if (memory->pixels == NULL) {
        return 0;
    }

    memory->width = width;
    memory->height = height;
    memory->channels = channels;
    memory->row_stride = row_stride;
    return 1;
}

static void ui_screenshot_free(UIScreenshotMemory *memory) {
    if (memory != NULL) {
        free(memory->pixels);
        memory->pixels = NULL;
        memory->width = 0;
        memory->height = 0;
        memory->channels = 0;
        memory->row_stride = 0;
    }
}

static int ui_screenshot_copy_region(
    const UIScreenshotMemory *source,
    UIScreenshotMemory *destination,
    size_t x,
    size_t y,
    size_t width,
    size_t height
) {
    size_t row;

    if (source == NULL || destination == NULL ||
        x >= source->width || y >= source->height ||
        width == 0 || height == 0 ||
        x > source->width - width ||
        y > source->height - height ||
        !ui_screenshot_init(destination, width, height, source->channels)) {
        return 0;
    }

    for (row = 0; row < height; ++row) {
        unsigned char *to = destination->pixels + row * destination->row_stride;
        const unsigned char *from =
            source->pixels + (y + row) * source->row_stride +
            x * source->channels;
        memcpy(to, from, width * source->channels);
    }
    return 1;
}
"""


C89_SOURCE = r"""/*
 * Reusable screenshot memory implementation (C89).
 */
#include <stddef.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    unsigned char *pixels;
    size_t width;
    size_t height;
    size_t channels;
    size_t row_stride;
} UIScreenshotMemory;

static int ui_screenshot_init(
    UIScreenshotMemory *memory,
    size_t width,
    size_t height,
    size_t channels
) {
    size_t row_stride;

    if (memory == NULL || width == 0 || height == 0 ||
        (channels != 3 && channels != 4)) {
        return 0;
    }
    if (width > (size_t)-1 / channels) {
        return 0;
    }
    row_stride = width * channels;
    if (height > (size_t)-1 / row_stride) {
        return 0;
    }

    memory->pixels = (unsigned char *)calloc(row_stride, height);
    if (memory->pixels == NULL) {
        return 0;
    }
    memory->width = width;
    memory->height = height;
    memory->channels = channels;
    memory->row_stride = row_stride;
    return 1;
}

static void ui_screenshot_free(UIScreenshotMemory *memory) {
    if (memory != NULL) {
        free(memory->pixels);
        memory->pixels = NULL;
        memory->width = 0;
        memory->height = 0;
        memory->channels = 0;
        memory->row_stride = 0;
    }
}

static int ui_screenshot_copy_region(
    const UIScreenshotMemory *source,
    UIScreenshotMemory *destination,
    size_t x,
    size_t y,
    size_t width,
    size_t height
) {
    size_t row;
    unsigned char *to;
    const unsigned char *from;

    if (source == NULL || destination == NULL ||
        x >= source->width || y >= source->height ||
        width == 0 || height == 0 ||
        x > source->width - width ||
        y > source->height - height ||
        !ui_screenshot_init(destination, width, height, source->channels)) {
        return 0;
    }

    for (row = 0; row < height; ++row) {
        to = destination->pixels + row * destination->row_stride;
        from = source->pixels + (y + row) * source->row_stride
            + x * source->channels;
        memcpy(to, from, width * source->channels);
    }
    return 1;
}
"""


class ScreenshotMemory:
    """Python representation of the same row-major buffer as the C sources."""

    def __init__(
        self,
        width: int,
        height: int,
        pixels: Iterable[int] | bytes | None = None,
        channels: Literal[3, 4] = 4,
    ) -> None:
        if width <= 0 or height <= 0:
            raise ValueError("width and height must be positive")
        if channels not in (3, 4):
            raise ValueError("channels must be 3 or 4")

        size = width * height * channels
        if pixels is None:
            self.pixels = bytearray(size)
        else:
            data = bytes(pixels)
            if len(data) != size:
                raise ValueError(
                    f"pixel data must contain exactly {size} bytes"
                )
            self.pixels = bytearray(data)

        self.width = width
        self.height = height
        self.channels = channels
        self.row_stride = width * channels

    def copy_region(
        self,
        x: int,
        y: int,
        width: int,
        height: int,
    ) -> "ScreenshotMemory":
        """Return a reusable copy of an in-bounds rectangular region."""
        if x < 0 or y < 0 or width <= 0 or height <= 0:
            raise ValueError("region coordinates and dimensions must be valid")
        if x + width > self.width or y + height > self.height:
            raise ValueError("region is outside the screenshot")

        result = bytearray(width * height * self.channels)
        for row in range(height):
            source_start = (y + row) * self.row_stride + x * self.channels
            source_end = source_start + width * self.channels
            destination_start = row * width * self.channels
            result[destination_start:destination_start + width * self.channels] = (
                self.pixels[source_start:source_end]
            )
        return ScreenshotMemory(
            width,
            height,
            result,
            channels=self.channels,
        )


def save_c_sources(directory: str | Path) -> tuple[Path, Path]:
    """Save the C99 and C89 implementations in a directory."""
    destination = Path(directory)
    destination.mkdir(parents=True, exist_ok=True)
    c99_path = destination / "ui_screenshot_memory.c99.c"
    c89_path = destination / "ui_screenshot_memory.c89.c"
    c99_path.write_text(C99_SOURCE, encoding="utf-8")
    c89_path.write_text(C89_SOURCE, encoding="utf-8")
    return c99_path, c89_path


def get_c_source(standard: Literal["c99", "c89"]) -> str:
    """Return the reusable C source for a supported C standard."""
    if standard == "c99":
        return C99_SOURCE
    if standard == "c89":
        return C89_SOURCE
    raise ValueError("standard must be 'c99' or 'c89'")
