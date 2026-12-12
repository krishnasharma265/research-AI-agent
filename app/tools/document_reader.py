import asyncio
from pathlib import Path
from docling.document_converter import DocumentConverter


MAX_FILE_BYTES = 20 * 1024 * 1024
MAX_DOCUMENT_PAGES = 50
MAX_DOCUMENT_CHARS = 50000


def _convert(file_path: str, upload_root: str) -> dict:
    path = Path(file_path).resolve()
    if not path.is_relative_to(Path(upload_root).resolve()) or not path.is_file():
        raise ValueError('Expected an existing file inside upload_root')
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError('File exceeds 20 MB')
    result = DocumentConverter().convert(path, max_num_pages=MAX_DOCUMENT_PAGES, max_file_size=MAX_FILE_BYTES)
    return {'success': True, 'filename': path.name, 'content': result.document.export_to_markdown()[:MAX_DOCUMENT_CHARS]}


async def read_document(file_path: str, upload_root: str = 'uploads') -> dict:
    try:
        return await asyncio.to_thread(_convert, file_path, upload_root)
    except Exception as exc:
        return {'success': False, 'error': str(exc)}
