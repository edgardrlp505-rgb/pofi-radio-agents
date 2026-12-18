"""POFI Crowd Reader - compact Agentverse Hosted. No API keys. English only.
Test: crowd_size=600, energy=7, time=midnight, vibe=acid, genre=dubstep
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

class CrowdRequest(Model):
    crowd_size:int=Field(default=300,ge=0,le=1000000); energy:int=Field(default=6,ge=1,le=10)
    time:str=Field(default="midnight"); vibe:str=Field(default="acid"); genre:str=Field(default="dubstep")
class CrowdResponse(Model):
    crowd_state:str; next_move:str; bpm_shift:str; host_cue:str; risk:str
def crowd_reader(req):
    size="packed" if req.crowd_size>=800 else "healthy" if req.crowd_size>=200 else "intimate"
    if req.energy<=3: state,move,bpm,risk=f"{size} floor, energy low at {req.energy}/10","play a familiar vocal hook, shorten transitions, and invite hands up before the next drop","+2 to +4 BPM","do not burn the peak track yet; rebuild trust first"
    elif req.energy<=6: state,move,bpm,risk=f"{size} floor, energy building at {req.energy}/10","raise pressure with a rolling bassline, then a fake drop into the real hit","+1 to +3 BPM","avoid a long breakdown; keep the floor moving"
    elif req.energy<=8: state,move,bpm,risk=f"{size} floor, energy hot at {req.energy}/10","ride the peak for two tracks, then give a melodic breather without losing the groove","hold BPM, add contrast","watch fatigue; contrast beats more volume"
    else: state,move,bpm,risk=f"{size} floor, energy maximum at {req.energy}/10","drop the guarded surprise now, then land with a groovy exit track","hold BPM, then -2 BPM on landing","peak cannot last; plan the landing before the floor crashes"
    cue=f"{req.time} in the booth: {req.vibe} {req.genre}, hands up, surprise stays locked until it drops."
    return CrowdResponse(crowd_state=state,next_move=move,bpm_shift=bpm,host_cue=cue,risk=risk)
def desde_texto(texto):
    texto=(texto or "").strip(); k=kv(texto)
    req=CrowdRequest(**json.loads(texto)) if texto.startswith("{") else CrowdRequest(crowd_size=int(k.get("crowd_size",k.get("crowd",300))),energy=int(k.get("energy",6)),time=k.get("time","midnight"),vibe=k.get("vibe","acid"),genre=k.get("genre","dubstep"))
    r=crowd_reader(req)
    return f"Crowd Reader\nState: {r.crowd_state}\nNext move: {r.next_move}\nBPM shift: {r.bpm_shift}\nHost cue: \"{r.host_cue}\"\nRisk: {r.risk}"
NAME="pofi-crowd-reader"; EXAMPLE="crowd_size=600, energy=7, time=midnight, vibe=acid, genre=dubstep"; REQ=CrowdRequest; RESP=CrowdResponse; HANDLER=crowd_reader
agent=Agent(name=NAME,description="Context and energy reader for an autonomous radio assistant: reads crowd, time and vibe, then decides the next DJ action, BPM shift and host cue. It acts on context instead of only answering. Deterministic, no API keys. By Cyclone / DJ LOPZY.",metadata={"keywords":["crowd","dancefloor","dj","energy","bpm","cyclone fm","pofi","autonomous assistant","radio assistant","voice assistant"]})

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
