from django import forms

from .models import Task


class TaskForm(forms.ModelForm):
    # One form for both pages: Add Task sends only the title, Edit Task sends
    # the title and the completed checkbox. The CharField strips whitespace,
    # so a blank or whitespace-only title fails as "required", and the model's
    # max_length=200 is checked here too.
    class Meta:
        model = Task
        fields = ['title', 'completed']
        error_messages = {
            'title': {
                'required': 'Enter a task title.',
                'max_length': 'Keep the title to 200 characters or fewer.',
            },
        }
