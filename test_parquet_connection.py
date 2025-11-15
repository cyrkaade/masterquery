"""Test script to verify Parquet file connection."""
import os
from dotenv import load_dotenv

load_dotenv()

# Test if we can import and use DuckDB
try:
    import duckdb
    print("[OK] DuckDB imported successfully")
except ImportError as e:
    print(f"[ERROR] Failed to import DuckDB: {e}")
    print("  Run: pip install duckdb")
    exit(1)

# Test if Parquet file exists
parquet_path = os.getenv("PARQUET_FILE_PATH", "example_dataset.parquet")
if not os.path.isabs(parquet_path):
    parquet_path = os.path.join(os.getcwd(), parquet_path)

if os.path.exists(parquet_path):
    print(f"[OK] Parquet file found: {parquet_path}")
else:
    print(f"[ERROR] Parquet file not found: {parquet_path}")
    exit(1)

# Test DuckDB connection
try:
    conn = duckdb.connect()
    print("[OK] DuckDB connection created")
    
    # Test reading Parquet file
    result = conn.execute(f"SELECT COUNT(*) FROM read_parquet('{parquet_path}')").fetchone()
    print(f"[OK] Parquet file readable: {result[0]:,} rows")
    
    # Test creating view
    conn.execute(f"CREATE VIEW transactions AS SELECT * FROM read_parquet('{parquet_path}')")
    print("[OK] View 'transactions' created")
    
    # Test a simple query
    sample = conn.execute("SELECT * FROM transactions LIMIT 5").fetchdf()
    print(f"[OK] Sample query successful: {len(sample)} rows")
    print(f"  Columns: {', '.join(sample.columns.tolist()[:5])}...")
    
    # Test schema info
    try:
        schema = conn.execute("DESCRIBE SELECT * FROM transactions LIMIT 1").fetchdf()
        print(f"[OK] Schema info available: {len(schema)} columns")
    except:
        print("  (Schema info fallback will be used)")
    
    conn.close()
    print("\n[SUCCESS] All tests passed! Parquet connection is working.")
    
except Exception as e:
    print(f"✗ Error testing Parquet connection: {e}")
    import traceback
    traceback.print_exc()
    exit(1)

