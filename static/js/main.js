"use strict";

const messageList = document.getElementById("messageList");
const socket = new WebSocket(`ws://${HOST}:${PORT}/ws`);

function onServerMessage(event) {
    const newMessageListItem = document.createElement("li")
    newMessageListItem.textContent = event.data
    messageList.prepend(newMessageListItem)
}

socket.addEventListener("open", (e) => {
  socket.send("Connected to message stream");
});

socket.addEventListener("message", onServerMessage);
