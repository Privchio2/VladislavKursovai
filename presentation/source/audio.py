"""Оригинальная музыка и синхронизированная дикторская дорожка."""

import argparse
import json
import os
import subprocess
import urllib.request
import wave
from pathlib import Path

import numpy as np

from timeline import BUILD, DURATIONS, ROOT, boundaries, scenes

RATE = 48000


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


def music():
    destination = BUILD / "music.wav"
    if destination.exists():
        return destination
    duration = sum(DURATIONS)
    bar = 3.48
    chords = ((45, 52, 55, 59, 64), (41, 48, 55, 57, 64),
              (48, 55, 59, 62, 67), (43, 50, 57, 59, 62),
              (45, 52, 55, 60, 67), (41, 48, 52, 57, 62),
              (50, 57, 60, 64, 69), (43, 50, 55, 59, 64))
    t = np.arange(round(bar * RATE), dtype=np.float64) / RATE
    window = np.minimum(1, t / .7) * np.minimum(1, (bar - t) / .95)

    def hz(note):
        return 440 * 2 ** ((note - 69) / 12)

    def energy(x):
        return np.interp(x, (0, 94, 283, 342, 477, 519, 655, 730, duration),
                         (.22, .18, .27, .73, .98, .5, .31, .23, .29))

    with wave.open(str(destination), "wb") as target:
        target.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        for i in range(int(duration / bar) + 1):
            elapsed = i * bar
            x = elapsed + t
            keep = x < duration
            chord = chords[i % len(chords)]
            stereo = np.zeros((t.size, 2), dtype=np.float64)
            for j, note in enumerate(chord):
                angle = 2 * np.pi * hz(note) * t
                level = .017 if j == 0 else .009 / (1 + .21 * j)
                tone = (np.sin(angle) + .17 * np.sin(angle * 2 + .7)) * level * window
                stereo[:, 0] += tone * (.94 + .24 * np.cos(j * 2.1))
                stereo[:, 1] += tone * (.94 - .24 * np.cos(j * 2.1))
            intensity = energy(x)
            for j, index in enumerate((0, 2, 3, 1, 4, 2, 1, 3)):
                beat = t - j * bar / 8
                active = beat >= 0
                a = beat[active]
                angle = 2 * np.pi * hz(chord[index] + 12) * a
                pluck = (.7 * np.sin(angle) + .16 * np.sin(angle * 2.001 + 1)) * (
                    np.minimum(1, a / .013) * np.exp(-a * 8))
                pulse = pluck * (.006 + .016 * intensity[active])
                stereo[active, j % 2] += pulse
                stereo[active, (j + 1) % 2] += pulse * .53
            phase = np.mod(t, bar / 4)
            thump = np.sin(2 * np.pi * (56 * phase + 1.3 * (1 - np.exp(-phase * 28))))
            thump *= np.minimum(1, phase / .013) * np.exp(-phase * 23) * intensity * .022
            stereo += thump[:, None]
            envelope = np.minimum(1, x / 2.8) * np.clip((duration - x) / 4.0, 0, 1)
            target.writeframes((stereo[keep] * envelope[keep, None] * 32767).astype("<i2").tobytes())
    return destination


def eleven_request(path, key, payload=None):
    headers = {"xi-api-key": key, "Content-Type": "application/json"}
    request = urllib.request.Request(
        "https://api.elevenlabs.io" + path,
        headers=headers,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None,
    )
    with urllib.request.urlopen(request, timeout=16) as response:
        return response.read()


def generate_elevenlabs():
    key = os.environ.get("ELEVENLABS_API_KEY")
    if not key:
        raise SystemExit("Задайте ELEVENLABS_API_KEY в окружении. Не сохраняйте ключ в проекте.")
    voice = os.environ.get("ELEVENLABS_VOICE_ID")
    if not voice:
        available = json.loads(eleven_request("/v2/voices?search=George&page_size=30", key))["voices"]
        voice = next((v["voice_id"] for v in available if v["name"].lower() == "george"), None)
    if not voice:
        raise SystemExit("Укажите ELEVENLABS_VOICE_ID русскоязычного или многоязычного голоса.")
    parts = BUILD / "voice-parts"
    parts.mkdir(exist_ok=True)
    for i, (_, _, beats) in enumerate(scenes(), 1):
        for j, beat in enumerate(beats, 1):
            path = parts / f"{i:02d}-{j:02d}.mp3"
            if not path.exists():
                data = eleven_request(f"/v1/text-to-speech/{voice}?output_format=mp3_44100_128", key, {
                    "text": beat, "model_id": "eleven_multilingual_v2", "language_code": "ru",
                    "voice_settings": {"stability": .59, "similarity_boost": .76, "style": .08, "speed": .94},
                })
                path.write_bytes(data)
            print(f"Озвучено {i:02d}.{j:02d}", flush=True)
    return parts


def unpack_parts(parts):
    chunks = []
    for i, (_, _, beats) in enumerate(scenes(), 1):
        group = []
        for j in range(1, len(beats) + 1):
            filename = f"{i:02d}-{j:02d}"
            candidates = [parts / (filename + suffix) for suffix in (".wav", ".mp3")]
            clip = next((path for path in candidates if path.exists()), None)
            if clip is None:
                raise ValueError(f"Нет дорожки для реплики {filename}.")
            raw = subprocess.check_output([
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(clip),
                "-af", "highpass=f=75,lowpass=f=11500", "-ar", str(RATE), "-ac", "1",
                "-f", "s16le", "pipe:1",
            ])
            group.append(raw)
        chunks.append(group)
    return chunks


def assemble_voice(parts):
    groups = unpack_parts(parts)
    scratch = BUILD / "voice-raw.wav"
    marks = []
    with wave.open(str(scratch), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", "not compressed"))
        for (_, duration, beats), group in zip(scenes(), groups, strict=True):
            seconds = [len(raw) / (2 * RATE) for raw in group]
            marks.append(boundaries(beats, duration, [value + .85 for value in seconds]))
            samples = bytearray(round(duration * RATE) * 2)
            for j, raw in enumerate(group):
                start = round(marks[-1][j] * RATE)
                limit = round((marks[-1][j + 1] - .65) * RATE)
                if len(raw) > (limit - start) * 2:
                    speed = len(raw) / (2 * (limit - start))
                    raw = subprocess.run([
                        "ffmpeg", "-hide_banner", "-loglevel", "error", "-ar", str(RATE),
                        "-ac", "1", "-f", "s16le", "-i", "pipe:0",
                        "-af", f"atempo={speed:.5f}", "-f", "s16le", "pipe:1",
                    ], input=raw, stdout=subprocess.PIPE, check=True).stdout
                raw = raw[: (limit - start) * 2]
                samples[start * 2: start * 2 + len(raw)] = raw
            out.writeframes(samples)
    output = ROOT / "voiceover.wav"
    ffmpeg("-i", scratch, "-af", "loudnorm=I=-17:TP=-1.5:LRA=8", "-ar", RATE, output)
    (BUILD / "voice-timing.json").write_text(json.dumps(marks), encoding="utf-8")
    return output


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--elevenlabs", action="store_true")
    parser.add_argument("--voice-dir", type=Path)
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    print(music())
    if args.elevenlabs or args.voice_dir:
        print(assemble_voice(generate_elevenlabs() if args.elevenlabs else args.voice_dir))


if __name__ == "__main__":
    main()
