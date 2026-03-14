"""
Datetime utilities for timezone conversion and formatting
"""
from datetime import datetime, timedelta, timezone
from typing import Optional


def now_utc() -> datetime:
    """
    Get current time in UTC with timezone info.
    
    Returns:
        Current datetime in UTC
    """
    return datetime.now(timezone.utc)


def to_utc(dt: datetime) -> datetime:
    """
    Convert datetime to UTC.
    
    Args:
        dt: Datetime object (can be naive or tz-aware)
    
    Returns:
        Datetime in UTC
    """
    if dt is None:
        return None

    if dt.tzinfo is None:
        # Assume UTC if naive
        return dt.replace(tzinfo=timezone.utc)
    
    # Convert to UTC
    return dt.astimezone(timezone.utc)


def format_for_api(dt: datetime) -> str:
    """
    Format datetime for API response (ISO 8601).
    
    Args:
        dt: Datetime to format
    
    Returns:
        ISO 8601 formatted string
    """
    if not dt:
        return None

    dt_utc = to_utc(dt)
    return dt_utc.isoformat()


def get_relative_time(dt: datetime) -> str:
    """
    Format datetime as relative time (e.g., "2 minutes ago").
    
    Args:
        dt: Datetime to format
    
    Returns:
        Human-readable relative time string
    """
    if not dt:
        return None

    dt_utc = to_utc(dt)
    now = now_utc()
    delta = now - dt_utc

    seconds = int(delta.total_seconds())

    if seconds < 60:
        return f"{seconds}s ago" if seconds > 1 else "now"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes}m ago" if minutes > 1 else "1m ago"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours}h ago" if hours > 1 else "1h ago"
    elif seconds < 604800:
        days = seconds // 86400
        return f"{days}d ago" if days > 1 else "1d ago"
    elif seconds < 2592000:
        weeks = seconds // 604800
        return f"{weeks}w ago" if weeks > 1 else "1w ago"
    else:
        months = seconds // 2592000
        return f"{months}mo ago" if months > 1 else "1mo ago"


def get_display_time(dt: datetime, include_time: bool = True) -> str:
    """
    Format datetime for display (e.g., "Mar 14, 2026 2:30 PM").
    
    Args:
        dt: Datetime to format
        include_time: Whether to include time component
    
    Returns:
        Formatted date string
    """
    if not dt:
        return None

    dt_utc = to_utc(dt)

    if include_time:
        return dt_utc.strftime("%b %d, %Y %I:%M %p")
    else:
        return dt_utc.strftime("%b %d, %Y")


def get_timestamp_with_relative(dt: datetime) -> dict:
    """
    Get both absolute and relative time representations.
    
    Args:
        dt: Datetime to format
    
    Returns:
        Dictionary with both timestamp formats
    """
    if not dt:
        return {"iso": None, "display": None, "relative": None}

    return {
        "iso": format_for_api(dt),
        "display": get_display_time(dt),
        "relative": get_relative_time(dt),
    }


def is_today(dt: datetime) -> bool:
    """
    Check if datetime is today (in UTC).
    
    Args:
        dt: Datetime to check
    
    Returns:
        True if same day as today
    """
    if not dt:
        return False

    dt_utc = to_utc(dt)
    today = now_utc().date()
    return dt_utc.date() == today


def is_yesterday(dt: datetime) -> bool:
    """
    Check if datetime is yesterday (in UTC).
    
    Args:
        dt: Datetime to check
    
    Returns:
        True if same day as yesterday
    """
    if not dt:
        return False

    dt_utc = to_utc(dt)
    yesterday = (now_utc() - timedelta(days=1)).date()
    return dt_utc.date() == yesterday


def format_smart_time(dt: datetime) -> str:
    """
    Format datetime intelligently:
    - "Today 2:30 PM" for today
    - "Yesterday 2:30 PM" for yesterday
    - "Mar 14 2:30 PM" for this year
    - "Mar 14, 2025 2:30 PM" for other years
    
    Args:
        dt: Datetime to format
    
    Returns:
        Smartly formatted time string
    """
    if not dt:
        return None

    dt_utc = to_utc(dt)
    now = now_utc()

    if is_today(dt_utc):
        return f"Today {dt_utc.strftime('%I:%M %p')}"
    elif is_yesterday(dt_utc):
        return f"Yesterday {dt_utc.strftime('%I:%M %p')}"
    elif dt_utc.year == now.year:
        return dt_utc.strftime("%b %d %I:%M %p")
    else:
        return dt_utc.strftime("%b %d, %Y %I:%M %p")


def time_until(target_dt: datetime) -> dict:
    """
    Calculate time remaining until a target datetime.
    
    Args:
        target_dt: Target datetime
    
    Returns:
        Dictionary with days, hours, minutes, seconds
    """
    if not target_dt:
        return None

    target_utc = to_utc(target_dt)
    now = now_utc()

    if target_utc < now:
        # Target is in the past
        return {
            "total_seconds": 0,
            "days": 0,
            "hours": 0,
            "minutes": 0,
            "seconds": 0,
            "is_past": True,
            "readable": "Time has passed",
        }

    delta = target_utc - now
    total_seconds = int(delta.total_seconds())
    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    # Readable format
    if days > 0:
        time_str = f"{days}d {hours}h {minutes}m"
    elif hours > 0:
        time_str = f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        time_str = f"{minutes}m {seconds}s"
    else:
        time_str = f"{seconds}s"

    return {
        "total_seconds": total_seconds,
        "days": days,
        "hours": hours,
        "minutes": minutes,
        "seconds": seconds,
        "is_past": False,
        "readable": time_str,
    }
