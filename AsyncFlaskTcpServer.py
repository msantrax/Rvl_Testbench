from flask import Flask, jsonify
import threading
import asyncio

app = Flask(__name__)

@app.route('/')
def hello_world():
    return jsonify({'message': 'Hello from Flask!'})

def run_flask():
    app.run(debug=True, use_reloader=False) # Disable reloader when using threads


async def handle_client(reader, writer):
    addr = writer.get_extra_info('peername')
    print(f"Received connection from {addr}")

    data = await reader.read(100)  # Read up to 100 bytes
    message = data.decode()
    print(f"Received: {message!r}")

    print(f"Send: {message!r}")
    writer.write(data)
    await writer.drain()  # Ensure data is written

    print("Close the connection")
    writer.close()
    await writer.wait_closed()


async def run_tcp_server():
    server = await asyncio.start_server(
        handle_client, '127.0.0.1', 8888)  # Listen on localhost:8888

    addr = server.sockets[0].getsockname()
    print(f'Serving on {addr}')

    async with server:
        await server.serve_forever()

def start_background_loop(loop: asyncio.AbstractEventLoop) -> None:
    asyncio.set_event_loop(loop)
    loop.run_forever()


if __name__ == '__main__':
    # 1. Create a new event loop
    loop = asyncio.new_event_loop()

    # 2. Start the asyncio TCP server in a separate thread
    asyncio.run_coroutine_threadsafe(run_tcp_server(), loop)

    # 3. Start the Flask app in the main thread
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True  # Allow the main thread to exit even if this thread is running
    flask_thread.start()

    try:
        loop.run_forever()
    except KeyboardInterrupt:
        print("Shutting down...")
        # loop.close() # optional as loop will be closed on exit