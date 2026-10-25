from .bases import BloodstainedTestBase


class TestBasicAccess(BloodstainedTestBase):
    """Test basic location access logic for Bloodstained"""

    def test_starting_region_accessible(self) -> None:
        """Test that the starting region has accessible locations"""
        starting_region = self.world.get_region("SIP_000_START")
        self.assertIsNotNone(starting_region, "Starting region should exist")

        location_name = self.world.active_chest_locations_for("Treasurebox_SIP000_Tutorial")[0]
        self.assertTrue(self.multiworld.state.can_reach(location_name, "Location", self.player),
                        "The starting logic node should reach a tutorial chest")

    def test_can_reach_tutorial_chest(self) -> None:
        """Test that the tutorial chest is reachable from the start"""
        location_name = self.world.active_chest_locations_for("Treasurebox_SIP000_Tutorial")[0]
        location = self.multiworld.get_location(location_name, self.player)
        self.assertTrue(location.can_reach(self.multiworld.state),
                       "Tutorial chest should be reachable from start")

    def test_item_pool_count(self) -> None:
        """Test that items are created in appropriate quantities"""
        items = [item for item in self.multiworld.itempool
                 if item.player == self.player]

        # Count progression items (should include weapons and important items)
        progression_items = [item for item in items if item.advancement]
        self.assertGreater(len(progression_items), 0,
                          "Should have progression items in pool")

        # Count filler items (ingredients, materials, etc.)
        filler_items = [item for item in items if item.filler]
        self.assertGreater(len(filler_items), 0,
                          "Should have filler items in pool")
