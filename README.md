# ComfyUI Visual Enhancer AVX2 Emulator

[Guia em português](README.pt-BR.md) · [Example workflow](workflow.json)

An experimental Windows node for **DLSS Super Resolution on local MP4 files**. It starts Visual Enhancer through Intel Software Development Emulator (SDE) using the Haswell profile. Only the external job runs under emulation. ComfyUI runs normally.

**Expect slow processing.** On a Core i7-2600K and RTX 3070 Ti 8 GB, one Quality run took about 110 seconds for 25 frames. The 448 × 256 source became a 672 × 384 H.264 MP4 with 25 frames and AAC audio. This is a single short test with Visual Enhancer 30.0 and Intel SDE 9.58. Long videos, other hardware and other modes remain unverified.

## Version 1.1 · Choose a workflow

Search for **RTX Video 2x | Video - SDE 9.58**. Connect Load Video directly to it. Use the video output for Winky or Save Video.

| File | Video pipeline | Extra downloads |
| --- | --- | --- |
| [workflow.json](workflow.json) | Original DLSS Super Resolution | None beyond the base installation |
| [workflow-rtx.json](workflow-rtx.json) | RTX Video Super Resolution 2×, Ultra by default | None beyond the base installation |
| [workflow-rtx-winky.json](workflow-rtx-winky.json) | RTX 2× → Winky Fast 1.5× → MP4, 3× total | WinkyNet and Fast weights |

**Upgrading from 1.0?** Update the entire repository in the same custom_nodes folder and restart ComfyUI. The original DLSS node ID is unchanged. Avoid installing two copies of the same node. Replace the placeholder input.mp4 in Load Video with your own file.

Both SDE nodes start the emulator directly. If you get an AVX2 error on **VE_Connection**, open one of the workflows above. That separate connector launches the original executable directly. Changing its GPU selection will not enable emulation.

### Optional Winky setup

The video adapter is included. From [WinkyUpscaler 2 by Luca Castelli](https://github.com/zyromay/WinkyUpscaler-2), copy **winkynet.py** beside this project's `__init__.py` and place **WinkyUpscaler2-Fast_x4.safetensors** in a **weights** subfolder. Verify the weights against the project's [SHA256SUMS](https://github.com/zyromay/WinkyUpscaler-2/blob/main/weights/SHA256SUMS.txt). For Detailed mode also download **WinkyUpscaler2-Detailed_x4.safetensors**. Keep the upstream license and notices. Restart ComfyUI.

Winky uses PyTorch, safetensors and PyAV with libx264 and add_stream_from_template support (tested with PyAV 19). Use standard constant-frame-rate SDR MP4 clips with AAC audio. Winky processes frames independently, remuxes the first audio track and uses the average frame rate. Motion can flicker. Variable frame rates, HDR and rotation metadata may not survive. The model computes 4× internally even at 1.5×. Reduce tile size if GPU memory runs low.

**Test clip** · 96 frames at 24 fps, 4 seconds of audio. RTX Ultra enlarged 256 × 448 to 512 × 896 in 53.6 seconds on the test PC. Winky Fast then produced 768 × 1344 with 96 frames and 4 seconds of audio. The 53.6 seconds cover only the RTX stage. The SDE shutdown issue described below also occurred with RTX.

## Install on Windows x64

1. Start with working ComfyUI, PyAV (Python package `av`), an NVIDIA RTX GPU and a compatible NVIDIA driver. The test used ComfyUI 0.50.0. On CPUs with AVX2, prefer the [native integration](https://github.com/Merserk/ComfyUI-Visual-Enhancer).
2. Download [Visual Enhancer 30.0](https://github.com/Merserk/dlss5-visual-enhancer/releases/tag/v30.0) and [Intel SDE 9.58 for Windows](https://www.intel.com/content/www/us/en/download/684897/859732/intel-software-development-emulator.html) from their publishers. Review their terms and verify the downloads. Keep each extracted distribution intact. The node expects these exact locations.

~~~text
%LOCALAPPDATA%\Programs\Visual Enhancer\VE_CLI.exe
%LOCALAPPDATA%\Programs\Intel-SDE-9.58-VE\sde.exe
~~~

3. Open PowerShell in your ComfyUI installation directory and run the following command. Alternatively, extract this repository into a single folder under custom_nodes with `__init__.py` directly inside it.

~~~powershell
git clone https://github.com/marcosrodriguesdesigner/ComfyUI-Visual-Enhancer-AVX2-Emulator.git custom_nodes/ComfyUI-Visual-Enhancer-AVX2-Emulator
~~~

4. Restart ComfyUI. Drag **workflow.json** onto the canvas. Select your own local MP4 in **Load Video** to replace the input.mp4 placeholder. Start with a one-second clip.

## Run

Connect **Load Video → DLSS Super Resolution | Video - SDE 9.58 → Save Video**. Choose **quality**, **balanced** or **performance**. The second output, **relatorio**, reports frame count, resolution, elapsed time and process exit code. Attach a text preview node to read it.

Save generated clips to disk first. This node needs a file-backed VIDEO input. It writes a temporary MP4 and log in the ComfyUI temp directory. Logs may contain local paths. Remove personal information before sharing them.

## Known issues

- **CUDA error 208** occurred with Intel SDE 10.17 on the test machine. Version 9.58 worked there. Other drivers may behave differently.
- **Exit code 3221225477 (0xC0000005)** occurred after the CLI reported a completed export. This is an unresolved access violation. The node logs a warning and accepts this code only after the CLI reports one successful job and the output passes verification. Other nonzero codes fail.
- Verification decodes both files, compares frame counts, dimensions, aspect ratio and duration, and checks the first audio track when present. It cannot guarantee visual quality or perfect synchronization. Review the result before deleting the source.
- To uninstall, close ComfyUI and remove this custom node folder. The external tools are independent.

This independent project includes the adapter and workflow only. Intel SDE, Visual Enhancer and NVIDIA components remain subject to their publishers' terms.

