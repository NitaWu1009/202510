import secrets
import string
import uuid
from base64 import urlsafe_b64encode
from datetime import datetime, timedelta


def generate_random_code(length: int = 10) -> str:
    """
    Generate a random alphanumeric code of specified length.

    Args:
        length: The length of the code to generate (default: 10)

    Returns:
        A cryptographically secure random alphanumeric string
    """
    # Method 1: Using secrets module for cryptographically secure randomness
    chars = string.ascii_letters + string.digits
    return "".join(secrets.choice(chars) for _ in range(length))


def generate_secure_code() -> str:
    """
    Generate a more secure code using a combination of techniques:
    - UUID to ensure uniqueness
    - Cryptographically secure randomness
    - URL-safe encoding

    Returns:
        A secure unique random string (22 characters)
    """
    # Combine a UUID and random bytes for better uniqueness
    # Creates a unique identifier that's tied to both time and randomness
    random_bytes = secrets.token_bytes(8)  # 8 bytes of cryptographic randomness
    unique_id = uuid.uuid4().bytes  # 16 bytes from UUID

    # Combine and convert to URL-safe base64 encoding
    combined = random_bytes + unique_id
    code = urlsafe_b64encode(combined).decode("utf-8")

    # Remove padding characters and return
    return code.replace("=", "")[:22]  # Return fixed length (22 chars)


def get_expiration_date(days: int = 7) -> datetime:
    """
    Get a datetime that is a specified number of days from now.

    Args:
        days: Number of days to add to current datetime (default: 7)

    Returns:
        A datetime object representing the expiration date
    """
    return datetime.now() + timedelta(days=days)
