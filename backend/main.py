from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Header, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import time
import os

from app.database import engine, Base, get_db
from backend.app.main import get_settings
from app.services import stt_service, tts_service
from app.models import Company
from backend.app.services import knowledge_service, llm_service, prompt_service, voice_agent_service

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Voice Agent SaaS API", version="1.0.0")

# CORS for frontend
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_company_from_key(x_api_key: str = Header(...), db: Session = Depends(get_db)) -> Company:
    """Dependency: authenticate via API key header"""
    company = voice_agent_service.verify_api_key(db, x_api_key)
    if not company:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return company

@app.post("/api/v1/voice-agent")
async def voice_agent_endpoint(
    audio_file: UploadFile = File(...),
    session_id: str = ...,
    agent_id: int = ...,
    company: Company = Depends(get_company_from_key),
    db: Session = Depends(get_db),
    background_tasks: BackgroundTasks = None
):
    """
    Main voice agent endpoint:
    Audio → STT → RAG + AI → TTS → Response
    """
    start_time = time.time()
    
    try:
        # 1. Speech to Text
        user_text = await stt_service.transcribe(audio_file)
        if not user_text:
            raise HTTPException(400, "Could not transcribe audio")
        
        # 2. Get context from RAG
        context = knowledge_service.search(user_text, company_id=str(company.id))
        context_text = "\n".join(context) if context else ""
        
        # 3. Add conversation history
        history = prompt_service.get_history(session_id)
        history_text = "\n".join([f"{m['role']}: {m['content']}" for m in history[-5:]])
        
        # 4. Generate AI response
        full_prompt = f"{history_text}\nUser: {user_text}"
        ai_response = llm_service.generate_response(user_text, context_text)
        
        # 5. Save to memory
        prompt_service.add_message(session_id, "user", user_text)
        prompt_service.add_message(session_id, "assistant", ai_response)
        
        # 6. Text to Speech
        audio_bytes = tts_service.generate_and_cleanup(ai_response)
        
        # 7. Log call (async)
        duration = int(time.time() - start_time)
        background_tasks.add_task(
            voice_agent_service.log_call, 
            db, agent_id, user_text, ai_response, duration
        )
        
        return {
            "text_response": ai_response,
            "audio_url": "/api/v1/audio/temp",  # In prod: upload to S3
            "duration": duration,
            "session_id": session_id
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v1/audio/temp")
async def get_temp_audio():
    """Serve temporary audio (for MVP - use cloud storage in prod)"""
    from fastapi.responses import FileResponse
    # This is a placeholder - implement proper audio serving
    raise HTTPException(404, "Use direct audio bytes in production")

@app.post("/api/v1/knowledge/upload")
async def upload_knowledge(
    files: list[UploadFile] = File(...),
    agent_id: int = ...,
    company: Company = Depends(get_company_from_key),
    db: Session = Depends(get_db)
):
    """Upload documents to company's knowledge base"""
    documents = []
    for file in files:
        content = await file.read()
        text = content.decode("utf-8")  # Simplified - add PDF/TXT parser
        
        # Save to DB
        from app.models import KnowledgeDocument
        doc = KnowledgeDocument(
            company_id=company.id,
            content=text,
            filename=file.filename
        )
        db.add(doc)
        documents.append(text)
    
    # Add to vector store
    knowledge_service.add_documents(documents, company_id=str(company.id))
    db.commit()
    
    return {"status": "uploaded", "count": len(documents)}

@app.get("/api/v1/calls")
async def get_call_logs(
    agent_id: int = None,
    company: Company = Depends(get_company_from_key),
    db: Session = Depends(get_db)
):
    """Retrieve call analytics for dashboard"""
    from sqlalchemy import select
    query = select(CallLog).join(Agent).where(Agent.company_id == company.id)
    if agent_id:
        query = query.where(CallLog.agent_id == agent_id)
    
    logs = db.execute(query).scalars().all()
    return [
        {
            "id": log.id,
            "user_message": log.user_message,
            "ai_response": log.ai_response,
            "duration": log.duration_seconds,
            "timestamp": log.created_at
        }
        for log in logs
    ]

@app.get("/health")
def health_check():
    return {"status": "healthy", "services": ["STT", "AI", "TTS", "RAG", "Redis"]}