"""
Knowledge Base Upload Routes
Supports: PDF, TXT, plain text strings
Documents are chunked and stored in ChromaDB for RAG.
"""

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from typing import List
import os

from app.db.database import get_db
from app.models.company import KnowledgeDoc, Agent
from app.services.knowledge_service import add_knowledge, delete_agent_knowledge
from app.core.config import settings

router = APIRouter()


def extract_text_from_file(filename: str, content: bytes) -> str:
    """Extract text from uploaded file. Supports txt and pdf."""
    ext = filename.lower().split(".")[-1]

    if ext == "txt":
        return content.decode("utf-8", errors="ignore")

    elif ext == "pdf":
        try:
            import io
            import pypdf
            reader = pypdf.PdfReader(io.BytesIO(content))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(pages)
        except ImportError:
            raise HTTPException(
                status_code=400,
                detail="PDF support requires: pip install pypdf"
            )

    else:
        # Try decode as plain text
        try:
            return content.decode("utf-8", errors="ignore")
        except Exception:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {ext}. Use .txt or .pdf"
            )


@router.post("/upload")
async def upload_knowledge(
    agent_id: str = Form(...),
    doc_type: str = Form("faq"),   # menu / faq / policy / schedule
    files: List[UploadFile] = File(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload documents to an agent's knowledge base.
    Supports multiple files. Accepted: .txt, .pdf
    """
    # Verify agent exists
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    uploaded = []

    for file in files:
        content = await file.read()
        text = extract_text_from_file(file.filename, content)

        if not text.strip():
            uploaded.append({"file": file.filename, "status": "skipped", "reason": "empty"})
            continue

        # Save to SQLite
        doc = KnowledgeDoc(
            agent_id=agent_id,
            filename=file.filename,
            content=text,
            doc_type=doc_type,
        )
        db.add(doc)
        await db.flush()   # Get the doc.id

        # Add to ChromaDB vector store
        chunks = await add_knowledge(
            agent_id=agent_id,
            doc_id=doc.id,
            text=text,
            metadata={"filename": file.filename, "doc_type": doc_type},
        )

        # Save file to disk too
        os.makedirs(os.path.join(settings.KNOWLEDGE_DIR, agent_id), exist_ok=True)
        filepath = os.path.join(settings.KNOWLEDGE_DIR, agent_id, file.filename)
        with open(filepath, "wb") as f:
            f.write(content)

        uploaded.append({
            "file": file.filename,
            "status": "success",
            "doc_id": doc.id,
            "chunks": chunks,
        })

    await db.commit()
    return {"uploaded": uploaded, "agent_id": agent_id}


@router.post("/text")
async def add_text_knowledge(
    agent_id: str = Form(...),
    title: str = Form(...),
    content: str = Form(...),
    doc_type: str = Form("faq"),
    db: AsyncSession = Depends(get_db),
):
    """
    Add plain text directly as knowledge (no file needed).
    Great for pasting menus, hours, policies, etc.
    """
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    doc = KnowledgeDoc(
        agent_id=agent_id,
        filename=title,
        content=content,
        doc_type=doc_type,
    )
    db.add(doc)
    await db.flush()

    chunks = await add_knowledge(
        agent_id=agent_id,
        doc_id=doc.id,
        text=content,
        metadata={"filename": title, "doc_type": doc_type},
    )

    await db.commit()
    return {"status": "success", "doc_id": doc.id, "chunks": chunks}


@router.get("/{agent_id}")
async def list_knowledge(agent_id: str, db: AsyncSession = Depends(get_db)):
    """List all knowledge documents for an agent."""
    result = await db.execute(
        select(KnowledgeDoc).where(KnowledgeDoc.agent_id == agent_id)
    )
    docs = result.scalars().all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "doc_type": d.doc_type,
            "created_at": d.created_at,
            "preview": (d.content or "")[:200] + "..." if d.content and len(d.content) > 200 else d.content,
        }
        for d in docs
    ]


@router.delete("/{agent_id}/all")
async def clear_knowledge(agent_id: str, db: AsyncSession = Depends(get_db)):
    """Delete all knowledge for an agent (SQLite + ChromaDB)."""
    await db.execute(delete(KnowledgeDoc).where(KnowledgeDoc.agent_id == agent_id))
    await db.commit()
    await delete_agent_knowledge(agent_id)
    return {"message": "All knowledge deleted", "agent_id": agent_id}


@router.delete("/doc/{doc_id}")
async def delete_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    """Delete a specific document."""
    result = await db.execute(select(KnowledgeDoc).where(KnowledgeDoc.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    await db.delete(doc)
    await db.commit()
    return {"message": "Document deleted"}
