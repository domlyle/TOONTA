import sqlite3

def setup_database():
    """
    Initializes the SQLite database and creates necessary tables.
    Returns the connection object.
    """
    conn = sqlite3.connect('toonta_app.db')
    cursor = conn.cursor()
    
    # Create the main table for storing flashcards
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS cards (
            card_id INTEGER PRIMARY KEY AUTOINCREMENT,
            main_category TEXT NOT NULL,
            sub_category TEXT NOT NULL,
            front_content TEXT NOT NULL,
            back_content TEXT NOT NULL,
            difficulty_factor REAL DEFAULT 2.5,
            mastery_level INTEGER DEFAULT 0,
            next_review_date DATE
        )
    ''')
    
    # Create a table for storing user profiles
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            course TEXT NOT NULL
        )
    ''')

    # Safely add streak tracking columns to the existing users table
    try:
        cursor.execute("ALTER TABLE users ADD COLUMN last_study_date TEXT")
        cursor.execute("ALTER TABLE users ADD COLUMN current_streak INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        # If the columns already exist, we just ignore the error and pass!
        pass

    # Create a table for storing contest leaderboard results
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS leaderboard (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_name TEXT NOT NULL,
            score INTEGER NOT NULL,
            total_items INTEGER NOT NULL
        )
    ''')
    
    # Safely add the new total_time column to the existing table
    try:
        cursor.execute("ALTER TABLE leaderboard ADD COLUMN total_time REAL DEFAULT 0.0")
    except sqlite3.OperationalError:
        # If the column already exists, SQLite throws an error. We just ignore it and pass!
        pass
    
    conn.commit()
    return conn