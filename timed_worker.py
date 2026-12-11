import time
import pika

params = pika.ConnectionParameters(
    "localhost", 5672, "/", pika.PlainCredentials("dev", "devpass")
)
connection = pika.BlockingConnection(params)
channel = connection.channel()
channel.queue_declare(queue="events", durable=True)
channel.basic_qos(prefetch_count=1)

count = 0
first = None

for method, properties, body in channel.consume("events", inactivity_timeout=2):
    if method is None:
        break
    if first is None:
        first = time.time()
    time.sleep(0.5)
    channel.basic_ack(method.delivery_tag)
    count += 1
    last = time.time()

busy = last - first if first else 0
print("this worker processed", count, "events, busy", round(busy, 2), "seconds")
channel.cancel()
connection.close()
