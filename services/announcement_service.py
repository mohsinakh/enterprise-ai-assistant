"""
Announcement Service — mock company news/notices feed.
Production swap: replace with Confluence or Notion API.
"""

from data.mock_data import ANNOUNCEMENTS


def get_announcements(category: str = "all", pinned_only: bool = False) -> dict:
    """Fetches company announcements, optionally filtered by category and/or pinned status."""
    anns = ANNOUNCEMENTS
    if category and category != "all":
        anns = [a for a in anns if a["category"] == category]
    if pinned_only:
        anns = [a for a in anns if a["pinned"]]

    anns = sorted(anns, key=lambda a: a["date"], reverse=True)
    return {"count": len(anns), "announcements": anns}
