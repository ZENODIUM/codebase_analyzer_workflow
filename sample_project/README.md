# Sample Project

A sample Python project demonstrating various code structures for testing the AST extractor tool.

## Project Structure

```
sample_project/
├── __init__.py          # Package initialization
├── models.py            # Data models (User, Product, InventoryManager)
├── utils.py             # Utility functions and Logger class
├── api.py               # Flask API endpoints and APIClient
├── main.py              # Main entry point
└── tests/
    ├── __init__.py
    └── test_models.py   # Unit tests
```

## Features

- **Models**: User and Product data classes with methods
- **Inventory Management**: InventoryManager class with async methods
- **API**: Flask endpoints and API client
- **Utilities**: Configuration management, currency formatting, email validation
- **Logging**: Simple logger utility class
- **Tests**: Unit tests using unittest framework

## Running the AST Extractor

To analyze this sample project with the AST extractor:

```bash
# From the parent directory
python ast_extractor.py sample_project

# Output in JSON format
python ast_extractor.py sample_project --format json

# Save to file
python ast_extractor.py sample_project --output sample_project_symbols.txt
```

## Code Examples

This project includes:
- Classes with inheritance and decorators
- Async functions
- Type hints and annotations
- Dataclasses
- Enums
- Flask route decorators
- Unit tests
- Various import patterns

Perfect for testing AST symbol extraction capabilities!

