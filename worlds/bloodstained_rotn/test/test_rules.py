from BaseClasses import CollectionState
from .bases import BloodstainedTestBase


class TestRulesSet(BloodstainedTestBase):
    """Test that rules are properly set for locations and entrances"""

    def test_dimension_shift_access(self) -> None:
        """Test that locations requiring Dimension Shift need Dimension Shift"""
        # From rules.py, Treasurebox_SAN003_1 requires Dimension Shift OR Reflector Ray
        self.assertAccessDependency(
            [self.world.active_chest_locations_for("Treasurebox_SAN003_1")[0]],
            [["Dimension Shift"], ["Reflector Ray"]],
            only_check_listed=True,
        )

    def test_gdn006_1_requires_dimension_shift_or_craftwork(self) -> None:
        """Test that Treasurebox_GDN006_1 requires Dimension Shift OR Craftwork"""
        self.assertAccessDependency(
            [self.world.active_chest_locations_for("Treasurebox_GDN006_1")[0]],
            [["Dimension Shift"], ["Craftwork"]],
            only_check_listed=True,
        )

    def test_craftwork_top_room_accepts_craftwork_or_height(self) -> None:
        """The movable boss-room pillar is an alternative to vertical movement."""
        location_name = self.world.active_chest_locations_for("Treasurebox_SAN014_1")[0]

        empty_state = CollectionState(self.multiworld)
        self.assertFalse(empty_state.can_reach(location_name, "Location", self.player))

        craftwork_state = CollectionState(self.multiworld)
        craftwork_state.collect(self.get_item_by_name("Craftwork"))
        self.assertTrue(craftwork_state.can_reach(location_name, "Location", self.player))

        height_state = CollectionState(self.multiworld)
        height_state.collect(self.get_item_by_name("Double Jump"))
        self.assertTrue(height_state.can_reach(location_name, "Location", self.player))

    def test_starting_area_accessible(self) -> None:
        """Test that starting area (m01SIP_000) is accessible without any items"""
        state = CollectionState(self.multiworld)
        location_name = self.world.active_chest_locations_for("Treasurebox_SIP000_Tutorial")[0]
        location = self.multiworld.get_location(location_name, self.player)
        self.assertTrue(location.can_reach(state),
                       "Starting area should be accessible without items")

    def test_corner_near_warp_chests_require_vertical_movement(self) -> None:
        """The two elevated SIP024 chests cannot be reached with an empty inventory."""
        state = CollectionState(self.multiworld)

        for location_name in (
            "GM - Corner Near Warp - Left Chest #1",
            "GM - Corner Near Warp - Right Chest #1",
        ):
            with self.subTest(location=location_name):
                location = self.multiworld.get_location(location_name, self.player)
                self.assertFalse(
                    location.can_reach(state),
                    f"{location_name} should require vertical movement",
                )

    def test_giant_dullahammer_head_requires_the_scripted_den_route(self) -> None:
        location_name = self.world.location_name_to_id.keys()
        giant_dullahammer = next(name for name in location_name if name.startswith("Giant Dullahammer Head -"))

        zangetsuto_only = CollectionState(self.multiworld)
        zangetsuto_only.collect(self.get_item_by_name("Zangetsuto"))
        self.assertFalse(
            zangetsuto_only.can_reach(giant_dullahammer, "Location", self.player),
            "Zangetsuto alone must not bypass Gebel and the Den portal",
        )

        complete_state = CollectionState(self.multiworld)
        self.collect_all_but([], complete_state)
        self.assertTrue(
            complete_state.can_reach(giant_dullahammer, "Location", self.player),
            "The split Giant Dullahammer Head check should be reachable through the complete route",
        )

    def test_harrier_requires_vertical_movement_and_trap_protection_or_speed(self) -> None:
        location_name = "Harrier - Accelerator"
        relevant_items = {
            "High Jump",
            "Invert",
            "Dimension Shift",
            "Reflector Ray",
            "Aegis Plate",
            "Accelerator",
        }
        passing_sets = (
            {"High Jump", "Aegis Plate"},
            {"Invert", "Accelerator"},
            {"Dimension Shift", "Aegis Plate"},
            {"Reflector Ray", "Accelerator"},
        )
        for present in passing_sets:
            state = CollectionState(self.multiworld)
            self.collect_all_but(relevant_items - present, state)
            with self.subTest(present=sorted(present)):
                self.assertTrue(state.can_reach(location_name, "Location", self.player))

        failing_sets = (
            {"High Jump"},
            {"Dimension Shift", "Reflector Ray"},
            {"Aegis Plate"},
            {"Accelerator"},
        )
        for present in failing_sets:
            state = CollectionState(self.multiworld)
            self.collect_all_but(relevant_items - present, state)
            with self.subTest(present=sorted(present)):
                self.assertFalse(state.can_reach(location_name, "Location", self.player))

    def test_orlok_dracule_requires_99_percent_map_access_proxy(self) -> None:
        location_name = "Orlok Dracule - Standstill"
        relevant_items = {
            "Deep Sinker",
            "Aqua Stream",
            "High Jump",
            "Invert",
            "Dimension Shift",
            "Aegis Plate",
        }
        passing_sets = (
            {"Dimension Shift", "Deep Sinker"},
            {"Dimension Shift", "Aqua Stream"},
            {"Dimension Shift", "Invert"},
            {"Aegis Plate", "Invert"},
            {"Aegis Plate", "Deep Sinker", "High Jump"},
        )
        for present in passing_sets:
            state = CollectionState(self.multiworld)
            self.collect_all_but(relevant_items - present, state)
            with self.subTest(present=sorted(present)):
                self.assertTrue(state.can_reach(location_name, "Location", self.player))

        failing_sets = (
            {"Dimension Shift"},
            {"Aegis Plate", "Deep Sinker"},
            {"Aegis Plate", "Aqua Stream", "High Jump"},
            {"Deep Sinker", "High Jump"},
        )
        for present in failing_sets:
            state = CollectionState(self.multiworld)
            self.collect_all_but(relevant_items - present, state)
            with self.subTest(present=sorted(present)):
                self.assertFalse(state.can_reach(location_name, "Location", self.player))

        state = CollectionState(self.multiworld)
        self.collect_all_but({"Silver Bromide"}, state)
        self.assertFalse(state.can_reach(location_name, "Location", self.player))

    def test_celestes_key_gates_celestes_room(self) -> None:
        without_key = CollectionState(self.multiworld)
        self.collect_all_but({"Celeste's Key"}, without_key)
        self.assertFalse(without_key.can_reach("BKR_003_0_0_RIGHT", "Region", self.player))

        with_key = CollectionState(self.multiworld)
        self.collect_all_but(set(), with_key)
        self.assertTrue(with_key.can_reach("BKR_003_0_0_RIGHT", "Region", self.player))

    def test_all_state_can_reach_everything(self) -> None:
        """Override to skip - already tested in base"""
        pass

    def test_empty_state_can_reach_something(self) -> None:
        """Override to skip - already tested in base"""
        pass

    def test_fill(self) -> None:
        """Override to skip - already tested in base"""
        pass
