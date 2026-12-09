from collections import deque

queue = deque()
MAX_SIZE = 5

def produce(count):
    added = 0
    for i in range(count):
        if len(queue) >= MAX_SIZE:
            break              # queue full: producer must stop
        queue.append("event")
        added += 1
    return added

def consume(count):
    done = 0
    for i in range(count):
        if len(queue) == 0:
            break              # nothing to process
        queue.popleft()
        done += 1
    return done

for round_number in range(1, 101):
    added = produce(3)
    done = consume(2)
    print(round_number, "added", added, "done", done, "queue", len(queue))