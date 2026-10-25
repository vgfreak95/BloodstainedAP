import json
import unittest
from pathlib import Path

from ..content_expansion import ENEMY_LOCATION_NAMES, EQUIPMENT_ITEMS, PAID_DLC_SHARDS
from ..content_policy import (
    CONTENT_POLICY_ID,
    DLC_PACKS,
    PAID_DLC_NATIVE_ITEM_IDS,
    is_supported_enemy,
    is_supported_item,
)


class ContentPolicyTest(unittest.TestCase):
    def test_generated_content_expansion_is_current(self) -> None:
        from ..generators import content_expansion_generator

        self.assertEqual(
            content_expansion_generator.OUTPUT.read_text(encoding="utf-8"),
            content_expansion_generator.render(),
        )

    def test_base_game_items_are_supported(self) -> None:
        self.assertTrue(is_supported_item("Potion", {"IsDLC": False}))

    def test_free_shantae_update_is_supported_despite_dlc_flag(self) -> None:
        self.assertTrue(is_supported_item("ShantaeBandana", {"IsDLC": True}))
        self.assertTrue(is_supported_item("ShantaeOutfit5", {"IsDLC": True}))
        self.assertTrue(is_supported_item("PirateSword5", {"IsDLC": True}))
        self.assertTrue(is_supported_item("Fireball", {"IsDLC": True}))

    def test_free_journey_update_is_supported_despite_dlc_flag(self) -> None:
        self.assertTrue(is_supported_item("JourneyScarf", {"IsDLC": True}))

    def test_vanilla_crown_is_supported_despite_dlc_flag(self) -> None:
        self.assertTrue(is_supported_item("MonarchCrown", {"IsDLC": True}))

    def test_paid_dlc_items_are_excluded(self) -> None:
        # ItemMaster incorrectly labels Sword Whip as base-game content.
        self.assertFalse(is_supported_item("SwordWhip", {"IsDLC": False}))
        self.assertFalse(is_supported_item("NeverSatisfied", {"IsDLC": False}))
        self.assertFalse(is_supported_item("MagicalScepter", {"IsDLC": True}))
        self.assertFalse(is_supported_item("Scythe", {"IsDLC": True}))
        self.assertFalse(is_supported_item("Wagasa", {"IsDLC": True}))
        self.assertFalse(is_supported_item("COL_SwordOfMathildis", {"IsDLC": True}))

    def test_runtime_item_catalog_keeps_paid_dlc_definitions_for_stable_ids(self) -> None:
        from ..items import ALL_RITUAL_ITEMS, DEFAULT_EXCLUDED_ITEM_NAMES

        self.assertEqual(ALL_RITUAL_ITEMS["Sword Whip"].id, 0xB12C8)
        self.assertIn("Insatiable", ALL_RITUAL_ITEMS)
        self.assertIn("Sword Whip", DEFAULT_EXCLUDED_ITEM_NAMES)
        self.assertIn("Insatiable", DEFAULT_EXCLUDED_ITEM_NAMES)

    def test_generated_equipment_catalog_contains_only_supported_content(self) -> None:
        data_directory = Path(__file__).resolve().parent.parent / "data"
        item_master = json.loads(
            (data_directory / "PB_DT_ItemMaster.json").read_text(encoding="utf-8")
        )[0]["Rows"]

        unsupported = {
            native_id
            for _item_id, _name, native_id, _category, _buy_price in EQUIPMENT_ITEMS
            if not is_supported_item(native_id, item_master[native_id])
        }
        self.assertEqual(
            unsupported,
            {
                item.native_id
                for pack in DLC_PACKS
                for item in pack.equipment
            },
        )

    def test_iga_enemy_is_excluded(self) -> None:
        self.assertFalse(is_supported_enemy("N2013"))
        self.assertEqual(ENEMY_LOCATION_NAMES["N2013_Shard"], "IGA - Insatiable")

    def test_optional_dlc_catalog_is_complete_and_excludes_classic_two(self) -> None:
        catalog_ids = [item.native_id for pack in DLC_PACKS for item in pack.items]

        self.assertEqual(len(DLC_PACKS), 4)
        self.assertEqual(len(catalog_ids), 32)
        self.assertEqual(len(set(catalog_ids)), len(catalog_ids))
        self.assertEqual(set(catalog_ids), set(PAID_DLC_NATIVE_ITEM_IDS))
        self.assertEqual(len(PAID_DLC_SHARDS), 5)
        self.assertNotIn("COL_SwordOfMathildis", catalog_ids)

    def test_policy_id_is_stable_for_the_static_pak_contract(self) -> None:
        self.assertEqual(CONTENT_POLICY_ID, "base-free-and-optional-paid-dlc-v2")
