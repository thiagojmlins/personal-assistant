import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.dependencies import require_api_key
from app.models.note import VoiceNote
from app.schemas.note import NoteRead, NoteList
from app.services.whisper_service import transcribe

router = APIRouter(prefix="/notes", tags=["notes"], dependencies=[Depends(require_api_key)])

_UPLOAD_DIR = Path("uploads")
_ALLOWED_AUDIO = {".wav", ".mp3", ".m4a", ".ogg", ".webm", ".flac"}


@router.post("/upload", response_model=NoteRead, status_code=201)
async def upload_voice_note(
    audio: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> NoteRead:
    suffix = Path(audio.filename or "audio.wav").suffix.lower()
    if suffix not in _ALLOWED_AUDIO:
        raise HTTPException(status_code=400, detail=f"Unsupported audio format: {suffix}")

    _UPLOAD_DIR.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=_UPLOAD_DIR, suffix=suffix, delete=False) as tmp:
        tmp_path = Path(tmp.name)
        content = await audio.read()
        tmp.write(content)

    try:
        transcript = await transcribe(tmp_path)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Transcription error: {exc}")
    finally:
        if tmp_path.exists():
            os.unlink(tmp_path)

    note = VoiceNote(
        transcript=transcript,
        original_filename=audio.filename or "audio",
    )
    db.add(note)
    await db.commit()
    await db.refresh(note)
    return NoteRead.model_validate(note)


@router.get("", response_model=NoteList)
async def list_notes(db: AsyncSession = Depends(get_db)) -> NoteList:
    count = await db.scalar(select(func.count()).select_from(VoiceNote))
    result = await db.execute(select(VoiceNote).order_by(VoiceNote.created_at.desc()))
    notes = result.scalars().all()
    return NoteList(notes=[NoteRead.model_validate(n) for n in notes], total=count or 0)


@router.get("/{note_id}", response_model=NoteRead)
async def get_note(note_id: int, db: AsyncSession = Depends(get_db)) -> NoteRead:
    note = await db.get(VoiceNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return NoteRead.model_validate(note)


@router.delete("/{note_id}", status_code=204)
async def delete_note(note_id: int, db: AsyncSession = Depends(get_db)) -> None:
    note = await db.get(VoiceNote, note_id)
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    await db.delete(note)
    await db.commit()
