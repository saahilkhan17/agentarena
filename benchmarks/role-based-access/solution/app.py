PERMISSIONS = {
    "admin": {("documents", "read"), ("documents", "write"), ("documents", "delete"),
              ("reports", "read"), ("reports", "write"), ("reports", "delete")},
    "editor": {("documents", "read"), ("documents", "write"), ("reports", "read")},
    "viewer": {("documents", "read"), ("reports", "read")},
}
def can_access(role, resource, action):
    return (resource, action) in PERMISSIONS.get(role, set())
