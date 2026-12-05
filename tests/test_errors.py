"""tests/test_errors.py - היררכיית השגיאות."""
import pytest

from attendance_report.errors import (
    AttendanceError, ClassificationError, InvariantError, ParseError, RenderError,
)


@pytest.mark.parametrize("error", [ClassificationError, ParseError, InvariantError, RenderError])
def test_every_project_error_is_an_attendance_error(error):
    assert issubclass(error, AttendanceError)


def test_input_errors_are_still_value_errors_and_render_errors_runtime_errors():
    assert issubclass(ClassificationError, ValueError)
    assert issubclass(ParseError, ValueError)
    assert issubclass(InvariantError, ValueError)
    assert issubclass(RenderError, RuntimeError)


def test_a_generic_error_is_not_an_attendance_error():
    assert not issubclass(ValueError, AttendanceError)
