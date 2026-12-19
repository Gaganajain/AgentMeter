def is_strong_password(password):
    return (
        len(password) >= 8
        and any("A" <= c <= "Z" for c in password)
        and any("a" <= c <= "z" for c in password)
        and any("0" <= c <= "9" for c in password)
        and any(c in "!@#$%^&*" for c in password)
        and " " not in password
    )
