"""Покадровый рендер Full HD и сведение в FFmpeg."""

import argparse
import bisect
import json
import os
import subprocess
import textwrap
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import accumulate

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from timeline import BUILD, DURATIONS, FPS, ROOT, boundaries, scenes

WIDTH, HEIGHT = 1920, 1080
WHITE, MUTED, BLUE = "#F2F7FC", "#93A8C2", "#54C7FF"
CHAPTERS = ("МОДЕЛЬ СЕТИ", "ПОИСК И ПЕРЕРАСПРЕДЕЛЕНИЕ", "ПРОГРАММА", "ИТОГ")
CHAPTER_ENDS = (4, 9, 14)


@lru_cache(maxsize=32)
def font(size, bold=False):
    family = "segoeuib" if bold else "segoeui"
    return ImageFont.truetype(f"C:/Windows/Fonts/{family}.ttf", size)


@lru_cache(maxsize=1)
def background():
    x = np.arange(WIDTH, dtype=np.float32)[None, :]
    y = np.arange(HEIGHT, dtype=np.float32)[:, None]
    light = np.exp(-((x - 1460) / 870) ** 2 - ((y - 300) / 650) ** 2)
    colors = np.dstack((9 + 4 * light, 15 + 10 * light, 24 + 19 * light))
    im = Image.fromarray(colors.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(im)
    for row in range(44, HEIGHT, 66):
        for col in range(36, WIDTH, 66):
            d.ellipse((col, row, col + 2, row + 2), fill="#1C3047")
    return im


@lru_cache(maxsize=15)
def base(scene, title):
    im = background().copy()
    d = ImageDraw.Draw(im)
    if scene != 1:
        chapter = CHAPTERS[bisect.bisect_left(CHAPTER_ENDS, scene)]
        d.rounded_rectangle((100, 91, 135, 95), radius=2, fill=BLUE)
        d.text((152, 74), chapter, fill=BLUE, font=font(22, True), anchor="lt")
        d.text((1820, 74), f"{scene:02d} / 15", fill=MUTED, font=font(22), anchor="rt")
        d.text((100, 130), title, fill=WHITE, font=font(68, True), anchor="lt")
        d.line((100, 242, 1820, 242), fill="#273D55", width=2)
    return im


@lru_cache(maxsize=1)
def timing():
    path = BUILD / "voice-timing.json"
    if path.exists() and (ROOT / "voiceover.wav").exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return [boundaries(beats, duration) for _, duration, beats in scenes()]


@lru_cache(maxsize=15)
def graphic_clock(scene):
    _, duration, narration = scenes()[scene - 1]
    return ([0, *timing()[scene - 1], duration],
            [0, *boundaries(narration, duration), duration])


@lru_cache(maxsize=15)
def captions(scene):
    _, _, narration = scenes()[scene - 1]
    marks = timing()[scene - 1]
    result = []
    for i, beat in enumerate(narration):
        lines = textwrap.wrap(beat, width=79, break_long_words=False, break_on_hyphens=False)
        chunks = [lines[j:j + 2] for j in range(0, len(lines), 2)]
        weights = [sum(map(len, chunk)) for chunk in chunks]
        at = marks[i]
        for chunk, weight in zip(chunks, weights, strict=True):
            end = at + (marks[i + 1] - marks[i]) * weight / sum(weights)
            result.append((at, end, tuple(chunk)))
            at = end
    return result


def frame(scene, title, seconds, duration, show_captions):
    im = base(scene, title).copy()
    if scene <= 9:
        from theory import draw
    else:
        from application import draw
    if not show_captions:
        audio_times, reference_times = graphic_clock(scene)
        drawing_time = float(np.interp(seconds, audio_times, reference_times))
    else:
        drawing_time = seconds
    draw(im, scene, drawing_time / duration, drawing_time)
    d = ImageDraw.Draw(im)
    if show_captions:
        for start, end, lines in captions(scene):
            if start <= seconds < end:
                # Титры живут в собственной нижней полосе.
                d.rounded_rectangle((162, 967, 1758, 1050), radius=17, fill="#080F1A")
                for i, line in enumerate(lines):
                    y = 997 if len(lines) == 1 else 976 + 35 * i
                    d.text((WIDTH // 2, y), line, font=font(27), fill=WHITE, anchor="mt")
                break
    elapsed = sum(DURATIONS[:scene - 1]) + seconds
    progress = int(1720 * elapsed / sum(DURATIONS))
    d.line((100, 1063, 1820, 1063), fill="#24374E", width=2)
    d.line((100, 1063, 100 + progress, 1063), fill="#5AC6FB", width=2)
    # Полсекунды входа и выхода сохраняют читаемость между сценами.
    fade = min(1.0, seconds / .42, (duration - seconds) / .42)
    if fade < 1:
        im = Image.blend(background(), im, max(0, fade))
    return im


def render_scene(job):
    number, title, duration, show_captions = job
    tag = "captions" if show_captions else "clean"
    destination = BUILD / f"{number:02d}-{tag}.mp4"
    temporary = BUILD / f"{number:02d}-{tag}.part.mp4"
    if destination.exists():
        print(f"Готова сцена {number:02d} (из кэша)", flush=True)
        return destination
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
        "-pixel_format", "rgba", "-video_size", f"{WIDTH}x{HEIGHT}", "-framerate", str(FPS),
        "-threads", "1", "-i", "pipe:0", "-an", "-c:v", "libx264", "-threads", "2",
        "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
        str(temporary),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE, bufsize=0) as encoder:
        try:
            for i in range(round(duration * FPS)):
                encoder.stdin.write(frame(number, title, i / FPS, duration, show_captions).tobytes())
        finally:
            encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError(f"FFmpeg не смог обработать сцену {number}.")
    temporary.replace(destination)
    print(f"Готова сцена {number:02d}", flush=True)
    return destination


def make_board():
    folder = BUILD / "stills"
    folder.mkdir(exist_ok=True)
    chosen = (.39, .66, .52, .81, .61, .55, .55, .55, .77, .64, .70, .83, .67, .69, .77)
    for i, (title, duration, _) in enumerate(scenes(), 1):
        im = frame(i, title, duration * chosen[i - 1], duration, False)
        im.convert("RGB").save(folder / f"{i:02d}.jpg", quality=94, subsampling=0)


def mux(paths, has_voice):
    from audio import music
    listing = BUILD / "movie.txt"
    listing.write_text("".join(f"file '{path.name}'\n" for path in paths), encoding="utf-8")
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", str(listing), "-i", str(music()),
    ]
    if has_voice:
        command.extend([
            "-i", str(ROOT / "voiceover.wav"), "-filter_complex",
            "[1:a]volume=0.95[bed];[2:a]pan=stereo|c0=c0|c1=c0[voice];"
            "[bed][voice]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.86[a]",
            "-map", "0:v", "-map", "[a]",
        ])
    else:
        command.extend(["-map", "0:v", "-map", "1:a", "-af", "volume=4.2"])
    output = ROOT / ("presentation.mp4" if has_voice else "presentation-preview.mp4")
    chapter_path = BUILD / "chapters.txt"
    starts = list(accumulate((0, *DURATIONS)))
    chapter_path.write_text(";FFMETADATA1\n" + "".join(
        f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={starts[i] * 1000}\n"
        f"END={starts[i + 1] * 1000}\ntitle={title}\n"
        for i, (title, _, _) in enumerate(scenes())
    ), encoding="utf-8")
    inputs_end = command.index("-map")
    command[inputs_end:inputs_end] = ["-i", str(chapter_path)]
    command.extend([
        "-map_chapters", "3" if has_voice else "2", "-c:v", "copy", "-c:a", "aac",
        "-b:a", "192k" if has_voice else "128k", "-movflags", "+faststart", str(output),
    ])
    subprocess.run(command, check=True)
    print(output)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--board", action="store_true", help="Только кадры для презентации и просмотра")
    parser.add_argument("--preview", action="store_true", help="Версия с титрами и музыкой")
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    if args.board:
        make_board()
        return
    has_voice = (ROOT / "voiceover.wav").exists() and not args.preview
    jobs = [(i, title, duration, not has_voice) for i, (title, duration, _) in enumerate(scenes(), 1)]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        paths = list(pool.map(render_scene, jobs))
    mux(paths, has_voice)


if __name__ == "__main__":
    main()
