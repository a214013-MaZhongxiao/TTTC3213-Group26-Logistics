from flask_appbuilder.security.manager import AUTH_DB
AUTH_TYPE = AUTH_DB
# Codespaces port stays private. Visitors can inspect the graph. Only the CLI triggers runs.
AUTH_ROLE_PUBLIC = "Viewer"
