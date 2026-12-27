REDAKTOR_GROUP_NAME = "Redaktor"

REDAKTOR_PERMISSION_TYPES = ["add", "change", "delete", "view"]

REDAKTOR_PERMISSIONS = {
    # CMS plugin apps
    "milton": "__all__",
    "djangocms_text": "__all__",
    "djangocms_link": "__all__",
    "djangocms_file": "__all__",
    "djangocms_video": "__all__",
    "djangocms_googlemap": "__all__",
    "djangocms_icon": "__all__",
    "djangocms_alias": "__all__",
    # "view_pluginpreset" and "add_presetinsert" are enough to use presets
    # without changing them.
    "plugin_presets": "__all__",
    # Third-party (specific models only)
    "filer": ["file", "folder", "image"],
    # The base plugin model is ``cmsplugin``; plugins without a model of
    # their own need it.
    "cms": ["page", "cmsplugin", "pagecontent", "placeholder"],
}

# Permissions that are not ``{add,change,delete,view}_{model}`` and so cannot
# be granted through REDAKTOR_PERMISSIONS. Written as "app_label.codename".
#   cms.use_structure                 open the structure board and edit plugins
#   cms.edit_static_placeholder       edit static placeholders
#   filer.can_use_directory_listing   browse filer folders, e.g. in the image picker
REDAKTOR_EXTRA_PERMISSIONS = [
    "cms.use_structure",
    "cms.edit_static_placeholder",
    "filer.can_use_directory_listing",
]
