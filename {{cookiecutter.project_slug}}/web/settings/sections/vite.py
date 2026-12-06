# The Vite frontends of this project. Every vite.config.ts is registered here,
# so that templates can load its bundles with the vite_asset tag (see
# apps/vite/README.md).
#
#   dev_url   where that frontend's dev server listens. Each frontend needs a
#             port of its own, so that several can run at the same time. Only
#             used with DEBUG on.
#   manifest  the manifest its build writes, as a static file path
#   entry     source path of the "main" bundle, relative to the Vite root
#   entries   optional, further bundles: name -> source path

VITE_APPS = {
    # The project's own styles and scripts (vite.config.ts in the project root)
    "default": {
        "dev_url": "http://localhost:9000",
        "manifest": "dist/.vite/manifest.json",
        "entry": "index.js",
        "entries": {
            "print": "styles/print.scss",
            "ckeditor": "styles/ckeditor.scss",
        },
    },
    # A frontend that belongs to a Django app (web/apps/dashboard/webapp):
    # "dashboard": {
    #     "dev_url": "http://localhost:9100",
    #     "manifest": "dashboard/webapp/.vite/manifest.json",
    #     "entry": "src/main.ts",
    #     "entries": {
    #         "main": "src/main.ts",
    #         "editor": "src/editor.ts",
    #     },
    # },
}
