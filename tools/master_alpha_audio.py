#!/usr/bin/env python3
"""Build seven loudness-matched MP3 copies for iENCH Alpha, preserving RESTORED."""
import json
import re
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

SOURCE = "https://raw.githubusercontent.com/iENCH-hub/iENCH-SIGNAL-RESTORED/main/"
TRACKS = [
    "OMEN NOMENSEYA TOLL_iENCH.mp3",
    "YOHOL_iENCH.mp3",
    "CHAOS IN THE REVERIE_iENCH.mp3",
    "DISHUAL_iENCH.mp3",
    "ALL OF YOU_iENCH.mp3",
    "BLOOD FLOWER_iENCH.mp3",
    "HAÜÜL_iENCH.mp3",
]
TARGET_I = -12
TARGET_TP = -1.5
TARGET_LRA = 14
OUT = Path("AUDIO")
OUT.mkdir(exist_ok=True)
report = []

def loudnorm_json(input_path, filter_expression):
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", str(input_path),
         "-vn", "-af", filter_expression, "-f", "null", "-"],
        text=True, capture_output=True, check=True,
    )
    matches = re.findall(r"\{\s*\"input_i\".*?\}", p.stderr, re.S)
    if not matches:
        raise RuntimeError("Missing loudness statistics for " + str(input_path))
    return json.loads(matches[-1])

for name in TRACKS:
    print("PROCESSING", name, flush=True)
    source_file = Path("/tmp") / name
    url = SOURCE + urllib.parse.quote(name)
    urllib.request.urlretrieve(url, source_file)
    first_filter = f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json"
    before = loudnorm_json(source_file, first_filter)
    filter2 = (
        f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}"
        f":measured_I={before['input_i']}"
        f":measured_LRA={before['input_lra']}"
        f":measured_TP={before['input_tp']}"
        f":measured_thresh={before['input_thresh']}"
        f":offset={before['target_offset']}"
        ":linear=true:print_format=json"
    )
    dest = OUT / name
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-y", "-i", str(source_file),
         "-vn", "-af", filter2, "-ar", "44100", "-c:a", "libmp3lame",
         "-b:a", "256k", "-id3v2_version", "3", str(dest)],
        text=True, capture_output=True, check=True,
    )
    matches = re.findall(r"\{\s*\"input_i\".*?\}", p.stderr, re.S)
    processing = json.loads(matches[-1]) if matches else {}
    report.append({
        "name": name,
        "source_lufs": before["input_i"],
        "source_true_peak_dbtp": before["input_tp"],
        "output_lufs": processing.get("output_i"),
        "output_true_peak_dbtp": processing.get("output_tp"),
        "output_lra": processing.get("output_lra"),
    })
    print(report[-1], flush=True)

(OUT / "LOUDNESS_REPORT.json").write_text(
    json.dumps({"target_lufs": TARGET_I, "target_dbtp": TARGET_TP,
                "tracks": report}, ensure_ascii=False, indent=2) + "\n",
    encoding="utf-8",
)
print("Created seven optimized MP3 files in AUDIO/", flush=True)
