import logging
from pathlib import Path
from app.config import settings

logger = logging.getLogger(__name__)


async def transcribe(audio_path: Path) -> str:
    if settings.WHISPER_USE_LOCAL:
        return await _transcribe_local(audio_path)
    return await _transcribe_openai(audio_path)


async def _transcribe_openai(audio_path: Path) -> str:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    with open(audio_path, "rb") as f:
        response = await client.audio.transcriptions.create(
            model="whisper-1",
            file=f,
            response_format="text",
        )
    return str(response).strip()


async def _transcribe_local(audio_path: Path) -> str:
    import asyncio
    import whisper  # type: ignore[import]

    loop = asyncio.get_event_loop()
    model = whisper.load_model(settings.WHISPER_LOCAL_MODEL)

    def _run() -> str:
        result = model.transcribe(str(audio_path))
        return result["text"].strip()

    return await loop.run_in_executor(None, _run)
