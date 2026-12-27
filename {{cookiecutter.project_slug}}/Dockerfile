FROM python:3.13
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1     UV_COMPILE_BYTECODE=1     UV_LINK_MODE=copy     UV_PROJECT_ENVIRONMENT=/usr/local

# Install the locked packages of the prod group into the image's Python, so
# that gunicorn (Procfile) and python (app.json) find them without a venv.
# The full python image brings git, which uv needs for milton
# and plugin-presets.
WORKDIR /project
COPY pyproject.toml uv.lock /project/
RUN uv sync --locked --no-default-groups --group prod --no-install-project

WORKDIR /web
COPY web /web/

CMD [""]
