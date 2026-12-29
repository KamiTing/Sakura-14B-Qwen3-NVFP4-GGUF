"""Augment only the published v1.0.0 GGUF. Never reserialize tensors."""
import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "sakura-14b-v2-nvfp4-fp8attn-q8embd.gguf"
TW = BASE[:-5] + "-tw.gguf"
SHA = "09a0acaf978df4d5558fd196076e20b5936a59284789394afe8343ef9e9287ab"
HEADER = struct.Struct("<4sIQQ")
ORIGINAL = HEADER.pack(b"GGUF", 3, 1003, 28)
EXTENDED = HEADER.pack(b"GGUF", 3, 1003, 29)
KEY = b"sakura_tw.bundle.v1"
# GGUF array of UINT8, containing UTF-8 JSON. No paths or executable code.
PREFIX = struct.pack("<Q", len(KEY)) + KEY + struct.pack("<II", 9, 0)
TABLES = ("STPhrases", "STCharacters", "TWVariants")


def external():
    tables = {k: (ROOT / "vendor" / (k + ".txt")).read_text("utf8") for k in TABLES}
    return {"profile": "s2tw", "tables": tables,
            "source": "opencc-python-reimplemented 0.1.7 / OpenCC, Apache-2.0",
            "notice": (ROOT / "vendor/NOTICE.txt").read_text("utf8"),
            "license": (ROOT / "vendor/LICENSE.txt").read_text("utf8")}


def encode(bundle):
    raw = json.dumps(bundle, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    # The original tensor offsets are relative to the aligned data section.
    # Fixed v1 metadata allocation keeps tensor positions stable across builds.
    padding = 1_156_064 - len(PREFIX) - 8 - len(raw)
    if padding < 0:
        raise ValueError("Dictionary bundle exceeds the v1 allocation")
    raw += b" " * padding
    return PREFIX + struct.pack("<Q", len(raw)) + raw


def read_bundle(stream):
    if stream.read(24) != EXTENDED or stream.read(len(PREFIX)) != PREFIX:
        raise ValueError("Expected Sakura TW GGUF. Use --external with v1.0.0.")
    size = int.from_bytes(stream.read(8), "little")
    if not 0 < size < 4_000_000:
        raise ValueError("Invalid bundle size")
    raw = stream.read(size)
    if len(raw) != size or stream.tell() % 32 != 24:
        raise ValueError("Invalid bundle alignment or truncated data")
    data = json.loads(raw)
    if data["profile"] != "s2tw" or set(data["tables"]) != set(TABLES):
        raise ValueError("Unknown conversion profile")
    return data


def embedded(model):
    with model.open("rb") as stream:
        return read_bundle(stream)


def embed(source, target):
    record = encode(external())
    original = hashlib.sha256(ORIGINAL)
    with source.open("rb") as src:
        if src.read(24) != ORIGINAL:
            raise ValueError("Expected the original Sakura v1.0.0 file")
        with target.open("xb") as dst:
            try:
                dst.write(EXTENDED + record)
                while chunk := src.read(8 << 20):
                    original.update(chunk)
                    dst.write(chunk)
                dst.flush()
                if original.hexdigest() != SHA:
                    raise ValueError("Source SHA-256 differs from v1.0.0")
            except BaseException:
                dst.close()
                target.unlink()
                raise


def verify(model):
    restored = hashlib.sha256(ORIGINAL)
    with model.open("rb") as stream:
        if read_bundle(stream) != external():
            raise ValueError("Embedded resources differ from this runtime")
        while chunk := stream.read(8 << 20):
            restored.update(chunk)
    if restored.hexdigest() != SHA:
        raise ValueError("Original model payload mismatch")
    print("Verified original GGUF and embedded conversion resources", SHA)
