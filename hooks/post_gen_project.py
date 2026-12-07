import shutil
import subprocess


def run(*command):
    try:
        return subprocess.run(command, check=False).returncode == 0
    except FileNotFoundError:
        print(f"WARNING: {command[0]} is not installed; skipped `{' '.join(command)}`.")
        return False


# Lock the Python packages at their newest allowed versions, so that every
# install of the new project (local, CI, Docker) gets the same ones.
if shutil.which("uv"):
    if not run("uv", "lock"):
        print("WARNING: `uv lock` failed. Run it in the new project before committing.")
else:
    print("WARNING: uv is not installed, so there is no uv.lock yet.")
    print("Install uv (https://docs.astral.sh/uv/) and run `uv lock` in the new project.")

run("git", "init", "-b", "main")
run("git", "add", ".")
run("git", "commit", "-m", "initial commit")
