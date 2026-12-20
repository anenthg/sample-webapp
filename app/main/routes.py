from flask import flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from app.extensions import db
from app.main import bp
from app.main.forms import TaskForm
from app.models import Priority, Task


@bp.get("/")
def index():  # type: ignore[no-untyped-def]
    return render_template("main/index.html")


@bp.get("/tasks")
@login_required
def tasks():  # type: ignore[no-untyped-def]
    return render_template("main/tasks.html")


@bp.route("/tasks/new", methods=["GET", "POST"])
@login_required
def new_task():  # type: ignore[no-untyped-def]
    form = TaskForm()
    if form.validate_on_submit():
        task = Task(
            owner_id=current_user.id,
            title=form.title.data or "",
            priority=Priority(form.priority.data),
            due_date=form.due_date.data,
        )
        db.session.add(task)
        db.session.commit()
        flash("Task created.", "success")
        return redirect(url_for("main.tasks"))
    status = 422 if form.errors else 200
    return render_template("main/task_form.html", form=form), status


@bp.get("/tasks/export")
def export_tasks():  # type: ignore[no-untyped-def]
    return render_template("main/tasks.html")
