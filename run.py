"""Start AutoSense:  py run.py   then open http://127.0.0.1:5000"""

from autosense.app import create_app

if __name__ == "__main__":
    create_app().run(port=5000)
