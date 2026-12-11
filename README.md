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
- [x] RabbitMQ producer and workers (`producer.py`, `worker.py`, `timed_worker.py`)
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
  



## 5. RabbitMQ: consumer scaling

40 events, each takes 0.5 s of simulated work. One producer, N workers, one
durable queue (RabbitMQ 3 in a container). Workers acknowledge each event after
finishing it and take one unfinished event at a time.

| Workers | Events per worker | Time (s) | Events/sec |
|---------|-------------------|----------|------------|
| 1 | 40 | 20.06 | 2.0 |
| 2 | 20 / 20 | 10.03 | 4.0 |
| 3 | 14 / 13 / 13 | 7.02 | 5.7 |

- Time falls in proportion to the busiest worker's share of events, because the
  work is waiting. With 3 workers the busiest takes 14 events, so 7.0 s.
- RabbitMQ shared the events between workers with no code of my own.
- Events are acknowledged after processing, so an event held by a worker that
  crashes goes back to the queue.
- Limits: one machine, one queue, simulated work, local test credentials.

### Run it

### 1. Parts that need only Python

```bash
python Program.py    # backpressure demo
python Workers.py    # threads benchmark
python Process.py    # threads vs processes
```

### 2. Parts that need PostgreSQL or RabbitMQ

Requirements: Python 3, Podman (or Docker), and the packages `psycopg2-binary`
and `pika`.

```bash
python3 -m venv ~/pgenv
source ~/pgenv/bin/activate
pip install psycopg2-binary pika
```

Start PostgreSQL:

```bash
podman run -d --name pg \
  -e POSTGRES_PASSWORD=devpass \
  -p 5432:5432 \
  -v pgdata:/var/lib/postgresql/data \
  docker.io/library/postgres:16
```

Start RabbitMQ (dashboard at http://localhost:15672):

```bash
podman run -d --name rabbit \
  -e RABBITMQ_DEFAULT_USER=dev \
  -e RABBITMQ_DEFAULT_PASS=devpass \
  -p 5672:5672 -p 15672:15672 \
  docker.io/library/rabbitmq:3-management
```

The passwords are throwaway values for a local test setup. Do not use them
anywhere else.

PostgreSQL batch insert benchmark:

```bash
python Batch_pg.py
```

RabbitMQ consumer scaling test (reset the queue before each run):

```bash
podman exec rabbit rabbitmqctl purge_queue events
python producer.py                       # sends 40 events
python timed_worker.py                   # 1 worker
```

For 2 workers, use this as the last line instead:

```bash
python timed_worker.py & python timed_worker.py & wait
```

Each worker prints how many events it processed and for how long.

### Stop and restart the containers

```bash
podman stop pg rabbit
podman start pg rabbit
```

