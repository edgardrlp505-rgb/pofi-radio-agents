"""POFI Set Producer - compact Hosted version. No API keys.
Test (name, BPM, energy, Camelot key per line):
Acid Intro, 140, 5, 8A
Melodic Breath, 138, 6, 8B
Dry Hit, 145, 9, 9A
By Cyclone / DJ LOPZY."""
import json, re
from datetime import datetime, timezone
from uuid import uuid4
from uagents import Agent, Context, Field, Model, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, TextContent, chat_protocol_spec)

class Track(Model):
    nombre: str
    bpm: float = Field(gt=40, lt=260)
    energia: int = Field(ge=1, le=10)
    clave: str = ""
    duracion_seg: int = Field(default=210, gt=0)

class SetRequest(Model):
    tracks: list[Track]
    energia_inicial: int = Field(default=5, ge=1, le=10)
    energia_pico: int = Field(default=9, ge=1, le=10)

class Transicion(Model):
    desde: str; hacia: str; nota: str; compatibilidad: int

class SetResponse(Model):
    orden: list[str]
    transiciones: list[Transicion]
    duracion_total_min: float
    avisos: list[str]

def camelot(clave):
    m = re.fullmatch(r"\s*(1[0-2]|[1-9])\s*([ABab])\s*", clave or "")
    return (int(m.group(1)), m.group(2).upper()) if m else None

def compat_clave(a, b):
    ca, cb = camelot(a), camelot(b)
    if not ca or not cb:
        return 50
    if ca == cb:
        return 100
    if ca[0] == cb[0]:
        return 90
    if ca[1] == cb[1] and (ca[0] - cb[0]) % 12 in (1, 11):
        return 85
    if ca[1] == cb[1] and (ca[0] - cb[0]) % 12 in (2, 10):
        return 60
    return 25

def puntaje(a, b, objetivo):
    bpm = max(0.0, 100 - abs(a.bpm - b.bpm) * 6)
    if abs(a.bpm * 2 - b.bpm) < 4 or abs(a.bpm - b.bpm * 2) < 4:
        bpm = max(bpm, 80)  # double/half tempo also mixes
    energia = max(0.0, 100 - abs(b.energia - objetivo) * 18)
    return .45 * bpm + .30 * compat_clave(a.clave, b.clave) + .25 * energia

def set_producer(req):
    tracks = list(req.tracks)
    if not tracks:
        return SetResponse(orden=[], transiciones=[], duracion_total_min=0,
                           avisos=["No tracks: send at least one."])
    actual = min(tracks, key=lambda t: abs(t.energia - req.energia_inicial))
    orden, restantes = [actual], [t for t in tracks if t is not actual]
    transiciones, avisos, total = [], [], len(tracks)
    while restantes:
        paso = len(orden) / max(1, total - 1)
        objetivo = req.energia_inicial + (req.energia_pico - req.energia_inicial) * min(1.0, paso * 1.15)
        sig = max(restantes, key=lambda t: puntaje(actual, t, objetivo))
        score = round(puntaje(actual, sig, objetivo))
        notas = []
        if abs(actual.bpm - sig.bpm) <= 3:
            notas.append(f"BPM locked in ({actual.bpm:g}->{sig.bpm:g}): long blend")
        elif abs(actual.bpm * 2 - sig.bpm) < 4 or abs(actual.bpm - sig.bpm * 2) < 4:
            notas.append("double/half tempo: enter on the drop, not the intro")
        else:
            notas.append(f"BPM jump {actual.bpm:g}->{sig.bpm:g}: use an echo-out or cut on the drop")
            if abs(actual.bpm - sig.bpm) > 12:
                avisos.append(f"{actual.nombre} -> {sig.nombre}: big BPM jump, prepare a special transition")
        compat = compat_clave(actual.clave, sig.clave)
        if actual.clave and sig.clave:
            notas.append(f"keys {actual.clave}->{sig.clave} compatibility {compat}/100")
            if compat < 40:
                avisos.append(f"{actual.nombre} -> {sig.nombre}: clashing keys, mix percussion only")
        if sig.energia > actual.energia:
            notas.append(f"energy rises {actual.energia}->{sig.energia}")
        elif sig.energia < actual.energia:
            notas.append(f"energy breather {actual.energia}->{sig.energia}")
        transiciones.append(Transicion(desde=actual.nombre, hacia=sig.nombre,
                                       nota="; ".join(notas), compatibilidad=score))
        orden.append(sig); restantes.remove(sig); actual = sig
    return SetResponse(
        orden=[t.nombre for t in orden], transiciones=transiciones,
        duracion_total_min=round(sum(t.duracion_seg for t in orden) / 60, 1),
        avisos=avisos)

def desde_texto(texto):
    texto = (texto or "").strip()
    if texto.startswith("{"):
        data = json.loads(texto)
        for tr in data.get("tracks", []) or []:
            for en, es in (("name","nombre"),("energy","energia"),("key","clave")):
                if en in tr and es not in tr: tr[es] = tr.pop(en)
        req = SetRequest(**data)
    else:
        tracks = []
        for linea in texto.splitlines():
            p = [x.strip() for x in linea.split(",")]
            if len(p) >= 3 and re.search(r"\d", p[1]):
                tracks.append(Track(
                    nombre=p[0], bpm=float(p[1]), energia=int(float(p[2])),
                    clave=p[3] if len(p) > 3 else "",
                    duracion_seg=int(p[4]) if len(p) > 4 else 210))
        if not tracks:
            return ("Send me the tracks, one per line:\n"
                    "Name, BPM, energy(1-10), Camelot key\nExample:\n"
                    "Acid Intro, 140, 6, 8A\nDry Hit, 142, 9, 8A")
        req = SetRequest(tracks=tracks)
    r = set_producer(req)
    out = [f"Set order ({r.duracion_total_min} min):"]
    out += [f"{i+1}. {n}" for i, n in enumerate(r.orden)]
    out.append("\nTransitions:")
    out += [f"- {t.desde} -> {t.hacia} [{t.compatibilidad}/100]: {t.nota}"
            for t in r.transiciones]
    if r.avisos:
        out.append("\nWarnings:"); out += ["- " + a for a in r.avisos]
    return "\n".join(out)

agent = Agent(
    name="pofi-set-producer",
    description="DJ set producer: orders tracks by BPM, energy and Camelot key, "
        "with transition notes and clash warnings. No API keys. By Cyclone/DJ LOPZY.",
    metadata={"keywords": ["dj", "set producer", "track order", "bpm",
        "camelot", "energy arc", "mixing", "pofi"]})

chat = Protocol(spec=chat_protocol_spec)

@chat.on_message(ChatMessage)
async def on_chat(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(
        timestamp=datetime.now(timezone.utc), acknowledged_msg_id=msg.msg_id))
    try:
        respuesta = desde_texto(msg.text() or "")
    except Exception as e:
        respuesta = f"I could not process that ({e}). Format: Name, BPM, energy, Camelot key"
    await ctx.send(sender, ChatMessage(
        timestamp=datetime.now(timezone.utc), msg_id=uuid4(),
        content=[TextContent(type="text", text=respuesta)]))

@chat.on_message(ChatAcknowledgement)
async def on_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass

agent.include(chat, publish_manifest=True)

structured = Protocol(name="pofi-set-producer-structured", version="1.0.0")

@structured.on_message(SetRequest, replies={SetResponse})
async def on_structured(ctx: Context, sender: str, msg: SetRequest):
    await ctx.send(sender, set_producer(msg))

agent.include(structured, publish_manifest=True)

if __name__ == "__main__":
    agent.run()
