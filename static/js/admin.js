"use strict";

const activeConnectionsList = document.getElementById("activeConnectionsList")

async function sendMessage(event) {
    event.preventDefault();
    const messageInput = event.currentTarget.text;
    const dictBody = {"text": messageInput.value};
    const jsonBodyString = JSON.stringify(dictBody);
    try {
        await fetch("send_message", {
            body: jsonBodyString,
            headers: {
                "Content-Type": "application/json",
            },
            method: "POST",
        });
    } catch (error) {
        console.error(error.message);
    }
    messageInput.value = "";
}

async function updateConnectionInfo() {
    try {
        const response = await fetch("get_connections", {
            headers: {
                "accept": "application/json",
            },
            method: "GET",
        });
        const resJson = await response.json()
        const listItemsFragment = document.createDocumentFragment();
        for (const connection of resJson.connections) {
            const newConnectionListItem = document.createElement("li");
            newConnectionListItem.textContent = connection;
            listItemsFragment.appendChild(newConnectionListItem)
        }
        activeConnectionsList.innerHTML = ""
        activeConnectionsList.appendChild(listItemsFragment)
    } catch (error) {
        console.error(error.message);
    }
}

const sendMessageForm = document.getElementById("sendMessageForm");
sendMessageForm.addEventListener("submit", sendMessage);

// every 0.5 secs
const connectionInfoUpdater = window.setInterval(updateConnectionInfo, 3000)
