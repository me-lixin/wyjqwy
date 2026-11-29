from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from app.common.exceptions import BizException
from app.common.response import ApiResponse
from app.routers import auth, categories, stats, templates, transactions

app = FastAPI(title="wyjqwy-server-py", docs_url="/docs", redoc_url=None)

app.include_router(auth.router)
app.include_router(categories.router)
app.include_router(transactions.router)
app.include_router(templates.router)
app.include_router(stats.router)


@app.exception_handler(BizException)
async def handle_biz(_: Request, exc: BizException):
    return JSONResponse(status_code=400, content=ApiResponse.fail(400, exc.message))


@app.exception_handler(RequestValidationError)
async def handle_validation(_: Request, exc: RequestValidationError):
    message = "invalid request"
    errors = exc.errors()
    if errors:
        err = errors[0]
        loc = err.get("loc") or ()
        field = loc[-1] if loc else None
        msg = err.get("msg") or ""
        err_type = err.get("type") or ""
        # Align with Spring @NotBlank / @Size style messages used by Android string matching
        if field in ("username", "password"):
            if "missing" in err_type or "none_type" in err_type:
                message = f"{field}: must not be blank"
            elif "string_too_short" in err_type or "string_too_long" in err_type:
                message = f"{field}: size must be between ..."
            elif msg:
                message = f"{field} {msg}"
            else:
                message = str(field)
        elif msg:
            message = msg
    return JSONResponse(status_code=400, content=ApiResponse.fail(400, message))


@app.exception_handler(ValidationError)
async def handle_pydantic(_: Request, exc: ValidationError):
    return JSONResponse(status_code=400, content=ApiResponse.fail(400, "invalid request"))


@app.get("/health")
def health():
    return {"status": "up", "time": datetime.now().replace(microsecond=0).isoformat()}
