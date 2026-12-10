# manage_gudang

A small warehouse stock tracker: what is on the shelf, when it expires, and who is allowed to change it. Built with Django 5.2 and server-rendered templates — no JavaScript framework, no API layer.

## What it does

- Lists every item with producer, halal status, expiry date and stock.
- Sorts **expired items first**, then by the nearest expiry, so the shelf gets checked before anything else.
- Three roles: `admin` (everything), `pekerja` (add, edit, delete), `viewer` (read-only).
- Deleting requires a POST with a CSRF token; a GET cannot destroy a row.

## Run it

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
# http://127.0.0.1:8000/ → login
```

A new user is created as `viewer` by a signal in `gudang/signals.py`. Promote them from `/admin/` → *User profiles* → role, or with a shell:

```bash
.venv/bin/python manage.py shell -c "from django.contrib.auth.models import User; u=User.objects.get(username='alice'); u.userprofile.role='pekerja'; u.userprofile.save()"
```

## Tests

```bash
.venv/bin/python manage.py test gudang
```

Twelve tests: the expiry property, login redirect for anonymous users, role gating on add/delete, delete-requires-POST (405), form rendering, creation, invalid input re-rendering, and the sort order.

## What was broken, and what changed

This repo sat at one commit with the app unable to render a page. The revival commit fixed five real defects, each now covered by a test or a `check`:

1. The list template was named `daftar_barang,html` (comma), so `render()` raised `TemplateDoesNotExist`.
2. `TEMPLATES['DIRS']` was empty, so the project-level `templates/` directory was never searched.
3. The template read `baran.halal`, so every item rendered as **Non-Halal** regardless of the data.
4. `tambah_barang` returned `None` on a plain GET — the add page only worked after a failed POST.
5. Expired items sorted **last** (`False < True`), the exact opposite of the intent in the comment.

Also: `db.sqlite3` is no longer committed, the secret key and `DEBUG` come from the environment, and roles are checked through one helper instead of being repeated in every view.

## Known limits

- Single warehouse; no multi-location stock, no transfers, no history of stock movements.
- No pagination or search: fine for dozens of items, wrong for thousands.
- SQLite only. `DATABASES` is not configurable yet, so this is a local tool, not a deployment.
- No REST API. The templates are the interface.

## License

MIT
