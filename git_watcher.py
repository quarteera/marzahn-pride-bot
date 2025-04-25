import subprocess
import time
import os
from dotenv import load_dotenv

load_dotenv(dotenv_path="./resources/secrets.env")
REPO_DIR = os.getenv("REPO_DIR")
SERVICE_NAME = "telegrambot.service"
BRANCH = "main"
CHECK_INTERVAL = 60  # in seconds

def get_remote_commit():
    subprocess.run(["git", "fetch"], cwd=REPO_DIR)
    return subprocess.check_output(
        ["git", "rev-parse", f"origin/{BRANCH}"], cwd=REPO_DIR
    ).strip()

def get_local_commit():
    return subprocess.check_output(
        ["git", "rev-parse", BRANCH], cwd=REPO_DIR
    ).strip()

def restart_service():
    subprocess.run(["sudo", "systemctl", "restart", SERVICE_NAME])

def pull_latest():
    subprocess.run(["git", "reset", "--hard"], cwd=REPO_DIR)
    subprocess.run(["git", "pull", "origin", BRANCH], cwd=REPO_DIR)

def main():
    while True:
        try:
            if get_remote_commit() != get_local_commit():
                print("Update detected. Pulling latest code...")
                #subprocess.run(["sudo", "systemctl", "stop", SERVICE_NAME])
                pull_latest()
                #restart_service()
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
