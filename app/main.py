from app.routes import catalogue
from app.routes import businesses, categories, products, roles, suppliers, users, inventory, customers, orders, invoices, returns, reports

import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from fastapi.middleware.cors import CORSMiddleware

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")

app = FastAPI()


def is_supplier_sensitive_path(path: str) -> bool:
    parts = path.strip("/").split("/")

    if parts[0] in {"suppliers", "supplier-categories"}:
        return True

    return (
        len(parts) >= 3
        and parts[0] == "products"
        and parts[2] == "suppliers"
    )


@app.exception_handler(RequestValidationError)
async def protected_validation_error(
    request: Request,
    exc: RequestValidationError,
):
    if not is_supplier_sensitive_path(request.url.path):
        return await request_validation_exception_handler(
            request, exc
        )

    errors = [
        {
            "type": "validation_error",
            "loc": [error["loc"][0]]
                if error.get("loc")
                and error["loc"][0] in {
                    "body", "query", "path", "header"
                }
                else ["request"],
            "msg": "Invalid request value",
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={"detail": errors},
        headers={"Cache-Control": "private, no-store"},
    )


@app.middleware("http")
async def supplier_no_store(request, call_next):
    sensitive = is_supplier_sensitive_path(request.url.path)

    try:
        response = await call_next(request)
    except SQLAlchemyError:
        if not sensitive:
            raise

        response = JSONResponse(
            status_code=500,
            content={"detail": "Database operation failed"},
        )

    if sensitive:
        response.headers["Cache-Control"] = "private, no-store"

    return response



@app.middleware("http")
async def dashboard_no_store(request, call_next):
    response = await call_next(request)
    if request.url.path.rstrip("/") in {"/workspace/bootstrap", "/reports/dashboard", "/me", "/me/permissions"}:
        response.headers["Cache-Control"] = "private, no-store"
    return response

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", FRONTEND_URL],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Idempotency-Key"],
)

app.include_router(businesses.router)
app.include_router(roles.router)
app.include_router(users.router)
app.include_router(categories.router)
app.include_router(catalogue.router)
app.include_router(products.router)
app.include_router(suppliers.router)
app.include_router(inventory.router)
app.include_router(customers.router)
app.include_router(orders.router)
app.include_router(invoices.router)
app.include_router(returns.router)
app.include_router(reports.router)

@app.get("/")
def home():
    return {"message": "API is running"}
