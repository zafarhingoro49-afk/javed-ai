"""Small terminal client for the Javed AI REST API."""

import argparse
import os
import sys
import uuid

import httpx


def chat(api_url: str, language: str) -> None:
    session_id = str(uuid.uuid4())
    print("Javed AI — type /exit to quit, /new to start a new session.")
    while True:
        try:
            message = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if message == "/exit":
            return
        if message == "/new":
            session_id = str(uuid.uuid4())
            print("Started a new conversation.")
            continue
        if not message:
            continue
        try:
            response = httpx.post(
                f"{api_url.rstrip('/')}/chat",
                json={"message": message, "session_id": session_id, "language": language},
                timeout=90,
            )
            response.raise_for_status()
            print(f"Javed: {response.json()['reply']}")
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            print(f"Request failed: {exc}", file=sys.stderr)


def main() -> None:
    parser = argparse.ArgumentParser(prog="javed")
    subparsers = parser.add_subparsers(dest="command", required=True)
    chat_parser = subparsers.add_parser("chat", help="start an interactive chat")
    chat_parser.add_argument(
        "--api-url", default=os.getenv("JAVED_API_URL", "http://127.0.0.1:8000")
    )
    chat_parser.add_argument("--language", choices=("en", "ur"), default="en")
    args = parser.parse_args()
    if args.command == "chat":
        chat(args.api_url, args.language)


if __name__ == "__main__":
    main()
