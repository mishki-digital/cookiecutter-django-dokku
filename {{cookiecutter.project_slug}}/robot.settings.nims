# Server environments for robot.nims.
# Select one per call; dev is the default:  nim deploy robot.nims live
#
# storage  app directory on the server; media, static and backups live below it.
# branch   local git branch pushed to the server's dokku main branch on deploy.
var conf = {
  "dev": Setting(
    ip: "{{cookiecutter.host_ip}}",
    user: "root",
    project: "{{ cookiecutter.project_name }}",
    slug: "{{ cookiecutter.project_slug }}",
    email: "{{ cookiecutter.email }}",
    domains: @[
        "{{ cookiecutter.domain }}",
    ],
    storage: "/var/www/{{ cookiecutter.project_slug }}",
    branch: "main",
  ),
  # "live": Setting(
  #   ip: "",
  #   user: "root",
  #   project: "{{ cookiecutter.project_name }}",
  #   slug: "{{ cookiecutter.project_slug }}",
  #   email: "{{ cookiecutter.email }}",
  #   domains: @[
  #       "",
  #   ],
  #   storage: "/var/www/{{ cookiecutter.project_slug }}",
  #   branch: "main",
  # ),
}.newTable
