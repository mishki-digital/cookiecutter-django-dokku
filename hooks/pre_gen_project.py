import sys

slug = "{{ cookiecutter.project_slug }}"

# The slug names files on the server. cron ignores files in /etc/cron.d with a
# dot in their name, so the nightly backup would never run.
if "." in slug:
    print(f"ERROR: the project_slug '{slug}' must not contain dots. Try '{slug.replace('.', '')}'.")
    sys.exit(1)
