from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1)


class CitationModel(BaseModel):
    document_name: str
    sheet_name: str | None = None
    paragraph_number: int | None = None
    score: float


class ChatResponse(BaseModel):
    reply: str
    citations: list[CitationModel]
    retrieval_ms: int
    generation_ms: int
    query: str


class UploadResult(BaseModel):
    filename: str
    status: str
    chunks: int | None = None
    error: str | None = None


class UploadResponse(BaseModel):
    uploaded: list[UploadResult]


class IndexResponse(BaseModel):
    indexed: list[UploadResult]
    total_chunks: int


class DocumentInfo(BaseModel):
    name: str
    chunks: int


class DocumentsResponse(BaseModel):
    documents: list[DocumentInfo]


class StatusResponse(BaseModel):
    status: str
    documents_on_disk: int
    indexed_documents: int
    total_chunks: int
    embedding_model: str
    llm_model: str
    gemini_configured: bool
    vector_db: str
