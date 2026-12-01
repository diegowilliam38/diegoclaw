"""Bidirectional voice service: Whisper STT + Edge-TTS (with OpenAI TTS fallback)."""
import asyncio
import os
import tempfile
from pathlib import Path
from typing import BinaryIO

import edge_tts
from openai import OpenAI


DEFAULT_VOICE = 'pt-BR-FranciscaNeural'


def transcribe_audio(file_obj: BinaryIO, filename: str = 'audio.webm') -> str:
    """Transcribe uploaded audio using OpenAI Whisper-1."""
    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        raise RuntimeError('OPENAI_API_KEY não configurada para transcrição (Whisper).')

    suffix = Path(filename).suffix or '.webm'
    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            for chunk in iter(lambda: file_obj.read(65536), b''):
                tmp.write(chunk)
            tmp_path = tmp.name

        client = OpenAI(api_key=api_key)
        with open(tmp_path, 'rb') as audio_file:
            transcript = client.audio.transcriptions.create(
                model='whisper-1',
                file=audio_file,
                language='pt',
            )
        return transcript.text.strip()
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


async def _edge_tts_bytes(text: str, voice: str = DEFAULT_VOICE) -> bytes:
    communicate = edge_tts.Communicate(text, voice)
    chunks: list[bytes] = []
    async for item in communicate.stream():
        if item.get('type') == 'audio':
            chunks.append(item['data'])
    return b''.join(chunks)


def synthesize_speech(text: str, voice: str = DEFAULT_VOICE) -> bytes:
    """Synthesize Portuguese speech to MP3 bytes via Edge-TTS, with OpenAI TTS fallback."""
    clean_text = text.strip()[:3500]
    if not clean_text:
        return b''

    try:
        audio_bytes = asyncio.run(_edge_tts_bytes(clean_text, voice=voice))
        if audio_bytes:
            return audio_bytes
    except Exception:
        pass

    api_key = os.environ.get('OPENAI_API_KEY')
    if not api_key:
        raise RuntimeError('Falha no Edge-TTS e OPENAI_API_KEY não configurada para fallback.')

    client = OpenAI(api_key=api_key)
    response = client.audio.speech.create(
        model='tts-1',
        voice='nova',
        input=clean_text,
    )
    return response.read()
