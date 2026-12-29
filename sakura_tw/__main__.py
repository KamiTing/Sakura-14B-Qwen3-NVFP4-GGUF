import argparse
import json
import sys
from pathlib import Path

from . import bundle
from .convert import Converter
from .runtime import serve


def main():
    parser = argparse.ArgumentParser(description="Sakura TW local conversion and inference")
    parser.add_argument("action", choices=["embed", "verify", "convert", "serve"])
    parser.add_argument("--source", type=Path, default=Path(bundle.BASE))
    parser.add_argument("--model", type=Path, default=Path(bundle.TW))
    parser.add_argument("--external", action="store_true", help="Use external tables with original Sakura")
    parser.add_argument("--terms", type=Path, default=Path("terms.json"))
    parser.add_argument("--server", default="llama-server")
    parser.add_argument("--port", type=int, default=18088)
    parser.add_argument("--layers", type=int)
    parser.add_argument("--breeze", type=Path, help="Enable D using a separate Breeze2 GGUF")
    parser.add_argument("--breeze-layers", type=int, default=14)
    args = parser.parse_args()
    if args.breeze and args.action != "serve":
        parser.error("--breeze requires serve. Use POST /convert or /translate.")
    if args.action == "embed":
        bundle.embed(args.source, args.model)
        return bundle.verify(args.model)
    if args.action == "verify":
        return bundle.verify(args.model)
    data = bundle.external() if args.external else bundle.embedded(args.model)
    if args.terms.is_file():
        terms = json.loads(args.terms.read_text("utf-8-sig"))
    elif args.terms != Path("terms.json"):
        parser.error("Glossary file missing")
    else:
        terms = {}
    if args.action == "convert":
        text = sys.stdin.buffer.read().decode("utf-8-sig")
        sys.stdout.buffer.write(Converter(data, terms).convert(text).encode())
    else:
        serve(args, data, terms)


if __name__ == "__main__":
    main()
