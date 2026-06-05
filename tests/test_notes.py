import io
import pytest
from unittest.mock import AsyncMock, patch
from httpx import AsyncClient
from tests.conftest import AUTH


@pytest.mark.asyncio
async def test_list_notes_empty(client: AsyncClient):
    r = await client.get("/notes", headers=AUTH)
    assert r.status_code == 200
    body = r.json()
    assert "notes" in body
    assert "total" in body


@pytest.mark.asyncio
async def test_upload_note_and_retrieve(client: AsyncClient):
    fake_transcript = "Remember to buy milk."
    with patch(
        "app.routers.notes.transcribe",
        new=AsyncMock(return_value=fake_transcript),
    ):
        audio = io.BytesIO(b"RIFF....fake-wav-data")
        r = await client.post(
            "/notes/upload",
            files={"audio": ("test.wav", audio, "audio/wav")},
            headers=AUTH,
        )
    assert r.status_code == 201
    body = r.json()
    assert body["transcript"] == fake_transcript
    note_id = body["id"]

    r2 = await client.get(f"/notes/{note_id}", headers=AUTH)
    assert r2.status_code == 200
    assert r2.json()["transcript"] == fake_transcript


@pytest.mark.asyncio
async def test_delete_note(client: AsyncClient):
    fake_transcript = "Delete me."
    with patch(
        "app.routers.notes.transcribe",
        new=AsyncMock(return_value=fake_transcript),
    ):
        audio = io.BytesIO(b"fake-audio")
        r = await client.post(
            "/notes/upload",
            files={"audio": ("delete.wav", audio, "audio/wav")},
            headers=AUTH,
        )
    note_id = r.json()["id"]

    r2 = await client.delete(f"/notes/{note_id}", headers=AUTH)
    assert r2.status_code == 204

    r3 = await client.get(f"/notes/{note_id}", headers=AUTH)
    assert r3.status_code == 404


@pytest.mark.asyncio
async def test_upload_unsupported_format(client: AsyncClient):
    audio = io.BytesIO(b"fake-data")
    r = await client.post(
        "/notes/upload",
        files={"audio": ("note.txt", audio, "text/plain")},
        headers=AUTH,
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_note_not_found(client: AsyncClient):
    r = await client.get("/notes/99999", headers=AUTH)
    assert r.status_code == 404
