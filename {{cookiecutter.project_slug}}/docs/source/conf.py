# Sphinx configuration of the project's documentation, an editor guide for
# the people who manage the site's content.
# https://www.sphinx-doc.org/en/master/usage/configuration.html
#
# Build:   nim build_docs robot.nims        (docs/build/html, not in git)
# Preview: nim docs_live robot.nims         (rebuilds on every change)
# Deploy:  nim deploy_docs robot.nims [env] (builds and uploads)

from pathlib import Path

from milton.editor_guide import copy_editor_guide

SOURCE = Path(__file__).parent

# milton's guide to its plugins, copied fresh on every build so that it
# matches the installed milton. The copy is not in git (see .gitignore).
copy_editor_guide(SOURCE / "content" / "plugins" / "milton")

# -- Project information -----------------------------------------------------

project = "{{ cookiecutter.project_name }}"
author = "{{ cookiecutter.full_name }}"
copyright = "{% now 'local', '%Y' %}, {{ cookiecutter.full_name }}"

# -- General configuration ---------------------------------------------------

extensions = [
    "sphinxcontrib.mermaid",
]

exclude_patterns = []

# -- Internationalization ----------------------------------------------------
# To translate the docs (milton's pages included): `sphinx-build -M gettext`,
# then `sphinx-intl update -p docs/build/gettext -l de -d docs/source/locale`,
# and build with `-D language=de`.

language = "en"
locale_dirs = ["locale/"]
gettext_compact = False

# -- HTML output -------------------------------------------------------------

html_theme = "pydata_sphinx_theme"
html_title = "{{ cookiecutter.project_name }}"
html_static_path = ["_static"]
