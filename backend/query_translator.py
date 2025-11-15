"""Query translator that converts natural language intent to SQL."""
from typing import Dict, Any, Optional
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from backend.nlp_engine import nlp_engine

load_dotenv()

class QueryTranslator:
    """Translates parsed intent into SQL queries."""
    
    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("Warning: OPENAI_API_KEY not found. Query translation will not work.")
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
    
    def _convert_to_duckdb_syntax(self, sql_query: str) -> str:
        """Convert common SQL patterns to DuckDB-compatible syntax."""
        import re
        
        # Convert DATE_ADD to DuckDB interval syntax
        # DATE_ADD(date, INTERVAL -1 MONTH) -> date - INTERVAL '1' MONTH (subtract for negative)
        # DATE_ADD(date, INTERVAL 1 MONTH) -> date + INTERVAL '1' MONTH (add for positive)
        def replace_date_add(match):
            date_expr = match.group(1)
            interval_value = int(match.group(2))  # Convert to int to handle sign
            interval_unit = match.group(3)
            if interval_value < 0:
                # Negative interval means subtract
                return f"{date_expr} - INTERVAL '{abs(interval_value)}' {interval_unit}"
            else:
                # Positive interval means add
                return f"{date_expr} + INTERVAL '{interval_value}' {interval_unit}"
        
        sql_query = re.sub(
            r"DATE_ADD\s*\(\s*([^,]+)\s*,\s*INTERVAL\s+(-?\d+)\s+(\w+)\s*\)",
            replace_date_add,
            sql_query,
            flags=re.IGNORECASE
        )
        
        # Convert DATE_SUB to DuckDB interval syntax
        # DATE_SUB(date, INTERVAL 1 MONTH) -> date - INTERVAL '1' MONTH
        sql_query = re.sub(
            r"DATE_SUB\s*\(\s*([^,]+)\s*,\s*INTERVAL\s+(-?\d+)\s+(\w+)\s*\)",
            r"\1 - INTERVAL '\2' \3",
            sql_query,
            flags=re.IGNORECASE
        )
        
        # Fix INTERVAL without quotes: INTERVAL -1 MONTH -> INTERVAL '-1' MONTH
        sql_query = re.sub(
            r"INTERVAL\s+(-?\d+)\s+(\w+)",
            r"INTERVAL '\1' \2",
            sql_query,
            flags=re.IGNORECASE
        )
        
        # Convert >= DATE_ADD patterns
        sql_query = re.sub(
            r">=\s*DATE_ADD\s*\(\s*CURRENT_DATE\s*,\s*INTERVAL\s+(-?\d+)\s+(\w+)\s*\)",
            r">= CURRENT_DATE + INTERVAL '\1' \2",
            sql_query,
            flags=re.IGNORECASE
        )
        
        return sql_query
    
    def translate_to_sql(
        self,
        user_query: str,
        intent_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Translate natural language query and intent to SQL.
        
        Args:
            user_query: Original user query
            intent_data: Parsed intent and entities from NLP engine
            
        Returns:
            Dictionary with SQL query and metadata
        """
        if not self.llm:
            return {
                "success": False,
                "error": "OpenAI API key not configured",
                "sql_query": None,
                "confidence": 0.0
            }
        try:
            # Build schema context
            schema_context = ""
            if self.schema_info and "tables" in self.schema_info:
                schema_context = "\n\nDatabase Schema:\n"
                for table, info in self.schema_info["tables"].items():
                    schema_context += f"\nTable: {table}\n"
                    for col in info.get("columns", []):
                        schema_context += f"  - {col['name']} ({col['type']})\n"
            
            # Build intent context
            intent_context = f"""
Intent: {intent_data.get('intent', '')}
Query Type: {intent_data.get('query_type', 'SELECT')}
Entities: {intent_data.get('entities', {})}
"""
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are an expert SQL query generator. Generate a valid SQL query based on the user's natural language request and the extracted intent.

Rules:
1. Only generate SELECT queries (no INSERT, UPDATE, DELETE, DROP, etc.)
2. Use proper SQL syntax compatible with DuckDB (for Parquet files) or standard SQL
3. The main table is called "transactions" - always use this table name
4. Include appropriate WHERE clauses for filters
5. Use proper JOIN syntax when multiple tables are needed (though typically only "transactions" table exists)
6. Add appropriate aggregations (SUM, COUNT, AVG, MAX, MIN, etc.) when requested
7. Include ORDER BY when sorting is mentioned
8. Add LIMIT clause for large result sets (default: 100)
9. Use proper date formatting and comparisons (transaction_timestamp is a datetime column)
10. Handle ambiguous queries by making reasonable assumptions
11. Return ONLY the SQL query, no explanations

Available columns in transactions table:
- transaction_id (string)
- transaction_timestamp (datetime)
- card_id (integer)
- expiry_date (string)
- issuer_bank_name (string)
- merchant_id (integer)
- merchant_mcc (integer)
- mcc_category (string)
- merchant_city (string)
- transaction_type (string)
- transaction_amount_kzt (float) - amount in KZT
- original_amount (float)
- transaction_currency (string)
- acquirer_country_iso (string)
- pos_entry_mode (string)
- wallet_type (string)

If the query is ambiguous or unclear, generate a reasonable SQL query with a comment explaining assumptions."""),
                ("human", """User Query: {query}

{intent_context}

{schema_context}

Generate a SQL query:""")
            ])
            
            messages = prompt.format_messages(
                query=user_query,
                intent_context=intent_context,
                schema_context=schema_context
            )
            
            response = self.llm.invoke(messages)
            sql_query = response.content.strip()
            
            # Clean up SQL query (remove markdown code blocks if present)
            import re
            sql_query = re.sub(r'```sql\s*', '', sql_query)
            sql_query = re.sub(r'```\s*', '', sql_query)
            sql_query = sql_query.strip()
            
            # Convert to DuckDB-compatible syntax
            sql_query = self._convert_to_duckdb_syntax(sql_query)
            
            # Remove trailing semicolon if present (we'll add it if needed)
            if sql_query.endswith(';'):
                sql_query = sql_query[:-1].strip()
            
            return {
                "success": True,
                "sql_query": sql_query,
                "confidence": intent_data.get("confidence", 0.5)
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "sql_query": None,
                "confidence": 0.0
            }
    
    def refine_query(self, user_query: str, error_message: str) -> Dict[str, Any]:
        """
        Refine a SQL query based on error feedback.
        
        Args:
            user_query: Original user query
            error_message: Error from previous query execution
            
        Returns:
            Refined SQL query
        """
        if not self.llm:
            return {
                "success": False,
                "error": "OpenAI API key not configured",
                "sql_query": None
            }
        try:
            schema_context = ""
            if self.schema_info and "tables" in self.schema_info:
                schema_context = "\n\nDatabase Schema:\n"
                for table, info in self.schema_info["tables"].items():
                    schema_context += f"\nTable: {table}\n"
                    for col in info.get("columns", []):
                        schema_context += f"  - {col['name']} ({col['type']})\n"
            
            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are an expert SQL query generator. The previous query failed with an error. Generate a corrected SQL query.

Rules:
1. Only generate SELECT queries
2. Fix the error mentioned in the error message
3. Use DuckDB-specific SQL syntax (NOT MySQL or PostgreSQL)
4. The main table is called "transactions"
5. Return ONLY the SQL query, no explanations

DuckDB Date Functions (use these):
- Date arithmetic: CURRENT_DATE - INTERVAL '1' MONTH (use quotes around interval value)
- Date comparison: transaction_timestamp >= CURRENT_DATE - INTERVAL '1' MONTH
- Last month: transaction_timestamp >= CURRENT_DATE - INTERVAL '1' MONTH AND transaction_timestamp < CURRENT_DATE
- DO NOT use: DATE_ADD(), DATE_SUB(), or INTERVAL without quotes

Available columns in transactions table:
- transaction_id, transaction_timestamp, card_id, expiry_date, issuer_bank_name
- merchant_id, merchant_mcc, mcc_category, merchant_city, transaction_type
- transaction_amount_kzt, original_amount, transaction_currency
- acquirer_country_iso, pos_entry_mode, wallet_type"""),
                ("human", """User Query: {query}

Previous Error: {error}

{schema_context}

Generate a corrected SQL query:""")
            ])
            
            messages = prompt.format_messages(
                query=user_query,
                error=error_message,
                schema_context=schema_context
            )
            
            response = self.llm.invoke(messages)
            sql_query = response.content.strip()
            
            # Clean up SQL query
            import re
            sql_query = re.sub(r'```sql\s*', '', sql_query)
            sql_query = re.sub(r'```\s*', '', sql_query)
            sql_query = sql_query.strip()
            
            # Convert to DuckDB-compatible syntax
            sql_query = self._convert_to_duckdb_syntax(sql_query)
            
            if sql_query.endswith(';'):
                sql_query = sql_query[:-1].strip()
            
            return {
                "success": True,
                "sql_query": sql_query
            }
        
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "sql_query": None
            }

# Global query translator instance
query_translator = QueryTranslator()

