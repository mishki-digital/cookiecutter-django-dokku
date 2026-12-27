import re
import subprocess
import tomllib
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
