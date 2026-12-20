"""Shared Meeting and Calendar data/helpers.

This module contains meeting detail records and calendar month utilities.
Tkinter UI implementations belong in the sibling meeting_windows.py module.
"""

import calendar
from datetime import datetime


MEETING_DETAILS = {
    "Team Standup Meeting": {
        "time": "09:30 AM - 10:00 AM",
        "date": "Tue, Dec 30, 2026",
        "department": "IT Team",
        "description": "Daily team sync to discuss project progress and blockers.",
    },
    "Project Review": {
        "time": "11:00 AM - 12:00 PM",
        "date": "Tue, Dec 30, 2026",
        "department": "Product Team",
        "description": "Review project milestones, dependencies and delivery progress.",
    },
    "Client Discussion": {
        "time": "02:00 PM - 03:00 PM",
        "date": "Tue, Dec 30, 2026",
        "department": "ABC Corp",
        "description": "Discuss client requirements, updates and proposed solutions.",
    },
    "Sprint Planning": {
        "time": "04:30 PM - 05:30 PM",
        "date": "Tue, Dec 30, 2026",
        "department": "Development Team",
        "description": "Plan sprint tasks, priorities and ownership.",
    },
}


def shift_month(year, month, offset):
    """Return the next or previous calendar month."""
    month += offset
    if month < 1:
        month = 12
        year -= 1
    elif month > 12:
        month = 1
        year += 1
    return year, month


def month_title(year, month):
    """Return the display title used in the Calendar header."""
    return datetime(year, month, 1).strftime("%B %Y")


def month_weeks(year, month):
    """Return the six-row month grid used by the Calendar panel."""
    return calendar.monthcalendar(year, month)
