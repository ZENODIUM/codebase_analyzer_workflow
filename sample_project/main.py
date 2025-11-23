"""Main entry point for the sample project."""

import sys
from sample_project.models import User, Product, UserRole, InventoryManager
from sample_project.utils import format_currency, validate_email, Logger
from sample_project.api import app


def main():
    """Main function to run the application."""
    logger = Logger()
    logger.log("Starting sample application")
    
    # Create some sample data
    user = User(
        id=1,
        username="john_doe",
        email="john@example.com",
        role=UserRole.USER
    )
    
    product = Product(
        id=1,
        name="Laptop",
        price=999.99,
        stock=5,
        category="Electronics"
    )
    
    # Display information
    print(f"User: {user.get_display_name()}")
    print(f"Product: {product.name} - {format_currency(product.price)}")
    print(f"In stock: {product.is_in_stock()}")
    
    # Test inventory manager
    manager = InventoryManager()
    manager.add_product(product)
    
    low_stock = manager.get_low_stock_items()
    if low_stock:
        logger.warning(f"Found {len(low_stock)} low stock items")
    
    logger.log("Application started successfully")
    return 0


if __name__ == "__main__":
    sys.exit(main())

