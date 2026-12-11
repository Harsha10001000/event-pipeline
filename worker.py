import time
import pika

params = pika.ConnectionParameters(
    "localhost", 5672, "/", pika.PlainCredentials("dev", "devpass")
)
connection = pika.BlockingConnection(params)
channel = connection.channel()
channel.queue_declare(queue="events", durable=True)
channel.basic_qos(prefetch_count=1)


def handle(ch, method, properties, body):
    print("processing", body.decode())
    time.sleep(0.5)
    ch.basic_ack(delivery_tag=method.delivery_tag)


channel.basic_consume(queue="events", on_message_callback=handle)
print("waiting for events")
channel.start_consuming()
