import os
from typing import Any, Dict, Optional
from moderation_core.schemas import ContentPayload


class SpeechToTextService:
    """Xử lý phiên âm lời thoại audio sang văn bản và đo chất lượng nhận diện (WER)."""

    def __init__(self, mode: str = "api", model_size: str = "base"):
        self.mode = mode
        self.model_size = model_size
        self._local_model = None

        if self.mode == "local":
            try:
                from faster_whisper import WhisperModel
                self._local_model = WhisperModel(self.model_size, device="auto", compute_type="int8")
            except ImportError as exc:
                raise ImportError("Cần cài đặt faster-whisper: pip install faster-whisper") from exc

    def transcribe(self, audio_path: str, language: str = "vi") -> str:
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Không tìm thấy file audio: {audio_path}")

        if self.mode == "local":
            segments, _ = self._local_model.transcribe(audio_path, language=language)
            return " ".join(segment.text.strip() for segment in segments).strip()

        from openai import OpenAI
        client = OpenAI()
        with open(audio_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                language=language,
            )
        return transcript.text.strip()

    def transcribe_to_payload(
        self,
        audio_path: str,
        context_type: str = "ad_voiceover",
        language: str = "vi",
        metadata: Optional[Dict[str, Any]] = None,
    ) -> ContentPayload:
        text = self.transcribe(audio_path=audio_path, language=language)
        meta = dict(metadata or {})
        meta.update({"source_audio": os.path.basename(audio_path), "stt_mode": self.mode})
        return ContentPayload(text=text, context_type=context_type, metadata=meta)

    @staticmethod
    def compute_wer(reference_text: str, hypothesis_text: str) -> float:
        """Tính tỷ lệ lỗi từ (Word Error Rate) bằng thư viện jiwer."""
        from jiwer import wer
        return round(float(wer(reference_text.lower().strip(), hypothesis_text.lower().strip())), 4)