"""POFI Promo Writer - compact Agentverse Hosted. No API keys. English only.
Test: event=CYCLONE FM live, city=San Francisco, genre=dubstep, vibe=acid, date=tonight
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

class PromoRequest(Model):
    event:str=Field(default="CYCLONE FM live"); city:str=Field(default="San Francisco")
    genre:str=Field(default="dubstep"); vibe:str=Field(default="acid"); date:str=Field(default="tonight")
    surprise_artist:str=""; surprise_track:str=""
class PromoResponse(Model):
    headline:str; promo_copy:str; social_caption:str; hashtags:list[str]; surprise_protected:bool
def promo_writer(req):
    seed=f"{req.event}|{req.city}|{req.genre}|{req.vibe}|{req.date}"
    headline=pick(seed+"h",[f"{req.city}, {req.event} is coming in {req.vibe}",f"{req.event}: {req.genre} pressure, surprise locked",f"One night, one floor: {req.event} in {req.city}"])
    copy=f"{req.date} in {req.city}: {req.event} brings {req.vibe} {req.genre}, heavy bass, clean transitions and a guarded surprise nobody gets to spoil. Come early, stay locked in, and do not move when the drop lands."
    caption=f"{req.city} - {req.event} {req.date}. {req.vibe} {req.genre}, bass up, surprise locked."
    tags=["#POFI","#CYCLONEFM","#DJLOPZY",f"#{req.genre.replace(' ','')}",f"#{req.city.replace(' ','')}"]
    secrets=(req.surprise_artist,req.surprise_track)
    headline,p1=protect(headline,secrets); copy,p2=protect(copy,secrets); caption,p3=protect(caption,secrets)
    return PromoResponse(headline=headline,promo_copy=copy,social_caption=caption,hashtags=tags,surprise_protected=p1 and p2 and p3)
def desde_texto(texto):
    texto=(texto or "").strip(); k=kv(texto)
    req=PromoRequest(**json.loads(texto)) if texto.startswith("{") else PromoRequest(event=k.get("event","CYCLONE FM live"),city=k.get("city","San Francisco"),genre=k.get("genre","dubstep"),vibe=k.get("vibe","acid"),date=k.get("date","tonight"),surprise_artist=k.get("surprise_artist",""),surprise_track=k.get("surprise_track",""))
    r=promo_writer(req)
    return f"Promo Writer\nHeadline: {r.headline}\n\n{r.promo_copy}\n\nSocial caption: {r.social_caption}\n{' '.join(r.hashtags)}\nSurprise protected: {'yes' if r.surprise_protected else 'check'}"
NAME="pofi-promo-writer"; EXAMPLE="event=CYCLONE FM live, city=San Francisco, genre=dubstep, vibe=acid, date=tonight"; REQ=PromoRequest; RESP=PromoResponse; HANDLER=promo_writer
agent=Agent(name=NAME,description="Announcer voice for an autonomous radio assistant: promo copy, headlines, captions and hashtags in English, hype without revealing the surprise. It communicates and delegates the moment, not just replies. Deterministic, no API keys. By Cyclone / DJ LOPZY.",metadata={"keywords":["promo","event","social","dj","copywriting","cyclone fm","pofi","autonomous assistant","radio assistant","voice assistant"]})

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
