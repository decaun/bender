# faust -A consumer worker -l info
import faust

app = faust.App(
    'message-consumer',
    broker='kafka://localhost:9092'
)

class Message(faust.Record):
    type: str
    id: int
    message: str
    author: str


# internal=True makes faust create the topic if it doesn't exist yet; otherwise a
# consumer started before the first message would silently never receive any
messages_topic = app.topic('messages', value_type=Message, internal=True, partitions=1)

@app.agent(messages_topic)
async def greet(messages):
    async for message in messages:
        print("ID: "+str(message.id)+" * "+message.author+" > "+message.message)