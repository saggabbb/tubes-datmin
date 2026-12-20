"""Pydantic request and response schemas for the IR backend REST API."""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., description="Query pencarian berbahasa Indonesia")
    folder: str = Field(default="documents", description="Folder korpus pencarian")
    k1: float = Field(default=1.5, ge=0.0, le=10.0, description="Parameter saturasi term BM25")
    b: float = Field(default=0.75, ge=0.0, le=1.0, description="Parameter normalisasi panjang BM25")
    top_n: int = Field(default=10, ge=1, le=500, description="Jumlah dokumen peringkat teratas")


class EvaluateRequest(BaseModel):
    query: str = Field(..., description="Query pencarian yang dievaluasi")
    folder: str = Field(default="documents", description="Folder korpus pencarian")
    k1: float = Field(default=1.5, ge=0.0, le=10.0)
    b: float = Field(default=0.75, ge=0.0, le=1.0)
    top_n: int = Field(default=10, ge=1, le=500)
    relevant_docs: List[str] = Field(
        default_factory=list,
        description="Daftar nama file dokumen ground truth relevan",
    )
    positive_only: bool = Field(
        default=True,
        description="Jika True, hanya dokumen Top-N dengan skor > 0 yang dihitung sebagai retrieved",
    )


class HealthResponse(BaseModel):
    status: str
    sastrawi_version: str
    config_hash: str
    index_version: str


class CorpusFileItem(BaseModel):
    filename: str
    ext: str
    size: int
    mtime: float
    token_count: Optional[int] = None
    failed: bool = False
    error: Optional[str] = None


class CorpusResponse(BaseModel):
    folder_path: str
    rebuilt: bool
    status_message: str
    version: str
    built_at: str
    config_hash: str
    total_docs: int
    avgdl: float
    files: List[CorpusFileItem]
    ignored_files: List[str]
    failed_files: Dict[str, str]
