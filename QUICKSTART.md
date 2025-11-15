# Quick Start Guide

## Minimum Setup (Testing Without Database)

For quick testing, you can set up the application without a real database connection initially.

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Environment
Create a `.env` file with at least:
```env
OPENAI_API_KEY=your_openai_api_key_here
DATABASE_TYPE=postgresql
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=test_db
DATABASE_USER=postgres
DATABASE_PASSWORD=password
```

**Note:** The application will start even if the database connection fails, but queries won't work until a valid database is configured.

### 3. Start Backend
```bash
# Windows
start_backend.bat

# Linux/Mac
./start_backend.sh
```

The backend will be available at `http://localhost:8000`

### 4. Start Frontend
In a new terminal:
```bash
# Windows
start_frontend.bat

# Linux/Mac
./start_frontend.sh
```

The frontend will open at `http://localhost:8501`

## Testing the Application

1. Open the Streamlit frontend in your browser
2. Check API health using the sidebar button
3. Try example queries like:
   - "Show me all transactions"
   - "Count the number of users"
   - "What is the total revenue?"

## Database Setup Examples

### PostgreSQL
```env
DATABASE_TYPE=postgresql
DATABASE_HOST=localhost
DATABASE_PORT=5432
DATABASE_NAME=mastercard_db
DATABASE_USER=postgres
DATABASE_PASSWORD=your_password
```

### MySQL
```env
DATABASE_TYPE=mysql
DATABASE_HOST=localhost
DATABASE_PORT=3306
DATABASE_NAME=mastercard_db
DATABASE_USER=root
DATABASE_PASSWORD=your_password
```

### Snowflake
```env
DATABASE_TYPE=snowflake
SNOWFLAKE_ACCOUNT=your_account
SNOWFLAKE_WAREHOUSE=your_warehouse
SNOWFLAKE_DATABASE=your_database
SNOWFLAKE_SCHEMA=PUBLIC
DATABASE_USER=your_user
DATABASE_PASSWORD=your_password
```

## Troubleshooting

### Backend won't start
- Check if port 8000 is available
- Verify Python version (3.8+)
- Check that all dependencies are installed

### Frontend can't connect to backend
- Ensure backend is running on port 8000
- Check the API URL in the sidebar settings
- Verify CORS settings if accessing from different origin

### Database connection fails
- Verify database credentials in `.env`
- Ensure database server is running
- Check network connectivity to database host
- For Snowflake, verify account name format

### OpenAI API errors
- Verify `OPENAI_API_KEY` is set correctly
- Check API key has sufficient credits
- Ensure internet connection for API calls

## Next Steps

1. Configure your database connection
2. Load database schema using the sidebar button
3. Start querying your data in natural language!

