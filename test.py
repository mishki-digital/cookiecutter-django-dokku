import json
import os
import re
import subprocess
import sys
import tomllib

import pytest
import yaml


def test_bake_project(cookies):
    result = cookies.bake(
        extra_context={
            'full_name': 'MyTestProject',
            "email": "test@example.com",
            "project_name": "My Test Project",
        }
    )

    assert result.exit_code == 0
    assert result.exception is None

    assert result.project_path.name == "mytestproject"
    assert result.project_path.is_dir()

    # The `project` attribute is deprecated
    assert result.project.basename == "mytestproject"
    assert result.project.isdir()


def test_generated_project_structure(cookies):
    """Verify that critical files and directories exist in the generated project."""
    result = cookies.bake(
        extra_context={
            'full_name': 'StructureTest',
            "email": "test@example.com",
            "project_name": "structuretest",
        }
    )
    assert result.exit_code == 0

    project_dir = result.project_path

    # Core Django files
    assert (project_dir / "web" / "manage.py").is_file()
    assert (project_dir / "web" / "urls.py").is_file()
    assert (project_dir / "web" / "wsgi.py").is_file()
    assert (project_dir / "web" / "pytest.ini").is_file()

    # Settings
    assert (project_dir / "web" / "settings" / "base.py").is_file()
    assert (project_dir / "web" / "settings" / "local.py").is_file()
    assert (project_dir / "web" / "settings" / "prod.py").is_file()

    # Python packages are managed with uv
    assert (project_dir / "pyproject.toml").is_file()
    assert (project_dir / ".python-version").read_text().strip() == "3.13"
    assert not (project_dir / "requirements").exists()

    # Apps
    assert (project_dir / "web" / "apps" / "common" / "tests.py").is_file()

    # Milton is the pip package, not an app of the project
    assert not (project_dir / "web" / "apps" / "milton").exists()
    pyproject = tomllib.loads((project_dir / "pyproject.toml").read_text())
    assert "milton" in pyproject["project"]["dependencies"]
    milton = pyproject["tool"]["uv"]["sources"]["milton"]
    assert milton["git"] == "https://github.com/mishki-digital/milton.git"
    assert milton["tag"].startswith("v")
    assert (project_dir / "web" / "settings" / "sections" / "milton.py").is_file()

    # So is plugin-presets
    assert "plugin-presets" in pyproject["project"]["dependencies"]
    presets = pyproject["tool"]["uv"]["sources"]["plugin-presets"]
    assert presets["git"] == "https://github.com/mishki-digital/plugin-presets.git"
    assert presets["tag"].startswith("v")

    # CMS templates
    assert (project_dir / "web" / "templates" / "cms" / "standard_with_title.html").is_file()
    assert (project_dir / "web" / "templates" / "cms" / "standard_no_title.html").is_file()
    assert (project_dir / "web" / "templates" / "base.html").is_file()

    # CI and deployment
    assert (project_dir / ".gitlab-ci.yml").is_file()
    assert (project_dir / "docker-compose.yml").is_file()

    # Editor guide: sources only, the build is not committed
    assert (project_dir / "docs" / "source" / "conf.py").is_file()
    assert (project_dir / "docs" / "source" / "index.rst").is_file()
    assert not (project_dir / "docs" / "build").exists()

    # Conftest for pytest fixtures
    assert (project_dir / "web" / "conftest.py").is_file()


def test_deploy_health_check(cookies):
    """Dokku asks /health/, which the first middleware answers for any host."""
    result = cookies.bake(extra_context={"project_name": "healthtest"})
    assert result.exit_code == 0

    app = json.loads((result.project_path / "app.json").read_text())
    (check,) = app["healthchecks"]["web"]
    assert check["type"] == "startup"

    middleware = (result.project_path / "web" / "apps" / "common" / "middleware.py").read_text()
    assert f'path = "{check["path"]}"' in middleware
    settings = (result.project_path / "web" / "settings" / "base.py").read_text()
    first = re.search(r'MIDDLEWARE = \[\s*(?:#.*\s*)*"([^"]+)"', settings).group(1)
    assert first == "common.middleware.HealthCheckMiddleware"


def test_generated_gitlab_ci_is_valid_yaml(cookies):
    """Verify the generated .gitlab-ci.yml is valid YAML after template rendering."""
    result = cookies.bake(
        extra_context={
            'full_name': 'YamlTest',
            "email": "test@example.com",
            "project_name": "yamltest",
        }
    )
    assert result.exit_code == 0

    ci_file = result.project_path / ".gitlab-ci.yml"
    assert ci_file.is_file()

    content = ci_file.read_text()
    parsed = yaml.safe_load(content)
    assert parsed is not None
    assert "stages" in parsed
    assert "test" in parsed["stages"]


def test_generated_settings_contain_no_template_syntax(cookies):
    """Verify cookiecutter variables are fully rendered in settings files."""
    result = cookies.bake(
        extra_context={
            'full_name': 'RenderTest',
            "email": "test@example.com",
            "project_name": "rendertest",
        }
    )
    assert result.exit_code == 0

    # Check that local.py has the correct database name (not raw template syntax)
    local_settings = (result.project_path / "web" / "settings" / "local.py").read_text()
    assert "{{ cookiecutter" not in local_settings
    assert "rendertest_db" in local_settings

    # Check base.py for rendered values
    base_settings = (result.project_path / "web" / "settings" / "base.py").read_text()
    assert "{{ cookiecutter" not in base_settings

    # Check the generated .gitlab-ci.yml has rendered slugs
    ci_content = (result.project_path / ".gitlab-ci.yml").read_text()
    assert "{{ cookiecutter" not in ci_content
    assert "rendertest" in ci_content


def test_generated_skills(cookies):
    """The skills are valid, committed, and only name nim tasks that exist."""
    result = cookies.bake(
        extra_context={
            'full_name': 'SkillsTest',
            "email": "test@example.com",
            "project_name": "skillstest",
        }
    )
    assert result.exit_code == 0

    project_dir = result.project_path
    robot = (project_dir / "robot.nims").read_text(encoding="utf-8")
    tasks = set(re.findall(r"^task (\w+),", robot, re.MULTILINE))
    skills = sorted((project_dir / ".claude" / "skills").glob("*/SKILL.md"))
    assert skills

    for skill in skills:
        text = skill.read_text(encoding="utf-8")
        _, frontmatter, body = text.split("---", 2)
        meta = yaml.safe_load(frontmatter)
        assert meta["name"] == skill.parent.name
        assert 0 < len(meta["description"]) <= 1024
        assert "cookiecutter" not in body
        named = set(re.findall(r"nim (\w+) robot\.nims", body))
        assert named <= tasks, f"{skill.parent.name}: {named - tasks}"

    # .gitignore keeps the rest of .claude/ out of the repository
    ignored = subprocess.run(
        ["git", "check-ignore", ".claude/settings.local.json", *(str(s.relative_to(project_dir)) for s in skills)],
        cwd=project_dir, capture_output=True, text=True,
    ).stdout.split()
    assert ignored == [".claude/settings.local.json"]


FAKE_RESTIC = """#!/bin/bash
[ "$AWS_SECRET_ACCESS_KEY" = "right secret" ] || { echo "Access Denied."; exit 1; }
[ "$1" = init ] && { touch "$FAKE_REPOSITORY"; exit 0; }
[ -f "$FAKE_REPOSITORY" ] || { echo "The specified key does not exist."; exit 1; }
[ "$RESTIC_PASSWORD" = 'pass $word' ] || { echo "wrong password or no key found"; exit 1; }
"""


@pytest.mark.skipif(sys.platform == "win32", reason="the script runs on the Linux server")
def test_configure_backups(cookies, tmp_path):
    """The settings of the backups are saved only after they have worked."""
    result = cookies.bake(extra_context={"project_name": "backuptest"})
    assert result.exit_code == 0

    server = result.project_path / "server"
    settings = tmp_path / "backup.env"
    settings.write_text((server / "backup.env.example").read_text())
    before = settings.read_text()
    restic = tmp_path / "restic"
    restic.write_text(FAKE_RESTIC)
    restic.chmod(0o755)

    def configure(*answers):
        return subprocess.run(
            ["bash", str(server / "backup.sh"), "configure", "live"],
            input="".join(f"{answer}\n" for answer in answers),
            env={
                "PATH": f"{tmp_path}:{os.environ['PATH']}",
                "BACKUP_ENV_FILE": str(settings),
                "FAKE_REPOSITORY": str(tmp_path / "repository"),
            },
            capture_output=True, text=True,
        )

    def saved(name):
        return subprocess.run(
            ["bash", "-c", f'source "{settings}"; printf %s "${name}"'], capture_output=True, text=True,
        ).stdout

    url = "https://my-bucket.fsn1.your-objectstorage.com"
    password = "pass $word"

    # A wrong key: nothing is saved
    run = configure(url, "", "", "KEY", "wrong", password, password, "")
    assert run.returncode == 1 and "Nothing was saved" in run.stderr
    assert settings.read_text() == before

    # A new repository
    run = configure(url, "", "", "KEY", "right secret", password, password, "", "yes")
    assert run.returncode == 0, run.stderr
    assert "right secret" not in run.stdout + run.stderr
    assert saved("RESTIC_REPOSITORY") == "s3:https://fsn1.your-objectstorage.com/my-bucket/backuptest/live"
    assert saved("AWS_DEFAULT_REGION") == "fsn1"
    assert saved("AWS_SECRET_ACCESS_KEY") == "right secret"
    assert saved("RESTIC_PASSWORD") == password
    assert saved("KEEP_DAILY") == "7"
    assert settings.stat().st_mode & 0o777 == 0o600

    # Enter keeps every value, and a second password is refused
    before = settings.read_text()
    assert configure("", "", "", "", "").returncode == 0
    assert settings.read_text() == before
    run = configure("", "", "", "other", "other", "")
    assert run.returncode == 1 and "not their password" in run.stderr
    assert settings.read_text() == before


BACKUP_STUBS = {
    "restic": '#!/bin/bash\n[ "$1" != "$FAIL" ] || { echo "$1 failed" >&2; exit 1; }\n',
    "dokku": '#!/bin/bash\n[ "$1" != postgres:export ] || echo PGDMP\n',
    "docker": "#!/bin/bash\n",
    "curl": '#!/bin/bash\necho "${@: -1}" >>"$PINGS"\n',
}


@pytest.mark.skipif(sys.platform == "win32", reason="the scripts run on the Linux server")
def test_failed_backups_are_noticed(cookies, tmp_path):
    """Failures reach the monitor, and the status counts successful uploads only."""
    result = cookies.bake(extra_context={"project_name": "backuptest"})
    assert result.exit_code == 0

    server = result.project_path / "server"
    storage = tmp_path / "storage"
    (storage / "media").mkdir(parents=True)
    settings = tmp_path / "backup.env"
    settings.write_text(
        f"STORAGE={storage}\nRESTIC_REPOSITORY=s3:x\nRESTIC_PASSWORD=x\nHEALTHCHECK_URL=https://monitor/id\n"
    )
    cron = tmp_path / "cron"
    cron.mkdir()
    (cron / "backuptest-backup").touch()
    pings = tmp_path / "pings"
    stubs = tmp_path / "bin"
    stubs.mkdir()
    for name, script in BACKUP_STUBS.items():
        (stubs / name).write_text(script)
        (stubs / name).chmod(0o755)

    def execute(script, *args, fail=""):
        pings.write_text("")
        return subprocess.run(
            ["bash", str(server / script), *args],
            env={
                "PATH": f"{stubs}:{os.environ['PATH']}",
                "BACKUP_ENV_FILE": str(settings),
                "CRON_DIR": str(cron),
                "PINGS": str(pings),
                "FAIL": fail,
            },
            capture_output=True, text=True,
        )

    def status():
        return execute("status.sh", "backuptest", str(storage), "example.com").stdout

    # The database is exported, but the upload fails
    assert execute("backup.sh", "run", fail="backup").returncode != 0
    assert pings.read_text() == "https://monitor/id/fail\n"
    assert (storage / "backups" / "scheduled" / "database.dump").is_file()
    assert "No backup has reached the storage yet" in status()

    run = execute("backup.sh", "run")
    assert run.returncode == 0, run.stderr
    assert pings.read_text() == "https://monitor/id\n"
    assert "last upload 0 hours ago" in status()

    # A later failure does not make the last upload look newer
    marker = storage / "backups" / "scheduled" / "last-upload"
    old = marker.stat().st_mtime - 40 * 3600
    os.utime(marker, (old, old))
    assert execute("backup.sh", "run", fail="backup").returncode != 0
    assert "last successful backup is 40 hours old" in status()

    # The weekly check: an alert when it fails, silence when it is fine
    assert execute("backup.sh", "check", fail="check").returncode != 0
    assert pings.read_text() == "https://monitor/id/fail\n"
    assert "last check of the backups failed" in status()
    assert execute("backup.sh", "check").returncode == 0
    assert pings.read_text() == ""
    assert "last check of the backups failed" not in status()


def test_slug_without_dots(cookies):
    """cron ignores files with a dot in their name, such as the backup schedule."""
    result = cookies.bake(extra_context={"project_name": "client.de"})
    assert result.exit_code == 0
    assert result.project_path.name == "clientde"

    result = cookies.bake(extra_context={"project_slug": "client.de"})
    assert result.exit_code != 0
    assert result.project_path is None
