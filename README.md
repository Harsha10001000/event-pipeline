# Event Pipeline

A Python event pipeline built to study how backend systems behave under load:
bounded queues, backpressure, parallel workers, and the difference between
waiting work and CPU work. Measured on an Android phone (Termux, Python).

## Status

- [x] Bounded queue with backpressure (`Program.py`)
- [x] Parallel workers with threads, benchmarked on waiting and CPU work (`Workers.py`)
- [ ] Processes for CPU work
- [x] PostgreSQL batch inserts benchmark (`Batch_pg.py`)
- [ ] Retries and a dead-letter queue
- [ ] RabbitMQ in place of the in-memory queue
- [ ] Queue size and memory monitoring

## 1. Backpressure

A producer adds 3 events per round and a consumer finishes 2, so the queue
would grow by 1 every round. The producer checks the queue size before every
add and stops at `MAX_SIZE`.

| MAX_SIZE | Queue size in stable rounds | Events added per round |
|----------|-----------------------------|------------------------|
| 10 | 8 | 2 |
| 5 | 3 | 2 |

The queue size in stable rounds is `MAX_SIZE - 2`. Without the limit the queue
grows without end (100 events after 100 rounds), and memory grows with it.

## 2. Workers: threads on waiting work vs CPU work

40 events per run. Waiting work is a 0.05 s sleep per event (like a database
save). CPU work is a loop of 200,000 additions per event.

| Workers | Waiting work (s) | Events/sec | CPU work (s) | Events/sec |
|---------|------------------|------------|--------------|------------|
| 1 | 2.02 | 19.8 | 0.93 | 43.0 |
| 2 | 1.02 | 39.2 | 2.20 | 18.2 |
| 3 | 0.72 | 55.6 | 2.09 | 19.1 |
| 4 | 0.51 | 78.4 | 2.33 | 17.2 |



**Findings**

- Waiting work scales with threads. While one worker waits, the others run.
  Time follows the number of events per worker: 10 events x 0.05 s = 0.5 s
  with 4 workers.
- CPU work gets slower with more threads: 4 workers took about 2.5 times
  longer than 1. Python runs only one thread of Python code at a time, so the
  threads add switching cost and no speed.
- Decision: use threads (or async) for workers that mostly wait on a
  database or network. Use separate processes for CPU-heavy work.

## 3. CPU work: threads vs processes (40 events)

| Workers | Threads (s) | Processes (s) | Processes events/sec |
|---------|-------------|---------------|----------------------|
| 1 | 0.93 | 1.01 | 39.6 |
| 2 | 2.20 | 0.48 | 83.3 |
| 3 | 2.09 | 0.40 | 100.0 |
| 4 | 2.33 | 0.30 | 133.3 |

With 4 processes, CPU work finished about 3.4 times faster than with 1,
while 4 threads were about 2.5 times slower. Processes start with a small
cost, so they only pay off when the work is big enough.

g

## 4. PostgreSQL: batch size vs write speed

5000 events saved to PostgreSQL 16 (container on a Steam Deck), one connection,
one commit per batch. Row count checked after every run.

| Batch size | Seconds | Events/sec |
|------------|---------|------------|
| 1 | 19.81 | 252 |
| 10 | 0.86 | 5,843 |
| 100 | 0.12 | 42,247 |
| 500 | 0.08 | 61,787 |

- One-row inserts spend most of their time waiting for the database to
  confirm each commit. Batching waits once per batch.
- Batch 500 was only about 1.5x faster than batch 100, so the gain flattens.
- Decision: batch size of about 100 to 500. Larger batches hold more events
  in memory and mean more retries if a write fails.
- Limits: one connection and one local database, so this does not show
  concurrent writers or connection pool pressure.
  
## Run it

```bash
python Program.py    # backpressure demo
python Workers.py    # threads benchmark
python Process.py    # threads vs processes
python Batch_pg.py
```

## Next

- Store events in PostgreSQL and measure batch size against throughput
- Add retries, a dead-letter queue and queue health loggin
