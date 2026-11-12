from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, SelectField, SubmitField
from wtforms.validators import DataRequired, Length, Regexp, AnyOf

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=50)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8, max=128)])
    submit = SubmitField('Login')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[
        DataRequired(),
        Length(min=3, max=50),
        Regexp(r'^[A-Za-z0-9_]+$', message='Username must contain only letters, numbers, or underscores.')
    ])
    password = PasswordField('Password', validators=[
        DataRequired(),
        Length(min=8, max=128, message='Password must be between 8 and 128 characters long.'),
        Regexp(
            r'^(?=.*[A-Za-z])(?=.*\d)(?=.*[^A-Za-z0-9\s]).+$',
            message='Password must include at least one letter, one number, and one special character.'
        )
    ])
    submit = SubmitField('Register Employee Account')

class TicketForm(FlaskForm):
    title = StringField('Issue Title', validators=[DataRequired(), Length(min=5, max=100)])
    category = SelectField('Category', choices=[
        ('Hardware', 'Hardware'),
        ('Software', 'Software'),
        ('Network', 'Network'),
        ('Access', 'Access Control')
    ], validators=[DataRequired(), AnyOf(['Hardware', 'Software', 'Network', 'Access'])])
    priority = SelectField('Priority', choices=[
        ('Low', 'Low'),
        ('Medium', 'Medium'),
        ('High', 'High')
    ], validators=[DataRequired(), AnyOf(['Low', 'Medium', 'High'])])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=10, max=1000)])
    submit = SubmitField('Submit Ticket')

class EditDescriptionForm(FlaskForm):
    """Used strictly by Employees to update their own ticket description."""
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=10, max=1000)])
    submit = SubmitField('Update Description')

class UpdateStatusForm(FlaskForm):
    """Used strictly by IT Admins to triage and update ticket status."""
    status = SelectField('Status', choices=[
        ('Open', 'Open'),
        ('In Progress', 'In Progress'),
        ('Resolved', 'Resolved')
    ], validators=[DataRequired(), AnyOf(['Open', 'In Progress', 'Resolved'])])
    submit = SubmitField('Update Status')