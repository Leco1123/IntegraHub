import os, sys, shutil, zipfile
from typing import Tuple
from config import UPDATE_MODE, UPDATE_ZIP_PATH

def _restart():
    python = sys.executable
    os.execv(python, [python] + sys.argv)

def check_and_update_zip() -> Tuple[bool, str]:
    if not os.path.isfile(UPDATE_ZIP_PATH):
        return False, f"ZIP não encontrado: {UPDATE_ZIP_PATH}"
    tmp = os.path.join(os.getcwd(), "_update_tmp")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    with zipfile.ZipFile(UPDATE_ZIP_PATH, "r") as z:
        z.extractall(tmp)
    for item in os.listdir(tmp):
        src = os.path.join(tmp, item)
        dst = os.path.join(os.getcwd(), item)
        if os.path.isdir(src):
            if os.path.isdir(dst):
                shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst)
        else:
            shutil.copy2(src, dst)
    shutil.rmtree(tmp, ignore_errors=True)
    return True, "Atualizado via ZIP."

def check_and_update():
    if UPDATE_MODE.lower() == "zip":
        return check_and_update_zip()
    return False, "UPDATE_MODE diferente de zip."

def update_and_restart_if_needed():
    ok, _ = check_and_update()
    if ok:
        _restart()
