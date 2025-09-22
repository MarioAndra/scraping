import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv('DB_HOST', 'localhost'),
        database=os.getenv('DB_NAME', 'scraper_db'),
        user=os.getenv('DB_USER', 'postgres'),
        password=os.getenv('DB_PASSWORD', '')
    )

def setup_database():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create table for search logs with enhanced tracking
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS search_logs (
        id SERIAL PRIMARY KEY,
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        keyword TEXT,
        website TEXT,
        search_engine TEXT,
        browser TEXT,
        status TEXT,
        details TEXT,
        total_links_found INTEGER DEFAULT 0,
        successful_visits INTEGER DEFAULT 0,
        failed_visits INTEGER DEFAULT 0
    )
    """)
    
    # Create table for visit logs with detailed error tracking
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS visit_logs (
        id SERIAL PRIMARY KEY,
        search_id INTEGER REFERENCES search_logs(id),
        timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        url TEXT,
        status TEXT,
        duration INTEGER,
        error_type TEXT,
        error_details TEXT,
        is_success BOOLEAN DEFAULT FALSE
    )
    """)
    
    # Create table for error statistics
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS error_stats (
        id SERIAL PRIMARY KEY,
        error_type TEXT UNIQUE,
        occurrence_count INTEGER DEFAULT 1,
        last_occurrence TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        first_occurrence TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)
    
    conn.commit()
    cursor.close()
    conn.close()
    
    print("PostgreSQL database setup complete.")

if __name__ == "__main__":
    setup_database()