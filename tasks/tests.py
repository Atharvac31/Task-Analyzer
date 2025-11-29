from datetime import date, timedelta
from django.test import TestCase

from .scoring import (
    score_tasks,
    ScoringWeights,
)


class ScoringTests(TestCase):
    def test_urgent_and_important_beats_non_urgent(self):
        today = date.today()

        tasks = [
            {
                "id": "1",
                "title": "Non urgent but important",
                "due_date": today + timedelta(days=10),
                "estimated_hours": 3,
                "importance": 9,
                "dependencies": [],
            },
            {
                "id": "2",
                "title": "Urgent and important",
                "due_date": today,
                "estimated_hours": 3,
                "importance": 9,
                "dependencies": [],
            },
        ]

        scored, _ = score_tasks(tasks, ScoringWeights(), today=today)
        self.assertEqual(scored[0]["id"], "2")

    def test_quick_win_can_outrank_long_task_with_similar_importance(self):
        today = date.today()

        tasks = [
            {
                "id": "1",
                "title": "Long task",
                "due_date": today + timedelta(days=2),
                "estimated_hours": 8,
                "importance": 7,
                "dependencies": [],
            },
            {
                "id": "2",
                "title": "Quick win",
                "due_date": today + timedelta(days=2),
                "estimated_hours": 1,
                "importance": 7,
                "dependencies": [],
            },
        ]

        scored, _ = score_tasks(tasks, ScoringWeights(), today=today)
        self.assertEqual(scored[0]["id"], "2")

    def test_blocking_task_gets_extra_priority(self):
        today = date.today()
        # task A is depended on by B and C
        tasks = [
            {
                "id": "A",
                "title": "Core backend refactor",
                "due_date": today + timedelta(days=5),
                "estimated_hours": 5,
                "importance": 8,
                "dependencies": [],
            },
            {
                "id": "B",
                "title": "Feature using refactored backend",
                "due_date": today + timedelta(days=7),
                "estimated_hours": 3,
                "importance": 7,
                "dependencies": ["A"],
            },
            {
                "id": "C",
                "title": "Another feature blocked by backend",
                "due_date": today + timedelta(days=7),
                "estimated_hours": 4,
                "importance": 7,
                "dependencies": ["A"],
            },
        ]

        scored, _ = score_tasks(tasks, ScoringWeights(), today=today)
        # A should surface first because it unblocks others
        self.assertEqual(scored[0]["id"], "A")
