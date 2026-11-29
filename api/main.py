from __future__ import annotations
import contextlib
import json, os, re, urllib.request, urllib.error
from typing import Optional
from fastapi import FastAPI
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

roam_mcp = MCPServer(
    "ROAM Travel Assistant",
    instructions=(
        "ROAM is a budget-first travel planning assistant. Use its tools for transparent trip estimates and destination ideas. "
        "All built-in costs are indicative planning estimates, not live fares, accommodation quotes, availability, or bookings. "
        "Use your own conversational reasoning to clarify needs, compare trade-offs, and explain uncertainty."
    ),
)

@roam_mcp.tool(annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False))
def roam_plan_trip(
    request: str,
    origin: str = "Johannesburg",
    budget: Optional[float] = None,
    currency: str = "ZAR",
    days: Optional[int] = None,
    travellers: int = 1,
    interests: Optional[list[str]] = None,
) -> dict:
    """Create a budget-aware draft trip plan with an indicative cost breakdown and itinerary."""
    req = AssistantRequest(
        message=request, origin=origin, budget=budget, currency=currency,
        days=days, travellers=max(1, travellers), interests=interests or [],
    )
    return local_answer(req)

@roam_mcp.tool(annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False))
def roam_destination_ideas(origin: str = "Johannesburg", budget: Optional[float] = None, days: int = 3, travellers: int = 1, category: Optional[str] = None) -> dict:
    """Find starter destination ideas, optionally filtered by indicative budget and category."""
    days = max(1, min(days, 30))
    travellers = max(1, min(travellers, 20))
    ideas = []
    for item in DESTINATIONS:
        if category and category.lower() not in item["type"].lower():
            continue
        estimate = round(item["base"] * days / 3 * travellers * (0.82 if origin.lower() in ["johannesburg", "joburg", "jhb"] else 1.0))
        if budget is None or estimate <= budget * 1.08:
            ideas.append({"destination": item["name"], "category": item["type"], "indicative_total_zar": estimate, "why_go": item["why"]})
    ideas.sort(key=lambda x: x["indicative_total_zar"])
    return {"origin": origin, "days": days, "travellers": travellers, "ideas": ideas[:10], "estimate_only": True, "disclaimer": "Starter-dataset estimates only; no live transport fares, accommodation prices, availability or booking inventory are connected."}

@roam_mcp.tool(annotations=ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False))
def roam_budget_breakdown(total_budget: float, days: int, travellers: int = 1, currency: str = "ZAR") -> dict:
    """Split a total trip budget into planning allowances; this is a guide, not supplier pricing."""
    if total_budget <= 0 or days < 1 or travellers < 1:
        return {"error": "Budget, days and travellers must all be positive."}
    shares = {"accommodation": 0.38, "transport": 0.32, "food": 0.20, "activities": 0.10}
    return {"currency": currency, "total_budget": round(total_budget, 2), "days": days, "travellers": travellers, "per_person_per_day": round(total_budget / days / travellers, 2), "allocations": {k: round(total_budget * v, 2) for k, v in shares.items()}, "shares": shares, "disclaimer": "Planning allocation only. Actual costs depend on dates, route, accommodation and choices."}

@contextlib.asynccontextmanager
async def lifespan(app):
    async with roam_mcp.session_manager.run():
        yield

app = FastAPI(title="ROAM Travel Intelligence API", version="0.3.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

class AssistantRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    history: list[dict] = Field(default_factory=list, max_length=12)
    origin: Optional[str] = "Johannesburg"
    budget: Optional[float] = None
    currency: str = "ZAR"
    days: Optional[int] = None
    travellers: int = 1
    interests: list[str] = Field(default_factory=list)

DESTINATIONS = [
 {"name":"Clarens","type":"nature","base":4300,"days":3,"from":"Johannesburg","why":"A compact mountain-town escape with galleries, cafés and the Maluti foothills."},
 {"name":"Magoebaskloof","type":"nature","base":3900,"days":3,"from":"Johannesburg","why":"Forest scenery, waterfalls and quiet country stays."},
 {"name":"Parys","type":"culture","base":2900,"days":3,"from":"Johannesburg","why":"A nearby Vaal River break with cafés, antiques and outdoor activities."},
 {"name":"Durban","type":"beach","base":5100,"days":3,"from":"Johannesburg","why":"Warm coastline, markets and distinctive food culture."},
 {"name":"Maputo","type":"culture","base":6900,"days":3,"from":"Johannesburg","why":"A coastal city break with seafood, architecture and a different pace; check passport and entry requirements."},
 {"name":"Gqeberha","type":"beach","base":6200,"days":3,"from":"Johannesburg","why":"A relaxed coastal base for beaches and nearby wildlife experiences."},
 {"name":"Cape Town","type":"city","base":7900,"days":3,"from":"Johannesburg","why":"Neighbourhood food, mountain trails, beaches and a rich cultural scene."}
]

def money(n: float, currency: str) -> str:
    return f"{currency} {n:,.0f}"

def local_answer(req: AssistantRequest) -> dict:
    msg = req.message.strip()
    budget = req.budget
    if budget is None:
        nums = re.findall(r"(?:R|ZAR\s*)\s?([\d,]+(?:\.\d+)?)|([\d,]+(?:\.\d+)?)\s?(?:rand|ZAR)", msg, re.I)
        if nums:
            raw = next((a or b for a,b in nums if a or b), "")
            try: budget = float(raw.replace(",",""))
            except ValueError: pass
    days = req.days
    if days is None:
        m = re.search(r"\b(\d{1,2})\s*(?:days?|nights?)\b", msg, re.I)
        if m: days = int(m.group(1))
    days = max(1, min(days or 3, 30))
    origin = req.origin or "Johannesburg"
    lower = msg.lower()
    if any(x in lower for x in ["hello","hi ","hey","what can you do","help me"]):
        return {"answer":"I'm ROAM, your travel-planning companion. Tell me where you're starting, your total budget, how long you have, and what kind of experience you want. For example: “I’m in Johannesburg, have R8,000 for 4 days, and want nature and good food.” I’ll help shape a realistic plan and show what still needs live price verification.","mode":"guided-planner","plan":None}
    if budget is None:
        return {"answer":"Let's start with the most important constraint: **what is your total trip budget, in rand?** Include transport, accommodation, food and activities if you can. I'll work from your starting point and the trip style you described.","mode":"guided-planner","plan":None}
    per_day = budget / days
    candidates = []
    for d in DESTINATIONS:
        estimate = d["base"] * days / 3 * max(1, req.travellers) * (0.82 if origin.lower() in ["johannesburg","joburg","jhb"] else 1.0)
        if estimate <= budget * 1.08:
            candidates.append((d, estimate))
    candidates.sort(key=lambda x: x[1])
    if not candidates:
        answer = f"With **{money(budget, req.currency)}** for {days} days from {origin}, the destinations in my starter dataset look too tight once transport, stays, meals and activities are considered. I don't want to pretend an unrealistic trip is affordable. Try fewer days, a closer destination, or a higher budget. What's flexible: duration, destination type, or budget?"
        return {"answer":answer,"mode":"budget-check","plan":None}
    picks = candidates[:3]
    chosen, estimate = picks[0]
    stay = estimate * .38; transport = estimate * .32; food = estimate * .20; activities = estimate * .10
    daily = []
    for i in range(days):
        if i == 0: items = ["Travel to your destination and check in","Explore the nearby area; keep the evening relaxed"]
        elif i == days-1: items = ["Enjoy a final local breakfast or short activity","Allow time for the return journey"]
        else: items = ["Choose one main local experience","Leave room for an unplanned discovery and a relaxed meal"]
        daily.append({"day":i+1,"items":items})
    alt = "\n".join([f"- **{d['name']}** — indicative {money(c, req.currency)}. {d['why']}" for d,c in picks[1:]])
    answer = (f"## A trip that could fit your budget\n\n**My first suggestion: {chosen['name']}**\n\n{chosen['why']}\n\n"
      f"Based on a planning estimate of **{money(estimate, req.currency)}** for {days} days and {req.travellers} traveller(s), that leaves about **{money(max(0,budget-estimate), req.currency)}** unallocated. "
      "This is a rough planning model, not a live quote; transport and accommodation vary substantially by date and availability.\n\n"
      f"### Draft budget\n- Accommodation: {money(stay, req.currency)}\n- Getting there / local transport: {money(transport, req.currency)}\n- Food: {money(food, req.currency)}\n- Activities: {money(activities, req.currency)}\n\n"
      "### A relaxed itinerary\n" + "\n".join([f"**Day {x['day']}** — " + "; ".join(x["items"]) + "." for x in daily]) +
      (f"\n\n### Other possibilities\n{alt}" if alt else "") +
      "\n\n### Before you commit\nI have not checked live fares, room availability, border rules or current safety advisories. Keep an emergency buffer and verify those details before booking.\n\n"
      "Tell me what you'd change — more adventure, less driving, better accommodation, or a tighter budget — and I'll reshape the plan.")
    plan = {"destination":chosen["name"],"origin":origin,"days":days,"travellers":req.travellers,"budget":budget,"estimate":round(estimate),"breakdown":{"accommodation":round(stay),"transport":round(transport),"food":round(food),"activities":round(activities)},"itinerary":daily,"estimate_only":True}
    return {"answer":answer,"mode":"structured-planner","plan":plan}

def call_groq(req: AssistantRequest) -> Optional[str]:
    key = os.getenv("GROQ_API_KEY")
    if not key: return None
    system = ("You are ROAM, a careful, practical travel-planning AI. Your purpose is to remove planning stress and help people travel affordably. "
      "Ask one concise question at a time when essential details are missing. Respect the user's budget as a hard ceiling. Include the whole-trip cost categories: transport, accommodation, local transport, food, activities, fees/visa where relevant, and emergency buffer. "
      "Never invent live prices, inventory, opening hours, visa rules, safety status, or bookings. No live travel-data tools are connected yet: label all numbers as estimates and explicitly say live verification is needed. "
      "Offer realistic alternatives when a budget is infeasible. Give a practical itinerary with sensible pacing, not a generic list. Use the user's currency and origin. Do not claim to have booked anything.")
    messages=[{"role":"system","content":system}]
    for h in req.history[-10:]:
        role=h.get("role")
        content=h.get("content","")
        if role in ("user","assistant") and isinstance(content,str):
            messages.append({"role":role,"content":content[:4000]})
    messages.append({"role":"user","content":json.dumps({"message":req.message,"origin":req.origin,"budget":req.budget,"currency":req.currency,"days":req.days,"travellers":req.travellers,"interests":req.interests})})
    payload=json.dumps({"model":os.getenv("GROQ_MODEL","openai/gpt-oss-120b"),"messages":messages,"temperature":0.4,"max_tokens":1200}).encode()
    request=urllib.request.Request("https://api.groq.com/openai/v1/chat/completions",data=payload,headers={"Authorization":f"Bearer {key}","Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(request,timeout=35) as response:
            data=json.loads(response.read().decode())
            return data["choices"][0]["message"]["content"]
    except Exception:
        return None

@app.get("/")
def root():
    return {"service":"ROAM Travel Intelligence API","status":"ok","version":"0.3.1","mcp_endpoint":"/mcp"}

@app.get("/health")
def health():
    return {"status":"healthy","ai_provider":"groq" if os.getenv("GROQ_API_KEY") else "rules-based-fallback","llm_configured":bool(os.getenv("GROQ_API_KEY"))}

@app.post("/api/assistant")
def assistant(req: AssistantRequest):
    llm=call_groq(req)
    if llm:
        return {"answer":llm,"mode":"llm","plan":None}
    return local_answer(req)

@app.post("/api/plan")
def plan(req: AssistantRequest):
    return local_answer(req)


# Streamable HTTP MCP endpoint for ChatGPT and other MCP-compatible clients.
# Keep this mount last so existing REST routes retain priority.
_mcp_transport_security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=["roam-api-62d3.onrender.com", "roam-api-62d3.onrender.com:*"],
    allowed_origins=[],
)
app.mount("/mcp", roam_mcp.streamable_http_app(streamable_http_path="/", json_response=True, transport_security=_mcp_transport_security))
