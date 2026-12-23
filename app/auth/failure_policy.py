"""Sanitized provider/connectivity policy shared by login and read verification."""
import httpx
from supabase_auth.errors import AuthApiError, AuthRetryableError, AuthUnknownError, AuthSessionMissingError, AuthInvalidJwtError
from sqlalchemy.exc import DBAPIError, OperationalError, TimeoutError as PoolTimeout


def classify_auth_failure(error, *, login=False):
    temporary_message = "Sign-in temporarily unavailable. Try again later." if login else "Authentication temporarily unavailable. Try again later."
    if not login and isinstance(error, (AuthSessionMissingError, AuthInvalidJwtError)):
        return 401, "Invalid or expired authentication"
    # Installed SDK codes distinguish credentials from account restrictions and
    # provider faults. Neither raw status 400/401 nor exception text is evidence.
    if isinstance(error, AuthApiError):
        if error.status == 429 or error.code in {"over_request_rate_limit", "over_email_send_rate_limit", "over_sms_send_rate_limit"}:
            return 429, "Too many sign-in attempts. Try again later."
        if error.status >= 500 or error.code == "request_timeout":
            return 503, temporary_message
        if not login and error.code in {"bad_jwt", "invalid_jwt", "session_not_found"}:
            return 401, "Invalid or expired authentication"
        if not login and error.status == 403:
            return 403, "Account unavailable"
        if login and error.code == "invalid_credentials":
            return 401, "Invalid email or password"
        if error.code in {"user_banned", "email_not_confirmed", "phone_not_confirmed", "user_not_found"}:
            return 403, "Account unavailable"
    transient = isinstance(error, (AuthRetryableError, httpx.RequestError, PoolTimeout))
    if isinstance(error, AuthUnknownError):
        transient = isinstance(error.original_error, httpx.RequestError)
    if isinstance(error, DBAPIError):
        state = getattr(error.orig, "sqlstate", None)
        transient = error.connection_invalidated or (
            isinstance(error, OperationalError) and (
                state is None or state.startswith("08") or state in {"57P01", "57P02", "57P03", "53300"}
            )
        )
    if transient:
        return 503, temporary_message
    return 500, "Unable to sign in. Please try again later." if login else "Authentication could not be verified."
