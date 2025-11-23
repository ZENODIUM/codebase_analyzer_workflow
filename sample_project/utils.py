"""Utility functions for the sample project."""

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional


# Configuration constants
DEFAULT_CONFIG_PATH = "config.json"
MAX_RETRIES = 3
TIMEOUT_SECONDS = 30


def load_config(config_path: str = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    """Load configuration from JSON file."""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Config file not found: {config_path}")
    
    with open(config_path, 'r') as f:
        return json.load(f)


def save_config(config: Dict[str, Any], config_path: str = DEFAULT_CONFIG_PATH) -> None:
    """Save configuration to JSON file."""
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)


def format_currency(amount: float, currency: str = "USD") -> str:
    """Format amount as currency string."""
    if currency == "USD":
        return f"${amount:.2f}"
    elif currency == "EUR":
        return f"€{amount:.2f}"
    else:
        return f"{amount:.2f} {currency}"


def validate_email(email: str) -> bool:
    """Validate email address format."""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def chunk_list(items: List[Any], chunk_size: int) -> List[List[Any]]:
    """Split a list into chunks of specified size."""
    return [items[i:i + chunk_size] for i in range(0, len(items), chunk_size)]


async def fetch_data_from_api(url: str, headers: Optional[Dict[str, str]] = None) -> Dict[str, Any]:
    """Asynchronously fetch data from an API endpoint."""
    import aiohttp
    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=headers) as response:
            return await response.json()


class Logger:
    """Simple logger utility."""
    
    def __init__(self, log_file: Optional[str] = None):
        self.log_file = log_file
        self.logs: List[str] = []
    
    def log(self, message: str, level: str = "INFO") -> None:
        """Log a message."""
        log_entry = f"[{level}] {message}"
        self.logs.append(log_entry)
        print(log_entry)
        
        if self.log_file:
            with open(self.log_file, 'a') as f:
                f.write(log_entry + '\n')
    
    def error(self, message: str) -> None:
        """Log an error message."""
        self.log(message, "ERROR")
    
    def warning(self, message: str) -> None:
        """Log a warning message."""
        self.log(message, "WARNING")

