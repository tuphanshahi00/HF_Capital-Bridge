"""Product-facing role taxonomy mapped onto existing account capabilities.

The platform deliberately keeps creator/backer capabilities contextual to a user.
Staff access remains an audited StaffRoleAssignment, not a mutable role field.
"""

from .models import StaffRoleAssignment

PRODUCT_ROLES = {
    "visitor": {"panel": "public", "staff_roles": frozenset()},
    "creator": {"panel": "creator", "staff_roles": frozenset()},
    "investor_backer": {"panel": "investor", "staff_roles": frozenset()},
    "reviewer": {
        "panel": "admin",
        "staff_roles": frozenset({StaffRoleAssignment.Role.VERIFICATION_REVIEWER}),
    },
    "finance_admin": {
        "panel": "admin",
        "staff_roles": frozenset({StaffRoleAssignment.Role.FINANCE_REVIEWER}),
    },
    "super_admin": {
        "panel": "admin",
        "staff_roles": frozenset({StaffRoleAssignment.Role.ADMINISTRATOR}),
    },
}


def product_role_for_staff_grants(active_staff_roles):
    """Return product staff roles implied by active audited staff grants.

    This is a presentation mapping only; authorization must continue to use
    user_has_staff_role and resource-specific permission checks.
    """
    roles = set(active_staff_roles)
    result = []
    for product_role in ("reviewer", "finance_admin", "super_admin"):
        if PRODUCT_ROLES[product_role]["staff_roles"] & roles:
            result.append(product_role)
    return result
