# End Exam: Containerize an Existing Application

**Backend Development Lab, Final Examination** · CSFS3008P · B.Tech Full Stack, Semester 5 · UPES
Student: Suryansh Mishra (590012069, `smirk-dev`) · Instructor: Dr. Prateek Raj Gautam

Manual: `Lectures/Backend Development/Lab/END EXAM.md`, "Final Examination Task: Containerize an
Existing Application" (60 marks).

## Application description

**Task Tracker**, the Django To-Do app from [Experiment 15 (v2)](../Exp15-Django-Todo-App/),
packaged as a Docker image. You can add a task, see every task newest first, edit a task's
title, mark a task complete or incomplete, and delete it. Tasks are rows in a SQLite database. In the container
that file is `/app/data/db.sqlite3`, and `/app/data` is mounted from `docker-data/` on the host,
so the tasks are still there after the container is removed.

| Operation | Route | Method |
|---|---|---|
| View all tasks | `/` | GET |
| Create a task | `/add/` | GET (form), POST (save) |
| Update: edit the title and the completed box | `/task/<id>/edit/` | GET (form filled in), POST (save) |
| Update: mark complete / incomplete | `/toggle/<id>/` | POST |
| Delete a task | `/delete/<id>/` | POST |
| Admin site | `/admin/` | Django admin |

Every POST form carries a CSRF token. A GET on toggle or delete returns 405, and an unknown id returns 404
(also on the edit page). Add and Edit use the same `TaskForm` (`todo/forms.py`). The title is stripped,
it must not be empty and it can be at most 200 characters. An invalid form comes back with the message
under the field, for example "Enter a task title.".

## Technologies used

| Part | What |
|---|---|
| Language | Python 3.13 (image), Django 6.1.3 |
| Database | SQLite (one file, `db.sqlite3`) |
| App server | Gunicorn 27.0.1, 2 workers, bound to `0.0.0.0:8000` |
| Static files | WhiteNoise 6.12.0 (serves CSS, JS and the logo from `/app/staticfiles`) |
| Container | Docker, base image `python:3.13-slim` |
| Tested with | Docker Desktop on Windows 11 (server 29.5.2), Git Bash and PowerShell |

## Project structure

```text
EndExam-Docker-Todo-App/
├── manage.py
├── requirements.txt        pinned dependencies
├── todo_project/           settings, urls, wsgi
├── todo/                   models, views, urls, templates, static, migrations, tests
├── Dockerfile
├── .dockerignore
├── README.md
├── docker-data/            mounted at /app/data, holds db.sqlite3
│   ├── .gitkeep
│   └── db.sqlite3
└── screenshots/
```

## What changed from Exp 15 v2

The model, the list/toggle/delete views and the static files are the same as Exp 15 v2. The
**edit view** is new:

- `todo/forms.py`: `TaskForm`, a `ModelForm` on `title` and `completed`. `add_task` now uses it
  too, so both pages validate the same way, and a blank title shows an error instead of being
  ignored silently.
- `edit_task` view and `task/<id>/edit/` URL (`get_object_or_404`, then redirect to the list after
  saving), `edit_task.html`, and an **Edit** button on every row of the list.
- 8 more tests (32 in total). The edit tests cover the form filled in on GET, a valid POST
  that saves and redirects, invalid POSTs (blank, missing, 201 characters) shown again with
  errors, 404 on an unknown id, CSRF, and the Edit link on every row.

The settings changed so the app can run inside a container:

- `DATA_DIR` environment variable picks the database folder. The image sets it to `/app/data`.
  If it is not set, the database stays next to `manage.py` as before.
- `DJANGO_DEBUG`, `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS` are read from the environment.
  Without them, the app behaves like Exp 15: debug on, hosts `localhost`, `127.0.0.1` and `[::1]`.
  The image turns debug off.
- WhiteNoise middleware and `STATIC_ROOT`, because with debug off Django does not serve static
  files itself.
- `requirements.txt` adds `gunicorn` and `whitenoise`, every version pinned.

## Local setup (without Docker)

```bash
python -m venv venv
venv\Scripts\activate             # Git Bash: source venv/Scripts/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver        # http://127.0.0.1:8000/
python manage.py test todo        # 32 tests
```

Gunicorn does not run on Windows, so locally the app uses Django's `runserver`. Inside the
container it runs under Gunicorn.

## Dockerfile

[`Dockerfile`](Dockerfile) has a comment on every step. Here it is without the comments:

```dockerfile
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN python manage.py collectstatic --noinput
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app
USER appuser
ENV PORT=8000 \
    DATA_DIR=/app/data \
    DJANGO_DEBUG=0
EXPOSE 8000
CMD ["sh", "-c", "python manage.py migrate --noinput && exec gunicorn todo_project.wsgi:application --bind 0.0.0.0:${PORT} --workers 2 --access-logfile -"]
```

| Manual requirement | Line |
|---|---|
| Appropriate base image | `FROM python:3.13-slim`, the official slim image. Django 6.1 needs Python 3.12 or newer |
| Working directory | `WORKDIR /app` |
| Copy dependency files | `COPY requirements.txt .` comes before the source, so the pip layer is cached |
| Install dependencies | `RUN pip install --no-cache-dir -r requirements.txt` |
| Copy application source | `COPY . .` (`.dockerignore` filters it) |
| Set the application port | `ENV PORT=8000` |
| Expose the container port | `EXPOSE 8000` |
| Start with `CMD` or `ENTRYPOINT` | `CMD [...]`: runs migrations, then Gunicorn |
| Listen on `0.0.0.0` | `--bind 0.0.0.0:${PORT}` (the log shows `Listening at: http://0.0.0.0:8000`) |

`migrate` runs every time the container starts. When `docker-data/` is empty, it creates
`db.sqlite3` and the tables. When the file is already there, it prints "No migrations to
apply" and leaves the data alone.

The container runs as `appuser` (uid 1000) instead of root. I checked that this user can write
to the bind mount on Docker Desktop for Windows. There the mounted folder shows up as
`drwxrwxrwx root root`, and `db.sqlite3` was created and updated as `appuser` (screenshot 04).
On a Linux host the folder has to be writable by uid 1000, which is the usual uid of the
first user account.

## .dockerignore

`docker-data/` (the data is mounted, not copied into the image), `venv/`, `.venv/`,
`**/__pycache__/`, `**/*.pyc`, `**/*.sqlite3`, `staticfiles/`, `.git`, `.env`, `screenshots/` and
the Docker/README files themselves. The `**/` prefix matters. A plain `__pycache__/` only
matches at the top of the build context and lets `todo/__pycache__` into the image. I checked
the final image:

```text
$ docker run --rm todo-app:v1 sh -c "find /app -name '*.sqlite3' -o -name __pycache__ | wc -l; ls -A /app"
0
data
manage.py
requirements.txt
staticfiles
todo
todo_project
```

## Build the image

```bash
docker build -t todo-app:v1 .
docker images todo-app
```

## Run the container

The app listens on port **8000** inside the container. It is published on host port **8080**,
so the mapping is `-p 8080:8000` (host:container).

Bash (Linux, macOS, Git Bash):

```bash
docker run -d \
  --name todo-app \
  -p 8080:8000 \
  -v "$(pwd)/docker-data:/app/data" \
  todo-app:v1
```

In Git Bash on Windows, run `export MSYS_NO_PATHCONV=1` first. Otherwise Git Bash rewrites
the `:/app/data` part of the `-v` argument into a Windows path.

Windows PowerShell:

```powershell
docker run -d `
  --name todo-app `
  -p 8080:8000 `
  -v "${PWD}/docker-data:/app/data" `
  todo-app:v1
```

Both forms were run from this folder and mounted the same `docker-data/`.

## Application URL

<http://localhost:8080>

If port 8080 is taken, change only the host side, for example `-p 8081:8000`, and open
`http://localhost:8081`.

## Volume mapping

```text
host:       EndExam-Docker-Todo-App/docker-data/db.sqlite3
                       │   -v "$(pwd)/docker-data:/app/data"
container:  /app/data/db.sqlite3   ← DATA_DIR=/app/data → DATABASES['default']['NAME']
```

- `-v <host folder>:<container folder>` is a **bind mount**. `/app/data` inside the container
  is the same folder as `docker-data/` on the host, not a copy. A file written in one shows up
  in the other straight away.
- The path on the right must be the folder the app writes to. The image sets `DATA_DIR=/app/data`,
  and `settings.py` builds the database path from it.
- The container's own filesystem is deleted by `docker rm`. The mounted folder is on the host,
  so `docker rm` does not touch it.
- `docker-data/` is committed with the database from my test run. The five tasks in the
  screenshots are there when the container starts. To start empty, delete
  `docker-data/db.sqlite3` and run the container again. `migrate` will create a new empty
  database.

## Data persistence test

1. Run the container (command above) and open <http://localhost:8080>.
2. Add a few tasks, mark one complete, delete one.
3. Check that the database is on the host: `ls -la docker-data` shows `db.sqlite3`.
4. Stop and remove the container:
   ```bash
   docker stop todo-app
   docker rm todo-app
   docker ps -a --filter name=todo-app    # nothing listed
   ```
5. Create a new container with the same volume (the same `docker run` command).
6. Open <http://localhost:8080> again. The same tasks are there with the same complete/incomplete
   state. `docker ps` shows a new container ID.

## Useful Docker commands

| Command | What it does |
|---|---|
| `docker build -t todo-app:v1 .` | Build the image from the Dockerfile in this folder |
| `docker images todo-app` | List the image, its ID and size |
| `docker run -d --name todo-app -p 8080:8000 -v "$(pwd)/docker-data:/app/data" todo-app:v1` | Start a container in the background with the port and volume mapped |
| `docker ps` | Running containers (`docker ps -a` includes stopped ones) |
| `docker logs todo-app` | Migration output, Gunicorn start-up and access log (`-f` to follow) |
| `docker exec todo-app ls -la /app/data` | Run a command inside the running container |
| `docker exec -it todo-app sh` | Open a shell inside the container |
| `docker exec todo-app python manage.py test todo` | Run the test suite inside the container |
| `docker exec -it todo-app python manage.py createsuperuser` | Create an admin user for `/admin/` (stored in `docker-data/db.sqlite3`) |
| `docker stop todo-app` | Stop the container |
| `docker start todo-app` | Start the same stopped container again |
| `docker rm todo-app` | Remove the stopped container (`docker-data/` is kept) |
| `docker rmi todo-app:v1` | Remove the image |

To query the tasks from inside the container (the slim image has no `sqlite3` binary, so this
uses Python's built-in `sqlite3` module):

```bash
docker exec todo-app python -c "import sqlite3; db = sqlite3.connect('/app/data/db.sqlite3'); [print(row) for row in db.execute('SELECT id, title, completed FROM todo_task ORDER BY id')]"
```

## Requirements checklist

| Manual | Where |
|---|---|
| 1. Packaged using a Dockerfile | [`Dockerfile`](Dockerfile) |
| 2. Dependencies installed inside the image | `pip install -r requirements.txt` in the build (screenshot 01) |
| 3. Runs inside a container | `docker ps` shows `Up`; Gunicorn log (screenshots 02, 08) |
| 4. Exposed through a mapped host port | `-p 8080:8000`, `0.0.0.0:8080->8000/tcp` in `docker ps` |
| 5. Data in a local directory mounted as a volume | `-v "$(pwd)/docker-data:/app/data"` (screenshot 04) |
| 6. Data kept after stop, remove, recreate | screenshots 05, 06, 07 |
| 7. Documentation | this README |
| Create, view, update, complete, delete | `/add/`, `/`, `/task/<id>/edit/`, `/toggle/<id>/`, `/delete/<id>/` (screenshots 09, 10) |
| Required files | app source, `Dockerfile`, `.dockerignore`, `README.md`, `docker-data/` |
| `docker build`, `run`, `ps`, `logs`, `stop`, `rm`, `exec` | all used below and in the screenshots |

## Screenshots

| # | Manual evidence | File |
|---|---|---|
| 1 | Successful image build | [`01-docker-build.png`](screenshots/01-docker-build.png) |
| 2 | Running container (`docker ps`) | [`02-docker-ps.png`](screenshots/02-docker-ps.png) |
| 3 | Application in the browser | [`03-app-running-in-browser.png`](screenshots/03-app-running-in-browser.png) |
| 4 | Data stored in `docker-data/` | [`04-data-in-docker-data.png`](screenshots/04-data-in-docker-data.png) |
| 5 | Container stopped and removed | [`05-container-stopped-and-removed.png`](screenshots/05-container-stopped-and-removed.png) |
| 6 | New container created | [`06-new-container-created.png`](screenshots/06-new-container-created.png) |
| 7 | Data available after recreating | [`07-data-after-recreate-browser.png`](screenshots/07-data-after-recreate-browser.png), [`07-data-after-recreate-terminal.png`](screenshots/07-data-after-recreate-terminal.png) |
| extra | `docker logs` after the CRUD requests | [`08-docker-logs.png`](screenshots/08-docker-logs.png) |
| extra | Create, edit, complete, delete over HTTP with curl | [`09-crud-over-http.png`](screenshots/09-crud-over-http.png) |
| extra | The edit form for task 3 | [`10-edit-form-in-browser.png`](screenshots/10-edit-form-in-browser.png) |

Screenshots 03 and 07 show the same list on purpose. The first was taken before
`docker stop` / `docker rm`, the second after the new container started (container
`9dc40b8f7c4e` before, `dddf7ed6ea85` after). Task 3 is the one edited through `/task/3/edit/`.
It was added as "Finish Research Methodology slides" and saved as "Finish the Research
Methodology slides and mail them to the group", and the new title is there in both.

## Checks run

On 2026-12-01, from Git Bash on Windows 11 with Docker Desktop (server 29.5.2). Port 8080 was
checked first (`netstat -ano`, nothing listening), so the manual's host port is used.

**Tests.** 32 tests: the 24 from Exp 15 v2 plus 8 for the edit view and the shared form. They
pass locally and inside the image:

```text
$ python manage.py test todo
Found 32 test(s).
Ran 32 tests in 3.693s
OK

$ docker run --rm todo-app:v1 python manage.py test todo
Ran 32 tests in 1.792s
OK
```

**Build.** `docker build --no-cache -t todo-app:v1 .` finished all 7 steps. pip installed
Django 6.1.3, asgiref 3.13.0, gunicorn 27.0.1, sqlparse 0.6.1, tzdata 2026.6 and whitenoise
6.12.0, and `collectstatic` copied 136 static files.

```text
$ docker images todo-app
IMAGE         ID             DISK USAGE   CONTENT SIZE   EXTRA
todo-app:v1   345c6a09d679        250MB         53.3MB
```

**Run with an empty `docker-data/`.**

```text
$ ls -la docker-data
-rw-r--r-- 1 surya 197609 0 Dec  1 16:12 .gitkeep
$ docker run -d --name todo-app -p 8080:8000 -v "$(pwd)/docker-data:/app/data" todo-app:v1
9dc40b8f7c4e3030cff766cd85ae44fbbd27c58b33ba9e6982f95c6a12cf3825
$ docker ps
CONTAINER ID   IMAGE         COMMAND                  CREATED         STATUS         PORTS                                         NAMES
9dc40b8f7c4e   todo-app:v1   "sh -c 'python manag…"   4 seconds ago   Up 3 seconds   0.0.0.0:8080->8000/tcp, [::]:8080->8000/tcp   todo-app
$ docker logs todo-app
Running migrations:
  Applying contenttypes.0001_initial... OK
  ...
  Applying todo.0001_initial... OK
[INFO] Starting gunicorn 27.0.1
[INFO] Listening at: http://0.0.0.0:8000 (1)
```

**CRUD over HTTP.** The CSRF cookie and token come from `GET /add/`, then they are sent with every POST:

| Request | Result |
|---|---|
| `POST /add/` x6 (six titles) | `302` → `/` each time |
| `POST /toggle/2/`, `POST /toggle/4/` | `302`, both now completed |
| `GET /task/3/edit/` | title box filled in: `value="Finish Research Methodology slides"` |
| `POST /task/3/edit/` with the new title | `302` → `/`, title changed |
| `POST /task/3/edit/` with title `"   "` | `200`, form shown again with `<p class="field-error">Enter a task title.</p>` |
| `GET /task/99/edit/` | `404` |
| `POST /delete/5/` | `302`, task 5 gone |
| `POST /add/` without the token | `403` |
| `GET /toggle/1/` | `405` |
| `POST /delete/99/` | `404` |
| `GET /static/todo/css/style.css` | `200 text/css`, 1996 bytes (WhiteNoise) |

**Data on the host and in the container.**

```text
$ ls -la docker-data
-rw-r--r-- 1 surya 197609      0 Dec  1 16:12 .gitkeep
-rw-r--r-- 1 surya 197609 135168 Dec  1 16:21 db.sqlite3
$ docker exec todo-app ls -la /app/data
drwxrwxrwx 1 root    root       512 Dec  1 10:51 .
-rwxrwxrwx 1 root    root         0 Dec  1 10:42 .gitkeep
-rw-r--r-- 1 appuser appuser 135168 Dec  1 10:51 db.sqlite3
$ docker exec todo-app python -c "...SELECT id, title, completed FROM todo_task ORDER BY id..."
(1, 'Revise Docker volumes and port mapping for the end exam', 0)
(2, 'Submit the DBMS lab record', 1)
(3, 'Finish the Research Methodology slides and mail them to the group', 0)
(4, 'Pay the hostel mess fee', 1)
(6, 'Call home on Sunday', 0)
```

(`ls` on the host shows IST, the container shows UTC: 16:21 IST = 10:51 UTC.)

**Stop, remove, recreate.**

```text
$ docker stop todo-app
todo-app
$ docker rm todo-app
todo-app
$ docker ps -a --filter name=todo-app
CONTAINER ID   IMAGE     COMMAND   CREATED   STATUS    PORTS     NAMES
$ curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8080/
000
$ ls -la docker-data
-rw-r--r-- 1 surya 197609 135168 Dec  1 16:21 db.sqlite3
$ docker run -d --name todo-app -p 8080:8000 -v "$(pwd)/docker-data:/app/data" todo-app:v1
dddf7ed6ea85718de795bd63f6276bd72eb02119ac555717df16352bee20e5fd
$ docker logs todo-app
Running migrations:
  No migrations to apply.
[INFO] Listening at: http://0.0.0.0:8000 (1)
```

**After recreating.** The page and the table hold the same five tasks. Task 3 keeps its edited
title, and tasks 2 and 4 are still completed:

```text
$ docker exec todo-app python -c "...SELECT id, title, completed FROM todo_task ORDER BY id..."
(1, 'Revise Docker volumes and port mapping for the end exam', 0)
(2, 'Submit the DBMS lab record', 1)
(3, 'Finish the Research Methodology slides and mail them to the group', 0)
(4, 'Pay the hostel mess fee', 1)
(6, 'Call home on Sunday', 0)
```

Gunicorn logs the static file as `200 0` because WhiteNoise sends it with `sendfile`, which
the access log does not count. curl received the full file.

The container was stopped and removed at the end. The `todo-app:v1` image is kept.
