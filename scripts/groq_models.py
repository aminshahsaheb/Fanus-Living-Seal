"""List the model ids the current GROQ_API_KEY can use.

Run from the repository root:  python3 scripts/groq_models.py
Then put one of them in .env as GROQ_MODEL=<id> (and in the server's environment variables).
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


def main(client=None, out=print):
    from fanus.adapters.groq_adapter import list_models      # importing it reads .env
    ids = list_models(client)
    for model_id in ids:
        out(model_id)
    return ids


if __name__ == "__main__":
    main()
