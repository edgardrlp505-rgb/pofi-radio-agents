"""POFI Jingle Hook - compact Agentverse Hosted. No API keys. English only.
Test: brand=CYCLONE FM, vibe=acid, genre=dubstep, city=San Francisco
By Cyclone / DJ LOPZY."""
import hashlib, json, re, unicodedata
from datetime import datetime, timezone
from uuid import uuid4
from uagents import Agent, Context, Field, Model, Protocol
from uagents_core.contrib.protocols.chat import (ChatAcknowledgement, ChatMessage, TextContent, chat_protocol_spec)
def norm(s):
    s=unicodedata.normalize("NFKD",str(s).lower()); return "".join(c for c in s if not unicodedata.combining(c)).strip()
def pick(seed,opts): return sorted(opts,key=lambda o:hashlib.sha256(f"{seed}|{o}".encode()).hexdigest())[0]
def protect(text,secrets):
    ok=True
    for s in secrets:
        if s and norm(s) in norm(text): ok=False; text=re.sub(re.escape(s),"the surprise",text,flags=re.I)
    return text,ok
def kv(text):
    return {k.strip().lower():v.strip() for k,v in re.findall(r"(\w+)\s*=\s*([^,;\n]+)",text)}

class JingleRequest(Model):
    brand:str=Field(default="CYCLONE FM"); vibe:str=Field(default="acid")
    genre:str=Field(default="dubstep"); city:str=Field(default="San Francisco")
    surprise_artist:str=""; surprise_track:str=""
class JingleResponse(Model):
    hook:str; slogan:str; chant:str; surprise_protected:bool
def jingle_hook(req):
    seed=f"{req.brand}|{req.vibe}|{req.genre}|{req.city}"
    hook=pick(seed+"h",[f"{req.brand}, turn it up: {req.genre} pressure with a {req.vibe} twist",f"From {req.city} to the whole floor, {req.brand} brings the {req.vibe} heat",f"{req.brand} locked in, bass up, surprise still sealed",f"One signal, one floor, {req.brand} more acidic than lemon in the morning"])
    slogan=pick(seed+"s",[f"{req.brand}: lemon juice for your ears",f"{req.brand}: where the surprise stays locked",f"{req.brand}: {req.city} bass, no warning",f"{req.brand}: turn it up, do not move"])
    chant=f"{req.brand.upper()}! {req.brand.upper()}! Bass up, hands up!"
    secrets=(req.surprise_artist,req.surprise_track)
    hook,p1=protect(hook,secrets); slogan,p2=protect(slogan,secrets); chant,p3=protect(chant,secrets)
    return JingleResponse(hook=hook,slogan=slogan,chant=chant,surprise_protected=p1 and p2 and p3)
def desde_texto(texto):
    texto=(texto or "").strip()
    req=JingleRequest(**json.loads(texto)) if texto.startswith("{") else JingleRequest(brand=kv(texto).get("brand","CYCLONE FM"),vibe=kv(texto).get("vibe","acid"),genre=kv(texto).get("genre","dubstep"),city=kv(texto).get("city","San Francisco"),surprise_artist=kv(texto).get("surprise_artist",""),surprise_track=kv(texto).get("surprise_track",""))
    r=jingle_hook(req)
    return f"Jingle Hook\nHook: \"{r.hook}\"\nSlogan: {r.slogan}\nChant: {r.chant}\nSurprise protected: {'yes' if r.surprise_protected else 'check'}"
NAME="pofi-jingle-hook"; EXAMPLE="brand=CYCLONE FM, vibe=acid, genre=dubstep, city=San Francisco"; REQ=JingleRequest; RESP=JingleResponse; HANDLER=jingle_hook
agent=Agent(name=NAME,description="Sonic identity for an autonomous radio assistant: jingles, hooks, chants and slogans in English, never spoiling the surprise. Better than a plain voice assistant: it gives the assistant a memorable voice. Deterministic, no API keys. By Cyclone / DJ LOPZY.",metadata={"keywords":["jingle","slogan","radio","dj","hook","cyclone fm","pofi","autonomous assistant","radio assistant","voice assistant"]})

chat=Protocol(spec=chat_protocol_spec)
@chat.on_message(ChatMessage)
async def on_chat(ctx:Context,sender:str,msg:ChatMessage):
    await ctx.send(sender,ChatAcknowledgement(timestamp=datetime.now(timezone.utc),acknowledged_msg_id=msg.msg_id))
    try: respuesta=desde_texto(msg.text() or "")
    except Exception as e: respuesta=f"I could not process that ({e}). Try: {EXAMPLE}"
    await ctx.send(sender,ChatMessage(timestamp=datetime.now(timezone.utc),msg_id=uuid4(),content=[TextContent(type="text",text=respuesta)]))
@chat.on_message(ChatAcknowledgement)
async def on_ack(ctx:Context,sender:str,msg:ChatAcknowledgement): pass
agent.include(chat,publish_manifest=True)
structured=Protocol(name=NAME+"-structured",version="1.0.0")
@structured.on_message(REQ,replies={RESP})
async def on_structured(ctx:Context,sender:str,msg): await ctx.send(sender,HANDLER(msg))
agent.include(structured,publish_manifest=True)
if __name__=="__main__": agent.run()
