# OrderBot Intent Handler

A FastAPI-based backend service that handles intents for a restaurant chatbot system. The system supports multiple restaurants through dynamic database connections and provides order management capabilities.

## Features

- Multi-restaurant support through dynamic database connections
- Order management and tracking
- Menu management
- Customer information handling
- Session-based order processing
- Real-time order status updates

## Prerequisites

- Python 3.8+
- MySQL Server
- pip (Python package manager)

## Installation

1. Clone the repository:
```bash
git clone https://github.com/darshan-nmk/orderbot-intent_handler.git
cd orderbot-intent_handler
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up the MySQL databases:
- Create a main database named `auth_and_agents`
- Create individual databases for each agent/restaurant

## Configuration

Update the database connection parameters in `db_helper.py`:
- host (default: localhost)
- user (default: root)
- password
- database names

## Running the Server

Start the FastAPI server using uvicorn:
```bash
uvicorn main:app --reload
```

The server will start on `http://localhost:8000`

## API Endpoints

- POST `/`: Main webhook endpoint for processing chatbot requests
- POST `/test`: Test endpoint to verify server status

## Project Structure

- `main.py`: Core application logic and request handling
- `db_helper.py`: Database connection and operations
- `generic_helper.py`: Utility functions for data processing
- `requirements.txt`: Project dependencies

## Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Create a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details
