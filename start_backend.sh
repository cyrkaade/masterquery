#!/bin/bash
echo "Starting Mastercard Query Chatbot Backend..."
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000

