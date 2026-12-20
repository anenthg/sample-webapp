from flask import abort, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import select

from app.api import bp
from app.extensions import db
from app.models import Task

_STATUS_FILTERS = {"open": False, "done": True}


@bp.get("/tasks")
@login_required
def list_tasks():  # type: ignore[no-untyped-def]
    status = request.args.get("status", "all")
    query = select(Task).where(Task.owner_id == current_user.id)
    if status in _STATUS_FILTERS:
        query = query.where(Task.done.is_(_STATUS_FILTERS[status]))
    elif status != "all":
        return jsonify(error="status must be one of: all, open, done"), 400
    query = query.order_by(Task.done, Task.due_date.asc().nulls_last(), Task.id)
    tasks = db.session.scalars(query).all()
    return jsonify(tasks=[t.to_dict() for t in tasks])


@bp.post("/tasks/<int:task_id>/toggle")
@login_required
def toggle_task(task_id: int):  # type: ignore[no-untyped-def]
    task = db.session.get(Task, task_id)
    if task is None or task.owner_id != current_user.id:
        abort(404)
    task.done = not task.done
    db.session.commit()
    return jsonify(task=task.to_dict())


@bp.errorhandler(404)
def not_found(_err):  # type: ignore[no-untyped-def]
    return jsonify(error="not found"), 404
