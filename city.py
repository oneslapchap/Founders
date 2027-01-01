"""Persistent construction on settlement lots. Each order costs one turn."""

LOTS = 20
PROJECTS = {
    "house": (2, "house 3 and supply 1 emergency meal every third turn"),
    "townhouse": (4, "house 6 and supply 2 emergency meals every third turn"),
    "bakery": (3, "feed 1 hungry resident every turn"),
    "workshop": (4, "gain 1 extra wood per tree"),
    "clinic": (4, "heal 1 extra health on peaceful turns"),
    "school": (5, "learn jobs twice as fast"),
}
HOMES = ("house", "townhouse")
HOME_LIMIT = LOTS - (len(PROJECTS)-len(HOMES))


def housing(camp):
    buildings = camp.get("buildings", [])
    return 3 * buildings.count("house") + 6 * buildings.count("townhouse")


def rank(buildings):
    services = len(set(buildings).difference(HOMES))
    if len(buildings) >= 12 and services >= 3:
        return "city"
    return "town" if len(buildings) >= 5 else "village"


def orders(camp, moves, residents):
    buildings = camp["buildings"]
    capacity = housing(camp)
    status = (f" {rank(buildings).capitalize()} with {residents} residents, {capacity} beds, "
              f"{len(buildings)}/{LOTS} lots built. ")
    if len(buildings) == LOTS:
        return status
    if capacity < residents:
        status += "More housing needed. Chop for wood and build houses. "
    for verb,(cost,benefit) in PROJECTS.items():
        if camp["wood"] < cost or (verb not in HOMES and verb in buildings):
            continue
        if verb == "townhouse" and len(buildings)<5:
            continue
        if verb not in HOMES and not capacity:
            continue
        # Reserve enough space for services even if everyone favors housing.
        if verb in HOMES and sum(b in HOMES for b in buildings)>=HOME_LIMIT:
            continue
        moves[verb] = f"build for {cost} wood to {benefit}"
    return status


def build(camp, agent, decision, events, color):
    buildings = camp["buildings"]
    verb = agent["action"]
    cost = PROJECTS[verb][0]
    if (camp["wood"] < cost or len(buildings)>=LOTS
            or (verb not in HOMES and verb in buildings)
            or (verb in HOMES and sum(b in HOMES for b in buildings)>=HOME_LIMIT)):
        decision["outcome"]="another builder used the wood or site"
        return
    before = rank(buildings)
    camp["wood"] -= cost
    decision.update(lot=len(buildings),built=True,outcome="built a "+verb)
    agent["built"] += 1
    buildings.append(verb)
    events.append(f"{agent['name']} built a {verb} in {color}.")
    if rank(buildings)!=before:
        events.append(f"{color} grew into a {rank(buildings)}!")


def feed(camp, members, turn, events, adult_age):
    # The starter camp can always survive without housing. Homes add a safety net.
    beds = housing(camp)
    rations = beds//3 if turn%3==0 else 0
    bread = int("bakery" in camp.get("buildings",[]))
    for i,a in enumerate(sorted(members,key=lambda a:(a["age"]>=adult_age,a["id"]))):
        if a["food"]:
            continue
        if i<beds and rations:
            rations-=1
            source="home"
        elif bread:
            bread-=1
            source="the bakery"
        else:
            continue
        a["food"]+=1
        events.append(f"{a['name']} ate at {source}.")
