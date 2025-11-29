from __future__ import annotations
from datetime import date
from dataclasses import dataclass
from datetime import date
from typing import Dict, List, Tuple, Any, Set


@dataclass
class ScoringWeights:
    urgency: float = 0.4
    importance: float = 0.35
    effort: float = 0.15
    dependencies: float = 0.10


def days_until(due: date | None, today: date | None = None) -> int | None:
    if not due:
        return None
    today = today or date.today()
    return (due - today).days


def compute_urgency_score(due: date | None, today: date | None = None) -> float:
    """
    Higher = more urgent.
    Past due gets a strong boost.
    Due today > due tomorrow > ... up to some diminishing effect.
    """
    d = days_until(due, today)
    if d is None:
        return 0.0

    if d < 0:
        # past due
        return 1.5  # highest urgency
    if d == 0:
        return 1.3
    if d <= 3:
        return 1.1
    if d <= 7:
        return 0.9
    if d <= 14:
        return 0.7
    return 0.5  # far in future


def compute_effort_score(estimated_hours: float) -> float:
    """
    Quick wins (low effort) should be more attractive.
    We invert hours with a cap so it doesn't dominate.
    """
    # 1 / (1 + hours) in [~0,1]
    base = 1.0 / (1.0 + max(0.0, estimated_hours))
    return base  # 0–1


def compute_dependency_influence(
    tasks: List[Dict[str, Any]]
) -> Tuple[Dict[str, int], List[Tuple[str, str]]]:
    """
    For each task ID, count how many other tasks depend on it.
    Also detect circular dependencies using DFS.
    Returns:
        dependents_count: {task_id: number_of_tasks_that_depend_on_it}
        cycles: list of (from_id, to_id) edges that form part of a cycle
    """
    # Build graph: task_id -> list of ids it depends on
    graph: Dict[str, List[str]] = {}
    for t in tasks:
        tid = str(t.get("id", ""))
        deps = [str(d) for d in t.get("dependencies", [])]
        graph[tid] = deps

    # Count dependents: reverse edges
    dependents_count: Dict[str, int] = {tid: 0 for tid in graph.keys()}
    for tid, deps in graph.items():
        for dep in deps:
            if dep in dependents_count:
                dependents_count[dep] += 1

    # Detect cycles using DFS
    visited: Set[str] = set()
    stack: Set[str] = set()
    cycles: List[Tuple[str, str]] = []

    def dfs(node: str):
        if node in stack:
            return
        if node in visited:
            return

        visited.add(node)
        stack.add(node)
        for nei in graph.get(node, []):
            if nei in stack:
                cycles.append((node, nei))
            else:
                dfs(nei)
        stack.remove(node)

    for node in graph.keys():
        if node not in visited:
            dfs(node)

    return dependents_count, cycles


def score_task(
    task: Dict[str, Any],
    dependents_count: Dict[str, int],
    weights: ScoringWeights,
    today: date | None = None,
) -> float:
    """
    Returns a numeric score. Higher = higher priority.
    """
    today = today or date.today()

    # Normalize importance to [0,1]
    importance_raw = float(task.get("importance", 0))
    importance_score = importance_raw / 10.0  # since 1–10

    # Urgency factor (0–1.5 approx)
    urgency_score = compute_urgency_score(task.get("due_date"), today)

    # Effort (0–1, smaller hours -> larger score)
    effort_score = compute_effort_score(float(task.get("estimated_hours", 0)))

    # Dependency factor: number of tasks blocked by this one
    tid = str(task.get("id", ""))
    n_blocked = dependents_count.get(tid, 0)
    # compress using log-like scaling: 0, 1->0.3, 2->0.5, >=3->0.7 approx
    if n_blocked == 0:
        dep_score = 0.0
    elif n_blocked == 1:
        dep_score = 0.3
    elif n_blocked == 2:
        dep_score = 0.5
    else:
        dep_score = 0.7

    # Weighted sum. We also multiply urgency by importance so
    # unimportant but urgent tasks don't always dominate.
    combined_urgency = urgency_score * importance_score

    total_score = (
        weights.urgency * combined_urgency
        + weights.importance * importance_score
        + weights.effort * effort_score
        + weights.dependencies * dep_score
    )

    # Scale to a more readable range (~0–100)
    return round(total_score * 100.0, 2)


def score_tasks(
    tasks: List[Dict[str, Any]],
    weights: ScoringWeights | None = None,
    today: date | None = None,
) -> Tuple[List[Dict[str, Any]], List[Tuple[str, str]]]:
    """
    Main entrypoint used by views.
    Mutates each task dict to add a 'score' field.
    Returns (scored_tasks_sorted_desc, cycles).
    """
    weights = weights or ScoringWeights()
    dependents_count, cycles = compute_dependency_influence(tasks)

    for t in tasks:
        t["score"] = score_task(t, dependents_count, weights, today)

    tasks_sorted = sorted(tasks, key=lambda x: x["score"], reverse=True)
    return tasks_sorted, cycles

def calculate_task_score(task, all_tasks):
    score = 0

    # Urgency
    if task["due_date"]:
        days_left = (task["due_date"] - date.today()).days
        if days_left < 0:
            score += 30
        else:
            score += max(0, 20 - days_left)

    # Importance
    score += task["importance"] * 2

    # Effort (lower hours → more score)
    score += max(0, 10 - task["estimated_hours"])

    # Dependencies (tasks blocking others = more important)
    score += len(task["dependencies"]) * 5

    return score
