from pathlib import Path

import pytest

from ui_screenshot_to_prompt.c_memory import (
    C89_SOURCE,
    C99_SOURCE,
    ScreenshotMemory,
    get_c_source,
    save_c_sources,
)


def test_screenshot_memory_copies_region():
    pixels = bytes([
        0, 0, 0, 1, 0, 0, 2, 0, 0,
        10, 0, 0, 11, 0, 0, 12, 0, 0,
    ])
    memory = ScreenshotMemory(3, 2, pixels, channels=3)

    region = memory.copy_region(1, 1, 2, 1)

    assert (region.width, region.height, region.row_stride) == (2, 1, 6)
    assert bytes(region.pixels) == bytes((11, 0, 0, 12, 0, 0))


def test_screenshot_memory_rejects_invalid_region():
    memory = ScreenshotMemory(2, 2, channels=4)

    with pytest.raises(ValueError):
        memory.copy_region(1, 1, 2, 1)


def test_saves_c99_and_c89_sources(tmp_path: Path):
    c99_path, c89_path = save_c_sources(tmp_path)

    assert c99_path.read_text(encoding="utf-8") == C99_SOURCE
    assert c89_path.read_text(encoding="utf-8") == C89_SOURCE
    assert get_c_source("c99") == C99_SOURCE
    assert get_c_source("c89") == C89_SOURCE
