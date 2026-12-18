import re


def parse_duration(duration_str: str) -> int:
    """Parse duration strings containing days, hours, minutes, seconds (e.g., '2d 4h 30m 10s') and return total seconds."""
    if not duration_str or not isinstance(duration_str, str):
        return 0
    
    # Patterns for days, hours, minutes, seconds
    days_match = re.findall(r'(\d+)\s*d', duration_str, re.I)
    hours_match = re.findall(r'(\d+)\s*h', duration_str, re.I)
    minutes_match = re.findall(r'(\d+)\s*m(?!s)', duration_str, re.I)
    seconds_match = re.findall(r'(\d+)\s*s', duration_str, re.I)
    
    days = int(days_match[0]) if days_match else 0
    hours = int(hours_match[0]) if hours_match else 0
    minutes = int(minutes_match[0]) if minutes_match else 0
    seconds = int(seconds_match[0]) if seconds_match else 0
    
    total_seconds = (days * 86400) + (hours * 3600) + (minutes * 60) + seconds
    return total_seconds
