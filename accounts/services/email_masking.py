"""Hide most of an email address, for logs and other places it may be seen."""


def mask_email(email: str) -> str:
    """Return ``email`` with only the ends of its local part readable.

    Text without an ``@`` is returned unchanged.
    """
    local, at, domain = email.rpartition("@")
    if not at or not local:
        return email
    if len(local) == 1:
        return f"*@{domain}"
    if len(local) == 2:
        return f"{local[0]}*@{domain}"
    return f"{local[0]}{'*' * (len(local) - 2)}{local[-1]}@{domain}"
