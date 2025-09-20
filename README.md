# Websocket Project
## Setup Instructions
### Requirements
- OS: Linux / macOS (Recommended) or Windows (with limitations)
- Python 3.8+ (developed and tested on Python 3.12)
- Redis server<br>
[Install Redis | Docs](https://redis.io/docs/latest/operate/oss_and_stack/install/archive/install-redis/)
### Installation guide
1. Clone GitHub repository<br>
`git clone https://github.com/efamir/websocket-project.git`
2. Install requirements<br>
`pip install -r requirements.txt`
3. Configure .env file (OPTIONAL)<br>
If you want to specify a specific timeout time (when clients are disconnected and signal received), host, port, or appname (used in naming variables) for Redis,<br>
you can change those in the <strong>.env</strong> file.
4. Run the server
`uvicorn main:app`<br>
<em>Note:</em> you can run with `--workers 4` for example, if you want more than one
## Testing guide
### Index page
`http://localhost:8000/` - webpage where clients connect to read incoming messages.<br>
Once every 10 seconds, the server sends a ping message. <br>
Here is the index page example:<br>
![Client page example](screenshots/img_1.png)
<br>New messages go to the beginning of the list
### Admin page
`http://localhost:8000/admin` - webpage where you can broadcast messages to all connected clients
and see the connections in format:<br>
`<address>:<port> - pid=<worker_process>`
<br>Here is an example of the admin page in action:<br>
![Admin page example](screenshots/img.png)
### Testing with multiple workers
If you want to test multiple workers, you should load the server with network because it's
very likely that Uvicorn will send everything on one worker otherwise. Then, you will have
a higher chance to connect to different workers.<br>
You can use <strong>wrk</strong> for example:<br>
``wrk -t4 -c50 -d60s http://127.0.0.1:8000/``
## Graceful shutdown
### Graceful shutdown works in 4 steps
1. <strong>On startup:</strong>
   2. The app gets and stores default handlers for the SIGTERM and SIGINT signals. 
   3. Maps custom handlers to signals.
2. <strong>On Catching the signal:</strong>
   3. Performs custom handler execution while skipping duplicate signals 
   4. Executes default handler for the signal stored in the begging.

### Custom handler
It's the asynchronous loop that executes until:
1. There are no more clients
2. The waiting time limit is reached

### Multiple workers
When uvicorn receives a signal, it then sends it to the workers. Each worker sets its individual timer (considering 
this happens almost at the same time the timers are the same), and it performs a custom handler loop. The clients are stored
in the Redis set variable, so no worker will finish until all the clients across all processes are disconnected.
<br>
Broadcasting also works using multiple workers, because the app uses the Redis pub/sub system where, when posted, each worker will
send the message to all its connections.
<br><sub>Note: Windows doesn't support graceful shutdown with multiple workers due to asynchronous signal handling limitations.

### Example Screenshots
On receiving the signal:<br>
![Start of shutting down example](screenshots/img_2.png)<br>
All clients disconnected:<br>
![All clients disconnected example](screenshots/img_3.png)<br>
Timeout reached:<br>
![Timeout reached example](screenshots/img_4.png)<br>
