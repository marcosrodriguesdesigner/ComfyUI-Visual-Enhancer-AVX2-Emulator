"""Local ComfyUI adapter for WinkyUpscaler 2 by Luca Castelli (Apache-2.0)."""

import uuid
from pathlib import Path

import torch
import torch.nn.functional as F
from safetensors.torch import load_file


def load(model):
    if model not in ("Fast", "Detailed"):
        raise ValueError(model)
    if (
        not (
            Path(__file__).parent / "weights" / f"WinkyUpscaler2-{model}_x4.safetensors"
        ).is_file()
        or not (Path(__file__).parent / "winkynet.py").is_file()
    ):
        raise FileNotFoundError(
            "Install winkynet.py and the selected Winky weights as shown in README.md."
        )
    import comfy.model_management as mm

    from .winkynet import WinkyNet

    device = mm.get_torch_device()
    args = (
        {"dim": 128, "blocks": 7, "detail": 32, "pre": 0, "post": 1, "fine": (16, 8)}
        if model == "Fast"
        else {"dim": 192, "blocks": 20, "detail": 64, "fine": (32, 16)}
    )
    net = WinkyNet(**args).fuse()
    net.load_state_dict(
        load_file(
            str(
                Path(__file__).parent
                / "weights"
                / f"WinkyUpscaler2-{model}_x4.safetensors"
            )
        )
    )
    return net.eval().to(
        device=device, dtype=torch.float16 if device.type == "cuda" else torch.float32
    )


def frame(net, img, tile, scale):
    import comfy.model_management as mm

    h, w = img.shape[:2]
    out = torch.empty((h * 4, w * 4, 3), dtype=torch.float32, device="cpu")
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            mm.throw_exception_if_processing_interrupted()
            a, b = max(0, y - 48), max(0, x - 48)
            patch = (
                img[a : y + tile + 48, b : x + tile + 48, :3]
                .permute(2, 0, 1)[None]
                .to(next(net.parameters()))
            )
            v = net(patch)[0].permute(1, 2, 0)
            i, j = 4 * (y - a), 4 * (x - b)
            out[y * 4 : (y + tile) * 4, x * 4 : (x + tile) * 4] = (
                v[i : i + tile * 4, j : j + tile * 4].clamp(0, 1).cpu()
            )
    if scale != 4:
        size = [max(2, round(n * scale / 2) * 2) for n in (h, w)]
        out = (
            F.interpolate(
                out.permute(2, 0, 1)[None],
                size,
                mode="bicubic",
                align_corners=False,
                antialias=True,
            )[0]
            .permute(1, 2, 0)
            .clamp_(0, 1)
        )
    return out


class Video:
    CATEGORY = "Visual Enhancer"
    FUNCTION = "run"
    RETURN_TYPES = ("VIDEO",)

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "video": ("VIDEO",),
                "model": (["Fast", "Detailed"],),
                "tile": ("INT", {"default": 256, "min": 64, "max": 512, "step": 32}),
                "scale": (["1.5", "2", "4"],),
            }
        }

    @torch.inference_mode()
    def run(self, video, model, tile, scale):
        import av
        import folder_paths
        from comfy.utils import ProgressBar
        from comfy_api.latest import InputImpl

        path = video.get_stream_source()
        if isinstance(path, (tuple, list)):
            path = path[0]
        if not isinstance(path, (str, Path)) or not Path(path).is_file():
            raise ValueError("Use Load Video com um MP4 salvo.")
        dest = Path(folder_paths.get_temp_directory()) / (
            "Winky_" + uuid.uuid4().hex + ".mp4"
        )
        net = load(model)
        try:
            with av.open(str(path)) as src, av.open(str(dest), "w") as dst:
                s = src.streams.video[0]
                v = dst.add_stream("libx264", rate=s.average_rate or 24)
                v.width, v.height = [
                    max(2, round(n * float(scale) / 2) * 2) for n in (s.width, s.height)
                ]
                v.pix_fmt = "yuv420p"
                v.options = {"crf": "15", "preset": "veryfast"}
                audio = src.streams.audio[0] if src.streams.audio else None
                if audio is not None:
                    ao = dst.add_stream_from_template(audio)
                bar = ProgressBar(s.frames or 1)
                count = 0
                for p in src.demux():
                    if p.stream == s:
                        for f in p.decode():
                            img = (
                                torch.from_numpy(f.to_ndarray(format="rgb24")).float()
                                / 255
                            )
                            y = frame(net, img, tile, float(scale))
                            vf = av.VideoFrame.from_ndarray(
                                (y * 255).round().byte().contiguous().numpy(),
                                format="rgb24",
                            )
                            vf.pts = count
                            for packet in v.encode(vf):
                                dst.mux(packet)
                            count += 1
                            bar.update(1)
                    elif audio is not None and p.stream == audio and p.dts is not None:
                        p.stream = ao
                        dst.mux(p)
                for packet in v.encode():
                    dst.mux(packet)
            return (InputImpl.VideoFromFile(str(dest)),)
        except BaseException:
            dest.unlink(missing_ok=True)
            raise
