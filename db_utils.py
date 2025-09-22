import sqlite3
import pandas as pd

def get_db_connection():
    conn = sqlite3.connect('data/scraper_logs.db')
    conn.row_factory = sqlite3.Row
    return conn

def display_search_logs():
    conn = get_db_connection()
    df = pd.read_sql_query("""
        SELECT 
            id,
            timestamp,
            keyword,
            website,
            search_engine,
            browser,
            status,
            details
        FROM search_logs
        ORDER BY timestamp DESC
    """, conn)
    conn.close()
    return df

def display_visit_logs():
    conn = get_db_connection()
    df = pd.read_sql_query("""
        SELECT 
            v.id,
            v.search_id,
            v.timestamp,
            v.url,
            v.status,
            v.duration,
            s.keyword
        FROM visit_logs v
        LEFT JOIN search_logs s ON v.search_id = s.id
        ORDER BY v.timestamp DESC
    """, conn)
    conn.close()
    return df

def display_all_logs():
    print("\n=== Search Logs ===")
    search_logs = display_search_logs()
    print(search_logs.to_string(index=False))
    
    print("\n=== Visit Logs ===")
    visit_logs = display_visit_logs()
    print(visit_logs.to_string(index=False))

if __name__ == "__main__":
    display_all_logs()