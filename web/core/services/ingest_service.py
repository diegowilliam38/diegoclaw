"""Document ingestion service for `.txt`, `.pdf`, and `.docx` into ChromaDB."""
import hashlib
import os
from pathlib import Path
from typing import Any

from django.conf import settings
from django.utils.text import get_valid_filename
from docx import Document as DocxDocument
from langchain_text_splitters import RecursiveCharacterTextSplitter
from openai import OpenAI
from pypdf import PdfReader

from .rag_service import get_chroma_collection


SUPPORTED_EXTENSIONS = {'.txt', '.pdf', '.docx'}


def _extract_text(file_path: Path) -> str:
    ext = file_path.suffix.lower()
    if ext == '.txt':
        return file_path.read_text(encoding='utf-8', errors='replace')
    if ext == '.pdf':
        reader = PdfReader(str(file_path))
        return '\n'.join(page.extract_text() or '' for page in reader.pages)
    if ext == '.docx':
        doc = DocxDocument(str(file_path))
        return '\n'.join(p.text for p in doc.paragraphs)
    raise ValueError(f'Extensão não suportada: {ext}')


def ingest_uploaded_file(uploaded_file: Any) -> dict[str, Any]:
    """Save uploaded document to `knowledge/` and index chunks in ChromaDB."""
    safe_name = get_valid_filename(uploaded_file.name)
    ext = Path(safe_name).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError('Formato inválido. Envie apenas .pdf, .txt ou .docx.')

    knowledge_dir = settings.DIEGOCLAW_ROOT / 'knowledge'
    knowledge_dir.mkdir(parents=True, exist_ok=True)
    target_path = knowledge_dir / safe_name

    with open(target_path, 'wb') as dest:
        for chunk in uploaded_file.chunks():
            dest.write(chunk)

    raw_text = _extract_text(target_path).strip()
    if not raw_text:
        raise ValueError('Nenhum texto extraído do documento enviado.')

    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
    chunks = splitter.split_text(raw_text)

    api_key = os.environ.get('OPENAI_API_KEY')
    collection, mode = get_chroma_collection()
    if not api_key or collection is None:
        raise RuntimeError('ChromaDB offline ou OPENAI_API_KEY ausente para gerar embeddings.')

    client = OpenAI(api_key=api_key)
    batch_size = 50
    indexed = 0
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        emb_resp = client.embeddings.create(model='text-embedding-3-small', input=batch)
        embeddings = [item.embedding for item in emb_resp.data]
        ids = [
            hashlib.md5(f'{safe_name}:{start + i}'.encode('utf-8')).hexdigest()
            for i in range(len(batch))
        ]
        metadatas = [{'source': safe_name, 'chunk': start + i} for i in range(len(batch))]
        collection.upsert(ids=ids, documents=batch, embeddings=embeddings, metadatas=metadatas)
        indexed += len(batch)

    return {'filename': safe_name, 'chunks_indexed': indexed, 'chroma_mode': mode}
