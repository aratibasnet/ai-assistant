from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from backend.config.settings import get_settings
from backend.database.session import get_db
from backend.models.conversation import Conversation
from backend.models.message import Message
from backend.models.user import User
from backend.schemas.chat import ChatRequest, ChatResponse, ConversationResponse
from backend.services.ai_service import AIProviderError, AIService

router = APIRouter(tags=["chat"])
DEFAULT_USER_ID = "demo-user"


def _get_or_create_user(db: Session) -> User:
    user = db.get(User, DEFAULT_USER_ID)
    if not user:
        user = User(id=DEFAULT_USER_ID, email="demo@nova.local", display_name="Aarav Sharma")
        db.add(user)
        db.flush()
    return user


def _get_conversation(db: Session, conversation_id: str | None, user_id: str) -> Conversation:
    if conversation_id:
        conversation = db.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id))
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return conversation
    conversation = Conversation(id=str(uuid4()), user_id=user_id, title="New conversation")
    db.add(conversation)
    db.flush()
    return conversation


@router.post("/chat/messages", response_model=ChatResponse)
async def send_message(payload: ChatRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    user = _get_or_create_user(db)
    conversation = _get_conversation(db, payload.conversation_id, user.id)
    user_message = Message(id=str(uuid4()), conversation_id=conversation.id, role="user", content=payload.message)
    db.add(user_message)
    db.flush()
    prior_messages = db.scalars(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.created_at)).all()
    ai_messages = [{"role": item.role, "content": item.content} for item in prior_messages]
    try:
        reply = await AIService(settings).generate_reply(ai_messages)
    except AIProviderError as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    assistant_message = Message(id=str(uuid4()), conversation_id=conversation.id, role="assistant", content=reply)
    if conversation.title == "New conversation":
        conversation.title = payload.message[:60]
    db.add(assistant_message)
    db.commit()
    db.refresh(user_message)
    db.refresh(assistant_message)
    return ChatResponse(conversation_id=conversation.id, user_message=user_message, assistant_message=assistant_message)


@router.get("/chat/conversations/{conversation_id}", response_model=ConversationResponse)
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conversation = db.scalar(select(Conversation).options(selectinload(Conversation.messages)).where(Conversation.id == conversation_id, Conversation.user_id == DEFAULT_USER_ID))
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.websocket("/ws/chat/{conversation_id}")
async def chat_socket(websocket: WebSocket, conversation_id: str):
    await websocket.accept()
    try:
        while True:
            text = await websocket.receive_text()
            await websocket.send_json({"type": "ack", "conversation_id": conversation_id, "message": text})
    except WebSocketDisconnect:
        return
