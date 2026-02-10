import os
import random
import uuid
import math
from flask import Flask, render_template, request, redirect, url_for, session

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "fightclub-secret-key-change-me")

# ============================================================
# GAME DATA
# ============================================================

BODY_ZONES = ["head", "chest", "belly", "legs"]
ZONE_LABELS = {"head": "Head", "chest": "Chest", "belly": "Belly", "legs": "Legs"}

CLASSES = {
    "warrior": {
        "name": "Strongman",
        "icon": "Axe",
        "weapon": "Axes & Cleavers",
        "primary": "strength",
        "desc": "Raw power. Dual-wield heavy weapons for devastating blows.",
        "bonuses": {"strength": 2, "endurance": 1},
    },
    "tank": {
        "name": "Tank",
        "icon": "Shield",
        "weapon": "Clubs & Shields",
        "primary": "strength",
        "desc": "Unbreakable wall. Blocks 3 zones instead of 2. Highest HP.",
        "bonuses": {"endurance": 3, "strength": 1},
        "extra_block": True,
    },
    "crit": {
        "name": "Crit Fighter",
        "icon": "Sword",
        "weapon": "Swords",
        "primary": "intuition",
        "desc": "Glass cannon. Maximum burst damage through critical strikes.",
        "bonuses": {"intuition": 3, "agility": 1},
    },
    "dodger": {
        "name": "Dodger",
        "icon": "Wind",
        "weapon": "Daggers & Knives",
        "primary": "agility",
        "desc": "Elusive shadow. Dodges attacks entirely and counters with rapid strikes.",
        "bonuses": {"agility": 3, "intuition": 1},
    },
    "archer": {
        "name": "Archer",
        "icon": "Bow",
        "weapon": "Bows & Crossbows",
        "primary": "agility",
        "desc": "Ranged fighter. Crossbow bolts bypass blocks and can only be dodged.",
        "bonuses": {"agility": 2, "intuition": 1, "strength": 1},
    },
    "fire_mage": {
        "name": "Fire Mage",
        "icon": "Fire",
        "weapon": "Staves",
        "primary": "intuition",
        "desc": "Stable burn damage and healing. Single-target focused destruction.",
        "bonuses": {"intuition": 2, "endurance": 2},
    },
}

XP_TABLE = [0, 100, 250, 500, 900, 1500, 2400, 4000, 6500, 10000, 15000, 22000, 32000, 45000, 65000]

ITEMS_DB = {
    "wooden_club": {"id": "wooden_club", "name": "Wooden Club", "type": "weapon", "rarity": "common", "damage": [3, 7], "price": 15, "level_req": 1, "desc": "A crude but effective weapon."},
    "rusty_sword": {"id": "rusty_sword", "name": "Rusty Sword", "type": "weapon", "rarity": "common", "damage": [5, 10], "price": 40, "level_req": 2, "desc": "An old sword with some fight left."},
    "iron_axe": {"id": "iron_axe", "name": "Iron Axe", "type": "weapon", "rarity": "uncommon", "damage": [8, 15], "price": 120, "level_req": 3, "desc": "A solid iron axe, well-balanced."},
    "steel_blade": {"id": "steel_blade", "name": "Steel Blade", "type": "weapon", "rarity": "uncommon", "damage": [12, 20], "price": 300, "level_req": 5, "desc": "Forged steel. Sharp and deadly."},
    "shadow_dagger": {"id": "shadow_dagger", "name": "Shadow Dagger", "type": "weapon", "rarity": "rare", "damage": [10, 25], "price": 600, "level_req": 6, "desc": "A blade that drinks the light."},
    "flame_sword": {"id": "flame_sword", "name": "Flame Sword", "type": "weapon", "rarity": "rare", "damage": [15, 30], "price": 1200, "level_req": 8, "desc": "Burns with an inner fire."},
    "doombringer": {"id": "doombringer", "name": "Doombringer", "type": "weapon", "rarity": "epic", "damage": [22, 40], "price": 3000, "level_req": 10, "desc": "The last thing many fighters have seen."},
    "leather_cap": {"id": "leather_cap", "name": "Leather Cap", "type": "armor_head", "rarity": "common", "armor": 2, "price": 20, "level_req": 1, "desc": "Basic head protection."},
    "iron_helm": {"id": "iron_helm", "name": "Iron Helm", "type": "armor_head", "rarity": "uncommon", "armor": 5, "price": 150, "level_req": 4, "desc": "Sturdy iron helmet."},
    "steel_helm": {"id": "steel_helm", "name": "Steel Helm", "type": "armor_head", "rarity": "rare", "armor": 9, "price": 500, "level_req": 7, "desc": "Master-crafted steel helm."},
    "leather_vest": {"id": "leather_vest", "name": "Leather Vest", "type": "armor_chest", "rarity": "common", "armor": 3, "price": 30, "level_req": 1, "desc": "Thick leather provides some protection."},
    "chainmail": {"id": "chainmail", "name": "Chainmail", "type": "armor_chest", "rarity": "uncommon", "armor": 7, "price": 200, "level_req": 4, "desc": "Interlocked rings of iron."},
    "plate_armor": {"id": "plate_armor", "name": "Plate Armor", "type": "armor_chest", "rarity": "rare", "armor": 12, "price": 700, "level_req": 7, "desc": "Full plate. Almost impenetrable."},
    "leather_boots": {"id": "leather_boots", "name": "Leather Boots", "type": "armor_legs", "rarity": "common", "armor": 2, "price": 20, "level_req": 1, "desc": "Sturdy leather boots."},
    "iron_greaves": {"id": "iron_greaves", "name": "Iron Greaves", "type": "armor_legs", "rarity": "uncommon", "armor": 5, "price": 160, "level_req": 4, "desc": "Iron leg guards."},
    "steel_greaves": {"id": "steel_greaves", "name": "Steel Greaves", "type": "armor_legs", "rarity": "rare", "armor": 9, "price": 550, "level_req": 7, "desc": "Masterwork steel leg armor."},
    "wooden_shield": {"id": "wooden_shield", "name": "Wooden Shield", "type": "shield", "rarity": "common", "armor": 4, "price": 35, "level_req": 1, "desc": "Blocks an extra zone."},
    "iron_shield": {"id": "iron_shield", "name": "Iron Shield", "type": "shield", "rarity": "uncommon", "armor": 8, "price": 250, "level_req": 5, "desc": "Heavy iron shield."},
    "health_potion": {"id": "health_potion", "name": "Health Potion", "type": "consumable", "rarity": "common", "heal": 30, "price": 25, "level_req": 1, "desc": "Restores 30 HP."},
    "greater_health_potion": {"id": "greater_health_potion", "name": "Greater Health Potion", "type": "consumable", "rarity": "uncommon", "heal": 75, "price": 80, "level_req": 4, "desc": "Restores 75 HP."},
    "combat_scroll": {"id": "combat_scroll", "name": "Scroll of Fury", "type": "consumable", "rarity": "rare", "heal": 0, "temp_buff": {"strength": 3}, "price": 150, "level_req": 3, "desc": "+3 Strength for one fight."},
}

SHOP_ITEMS = [
    "wooden_club", "rusty_sword", "iron_axe", "steel_blade", "shadow_dagger", "flame_sword",
    "leather_cap", "iron_helm", "steel_helm",
    "leather_vest", "chainmail", "plate_armor",
    "leather_boots", "iron_greaves", "steel_greaves",
    "wooden_shield", "iron_shield",
    "health_potion", "greater_health_potion", "combat_scroll",
]

LOCATIONS = {
    "central_square": {
        "id": "central_square", "name": "Central Square",
        "desc": "The heart of the city. Fighters gather here, boasting of victories and nursing wounds. The State Shop stands to the north, and the Arena gates loom to the east.",
        "connections": ["arena", "state_shop", "tavern", "trade_street", "healers_hut"],
        "npcs": [("Old Guard Petrov", 10)],
        "can_fight": False,
    },
    "arena": {
        "id": "arena", "name": "Arena",
        "desc": "The blood-stained sand of the Arena. Challengers pace the edges, eyeing each other. This is where fighters prove their worth.",
        "connections": ["central_square"],
        "npcs": [("Arena Master", 15)],
        "can_fight": True,
        "enemies": ["thug", "brawler", "pit_fighter", "veteran", "champion"],
    },
    "state_shop": {
        "id": "state_shop", "name": "State Shop",
        "desc": "Rows of weapons and armor line the walls. The shopkeeper sizes you up. \"Looking to survive? You'll need proper gear.\"",
        "connections": ["central_square"],
        "npcs": [("Shopkeeper Vasily", 8)],
        "can_fight": False,
        "shop": True,
    },
    "tavern": {
        "id": "tavern", "name": "Tavern",
        "desc": "Cheap ale and sweat fill the dimly lit room. Scarred fighters share war stories. A notice board lists bounties.",
        "connections": ["central_square", "back_alley"],
        "npcs": [("Barkeeper Olga", 6), ("Mysterious Stranger", None)],
        "can_fight": False,
    },
    "trade_street": {
        "id": "trade_street", "name": "Trade Street",
        "desc": "Merchants hawk their wares from cramped stalls. The Treasury building stands at the far end.",
        "connections": ["central_square"],
        "npcs": [("Merchant Dmitri", 7)],
        "can_fight": False,
    },
    "back_alley": {
        "id": "back_alley", "name": "Back Alley",
        "desc": "Dark and narrow. Shadows move in the corners. This is where the desperate and the dangerous lurk.",
        "connections": ["tavern"],
        "npcs": [],
        "can_fight": True,
        "enemies": ["rat", "thug", "alley_rat", "knife_thief"],
    },
    "healers_hut": {
        "id": "healers_hut", "name": "Healer's Hut",
        "desc": "Bundles of herbs hang from the ceiling. The old healer can mend your wounds - for a price. At level 8 she can also awaken your combat potential.",
        "connections": ["central_square"],
        "npcs": [("Healer Yelena", 12)],
        "can_fight": False,
        "healer": True,
    },
}

ENEMIES = {
    "rat": {"name": "Giant Rat", "level": 1, "stats": {"strength": 2, "agility": 3, "intuition": 1, "endurance": 2}, "xp": 15, "gold": [3, 8], "loot": [("health_potion", 0.2)]},
    "alley_rat": {"name": "Sewer Rat", "level": 2, "stats": {"strength": 3, "agility": 4, "intuition": 2, "endurance": 3}, "xp": 25, "gold": [5, 12], "loot": [("health_potion", 0.25)]},
    "thug": {"name": "Street Thug", "level": 2, "stats": {"strength": 4, "agility": 3, "intuition": 2, "endurance": 4}, "xp": 30, "gold": [8, 20], "loot": [("wooden_club", 0.15), ("leather_cap", 0.1)]},
    "knife_thief": {"name": "Knife Thief", "level": 3, "stats": {"strength": 3, "agility": 6, "intuition": 3, "endurance": 3}, "xp": 40, "gold": [10, 25], "loot": [("health_potion", 0.3), ("leather_boots", 0.12)]},
    "brawler": {"name": "Arena Brawler", "level": 3, "stats": {"strength": 5, "agility": 4, "intuition": 3, "endurance": 5}, "xp": 45, "gold": [12, 30], "loot": [("rusty_sword", 0.1), ("leather_vest", 0.08)]},
    "pit_fighter": {"name": "Pit Fighter", "level": 5, "stats": {"strength": 7, "agility": 5, "intuition": 4, "endurance": 7}, "xp": 80, "gold": [20, 50], "loot": [("iron_axe", 0.1), ("chainmail", 0.06)]},
    "veteran": {"name": "Arena Veteran", "level": 7, "stats": {"strength": 9, "agility": 7, "intuition": 6, "endurance": 9}, "xp": 150, "gold": [40, 90], "loot": [("steel_blade", 0.08), ("iron_helm", 0.06)]},
    "champion": {"name": "Arena Champion", "level": 10, "stats": {"strength": 13, "agility": 10, "intuition": 9, "endurance": 13}, "xp": 300, "gold": [80, 180], "loot": [("flame_sword", 0.05), ("plate_armor", 0.04)]},
}

QUESTS_DB = {
    "first_blood": {"id": "first_blood", "name": "First Blood", "desc": "Defeat any opponent in combat.", "type": "kill_any", "count": 1, "rewards": {"xp": 30, "gold": 20}, "level_req": 1},
    "rat_problem": {"id": "rat_problem", "name": "Rat Problem", "desc": "Clear out 3 Giant Rats from the Back Alley.", "type": "kill", "target": "Giant Rat", "count": 3, "rewards": {"xp": 50, "gold": 30, "item": "leather_boots"}, "level_req": 1},
    "arena_initiation": {"id": "arena_initiation", "name": "Arena Initiation", "desc": "Win 5 fights to earn the respect of the fighters.", "type": "win", "count": 5, "rewards": {"xp": 120, "gold": 60}, "level_req": 2},
    "thug_life": {"id": "thug_life", "name": "Cleaning the Streets", "desc": "Defeat 5 Street Thugs.", "type": "kill", "target": "Street Thug", "count": 5, "rewards": {"xp": 100, "gold": 80, "item": "iron_axe"}, "level_req": 2},
    "veteran_challenge": {"id": "veteran_challenge", "name": "Veteran's Challenge", "desc": "Defeat an Arena Veteran.", "type": "kill", "target": "Arena Veteran", "count": 1, "rewards": {"xp": 250, "gold": 150, "item": "steel_blade"}, "level_req": 5},
    "champion_slayer": {"id": "champion_slayer", "name": "Champion Slayer", "desc": "Defeat the Arena Champion. Become a legend.", "type": "kill", "target": "Arena Champion", "count": 1, "rewards": {"xp": 500, "gold": 300, "item": "doombringer"}, "level_req": 8},
    "gear_up": {"id": "gear_up", "name": "Gear Up", "desc": "Buy your first weapon from the State Shop.", "type": "buy_weapon", "count": 1, "rewards": {"xp": 20, "gold": 10}, "level_req": 1},
    "healer_visit": {"id": "healer_visit", "name": "Visit the Healer", "desc": "Visit the Healer's Hut.", "type": "visit", "target": "healers_hut", "count": 1, "rewards": {"xp": 15, "gold": 5, "item": "health_potion"}, "level_req": 1},
}

SIM_PLAYERS = [
    ("DarkSlayer", 5, "arena"), ("IronFist42", 3, "arena"), ("ShadowBlade", 8, "arena"),
    ("NoviceKnight", 1, "central_square"), ("BladeMaster", 12, "arena"),
    ("QuietDeath", 6, "back_alley"), ("AxeGrinder", 4, "tavern"),
    ("HolyPaladin", 9, "central_square"), ("ThiefLord", 7, "back_alley"),
    ("BerserkerX", 11, "arena"), ("MysticWolf", 5, "tavern"), ("IcyVengeance", 6, "trade_street"),
]

SIM_CHAT = [
    ("DarkSlayer", "Anyone want to duel? Level 5+"),
    ("IronFist42", "Just got destroyed by the Pit Fighter..."),
    ("BladeMaster", "The Champion is tough but beatable. Block head."),
    ("AxeGrinder", "Selling Iron Axe, barely used. 100 teeth."),
    ("NoviceKnight", "How do I get to the Arena?"),
    ("HolyPaladin", "Healer can fix you up at her hut."),
    ("QuietDeath", "Back Alley rats drop potions sometimes."),
    ("ShadowBlade", "Crit Fighter class is OP, change my mind."),
    ("BerserkerX", "GG to whoever just fought me, close one."),
    ("ThiefLord", "Watch your pockets in the Back Alley..."),
]


# ============================================================
# GAME LOGIC HELPERS
# ============================================================

def get_player():
    return session.get("player")


def save_player(player):
    session["player"] = player
    session.modified = True


def calc_max_hp(player):
    total_end = player["base_stats"]["endurance"] + player["bonus_stats"].get("endurance", 0)
    return 50 + total_end * 12 + player["level"] * 8


def get_total_stats(player):
    ts = {}
    for s in ["strength", "agility", "intuition", "endurance"]:
        ts[s] = player["base_stats"][s] + player["bonus_stats"].get(s, 0)
    return ts


def get_weapon_damage(player):
    wep = player["equipment"].get("weapon")
    if wep and wep in ITEMS_DB:
        return ITEMS_DB[wep]["damage"]
    return [1, 4]


def get_total_armor(player):
    armor = 0
    for slot, item_id in player["equipment"].items():
        if item_id and item_id in ITEMS_DB and "armor" in ITEMS_DB[item_id]:
            armor += ITEMS_DB[item_id]["armor"]
    return armor


def get_block_count(player):
    count = 2
    if player["equipment"].get("shield"):
        count = 3
    if player.get("class_id") == "tank":
        count = 3
    return min(count, 3)


def calc_damage(attacker_stats, weapon_dmg, defender_armor):
    base = weapon_dmg[0] + random.random() * (weapon_dmg[1] - weapon_dmg[0])
    str_bonus = attacker_stats["strength"] * 0.8
    raw = base + str_bonus
    reduction = defender_armor * 0.6
    return max(1, round(raw - reduction))


def is_critical(intuition):
    chance = 0.05 + intuition * 0.02
    return random.random() < chance


def is_dodge(attacker_agi, defender_agi):
    chance = max(0, (defender_agi - attacker_agi) * 0.03 + 0.05)
    return random.random() < min(chance, 0.4)


def resolve_attack(atk_stats, weapon_dmg, atk_zone, def_blocks, def_stats, def_armor):
    result = {"damage": 0, "blocked": False, "crit": False, "dodged": False}
    if is_dodge(atk_stats["agility"], def_stats["agility"]):
        result["dodged"] = True
        return result
    blocked = atk_zone in def_blocks
    crit = is_critical(atk_stats["intuition"])
    dmg = calc_damage(atk_stats, weapon_dmg, def_armor)
    if blocked and not crit:
        dmg = max(1, round(dmg * (0.3 + random.random() * 0.2)))
        result["blocked"] = True
    elif blocked and crit:
        result["crit"] = True
    elif not blocked and crit:
        dmg = round(dmg * 2)
        result["crit"] = True
    result["damage"] = dmg
    return result


def enemy_choose_attack():
    return random.choice(BODY_ZONES)


def enemy_choose_blocks():
    start = random.randint(0, len(BODY_ZONES) - 1)
    blocks = [BODY_ZONES[start]]
    if start > 0 and len(blocks) < 2:
        blocks.append(BODY_ZONES[start - 1])
    if start < len(BODY_ZONES) - 1 and len(blocks) < 2:
        blocks.append(BODY_ZONES[start + 1])
    return blocks


def get_enemy_weapon_dmg(enemy):
    lvl = enemy["level"]
    return [2 + lvl, 5 + lvl * 2]


def get_enemy_armor(enemy):
    return int(enemy["level"] * 1.5)


def add_xp(player, amount):
    player["xp"] += amount
    leveled = False
    while player["xp"] >= player["xp_to_next"] and player["level"] < len(XP_TABLE) - 1:
        player["xp"] -= player["xp_to_next"]
        player["level"] += 1
        player["free_points"] += 2
        player["base_stats"]["endurance"] += 1
        player["teeth"] += player["level"] * 10
        if player["level"] < len(XP_TABLE):
            player["xp_to_next"] = XP_TABLE[player["level"]]
        else:
            player["xp_to_next"] = 999999
        player["max_hp"] = calc_max_hp(player)
        player["hp"] = player["max_hp"]
        leveled = True
    return leveled


def recalc_bonus_stats(player):
    player["bonus_stats"] = {"strength": 0, "agility": 0, "intuition": 0, "endurance": 0}
    cls_id = player.get("class_id")
    if cls_id and cls_id in CLASSES:
        for stat, val in CLASSES[cls_id]["bonuses"].items():
            player["bonus_stats"][stat] = player["bonus_stats"].get(stat, 0) + val
    player["max_hp"] = calc_max_hp(player)
    if player["hp"] > player["max_hp"]:
        player["hp"] = player["max_hp"]


def check_quest_progress(player, event_type, detail=None):
    quests = player.get("quests", {})
    messages = []
    for qid, state in quests.items():
        if state["done"] or state["turned_in"]:
            continue
        q = QUESTS_DB.get(qid)
        if not q:
            continue
        if player["level"] < q["level_req"]:
            continue
        match = False
        if event_type == "kill_any" and q["type"] in ("kill_any", "win"):
            match = True
        elif event_type == "kill" and q["type"] == "kill" and q.get("target") == detail:
            match = True
        elif event_type == "kill" and q["type"] == "kill_any":
            match = True
        elif event_type == "win" and q["type"] == "win":
            match = True
        elif event_type == "buy_weapon" and q["type"] == "buy_weapon":
            match = True
        elif event_type == "visit" and q["type"] == "visit" and q.get("target") == detail:
            match = True
        if match:
            state["progress"] = min(state["progress"] + 1, q["count"])
            if state["progress"] >= q["count"]:
                state["done"] = True
                messages.append(f"Quest completed: {q['name']}!")
    return messages


def get_sim_players_at(location_id):
    return [(n, l) for n, l, loc in SIM_PLAYERS if loc == location_id]


def get_random_chat():
    msgs = random.sample(SIM_CHAT, min(3, len(SIM_CHAT)))
    return msgs


# ============================================================
# ROUTES
# ============================================================

@app.route("/")
def index():
    player = get_player()
    if player:
        return redirect(url_for("game"))
    return render_template("create.html")


@app.route("/create", methods=["POST"])
def create_character():
    name = request.form.get("name", "").strip()
    if not name or len(name) > 20:
        return render_template("create.html", error="Name must be 1-20 characters.")

    strength = int(request.form.get("strength", 3))
    agility = int(request.form.get("agility", 3))
    intuition = int(request.form.get("intuition", 3))
    endurance = int(request.form.get("endurance", 3))

    total = strength + agility + intuition + endurance
    if total != 15 or min(strength, agility, intuition, endurance) < 1:
        return render_template("create.html", error="Invalid stat allocation. You have 15 total points (min 1 each).")

    player = {
        "name": name,
        "level": 1,
        "xp": 0,
        "xp_to_next": XP_TABLE[1],
        "class_id": None,
        "class_name": None,
        "base_stats": {"strength": strength, "agility": agility, "intuition": intuition, "endurance": endurance},
        "bonus_stats": {"strength": 0, "agility": 0, "intuition": 0, "endurance": 0},
        "max_hp": 0,
        "hp": 0,
        "teeth": 50,
        "equipment": {"weapon": None, "armor_head": None, "armor_chest": None, "armor_legs": None, "shield": None},
        "inventory": [],
        "free_points": 0,
        "location": "central_square",
        "combat_wins": 0,
        "total_kills": 0,
        "quests": {},
    }
    player["max_hp"] = calc_max_hp(player)
    player["hp"] = player["max_hp"]

    # Init quests
    for qid in QUESTS_DB:
        player["quests"][qid] = {"progress": 0, "done": False, "turned_in": False}

    # Starter items
    player["inventory"].append({"item_id": "health_potion", "uid": str(uuid.uuid4())[:8]})
    player["inventory"].append({"item_id": "health_potion", "uid": str(uuid.uuid4())[:8]})

    save_player(player)
    return redirect(url_for("game"))


@app.route("/game")
def game():
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    loc = LOCATIONS[player["location"]]
    connections = [(cid, LOCATIONS[cid]["name"]) for cid in loc["connections"]]
    sim_players = get_sim_players_at(player["location"])
    chat = get_random_chat()
    total_stats = get_total_stats(player)
    flash_msgs = session.pop("flash_msgs", [])

    return render_template("game.html",
        player=player, loc=loc, connections=connections,
        sim_players=sim_players, chat=chat, total_stats=total_stats,
        items_db=ITEMS_DB, flash_msgs=flash_msgs, ZONE_LABELS=ZONE_LABELS)


@app.route("/move/<location_id>")
def move(location_id):
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    if location_id not in LOCATIONS:
        return redirect(url_for("game"))

    current_loc = LOCATIONS[player["location"]]
    if location_id not in current_loc["connections"]:
        return redirect(url_for("game"))

    player["location"] = location_id
    msgs = check_quest_progress(player, "visit", location_id)
    if msgs:
        session["flash_msgs"] = msgs
    save_player(player)
    return redirect(url_for("game"))


@app.route("/fight")
def fight_select():
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    loc = LOCATIONS[player["location"]]
    if not loc.get("can_fight"):
        return redirect(url_for("game"))

    enemies = []
    for eid in loc.get("enemies", []):
        e = ENEMIES[eid]
        enemies.append({"id": eid, "name": e["name"], "level": e["level"]})

    total_stats = get_total_stats(player)
    return render_template("fight_select.html", player=player, enemies=enemies,
        loc=loc, total_stats=total_stats, items_db=ITEMS_DB)


@app.route("/fight/start/<enemy_id>")
def fight_start(enemy_id):
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    if enemy_id not in ENEMIES:
        return redirect(url_for("game"))

    template = ENEMIES[enemy_id]
    enemy_stats = dict(template["stats"])
    enemy_max_hp = 50 + enemy_stats["endurance"] * 12 + template["level"] * 8

    combat = {
        "enemy_id": enemy_id,
        "enemy_name": template["name"],
        "enemy_level": template["level"],
        "enemy_stats": enemy_stats,
        "enemy_hp": enemy_max_hp,
        "enemy_max_hp": enemy_max_hp,
        "round": 0,
        "log": [f"--- Combat begins: {player['name']} vs {template['name']} (Lv.{template['level']}) ---"],
        "result": None,
    }
    session["combat"] = combat
    save_player(player)
    return redirect(url_for("combat"))


@app.route("/combat")
def combat():
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    combat_data = session.get("combat")
    if not combat_data:
        return redirect(url_for("game"))

    total_stats = get_total_stats(player)
    block_count = get_block_count(player)

    # Get consumables from inventory
    consumables = [inv for inv in player["inventory"] if ITEMS_DB.get(inv["item_id"], {}).get("type") == "consumable"]

    return render_template("combat.html",
        player=player, combat=combat_data, zones=BODY_ZONES,
        zone_labels=ZONE_LABELS, total_stats=total_stats,
        block_count=block_count, items_db=ITEMS_DB, consumables=consumables)


@app.route("/combat/action", methods=["POST"])
def combat_action():
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    combat_data = session.get("combat")
    if not combat_data or combat_data["result"]:
        return redirect(url_for("game"))

    attack_zone = request.form.get("attack")
    block_zones = request.form.getlist("blocks")

    block_count = get_block_count(player)

    if attack_zone not in BODY_ZONES:
        session["flash_msgs"] = ["Select an attack zone."]
        return redirect(url_for("combat"))
    if len(block_zones) != block_count:
        session["flash_msgs"] = [f"Select exactly {block_count} block zone(s)."]
        return redirect(url_for("combat"))
    for bz in block_zones:
        if bz not in BODY_ZONES:
            session["flash_msgs"] = ["Invalid block zone."]
            return redirect(url_for("combat"))

    combat_data["round"] += 1
    rnd = combat_data["round"]

    player_stats = get_total_stats(player)
    p_weapon = get_weapon_damage(player)
    p_armor = get_total_armor(player)

    e_stats = combat_data["enemy_stats"]
    e_weapon = get_enemy_weapon_dmg({"level": combat_data["enemy_level"]})
    e_armor = get_enemy_armor({"level": combat_data["enemy_level"]})

    enemy_attack = enemy_choose_attack()
    enemy_blocks = enemy_choose_blocks()

    # Resolve
    p_result = resolve_attack(player_stats, p_weapon, attack_zone, enemy_blocks, e_stats, e_armor)
    e_result = resolve_attack(e_stats, e_weapon, enemy_attack, block_zones, player_stats, p_armor)

    log = [f"--- Round {rnd} ---"]

    # Player attack log
    zl = ZONE_LABELS[attack_zone]
    if p_result["dodged"]:
        log.append(f"You strike at {zl} -- {combat_data['enemy_name']} dodges!")
    elif p_result["crit"]:
        log.append(f"CRITICAL! You strike at {zl} -- {p_result['damage']} damage!")
    elif p_result["blocked"]:
        log.append(f"You strike at {zl} (blocked) -- {p_result['damage']} damage")
    else:
        log.append(f"You strike at {zl} -- {p_result['damage']} damage")

    # Enemy attack log
    ezl = ZONE_LABELS[enemy_attack]
    if e_result["dodged"]:
        log.append(f"{combat_data['enemy_name']} strikes at {ezl} -- You dodge!")
    elif e_result["crit"]:
        log.append(f"{combat_data['enemy_name']} CRITS at {ezl} -- {e_result['damage']} damage to you!")
    elif e_result["blocked"]:
        log.append(f"{combat_data['enemy_name']} strikes at {ezl} (blocked) -- {e_result['damage']} damage to you")
    else:
        log.append(f"{combat_data['enemy_name']} strikes at {ezl} -- {e_result['damage']} damage to you")

    combat_data["enemy_hp"] = max(0, combat_data["enemy_hp"] - p_result["damage"])
    player["hp"] = max(0, player["hp"] - e_result["damage"])

    log.append(f"HP: You {player['hp']}/{player['max_hp']} | {combat_data['enemy_name']} {combat_data['enemy_hp']}/{combat_data['enemy_max_hp']}")

    combat_data["log"].extend(log)

    # Check end
    if combat_data["enemy_hp"] <= 0:
        combat_data["result"] = "victory"
    elif player["hp"] <= 0:
        combat_data["result"] = "defeat"

    session["combat"] = combat_data
    save_player(player)
    return redirect(url_for("combat"))


@app.route("/combat/use_item/<uid>")
def combat_use_item(uid):
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    combat_data = session.get("combat")
    if not combat_data or combat_data["result"]:
        return redirect(url_for("combat"))

    inv_item = next((i for i in player["inventory"] if i["uid"] == uid), None)
    if not inv_item:
        return redirect(url_for("combat"))

    item = ITEMS_DB.get(inv_item["item_id"])
    if not item or item["type"] != "consumable":
        return redirect(url_for("combat"))

    if item.get("heal"):
        heal = min(item["heal"], player["max_hp"] - player["hp"])
        player["hp"] += heal
        combat_data["log"].append(f"You use {item['name']} -- healed {heal} HP")

    player["inventory"] = [i for i in player["inventory"] if i["uid"] != uid]
    session["combat"] = combat_data
    save_player(player)
    return redirect(url_for("combat"))


@app.route("/combat/end")
def combat_end():
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    combat_data = session.get("combat")
    if not combat_data:
        return redirect(url_for("game"))

    flash_msgs = []

    if combat_data["result"] == "victory":
        template = ENEMIES[combat_data["enemy_id"]]
        gold = random.randint(template["gold"][0], template["gold"][1])
        xp = template["xp"]

        player["teeth"] += gold
        leveled = add_xp(player, xp)
        player["combat_wins"] += 1
        player["total_kills"] += 1

        flash_msgs.append(f"Victory! +{xp} XP, +{gold} teeth")
        if leveled:
            flash_msgs.append(f"LEVEL UP! You are now level {player['level']}!")

        # Loot
        for item_id, chance in template.get("loot", []):
            if random.random() < chance:
                player["inventory"].append({"item_id": item_id, "uid": str(uuid.uuid4())[:8]})
                flash_msgs.append(f"Loot: {ITEMS_DB[item_id]['name']}")

        # Quest progress
        enemy_name = template["name"]
        qmsgs = check_quest_progress(player, "kill", enemy_name)
        qmsgs += check_quest_progress(player, "kill_any")
        qmsgs += check_quest_progress(player, "win")
        flash_msgs.extend(qmsgs)

    elif combat_data["result"] == "defeat":
        # Lose 10% gold on defeat, heal to 30% HP
        lost = player["teeth"] // 10
        player["teeth"] -= lost
        player["hp"] = max(1, player["max_hp"] // 3)
        flash_msgs.append(f"Defeat... Lost {lost} teeth. You limp away with {player['hp']} HP.")

    session.pop("combat", None)
    session["flash_msgs"] = flash_msgs
    save_player(player)
    return redirect(url_for("game"))


@app.route("/shop")
def shop():
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    loc = LOCATIONS[player["location"]]
    if not loc.get("shop"):
        return redirect(url_for("game"))

    items = []
    for item_id in SHOP_ITEMS:
        item = dict(ITEMS_DB[item_id])
        item["can_buy"] = player["teeth"] >= item["price"] and player["level"] >= item["level_req"]
        items.append(item)

    total_stats = get_total_stats(player)
    flash_msgs = session.pop("flash_msgs", [])
    return render_template("shop.html", player=player, items=items,
        total_stats=total_stats, items_db=ITEMS_DB, flash_msgs=flash_msgs)


@app.route("/shop/buy/<item_id>")
def shop_buy(item_id):
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    if item_id not in ITEMS_DB:
        return redirect(url_for("shop"))

    item = ITEMS_DB[item_id]
    if player["teeth"] < item["price"]:
        session["flash_msgs"] = ["Not enough teeth!"]
        return redirect(url_for("shop"))
    if player["level"] < item["level_req"]:
        session["flash_msgs"] = [f"Requires level {item['level_req']}."]
        return redirect(url_for("shop"))

    player["teeth"] -= item["price"]
    player["inventory"].append({"item_id": item_id, "uid": str(uuid.uuid4())[:8]})

    if item["type"] == "weapon":
        check_quest_progress(player, "buy_weapon")

    session["flash_msgs"] = [f"Bought {item['name']} for {item['price']} teeth."]
    save_player(player)
    return redirect(url_for("shop"))


@app.route("/character")
def character():
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    total_stats = get_total_stats(player)
    armor = get_total_armor(player)
    weapon_dmg = get_weapon_damage(player)
    flash_msgs = session.pop("flash_msgs", [])

    return render_template("character.html", player=player, total_stats=total_stats,
        armor=armor, weapon_dmg=weapon_dmg, items_db=ITEMS_DB,
        classes=CLASSES, flash_msgs=flash_msgs)


@app.route("/character/add_stat/<stat>")
def add_stat(stat):
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    if stat not in ("strength", "agility", "intuition", "endurance"):
        return redirect(url_for("character"))
    if player["free_points"] <= 0:
        return redirect(url_for("character"))

    player["free_points"] -= 1
    player["base_stats"][stat] += 1
    recalc_bonus_stats(player)
    save_player(player)
    return redirect(url_for("character"))


@app.route("/inventory")
def inventory():
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    inv_items = []
    for inv in player["inventory"]:
        item = ITEMS_DB.get(inv["item_id"])
        if item:
            inv_items.append({"uid": inv["uid"], **item})

    total_stats = get_total_stats(player)
    flash_msgs = session.pop("flash_msgs", [])
    return render_template("inventory.html", player=player, inv_items=inv_items,
        total_stats=total_stats, items_db=ITEMS_DB, flash_msgs=flash_msgs)


@app.route("/inventory/equip/<uid>")
def equip_item(uid):
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    inv_item = next((i for i in player["inventory"] if i["uid"] == uid), None)
    if not inv_item:
        return redirect(url_for("inventory"))

    item = ITEMS_DB.get(inv_item["item_id"])
    if not item:
        return redirect(url_for("inventory"))

    if player["level"] < item.get("level_req", 1):
        session["flash_msgs"] = [f"Requires level {item['level_req']}."]
        return redirect(url_for("inventory"))

    slot = item["type"]
    if slot not in ("weapon", "armor_head", "armor_chest", "armor_legs", "shield"):
        return redirect(url_for("inventory"))

    # Unequip current
    if player["equipment"][slot]:
        player["inventory"].append({"item_id": player["equipment"][slot], "uid": str(uuid.uuid4())[:8]})

    player["equipment"][slot] = inv_item["item_id"]
    player["inventory"] = [i for i in player["inventory"] if i["uid"] != uid]
    recalc_bonus_stats(player)
    session["flash_msgs"] = [f"Equipped {item['name']}."]
    save_player(player)
    return redirect(url_for("inventory"))


@app.route("/inventory/unequip/<slot>")
def unequip_item(slot):
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    if slot not in player["equipment"]:
        return redirect(url_for("inventory"))
    if not player["equipment"][slot]:
        return redirect(url_for("inventory"))

    item_id = player["equipment"][slot]
    player["inventory"].append({"item_id": item_id, "uid": str(uuid.uuid4())[:8]})
    player["equipment"][slot] = None
    recalc_bonus_stats(player)
    session["flash_msgs"] = [f"Unequipped {ITEMS_DB[item_id]['name']}."]
    save_player(player)
    return redirect(url_for("inventory"))


@app.route("/inventory/use/<uid>")
def use_item(uid):
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    inv_item = next((i for i in player["inventory"] if i["uid"] == uid), None)
    if not inv_item:
        return redirect(url_for("inventory"))

    item = ITEMS_DB.get(inv_item["item_id"])
    if not item or item["type"] != "consumable":
        return redirect(url_for("inventory"))

    if item.get("heal"):
        heal = min(item["heal"], player["max_hp"] - player["hp"])
        player["hp"] += heal
        session["flash_msgs"] = [f"Used {item['name']}: healed {heal} HP."]

    player["inventory"] = [i for i in player["inventory"] if i["uid"] != uid]
    save_player(player)
    return redirect(url_for("inventory"))


@app.route("/quests")
def quests():
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    quest_list = []
    for qid, state in player["quests"].items():
        q = QUESTS_DB.get(qid)
        if not q:
            continue
        if player["level"] < q["level_req"]:
            continue
        quest_list.append({
            "id": qid,
            "name": q["name"],
            "desc": q["desc"],
            "progress": state["progress"],
            "count": q["count"],
            "done": state["done"],
            "turned_in": state["turned_in"],
            "rewards": q["rewards"],
        })

    total_stats = get_total_stats(player)
    flash_msgs = session.pop("flash_msgs", [])
    return render_template("quests.html", player=player, quest_list=quest_list,
        total_stats=total_stats, items_db=ITEMS_DB, flash_msgs=flash_msgs)


@app.route("/quests/turn_in/<quest_id>")
def turn_in_quest(quest_id):
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    state = player["quests"].get(quest_id)
    if not state or not state["done"] or state["turned_in"]:
        return redirect(url_for("quests"))

    q = QUESTS_DB[quest_id]
    state["turned_in"] = True
    msgs = []

    if q["rewards"].get("xp"):
        leveled = add_xp(player, q["rewards"]["xp"])
        msgs.append(f"+{q['rewards']['xp']} XP")
        if leveled:
            msgs.append(f"LEVEL UP! Now level {player['level']}!")
    if q["rewards"].get("gold"):
        player["teeth"] += q["rewards"]["gold"]
        msgs.append(f"+{q['rewards']['gold']} teeth")
    if q["rewards"].get("item"):
        player["inventory"].append({"item_id": q["rewards"]["item"], "uid": str(uuid.uuid4())[:8]})
        msgs.append(f"Received: {ITEMS_DB[q['rewards']['item']]['name']}")

    session["flash_msgs"] = msgs
    save_player(player)
    return redirect(url_for("quests"))


@app.route("/heal")
def heal():
    player = get_player()
    if not player:
        return redirect(url_for("index"))

    if player["hp"] >= player["max_hp"]:
        session["flash_msgs"] = ["You are already at full health."]
        save_player(player)
        return redirect(url_for("game"))

    cost = max(1, math.ceil((player["max_hp"] - player["hp"]) * 0.3))
    if player["teeth"] < cost:
        session["flash_msgs"] = [f"Not enough teeth. Healing costs {cost} teeth."]
        save_player(player)
        return redirect(url_for("game"))

    healed = player["max_hp"] - player["hp"]
    player["teeth"] -= cost
    player["hp"] = player["max_hp"]
    session["flash_msgs"] = [f"Healed {healed} HP for {cost} teeth."]
    save_player(player)
    return redirect(url_for("game"))


@app.route("/class_select")
def class_select():
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    if player["level"] < 8:
        session["flash_msgs"] = ["You must be level 8 to choose a class."]
        return redirect(url_for("game"))

    total_stats = get_total_stats(player)
    return render_template("class_select.html", player=player,
        classes=CLASSES, total_stats=total_stats, items_db=ITEMS_DB)


@app.route("/class_select/<class_id>")
def select_class(class_id):
    player = get_player()
    if not player:
        return redirect(url_for("index"))
    if class_id not in CLASSES:
        return redirect(url_for("class_select"))
    if player["level"] < 8:
        return redirect(url_for("game"))

    player["class_id"] = class_id
    player["class_name"] = CLASSES[class_id]["name"]
    recalc_bonus_stats(player)
    player["hp"] = player["max_hp"]
    session["flash_msgs"] = [f"You are now a {CLASSES[class_id]['name']}!"]
    save_player(player)
    return redirect(url_for("character"))


@app.route("/reset")
def reset():
    session.clear()
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
