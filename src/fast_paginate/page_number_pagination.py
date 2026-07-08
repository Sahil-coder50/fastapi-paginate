from pydantic import BaseModel, ConfigDict
from typing import Generic, TypeVar, Any, Optional
from pydantic import BaseModel
from sqlalchemy import select, func

import math

T = TypeVar('T')

class PaginatedResponse(BaseModel, Generic[T]):
    total_pages: int
    total_records: int
    current_page: int
    page_size: int
    next: str | None = None
    previous: str | None = None


class ApiPaginateResponse(BaseModel, Generic[T]):
    status: str
    message: str | None = None
    data: T | None = None
    meta: PaginatedResponse

    model_config = ConfigDict(from_attributes=True)

    @classmethod
    def success_response(cls, data: list[Any], message: str, meta: dict[str, Any]| None = None):
        return cls(
            status="success",
            message=message,
            data=data,
            meta=meta
        )


async def paginate(session, model, limit: int, offset: int, filters: Optional[list] = [], orders: Optional[list] = []):
    total_stmt = select(func.count()).select_from(model)
    total = await session.scalar(total_stmt)

    items_stmt = select(model).where(filters).offset(offset).limit(limit).order_by(*orders)
    result = await session.execute(items_stmt)
    items = result.scalars().all()

    return total, items


class Paginate:

    def __init__(self, page: Optional[int | None] = 1, page_size: Optional[int | None] = 20):
        self.limit = page_size if page_size else 20
        self.max_limit = 100
        self.offset = (page - 1) * page_size

    def get_paginated_response(self, total, data, request) -> ApiPaginateResponse:
        total_pages = math.ceil(total / self.limit)
        page = math.floor(self.offset / self.limit) + 1

        next_page = page +1 if page < total_pages else None
        previous_page = page -1 if page >1 else None

        next = request.url.replace_query_params(page=next_page, page_size=self.limit)
        previous = request.url.replace_query_params(page=previous_page, page_size=self.limit)

        meta = PaginatedResponse(
            total_pages=total_pages,
            total_records=total,
            current_page=math.floor(self.offset / self.limit) + 1,
            page_size=self.limit,
            next=f"{next}" if page < total_pages else None,
            previous=f"{previous}" if page > 1 else None,
        )

        return ApiPaginateResponse.success_response(
            message="All Records are Retrieved Successfully",
            data=data,
            meta=meta
        )
        


