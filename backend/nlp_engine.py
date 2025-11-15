"""NLP Engine for intent recognition and entity extraction."""
from typing import Dict, List, Any, Optional
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from langchain.schema import HumanMessage

load_dotenv()

class NLPEngine:
    """Handles natural language understanding and intent recognition."""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("Warning: OPENAI_API_KEY not found. NLP features will not work.")
            self.llm = None
        else:
            self.llm = ChatOpenAI(
                model="gpt-3.5-turbo",
                temperature=0,
                openai_api_key=api_key
            )
        self.schema_info: Optional[Dict] = None
    
    def set_schema_info(self, schema_info: Dict):
        """Set database schema information for context."""
        self.schema_info = schema_info
    
    def extract_intent_and_entities(self, query: str) -> Dict[str, Any]:
        """
        Extract intent and entities from natural language query.
        
        Returns:
            Dictionary with intent, entities, and confidence
        """
        if not self.llm:
            return {
                "success": False,
                "error": "OpenAI API key not configured",
                "intent": "unknown",
                "query_type": "SELECT",
                "entities": {},
                "confidence": 0.0
            }
        try:
            # Build schema context
            schema_context = ""
            if self.schema_info and "tables" in self.schema_info:
                schema_context = "\n\nAvailable database schema:\n"
                for table, info in self.schema_info["tables"].items():
                    schema_context += f"\nTable: {table}\n"
                    for col in info.get("columns", []):
                        schema_context += f"  - {col['name']} ({col['type']})\n"
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are a SQL query assistant. Analyze the user's natural language query and extract:
1. Intent: What the user wants to do (SELECT, COUNT, SUM, etc.)
2. Entities: Key information like table names, column names, filters, dates, etc.
3. Query type: The type of SQL operation needed

Respond in JSON format with:
{
    "intent": "description of what user wants",
    "query_type": "SELECT|COUNT|SUM|AVG|MAX|MIN|INSERT|UPDATE|DELETE",
    "entities": {
        "tables": ["table1", "table2"],
        "columns": ["column1", "column2"],
        "filters": {"column": "value"},
        "aggregations": ["SUM(column)", "COUNT(*)"],
        "date_range": {"start": "date", "end": "date"},
        "order_by": "column",
        "limit": number
    },
    "confidence": 0.0-1.0
}"""),
                ("human", "{query}")
            ])
            
            messages = prompt.format_messages(query=query + schema_context)
            response = self.llm.invoke(messages)
            
            # Parse JSON response
            import json
            import re
            
            content = response.content.strip()
            # Extract JSON from response (handle markdown code blocks)
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)
            
            result = json.loads(content)
            return {
                "success": True,
                "intent": result.get("intent", ""),
                "query_type": result.get("query_type", "SELECT"),
                "entities": result.get("entities", {}),
                "confidence": result.get("confidence", 0.5)
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "intent": "unknown",
                "query_type": "SELECT",
                "entities": {},
                "confidence": 0.0
            }
    
    def validate_query_intent(self, query: str) -> Dict[str, Any]:
        """
        Validate if the query intent is safe and clear.
        
        Returns:
            Dictionary with validation results
        """
        # Check for dangerous operations
        dangerous_keywords = ["DROP", "DELETE", "TRUNCATE", "ALTER", "CREATE", "INSERT", "UPDATE"]
        query_upper = query.upper()
        
        for keyword in dangerous_keywords:
            if keyword in query_upper:
                return {
                    "safe": False,
                    "reason": f"Query contains potentially dangerous operation: {keyword}",
                    "allowed": False
                }
        
        return {
            "safe": True,
            "allowed": True
        }

# Global NLP engine instance
nlp_engine = NLPEngine()

