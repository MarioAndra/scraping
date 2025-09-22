import psycopg2
import pandas as pd
from pg_setup import get_db_connection

def log_search(keyword, website, search_engine, browser, status, details, total_links=0):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO search_logs 
        (keyword, website, search_engine, browser, status, details, total_links_found)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (keyword, website, search_engine, browser, status, details, total_links))
    
    search_id = cursor.fetchone()[0]
    conn.commit()
    cursor.close()
    conn.close()
    return search_id

def log_visit(search_id, url, status, duration, error_type=None, error_details=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    is_success = status == 'success'
    
    # Log visit
    cursor.execute("""
        INSERT INTO visit_logs 
        (search_id, url, status, duration, error_type, error_details, is_success)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (search_id, url, status, duration, error_type, error_details, is_success))
    
    # Update success/failure counts in search_logs
    if is_success:
        cursor.execute("""
            UPDATE search_logs 
            SET successful_visits = successful_visits + 1
            WHERE id = %s
        """, (search_id,))
    else:
        cursor.execute("""
            UPDATE search_logs 
            SET failed_visits = failed_visits + 1
            WHERE id = %s
        """, (search_id,))
        
        # Update error statistics
        if error_type:
            cursor.execute("""
                INSERT INTO error_stats (error_type, occurrence_count)
                VALUES (%s, 1)
                ON CONFLICT (error_type)
                DO UPDATE SET 
                    occurrence_count = error_stats.occurrence_count + 1,
                    last_occurrence = CURRENT_TIMESTAMP
            """, (error_type,))
    
    conn.commit()
    cursor.close()
    conn.close()

def get_error_statistics():
    conn = get_db_connection()
    df = pd.read_sql_query("""
        SELECT 
            error_type,
            occurrence_count,
            first_occurrence,
            last_occurrence
        FROM error_stats
        ORDER BY occurrence_count DESC
    """, conn)
    conn.close()
    return df

def get_success_rate():
    conn = get_db_connection()
    df = pd.read_sql_query("""
        SELECT 
            COUNT(*) as total_searches,
            SUM(successful_visits) as total_successful_visits,
            SUM(failed_visits) as total_failed_visits,
            ROUND(CAST(SUM(successful_visits) AS FLOAT) / 
                  NULLIF(SUM(successful_visits + failed_visits), 0) * 100, 2) as success_rate
        FROM search_logs
    """, conn)
    conn.close()
    return df