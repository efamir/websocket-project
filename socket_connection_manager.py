from fastapi import WebSocket, WebSocketDisconnect
import redis
import os
import time


class ConnectionManager:
    def __init__(self, redis_obj: redis.Redis, redis_app_name: str):
        self.__r = redis_obj
        self.__client_address_set_name = f"{redis_app_name}:client_addresses"
        self.__active_connections: list[WebSocket] = []
        self.__r.delete(self.__client_address_set_name)

    @staticmethod
    def get_address_from_socket(socket: WebSocket):
        return f"{socket.client.host}:{socket.client.port} - pid={os.getpid()}"

    def get_connections_address_list(self):
        connections = self.__r.smembers(self.__client_address_set_name)
        return list(connections)

    async def connect(self, socket: WebSocket):
        await socket.accept()
        self.__r.sadd(self.__client_address_set_name, self.get_address_from_socket(socket))
        self.__active_connections.append(socket)
        try:
            while True:
                await socket.receive_text()
        except WebSocketDisconnect:
            self.disconnect(socket)

    def disconnect(self, socket: WebSocket):
        self.__r.srem(self.__client_address_set_name, self.get_address_from_socket(socket))
        self.__active_connections.remove(socket)

    async def broadcast(self, message: str):
        for connection in self.__active_connections:
            try:
                await connection.send_text(message)
            except WebSocketDisconnect:
                self.disconnect(connection)

    async def clear_clients_set(self):
        for connection in self.__active_connections:
            await connection.close(code=1001, reason="Server is shutting down")
            self.disconnect(connection)
