"""Generate the appended equipment and canonical location catalog.

Existing numeric IDs are parsed from the hand-maintained APWorld modules and
kept intact. New IDs start after the previously published ranges so rerunning
this generator cannot renumber 0.6.5 content.
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

WORLD = Path(__file__).resolve().parent.parent
DATA = WORLD / "data"
OUTPUT = WORLD / "content_expansion.py"
sys.path.insert(0, str(WORLD))
from content_policy import (  # noqa: E402
    DLC_PACKS,
    FREE_DLC_EQUIPMENT,
    FREE_DLC_SHARDS,
    PAID_DLC_ENEMY_IDS,
    is_supported_enemy,
    is_supported_item,
)
FIRST_NEW_LOCATION_ID = 0xB1324
FREE_UPDATE_SHARD_FIRST_ID = 0xB1391
IGA_SHARD_ITEM_ID = 0xB1392
FIRST_OPTIONAL_DLC_ITEM_ID = 0xB1393
CROWN_OF_CREATION_ITEM_ID = 0xB13B1

# These three actors were historically named in a cycle that did not match the
# physical room: ENT002_1 is floor-right, ENT002_2 is the floor-left red
# chest, and ENT002_3 is the top chest. Preserve each semantic location's
# published protocol IDs while correcting the native actor bindings.
PUBLISHED_LOCATION_IDS = {
    "Treasurebox_ENT002_1.0": 0xB1042,
    "Treasurebox_ENT002_1.1": 0xB1354,
    "Treasurebox_ENT002_1.2": 0xB1355,
    "Treasurebox_ENT002_1.3": 0xB1356,
    "Treasurebox_ENT002_2.0": 0xB1041,
    "Treasurebox_ENT002_2.1": 0xB134E,
    "Treasurebox_ENT002_2.2": 0xB134F,
    "Treasurebox_ENT002_2.3": 0xB1350,
    "Treasurebox_ENT002_3.0": 0xB1292,
    "Treasurebox_ENT002_3.1": 0xB1351,
    "Treasurebox_ENT002_3.2": 0xB1352,
    "Treasurebox_ENT002_3.3": 0xB1353,
}

# Breeder grants Familiar: Archer directly from its scripted death sequence instead of using an EnemyShard drop
# table row. Keep that one-shot reward as an explicit shard location and reserve its protocol ID from future chest
# expansion. The client remaps the scripted vanilla grant to this native location key.
SPECIAL_ENEMY_LOCATIONS = (
    (0xB15B2, "Breeder - Familiar: Archer", "FamiliaArcher_Shard", "m19K2C_000"),
)

# Progressive equipment is protocol-only: each entry replaces every numbered
# level in the item pool while the original level IDs remain available for
# compatibility with distinct/direct grants. Keep these IDs explicit so adding
# another levelled family can never renumber a published progressive item.
PUBLISHED_PROGRESSIVE_ITEM_IDS = {
    "Blue Skies": 0xB13B2,
    "Boreal Rime Boots": 0xB13B3,
    "Oleanders": 0xB13B4,
    "Redbeast's Edge": 0xB13B5,
    "Shield Weapon": 0xB13B6,
    "Gold Cross": 0xB13B7,
    "Eu's Sword": 0xB13B8,
    "Encrypted Orchid": 0xB13B9,
    "Hikari": 0xB13BA,
    "Moonwake": 0xB13BB,
    "Prismatic Heart": 0xB13BC,
    "Deathbringer": 0xB13BD,
    "Dawn Blade": 0xB13BE,
    "Claw of Onmoraki": 0xB13BF,
    "Blood Grinder": 0xB13C0,
    "Silent Calamity": 0xB13C1,
    "Sculptor's Chisel": 0xB13C2,
    "Black Dragon's Ode": 0xB13C3,
    "Ambivalence": 0xB13C4,
    "Renee's Requiem": 0xB13C5,
    "Risky Pistol": 0xB13C6,
    "Risky Blade": 0xB13C7,
    "Half-Genie Outfit": 0xB13C8,
    "Scythe": 0xB13C9,
    "Vampiric Skinsuit": 0xB13CA,
    "Miri Scepter": 0xB13CB,
    "Miri Dress": 0xB13CC,
    "Japanesque Umbrella": 0xB13CD,
    "Japanesque Robe": 0xB13CE,
}

EQUIPMENT_CATEGORIES = ("Weapon", "Headgear", "Armor", "Accessory", "Scarf")
CATEGORY_ENUM = {
    "ECarriedCatalog::Weapon": "WEAPON",
    "ECarriedCatalog::Head": "HEAD",
    "ECarriedCatalog::Body": "BODY",
    "ECarriedCatalog::Accessory1": "ACCESSORY1",
    "ECarriedCatalog::Muffler": "MUFFLER",
    "ECarriedCatalog::DirectionalShard": "DIRECTIONALSHARD",
    "ECarriedCatalog::TriggerShard": "TRIGGERSHARD",
    "ECarriedCatalog::FamiliarShard": "FAMILIARSHARD",
}
AREA_PREFIX = {
    "ARC": "m13ARC", "BIG": "m10BIG", "BKR": "m88BKR", "EBT": "m51EBT",
    "ENT": "m03ENT", "GDN": "m04GDN", "ICE": "m18ICE", "JPN": "m15JPN",
    "JRN": "m20JRN", "K2C": "m19K2C", "KNG": "m06KNG", "LBP": "m77LBP",
    "LIB": "m07LIB", "RVA": "m17RVA", "SAN": "m05SAN", "SIP": "m01SIP",
    "SND": "m12SND", "TAR": "m14TAR", "TRN": "m09TRN", "TWR": "m08TWR",
    "UGD": "m11UGD", "VIL": "m02VIL",
}


def load_json(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def py_string(value: str) -> str:
    return repr(value)


def existing_items() -> tuple[set[str], int]:
    source = (WORLD / "items.py").read_text(encoding="utf-8")
    names = set(re.findall(r'^\s*"([^"]+)": RitualItemData\(', source, re.MULTILINE))
    ids = [int(value, 16) for value in re.findall(r"RitualItemData\(id=(0x[0-9a-fA-F]+)", source)]
    return names, max(ids)


def equipment_rows() -> list[tuple[int, str, str, str, int]]:
    existing_names, next_id = existing_items()
    next_id += 1
    item_drop = load_json("ItemDrop.json")
    item_master_document = load_json("PB_DT_ItemMaster.json")
    item_master = item_master_document[0]["Rows"] if isinstance(item_master_document, list) else item_master_document["Rows"]
    translations = load_json("translation/Item.json")
    rows: list[tuple[int, str, str, str, int]] = []
    seen = set(existing_names)
    for category in EQUIPMENT_CATEGORIES:
        for native_id in item_drop[category]["ItemPool"]:
            display_name = translations[native_id]
            if display_name in seen:
                continue
            item_id = next_id
            next_id += 1
            seen.add(display_name)
            item_row = item_master[native_id]
            # Keep optional IGA content in the protocol catalog with its published ID. Entitlement policy belongs
            # to item-pool construction; removing a definition here renumbers/reuses protocol IDs and prevents a
            # future opt-in option from enabling the content safely.
            if not is_supported_item(native_id, item_row) and native_id != "SwordWhip":
                continue
            enum_name = CATEGORY_ENUM[item_row["ItemType"]]
            rows.append((item_id, display_name, native_id, enum_name, int(item_row["buyPrice"])))
    # True Randomizer always enables the free Shantae update. Append it after the stable base-game range so adding
    # the free content cannot renumber any previously generated AP item IDs.
    for _category, native_id in FREE_DLC_EQUIPMENT:
        display_name = translations[native_id]
        if display_name in seen:
            continue
        enum_name = CATEGORY_ENUM[item_master[native_id]["ItemType"]]
        rows.append((next_id, display_name, native_id, enum_name, int(item_master[native_id]["buyPrice"])))
        seen.add(display_name)
        next_id += 1
    if next_id != FREE_UPDATE_SHARD_FIRST_ID:
        raise ValueError(
            f"Published base/free item range changed: next ID is {hex(next_id)}, "
            f"expected {hex(FREE_UPDATE_SHARD_FIRST_ID)}"
        )
    return rows


def optional_dlc_rows() -> tuple[
    list[tuple[int, str, str, str, int]],
    list[tuple[int, str, str, str]],
]:
    item_master_document = load_json("PB_DT_ItemMaster.json")
    item_master = item_master_document[0]["Rows"] if isinstance(item_master_document, list) else item_master_document["Rows"]
    item_translations = load_json("translation/Item.json")
    shard_translations = load_json("translation/Shard.json")
    equipment: list[tuple[int, str, str, str, int]] = []
    shards: list[tuple[int, str, str, str]] = []
    next_id = FIRST_OPTIONAL_DLC_ITEM_ID

    # IGA's two published IDs predate this extension. Append the three cosmetic
    # packs in pack/item order so future regeneration cannot reshuffle them.
    for pack in DLC_PACKS[1:]:
        for item in pack.items:
            item_row = item_master[item.native_id]
            actual_category = CATEGORY_ENUM[item_row["ItemType"]]
            if actual_category != item.category:
                raise ValueError(
                    f"DLC catalog category mismatch for {item.native_id}: "
                    f"policy={item.category}, ItemMaster={actual_category}"
                )
            translations = shard_translations if item.is_shard else item_translations
            row = (next_id, translations[item.native_id], item.native_id, item.category)
            if item.is_shard:
                shards.append(row)
            else:
                equipment.append((*row, int(item_row["buyPrice"])))
            next_id += 1
    return equipment, shards


def crown_of_creation_row() -> tuple[int, str, str, str, int]:
    """Keep the pak-suppressed vanilla traversal item in the AP item pool."""
    native_id = "MonarchCrown"
    item_master_document = load_json("PB_DT_ItemMaster.json")
    item_master = item_master_document[0]["Rows"] if isinstance(item_master_document, list) else item_master_document["Rows"]
    translations = load_json("translation/Item.json")
    item_row = item_master[native_id]
    category = CATEGORY_ENUM[item_row["ItemType"]]
    if category != "HEAD":
        raise ValueError(f"Crown of Creation catalog category changed: {category}")
    return (
        CROWN_OF_CREATION_ITEM_ID,
        translations[native_id],
        native_id,
        category,
        int(item_row["buyPrice"]),
    )


def progressive_rows(
    equipment: list[tuple[int, str, str, str, int]],
) -> list[tuple[int, str, tuple[str, ...]]]:
    """Discover and validate every numbered equipment family."""
    families: dict[str, list[tuple[int, str]]] = defaultdict(list)
    for _item_id, display_name, _native_id, _category, _buy_price in equipment:
        match = re.fullmatch(r"(.+) Lv([0-9]+)", display_name)
        if match:
            families[match.group(1)].append((int(match.group(2)), display_name))

    if set(families) != set(PUBLISHED_PROGRESSIVE_ITEM_IDS):
        missing_ids = sorted(set(families) - set(PUBLISHED_PROGRESSIVE_ITEM_IDS))
        stale_ids = sorted(set(PUBLISHED_PROGRESSIVE_ITEM_IDS) - set(families))
        raise ValueError(
            f"Progressive item ID catalog differs from levelled equipment; "
            f"missing IDs={missing_ids}, stale IDs={stale_ids}"
        )

    rows = []
    for family, item_id in sorted(PUBLISHED_PROGRESSIVE_ITEM_IDS.items(), key=lambda entry: entry[1]):
        levels = sorted(families[family])
        expected_levels = list(range(1, len(levels) + 1))
        actual_levels = [level for level, _name in levels]
        if len(levels) < 2 or actual_levels != expected_levels:
            raise ValueError(
                f"Levelled equipment family {family!r} is not consecutive from Lv1: {actual_levels}"
            )
        rows.append((item_id, f"Progressive {family}", tuple(name for _level, name in levels)))
    return rows


LOCATION_PATTERN = re.compile(
    r'^\s*"([^"]+)": RitualLocationData\(id=(0x[0-9a-fA-F]+), name="[^"]+", '
    r'type=LocationType\.([A-Z]+), region="([^"]+)"\),?$',
    re.MULTILINE,
)


def legacy_locations() -> dict[str, tuple[int, str, str]]:
    source = (WORLD / "locations.py").read_text(encoding="utf-8")
    return {
        name: (int(location_id, 16), location_type, region)
        for name, location_id, location_type, region in LOCATION_PATTERN.findall(source)
    }


def chest_base(internal_name: str) -> str:
    return re.sub(r"\.\d+$", "", internal_name)


def canonical_chest_base(description: str) -> str:
    return re.sub(r" Item #\d+$", "", description)


def infer_region(internal_name: str) -> str:
    match = re.match(r"Treasurebox_([A-Z0-9]{3})(\d{3})", internal_name)
    if not match or match.group(1) not in AREA_PREFIX:
        raise ValueError(f"Cannot infer region for {internal_name}")
    return f"{AREA_PREFIX[match.group(1)]}_{match.group(2)}"


def location_rows():
    legacy = legacy_locations()
    canonical = load_json("CanonicalLocations.json")
    base_descriptions: dict[str, str] = {}
    for internal_name, description in canonical["chests"].items():
        base_descriptions.setdefault(chest_base(internal_name), canonical_chest_base(description))

    # The community list gives both Above Drawbridge chest actors the same
    # description once its old item-slot suffix is removed. Keep the useful
    # name while making every AP location unambiguous.
    description_bases: dict[str, list[str]] = {}
    for base, description in base_descriptions.items():
        description_bases.setdefault(description, []).append(base)
    for description, bases in description_bases.items():
        if len(bases) <= 1:
            continue
        for index, base in enumerate(sorted(bases)):
            base_descriptions[base] = f"{description} {chr(ord('A') + index)}"

    next_id = FIRST_NEW_LOCATION_ID
    chests: list[tuple[int, str, str, str]] = []
    for base in sorted(base_descriptions):
        legacy_variants = [entry for name, entry in legacy.items() if chest_base(name) == base]
        region = legacy_variants[0][2] if legacy_variants else infer_region(base)
        for slot in range(4):
            internal_name = f"{base}.{slot}"
            while next_id in PUBLISHED_LOCATION_IDS.values() or any(
                next_id == location_id for location_id, _name, _internal, _region in SPECIAL_ENEMY_LOCATIONS
            ):
                next_id += 1
            if internal_name in PUBLISHED_LOCATION_IDS:
                location_id = PUBLISHED_LOCATION_IDS[internal_name]
            elif internal_name in legacy:
                location_id = legacy[internal_name][0]
            elif slot == 0 and base in legacy:
                location_id = legacy[base][0]
            else:
                location_id = next_id
                next_id += 1
            canonical_name = f"{base_descriptions[base]} #{slot + 1}"
            chests.append((location_id, canonical_name, internal_name, region))

    walls: list[tuple[int, str, str, str]] = []
    for internal_name, canonical_name in canonical["walls"].items():
        location_id, location_type, region = legacy[internal_name]
        if location_type != "CHEST":
            raise ValueError(f"Unexpected legacy wall type for {internal_name}: {location_type}")
        walls.append((location_id, canonical_name, internal_name, region))
    return chests, walls


def enemy_names() -> dict[str, str]:
    enemy_translations = load_json("translation/Enemy.json")
    shard_translations = load_json("translation/Shard.json")
    enemy_shards = load_json("EnemyShard.json")["enemy_shards"]
    names = {}
    for enemy_id, shard_id in enemy_shards.items():
        if not is_supported_enemy(enemy_id) and enemy_id not in PAID_DLC_ENEMY_IDS:
            continue
        enemy_name = enemy_translations.get(enemy_id, enemy_id)
        shard_name = shard_translations.get(shard_id, shard_id)
        names[f"{enemy_id}_Shard"] = f"{enemy_name} - {shard_name}"
    # These rows are aliases/special additions rather than independent rows in
    # the original drop table used to generate EnemyShard.json.
    names["N2017_Shard"] = f"{enemy_translations['N2017']} - {shard_translations['TissRosain']}"
    names["N3126_Shard"] = f"{enemy_translations['N3126']} - {shard_translations['Headfail']}"
    names["N3127_Shard"] = f"{enemy_translations['N3127']} - {shard_translations['Headfail']}"
    return names


def render() -> str:
    equipment = equipment_rows()
    optional_equipment, optional_shards = optional_dlc_rows()
    equipment.extend(optional_equipment)
    equipment.append(crown_of_creation_row())
    progressives = progressive_rows(equipment)
    item_master_document = load_json("PB_DT_ItemMaster.json")
    item_master = item_master_document[0]["Rows"] if isinstance(item_master_document, list) else item_master_document["Rows"]
    shard_translations = load_json("translation/Shard.json")
    free_shards = [
        (FREE_UPDATE_SHARD_FIRST_ID + index, shard_translations[native_id], native_id,
         CATEGORY_ENUM[item_master[native_id]["ItemType"]])
        for index, native_id in enumerate(FREE_DLC_SHARDS)
    ]
    iga_shard = DLC_PACKS[0].shards[0]
    paid_dlc_shards = [
        (IGA_SHARD_ITEM_ID, shard_translations[iga_shard.native_id], iga_shard.native_id, iga_shard.category),
        *optional_shards,
    ]
    chests, walls = location_rows()
    enemies = enemy_names()
    lines = [
        "# Generated by generators/content_expansion_generator.py. Do not edit by hand.",
        "",
        "EQUIPMENT_ITEMS = (",
    ]
    lines.extend(
        f"    ({hex(item_id)}, {py_string(name)}, {py_string(native_id)}, {py_string(category)}, {buy_price}),"
        for item_id, name, native_id, category, buy_price in equipment
    )
    lines.extend([")", "", "PROGRESSIVE_ITEMS = ("])
    lines.extend(
        f"    ({hex(item_id)}, {py_string(name)}, {repr(levels)}),"
        for item_id, name, levels in progressives
    )
    lines.extend([")", "", "FREE_UPDATE_SHARDS = ("])
    lines.extend(
        f"    ({hex(item_id)}, {py_string(name)}, {py_string(native_id)}, {py_string(category)}),"
        for item_id, name, native_id, category in free_shards
    )
    lines.extend([")", "", "PAID_DLC_SHARDS = ("])
    lines.extend(
        f"    ({hex(item_id)}, {py_string(name)}, {py_string(native_id)}, {py_string(category)}),"
        for item_id, name, native_id, category in paid_dlc_shards
    )
    lines.extend([")", "", "CHEST_LOCATIONS = ("])
    lines.extend(
        f"    ({hex(location_id)}, {py_string(name)}, {py_string(internal)}, {py_string(region)}),"
        for location_id, name, internal, region in chests
    )
    lines.extend([")", "", "WALL_LOCATIONS = ("])
    lines.extend(
        f"    ({hex(location_id)}, {py_string(name)}, {py_string(internal)}, {py_string(region)}),"
        for location_id, name, internal, region in walls
    )
    lines.extend([")", "", "ENEMY_LOCATION_NAMES = {"])
    lines.extend(f"    {py_string(internal)}: {py_string(name)}," for internal, name in sorted(enemies.items()))
    lines.extend(["}", "", "SPECIAL_ENEMY_LOCATIONS = ("])
    lines.extend(
        f"    ({hex(location_id)}, {py_string(name)}, {py_string(internal)}, {py_string(region)}),"
        for location_id, name, internal, region in SPECIAL_ENEMY_LOCATIONS
    )
    lines.extend([")", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    OUTPUT.write_text(render(), encoding="utf-8", newline="\n")
    print(f"Wrote {OUTPUT}")
