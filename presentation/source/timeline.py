"""Сцены и границы реплик для звука, титров и графики."""

import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / ".build"
FPS = 24
DURATIONS = (34, 52, 54, 56, 48, 48, 83, 55, 83, 54, 54, 54, 54, 38, 40)


@lru_cache(maxsize=1)
def scenes():
    sections = re.split(r"^## (\d{2})\. (.+)$", (ROOT / "script.md").read_text(encoding="utf-8"), flags=re.M)
    if len(sections) != 46:
        raise ValueError("В сценарии должно быть ровно 15 сцен.")
    result = []
    for i, duration in enumerate(DURATIONS):
        number, title, narration = sections[3 * i + 1:3 * i + 4]
        if int(number) != i + 1:
            raise ValueError("Нарушена нумерация сцен.")
        beats = [" ".join(beat.split()) for beat in re.split(r"\n\s*\n", narration.strip()) if beat.strip()]
        result.append((title, duration, beats))
    return result


def boundaries(beats, duration, audio_lengths=None):
    # Заставка и монтажная пауза оставляют время рассмотреть итог сцены.
    start = 1.7
    end = duration - 2.4
    weights = audio_lengths or [len(re.findall(r"\S+", beat)) for beat in beats]
    points = [start]
    for weight in weights:
        points.append(points[-1] + (end - start) * weight / sum(weights))
    return points
