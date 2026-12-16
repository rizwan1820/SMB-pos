from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError, available_timezones


DEFAULT_BUSINESS_TIMEZONE = "Asia/Karachi"


@lru_cache(maxsize=1)
def supported_timezones() -> frozenset[str]:
    return frozenset(available_timezones())


def validate_business_timezone(value: str) -> str:
    if not isinstance(value, str):
        raise ValueError("Timezone must be an IANA identifier")

    value = value.strip()

    if not value or len(value) > 100:
        raise ValueError("Invalid business timezone")

    if value not in supported_timezones():
        raise ValueError("Unknown IANA timezone")

    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValueError("Unknown IANA timezone") from exc

    return value


def business_local_datetime(
    timezone_name: str,
    instant: datetime | None = None,
) -> datetime:
    zone = ZoneInfo(validate_business_timezone(timezone_name))

    if instant is None:
        instant = datetime.now(timezone.utc)

    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("Timezone-aware datetime required")

    return instant.astimezone(zone)


def business_date(
    timezone_name: str,
    instant: datetime | None = None,
) -> date:
    return business_local_datetime(timezone_name, instant).date()


def business_day_bounds(
    day: date,
    timezone_name: str,
) -> tuple[datetime, datetime]:
    zone = ZoneInfo(validate_business_timezone(timezone_name))

    start = datetime.combine(day, time.min, tzinfo=zone)
    end = datetime.combine(
        day + timedelta(days=1),
        time.min,
        tzinfo=zone,
    )

    return (
        start.astimezone(timezone.utc),
        end.astimezone(timezone.utc),
    )
