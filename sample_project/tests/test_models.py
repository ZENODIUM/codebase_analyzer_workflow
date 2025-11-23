"""Tests for models module."""

import unittest
from sample_project.models import User, Product, UserRole, InventoryManager


class TestUser(unittest.TestCase):
    """Test cases for User model."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.user = User(
            id=1,
            username="test_user",
            email="test@example.com",
            role=UserRole.USER
        )
    
    def test_get_display_name(self):
        """Test get_display_name method."""
        result = self.user.get_display_name()
        self.assertIn(self.user.username, result)
        self.assertIn(self.user.email, result)
    
    def test_can_access_admin(self):
        """Test admin access check."""
        self.assertFalse(self.user.can_access_admin())
        
        admin_user = User(
            id=2,
            username="admin",
            email="admin@example.com",
            role=UserRole.ADMIN
        )
        self.assertTrue(admin_user.can_access_admin())


class TestProduct(unittest.TestCase):
    """Test cases for Product model."""
    
    def test_is_in_stock(self):
        """Test stock checking."""
        product = Product(id=1, name="Test", price=10.0, stock=5)
        self.assertTrue(product.is_in_stock())
        
        product.stock = 0
        self.assertFalse(product.is_in_stock())
    
    def test_apply_discount(self):
        """Test discount application."""
        product = Product(id=1, name="Test", price=100.0, stock=1)
        new_price = product.apply_discount(10)
        self.assertEqual(new_price, 90.0)


class TestInventoryManager(unittest.TestCase):
    """Test cases for InventoryManager."""
    
    def test_add_and_find_product(self):
        """Test adding and finding products."""
        manager = InventoryManager()
        product = Product(id=1, name="Test", price=10.0, stock=5)
        
        manager.add_product(product)
        found = manager.find_product(1)
        
        self.assertIsNotNone(found)
        self.assertEqual(found.id, 1)

