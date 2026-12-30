"""One owner per OS account. Keep the launch key out of URLs, logs and cookies."""
import os
import secrets
from pathlib import Path


def secure_folder(root: Path):
    if root.is_symlink():
        raise ValueError("Use a real private directory")
    root.mkdir(mode=0o700, exist_ok=True)
    if os.name == "posix":
        if root.stat().st_uid != os.getuid():
            raise PermissionError("Private directory belongs to another account")
        root.chmod(0o700)
        for item in root.iterdir():
            if item.is_symlink():
                raise PermissionError("Remove symbolic links from the private directory")
            if item.is_file() and item.stat().st_nlink == 1:
                item.chmod(0o600)


def launch_key(root: Path):
    secure_folder(root)
    value=secrets.token_urlsafe(32)
    path=root/"access.txt"
    tmp=root/("access-"+secrets.token_hex(8)+".tmp")
    with os.fdopen(os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"w") as out:
        out.write(value+"\n")
    tmp.replace(path)
    return value


def authorized(header, key):
    return bool(key and header.isascii() and secrets.compare_digest(header,"Bearer "+key))
