from .bases import BloodstainedTestBase
from .. import locations as ritual_locations


class TestLocationAccess(BloodstainedTestBase):
    """Test location access and logic for Bloodstained"""

    def test_all_chest_locations_exist(self) -> None:
        """Test that chest locations are properly defined"""
        locations = list(self.multiworld.get_locations(self.player))
        chest_locations = [
            loc for loc in locations
            if loc.name in ritual_locations.CHEST_CANDIDATES
        ]

        self.assertGreater(len(chest_locations), 0,
                          "Should have chest locations")

    def test_each_physical_chest_has_at_least_one_active_slot(self) -> None:
        physical_chests = {
            data.native_name.rsplit(".", 1)[0]
            for data in ritual_locations.CHEST_CANDIDATES.values()
        }
        active_physical_chests = {
            ritual_locations.CHEST_CANDIDATES[name].native_name.rsplit(".", 1)[0]
            for name in self.world.active_chest_locations
        }
        self.assertEqual(physical_chests, active_physical_chests)

    def test_active_chest_count_matches_expanded_item_pool(self) -> None:
        self.assertEqual(
            ritual_locations.ACTIVE_CHEST_COUNT,
            len(self.world.active_chest_locations),
        )

    def test_active_chest_slots_are_filled_in_number_order(self) -> None:
        active_slots_by_chest = {}
        for name in self.world.active_chest_locations:
            native_name = ritual_locations.CHEST_CANDIDATES[name].native_name
            chest_name, slot = native_name.rsplit(".", 1)
            active_slots_by_chest.setdefault(chest_name, set()).add(int(slot))

        for chest_name, active_slots in active_slots_by_chest.items():
            with self.subTest(chest=chest_name):
                self.assertEqual(set(range(len(active_slots))), active_slots)

    def test_chest_names_do_not_call_locations_items(self) -> None:
        for name in ritual_locations.CHEST_CANDIDATES:
            self.assertNotIn(" Item #", name)
            self.assertRegex(name, r" #[1-4]$")

    def test_location_ids_valid(self) -> None:
        """Test that all locations have valid IDs"""
        locations = list(self.multiworld.get_locations(self.player))
        for location in locations:
            if location.address:  # Only check locations with actual IDs
                self.assertGreater(location.address, 0,
                                  f"Location {location.name} should have valid ID")

    def test_locations_have_regions(self) -> None:
        """Test that all locations are assigned to valid regions"""
        locations = list(self.multiworld.get_locations(self.player))
        for location in locations:
            self.assertIsNotNone(location.parent_region,
                               f"Location {location.name} should have a parent region")
