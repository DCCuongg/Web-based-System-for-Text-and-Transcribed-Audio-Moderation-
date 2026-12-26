import os
import threading
from typing import Any, Dict, Optional, Tuple

from moderation_core.schemas import ContentPayload

_MODEL_CACHE: Dict[Tuple[str, str, str], Any] = {}
_MODEL_LOCK = threading.Lock()


class SpeechToTextService:
    """Xử lý phiên âm lời thoại audio sang văn bản và đo chất lượng nhận diện (WER)."""

    def __init__(
        self,
        mode: str = "local",
        model_size: str = "base",
        device: str = "cpu",
        compute_type: str = "int8",
        cpu_threads: int = 0,
        beam_size: int = 1,
        vad_filter: bool = True,
    ):
        self.mode = mode.lower().strip()
        self.model_size = model_size
        self.device = device
        self.compute_type = compute_type
        self.cpu_threads = cpu_threads
        self.beam_size = beam_size
        self.vad_filter = vad_filter
        self._local_model = None

    def _get_local_model(self):
        if self._local_model is not None:
            return self._local_model

        cache_key = (self.model_size, self.device, self.compute_type)
        with _MODEL_LOCK:
            if cache_key not in _MODEL_CACHE:
                try:
                    from faster_whisper import WhisperModel
                except ImportError as exc:
                    raise ImportError(
                        "Cần cài đặt faster-whisper: pip install 'faster-whisper>=0.10.0'"
                    ) from exc

                _MODEL_CACHE[cache_key] = WhisperModel(
                    self.model_size,
                    device=self.device,
                    compute_type=self.compute_type,
                    cpu_threads=self.cpu_threads,
                )
            self._local_model = _MODEL_CACHE[cache_key]
        return self._local_model

    def transcribe(self, audio_path: str, language: str = "vi") -> str:
        if not os.path.exists(audio_path):
            raise FileNotFoundError(f"Không tìm thấy file audio: {audio_path}")

        if self.mode == "local":
            model = self._get_local_model()
            segments, _ = model.transcribe(
                audio_path,
                language=language,
                beam_size=self.beam_size,
                vad_filter=self.vad_filter,
                vad_parameters={"min_silence_duration_ms": 500} if self.vad_filter else None,
            )
            return " ".join(
                segment.text.strip() for segment in segments if segment.text.strip()
            ).strip()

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
        meta.update(
            {
                "source_audio": os.path.basename(audio_path),
                "stt_mode": self.mode,
                "stt_model_size": self.model_size,
            }
        )
        return ContentPayload(text=text, context_type=context_type, metadata=meta)

    @staticmethod
    def compute_wer(reference_text: str, hypothesis_text: str) -> float:
        """Tính tỷ lệ lỗi từ (Word Error Rate) bằng thư viện jiwer."""
        from jiwer import wer

        return round(
            float(wer(reference_text.lower().strip(), hypothesis_text.lower().strip())),
            4,
        )
