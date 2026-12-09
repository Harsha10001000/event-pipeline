import threading
import time
from collections import deque

EVENTS = 40
WORK_TIME = 0.05


def wait_work():
    time.sleep(WORK_TIME)


def cpu_work():
    total = 0
    for i in range(200000):
        total += i


def worker(queue, lock, work):
    while True:
        with lock:
            if len(queue) == 0:
                return
            event = queue.popleft()
        work()


def run(worker_count, work):
    queue = deque()
    for i in range(1, EVENTS + 1):
        queue.append("event" + str(i))

    lock = threading.Lock()
    threads = []
    for n in range(worker_count):
        t = threading.Thread(target=worker, args=(queue, lock, work))
        threads.append(t)

    start = time.time()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return time.time() - start


for work in (wait_work, cpu_work):
    print(work.__name__)
    for count in (1, 2, 3, 4):
        seconds = run(count, work)
        print(" ", count, "worker(s):", round(seconds, 2), "seconds")