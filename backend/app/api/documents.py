from fastapi import APIRouter, UploadFile, File

router = APIRouter()


@router.get("/documents")
def list_documents() -> dict:
    return {
        "documents": [
            {"id": "1", "name": "academic-handbook-2024.docx", "chunks": 214, "status": "indexed"},
            {"id": "2", "name": "exam-schedule-spring.xlsx", "chunks": 42, "status": "indexed"},
            {"id": "3", "name": "fee-structure-2024-25.docx", "chunks": 87, "status": "indexed"},
        ]
    }


@router.post("/upload")
async def upload(file: UploadFile = File(...)) -> dict:
    # Phase 2: persist file, chunk, embed, index.
    return {
        "id": "new-doc",
        "name": file.filename,
        "status": "queued",
        "message": "Upload accepted. Indexing not yet implemented.",
    }
