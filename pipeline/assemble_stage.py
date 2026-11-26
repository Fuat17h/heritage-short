# FFmpeg cuts, ducking, subtitles, loudness (-14 LUFS), end card, 9:16 & 16:9
import subprocess
import time
from pathlib import Path
from pipeline.common import OUTPUTS_DIR, load_and_validate_storyboard, log_model_call

SHOTS_DIR = OUTPUTS_DIR / "shots"
NAR_DIR = OUTPUTS_DIR / "narration"
FINAL_DIR = OUTPUTS_DIR / "final"


def format_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h = ms // 3_600_000
    ms %= 3_600_000
    m = ms // 60_000
    ms %= 60_000
    s = ms // 1000
    ms %= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_subtitles(sb: dict, out_srt: Path) -> None:
    cursor = 0.0
    lines = []
    for idx, shot in enumerate(sb["shots"], start=1):
        start = format_srt_time(cursor + 0.15)
        end = format_srt_time(cursor + shot["duration_sec"] - 0.15)
        text = shot["subtitle_en"].strip()
        lines.append(f"{idx}\n{start} --> {end}\n{text}\n")
        cursor += shot["duration_sec"]
    out_srt.write_text("\n".join(lines), encoding="utf-8")


def create_end_card(out_mp4: Path, width: int, height: int, duration: float = 3.0) -> None:
    font_size = 34 if width > height else 28
    drawtext = (
        f"drawtext=text='Created with AI — The Dream That Waited':"
        f"fontcolor=white:fontsize={font_size}:x=(w-text_w)/2:y=(h-text_h)/2"
    )
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=black:s={width}x{height}:d={duration}:r=24",
        "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={duration}",
        "-vf", drawtext, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg end card failed:\n{res.stderr}")


def run_radio_cut(music_path: Path) -> Path:
    sb = load_and_validate_storyboard()
    FINAL_DIR.mkdir(parents=True, exist_ok=True)

    nar_parts = []
    for idx, shot in enumerate(sb["shots"]):
        wav = NAR_DIR / f"{shot['id']}.wav"
        if not wav.exists() or wav.stat().st_size == 0:
            raise RuntimeError(f"Missing or empty narration file: {wav}")

        pad_wav = FINAL_DIR / f"radio_pad_{idx}.wav"
        res = subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(wav),
                "-af", f"aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo,apad=whole_dur={shot['duration_sec']}",
                "-c:a", "pcm_s16le", str(pad_wav),
            ],
            capture_output=True, text=True,
        )
        if res.returncode != 0 or not pad_wav.exists() or pad_wav.stat().st_size == 0:
            raise RuntimeError(f"FFmpeg pad failed on {wav}:\n{res.stderr}")
        nar_parts.append(f"file '{pad_wav.resolve()}'")

    nar_list = FINAL_DIR / "radio_concat.txt"
    nar_list.write_text("\n".join(nar_parts), encoding="utf-8")
    nar_merged = FINAL_DIR / "radio_merged.wav"
    res = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(nar_list), "-c:a", "pcm_s16le", str(nar_merged)],
        capture_output=True, text=True,
    )
    if res.returncode != 0 or not nar_merged.exists() or nar_merged.stat().st_size == 0:
        raise RuntimeError(f"FFmpeg concat failed:\n{res.stderr}")

    total_dur = sum(s["duration_sec"] for s in sb["shots"])
    out_radio = FINAL_DIR / "radio_cut.mp4"
    t0 = time.perf_counter()
    fc = (
        f"[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=1.0,asplit=2[v1][v2];"
        f"[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,aloop=loop=-1:size=2097152,atrim=0:{total_dur},asetpts=PTS-STARTPTS,volume=0.25[bg];"
        f"[bg][v1]sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500[ducked];"
        f"[ducked][v2]amix=inputs=2:duration=first[mix]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c=black:s=1280x720:d={total_dur}:r=24",
        "-i", str(nar_merged),
        "-i", str(music_path),
        "-filter_complex", fc,
        "-map", "0:v", "-map", "[mix]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
        str(out_radio),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg radio_cut failed:\n{res.stderr}")

    log_model_call(
        stage="assemble",
        model="ffmpeg-radio-cut",
        provider="local_ffmpeg",
        params={"duration_sec": total_dur},
        seed=None,
        latency_sec=time.perf_counter() - t0,
        status="ok",
        output_path=str(out_radio),
    )
    return out_radio


def run_final_exports(music_path: Path) -> None:
    sb = load_and_validate_storyboard()
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    srt_path = FINAL_DIR / "subtitles.srt"
    build_subtitles(sb, srt_path)

    clips_txt = FINAL_DIR / "clips.txt"
    clips_txt.write_text(
        "\n".join(f"file '{(SHOTS_DIR / (s['id'] + '.mp4')).resolve()}'" for s in sb["shots"]),
        encoding="utf-8",
    )
    raw_video = FINAL_DIR / "raw_shots.mp4"
    res = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(clips_txt), "-c", "copy", str(raw_video)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg clips concat failed:\n{res.stderr}")

    nar_parts = []
    for idx, shot in enumerate(sb["shots"]):
        wav = NAR_DIR / f"{shot['id']}.wav"
        pad_wav = FINAL_DIR / f"pad_{idx}.wav"
        res = subprocess.run(
            [
                "ffmpeg", "-y", "-i", str(wav),
                "-af", f"aformat=sample_fmts=s16:sample_rates=48000:channel_layouts=stereo,apad=whole_dur={shot['duration_sec']}",
                "-c:a", "pcm_s16le", str(pad_wav),
            ],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg narration pad failed on {wav}:\n{res.stderr}")
        nar_parts.append(f"file '{pad_wav.resolve()}'")

    nar_concat = FINAL_DIR / "nar_aligned.txt"
    nar_concat.write_text("\n".join(nar_parts), encoding="utf-8")
    nar_track = FINAL_DIR / "nar_track.wav"
    res = subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(nar_concat), "-c:a", "pcm_s16le", str(nar_track)],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg narration merge failed:\n{res.stderr}")

    total_dur = sum(s["duration_sec"] for s in sb["shots"])
    end_16x9 = FINAL_DIR / "end_16x9.mp4"
    end_9x16 = FINAL_DIR / "end_9x16.mp4"
    create_end_card(end_16x9, 1280, 720, 3.0)
    create_end_card(end_9x16, 720, 1280, 3.0)

    srt_escaped = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")

    configs = [
        ("16x9", 1280, 720, end_16x9, "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720", "FontSize=22,MarginV=35"),
        ("9x16", 720, 1280, end_9x16, "scale=720:1280:force_original_aspect_ratio=increase,crop=720:1280", "FontSize=18,MarginV=95"),
    ]

    for label, w, h, end_card, crop_filter, sub_style in configs:
        body_mp4 = FINAL_DIR / f"body_{label}.mp4"
        t0 = time.perf_counter()
        fc = (
            f"[0:v]{crop_filter},"
            f"subtitles='{srt_escaped}':force_style='FontName=Arial,{sub_style},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=1,Outline=2'[v_base];"
            f"[1:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,volume=1.0[voice];"
            f"[2:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,aloop=loop=-1:size=2097152,atrim=0:{total_dur},asetpts=PTS-STARTPTS,volume=0.25[bg];"
            f"[bg][voice]sidechaincompress=threshold=0.02:ratio=6:attack=300:release=1500[ducked];"
            f"[ducked][voice]amix=inputs=2:duration=first,loudnorm=I=-14:TP=-1.0:LRA=11[a_out]"
        )
        res = subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(raw_video),
                "-i", str(nar_track),
                "-i", str(music_path),
                "-filter_complex", fc,
                "-map", "[v_base]", "-map", "[a_out]",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                str(body_mp4),
            ],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg {label} export failed:\n{res.stderr}")

        concat_list = FINAL_DIR / f"final_concat_{label}.txt"
        concat_list.write_text(f"file '{body_mp4.resolve()}'\nfile '{end_card.resolve()}'\n", encoding="utf-8")
        out_final = FINAL_DIR / f"film_{label}.mp4"
        res = subprocess.run(
            ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(out_final)],
            capture_output=True, text=True,
        )
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg {label} end-card concat failed:\n{res.stderr}")

        log_model_call(
            stage="assemble",
            model="ffmpeg-final-export",
            provider="local_ffmpeg",
            params={"aspect": label, "resolution": f"{w}x{h}", "burned_subtitles": True},
            seed=None,
            latency_sec=time.perf_counter() - t0,
            status="ok",
            output_path=str(out_final),
        )