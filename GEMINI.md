# Project Overview

This project is a file management system written in Python. It scans directories for files, calculates their MD5 checksums, and stores the file information in a PostgreSQL database. The system is designed to identify and handle duplicate files.

The project follows a state machine architecture, with different components communicating through signals. A TCP server provides a command-line interface for interacting with the system.

## Key Technologies

*   **Python 3:** The core programming language.
*   **asyncio:** For asynchronous I/O operations.
*   **PostgreSQL:** The database used to store file information.
*   **SQLAlchemy:** For object-relational mapping and database interaction.
*   **pandas:** For data manipulation.

## Architecture

The system is composed of the following main components:

*   **`main.py`:** The main entry point of the application. It initializes and starts the `TCPServer`, `Scanner`, and the `RunSM` state machine.
*   **`TCPServer.py`:** Implements a TCP server that provides a command-line interface for interacting with the system. It receives commands, parses them, and sends signals to the state machine.
*   **`Scanner.py`:** Responsible for scanning directories, calculating file checksums, and interacting with the database.
*   **`DBServer.py`:** Defines the database schema and provides an API for interacting with the PostgreSQL database. It uses SQLAlchemy to manage the database tables and queries.
*   **`RunSM.py` and `BSP.py`:** Implement the state machine that controls the application's logic.

## Building and Running

To run this project, you will need to have Python 3 and PostgreSQL installed.

1.  **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

2.  **Set up the database:**

    The application expects a PostgreSQL database named `books` with a user `opus` and password `opus`. You can change these settings in `DBServer.py`.

3.  **Run the application:**

    ```bash
    python main.py
    ```

    This will start the TCP server on `127.0.0.1:8888`. You can connect to it using a tool like `netcat` or `telnet`.

    ```bash
    netcat 127.0.0.1 8888
    ```

## Development Conventions

*   The code is organized into modules with specific responsibilities.
*   The application uses a state machine to manage its internal state.
*   Logging is used throughout the application to provide information about its execution.
*   The database schema is defined using SQLAlchemy.
*   The project uses a `requirements.txt` file to manage its dependencies.
