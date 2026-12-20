from datetime import UTC, datetime

from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, ValidationError
from wtforms.fields.choices import SelectChoice
from wtforms.validators import DataRequired, Length, Optional

from app.models import Priority


class TaskForm(FlaskForm):
    title = StringField(
        "Title",
        validators=[DataRequired(message="Title is required."), Length(max=120)],
        filters=[lambda v: v.strip() if isinstance(v, str) else v],
    )
    priority = SelectField(
        "Priority",
        choices=[SelectChoice(p.value, p.value.capitalize()) for p in Priority],
        default=Priority.MEDIUM.value,
    )
    due_date = DateField("Due date", validators=[Optional()])

    def validate_due_date(self, field: DateField) -> None:
        if field.data is not None and field.data < datetime(2000, 1, 1, tzinfo=UTC).date():
            raise ValidationError("Due date cannot be in the past.")
