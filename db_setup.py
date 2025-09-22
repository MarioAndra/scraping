import sqlite3
import os

def setup_database():
    # Create database directory if it doesn't exist
    os.makedirs('data', exist_ok=True)
    
    # Connect to SQLite database (will be created if it doesn't exist)
    conn = sqlite3.connect('data/scraper_logs.db', detect_types=sqlite3.PARSE_DECLTYPES)
    conn.text_factory = str
    cursor = conn.cursor()
    
    # Create table for search logs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS search_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        keyword TEXT,
        website TEXT,
        search_engine TEXT,
        browser TEXT,
        status TEXT,
        details TEXT
    )
    ''')
    
    # Create table for visit logs
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS visit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        search_id INTEGER,
        timestamp TEXT,
        url TEXT,
        status TEXT,
        duration INTEGER,
        FOREIGN KEY (search_id) REFERENCES search_logs (id)
    )
    ''')
    
    conn.commit()
    conn.close()
    
    print("Database setup complete.")

if __name__ == "__main__":
    setup_database()