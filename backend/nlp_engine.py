"""NLP Engine for intent recognition and entity extraction."""
from typing import Dict, List, Any, Optional
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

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
{{
    "intent": "description of what user wants",
    "query_type": "SELECT|COUNT|SUM|AVG|MAX|MIN|INSERT|UPDATE|DELETE",
    "entities": {{
        "tables": ["table1", "table2"],
        "columns": ["column1", "column2"],
        "filters": {{"column": "value"}},
        "aggregations": ["SUM(column)", "COUNT(*)"],
        "date_range": {{"start": "date", "end": "date"}},
        "order_by": "column",
        "limit": number
    }},
    "confidence": 0.0-1.0
}}"""),
                ("human", "{query}")
            ])
            
            messages = prompt.format_messages(query=query + schema_context)
            response = self.llm.invoke(messages)
            
            # Parse JSON response
            import json
            import re
            
            # Store response content for error handling
            response_content = response.content if hasattr(response, 'content') else str(response)
            
            content = response_content.strip()
            
            # Remove markdown code blocks if present
            content = re.sub(r'```json\s*', '', content)
            content = re.sub(r'```\s*', '', content)
            content = content.strip()
            
            # Extract JSON from response (handle markdown code blocks and extra text)
            # Try to find JSON object
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)
            else:
                # Fallback: try to find anything between first { and last }
                start = content.find('{')
                end = content.rfind('}')
                if start != -1 and end != -1 and end > start:
                    content = content[start:end+1]
            
            # Try to parse JSON
            try:
                result = json.loads(content)
            except json.JSONDecodeError as json_err:
                # If JSON parsing fails, try to fix common issues
                # Remove trailing commas
                content = re.sub(r',\s*}', '}', content)
                content = re.sub(r',\s*]', ']', content)
                # Try again
                try:
                    result = json.loads(content)
                except json.JSONDecodeError:
                    # Last resort: return a default structure
                    raise ValueError(f"Failed to parse JSON response. Content: {content[:200]}... Error: {str(json_err)}")
            return {
                "success": True,
                "intent": result.get("intent", ""),
                "query_type": result.get("query_type", "SELECT"),
                "entities": result.get("entities", {}),
                "confidence": result.get("confidence", 0.5)
            }
        
        except json.JSONDecodeError as json_err:
            # Better error message for JSON parsing issues
            error_content = response_content[:500] if 'response_content' in locals() else 'N/A'
            return {
                "success": False,
                "error": f"Failed to parse JSON response from AI: {str(json_err)}. Response preview: {error_content}",
                "intent": "unknown",
                "query_type": "SELECT",
                "entities": {},
                "confidence": 0.0
            }
        except Exception as e:
            error_msg = str(e)
            # Include response content in error if available
            if 'response_content' in locals():
                error_msg += f" | Response preview: {response_content[:300]}"
            return {
                "success": False,
                "error": f"Error in NLP processing: {error_msg}",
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

