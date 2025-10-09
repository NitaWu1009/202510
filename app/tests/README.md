# Unit Tests for ACS API

This directory contains unit tests for the ACS API project.

## Setup

To run the tests, you need to install pytest:

```bash
pip install pytest
Running Tests
To run all tests:

pytest
To run tests with verbose output:

pytest -v
To run tests for a specific module:

pytest tests/health/
To run a specific test file:

pytest tests/health/test_router.py
Test Structure
The test directory structure mirrors the application structure:

# Run tests with coverage
pytest --cov=app --cov-report=term --cov-report=html

tests/
├── health/              # Tests for the health module
│   ├── __init__.py
│   └── test_router.py   # Tests for health router endpoints
└── __init__.py
Writing Tests
When writing new tests, follow these guidelines:

Create test files with the prefix test_ (e.g., test_router.py)
Write test functions with the prefix test_ (e.g., test_liveliness_endpoint())
Use descriptive names for test functions
Include docstrings explaining what each test is checking
Use assertions to verify expected behavior
