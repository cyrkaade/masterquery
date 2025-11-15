# Mastercard Query Chatbot

An intelligent chatbot system that translates natural language queries into SQL and retrieves data from databases.

## Features

- **Natural Language Processing**: Understands user queries in plain English
- **SQL Translation**: Converts natural language to SQL queries
- **Parquet File Support**: Primary data source - queries Parquet files directly using DuckDB
- **Multi-Database Support**: Also works with PostgreSQL, MySQL, Snowflake, and SQLite
- **Flexible Output**: Returns data as text, tables, or charts
- **Error Handling**: Gracefully handles ambiguous or invalid queries
- **Audit Logging**: Logs all interactions for analysis and improvement

## Setup

### Prerequisites
- Python 3.8 or higher
- Parquet file with transaction data (default: `example_dataset.parquet`)
- OpenAI API key (for NLP features)
- Optional: PostgreSQL, MySQL, or Snowflake database (if not using Parquet)

### Installation

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Download spaCy language model (optional, for advanced NLP):**
```bash
python -m spacy download en_core_web_sm
```

3. **Configure environment variables:**
```bash
# Copy the example file
cp .env.example .env

# Edit .env with your settings:
# - DATABASE_TYPE=parquet (default, uses Parquet files)
# - PARQUET_FILE_PATH=example_dataset.parquet (path to your Parquet file)
# - OpenAI API key (OPENAI_API_KEY)
```

4. **Start the backend server:**
```bash
# Windows
start_backend.bat

# Linux/Mac
chmod +x start_backend.sh
./start_backend.sh

# Or manually:
cd backend
uvicorn main:app --reload
```

5. **Start the frontend (in a new terminal):**
```bash
# Windows
start_frontend.bat

# Linux/Mac
chmod +x start_frontend.sh
./start_frontend.sh

# Or manually:
streamlit run frontend/app.py
```

6. **Access the application:**
- Frontend: http://localhost:8501
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Project Structure

```
masterquery/
├── backend/
│   ├── main.py              # FastAPI application
│   ├── nlp_engine.py        # NLP processing
│   ├── query_translator.py  # SQL query generation
│   ├── database.py          # Database connector
│   ├── formatter.py         # Response formatting
│   └── logger.py            # Logging system
├── frontend/
│   └── app.py               # Streamlit interface
├── logs/                    # Log files
└── requirements.txt
```

## Usage

1. Start the backend server
2. Open the Streamlit frontend
3. Enter your natural language query (e.g., "Show me all transactions from last month")
4. View results in text, table, or chart format

## Configuration

Edit `.env` file to configure:
- Database connection details
- OpenAI API key for NLP
- Logging settings

