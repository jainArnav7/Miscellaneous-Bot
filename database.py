import sqlite3

def init_db():
    conn = sqlite3.connect('xota_scores.db')
    c = conn.cursor()
    # Create table for 2048 scores
    c.execute('''CREATE TABLE IF NOT EXISTS scores_2048 (
                 user_id INTEGER PRIMARY KEY,
                 username TEXT,
                 score INTEGER)''')
    conn.commit()
    conn.close()

def update_score(user_id, username, score):
    conn = sqlite3.connect('xota_scores.db')
    c = conn.cursor()
    c.execute("SELECT score FROM scores_2048 WHERE user_id = ?", (user_id,))
    result = c.fetchone()
    
    is_high_score = False
    
    if result is None:
        c.execute("INSERT INTO scores_2048 VALUES (?, ?, ?)", (user_id, username, score))
        is_high_score = True
    elif score > result[0]:
        c.execute("UPDATE scores_2048 SET score = ?, username = ? WHERE user_id = ?", (score, username, user_id))
        is_high_score = True
    
    conn.commit()
    conn.close()
    return is_high_score

def get_leaderboard():
    conn = sqlite3.connect('xota_scores.db')
    c = conn.cursor()
    c.execute("SELECT username, score FROM scores_2048 ORDER BY score DESC LIMIT 10")
    data = c.fetchall()
    conn.close()
    return data