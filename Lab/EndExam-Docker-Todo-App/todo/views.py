from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import TaskForm
from .models import Task


def task_list(request):
    # Read tasks from newest to oldest and pass them to the template.
    tasks = Task.objects.all().order_by('-created_at')
    return render(request, 'todo/task_list.html', {'tasks': tasks})


def add_task(request):
    # Only create a task when the form is submitted with POST.
    if request.method == 'POST':
        form = TaskForm(request.POST)

        # The form strips the title and rejects empty or whitespace-only titles.
        if form.is_valid():
            form.save()

            # Redirect after processing the form to avoid accidental resubmission.
            return redirect('task_list')
    else:
        # GET requests display the blank form.
        form = TaskForm()

    # An invalid POST shows the same page again with the error message.
    return render(request, 'todo/add_task.html', {'form': form})


def edit_task(request, task_id):
    # Return a 404 response if the requested task does not exist.
    task = get_object_or_404(Task, pk=task_id)

    if request.method == 'POST':
        # Bind the submitted data to the existing row, so save() updates it.
        form = TaskForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            return redirect('task_list')
    else:
        # GET requests show the form filled in with the current values.
        form = TaskForm(instance=task)

    return render(request, 'todo/edit_task.html', {'form': form, 'task': task})


@require_POST
def toggle_task(request, task_id):
    # Return a 404 response if the requested task does not exist.
    task = get_object_or_404(Task, pk=task_id)

    # Reverse the current completion state and save it to the database.
    task.completed = not task.completed
    task.save(update_fields=['completed'])

    return redirect('task_list')


@require_POST
def delete_task(request, task_id):
    # Fetch the task safely; a missing ID produces a 404 response.
    task = get_object_or_404(Task, pk=task_id)

    # Delete the database row.
    task.delete()

    return redirect('task_list')
