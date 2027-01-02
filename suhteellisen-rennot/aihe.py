"""Aiheen tunnistus postauksen tekstistä."""
import hashlib
import json
import re
import urllib.request
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

JUURI = Path(__file__).resolve().parent.parent
MALLIHAKEMISTO = JUURI / "data" / "malli"
AIHEMALLI = Path(__file__).with_name("aihemalli.json")

VERSIO = "761b726dd34fb83930e26aab4e9ac3899aa1fa78"
OSOITE = f"https://huggingface.co/Xenova/multilingual-e5-small/resolve/{VERSIO}/"
TIEDOSTOT = {
    "tokenizer.json": ("tokenizer.json", "0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39"),
    "model_quantized.onnx": ("onnx/model_quantized.onnx", "f80102d3f2a1229f387d3c81909990d8945513e347b0eab049f7de3c6f98c193"),
}
TOKENEITA = 160
ERA = 1  # kvantisoidun mallin tulos riippuu erän muista teksteistä

_SIIVOUS = re.compile(r"https?://\S+|\S+\.\S+/\S*|@\S+")


def siivoa(teksti: str) -> str:
    return _SIIVOUS.sub("", teksti)


def _hae(nimi: str) -> Path:
    polku = MALLIHAKEMISTO / nimi
    osoite, tiiviste = TIEDOSTOT[nimi]
    if not polku.exists():
        MALLIHAKEMISTO.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(OSOITE + osoite, timeout=120) as r:
            polku.write_bytes(r.read())
    if hashlib.sha256(polku.read_bytes()).hexdigest() != tiiviste:
        polku.unlink()
        raise RuntimeError(f"{nimi}: väärä tiiviste")
    return polku


def upotukset(tekstit: list[str]) -> np.ndarray:
    tok = Tokenizer.from_file(str(_hae("tokenizer.json")))
    tok.enable_truncation(TOKENEITA)
    tok.enable_padding(pad_id=1, pad_token="<pad>")
    malli = ort.InferenceSession(str(_hae("model_quantized.onnx")))
    syotteet = {i.name for i in malli.get_inputs()}
    tulos = []
    for i in range(0, len(tekstit), ERA):
        koodatut = tok.encode_batch([f"query: {siivoa(t)}" for t in tekstit[i:i + ERA]])
        ids = np.array([k.ids for k in koodatut])
        maski = np.array([k.attention_mask for k in koodatut])
        arvot = {"input_ids": ids, "attention_mask": maski}
        if "token_type_ids" in syotteet:
            arvot["token_type_ids"] = np.zeros_like(ids)
        piilo = malli.run(None, arvot)[0]
        v = (piilo * maski[..., None]).sum(1) / maski.sum(1, keepdims=True)
        tulos.append(v / np.linalg.norm(v, axis=1, keepdims=True))
    return np.vstack(tulos)


def kovuus(tekstit: list[str]) -> list[float]:
    if not tekstit:
        return []
    m = json.loads(AIHEMALLI.read_text(encoding="utf-8"))
    if m["versio"] != VERSIO:
        raise RuntimeError("aihemalli.json on opetettu eri kielimallin versiolla")
    z = upotukset(tekstit) @ np.array(m["kertoimet"]) + m["vakio"]
    return (1 / (1 + np.exp(-z))).tolist()
