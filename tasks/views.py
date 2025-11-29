from datetime import datetime, date

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .scoring import calculate_task_score


def _get_tasks_from_request(request):
    """
    Accept either:
    - a JSON array of tasks
    - or an object with 'tasks': [ ... ]
    """
    data = request.data
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and "tasks" in data:
        return data["tasks"]
    return []


def _parse_due_dates_inplace(tasks):
    """
    Convert 'due_date' string -> date object.
    If invalid, set to None so scoring function can still work.
    """
    for t in tasks:
        raw = t.get("due_date")
        if isinstance(raw, str) and raw:
            try:
                t["due_date"] = datetime.strptime(raw, "%Y-%m-%d").date()
            except ValueError:
                t["due_date"] = None


@api_view(["POST"])
def analyze_tasks(request):
    """
    POST /api/tasks/analyze/

    Body:
      - [ {task}, {task}, ... ]
        OR
      - { "tasks": [ {task}, ... ] }

    Returns:
      - List of tasks sorted by 'score' (descending).
    """
    tasks = _get_tasks_from_request(request)

    if not tasks:
        return Response(
            {"detail": "No tasks provided."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # Convert due_date strings to date objects
    _parse_due_dates_inplace(tasks)

    # Calculate score for each task
    for t in tasks:
        t["score"] = calculate_task_score(t, tasks)

    sorted_tasks = sorted(tasks, key=lambda x: x["score"], reverse=True)
    return Response(sorted_tasks, status=status.HTTP_200_OK)


@api_view(["GET"])
def suggest_tasks(request):
    """
    GET /api/tasks/suggest/

    For this assignment, we expect the same payload format as /api/tasks/analyze/,
    but sent in the GET body.

    Example body:
    [
      {
        "id": "1",
        "title": "Fix login bug",
        "due_date": "2025-11-30",
        "estimated_hours": 3,
        "importance": 8,
        "dependencies": []
      },
      ...
    ]

    Returns:
      {
        "suggestions": [
          {
            "task": { ...task fields incl. score... },
            "explanation": "why this was chosen"
          },
          ...
        ]
      }
    """
    tasks = _get_tasks_from_request(request)

    if not tasks:
        return Response(
            {
                "detail": (
                    "No tasks provided. Send a JSON array of tasks or an object "
                    "with a 'tasks' field in the GET body."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    _parse_due_dates_inplace(tasks)

    # Score tasks using the same core algorithm
    for t in tasks:
        t["score"] = calculate_task_score(t, tasks)

    tasks_sorted = sorted(tasks, key=lambda x: x["score"], reverse=True)
    top3 = tasks_sorted[:3]

    today = date.today()
    suggestions = []

    for task in top3:
        explanation_parts = []

        # 1) Urgency explanation
        due = task.get("due_date")
        if isinstance(due, date):
            days_left = (due - today).days
            if days_left < 0:
                explanation_parts.append("This task is past its due date.")
            elif days_left == 0:
                explanation_parts.append("This task is due today.")
            elif days_left <= 3:
                explanation_parts.append("This task is due very soon.")
            elif days_left <= 7:
                explanation_parts.append("This task is due within a week.")
            else:
                explanation_parts.append("This task has a relatively distant deadline.")
        else:
            explanation_parts.append("This task has no clear due date.")

        # 2) Importance explanation
        importance = task.get("importance")
        if importance is not None:
            if importance >= 8:
                explanation_parts.append(
                    f"It has very high importance rated {importance}/10."
                )
            elif importance >= 5:
                explanation_parts.append(
                    f"It has moderate importance rated {importance}/10."
                )
            else:
                explanation_parts.append(
                    f"It has relatively low importance rated {importance}/10."
                )

        # 3) Effort explanation
        hours = task.get("estimated_hours")
        if hours is not None:
            if hours <= 2:
                explanation_parts.append("It is a quick win with low effort.")
            elif hours <= 5:
                explanation_parts.append("It requires a moderate amount of effort.")
            else:
                explanation_parts.append("It is a heavy, high-effort task.")

        suggestions.append(
            {
                "task": task,
                "explanation": " ".join(explanation_parts),
            }
        )

    return Response({"suggestions": suggestions}, status=status.HTTP_200_OK)
