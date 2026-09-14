from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.api import learning_streak, serialize_preferences
from app.services import next_review, rank_youtube_candidates, safe_url, youtube_reference

def test_safe_url_rejects_unsafe_schemes():
    assert safe_url("https://example.com")
    assert not safe_url("javascript:alert(1)")

def test_spaced_repetition_moves_due_date():
    progress=SimpleNamespace(stability=1,review_count=0,success_count=0,last_reviewed_at=None,next_review_at=None)
    next_review(progress,"good")
    assert progress.review_count == 1 and progress.next_review_at > progress.last_reviewed_at


def test_dashboard_streak_accepts_yesterday_as_an_active_streak():
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    two_days_ago = yesterday - timedelta(days=1)
    activities = [SimpleNamespace(created_at=yesterday), SimpleNamespace(created_at=two_days_ago)]
    assert learning_streak(activities) == 2


def test_preference_serialization_has_only_public_fields():
    preferences = SimpleNamespace(daily_goal_minutes=30, reminders_enabled=True, preferred_difficulty="beginner", preferred_resource_type="balanced")
    assert serialize_preferences(preferences) == {
        "daily_goal_minutes": 30,
        "reminders_enabled": True,
        "preferred_difficulty": "beginner",
        "preferred_resource_type": "balanced",
    }


def test_youtube_playlist_reference_is_parsed_without_network():
    assert youtube_reference("https://www.youtube.com/playlist?list=PL123")== ("playlist", "PL123")


def test_youtube_video_reference_is_parsed_without_network():
    assert youtube_reference("https://youtu.be/abc123") == ("video", "abc123")


def test_youtube_ranking_rewards_relevance_and_popularity():
    ranked = rank_youtube_candidates("FastAPI dependency injection", [
        {"title": "Unrelated video", "description": "nothing about web APIs", "view_count": 9_000_000, "like_count": 5},
        {"title": "FastAPI dependency injection tutorial", "description": "Build FastAPI APIs with dependencies", "view_count": 500_000, "like_count": 30_000},
    ])
    assert ranked[0]["title"] == "FastAPI dependency injection tutorial"
