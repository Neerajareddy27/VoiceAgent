#!/bin/bash
echo "🎙️  Starting Voice Agent..."

# Start backend
cd backend
pip install -r requirements.txt -q
cp .env.example .env 2>/dev/null || true
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "✅ Backend running on http://localhost:8000"
echo "📚 API docs at http://localhost:8000/docs"

# Start frontend
cd ../frontend
npm install -q
npm run dev &
FRONTEND_PID=$!
echo "✅ Frontend running on http://localhost:5173"

wait $BACKEND_PID $FRONTEND_PID
