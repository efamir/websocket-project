from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

import asyncio
import time
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import os
import logging
import signal
from pydantic import BaseModel
import redis

from socket_connection_manager import ConnectionManager


class Message(BaseModel):
    text: str


load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

r = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    db=int(os.getenv("REDIS_DB", "0")),
    decode_responses=True
)

R_APP_NAME = os.getenv("REDIS_APP_NAME", "broadcast_chat")
BROADCAST_MESSAGE_CHANNEL = f"{R_APP_NAME}:broadcast"
connection_manager = ConnectionManager(r, R_APP_NAME)

shutdown_event = asyncio.Event()
original_signal_handlers = {}


async def redis_listener():
    pubsub = r.pubsub()
    pubsub.subscribe(BROADCAST_MESSAGE_CHANNEL)
    try:
        while True:
            message = pubsub.get_message(ignore_subscribe_messages=True)
            if message and message["type"] == "message":
                await connection_manager.broadcast(message["data"])
            await asyncio.sleep(0.01)
    except Exception as ex:
        logger.error(f"Reddis Error listening/broadcasting: {ex}")
    finally:
        pubsub.unsubscribe(BROADCAST_MESSAGE_CHANNEL)
        pubsub.close()


async def default_shutdown(sig: int):
    if sig in original_signal_handlers and callable(original_signal_handlers[sig]):
        original_signal_handlers[sig](sig, None)


async def handle_shutdown_signal(sig: int):
    if shutdown_event.is_set():
        return
    shutdown_event.set()
    logger.info(f"Received signal {signal.strsignal(sig)}, starting shutdown process...")
    seconds_to_wait = int(os.getenv("MINUTES_TO_WAIT_UNTIL_FORCE_SHUTDOWN", "1")) * 60
    start_time = time.time()
    log_message_time = None
    while True:
        connections = connection_manager.get_connections_address_list()
        current_time = time.time()
        if not log_message_time or int(current_time - log_message_time) > 10:
            log_message_time = current_time
            logger.info(f"Connected clients: {len(connections)}; Remaining time before force shutdown: "
                        f"{int(seconds_to_wait - (current_time - start_time))} secs")
        if current_time - start_time > seconds_to_wait:
            logger.info("Timeout reached, forcing shutdown")
            await default_shutdown(sig)
            return
        if not connections:
            logger.info("No active connections, shutting down")
            await default_shutdown(sig)
            return
        await asyncio.sleep(0.2)


def create_shutdown_signal_handler_task(sig, _=None):
    asyncio.create_task(handle_shutdown_signal(sig))


async def periodic_broadcast():
    while True:
        await connection_manager.broadcast("HELLO, It's server ping :)")
        await asyncio.sleep(10)


@asynccontextmanager
async def lifespan(_: FastAPI):
    redis_listener_task = asyncio.create_task(redis_listener())
    periodic_broadcast_task = asyncio.create_task(periodic_broadcast())
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        original_signal_handlers[sig] = signal.getsignal(sig)
        try:
            loop.add_signal_handler(sig, create_shutdown_signal_handler_task, sig)
        except NotImplementedError:
            signal.signal(sig, create_shutdown_signal_handler_task)
    yield
    periodic_broadcast_task.cancel()
    redis_listener_task.cancel()
    await connection_manager.clear_clients_set()
    r.close()


app = FastAPI(lifespan=lifespan)
app.mount("/static", StaticFiles(directory="static"), name="static")


@app.get("/")
async def root():
    html_file_path = "templates/index.html"

    with open(html_file_path, "r") as file:
        content = file.read()

    return HTMLResponse(content=content)


@app.get("/admin")
async def admin():
    html_file_path = "templates/admin.html"

    with open(html_file_path, "r") as file:
        content = file.read()

    return HTMLResponse(content=content)


@app.get("/get_connections")
async def get_connections():
    return {"connections": connection_manager.get_connections_address_list()}


@app.post("/send_message")
def send_message(message: Message):
    r.publish(BROADCAST_MESSAGE_CHANNEL, message.text)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await connection_manager.connect(websocket)
