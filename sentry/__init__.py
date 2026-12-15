"""Longtail Sentry package — loads a local .env (stdlib-only, no dependency).

Reads `.env` next to the repo root (or the current directory) and fills in
any variable not already set in the environment. Secrets stay out of the
repo: `.env` is gitignored (see .gitignore), only `.env.example` is committed.
"""
import os


def _load_dotenv():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    for path in (os.path.join(root, ".env"), os.path.join(os.getcwd(), ".env")):
        try:
            with open(path) as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    k, v = k.strip(), v.strip().strip('"').strip("'")
                    if k and k not in os.environ:
                        os.environ[k] = v
        except OSError:
            pass


_load_dotenv()
