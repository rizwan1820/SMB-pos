import unittest
from datetime import date, datetime, timedelta, timezone

from app.services.business_time import (
    business_date,
    business_day_bounds,
    business_local_datetime,
    validate_business_timezone,
)
from app.schemas.business import BusinessSettingsUpdate
from pydantic import ValidationError


class BusinessTimezoneTests(unittest.TestCase):

    def test_valid_timezone(self):
        self.assertEqual(
            validate_business_timezone("Asia/Karachi"),
            "Asia/Karachi",
        )

    def test_invalid_timezones(self):
        for value in ("", "Invalid/Zone", "../UTC", "+05:00", None):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_business_timezone(value)

    def test_business_midnight(self):
        instant = datetime(
            2026, 12, 15, 21, 30, tzinfo=timezone.utc
        )

        self.assertEqual(
            business_date("Asia/Karachi", instant),
            date(2026, 12, 16),
        )

        self.assertEqual(
            business_date("America/New_York", instant),
            date(2026, 12, 15),
        )

    def test_pakistan_day_bounds(self):
        start, end = business_day_bounds(
            date(2026, 12, 16), "Asia/Karachi"
        )

        self.assertEqual(
            start,
            datetime(2026, 12, 15, 19, tzinfo=timezone.utc),
        )

        self.assertEqual(end - start, timedelta(hours=24))

    def test_dst_spring_day(self):
        start, end = business_day_bounds(
            date(2026, 3, 8), "America/New_York"
        )
        self.assertEqual(end - start, timedelta(hours=23))

    def test_dst_autumn_day(self):
        start, end = business_day_bounds(
            date(2026, 11, 1), "America/New_York"
        )
        self.assertEqual(end - start, timedelta(hours=25))

    def test_naive_datetime_rejected(self):
        with self.assertRaises(ValueError):
            business_local_datetime(
                "Asia/Karachi", datetime(2026, 12, 16)
            )

    def test_settings_timezone_validation(self):
        settings = BusinessSettingsUpdate(timezone="Europe/London")
        self.assertEqual(settings.timezone, "Europe/London")

        for value in ("Invalid/Zone", "", None):
            with self.assertRaises(ValidationError):
                BusinessSettingsUpdate(timezone=value)

    def test_settings_timezone_omission(self):
        settings = BusinessSettingsUpdate()
        self.assertNotIn(
            "timezone",
            settings.model_dump(exclude_unset=True),
        )

# End of utility and schema tests.


class TimezoneResponseTests(unittest.TestCase):

    def test_authenticated_response_exposes_timezone(self):
        from uuid import uuid4
        from app.auth.actor import Actor
        from app.services.user_service import current_user_response

        actor = Actor(
            id=uuid4(),
            name="Synthetic actor",
            business_id=uuid4(),
            role_id=uuid4(),
            status="active",
            is_platform_admin=False,
            created_at=datetime.now(timezone.utc),
            currency="USD",
            timezone="America/New_York",
        )

        response = current_user_response(actor)
        self.assertEqual(response["timezone"], "America/New_York")
        self.assertEqual(response["currency"], "USD")
        self.assertEqual(response["business_id"], actor.business_id)
