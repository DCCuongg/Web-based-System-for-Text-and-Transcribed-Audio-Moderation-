import os
from typing import Optional


class SpeechToTextService:
    """Xử lý phiên âm lời thoại audio sang văn bản phục vụ phân tích vi phạm."""

    def __init__(self, mode: str = "api", model_size: str = "base"):
        self.mode = mode
        self.model_size = model_size
        self._local_model = None

        if self.mode == "local":
            try:
                from faster_whisper import WhisperModel
                # Tối ưu chạy trên CPU/CUDA
                self._local_model = WhisperModel(self.model_size, device="auto", compute_type="int8")
            except ImportError:
                raise ImportError("Cần cài đặt faster-whisper: pip install faster-whisper")

    def transcribe(self, audio_path: str, language: str = "vi") -> str:
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Không tìm thấy file audio: {audio_path}")

        if self.mode == "local":
            segments, _ = self._local_model.transcribe(audio_path, language=language)
            return " ".join([segment.text.strip() for segment in segments])
        else:
            from openai import OpenAI
            client = OpenAI()
            with open(audio_path, "rb") as audio_file:
                transcript = client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file,
                    language=language
                )
            return transcript.text