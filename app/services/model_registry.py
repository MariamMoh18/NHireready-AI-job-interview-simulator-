from functools import lru_cache


@lru_cache(maxsize=1)
def get_stt_service():
    """Shared Whisper instance for answer and chunk ingestion flows."""
    from app.services.audio.STT import STTService
    return STTService(model_size="small", device="cpu", compute_type="int8")


@lru_cache(maxsize=1)
def get_video_processor():
    """Shared video pipeline instance to avoid reloading AI models per request.

    Returns None if the CV dependencies (opencv, mediapipe, torch, etc.) are
    not installed — callers must handle None gracefully.
    """
    try:
        from app.services.video_pipeline import VideoProcessor
        return VideoProcessor()
    except ImportError:
        return None

