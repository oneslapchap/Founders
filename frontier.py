"""Faction resources and combat. Actions are chosen from the same dawn snapshot."""

import simtime
from society import COLORS, allies, bonus, pact, side, weather

HEALTH = 4
CABIN_COST = 4
POST_COST = 3
REGROW = 4


def strike(w,a,victim):
    camp = w["camps"][side(victim)]
    return max(1,2+bonus(w,a,"attack")-camp["post"]-("masonry" in camp["tech"]))


def timber(w,a):
    camp = w["camps"][side(a)]
    return 2+int("workshop" in camp.get("buildings",[]))+bonus(w,a,"chop")+("axes" in camp["tech"])-("Flood" in w["forecast"] if "forecast" in w else weather(w["day"])=="Flood")


def orders(world, agent, moves, others):
    team = side(agent)
    camp = world["camps"][team]
    trees = sum(day <= world["day"] for day in camp["trees"])
    rival = None
    status = (f" Health {agent['hp']}/{HEALTH}. {COLORS[team]} has {camp['wood']} wood, "
              f"{trees} trees, {camp['cabins']} garden cabins and {int(camp['post'])} guard posts.")
    if agent["age"] < world["adult_age"]:
        return None, status
    if not agent["hp"]:
        moves.clear()
        moves["rest"] = "recover all health after defeat"
        return None, status
    if trees:
        moves["chop"] = f"cut a tree for {timber(world,agent)} team wood (4 builds a cabin, 3 a guard post)"
    if camp["wood"] >= CABIN_COST and camp["cabins"] < 2:
        moves["cabin"] = "spend 4 wood to feed one hungry child on your side each night"
    if camp["wood"] >= POST_COST and not camp["post"]:
        moves["post"] = "spend 3 wood to reduce future attack damage by 1 on your side"
    enemies = [b for b in others if side(b) != team and not pact(world,team,side(b)) and b["age"] >= world["adult_age"] and b["hp"]]
    if enemies:
        enemies = [b for b in enemies if b["id"] in agent.get("grudges",[])] or enemies
        rival = enemies[(world["day"] + agent["id"]) % len(enemies)]
        damage = strike(world,agent,rival)
        moves["attack"] = (f"hit {rival['name']} ({rival['hp']} health) for {damage}. "
                           "At zero they lose a turn and you take a spare meal")
        moves["guard"] = "block all attacks and raids against your side today"
    return rival and rival["id"], status


def resolve_orders(world, queue, events, private, dawn):
    day = world["day"]
    recovery = "next turn" if "calendar" in world else "tomorrow"
    camps = world["camps"]
    guard = {side(a) for a, _ in queue if a["action"] == "guard"}
    # Both sides attack simultaneously, using defenses present at dawn.
    guard.update(i for team in list(guard) for i in allies(dawn,team))
    hits = {}
    for a, d in queue:
        team = side(a)
        camp = camps[team]
        verb = a["action"]
        if verb == "chop":
            tree = next((i for i, ready in enumerate(camp["trees"]) if ready <= day), None)
            if tree is None:
                d["outcome"] = "no mature tree left"
                continue
            d["tree"] = tree
            camp["trees"][tree] = day + REGROW*simtime.period(world)
            d["timber"] = timber(dawn,a)
            camp["wood"] += d["timber"]
            d["outcome"] = f"cut a tree for {d['timber']} wood"
        elif verb in ("post", "cabin"):
            post = verb == "post"
            cost = POST_COST if post else CABIN_COST
            full = camp["post"] if post else camp["cabins"] >= 2
            if full or camp["wood"] < cost:
                d["outcome"] = "another builder used the site or wood"
                continue
            camp["wood"] -= cost
            if post:
                camp["post"] = True
            else:
                camp["cabins"] += 1
            d["built"] = True
            a["built"] += 1
            d["outcome"] = "built a guard post" if post else "built a garden cabin"
            events.append(a["name"] + " " + d["outcome"] + ".")
        elif verb == "guard":
            d["outcome"] = "guarded " + COLORS[team]
        elif verb == "rest":
            d["outcome"] = "recovered from defeat"
        elif verb == "attack":
            victim = world["agents"][a["target"]-1]
            damage = 0 if side(victim) in guard else strike(dawn,a,victim)
            d["damage"] = damage
            d["outcome"] = f"hit {victim['name']} for {damage}" if damage else "attack blocked by guards"
            private[victim["id"]].append(f"{a['name']} attacked for {damage}")
            events.append(f"{a['name']} vs {victim['name']} · {damage} damage")
            if damage:
                hits.setdefault(victim["id"], []).append((a, d))

    for victim, decision in queue:
        incoming = hits.get(victim["id"], [])
        if not incoming:
            clinic = "clinic" in dawn["camps"][side(victim)].get("buildings",[])
            victim["hp"] = HEALTH if victim["action"] == "rest" else min(HEALTH, victim["hp"]+1+int(clinic))
            continue
        victim["hp"] = max(0, victim["hp"] - sum(d["damage"] for _, d in incoming))
        if not victim["hp"]:
            events.append(f"{victim['name']} must rest "+recovery+".")
            private[victim["id"]].append("defeated, rest "+recovery)
            attacker, hit = incoming[0]
            if victim["food"] > 1:
                victim["food"] -= 1
                attacker["food"] += 1
                hit["loot"] = 1
                hit["outcome"] += ", took a spare meal"
    return guard
