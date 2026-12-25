from fastapi import APIRouter, Request, Depends
from fastapi.responses import JSONResponse

from src.app.helpers import TollgateResponseBuilder
from src.app.exceptions.handlers import openai_error
from ..injector import get_chat_adapter, get_tollgate_response_builder

from ..adapters import ChatAdapter
from .validators import ChatModel
from .middleware.base import TOKEN_VALUE_STATE_KEY, COMPLETION_STATE_KEY

chat_api_router = APIRouter(prefix="/v1", tags=["chat"])

CACHE_STATUS_HEADER = "X-Tollgate-Cache"
DEFAULT_CACHE_TTL_SECONDS = 3600


def _parse_cache_ttl(raw: str | None) -> int | JSONResponse:
    if raw is None:
        return DEFAULT_CACHE_TTL_SECONDS
    if not raw.isdigit() or int(raw) <= 0:
        return openai_error(400, "X-Cache-TTL must be a positive integer", "invalid_request_error", param="X-Cache-TTL")
    return int(raw)


@chat_api_router.post(path="/chat/completions", tags=["chat"])
async def chat_complete(request: Request, user_requirement: ChatModel,
                        chat_adapter: ChatAdapter = Depends(get_chat_adapter),
                        tollgate_response_builder: TollgateResponseBuilder = Depends(get_tollgate_response_builder)):

    cache_ttl = _parse_cache_ttl(request.headers.get("X-Cache-TTL"))
    if isinstance(cache_ttl, JSONResponse):
        return cache_ttl

    result = await chat_adapter.complete(
        user_id=request.scope.get("state", {}).get(TOKEN_VALUE_STATE_KEY),
        chat_request=user_requirement.to_chat_request(cache_ttl),
    )
    setattr(request.state, COMPLETION_STATE_KEY, result)
    return JSONResponse(
        status_code=200,
        content=tollgate_response_builder.build_response(result),
        headers={CACHE_STATUS_HEADER: "hit" if result.cached else "miss"},
    )
