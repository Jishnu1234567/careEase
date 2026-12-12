from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.v1.endpoints.auth import get_current_user
from app.database.connection import get_db
from app.models.user import User
from app.schemas.assistant_schema import (
    AssistantQuestion,
    AssistantResponse,
    KnowledgeChunkResponse,
    KnowledgeIngestRequest,
    KnowledgeStatusUpdate,
    SymptomCheckRequest,
    SymptomCheckResponse,
)
from app.services.assistant_service import answer_hospital_question, check_symptoms
from app.services.gemini_service import GeminiServiceError
from app.services.knowledge_service import (
    create_knowledge_chunks,
    list_knowledge_chunks,
    update_knowledge_chunk_status,
)


router = APIRouter(prefix="/assistant", tags=["AI Patient Assistant"])


def require_admin(current_user: User = Depends(get_current_user)):
    if current_user.role not in {"admin", "administrator"}:
        raise HTTPException(status_code=403, detail="Administrator access is required.")
    return current_user


@router.post("/chat", response_model=AssistantResponse)
def chat(
    request: AssistantQuestion,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return answer_hospital_question(db, current_user, request.question)


@router.post("/symptom-check", response_model=SymptomCheckResponse)
def symptom_check(
    request: SymptomCheckRequest,
    current_user: User = Depends(get_current_user),
):
    # The request is evaluated in memory and is not stored in the database.
    return check_symptoms(
        age_group=request.age_group,
        symptoms=request.symptoms,
        duration=request.duration,
        temperature_c=request.temperature_c,
    )


@router.post(
    "/knowledge",
    response_model=list[KnowledgeChunkResponse],
    status_code=status.HTTP_201_CREATED,
)
def ingest_hospital_knowledge(
    request: KnowledgeIngestRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return create_knowledge_chunks(
            db,
            title=request.title,
            content=request.content,
            category=request.category,
            source=request.source,
        )
    except GeminiServiceError as error:
        raise HTTPException(status_code=502, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.get("/knowledge", response_model=list[KnowledgeChunkResponse])
def list_hospital_knowledge(
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    return list_knowledge_chunks(db, limit, offset)


@router.patch(
    "/knowledge/{chunk_id}/status",
    response_model=KnowledgeChunkResponse,
)
def change_knowledge_status(
    chunk_id: int,
    request: KnowledgeStatusUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    try:
        return update_knowledge_chunk_status(db, chunk_id, request.is_active)
    except ValueError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
