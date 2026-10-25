from .bases import BloodstainedTestBase


class TestWorldGeneration(BloodstainedTestBase):
    """Test basic world generation for Bloodstained"""

    def test_world_creates_regions(self) -> None:
        """Test that the world creates regions properly"""
        self.assertGreater(len(self.world.multiworld.regions), 0,
                          "World should have regions")

    def test_world_has_locations(self) -> None:
        """Test that the world has locations"""
        locations = list(self.multiworld.get_locations(self.player))
        self.assertGreater(len(locations), 0, "World should have locations")

    def test_world_has_items(self) -> None:
        """Test that the world creates items"""
        items = [item for item in self.multiworld.itempool
                 if item.player == self.player]
        self.assertGreater(len(items), 0, "World should have items in pool")

    def test_waystone_stays_in_datapackage_but_not_item_pool(self) -> None:
        item_names = {
            item.name
            for item in self.multiworld.itempool
            if item.player == self.player
        }

        self.assertNotIn("Waystone", item_names)
        self.assertEqual(self.world.item_name_to_id["Waystone"], 0xB1011)

    def test_discount_card_is_in_the_item_pool(self) -> None:
        from BaseClasses import ItemClassification

        discount_cards = [
            item
            for item in self.multiworld.itempool
            if item.player == self.player and item.name == "Discount Card"
        ]

        self.assertEqual(len(discount_cards), 1)
        self.assertEqual(discount_cards[0].code, 0xB1210)
        self.assertEqual(discount_cards[0].classification, ItemClassification.useful)

    def test_default_item_pool_excludes_paid_dlc_and_keeps_free_updates(self) -> None:
        from ..items import ALL_RITUAL_ITEMS

        item_names = {
            item.name
            for item in self.multiworld.itempool
            if item.player == self.player
        }

        self.assertNotIn("Sword Whip", item_names)
        self.assertNotIn("Insatiable", item_names)
        self.assertIn("Mystical Scarf", item_names)
        self.assertIn("Risky Bandana", item_names)
        self.assertIn("Progressive Half-Genie Outfit", item_names)

        location_names = {
            location.name
            for location in self.multiworld.get_locations(self.player)
        }
        self.assertNotIn("IGA - Insatiable", location_names)
        self.assertIn("Sword Whip", ALL_RITUAL_ITEMS)
        self.assertIn("Insatiable", ALL_RITUAL_ITEMS)

    def test_levelled_equipment_is_replaced_by_progressive_copies(self) -> None:
        from collections import Counter

        from ..items import (
            DEFAULT_EXCLUDED_ITEM_NAMES,
            ITEM_NAME_TO_ID,
            PROGRESSIVE_ITEM_LEVELS,
        )

        pool_counts = Counter(
            item.name
            for item in self.multiworld.itempool
            if item.player == self.player
        )
        for progressive_name, levels in PROGRESSIVE_ITEM_LEVELS.items():
            with self.subTest(item=progressive_name):
                self.assertTrue(set(levels).isdisjoint(pool_counts))
                expected_count = 0 if progressive_name in DEFAULT_EXCLUDED_ITEM_NAMES else len(levels)
                self.assertEqual(pool_counts[progressive_name], expected_count)
                self.assertIn(progressive_name, ITEM_NAME_TO_ID)
                self.assertTrue(set(levels) <= ITEM_NAME_TO_ID.keys())

        self.assertEqual(ITEM_NAME_TO_ID["Progressive Encrypted Orchid"], 0xB13B9)

    def test_crown_of_creation_is_in_the_item_pool_as_progression(self) -> None:
        from BaseClasses import ItemClassification

        crowns = [
            item
            for item in self.multiworld.itempool
            if item.player == self.player and item.name == "Crown of Creation"
        ]

        self.assertEqual(len(crowns), 1)
        self.assertEqual(crowns[0].code, 0xB13B1)
        self.assertEqual(crowns[0].classification, ItemClassification.progression)

    def test_celestes_key_is_in_the_item_pool_as_progression(self) -> None:
        from BaseClasses import ItemClassification

        keys = [
            item
            for item in self.multiworld.itempool
            if item.player == self.player and item.name == "Celeste's Key"
        ]

        self.assertEqual(len(keys), 1)
        self.assertEqual(keys[0].code, 0xB109C)
        self.assertEqual(keys[0].classification, ItemClassification.progression)

    def test_slot_data_declares_static_pak_contract(self) -> None:
        slot_data = self.world.fill_slot_data()

        self.assertEqual(slot_data["difficulty"], "normal")
        self.assertNotIn("shuffle_shards", slot_data)
        self.assertEqual(slot_data["static_pak_schema"], 1)
        self.assertEqual(slot_data["content_policy"], "base-free-and-optional-paid-dlc-v2")

    def test_requires_archipelago_client_067(self) -> None:
        self.assertEqual(self.world.required_client_version, (0, 6, 7))

    def test_no_locations_are_forced_to_filler(self) -> None:
        self.assertEqual(self.world.locations_without_progression, ())
