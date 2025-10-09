"""
Pagination helper module for API responses.
Provides utility functions for handling pagination in FastAPI applications.
"""

from math import ceil
from typing import Any, Dict, Generic, List, Optional, TypeVar

from fastapi import Query, Request

T = TypeVar("T")


class Pagination(Generic[T]):
    """
    A generic class for paginated responses.
    """

    def __init__(
        self,
        items: List[T],
        total_count: int,
        page: int = 1,
        page_size: int = 10,
        next_page: Optional[int] = None,
        prev_page: Optional[int] = None,
        total_pages: Optional[int] = None,
    ):
        self.items = items
        self.total_count = total_count
        self.page = page
        self.page_size = page_size
        self.next_page = (
            next_page
            if next_page is not None
            else (page + 1 if page * page_size < total_count else None)
        )
        self.prev_page = (
            prev_page if prev_page is not None else (page - 1 if page > 1 else None)
        )
        self.total_pages = (
            total_pages
            if total_pages is not None
            else ceil(total_count / page_size) if page_size > 0 else 0
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "items": self.items,
            "metadata": {
                "total_count": self.total_count,
                "page": self.page,
                "page_size": self.page_size,
                "next_page": self.next_page,
                "prev_page": self.prev_page,
                "total_pages": self.total_pages,
            },
        }


def paginate(
    request: Request,
    items: List[T],
    total_count: int,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
) -> Pagination[T]:
    """
    Create a paginated response from a list of items.

    Args:
        request: The FastAPI request object
        items: The list of items to paginate
        total_count: The total number of items across all pages
        page: Current page number (1-indexed)
        page_size: Number of items per page

    Returns:
        A Pagination object containing the items for the current page
        and pagination metadata
    """
    return Pagination(
        items=items, total_count=total_count, page=page, page_size=page_size
    )


def get_pagination_params(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
) -> Dict[str, int]:
    """
    Get pagination parameters with proper validation.

    Args:
        page: Current page number (1-indexed)
        page_size: Number of items per page

    Returns:
        Dictionary with pagination parameters
    """
    return {
        "limit": page_size,
        "offset": (page - 1) * page_size,
        "page": page,
        "page_size": page_size,
    }
