import time
from multiprocessing import Pool

EVENTS = 40


def cpu_work(event_number):
    total = 0
    for i in range(200000):
        total += i


if __name__ == "__main__":
    for count in (1, 2, 3, 4):
        start = time.time()
        with Pool(count) as pool:
            pool.map(cpu_work, range(EVENTS))
        seconds = time.time() - start
        print(count, "process(es):", round(seconds, 2), "seconds")