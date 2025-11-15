"""Output format detector using LLM to determine best display format."""
from typing import Dict, Any, Optional
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
import pandas as pd

load_dotenv()


class OutputFormatDetector:
    """Detects the best output format (table, chart, text) based on query intent and data."""

    def __init__(self):
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            print("Warning: OPENAI_API_KEY not found. Auto-detection will use fallback logic.")
            self.llm = None
        else:
            self.llm = ChatOpenAI(
                model="gpt-3.5-turbo",
                temperature=0,
                openai_api_key=api_key
            )

    def detect_format(
        self,
        query: str,
        intent_data: Optional[Dict[str, Any]] = None,
        data_preview: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Detect the best output format for a query.

        Args:
            query: User's natural language query
            intent_data: Parsed intent and entities from NLP engine
            data_preview: Preview of the data (columns, sample rows)

        Returns:
            Dictionary with format type and chart-specific recommendations
        """
        if not self.llm:
            return self._fallback_detection(query, intent_data, data_preview)

        try:
            # Build context about the query and data
            context = self._build_context(query, intent_data, data_preview)

            prompt = ChatPromptTemplate.from_messages([
                ("system", """You are an expert data visualization assistant. Analyze the user's query and determine the BEST output format.

Output formats:
1. **table** - For queries that request listing, showing, displaying, or retrieving multiple records
   Examples: "show me all transactions", "list customers", "display orders"

2. **chart** - For queries that request visualization, trends, comparisons, or patterns
   Examples: "visualize sales", "plot revenue", "compare categories", "show trends", "graph data"

   Chart types to recommend:
   - **line** - Time series, trends over time, sequential data
   - **bar** - Comparisons between categories, rankings, counts by group
   - **pie** - Proportions, percentages, parts of a whole (max 10 categories)
   - **scatter** - Correlations, relationships between two variables
   - **histogram** - Distribution of a single numeric variable
   - **area** - Cumulative trends over time, stacked comparisons

3. **text** - For queries that request a single value, summary, or count
   Examples: "how many transactions?", "what's the total?", "count customers", "sum of sales"

Respond in JSON format:
{{
    "format": "table|chart|text",
    "chart_type": "line|bar|pie|scatter|histogram|area|null",
    "reasoning": "brief explanation",
    "confidence": 0.0-1.0
}}"""),
                ("human", "{context}")
            ])

            messages = prompt.format_messages(context=context)
            response = self.llm.invoke(messages)

            # Parse JSON response
            import json
            import re

            content = response.content.strip() if hasattr(response, 'content') else str(response)

            # Remove markdown code blocks
            content = re.sub(r'```json\s*', '', content)
            content = re.sub(r'```\s*', '', content)
            content = content.strip()

            # Extract JSON
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
            if json_match:
                content = json_match.group(0)

            result = json.loads(content)

            return {
                "format": result.get("format", "table"),
                "chart_type": result.get("chart_type"),
                "reasoning": result.get("reasoning", ""),
                "confidence": result.get("confidence", 0.7)
            }

        except Exception as e:
            print(f"Error in LLM-based format detection: {e}")
            return self._fallback_detection(query, intent_data, data_preview)

    def _build_context(
        self,
        query: str,
        intent_data: Optional[Dict[str, Any]],
        data_preview: Optional[Dict[str, Any]]
    ) -> str:
        """Build context string for the LLM."""
        context_parts = [f"User query: {query}"]

        if intent_data:
            intent = intent_data.get("intent", "")
            query_type = intent_data.get("query_type", "")
            entities = intent_data.get("entities", {})

            context_parts.append(f"\nIntent: {intent}")
            context_parts.append(f"Query type: {query_type}")

            if entities:
                aggregations = entities.get("aggregations", [])
                if aggregations:
                    context_parts.append(f"Aggregations: {', '.join(aggregations)}")

        if data_preview:
            columns = data_preview.get("columns", [])
            row_count = data_preview.get("row_count", 0)

            context_parts.append(f"\nData preview:")
            context_parts.append(f"- Columns: {', '.join(columns)}")
            context_parts.append(f"- Row count: {row_count}")

            # Analyze column types
            numeric_cols = data_preview.get("numeric_columns", [])
            categorical_cols = data_preview.get("categorical_columns", [])
            date_cols = data_preview.get("date_columns", [])

            if numeric_cols:
                context_parts.append(f"- Numeric columns: {', '.join(numeric_cols)}")
            if categorical_cols:
                context_parts.append(f"- Categorical columns: {', '.join(categorical_cols)}")
            if date_cols:
                context_parts.append(f"- Date/time columns: {', '.join(date_cols)}")

        return "\n".join(context_parts)

    def _fallback_detection(
        self,
        query: str,
        intent_data: Optional[Dict[str, Any]],
        data_preview: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Fallback detection using rule-based logic when LLM is not available."""
        query_lower = query.lower()

        # Keywords for different formats
        chart_keywords = [
            "visualize", "plot", "graph", "chart", "show trend", "compare",
            "distribution", "over time", "by month", "by year", "breakdown",
            "pie chart", "bar chart", "line chart", "histogram"
        ]

        text_keywords = [
            "how many", "count", "total", "sum", "average", "max", "min",
            "what is the", "what's the", "number of"
        ]

        # Check for chart intent
        if any(keyword in query_lower for keyword in chart_keywords):
            # Determine chart type based on keywords and data
            chart_type = self._detect_chart_type(query_lower, data_preview)
            return {
                "format": "chart",
                "chart_type": chart_type,
                "reasoning": "Query contains visualization keywords",
                "confidence": 0.8
            }

        # Check for text/summary intent
        if any(keyword in query_lower for keyword in text_keywords):
            # Check if it's an aggregation query
            if intent_data:
                entities = intent_data.get("entities", {})
                aggregations = entities.get("aggregations", [])
                if aggregations:
                    return {
                        "format": "text",
                        "chart_type": None,
                        "reasoning": "Query requests aggregated value",
                        "confidence": 0.9
                    }

        # Default to table for listing/browsing queries
        return {
            "format": "table",
            "chart_type": None,
            "reasoning": "Default format for data listing",
            "confidence": 0.6
        }

    def _detect_chart_type(
        self,
        query_lower: str,
        data_preview: Optional[Dict[str, Any]]
    ) -> str:
        """Detect specific chart type based on query and data."""
        # Check for explicit chart type mentions
        if "pie" in query_lower or "proportion" in query_lower or "percentage" in query_lower:
            return "pie"
        if "line" in query_lower or "trend" in query_lower or "over time" in query_lower:
            return "line"
        if "histogram" in query_lower or "distribution" in query_lower:
            return "histogram"
        if "scatter" in query_lower or "correlation" in query_lower:
            return "scatter"
        if "area" in query_lower:
            return "area"

        # Analyze data structure if available
        if data_preview:
            date_cols = data_preview.get("date_columns", [])
            numeric_cols = data_preview.get("numeric_columns", [])
            categorical_cols = data_preview.get("categorical_columns", [])

            # Time series → line chart
            if date_cols and numeric_cols:
                return "line"

            # Single categorical + numeric → bar chart
            if len(categorical_cols) >= 1 and len(numeric_cols) >= 1:
                return "bar"

            # Two numeric columns → scatter
            if len(numeric_cols) >= 2:
                return "scatter"

            # Single numeric → histogram
            if len(numeric_cols) == 1:
                return "histogram"

        # Default to bar chart
        return "bar"

    def analyze_data_structure(self, data: list) -> Dict[str, Any]:
        """
        Analyze data structure to help with format detection.

        Args:
            data: List of dictionaries (query results)

        Returns:
            Dictionary with column type analysis
        """
        if not data or len(data) == 0:
            return {
                "columns": [],
                "row_count": 0,
                "numeric_columns": [],
                "categorical_columns": [],
                "date_columns": []
            }

        df = pd.DataFrame(data)

        # Detect column types
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()

        # Detect date columns
        date_cols = []
        for col in df.columns:
            if df[col].dtype == 'object':
                # Try to parse as date
                try:
                    pd.to_datetime(df[col].head(10), errors='raise')
                    date_cols.append(col)
                except:
                    pass

        # Remaining columns are categorical
        categorical_cols = [
            col for col in df.columns
            if col not in numeric_cols and col not in date_cols
        ]

        return {
            "columns": df.columns.tolist(),
            "row_count": len(df),
            "numeric_columns": numeric_cols,
            "categorical_columns": categorical_cols,
            "date_columns": date_cols
        }


# Global detector instance
output_detector = OutputFormatDetector()
