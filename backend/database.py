"""Database connector with support for multiple database types including Parquet files."""
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError
from typing import Dict, List, Any, Optional
import os
from dotenv import load_dotenv
import duckdb
import pandas as pd
from pathlib import Path

load_dotenv()

class DatabaseConnector:
    """Handles secure database connections and query execution."""
    
    def __init__(self):
        self.engine: Optional[Engine] = None
        self.duckdb_conn: Optional[duckdb.DuckDBPyConnection] = None
        self.db_type = os.getenv("DATABASE_TYPE", "parquet").lower()
        self.parquet_path: Optional[str] = None
        try:
            self._connect()
        except Exception as e:
            print(f"Warning: Database connection failed: {e}")
            print("Database operations will fail until connection is established.")
    
    def _get_connection_string(self) -> str:
        """Generate connection string based on database type."""
        db_type = self.db_type
        
        if db_type == "parquet":
            # Parquet files use DuckDB, not SQLAlchemy
            return "parquet"
        
        elif db_type == "sqlite":
            # SQLite for easy testing - no server required
            db_path = os.getenv("DATABASE_NAME", "mastercard.db")
            if not db_path.endswith(".db"):
                db_path = f"{db_path}.db"
            return f"sqlite:///{db_path}"
        
        elif db_type == "postgresql":
            host = os.getenv("DATABASE_HOST", "localhost")
            port = os.getenv("DATABASE_PORT", "5432")
            database = os.getenv("DATABASE_NAME", "mastercard_db")
            user = os.getenv("DATABASE_USER", "postgres")
            password = os.getenv("DATABASE_PASSWORD", "")
            return f"postgresql://{user}:{password}@{host}:{port}/{database}"
        
        elif db_type == "mysql":
            host = os.getenv("DATABASE_HOST", "localhost")
            port = os.getenv("DATABASE_PORT", "3306")
            database = os.getenv("DATABASE_NAME", "mastercard_db")
            user = os.getenv("DATABASE_USER", "root")
            password = os.getenv("DATABASE_PASSWORD", "")
            return f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
        
        elif db_type == "snowflake":
            account = os.getenv("SNOWFLAKE_ACCOUNT", "")
            user = os.getenv("DATABASE_USER", "")
            password = os.getenv("DATABASE_PASSWORD", "")
            warehouse = os.getenv("SNOWFLAKE_WAREHOUSE", "")
            database = os.getenv("SNOWFLAKE_DATABASE", "")
            schema = os.getenv("SNOWFLAKE_SCHEMA", "PUBLIC")
            return (
                f"snowflake://{user}:{password}@{account}/"
                f"{database}/{schema}?warehouse={warehouse}"
            )
        
        else:
            raise ValueError(f"Unsupported database type: {db_type}")
    
    def _connect(self):
        """Establish database connection."""
        if self.db_type == "parquet":
            # Use DuckDB for Parquet files
            parquet_path = os.getenv("PARQUET_FILE_PATH", "example_dataset.parquet")
            
            # Resolve path
            if not os.path.isabs(parquet_path):
                parquet_path = os.path.join(os.getcwd(), parquet_path)
            
            if not os.path.exists(parquet_path):
                raise FileNotFoundError(f"Parquet file not found: {parquet_path}")
            
            self.parquet_path = parquet_path
            self.duckdb_conn = duckdb.connect()
            
            # Register the parquet file as a table
            # Use the filename without extension as table name
            table_name = Path(parquet_path).stem
            self.duckdb_conn.execute(f"CREATE VIEW transactions AS SELECT * FROM read_parquet('{parquet_path}')")
            
            # Test connection
            result = self.duckdb_conn.execute("SELECT COUNT(*) FROM transactions").fetchone()
            print(f"Connected to Parquet file: {parquet_path} ({result[0]:,} rows)")
        else:
            # Traditional SQL database
            connection_string = self._get_connection_string()
            self.engine = create_engine(
                connection_string,
                pool_pre_ping=True,
                echo=False
            )
            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
    
    def execute_query(self, query: str, limit: int = 1000) -> Dict[str, Any]:
        """
        Execute a SQL query and return results.
        
        Args:
            query: SQL query string
            limit: Maximum number of rows to return
            
        Returns:
            Dictionary with results and metadata
        """
        if self.db_type == "parquet":
            if not self.duckdb_conn:
                raise ConnectionError("Parquet database not connected")
            
            try:
                # Replace table references with 'transactions' if needed
                # This handles cases where the query might reference different table names
                query_upper = query.upper()
                
                # Add LIMIT clause if not present (for safety with large datasets)
                if "LIMIT" not in query_upper and "SELECT" in query_upper:
                    if query.rstrip().endswith(";"):
                        query = query.rstrip()[:-1] + f" LIMIT {limit};"
                    else:
                        query = query.rstrip() + f" LIMIT {limit}"
                
                # Execute query
                result = self.duckdb_conn.execute(query).fetchdf()
                
                # Convert to list of dictionaries
                data = result.to_dict("records")
                
                return {
                    "success": True,
                    "columns": list(result.columns),
                    "data": data,
                    "row_count": len(data),
                    "query": query
                }
            
            except Exception as e:
                return {
                    "success": False,
                    "error": str(e),
                    "data": [],
                    "row_count": 0,
                    "query": query
                }
        else:
            # Traditional SQL database
            if not self.engine:
                raise ConnectionError("Database not connected")
            
            try:
                # Add LIMIT clause if not present (for safety)
                query_upper = query.upper().strip()
                if "LIMIT" not in query_upper and "SELECT" in query_upper:
                    # Try to add LIMIT before any semicolon or at the end
                    if query.rstrip().endswith(";"):
                        query = query.rstrip()[:-1] + f" LIMIT {limit};"
                    else:
                        query = query.rstrip() + f" LIMIT {limit}"
                
                with self.engine.connect() as conn:
                    result = conn.execute(text(query))
                    
                    # Get column names
                    columns = list(result.keys())
                    
                    # Fetch all rows
                    rows = result.fetchall()
                    
                    # Convert to list of dictionaries
                    data = [dict(zip(columns, row)) for row in rows]
                    
                    return {
                        "success": True,
                        "columns": columns,
                        "data": data,
                        "row_count": len(data),
                        "query": query
                    }
            
            except SQLAlchemyError as e:
                return {
                    "success": False,
                    "error": str(e),
                    "data": [],
                    "row_count": 0,
                    "query": query
                }
    
    def get_schema_info(self) -> Dict[str, Any]:
        """Get database schema information."""
        if self.db_type == "parquet":
            if not self.duckdb_conn:
                return {"error": "Parquet database not connected"}
            
            try:
                # Get column information from DuckDB
                # First, get a sample row to understand structure
                sample = self.duckdb_conn.execute(
                    "SELECT * FROM transactions LIMIT 1"
                ).fetchdf()
                
                # Get column types using PRAGMA or information schema
                try:
                    # Try using DESCRIBE
                    result = self.duckdb_conn.execute(
                        "DESCRIBE SELECT * FROM transactions LIMIT 1"
                    ).fetchdf()
                    columns = []
                    for _, row in result.iterrows():
                        columns.append({
                            "name": row["column_name"],
                            "type": str(row["column_type"]),
                            "nullable": True
                        })
                except:
                    # Fallback: infer from sample data
                    columns = []
                    for col in sample.columns:
                        dtype = str(sample[col].dtype)
                        # Map pandas dtypes to SQL types
                        if 'int' in dtype.lower():
                            sql_type = "INTEGER"
                        elif 'float' in dtype.lower():
                            sql_type = "DOUBLE"
                        elif 'datetime' in dtype.lower() or 'timestamp' in dtype.lower():
                            sql_type = "TIMESTAMP"
                        elif 'bool' in dtype.lower():
                            sql_type = "BOOLEAN"
                        else:
                            sql_type = "VARCHAR"
                        
                        columns.append({
                            "name": col,
                            "type": sql_type,
                            "nullable": True
                        })
                
                # Return schema in the same format as SQL databases
                return {
                    "success": True,
                    "tables": {
                        "transactions": {
                            "columns": columns
                        }
                    }
                }
            except Exception as e:
                return {
                    "success": False,
                    "error": str(e)
                }
        else:
            # Traditional SQL database
            if not self.engine:
                return {"error": "Database not connected"}
            
            try:
                inspector = inspect(self.engine)
                tables = inspector.get_table_names()
                
                schema_info = {}
                for table in tables:
                    columns = inspector.get_columns(table)
                    schema_info[table] = {
                        "columns": [
                            {
                                "name": col["name"],
                                "type": str(col["type"]),
                                "nullable": col.get("nullable", True)
                            }
                            for col in columns
                        ]
                    }
                
                return {
                    "success": True,
                    "tables": schema_info
                }
            except Exception as e:
                return {
                    "success": False,
                    "error": str(e)
                }
    
    def test_connection(self) -> bool:
        """Test if database connection is active."""
        if self.db_type == "parquet":
            try:
                if self.duckdb_conn:
                    self.duckdb_conn.execute("SELECT 1").fetchone()
                    return True
                return False
            except:
                return False
        else:
            try:
                with self.engine.connect() as conn:
                    conn.execute(text("SELECT 1"))
                return True
            except:
                return False

# Global database connector instance
db_connector = DatabaseConnector()
