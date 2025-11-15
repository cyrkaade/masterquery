"""Streamlit frontend for Mastercard Query Chatbot."""
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from typing import Dict, Any
import time

# Page configuration
st.set_page_config(
    page_title="Mastercard Query Chatbot",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API endpoint
API_BASE_URL = "http://localhost:8000"

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "api_url" not in st.session_state:
    st.session_state.api_url = API_BASE_URL

def check_api_health() -> bool:
    """Check if API is available."""
    try:
        response = requests.get(f"{st.session_state.api_url}/health", timeout=2)
        return response.status_code == 200
    except:
        return False

def get_schema_info() -> Dict[str, Any]:
    """Get database schema information."""
    try:
        response = requests.get(f"{st.session_state.api_url}/schema", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {}
    except:
        return {}

def process_query(query: str, format_type: str = "auto") -> Dict[str, Any]:
    """Send query to API and get response."""
    try:
        payload = {
            "query": query,
            "format_type": format_type,
            "max_rows": 1000
        }
        response = requests.post(
            f"{st.session_state.api_url}/query",
            json=payload,
            timeout=30
        )
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "success": False,
                "error": f"API Error: {response.status_code} - {response.text}"
            }
    except requests.exceptions.RequestException as e:
        return {
            "success": False,
            "error": f"Connection error: {str(e)}"
        }

def display_response(response_data: Dict[str, Any]):
    """Display formatted response based on type."""
    response = response_data.get("response", {})
    response_type = response.get("type", "text")
    
    if response_type == "error":
        st.error(f"❌ {response.get('content', 'An error occurred')}")
        if st.expander("Technical Details"):
            st.code(response.get("technical_error", ""))
        return
    
    if response_type == "text":
        st.success("✅ Query executed successfully")
        st.text(response.get("content", ""))
        if response.get("data"):
            st.dataframe(pd.DataFrame(response["data"]))
    
    elif response_type == "table":
        st.success("✅ Query executed successfully")
        content = response.get("content")
        if content is not None:
            # Content is now a list of dicts, convert to DataFrame for display
            df = pd.DataFrame(content)
            st.dataframe(df, use_container_width=True)
            st.caption(f"📊 {response.get('row_count', 0)} rows returned")
        else:
            st.info("No data to display")
    
    elif response_type == "chart":
        st.success("✅ Query executed successfully")
        df = pd.DataFrame(response.get("data", []))

        if df.empty:
            st.info("No data available for visualization")
            return

        chart_type = response.get("chart_type", "bar")
        numeric_cols = response.get("numeric_columns", [])
        categorical_cols = response.get("categorical_columns", [])
        date_cols = response.get("date_columns", [])

        col1, col2 = st.columns([3, 1])

        with col1:
            try:
                # Line chart - for time series data
                if chart_type == "line":
                    x_col = response.get("suggested_x", date_cols[0] if date_cols else df.columns[0])
                    y_col = response.get("suggested_y", numeric_cols[0] if numeric_cols else df.columns[1])
                    fig = px.line(df, x=x_col, y=y_col, title=f"{y_col} over {x_col}", markers=True)
                    st.plotly_chart(fig, use_container_width=True)

                # Bar chart - for categorical comparisons
                elif chart_type == "bar":
                    x_col = response.get("suggested_x", categorical_cols[0] if categorical_cols else df.columns[0])
                    y_col = response.get("suggested_y", numeric_cols[0] if numeric_cols else df.columns[1])
                    fig = px.bar(df, x=x_col, y=y_col, title=f"{y_col} by {x_col}")
                    st.plotly_chart(fig, use_container_width=True)

                # Pie chart - for proportions
                elif chart_type == "pie":
                    names_col = response.get("suggested_names", categorical_cols[0] if categorical_cols else df.columns[0])
                    values_col = response.get("suggested_values", numeric_cols[0] if numeric_cols else df.columns[1])
                    fig = px.pie(df, names=names_col, values=values_col, title=f"{values_col} by {names_col}")
                    st.plotly_chart(fig, use_container_width=True)

                # Scatter plot - for correlations
                elif chart_type == "scatter":
                    x_col = response.get("suggested_x", numeric_cols[0] if len(numeric_cols) >= 1 else df.columns[0])
                    y_col = response.get("suggested_y", numeric_cols[1] if len(numeric_cols) >= 2 else df.columns[1])
                    fig = px.scatter(df, x=x_col, y=y_col, title=f"{y_col} vs {x_col}")
                    st.plotly_chart(fig, use_container_width=True)

                # Area chart - for cumulative trends
                elif chart_type == "area":
                    x_col = response.get("suggested_x", date_cols[0] if date_cols else df.columns[0])
                    y_col = response.get("suggested_y", numeric_cols[0] if numeric_cols else df.columns[1])
                    fig = px.area(df, x=x_col, y=y_col, title=f"{y_col} over {x_col}")
                    st.plotly_chart(fig, use_container_width=True)

                # Histogram - for distribution
                elif chart_type == "histogram":
                    col = response.get("suggested_column", numeric_cols[0] if numeric_cols else df.columns[0])
                    fig = px.histogram(df, x=col, title=f"Distribution of {col}")
                    st.plotly_chart(fig, use_container_width=True)

                # Fallback to table
                else:
                    st.dataframe(df, use_container_width=True)

            except Exception as e:
                st.warning(f"Could not create chart: {str(e)}")
                st.dataframe(df, use_container_width=True)

        with col2:
            st.dataframe(df.head(10), use_container_width=True)
            st.caption(f"📊 {response.get('row_count', 0)} total rows")

# Sidebar
with st.sidebar:
    st.title("⚙️ Settings")
    
    # API URL configuration
    api_url = st.text_input(
        "API URL",
        value=st.session_state.api_url,
        help="Backend API endpoint URL"
    )
    st.session_state.api_url = api_url
    
    # Health check
    if st.button("Check API Health"):
        if check_api_health():
            st.success("✅ API is healthy")
        else:
            st.error("❌ API is not available")
    
    st.divider()
    
    # Schema information
    if st.button("Load Database Schema"):
        with st.spinner("Loading schema..."):
            schema = get_schema_info()
            if schema.get("success"):
                st.success("Schema loaded")
                with st.expander("View Schema"):
                    for table, info in schema.get("tables", {}).items():
                        st.subheader(f"📋 {table}")
                        cols = info.get("columns", [])
                        for col in cols:
                            st.text(f"  • {col['name']} ({col['type']})")
            else:
                st.error("Failed to load schema")
    
    st.divider()
    
    # Example queries
    st.subheader("💡 Example Queries")
    examples = [
        "Show me all transactions",
        "Count the number of transactions",
        "What is the total transaction amount?",
        "Visualize transactions over time",
        "Compare transaction amounts by category",
        "Plot the distribution of transaction amounts",
        "Show top 10 merchants by sales",
        "Graph transaction trends by month",
    ]
    
    for example in examples:
        if st.button(example, key=f"example_{example}", use_container_width=True):
            st.session_state.example_query = example
            st.rerun()  # Rerun to process the example query

# Main content
st.title("💳 Mastercard Query Chatbot")
st.markdown("Ask questions about your data in natural language!")

# Check API health on load
if not check_api_health():
    st.warning("⚠️ API is not available. Please ensure the backend server is running on port 8000.")
    st.info("Start the backend with: `uvicorn backend.main:app --reload`")

# Chat interface
user_query = st.chat_input("Enter your query here...")

# Handle example query selection (after chat_input to avoid value parameter issue)
if "example_query" in st.session_state:
    user_query = st.session_state.example_query
    del st.session_state.example_query

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        if message["role"] == "assistant" and "response_data" in message:
            display_response(message["response_data"])

# Process new query
if user_query:
    # Add user message to chat
    st.session_state.messages.append({"role": "user", "content": user_query})
    with st.chat_message("user"):
        st.markdown(user_query)
    
    # Process query
    with st.chat_message("assistant"):
        with st.spinner("Processing your query..."):
            start_time = time.time()
            result = process_query(user_query, format_type="auto")
            execution_time = result.get("execution_time_ms", 0)
        
        if result.get("success"):
            # Show SQL query
            sql_query = result.get("sql_query")
            if sql_query:
                with st.expander("🔍 View Generated SQL"):
                    st.code(sql_query, language="sql")
            
            # Display response
            display_response(result)
            
            # Show execution time
            st.caption(f"⏱️ Executed in {execution_time:.2f}ms")
            
            # Add to chat history
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Query executed successfully. {result.get('response', {}).get('row_count', 0)} rows returned.",
                "response_data": result
            })
        else:
            error_msg = result.get("error", "Unknown error occurred")
            st.error(f"❌ Error: {error_msg}")
            
            # Add to chat history
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"Error: {error_msg}",
                "response_data": result
            })

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: gray;'>
    <p>Mastercard Query Chatbot MVP | Built with FastAPI & Streamlit</p>
</div>
""", unsafe_allow_html=True)

