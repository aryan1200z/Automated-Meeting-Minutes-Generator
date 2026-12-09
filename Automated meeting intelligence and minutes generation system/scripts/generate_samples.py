"""
Generates synthetic sample WAV audio files into the data/audio directory
for testing the transcription and audio playback pipelines.
"""

import wave
import math
import struct
import os
import sys
from pathlib import Path

# Ensure app is discoverable if run directly
CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.config.settings import AUDIO_DIR


def create_sample_wav(filepath: str, duration_sec: int = 5):
    """
    Creates a valid standard PCM WAV file (synthetic beep tone)
    so the audio directory has sample audio files ready to test immediately.
    """
    sample_rate = 16000  # 16kHz typical for Whisper
    num_samples = duration_sec * sample_rate
    num_channels = 1
    sampwidth = 2

    with wave.open(str(filepath), "w") as wav_file:
        wav_file.setparams((num_channels, sampwidth, sample_rate, num_samples, "NONE", "not compressed"))

        # Frequency chords resembling speech cadence intervals
        for i in range(num_samples):
            # 440 Hz modulated tone
            value = int(10000.0 * math.sin(2.0 * math.pi * 440.0 * (i / sample_rate)))
            data = struct.pack("<h", value)
            wav_file.writeframes(data)


def main():
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    sample1 = AUDIO_DIR / "EarningsCall_Sample.wav"
    sample2 = AUDIO_DIR / "Project_Sync_Meeting.wav"

    create_sample_wav(str(sample1), duration_sec=4)
    create_sample_wav(str(sample2), duration_sec=5)
    print(f"Sample audio files generated successfully in {AUDIO_DIR}!")


if __name__ == "__main__":
    main()
