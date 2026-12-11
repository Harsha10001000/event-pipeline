import pika

params = pika.ConnectionParameters(
    "localhost", 5672, "/", pika.PlainCredentials("dev", "devpass")
)
connection = pika.BlockingConnection(params)
channel = connection.channel()
channel.queue_declare(queue="events", durable=True)

for i in range(1, 41):
    name = "event" + str(i)
    channel.basic_publish(
        exchange="",
        routing_key="events",
        body=name,
        properties=pika.BasicProperties(delivery_mode=2),
    )
    print("sent", name)

connection.close()
