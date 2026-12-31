from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from app.db import get_connection

analyzer = SentimentIntensityAnalyzer()


conn = get_connection()
cursor = conn.cursor()

get_query = """SELECT j.* FROM journal_entries j LEFT JOIN entry_features e ON e.entry_id=j.id WHERE e.sentiment IS NULL"""
cursor.execute(get_query)

tuple_rows = cursor.fetchall()

insert_query = """INSERT INTO entry_features (entry_id,sentiment) VALUES (%s, %s) ON CONFLICT (entry_id) DO UPDATE SET sentiment=EXCLUDED.sentiment WHERE entry_features.sentiment IS NULL;"""

for id_value,dayone_id,date,raw_text_value,raw_json,created_at in tuple_rows:

    entry_id = id_value
    scores = analyzer.polarity_scores(raw_text_value)
    compound_score  = scores["compound"]
    cursor.execute(insert_query,(entry_id,compound_score))


conn.commit()
cursor.close()
conn.close()
