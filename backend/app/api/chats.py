"""Chat sessions and the streaming, retrieval-grounded answer endpoint."""

import json
import logging
from typing import Iterator, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.rate_limit import enforce
from app.db.session import get_db
from app.models.chat import ChatSession, Message
from app.models.knowledge import Chunk
from app.models.user import User
from app.schemas.chat import ChatCreate, ChatOut, ChatRename, LocationContext, MessageCreate, MessageOut
from app.services import air_quality_api, data_processor, weather_api
from app.services.places import find_place_in_question
from app.services.llm import LLMError, llm_available, stream_answer
from app.services.retriever import format_context_for_llm, retrieve_relevant_documents

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chats", tags=["chat"])

OUT_OF_SCOPE = (
    "I couldn't find anything relevant to that in the knowledge base, so I'd rather not guess. "
    "Try asking about climate change, greenhouse gases, air quality, particulate matter, "
    "extreme weather, environmental health or sustainability."
)
EMPTY_LIBRARY = (
    "The knowledge library on this server is empty, so there is nothing to search yet. "
    "The site owner needs to load the documents (run `python -m scripts.ingest` against the database)."
)
NO_KEY_NOTICE = (
    "AI-written answers are switched off because no Gemini API key is configured. "
    "The most relevant knowledge-base passages are listed below."
)


def _get_owned_chat(db: Session, chat_id: int, user: User) -> ChatSession:
    chat = db.scalar(select(ChatSession).where(ChatSession.id == chat_id, ChatSession.user_id == user.id))
    if chat is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat not found.")
    return chat


@router.get("", response_model=List[ChatOut])
def list_chats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(ChatSession).where(ChatSession.user_id == user.id).order_by(ChatSession.updated_at.desc())
    ).all()


@router.post("", response_model=ChatOut, status_code=status.HTTP_201_CREATED)
def create_chat(body: ChatCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chat = ChatSession(user_id=user.id, title=body.title)
    db.add(chat)
    db.commit()
    return chat


@router.patch("/{chat_id}", response_model=ChatOut)
def rename_chat(chat_id: int, body: ChatRename, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    chat = _get_owned_chat(db, chat_id, user)
    chat.title = body.title
    db.commit()
    return chat


@router.delete("/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat(chat_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_get_owned_chat(db, chat_id, user))
    db.commit()


@router.get("/{chat_id}/messages", response_model=List[MessageOut])
def list_messages(chat_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _get_owned_chat(db, chat_id, user).messages


def _sse(event: str, data) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _live_data_text(location: Optional[LocationContext]) -> Optional[str]:
    """Best-effort live weather + air quality; the answer still works without it."""
    if location is None:
        return None
    try:
        weather = data_processor.process_current_weather(
            weather_api.get_current_weather(location.latitude, location.longitude)
        )
        air = data_processor.process_current_air_quality(
            air_quality_api.get_current_air_quality(location.latitude, location.longitude)
        )
        return data_processor.format_live_data_for_llm(weather, air, location.name) or None
    except Exception:
        logger.warning("Live data unavailable for %s", location.name, exc_info=True)
        return None


@router.post("/{chat_id}/messages")
def send_message(
    chat_id: int,
    body: MessageCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Answer a question and stream the result as server-sent events:
      sources -> token (many) -> done        (or `error`)
    The user message and the finished answer are persisted to the chat.
    """
    # Protects the shared LLM quota: a burst limit and a daily cap per user.
    enforce(f"msg-min:{user.id}", 12, 60)
    enforce(f"msg-day:{user.id}", 150, 86400)

    chat = _get_owned_chat(db, chat_id, user)
    question = body.content.strip()

    db.add(Message(session_id=chat.id, role="user", content=question))
    if chat.title == "New chat":
        chat.title = question[:60]
    db.commit()

    chunks = retrieve_relevant_documents(db, question, top_k=5)
    sources = [
        {
            "source": c["source"],
            "title": c["title"],
            "category": c["category"],
            "similarity_score": c["similarity_score"],
            "snippet": c["text"][:300],
        }
        for c in chunks
    ]
    # Best cosine similarity among the results (hybrid ordering is by fused rank).
    in_scope = bool(chunks) and max(c["similarity_score"] for c in chunks) >= get_settings().min_similarity
    # No results at all usually means the library was never loaded, which is not the user's fault.
    library_empty = not chunks and not db.scalar(select(exists().where(Chunk.id.isnot(None))))
    context = format_context_for_llm(chunks)
    # A place named in the question ("... in Lincoln today?") wins over the one selected in the UI.
    place = (find_place_in_question(question) or body.location) if in_scope else None
    live_data = _live_data_text(place)
    bind = db.get_bind()

    def event_stream() -> Iterator[str]:
        parts: List[str] = []
        saved_sources = sources if in_scope else []
        yield _sse("sources", saved_sources)
        try:
            if not in_scope:
                notice = EMPTY_LIBRARY if library_empty else OUT_OF_SCOPE
                parts.append(notice)
                yield _sse("token", notice)
            elif not llm_available():
                parts.append(NO_KEY_NOTICE)
                yield _sse("token", NO_KEY_NOTICE)
            else:
                for fragment in stream_answer(question, context, live_data):
                    parts.append(fragment)
                    yield _sse("token", fragment)
        except LLMError as exc:
            logger.warning("LLM error (%s) in chat %s", exc.kind, chat_id)
            yield _sse("error", {"kind": exc.kind, "message": exc.message})
            return

        # A fresh session: the request-scoped one may already be closed by now.
        with Session(bind=bind) as out_db:
            answer = Message(
                session_id=chat_id, role="assistant", content="".join(parts), sources=saved_sources
            )
            out_db.add(answer)
            out_db.commit()
            yield _sse("done", {"message_id": answer.id})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
