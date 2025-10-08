import aio_pika
import json
from pythonscripts.qmessage_db_utils import load_qmessages_chatrooms


RABBITMQ_URL_MESSAGING_BROKER = "amqp://guest:guest@localhost:5672/messages_vhost" 
RABBITMQ_URL_RECPTION = "amqp://guest:guest@localhost:5672/users_vhost" 

class RabbitMQAgentMessagingBroker:
    def __init__(self, url: str = RABBITMQ_URL_MESSAGING_BROKER):
        self.url = url
        self.connection = None
        self.channel = None

    async def connect(self):
        if self.connection is None or self.connection.is_closed:
            self.connection = await aio_pika.connect_robust(self.url)
            self.channel = await self.connection.channel()

    async def publish(self, room_id: str, message: dict):
        await self.connect()

        exchange = await self.channel.declare_exchange(
            "chat_exchange", aio_pika.ExchangeType.TOPIC
        )

        routing_key = f"room.{room_id}"
        await exchange.publish(
            aio_pika.Message(
                body=str(message).encode(),
                delivery_mode=aio_pika.DeliveryMode.PERSISTENT,
            ),
            routing_key=routing_key,
        )

    async def close(self):
        if self.connection and not self.connection.is_closed:
            await self.connection.close()


# Singleton instance
rabbitmq_agent = RabbitMQAgentMessagingBroker()


async def stream_messages(room_id: str):
    connection = await aio_pika.connect_robust(RABBITMQ_URL_MESSAGING_BROKER)
    channel = await connection.channel()
    exchange = await channel.declare_exchange("chat_exchange", aio_pika.ExchangeType.TOPIC)
    queue = await channel.declare_queue("", exclusive=True)
    await queue.bind(exchange, routing_key=f"room.{room_id}")

    async with queue.iterator() as queue_iter:
        async for message in queue_iter:
            async with message.process():
                try:
                    return await load_qmessages_chatrooms(room_id)
                except Exception as e:
                    pass
