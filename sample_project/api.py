"""API endpoints for the sample project."""

from typing import List, Optional
from flask import Flask, request, jsonify
from sample_project.models import User, Product, InventoryManager, UserRole
from sample_project.utils import Logger


app = Flask(__name__)
logger = Logger()


@app.route('/users', methods=['GET'])
def get_users() -> dict:
    """Get all users."""
    # In a real app, this would query a database
    users = []
    return jsonify({'users': users})


@app.route('/users/<int:user_id>', methods=['GET'])
def get_user(user_id: int) -> dict:
    """Get a specific user by ID."""
    # In a real app, this would query a database
    return jsonify({'user': None})


@app.route('/users', methods=['POST'])
def create_user() -> dict:
    """Create a new user."""
    data = request.json
    # In a real app, this would create a user in the database
    logger.log(f"Creating user: {data.get('username')}")
    return jsonify({'message': 'User created', 'user_id': 1}), 201


@app.route('/products', methods=['GET'])
def get_products() -> dict:
    """Get all products."""
    manager = InventoryManager()
    return jsonify({'products': [p.__dict__ for p in manager.products]})


@app.route('/products/<int:product_id>', methods=['GET'])
def get_product(product_id: int) -> dict:
    """Get a specific product by ID."""
    manager = InventoryManager()
    product = manager.find_product(product_id)
    if product:
        return jsonify({'product': product.__dict__})
    return jsonify({'error': 'Product not found'}), 404


# Client class for making HTTP API requests
class APIClient:
    """Client for making API requests."""
    
    def __init__(self, base_url: str):
        # Store the base URL for API calls
        self.base_url = base_url
        # Session will be initialized later for async requests
        self.session = None
    
    def get(self, endpoint: str, params: Optional[dict] = None) -> dict:
        """Make a GET request."""
        import requests
        # Construct full URL
        url = f"{self.base_url}/{endpoint}"
        # Make GET request with optional query parameters
        response = requests.get(url, params=params)
        # Raise exception for bad status codes
        response.raise_for_status()
        return response.json()  # Return JSON response
    
    def post(self, endpoint: str, data: dict) -> dict:
        """Make a POST request."""
        import requests
        # Construct full URL
        url = f"{self.base_url}/{endpoint}"
        # Make POST request with JSON data
        response = requests.post(url, json=data)
        # Raise exception for bad status codes
        response.raise_for_status()
        return response.json()  # Return JSON response
    
    # Async version of GET request
    async def get_async(self, endpoint: str) -> dict:
        """Asynchronously make a GET request."""
        import aiohttp
        # Construct full URL
        url = f"{self.base_url}/{endpoint}"
        # Use async HTTP client
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                return await response.json()  # Return JSON response

