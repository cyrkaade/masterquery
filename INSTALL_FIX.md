# Installation Fix for Python 3.13

If you encounter Rust/Cargo compilation errors when installing DuckDB, try these solutions:

## Solution 1: Install Pre-built Wheels (Recommended)

DuckDB should have pre-built wheels, but if not available for Python 3.13, try:

```bash
# Install DuckDB from PyPI with pre-built wheels
pip install --only-binary :all: duckdb

# If that fails, try installing without version pinning
pip install duckdb pyarrow
```

## Solution 2: Use Conda (If Available)

If you're using Anaconda/Miniconda:

```bash
conda install -c conda-forge duckdb pyarrow pandas numpy
```

## Solution 3: Install Rust (If You Need to Compile)

If you must compile from source:

1. Install Rust from https://rustup.rs/
2. Add Rust to PATH
3. Then install: `pip install duckdb`

## Solution 4: Use Python 3.11 or 3.12 (Most Compatible)

Python 3.13 is very new. Consider using Python 3.11 or 3.12 for better package compatibility:

```bash
# Create a virtual environment with Python 3.11/3.12
python3.11 -m venv venv
# or
python3.12 -m venv venv

# Activate and install
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

## Quick Fix: Install Packages Individually

If the full requirements.txt fails, install packages one by one:

```bash
pip install fastapi uvicorn pydantic pydantic-settings
pip install sqlalchemy psycopg2-binary pymysql
pip install duckdb pyarrow
pip install langchain langchain-openai openai
pip install pandas numpy
pip install streamlit plotly
pip install python-dotenv python-multipart
```

## Verify Installation

After installation, test with:

```bash
python test_parquet_connection.py
```


