"""Data models for the sample project."""

from typing import Optional, List
from dataclasses import dataclass
from enum import Enum


# Enumeration for user roles in the system
class UserRole(Enum):
    """User role enumeration."""
    ADMIN = "admin"  # Administrator role with full access
    USER = "user"  # Regular user role
    GUEST = "guest"  # Guest role with limited access


# Main user data class
@dataclass
class User:
    """Represents a user in the system."""
    
    id: int  # Unique user identifier
    username: str  # User's login username
    email: str  # User's email address
    role: UserRole  # User's role in the system
    is_active: bool = True  # Whether the user account is active
    
    def get_display_name(self) -> str:
        """Get the display name for the user."""
        # Format: username (email)
        return f"{self.username} ({self.email})"
    
    def can_access_admin(self) -> bool:
        """Check if user can access admin features."""
        # Only admins with active accounts can access admin features
        return self.role == UserRole.ADMIN and self.is_active


# Product data model for inventory management
@dataclass
class Product:
    """Represents a product in the inventory."""
    
    id: int  # Product unique identifier
    name: str  # Product name
    price: float  # Product price in dollars
    stock: int  # Current stock quantity
    category: Optional[str] = None  # Optional product category
    
    def is_in_stock(self) -> bool:
        """Check if product is in stock."""
        # Returns True if stock is greater than 0
        return self.stock > 0
    
    def apply_discount(self, percentage: float) -> float:
        """Apply discount and return new price."""
        # Validate discount percentage
        if percentage < 0 or percentage > 100:
            raise ValueError("Discount must be between 0 and 100")
        # Calculate discounted price
        return self.price * (1 - percentage / 100)


# Manager class for inventory operations
class InventoryManager:
    """Manages product inventory."""
    
    def __init__(self):
        # Initialize empty product list
        self.products: List[Product] = []
        # Threshold for low stock warning
        self._low_stock_threshold = 10
    
    def add_product(self, product: Product) -> None:
        """Add a product to inventory."""
        # Append product to the list
        self.products.append(product)
    
    def find_product(self, product_id: int) -> Optional[Product]:
        """Find a product by ID."""
        # Linear search through products
        for product in self.products:
            if product.id == product_id:
                return product
        return None  # Product not found
    
    def get_low_stock_items(self) -> List[Product]:
        """Get all products with low stock."""
        # Filter products below threshold
        return [p for p in self.products if p.stock < self._low_stock_threshold]
    
    # Async method for updating stock (e.g., from API)
    async def update_stock_async(self, product_id: int, new_stock: int) -> bool:
        """Asynchronously update product stock."""
        product = self.find_product(product_id)
        if product:
            # Update stock if product found
            product.stock = new_stock
            return True
        return False  # Product not found

