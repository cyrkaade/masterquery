"""Response formatter for converting query results to user-friendly formats."""
from typing import Dict, List, Any, Optional
import pandas as pd
from datetime import datetime

class ResponseFormatter:
    """Formats database query results into user-friendly outputs."""
    
    @staticmethod
    def format_response(
        query_result: Dict[str, Any],
        format_type: str = "table"
    ) -> Dict[str, Any]:
        """
        Format query result into specified output format.
        
        Args:
            query_result: Result from database query
            format_type: Output format (text, table, chart)
            
        Returns:
            Formatted response dictionary
        """
        if not query_result.get("success"):
            return {
                "type": "error",
                "content": query_result.get("error", "Unknown error"),
                "raw": query_result
            }
        
        data = query_result.get("data", [])
        columns = query_result.get("columns", [])
        row_count = query_result.get("row_count", 0)
        
        if row_count == 0:
            return {
                "type": "text",
                "content": "No results found for your query.",
                "row_count": 0
            }
        
        # Convert to DataFrame for easier manipulation
        df = pd.DataFrame(data)
        
        if format_type == "text":
            return ResponseFormatter._format_as_text(df, row_count)
        elif format_type == "table":
            return ResponseFormatter._format_as_table(df, row_count)
        elif format_type == "chart":
            return ResponseFormatter._format_as_chart(df, row_count)
        else:
            # Default to table
            return ResponseFormatter._format_as_table(df, row_count)
    
    @staticmethod
    def _format_as_text(df: pd.DataFrame, row_count: int) -> Dict[str, Any]:
        """Format results as plain text."""
        if row_count == 0:
            return {
                "type": "text",
                "content": "No results found.",
                "row_count": 0
            }
        
        # For small datasets, show all rows
        if row_count <= 10:
            text_lines = []
            for idx, row in df.iterrows():
                row_text = ", ".join([f"{col}: {val}" for col, val in row.items()])
                text_lines.append(f"Row {idx + 1}: {row_text}")
            content = "\n".join(text_lines)
        else:
            # For larger datasets, show summary
            content = f"Found {row_count} results.\n\n"
            content += "First 5 rows:\n"
            for idx, row in df.head(5).iterrows():
                row_text = ", ".join([f"{col}: {val}" for col, val in row.items()])
                content += f"  {row_text}\n"
            content += f"\n... and {row_count - 5} more rows."
        
        return {
            "type": "text",
            "content": content,
            "row_count": row_count,
            "data": df.to_dict("records")
        }
    
    @staticmethod
    def _format_as_table(df: pd.DataFrame, row_count: int) -> Dict[str, Any]:
        """Format results as table (DataFrame)."""
        # Convert DataFrame to dict of records for JSON serialization
        data = df.to_dict("records")
        return {
            "type": "table",
            "content": data,  # Use data instead of DataFrame
            "row_count": row_count,
            "columns": list(df.columns),
            "data": data
        }
    
    @staticmethod
    def _format_as_chart(df: pd.DataFrame, row_count: int) -> Dict[str, Any]:
        """Format results for chart visualization."""
        # Determine chart type based on data
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        categorical_cols = df.select_dtypes(exclude=['number']).columns.tolist()
        
        # Convert DataFrame to dict of records for JSON serialization
        data = df.to_dict("records")
        
        chart_info = {
            "type": "chart",
            "chart_type": "bar",  # Default
            "data": data,
            "row_count": row_count,
            "columns": list(df.columns),
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols
        }
        
        # Suggest chart type based on data structure
        if len(numeric_cols) >= 2:
            chart_info["chart_type"] = "scatter"
            chart_info["suggested_x"] = numeric_cols[0]
            chart_info["suggested_y"] = numeric_cols[1]
        elif len(numeric_cols) == 1 and len(categorical_cols) >= 1:
            chart_info["chart_type"] = "bar"
            chart_info["suggested_x"] = categorical_cols[0]
            chart_info["suggested_y"] = numeric_cols[0]
        elif len(numeric_cols) == 1:
            chart_info["chart_type"] = "histogram"
            chart_info["suggested_column"] = numeric_cols[0]
        else:
            chart_info["chart_type"] = "table"  # Fallback to table
        
        return chart_info
    
    @staticmethod
    def format_error(error_message: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Format error message in user-friendly way."""
        user_friendly_messages = {
            "table": "The table you mentioned doesn't exist in the database.",
            "column": "The column you mentioned doesn't exist.",
            "syntax": "There was a syntax error in the generated query.",
            "connection": "Could not connect to the database.",
            "permission": "You don't have permission to access this data."
        }
        
        error_lower = error_message.lower()
        error_type = "unknown"
        friendly_message = error_message
        
        for key, message in user_friendly_messages.items():
            if key in error_lower:
                error_type = key
                friendly_message = message
                break
        
        return {
            "type": "error",
            "error_type": error_type,
            "content": friendly_message,
            "technical_error": error_message,
            "context": context or {}
        }

# Global formatter instance
formatter = ResponseFormatter()

