from fastapi import Body
from fastapi import Query, HTTPException
from contextlib import closing
from fastapi import APIRouter
from app.db import get_connection

search_router = APIRouter()

@search_router.get("/search")
def search(word: str = Query(..., min_length=1, max_length=1000)):
    if not word.strip():
        raise HTTPException(422, "Query cannot be empty")
    with closing(get_connection()) as conn, closing(conn.cursor()) as cursor:
        get_query = """ select id,date,raw_text from journal_entries """
        params = []
        if word is not None:
            pattern = "%"+ word +"%"
            params.append(pattern)
            get_query += " where raw_text ilike %s "

        cursor.execute(get_query + " ORDER BY date DESC, id DESC LIMIT 100", tuple(params))
        tuple_rows = cursor.fetchall()

        search_list = []
        for id_value,date_value,raw_text_value in tuple_rows:
            dict_row = {}
            dict_row["id"] = id_value
            dict_row["date"] = date_value
            dict_row["raw_text"] = raw_text_value
            search_list.append(dict_row)

    return search_list

@search_router.post("/search")
def post_search(word: str = Body(..., embed=True, min_length=1, max_length=1000)):
    return search(word)
