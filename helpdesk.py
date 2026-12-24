
import sys, os
import django
from django.conf import settings
from django.core.management import execute_from_command_line
from django.db import connection
from django.http import HttpResponse, HttpResponseRedirect
from django.middleware.csrf import get_token
from django.urls import path
from django.utils.html import escape

folder = os.path.dirname(os.path.abspath(__file__))

settings.configure(
    DEBUG=True,
    SECRET_KEY="practice-only-key",
    ROOT_URLCONF=__name__,
    ALLOWED_HOSTS=["127.0.0.1"],
    MIDDLEWARE=["django.middleware.csrf.CsrfViewMiddleware"],
    DATABASES={"default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.path.join(folder, "helpdesk.db"),
    }},
)
django.setup()

def run_sql(sql, values=None):
    with connection.cursor() as cursor:
        cursor.execute(sql, values)
        return cursor.fetchall()

run_sql("""CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY, title TEXT)""")

columns = [c[1] for c in run_sql("PRAGMA table_info(tickets)")]
if "status" not in columns:
    run_sql("ALTER TABLE tickets ADD COLUMN status TEXT DEFAULT 'Open'")

CSS = """<style>
body{font-family:sans-serif;margin:16px;background:#f4f6f8}
input,button{padding:10px;border-radius:6px;border:1px solid #ccc}
button{background:#1a73e8;color:white;border:none}
ul{padding:0}
li{background:white;padding:12px;margin:8px 0;
   list-style:none;border-radius:8px}
li form{margin:8px 0 0}
</style>"""

def home(request):
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        ticket_id = request.POST.get("id")
        if ticket_id:
            run_sql("UPDATE tickets SET status='Resolved' WHERE id=%s",
                    [ticket_id])
        elif title:
            run_sql("INSERT INTO tickets (title) VALUES (%s)", [title])
        return HttpResponseRedirect("/")

    token = (f'<input type="hidden" name="csrfmiddlewaretoken" '
             f'value="{get_token(request)}">')
    items = ""
    for ticket_id, title, status in run_sql(
            "SELECT id, title, status FROM tickets"):
        button = ""
        if status == "Open":
            button = f"""<form method="post">{token}
              <input type="hidden" name="id" value="{ticket_id}">
              <button>Resolve</button></form>"""
        items += f"<li>{escape(title)} - {status}{button}</li>"

    return HttpResponse(f"""
    <meta name="viewport" content="width=device-width">
    {CSS}
    <h2>Helpdesk</h2>
    <form method="post">{token}
      <input name="title" placeholder="Problem">
      <button>Add ticket</button>
    </form>
    <ul>{items}</ul>
    """)

urlpatterns = [path("", home)]

execute_from_command_line(
    [sys.argv[0], "runserver", "127.0.0.1:8000", "--noreload"]
)