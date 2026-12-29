"""Join the five release assets in this directory. Requires Python 3.8+."""
import hashlib
from pathlib import Path

folder = Path(__file__).resolve().parent
checks = (folder / "SHA256SUMS-TW").read_text(encoding="ascii").splitlines()
model = folder / "sakura-14b-v2-nvfp4-fp8attn-q8embd-tw.gguf"
expected = {name: value for value, name in (line.split() for line in checks)}
whole = hashlib.sha256()
with model.open("xb") as output:
    try:
        for index in range(1, 6):
            path = folder / f"{model.name}.{index:03}"
            print("Reading", path.name, flush=True)
            part = hashlib.sha256()
            with path.open("rb") as source:
                while chunk := source.read(8 * 1024 * 1024):
                    part.update(chunk)
                    whole.update(chunk)
                    output.write(chunk)
            if part.hexdigest() != expected[path.name]:
                raise ValueError(f"Download {path.name} again")
        if whole.hexdigest() != expected[model.name]:
            raise ValueError("Full model SHA-256 mismatch")
    except BaseException:
        output.close()
        model.unlink()
        raise
print("Verified", model.name, whole.hexdigest())
