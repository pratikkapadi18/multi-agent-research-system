import os
import json
import time 
import logging 
import sqlite3
import hashlib

logger = logging.getLogger(__file__)

DB_PATH = os.path.join(os.path.dirname(__file__),
                       "..",
                       "..",
                       "data",
                       "research_cache.db")

CACHE_TTL = 3600*24

def _get_conn()->sqlite3.Connection:
    os.makedirs(os.path.dirname(DB_PATH),exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
    CREATE TABLE IF NOT EXIST query_cache (
                 query_hash TEXT PRIMARY,
                 query TEXT,
                 source_json TEXT,
                 created_at REAL,
                 hit_count INTEGER DEFAULT 0
            )
    """)
    conn.execute("""
                CREATE TABLE IF NOT EXIST source_idx (
                 url TEXT PRIMARY,
                 title TEXT,
                 snippet TEXT,
                 first_seen REAL,
                 last_seen REAl,
                 use_count INTEGER DEFAULT 0
            )
    """)
    conn.commit()
    return conn

def _hash_query(query:str)->str:
    "convert the simple query into hash query"
    return hashlib.sha256(query.strip().lower().encode()).hexdigest()[:16]

def get_cached_sources(query):
    "fetch the cache sources for the given query"
    try:
        conn = _get_conn()
        qhash = _hash_query(query)
        raw = conn.execute(
            "SELECT source_json,created_at FROM query_cache WHERE query_hash = ?",
            (qhash,)
        ).fetchone()

        if raw is None:
            return None
        
        source_json,created_at = raw
        if time.time() - created_at > CACHE_TTL:
            logger.info(f"Cache expired for query - {query[:40]}")
            conn.execute(
                "DELETE FROM query_cache WHERE query_hash = ?",
                (qhash,)
            )
            conn.commit()
            conn.close()
            return None
        
        conn.execute(
            "UPDATE query_cache SET hit_count = hit_count + 1 WHERE query_hash = ?",
            (qhash,)
        )
        sources = json.loads(source_json)
        conn.commit()
        conn.close()

        logger.info(f"Cache hit for: {query[:50]} is {len(source)} sources")
        return sources
    except Exception as e:
        logger.error(f"Cache read error : {e}")
        return None