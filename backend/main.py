"""FastAPI backend application for the Mastercard Query Chatbot."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, Dict, Any
import time
from datetime import datetime

from backend.database import db_connector
from backend.nlp_engine import nlp_engine
from backend.query_translator import query_translator
from backend.formatter import formatter
from backend.logger import interaction_logger
from backend.output_detector import output_detector

app = FastAPI(title="Mastercard Query Chatbot API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize schema info
try:
    schema_info = db_connector.get_schema_info()
    if schema_info.get("success"):
        nlp_engine.set_schema_info(schema_info)
        query_translator.set_schema_info(schema_info)
except Exception as e:
    print(f"Warning: Could not load schema info: {e}")

# Request/Response models
class QueryRequest(BaseModel):
    query: str
    format_type: Optional[str] = "auto"  # auto, text, table, chart
    max_rows: Optional[int] = 1000

class QueryResponse(BaseModel):
    success: bool
    response: Dict[str, Any]
    sql_query: Optional[str] = None
    execution_time_ms: Optional[float] = None
    error: Optional[str] = None

class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    timestamp: str

@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Mastercard Query Chatbot API",
        "version": "1.0.0",
        "endpoints": {
            "/health": "Health check",
            "/query": "Process natural language query",
            "/schema": "Get database schema information"
        }
    }

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    db_connected = db_connector.test_connection()
    return {
        "status": "healthy" if db_connected else "degraded",
        "database_connected": db_connected,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/schema")
async def get_schema():
    """Get database schema information."""
    try:
        schema_info = db_connector.get_schema_info()
        return schema_info
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query", response_model=QueryResponse)
async def process_query(request: QueryRequest):
    """
    Process a natural language query and return results.
    
    Steps:
    1. Extract intent and entities using NLP
    2. Translate to SQL query
    3. Execute query on database
    4. Format response
    5. Log interaction
    """
    start_time = time.time()
    user_query = request.query.strip()
    
    if not user_query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    try:
        # Step 1: Extract intent and entities
        intent_data = nlp_engine.extract_intent_and_entities(user_query)
        
        if not intent_data.get("success"):
            error_msg = intent_data.get("error", "Failed to parse query")
            interaction_logger.log_interaction(
                user_query=user_query,
                error=error_msg,
                execution_time=time.time() - start_time
            )
            raise HTTPException(status_code=500, detail=error_msg)
        
        # Step 2: Validate intent (safety check)
        validation = nlp_engine.validate_query_intent(user_query)
        if not validation.get("allowed"):
            error_msg = validation.get("reason", "Query not allowed")
            interaction_logger.log_interaction(
                user_query=user_query,
                error=error_msg,
                execution_time=time.time() - start_time
            )
            raise HTTPException(status_code=403, detail=error_msg)
        
        # Step 3: Translate to SQL
        translation_result = query_translator.translate_to_sql(user_query, intent_data)
        
        if not translation_result.get("success"):
            error_msg = translation_result.get("error", "Failed to generate SQL query")
            interaction_logger.log_interaction(
                user_query=user_query,
                error=error_msg,
                execution_time=time.time() - start_time
            )
            raise HTTPException(status_code=500, detail=error_msg)
        
        sql_query = translation_result.get("sql_query")
        
        # Step 4: Execute query
        query_result = db_connector.execute_query(sql_query, limit=request.max_rows)
        
        # Step 5: Handle query errors - try to refine
        if not query_result.get("success"):
            error_msg = query_result.get("error", "Query execution failed")
            
            # Try to refine the query
            refined_result = query_translator.refine_query(user_query, error_msg)
            if refined_result.get("success"):
                sql_query = refined_result.get("sql_query")
                query_result = db_connector.execute_query(sql_query, limit=request.max_rows)
        
        # Step 6: Auto-detect output format if needed
        format_type = request.format_type
        chart_type = None

        if query_result.get("success") and (format_type == "auto" or format_type is None):
            # Analyze data structure
            data_preview = output_detector.analyze_data_structure(query_result.get("data", []))

            # Detect best format
            detection_result = output_detector.detect_format(
                query=user_query,
                intent_data=intent_data,
                data_preview=data_preview
            )

            format_type = detection_result.get("format", "table")
            chart_type = detection_result.get("chart_type")

        # Step 7: Format response
        if query_result.get("success"):
            formatted_response = formatter.format_response(
                query_result,
                format_type=format_type,
                chart_type=chart_type
            )
        else:
            formatted_response = formatter.format_error(
                query_result.get("error", "Unknown error"),
                context={"sql_query": sql_query}
            )
        
        execution_time = time.time() - start_time

        # Step 8: Log interaction
        interaction_logger.log_interaction(
            user_query=user_query,
            sql_query=sql_query,
            response=formatted_response,
            error=None if query_result.get("success") else query_result.get("error"),
            execution_time=execution_time
        )
        
        return QueryResponse(
            success=query_result.get("success", False),
            response=formatted_response,
            sql_query=sql_query,
            execution_time_ms=execution_time * 1000,
            error=None if query_result.get("success") else query_result.get("error")
        )
    
    except HTTPException:
        raise
    except Exception as e:
        execution_time = time.time() - start_time
        error_msg = str(e)
        
        interaction_logger.log_interaction(
            user_query=user_query,
            error=error_msg,
            execution_time=execution_time
        )
        
        raise HTTPException(status_code=500, detail=f"Internal server error: {error_msg}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

