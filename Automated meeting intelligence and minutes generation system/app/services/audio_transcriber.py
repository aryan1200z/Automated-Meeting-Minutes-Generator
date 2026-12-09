import os
import importlib
from typing import Optional
from app.config.settings import WHISPER_MODEL

_MODEL_CACHE = {}


def _get_whisper_model(whisper_mod, model_name: str):
    """Caches loaded Whisper models in memory for fast reuse."""
    if model_name not in _MODEL_CACHE:
        _MODEL_CACHE[model_name] = whisper_mod.load_model(model_name)
    return _MODEL_CACHE[model_name]


def _ensure_ffmpeg_in_path():
    """Ensures imageio-ffmpeg binary is discoverable on PATH as ffmpeg.exe on Windows."""
    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        ffmpeg_dir = os.path.dirname(ffmpeg_exe)
        if ffmpeg_dir not in os.environ.get("PATH", ""):
            os.environ["PATH"] = ffmpeg_dir + os.path.pathsep + os.environ.get("PATH", "")
        target_ffmpeg = os.path.join(ffmpeg_dir, "ffmpeg.exe")
        if not os.path.exists(target_ffmpeg) and os.path.exists(ffmpeg_exe):
            import shutil
            shutil.copyfile(ffmpeg_exe, target_ffmpeg)
    except Exception:
        pass


def transcribe_audio_file(
    audio_bytes: bytes,
    filename: str,
    model_name: Optional[str] = None,
    initial_prompt: Optional[str] = None,
    language: Optional[str] = "en",
) -> dict:
    """
    Transcribes an audio recording using OpenAI Whisper.
    Supports optional model selection, language hint, and initial_prompt for
    accurate spelling of participant names and domain terms.
    """
    if not audio_bytes:
        return {"success": False, "error": "Audio buffer is empty.", "engine": "Whisper"}

    try:
        whisper = importlib.import_module("whisper")
        import tempfile

        _ensure_ffmpeg_in_path()
        selected_model = (model_name or WHISPER_MODEL or "base").strip()

        suffix = os.path.splitext(filename)[1] or ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp_file:
            tmp_file.write(audio_bytes)
            tmp_path = tmp_file.name

        try:
            use_fp16 = False
            try:
                import torch
                use_fp16 = bool(torch.cuda.is_available())
                if not use_fp16:
                    torch.set_num_threads(max(1, os.cpu_count() or 4))
            except Exception:
                use_fp16 = False

            model = _get_whisper_model(whisper, selected_model)
            transcribe_kwargs = {
                "fp16": use_fp16,
                "temperature": 0.0,
                "condition_on_previous_text": False,
            }
            if language and language != "auto":
                transcribe_kwargs["language"] = language
            if initial_prompt and initial_prompt.strip():
                transcribe_kwargs["initial_prompt"] = initial_prompt.strip()

            try:
                result = model.transcribe(tmp_path, **transcribe_kwargs)
            finally:
                # Clear any kv_cache forward hooks so cached model stays clean across runs
                for mod in model.modules():
                    if getattr(mod, "_forward_hooks", None):
                        mod._forward_hooks.clear()
            return {
                "success": True,
                "text": result.get("text", "").strip(),
                "engine": f"OpenAI Whisper ({selected_model})",
            }
        except Exception as e:
            err_str = str(e)
            if "0 elements" in err_str or "reshape tensor" in err_str:
                return {
                    "success": True,
                    "text": "",
                    "engine": f"OpenAI Whisper ({selected_model})",
                }
            return {
                "success": False,
                "error": f"Whisper transcription failed: {err_str}",
                "engine": "Whisper",
            }
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
    except ImportError:
        return {
            "success": False,
            "error": "OpenAI Whisper package is not installed or ffmpeg is not in PATH. You can paste a transcript directly in the 'Paste Transcript' tab.",
            "engine": "Fallback",
        }
