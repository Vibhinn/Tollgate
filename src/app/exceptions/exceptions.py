from .classes import *

EXCEPTION_MAP: dict[type[Exception], ErrorSpec] = {
            ModelSemanticNotFound: ErrorSpec(404, "invalid_request_error", "model_not_found"),
            BadRequestToModel: ErrorSpec(400, "invalid_request_error"),
            RateLimitedFromModelProvider: ErrorSpec(429, "rate_limit_error", "upstream_rate_limited"),
            APIKeyInvalidOrExpired: ErrorSpec(502, "api_error", "upstream_auth_failed"),
            PermissionDeniedForModel: ErrorSpec(502, "api_error", "upstream_permission_denied"),
            CreditExhaustion: ErrorSpec(502, "api_error", "upstream_credit_exhausted"),
            ModelProviderServerError: ErrorSpec(502, "api_error", "upstream_server_error"),
            APIError: ErrorSpec(502, "api_error", "upstream_connection_error"),
            InvalidAdminCredentials: ErrorSpec(401, "invalid_request_error", "invalid_credentials"),
            NoHealthyModelAvailable: ErrorSpec(503, "server_error", "no_model_available"),
        }