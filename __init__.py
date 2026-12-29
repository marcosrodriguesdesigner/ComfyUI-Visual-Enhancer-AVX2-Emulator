"""Local Visual Enhancer 30.0 adapter using Intel SDE 9.58 on Windows."""

import json
import logging
import os
import subprocess
import time
import uuid
from pathlib import Path
from typing import ClassVar

import av

from .winky_video import Video


def check(path):
    with av.open(str(path)) as c:
        s = c.streams.video[0]
        w, h = s.width, s.height
        frames = sum(1 for f in c.decode(video=0))
        duration = (
            float(s.duration * s.time_base)
            if s.duration
            else frames / float(s.average_rate)
        )
        audio = bool(c.streams.audio)
    seconds = 0.0
    if audio:
        with av.open(str(path)) as c:
            seconds = sum(f.samples / f.sample_rate for f in c.decode(audio=0))
    return w, h, frames, duration, seconds


class VE9:
    rtx = False
    modes: ClassVar[list[str]] = ["quality", "balanced", "performance"]
    CATEGORY = "Visual Enhancer"
    RETURN_TYPES = ("VIDEO", "STRING")
    RETURN_NAMES = ("video", "relatorio")
    FUNCTION = "run"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video": ("VIDEO",),
                "mode": (cls.modes,),
            }
        }

    def run(self, video, mode):
        import comfy.model_management as mm
        import folder_paths
        from comfy_api.latest import InputImpl

        raw = video.get_stream_source()
        if isinstance(raw, (list, tuple)):
            raw = raw[0]
        if not isinstance(raw, (str, Path)) or not Path(raw).is_file():
            raise ValueError("Use Load Video com um MP4 local salvo.")
        src = Path(raw).resolve()
        if mode not in self.modes:
            raise ValueError(mode)
        if os.name != "nt":
            raise RuntimeError("Windows x64 required.")
        base = Path(os.environ["LOCALAPPDATA"]) / "Programs"
        sde = base / "Intel-SDE-9.58-VE" / "sde.exe"
        ve = base / "Visual Enhancer" / "VE_CLI.exe"
        for exe in (sde, ve):
            if not exe.is_file():
                raise FileNotFoundError(
                    f"Missing {exe.name}. Check installation paths in README.md."
                )
        target = Path(folder_paths.get_temp_directory()).resolve() / (
            "VE9_" + uuid.uuid4().hex + ".mp4"
        )
        log = target.with_suffix(".log")
        if self.rtx:
            with av.open(str(src)) as reader:
                stream = reader.streams.video[0]
                size = f"{stream.width * 2}x{stream.height * 2}"
            preset = target.with_suffix(".json")
            preset.write_text(
                json.dumps(
                    {
                        "format": "dlss5-visual-enhancer-settings-preset",
                        "schema_version": 47,
                        "name": "RTX Video 2x",
                        "settings": {
                            "image_enabled_stages": [],
                            "video_enabled_stages": ["super_resolution"],
                            "upscale_engine": "RTX Video Super Resolution",
                            "upscale_vsr_enabled": True,
                            "upscale_vsr_quality": int(mode[0]),
                            "upscale_size_mode": "Scale factor",
                            "upscale_scale_factor": 2.0,
                            "upscale_aspect_lock": True,
                        },
                    }
                ),
                encoding="utf8",
            )
            options = ["--engine", "rtx", "--preset", str(preset), "--size", size]
        else:
            options = ["--engine", "dlss", "--mode", mode]
        start = time.monotonic()
        with log.open("wb") as f:
            proc = subprocess.Popen(
                [
                    str(sde),
                    "-hsw",
                    "-no-follow-child",
                    "--",
                    str(ve),
                    "upscale",
                    str(src),
                    *options,
                    "--codec",
                    "h264",
                    "--container",
                    "mp4",
                    "--output",
                    str(target),
                    "--json",
                ],
                cwd=target.parent,
                stdout=f,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            try:
                while proc.poll() is None:
                    mm.throw_exception_if_processing_interrupted()
                    time.sleep(0.5)
            except BaseException:
                if proc.poll() is None:
                    subprocess.run(
                        [
                            str(
                                Path(os.environ["SystemRoot"])
                                / "System32"
                                / "taskkill.exe"
                            ),
                            "/PID",
                            str(proc.pid),
                            "/T",
                            "/F",
                        ],
                        check=False,
                        creationflags=subprocess.CREATE_NO_WINDOW,
                    )
                raise
        data = log.read_text(encoding="utf8", errors="replace")
        result = {}
        for line in data.splitlines():
            if line.startswith("{"):
                try:
                    result = json.loads(line)
                except ValueError:
                    pass
        # SDE 9.58 may crash during shutdown. Verify the completed job and decode both streams.
        if not (
            result.get("ok") and result.get("completed") == 1 and target.is_file()
        ) or proc.returncode not in (0, 3221225477, -1073741819):
            raise RuntimeError(f"VE/SDE {proc.returncode}: {data[-850:]}")
        w, h, n, t, a = check(src)
        W, H, N, T, A = check(target)
        if not (
            N == n > 0
            and (not self.rtx or (W, H) == (2 * w, 2 * h))
            and W >= w
            and H >= h
            and abs(T - t) < 0.06
            and abs(A - a) < 0.08
            and (a == 0 or A > 0)
            and abs(W / H - w / h) < 0.015
        ):
            raise RuntimeError(
                f"Confira o arquivo {target}: {n} -> {N} quadros, {t} -> {T}s, audio {a} -> {A}s"
            )
        msg = f"{N} frames | {W}x{H} | {time.monotonic() - start:.1f}s | SDE {proc.returncode}"
        if proc.returncode:
            logging.getLogger(__name__).warning(
                "VE concluido e verificado, mas houve falha ao encerrar o SDE. %s", msg
            )
        return InputImpl.VideoFromFile(str(target)), msg


class RTXVideo(VE9):
    rtx = True
    modes: ClassVar[list[str]] = ["4 - Ultra", "3 - High", "2 - Medium", "1 - Low"]


NODE_CLASS_MAPPINGS = {
    "VisualEnhancerSDE958": VE9,
    "RTXVideoSDE958": RTXVideo,
    "VE958WinkyVideo": Video,
}
NODE_DISPLAY_NAME_MAPPINGS = {
    "VisualEnhancerSDE958": "DLSS Super Resolution | Video - SDE 9.58",
    "RTXVideoSDE958": "RTX Video 2x | Video - SDE 9.58",
    "VE958WinkyVideo": "Winky Video | VE 1.1",
}
