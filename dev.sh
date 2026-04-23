#!/bin/bash

# Start FastAPI backend in the background
echo "Starting FastAPI Backend on port 8000..."
uvicorn api:app --reload --port 8000 &
BACKEND_PID=$!

# Start Vite React frontend
echo "Starting Vite Frontend on port 5173..."
cd frontend
npm run dev &
FRONTEND_PID=$!

# Trap Ctrl+C to kill both servers cleanly
trap "echo 'Shutting down both servers...'; kill $BACKEND_PID; kill $FRONTEND_PID; exit" SIGINT SIGTERM

# Wait indefinitely so the script doesn't exit immediately
wait
