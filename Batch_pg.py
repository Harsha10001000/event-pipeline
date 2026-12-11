import time
import psycopg2
from psycopg2.extras import execute_values

EVENTS = 5000

db = psycopg2.connect(
    host="localhost",
    port=5432,
    user="postgres",
    password="devpass",
    dbname="postgres",
)
cursor = db.cursor()


def new_table():
    cursor.execute("DROP TABLE IF EXISTS events")
    cursor.execute("CREATE TABLE events (id SERIAL PRIMARY KEY, name TEXT)")
    db.commit()


def one_by_one():
    for i in range(EVENTS):
        cursor.execute("INSERT INTO events (name) VALUES (%s)", ("event" + str(i),))
        db.commit()


def in_batches(batch_size):
    rows = []
    for i in range(EVENTS):
        rows.append(("event" + str(i),))
        if len(rows) == batch_size:
            execute_values(cursor, "INSERT INTO events (name) VALUES %s", rows)
            db.commit()
            rows = []
    if rows:
        execute_values(cursor, "INSERT INTO events (name) VALUES %s", rows)
        db.commit()


for batch_size in (1, 10, 100, 500):
    new_table()
    start = time.time()
    if batch_size == 1:
        one_by_one()
    else:
        in_batches(batch_size)
    seconds = time.time() - start
    cursor.execute("SELECT COUNT(*) FROM events")
    count = cursor.fetchone()[0]
    print("batch", batch_size, ":", round(seconds, 3), "seconds,", count, "rows,", round(EVENTS / seconds), "events/sec")

cursor.execute("DROP TABLE events")
db.commit()
db.close()
