
import asyncio
# import serial_asyncio
import time
import logging
from queue import Queue

from flask import Flask, jsonify
import threading

# from pydispatch import dispatcher

from BSP import SMStates, SIGNALS, ENTITIES
from RunSM import RunSM

from TCPServer import TCPServer
from Scanner import Scanner

logger = logging.getLogger(__name__)

app = Flask(__name__)

@app.route('/')
def hello_world():
    return jsonify({'message': 'Hello from CLIServer!'})


def configLogger(qlog):

    logger.setLevel(logging.DEBUG)

    if qlog is None:
        ch = logging.StreamHandler()
    else:
        ch = logging.StreamHandler(qlog)

    formatter = logging.Formatter('%(msecs).2f - %(levelno)s - %(message)s')
    ch.setFormatter(formatter)
    logger.addHandler(ch)



class LogQueue:

    def __init__(self, q):
        self.q = q

    def write(self, t):
        t = t.strip('\n')
        self.q.put(t)

    def flush(self):
        pass



def run_flask():
    app.run(debug=True, use_reloader=False) # Disable reloader when using threads


if __name__ == '__main__':

    configLogger(None)

    loop = asyncio.get_event_loop()

    # Start the Flask app in a separate thread
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()

    # Time to the local TCP socket
    tcp_port=8888
    tcps = TCPServer(port=tcp_port)
    server = loop.create_server(lambda: tcps, '127.0.0.1', tcp_port)
    loop.run_until_complete(server)

    scanner = Scanner()

    sm = RunSM(None, tcps, scanner)

    tcps.setRunSM(sm)
    scanner.setRunSM(sm)

    sm.go(loop)

    loop.run_forever()


