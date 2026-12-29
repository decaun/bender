import asyncio
import json
import logging
import websockets
import random
from concurrent.futures import ThreadPoolExecutor
from kafka import KafkaProducer

logging.basicConfig()
log = logging.getLogger(__name__)

STATE = {
    "type": "USERS_LIST",
    "users": []
}

USERS = dict()

producer = KafkaProducer(bootstrap_servers=['localhost:9092'],
        value_serializer=lambda m: json.dumps(m).encode('utf-8'),
        retries=5,
        max_block_ms=5000)

# producer.send() blocks while Kafka is unreachable, so keep it off the event
# loop. A single worker preserves message order.
kafka_executor = ThreadPoolExecutor(max_workers=1)

def on_send_success(record_metadata):
    print(record_metadata.topic)
    print(record_metadata.partition)
    print(record_metadata.offset)


def on_send_error(excp):
    log.error('Kafka send failed', exc_info=excp)


def send_to_kafka(topic, message):
    try:
        producer.send(topic, message).add_callback(on_send_success).add_errback(on_send_error)
    except Exception as ex:
        on_send_error(ex)


def join_event():
    STATE['users'] = list(USERS.values())
    return json.dumps(STATE)


def message_event(data):
    
    return json.dumps({"type": "ADD_MESSAGE", "message": data['message'], "author": data['author']})


async def update_users():
    websockets.broadcast(USERS.keys(), join_event())


async def update_messages(sender, data):
    websockets.broadcast([user for user in USERS.keys() if user != sender], message_event(data))


async def register(websocket,data):
    USERS.update({websocket: {"name": data['name'], "id": random.randrange(10000)}})
    #print((max([d['id'] for d in list(USERS.values())])))
    # await update_messages() [len(USERS)+1 if len(USERS)+1 > max([d['id'] for d in list(USERS.values())]) else len(USERS)+2]


async def unregister(websocket):
    # the client may disconnect without ever having sent ADD_USER
    if USERS.pop(websocket, None) is not None:
        await update_users()


async def handle_event(websocket, data):
    if data["type"] == "ADD_USER":
        await register(websocket, data)
        await update_users()

    elif data["type"] == "ADD_MESSAGE":
        await update_messages(websocket, data)
        kafka_executor.submit(send_to_kafka, "messages", data)

    else:
        log.error("unsupported event: %s", data)


async def counter(websocket):
    try:
        async for message in websocket:
            try:
                await handle_event(websocket, json.loads(message))
            except (ValueError, KeyError, TypeError) as ex:
                # one malformed message should not drop the connection
                log.error("invalid message %r: %r", message, ex)
    finally:
        await unregister(websocket)


async def main():
    async with websockets.serve(counter, "localhost", 8989):
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())
