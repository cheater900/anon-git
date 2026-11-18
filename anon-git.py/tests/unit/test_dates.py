"""Date parsing and offset helpers."""

from datetime import datetime, timedelta, timezone

import pytest
from helpers import EPOCH_2020
from hypothesis import given
from hypothesis import strategies as st

from anon_git.constants import KEPT_DAY, KEPT_MONTH, KEPT_YEAR
from anon_git.utils.dates import (
    calendar_unit_end,
    calendar_unit_start,
    git_date_iso,
    is_supported_git_date,
    local_datetime,
    parse_git_date,
    parse_target_date,
)


@given(
    st.datetimes(
        min_value=datetime(1970, 1, 2), max_value=datetime(9998, 12, 31), timezones=st.just(None)
    ),
    st.integers(min_value=-14 * 60, max_value=14 * 60),
    st.sampled_from(["space", "iso", "isoz"]),
)
def test_parse_target_date_round_trips(dt, offset_minutes, form):
    dt = dt.replace(microsecond=0)
    tz = timezone(timedelta(minutes=offset_minutes))
    if form == "isoz":
        tz = timezone.utc
    aware = dt.replace(tzinfo=tz)
    text = {
        "space": aware.strftime("%Y-%m-%d %H:%M:%S %z"),
        "iso": aware.isoformat(),
        "isoz": dt.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }[form]
    assert parse_target_date(text) == aware


def test_local_datetime_applies_offset():
    dt = local_datetime(EPOCH_2020, "-0530")
    assert dt == datetime(2020, 1, 1, tzinfo=timezone.utc) - timedelta(hours=5, minutes=30)


def test_git_date_iso_matches_python_isoformat():
    for offset in ("+0000", "-0000", "+0530", "-0800"):
        expected = datetime.fromtimestamp(EPOCH_2020, tz=timezone.utc).astimezone(
            datetime.strptime(offset, "%z").tzinfo
        )
        assert git_date_iso(f"{EPOCH_2020} {offset}".encode()) == expected.isoformat()


def test_bogus_offset_parses_like_git():
    # Git shows 1700000000 +9999 as 2023-11-19 02:52:20 (+99h99m wall clock).
    date = b"1700000000 +9999"
    assert parse_git_date(date) == datetime(2023, 11, 19, 2, 52, 20, tzinfo=timezone.utc)
    assert git_date_iso(date) == "2023-11-19T02:52:20+99:99"


@pytest.mark.parametrize(
    "unit, dt, start, end",
    [
        (
            KEPT_DAY,
            datetime(2020, 2, 29, 13, 37),
            datetime(2020, 2, 29),
            datetime(2020, 2, 29, 23, 59, 59),
        ),
        (
            KEPT_MONTH,
            datetime(2020, 2, 10, 8),
            datetime(2020, 2, 1),
            datetime(2020, 2, 29, 23, 59, 59),
        ),
        (
            KEPT_MONTH,
            datetime(2021, 12, 5),
            datetime(2021, 12, 1),
            datetime(2021, 12, 31, 23, 59, 59),
        ),
        (
            KEPT_YEAR,
            datetime(2021, 7, 4, 1),
            datetime(2021, 1, 1),
            datetime(2021, 12, 31, 23, 59, 59),
        ),
        (
            KEPT_YEAR,
            datetime(9999, 12, 31, 9),
            datetime(9999, 1, 1),
            datetime(9999, 12, 31, 23, 59, 59),
        ),
    ],
)
def test_calendar_unit_bounds(unit, dt, start, end):
    utc = {"tzinfo": timezone.utc}
    unit_start = calendar_unit_start(dt.replace(**utc), unit)
    assert unit_start == start.replace(**utc)
    assert calendar_unit_end(unit_start, unit) == end.replace(**utc)


MAX_UTC_EPOCH = 253402300799  # 9999-12-31 23:59:59 UTC
MIN_UTC_EPOCH = -62135596800  # 0001-01-01 00:00:00 UTC


@pytest.mark.parametrize(
    "date",
    [
        b"0 +0000",
        b"1700000000 +0530",
        b"%d +0000" % MAX_UTC_EPOCH,
        b"%d +0000" % MIN_UTC_EPOCH,
        b"%d +0000" % (MAX_UTC_EPOCH - 1),
    ],
)
def test_is_supported_git_date_accepts_range(date):
    assert is_supported_git_date(date)


@pytest.mark.parametrize(
    "date",
    [
        b"%d +0000" % (MAX_UTC_EPOCH + 1),
        b"%d +0000" % (MIN_UTC_EPOCH - 1),
        b"%d +0100" % MAX_UTC_EPOCH,
        b"%d -0100" % MIN_UTC_EPOCH,
        b"%d +0000" % (2**63),
        b"%d +0000" % (-(2**63)),
    ],
)
def test_is_supported_git_date_rejects_out_of_range(date):
    assert not is_supported_git_date(date)


def test_is_supported_git_date_rejects_wall_clock_overflow_only():
    # Instant fits; the +0100 wall clock lands in year 10000.
    assert not is_supported_git_date(b"%d +0100" % (MAX_UTC_EPOCH - 60))
    assert is_supported_git_date(b"%d -0100" % (MAX_UTC_EPOCH - 60))
