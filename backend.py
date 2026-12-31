import os
import json
import time
import re
import requests
from PIL import Image

SETS_DIR = "mtg_sets_json"
IMAGE_DIR = "card_images"

def load_all_sets():
    """
    Reads all .json files from mtg_sets_json/ into memory.
    Extracts all card printings along with their set code and set name.
    Handles split cards and normal cards cleanly.
    Returns a tuple: (cards_list, sets_dict)
    """
    cards = []
    sets_dict = {}

    if not os.path.exists(SETS_DIR):
        os.makedirs(SETS_DIR, exist_ok=True)
        return cards, sets_dict

    for filename in sorted(os.listdir(SETS_DIR)):
        if not filename.endswith(".json"):
            continue
        filepath = os.path.join(SETS_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"Error loading {filename}: {e}")
            continue

        set_data = data.get("data", {})
        code = set_data.get("code", "")
        set_name = set_data.get("name", "")
        if code:
            sets_dict[code] = set_name

        raw_cards = set_data.get("cards", [])
        split_map = {}

        for c in raw_cards:
            layout = c.get("layout", "normal")
            name = c.get("name", "")
            side = c.get("side")
            scryfall_id = c.get("identifiers", {}).get("scryfallId")

            foreign_data = c.get("foreignData", [])
            all_names = {name}
            all_texts = {c.get("text", "")}
            all_types = {c.get("type", "")}
            if c.get("faceName"):
                all_names.add(c.get("faceName"))
            for fd in foreign_data:
                if fd.get("name"):
                    all_names.add(fd.get("name"))
                if fd.get("text"):
                    all_texts.add(fd.get("text"))
                if fd.get("type"):
                    all_types.add(fd.get("type"))

            if layout == "split" and side:
                key = (code, name, scryfall_id)
                if key not in split_map:
                    split_map[key] = []
                split_map[key].append(c)
            else:
                cards.append({
                    "name": name,
                    "faceName": c.get("faceName"),
                    "setCode": code,
                    "setName": set_name,
                    "manaCost": c.get("manaCost", ""),
                    "manaValue": float(c.get("manaValue", 0.0) or 0.0),
                    "colors": c.get("colors", []),
                    "type": c.get("type", ""),
                    "text": c.get("text", ""),
                    "rarity": c.get("rarity", "common").lower(),
                    "scryfallId": scryfall_id,
                    "number": c.get("number", ""),
                    "layout": layout,
                    "search_names": [n.lower() for n in all_names],
                    "search_texts": [t.lower() for t in all_texts if t],
                    "search_types": [tp.lower() for tp in all_types if tp],
                })

        for (code, name, scryfall_id), faces in split_map.items():
            faces.sort(key=lambda x: x.get("side", "a"))
            f_a = faces[0]
            mana_costs = [f.get("manaCost", "") for f in faces if f.get("manaCost")]
            combined_cost = " // ".join(mana_costs)
            all_colors = []
            for f in faces:
                for col in f.get("colors", []):
                    if col not in all_colors:
                        all_colors.append(col)
            types = [f.get("type", "") for f in faces if f.get("type")]
            combined_type = " // ".join(types) if len(set(types)) > 1 else (types[0] if types else "")
            texts = [f.get("text", "") for f in faces if f.get("text")]
            combined_text = "\n//\n".join(texts)

            split_names = {name}
            split_texts = {combined_text}
            split_types = {combined_type}
            if f_a.get("faceName"):
                split_names.add(f_a.get("faceName"))
            for f in faces:
                for fd in f.get("foreignData", []):
                    if fd.get("name"):
                        split_names.add(fd.get("name"))
                    if fd.get("text"):
                        split_texts.add(fd.get("text"))
                    if fd.get("type"):
                        split_types.add(fd.get("type"))

            cards.append({
                "name": name,
                "faceName": f_a.get("faceName"),
                "setCode": code,
                "setName": set_name,
                "manaCost": combined_cost,
                "manaValue": float(f_a.get("manaValue", 0.0) or 0.0),
                "colors": all_colors,
                "type": combined_type,
                "text": combined_text,
                "rarity": f_a.get("rarity", "common").lower(),
                "scryfallId": scryfall_id,
                "number": f_a.get("number", ""),
                "layout": "split",
                "search_names": [n.lower() for n in split_names],
                "search_texts": [t.lower() for t in split_texts if t],
                "search_types": [tp.lower() for tp in split_types if tp],
            })

    return cards, sets_dict

def filter_cards(
    cards_list,
    sets=None,
    rarities=None,
    colors=None,
    color_match_type="Contains",
    card_type=None,
    mana_value_range=(0, 20),
    search_query=None,
    selected_card_names=None,
    unique_only=False
):
    """
    Filter cards based on multiple criteria:
    - Set(s)
    - Rarity (multiselect)
    - Colors (W, U, B, R, G, Colorless - Exact match vs Contains)
    - Card Type (text search)
    - Mana Value (min/max slider)
    - Card Name / Oracle Text search
    - Specific Card Names multiselector
    - Unique cards only vs All printings toggle
    """
    filtered = []

    selected_sets = set(sets) if sets else None
    selected_rarities = set(r.lower() for r in rarities) if rarities and "all" not in [r.lower() for r in rarities] else None

    wants_colorless = False
    selected_color_letters = set()
    if colors:
        for c in colors:
            c_clean = c.upper()
            if c_clean in ("C", "COLORLESS"):
                wants_colorless = True
            elif c_clean in ("W", "U", "B", "R", "G"):
                selected_color_letters.add(c_clean)

    min_mv, max_mv = mana_value_range
    query = search_query.lower().strip() if search_query else None
    type_query = card_type.lower().strip() if card_type else None
    selected_names = set(selected_card_names) if selected_card_names else None

    for c in cards_list:
        if selected_sets and c["setCode"] not in selected_sets:
            continue
        if selected_rarities and c["rarity"].lower() not in selected_rarities:
            continue
        if selected_names and c["name"] not in selected_names:
            continue

        mv = c["manaValue"]
        if not (min_mv <= mv <= max_mv):
            continue

        if type_query:
            type_match = False
            # Check against original type and all foreign types
            for tp in c.get("search_types", [c["type"].lower()]):
                if type_query in tp:
                    type_match = True
                    break
            if not type_match:
                continue

        if query:
            n_match = False
            # Check against all foreign names
            for name_val in c.get("search_names", [c["name"].lower()]):
                if query in name_val:
                    n_match = True
                    break
            
            t_match = False
            # Check against all foreign texts
            for text_val in c.get("search_texts", [c["text"].lower()]):
                if query in text_val:
                    t_match = True
                    break
            
            if not (n_match or t_match):
                continue

        if colors is not None and len(colors) > 0:
            c_colors = set(c["colors"])
            is_card_colorless = (len(c_colors) == 0)

            if color_match_type == "Exact match":
                if wants_colorless and len(selected_color_letters) == 0:
                    if not is_card_colorless:
                        continue
                else:
                    if c_colors != selected_color_letters:
                        continue
            else:  # Contains
                match_color = False
                if wants_colorless and is_card_colorless:
                    match_color = True
                if selected_color_letters and c_colors.intersection(selected_color_letters):
                    match_color = True
                if not match_color:
                    continue

        filtered.append(c)

    if unique_only:
        unique_dict = {}
        for c in filtered:
            name = c["name"]
            if name not in unique_dict:
                c_copy = dict(c)
                c_copy["all_sets"] = [c["setCode"]]
                unique_dict[name] = c_copy
            else:
                if c["setCode"] not in unique_dict[name]["all_sets"]:
                    unique_dict[name]["all_sets"].append(c["setCode"])
        return list(unique_dict.values())

    return filtered

def get_card_image(scryfall_id, images_dir=IMAGE_DIR):
    """
    Given a scryfallId, check if card_images/{scryfallId}.jpg exists locally.
    If not, download it from Scryfall API, save it, and return the local path.
    Respects Scryfall guidelines with a brief sleep and User-Agent header.
    """
    if not scryfall_id:
        return None

    scryfall_id = str(scryfall_id).strip().lstrip("/")
    os.makedirs(images_dir, exist_ok=True)
    file_path = os.path.join(images_dir, f"{scryfall_id}.jpg")

    if os.path.exists(file_path):
        return file_path

    url = f"https://api.scryfall.com/cards/{scryfall_id}?format=image&version=normal"
    headers = {"User-Agent": "MTGSetExplorer/1.0"}

    try:
        time.sleep(0.1)  # Scryfall API rate limit guideline
        response = requests.get(url, headers=headers, timeout=15)
        if response.status_code == 200:
            with open(file_path, "wb") as f:
                f.write(response.content)
            return file_path
    except Exception as e:
        print(f"Failed to download image for {scryfall_id}: {e}")

    return None


def check_deck_legality(
    deck_text,
    cards_list,
    legal_sets,
    allowed_rarities,
    max_uncommons=None,
    max_copies=4
):
    """
    Parse raw decklist text and validate legality against legal sets, allowed rarities,
    max uncommons, and max copies (ignoring basic lands).
    Returns a structured report dictionary.
    """
    allowed_rarities_lower = [r.lower() for r in allowed_rarities]
    basic_lands = {
        "plains", "island", "swamp", "mountain", "forest",
        "wastes", "snow-covered plains", "snow-covered island",
        "snow-covered swamp", "snow-covered mountain", "snow-covered forest"
    }

    lines = deck_text.strip().split("\n")
    parsed_entries = []
    current_section = "mainboard"

    for line in lines:
        line_s = line.strip()
        if not line_s or line_s.startswith("//") or line_s.startswith("#"):
            continue

        lower_line = line_s.lower()
        if "sideboard" in lower_line or "banquillo" in lower_line or "[sideboard]" in lower_line:
            current_section = "sideboard"
            continue
        if "mainboard" in lower_line or "deck" in lower_line or "[mainboard]" in lower_line or "criaturas" in lower_line or "creatures" in lower_line or "spells" in lower_line:
            if not re.match(r'^\d+\s', line_s):
                continue

        m = re.match(r'^\s*(\d+)\s*x?\s+(.+?)(?:\s*[\(\#].*)?$', line_s)
        if m:
            qty = int(m.group(1))
            name = m.group(2).strip()
            name = re.sub(r'\s*\([A-Z0-9+\-]+?\)\s*\d*$', '', name).strip()
            parsed_entries.append((qty, name, current_section))

    cards_grouped = {}
    for qty, name, section in parsed_entries:
        key = name.lower()
        if key not in cards_grouped:
            cards_grouped[key] = {
                "total_qty": 0,
                "main_qty": 0,
                "side_qty": 0,
                "original_name": name
            }
        cards_grouped[key]["total_qty"] += qty
        if section == "mainboard":
            cards_grouped[key]["main_qty"] += qty
        else:
            cards_grouped[key]["side_qty"] += qty

    total_mainboard = sum(info["main_qty"] for info in cards_grouped.values())
    total_sideboard = sum(info["side_qty"] for info in cards_grouped.values())
    total_cards = sum(info["total_qty"] for info in cards_grouped.values())


    report_items = []
    total_uncommons = 0
    deck_is_legal = True

    legal_sets_set = set(legal_sets)

    for key, info in cards_grouped.items():
        name = info["original_name"]
        qty = info["total_qty"]

        matches = []
        for c in cards_list:
            c_name_lower = c["name"].lower()
            if c_name_lower == key:
                matches.append(c)
            elif " // " in c_name_lower:
                parts = [p.strip() for p in c_name_lower.split(" // ")]
                if key in parts or key == (c.get("faceName") or "").lower():
                    matches.append(c)

        if not matches:
            deck_is_legal = False
            report_items.append({
                "quantity": qty,
                "main_quantity": info["main_qty"],
                "side_quantity": info["side_qty"],
                "card_name": name,
                "status": "Illegal",
                "rarity": "N/A",
                "legal_printings": "None",
                "reason": "Card not found in database"
            })
            continue

        is_basic = key in basic_lands
        legal_set_matches = [m for m in matches if m["setCode"] in legal_sets_set]
        if is_basic and not legal_set_matches:
            legal_set_matches = matches

        if not legal_set_matches:
            deck_is_legal = False
            all_sets_str = ", ".join(sorted(set(m["setCode"] for m in matches)))
            report_items.append({
                "quantity": qty,
                "main_quantity": info["main_qty"],
                "side_quantity": info["side_qty"],
                "card_name": matches[0]["name"],
                "status": "Illegal",
                "rarity": matches[0]["rarity"].capitalize(),
                "legal_printings": f"None (Available in: {all_sets_str})",
                "reason": "Not in selected sets"
            })
            continue

        allowed_rarities_lower = [r.lower() for r in allowed_rarities]
        if is_basic or "all" in allowed_rarities_lower or not allowed_rarities_lower:
            rarity_matching = legal_set_matches
        else:
            rarity_matching = [m for m in legal_set_matches if m["rarity"].lower() in allowed_rarities_lower]
        if not rarity_matching:
            deck_is_legal = False
            actual_rarities = ", ".join(sorted(set(m["rarity"].capitalize() for m in legal_set_matches)))
            legal_sets_found = ", ".join(sorted(set(m["setCode"] for m in legal_set_matches)))
            report_items.append({
                "quantity": qty,
                "main_quantity": info["main_qty"],
                "side_quantity": info["side_qty"],
                "card_name": legal_set_matches[0]["name"],
                "status": "Illegal",
                "rarity": actual_rarities,
                "legal_printings": legal_sets_found,
                "reason": f"Rarity not allowed (Found: {actual_rarities})"
            })
            continue

        chosen_printing = rarity_matching[0]
        chosen_rarity = chosen_printing["rarity"].lower()
        if chosen_rarity == "uncommon":
            total_uncommons += qty

        legal_sets_str = ", ".join(sorted(set(m["setCode"] for m in rarity_matching)))

        is_basic = key in basic_lands
        if not is_basic and qty > max_copies:
            deck_is_legal = False
            report_items.append({
                "quantity": qty,
                "main_quantity": info["main_qty"],
                "side_quantity": info["side_qty"],
                "card_name": chosen_printing["name"],
                "status": "Illegal",
                "rarity": chosen_rarity.capitalize(),
                "legal_printings": legal_sets_str,
                "reason": f"Exceeds {max_copies} copies ({qty}/{max_copies})"
            })
        else:
            report_items.append({
                "quantity": qty,
                "main_quantity": info["main_qty"],
                "side_quantity": info["side_qty"],
                "card_name": chosen_printing["name"],
                "status": "Legal",
                "rarity": chosen_rarity.capitalize(),
                "legal_printings": legal_sets_str,
                "reason": "Legal"
            })

    if max_uncommons is not None and total_uncommons > max_uncommons:
        deck_is_legal = False

    return {
        "is_legal": deck_is_legal,
        "total_cards": total_cards,
        "total_mainboard": total_mainboard,
        "total_sideboard": total_sideboard,
        "total_uncommons": total_uncommons,
        "max_uncommons": max_uncommons,
        "report_items": report_items
    }

