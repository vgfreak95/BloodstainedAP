import json
import unittest
from pathlib import Path

from rule_builder.rules import Has, HasAny, True_

from .. import items, locations, logic
from ..content_expansion import EQUIPMENT_ITEMS
from ..tracker_export import (
    TrackerLocationType,
    _item_identifier_bindings,
    _native_item_id,
    _native_traversal_items,
    _paid_dlc_item_bindings,
    _progressive_item_bindings,
    build_tracker_data,
    get_tracker_coverage,
    render_tracker_data_header,
)


class TrackerExportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = build_tracker_data()

    def test_exports_minimap_room_geometry(self) -> None:
        rooms = {room.name: room for room in self.data.rooms}

        self.assertEqual(len(rooms), 620)
        self.assertEqual((rooms["m01SIP_000"].x, rooms["m01SIP_000"].z), (2, 0))
        self.assertEqual((rooms["m01SIP_000"].width, rooms["m01SIP_000"].height), (2, 1))
        self.assertEqual(rooms["m01SIP_000"].hidden_cells, ())
        self.assertFalse(rooms["m01SIP_000"].out_of_map)
        self.assertEqual(rooms["m08TWR_018"].x, 78)
        self.assertEqual(rooms["m08TWR_018"].hidden_cells, (2, 3, 6, 7, 30, 31, 34, 35))
        self.assertEqual(
            rooms["m11UGD_013"].hidden_cells,
            (1, 2, 3, 7, 8, 13, 17, 18, 22, 23, 24, 26, 27, 28, 29, 30),
        )

    def test_classifies_breakable_walls_separately(self) -> None:
        exported_locations = {location.name: location for location in self.data.locations}
        wall_name = locations.INTERNAL_LOCATION_NAMES["Wall_SIP009_1"]
        chest_name = locations.INTERNAL_LOCATION_NAMES["Treasurebox_SIP002_1.0"]

        self.assertEqual(exported_locations[wall_name].type, TrackerLocationType.WALL)
        self.assertAlmostEqual(exported_locations[wall_name].map_x, 60.0 / 1260.0)
        self.assertAlmostEqual(exported_locations[wall_name].map_z, 1200.0 / 720.0)
        self.assertEqual(exported_locations[chest_name].type, TrackerLocationType.CHEST)
        self.assertAlmostEqual(exported_locations[chest_name].map_x, 300.0 / 1260.0)
        self.assertAlmostEqual(exported_locations[chest_name].map_z, 60.0 / 720.0)
        self.assertTrue(exported_locations[chest_name].has_map_position)
        self.assertTrue(exported_locations[chest_name].prefer_native_marker)

        hidden_chest_name = locations.INTERNAL_LOCATION_NAMES["Treasurebox_PureMiriam_Hair.0"]
        self.assertAlmostEqual(exported_locations[hidden_chest_name].map_x, 4860.0 / 1260.0)
        self.assertAlmostEqual(exported_locations[hidden_chest_name].map_z, 1260.0 / 720.0)
        self.assertTrue(exported_locations[hidden_chest_name].has_map_position)

        village_chest_name = locations.INTERNAL_LOCATION_NAMES["Treasurebox_VIL006_4.0"]
        self.assertAlmostEqual(exported_locations[village_chest_name].map_x, 6030.0 / 1260.0)
        self.assertAlmostEqual(exported_locations[village_chest_name].map_z, 1140.0 / 720.0)
        self.assertTrue(exported_locations[village_chest_name].has_map_position)

        hidden_room_left = locations.INTERNAL_LOCATION_NAMES["Treasurebox_SIP025_1.0"]
        hidden_room_right = locations.INTERNAL_LOCATION_NAMES["Treasurebox_SIP025_2.0"]
        self.assertAlmostEqual(exported_locations[hidden_room_left].map_x, 540.0 / 1260.0)
        self.assertAlmostEqual(exported_locations[hidden_room_right].map_x, 1003.0 / 1260.0)
        self.assertAlmostEqual(exported_locations[hidden_room_left].map_z, 60.0 / 720.0)
        self.assertAlmostEqual(exported_locations[hidden_room_right].map_z, 60.0 / 720.0)
        self.assertTrue(exported_locations[hidden_room_left].has_map_position)
        self.assertTrue(exported_locations[hidden_room_right].has_map_position)

        synthetic_capacity_pickups = {
            "Treasurebox_ENT014_2.0": (1740.0 / 1260.0, 60.0 / 720.0),
            "Treasurebox_ENT014_3.0": (790.0 / 1260.0, 780.0 / 720.0),
            "Treasurebox_GDN002_1.0": (180.0 / 1260.0, 600.0 / 720.0),
        }
        for native_name, (map_x, map_z) in synthetic_capacity_pickups.items():
            with self.subTest(location=native_name):
                location_name = locations.INTERNAL_LOCATION_NAMES[native_name]
                location = exported_locations[location_name]
                self.assertAlmostEqual(location.map_x, map_x)
                self.assertAlmostEqual(location.map_z, map_z)
                self.assertTrue(location.has_map_position)

    def test_breakable_wall_positions_fit_their_rooms(self) -> None:
        rooms = {room.name: room for room in self.data.rooms}

        for location in self.data.locations:
            if location.type != TrackerLocationType.WALL:
                continue
            with self.subTest(location=location.name):
                room = rooms[location.room]
                self.assertGreaterEqual(location.map_x, 0.0)
                self.assertLessEqual(location.map_x, room.width)
                self.assertGreaterEqual(location.map_z, 0.0)
                self.assertLessEqual(location.map_z, room.height)

    def test_synthetic_chest_positions_fit_their_rooms(self) -> None:
        rooms = {room.name: room for room in self.data.rooms}

        for location in self.data.locations:
            if location.type != TrackerLocationType.CHEST or not location.has_map_position:
                continue
            with self.subTest(location=location.name):
                room = rooms[location.room]
                self.assertGreaterEqual(location.map_x, 0.0)
                self.assertLess(location.map_x, room.width)
                self.assertGreaterEqual(location.map_z, 0.0)
                self.assertLess(location.map_z, room.height)

        exported_locations = {location.name: location for location in self.data.locations}
        for native_name in ("Treasurebox_VIL008_1.0", "Treasurebox_VIL008_2.0"):
            with self.subTest(location=native_name):
                location_name = locations.INTERNAL_LOCATION_NAMES[native_name]
                location = exported_locations[location_name]
                self.assertAlmostEqual(location.map_x, 4900.0 / 1260.0)
                self.assertAlmostEqual(location.map_z, 0.5)

    def test_capacity_pickups_have_synthetic_map_positions(self) -> None:
        position_path = Path(__file__).resolve().parent.parent / "data" / "TrackerChestPositions.json"
        position_rows = json.loads(position_path.read_text(encoding="utf-8"))
        capacity_pickups = {
            native_name
            for native_name, row in position_rows.items()
            if row.get("source_actor_class", row.get("actor_class"))
            in {"HPMaxUp_C", "MPMaxUp_C", "BulletMaxUp_C"}
        }
        exported_locations = {location.name: location for location in self.data.locations}

        self.assertEqual(len(capacity_pickups), 55)
        for native_name in capacity_pickups:
            with self.subTest(location=native_name):
                location_name = locations.INTERNAL_LOCATION_NAMES[f"{native_name}.0"]
                self.assertTrue(exported_locations[location_name].has_map_position)

    def test_every_in_map_chest_has_a_static_fallback_position(self) -> None:
        rooms = {room.name: room for room in self.data.rooms}
        native_only_exceptions = {
            # These two Galleon actors are spawned outside the extracted room sublevels. Their stock native map
            # widgets remain the authoritative source until their runtime transforms are captured.
            "Treasurebox_SIP007_1",
            "Treasurebox_SIP007_2",
        }
        native_names_by_id = {
            location.id: location.native_name for location in locations.ALL_RITUAL_LOCATIONS.values()
        }
        missing: set[str] = set()
        for location in self.data.locations:
            if location.type != TrackerLocationType.CHEST or rooms[location.room].out_of_map:
                continue
            native_name = native_names_by_id[location.id]
            physical_name = native_name.rsplit(".", 1)[0]
            if not location.has_map_position and physical_name not in native_only_exceptions:
                missing.add(physical_name)

        self.assertEqual(missing, set())

        exported_locations = {location.name: location for location in self.data.locations}
        for native_name, expected_x, expected_z in (
            ("Treasurebox_TWR018_2.0", 2280.0, 980.0),
            ("Treasurebox_TWR018_6.0", 1181.000244140625, 978.0),
        ):
            with self.subTest(location=native_name):
                location = exported_locations[locations.INTERNAL_LOCATION_NAMES[native_name]]
                self.assertAlmostEqual(location.map_x, expected_x / 1260.0)
                self.assertAlmostEqual(location.map_z, expected_z / 720.0)
                self.assertTrue(location.has_map_position)
                if native_name == "Treasurebox_TWR018_2.0":
                    self.assertFalse(location.prefer_native_marker)
                else:
                    self.assertTrue(location.prefer_native_marker)

        # This Twin Dragons chest inherits a rotated/translated actor transform. Its extracted X projects two
        # rooms to the right of the physical platform, so the explicit room-local map override is authoritative.
        metal_platform_chest = exported_locations[
            locations.INTERNAL_LOCATION_NAMES["Treasurebox_TWR017_4.0"]
        ]
        self.assertAlmostEqual(metal_platform_chest.map_x, 3486.8173828125 / 1260.0 - 2.0)
        self.assertAlmostEqual(metal_platform_chest.map_z, 60.0 / 720.0)
        self.assertTrue(metal_platform_chest.has_map_position)

    def test_all_referenced_rooms_have_minimap_geometry(self) -> None:
        regions_without_rooms, missing_room_geometry = get_tracker_coverage(self.data)

        self.assertTrue(regions_without_rooms)
        self.assertEqual(missing_room_geometry, ())

    def test_native_traversal_ids_include_items_and_shards(self) -> None:
        native_items = dict(_native_traversal_items(self.data))

        self.assertEqual(native_items["Demoniccapture"], "Craftwork")
        self.assertEqual(native_items["Doublejump"], "Double Jump")
        self.assertEqual(native_items["Silverbromide"], "Silver Bromide")

    def test_scripted_transitions_are_derived_events(self) -> None:
        model = logic.build_logic_model("normal")
        events = {event.name: event for event in model.events}

        self.assertEqual(events[logic.DEN_PORTAL_OPEN].source, "check:N1012")
        self.assertEqual(events[logic.DEN_PORTAL_OPEN].rule, Has("Zangetsuto"))
        self.assertEqual(events[logic.JOURNEY_AVAILABLE].source, "BIG_000_START")

        den_edges = [edge for edge in model.edges if edge.target == "BIG_000_START"]
        journey_edges = [edge for edge in model.edges if edge.target == "JRN_000_START"]
        self.assertTrue(den_edges)
        self.assertTrue(journey_edges)
        self.assertTrue(all(edge.rule == Has(logic.DEN_PORTAL_OPEN) for edge in den_edges))
        self.assertTrue(all(edge.rule == Has(logic.JOURNEY_AVAILABLE) for edge in journey_edges))

    def test_gebels_glasses_uses_the_successful_gebel_outcome(self) -> None:
        model = logic.build_logic_model("normal")
        glasses_region = logic.check_region_name("Treasurebox_VIL005_1")
        glasses_edges = [edge for edge in model.edges if edge.target == glasses_region]

        self.assertTrue(glasses_edges)
        self.assertTrue(all(edge.rule == Has(logic.DEN_PORTAL_OPEN) for edge in glasses_edges))

        exported_locations = [
            location
            for location in self.data.locations
            if location.name.startswith("AV - Gebel's Glasses Chest")
        ]
        self.assertEqual(len(exported_locations), 4)
        glasses_region_index = exported_locations[0].region
        incoming_edges = [edge for edge in self.data.entrances if edge.target == glasses_region_index]
        den_portal_item = self.data.rule_graph.items.index(logic.DEN_PORTAL_OPEN)
        self.assertTrue(incoming_edges)
        self.assertTrue(
            all(
                self.data.rule_graph.requirements[
                    self.data.rule_graph.nodes[edge.rule].operand_offset
                ].item == den_portal_item
                for edge in incoming_edges
            )
        )

    def test_above_drawbridge_checks_require_visible_vertical_movement(self) -> None:
        model = logic.build_logic_model("normal")
        expected_rule = HasAny("High Jump", "Invert")

        for internal_name in ("Treasurebox_VIL008_1", "Treasurebox_VIL008_2"):
            check_region = logic.check_region_name(internal_name)
            check_edges = [edge for edge in model.edges if edge.target == check_region]
            self.assertTrue(check_edges)
            self.assertTrue(all(edge.rule == expected_rule for edge in check_edges))

        exported_locations = [
            location
            for location in self.data.locations
            if location.name.startswith("AV - Above Drawbridge - Chest")
        ]
        self.assertEqual(len(exported_locations), 8)
        for region_index in {location.region for location in exported_locations}:
            incoming_edges = [edge for edge in self.data.entrances if edge.target == region_index]
            self.assertTrue(incoming_edges)
            self.assertTrue(all(edge.rule != 0 for edge in incoming_edges))

    def test_orlok_dracule_uses_99_percent_map_access_proxy(self) -> None:
        model = logic.build_logic_model("normal")
        branches = [
            Has("Silver Bromide")
            & Has("Dimension Shift")
            & HasAny("Invert", "Deep Sinker", "Aqua Stream"),
            Has("Silver Bromide") & Has("Aegis Plate") & Has("Invert"),
            Has("Silver Bromide") & Has("Aegis Plate") & Has("Deep Sinker") & Has("High Jump"),
        ]
        expected_rule = branches[0]
        for branch in branches[1:]:
            expected_rule |= branch

        od_region = logic.check_region_name("N2012")
        od_edges = [edge for edge in model.edges if edge.target == od_region]
        self.assertEqual(len(od_edges), 2)
        self.assertTrue(all(edge.rule == expected_rule for edge in od_edges))

        exported_location = next(
            location for location in self.data.locations if location.name == "Orlok Dracule - Standstill"
        )
        incoming_edges = [
            edge for edge in self.data.entrances if edge.target == exported_location.region
        ]
        self.assertEqual(len(incoming_edges), 2)
        self.assertTrue(all(edge.rule != 0 for edge in incoming_edges))

    def test_first_chandelier_chests_share_one_physical_identity_across_all_layers(self) -> None:
        expected = {
            "Treasurebox_ENT002_1.0": (
                "ENT - First Chandelier Room - Right Chest #1",
                0xB1042,
                2280.0,
                960.0,
                False,
            ),
            "Treasurebox_ENT002_2.0": (
                "ENT - First Chandelier Room - Left Chest #1",
                0xB1041,
                210.0,
                960.0,
                False,
            ),
            "Treasurebox_ENT002_3.0": (
                "ENT - First Chandelier Room - Top Chest #1",
                0xB1292,
                2040.0,
                2220.0,
                True,
            ),
        }
        exported_locations = {location.id: location for location in self.data.locations}
        model = logic.build_logic_model("normal")

        for native_name, (display_name, location_id, map_x, map_z, needs_vertical_movement) in expected.items():
            with self.subTest(location=native_name):
                self.assertEqual(locations.INTERNAL_LOCATION_NAMES[native_name], display_name)
                self.assertEqual(locations.LOCATION_NAME_TO_ID[display_name], location_id)

                exported = exported_locations[location_id]
                self.assertEqual(exported.name, display_name)
                self.assertAlmostEqual(exported.map_x, map_x / 1260.0)
                self.assertAlmostEqual(exported.map_z, map_z / 720.0)

                check_region = logic.check_region_name(native_name.rsplit(".", 1)[0])
                incoming_edges = [edge for edge in model.edges if edge.target == check_region]
                self.assertTrue(incoming_edges)
                if needs_vertical_movement:
                    self.assertTrue(all(edge.rule != True_() for edge in incoming_edges))
                else:
                    self.assertTrue(all(edge.rule == True_() for edge in incoming_edges))

        published_ids = {
            "Treasurebox_ENT002_1": (0xB1042, 0xB1354, 0xB1355, 0xB1356),
            "Treasurebox_ENT002_2": (0xB1041, 0xB134E, 0xB134F, 0xB1350),
            "Treasurebox_ENT002_3": (0xB1292, 0xB1351, 0xB1352, 0xB1353),
        }
        for native_base, protocol_ids in published_ids.items():
            for slot, protocol_id in enumerate(protocol_ids):
                native_name = f"{native_base}.{slot}"
                display_name = locations.INTERNAL_LOCATION_NAMES[native_name]
                with self.subTest(location=native_name, protocol_id=protocol_id):
                    self.assertEqual(locations.LOCATION_NAME_TO_ID[display_name], protocol_id)

    def test_dian_cecht_bell_chests_use_the_static_pak_resting_positions(self) -> None:
        exported_locations = {location.name: location for location in self.data.locations}
        expected = {
            "Treasurebox_SAN019_3.0": (1320.0, 120.0),
            "Treasurebox_SAN021_4.0": (1260.0, 420.0),
        }

        for native_name, (map_x, map_z) in expected.items():
            with self.subTest(location=native_name):
                location_name = locations.INTERNAL_LOCATION_NAMES[native_name]
                location = exported_locations[location_name]
                self.assertAlmostEqual(location.map_x, map_x / 1260.0)
                self.assertAlmostEqual(location.map_z, map_z / 720.0)
                self.assertTrue(location.has_map_position)
                self.assertFalse(location.prefer_native_marker)

    def test_train_chests_use_actor_derived_horizontal_positions(self) -> None:
        exported_locations = {location.name: location for location in self.data.locations}
        # The train's moving set changes runtime world transforms, but its extracted actor X coordinates still
        # match the native map grid. Keep the audited vertical adjustments without inventing train-only X offsets.
        expected = {
            "Treasurebox_TRN002_1.0": (7.333333, 1.5),
            "Treasurebox_TRN002_2.0": (7.761905, 1.5),
            "Treasurebox_TRN002_3.0": (10080.0 / 1260.0, 0.5),
            "Treasurebox_TRN002_4.0": (19680.0 / 1260.0, 1.5),
            "Treasurebox_TRN002_5.0": (12150.0 / 1260.0, 0.25),
        }

        for native_name, (map_x, map_z) in expected.items():
            with self.subTest(location=native_name):
                location_name = locations.INTERNAL_LOCATION_NAMES[native_name]
                location = exported_locations[location_name]
                self.assertAlmostEqual(location.map_x, map_x)
                self.assertAlmostEqual(location.map_z, map_z)
                self.assertTrue(location.has_map_position)
                self.assertFalse(location.prefer_native_marker)

    def test_ap_specific_enemy_checks_are_not_merged(self) -> None:
        model = logic.build_logic_model("normal")

        self.assertIn("check:N3090_Shard", model.generated_checks)
        self.assertIn("check:N3126_Shard", model.generated_checks)
        self.assertNotEqual(
            logic.check_region_name("N3090"),
            logic.check_region_name("N3126"),
        )

    def test_iga_check_adds_zangetsuto_to_extracted_movement(self) -> None:
        model = logic.build_logic_model("normal")
        iga_edges = [
            edge
            for edge in model.edges
            if edge.target == logic.check_region_name("N2013")
        ]
        extracted_rule = logic.requirement_rule(
            logic.ROOM_REQUIREMENTS["m06KNG_020"]["KNG_020_0_0_LEFT_BOTTOM"]["N2013"]
        )

        self.assertTrue(iga_edges)
        self.assertTrue(all(edge.rule == (extracted_rule & Has("Zangetsuto")) for edge in iga_edges))

    def test_cross_area_special_rooms_only_use_extracted_transitions(self) -> None:
        model = logic.build_logic_model("normal")

        self.assertTrue(all(not edge.source.startswith("m") for edge in model.edges))
        self.assertTrue(all(not edge.target.startswith("m") for edge in model.edges))
        self.assertFalse(
            any(edge.source.startswith("SND_020") and edge.target.startswith("JRN_") for edge in model.edges)
        )
        dead_lands_edges = [edge for edge in model.edges if edge.target == "K2C_000_START"]
        self.assertTrue(dead_lands_edges)
        self.assertTrue(all(edge.rule == Has("Crown of Creation") for edge in dead_lands_edges))

    def test_tracker_exports_the_same_derived_events(self) -> None:
        event_items = {self.data.rule_graph.items[event.item] for event in self.data.events}

        self.assertEqual(event_items, {logic.DEN_PORTAL_OPEN, logic.JOURNEY_AVAILABLE, logic.VICTORY})
        header = render_tracker_data_header(self.data)
        self.assertIn(f"std::array<EventData, {len(self.data.events)}> EVENTS", header)

    def test_backer_room_keys_gate_the_doors_not_the_contents(self) -> None:
        model = logic.build_logic_model("normal")
        edge_rules = {(edge.source, edge.target): edge.rule for edge in model.edges}

        locked_doors = {
            ("GDN_006_0_0_LEFT", "BKR_001_0_0_RIGHT"): Has("Warhorse's Key"),
            ("KNG_013_0_1_RIGHT", "BKR_002_0_0_LEFT"): Has("Millionaire's Key"),
            ("LIB_036_0_0_LEFT", "BKR_003_0_0_RIGHT"): Has("Celeste's Key"),
            ("JPN_011_0_2_LEFT", "BKR_004_0_0_RIGHT"): Has("Carpenter's Key"),
        }
        for door, key_rule in locked_doors.items():
            with self.subTest(door=door):
                self.assertEqual(edge_rules[door], key_rule)
                self.assertEqual(edge_rules[(door[1], door[0])], True_())

        inside_checks = {
            ("BKR_001_0_0_RIGHT", logic.check_region_name("N3107")),
            ("BKR_002_0_0_LEFT", logic.check_region_name("N3058")),
            ("BKR_002_0_0_LEFT", logic.check_region_name("N3108")),
            ("BKR_003_0_0_RIGHT", logic.check_region_name("FamiliaIgniculus")),
            ("BKR_004_0_0_RIGHT", logic.check_region_name("N3106_1ST_Treasure")),
            ("BKR_004_0_0_RIGHT", logic.check_region_name("N3106_2ND_Treasure")),
            ("BKR_004_0_0_RIGHT", logic.check_region_name("N3057")),
            ("BKR_004_0_0_RIGHT", logic.check_region_name("N3106")),
        }
        for check in inside_checks:
            with self.subTest(check=check):
                self.assertEqual(edge_rules[check], True_())

    def test_exports_every_item_and_location_protocol_binding(self) -> None:
        header = render_tracker_data_header(self.data)

        self.assertIn(
            f"std::array<ItemIdentifierBinding, {len(items.STANDARD_RITUAL_ITEMS)}> ITEM_BINDINGS", header
        )
        self.assertIn(
            f"std::array<ProgressiveItemBinding, {len(items.PROGRESSIVE_ITEM_LEVELS)}> "
            "PROGRESSIVE_ITEM_BINDINGS",
            header,
        )
        self.assertIn(
            f"std::array<IdentifierBinding, {len(locations.ALL_RITUAL_LOCATIONS)}> LOCATION_BINDINGS", header
        )
        self.assertIn('ItemIdentifierBinding{725005ull, "Potion", "Potion"}', header)
        self.assertIn('ItemIdentifierBinding{725676ull, "PoisonSpikeShoes2", "Oleanders Lv2"}', header)
        self.assertIn('ItemIdentifierBinding{725714ull, "LightSaber", "Encrypted Orchid Lv1"}', header)
        self.assertIn('ItemIdentifierBinding{725704ull, "SwordWhip", "Sword Whip"}', header)
        self.assertIn('ItemIdentifierBinding{725823ull, "ribbon", "Ribbon"}', header)
        self.assertIn('ItemIdentifierBinding{725937ull, "MonarchCrown", "Crown of Creation"}', header)
        self.assertIn('ItemIdentifierBinding{725520ull, "DiscountCard", "Discount Card"}', header)
        self.assertIn('ItemIdentifierBinding{725087ull, "Elfearcap", "Elf Ears"}', header)
        self.assertIn('ItemIdentifierBinding{725107ull, "WeightedRing", "Weighted Ring"}', header)
        self.assertIn('ItemIdentifierBinding{725536ull, "Doublejump", "Double Jump"}', header)
        self.assertIn(
            'ProgressiveItemBinding{725945ull, "Progressive Encrypted Orchid", 21u, 3u}',
            header,
        )
        self.assertIn('    "LightSaber2",', header)
        self.assertIn('IdentifierBinding{725005ull, "Treasurebox_SIP000_Tutorial.0"}', header)
        self.assertIn('IdentifierBinding{725057ull, "Treasurebox_ENT002_2.0"}', header)
        self.assertIn('IdentifierBinding{725058ull, "Treasurebox_ENT002_1.0"}', header)
        self.assertIn('IdentifierBinding{725650ull, "Treasurebox_ENT002_3.0"}', header)

    def test_every_expanded_equipment_item_uses_its_native_catalog_id(self) -> None:
        for _item_id, display_name, native_id, _category, _buy_price in EQUIPMENT_ITEMS:
            with self.subTest(item=display_name):
                self.assertEqual(_native_item_id(display_name), native_id)

    def test_every_ap_item_has_unique_native_and_display_identifiers(self) -> None:
        bindings = _item_identifier_bindings()

        self.assertEqual(len(bindings), len(items.STANDARD_RITUAL_ITEMS))
        self.assertEqual(len({item_id for item_id, _native, _display in bindings}), len(bindings))
        self.assertEqual(len({native for _item_id, native, _display in bindings}), len(bindings))
        self.assertEqual(len({display for _item_id, _native, display in bindings}), len(bindings))
        self.assertIn((725823, "ribbon", "Ribbon"), bindings)
        self.assertIn((725536, "Doublejump", "Double Jump"), bindings)
        self.assertIn((725520, "DiscountCard", "Discount Card"), bindings)

    def test_progressive_bindings_cover_every_levelled_equipment_family(self) -> None:
        bindings = _progressive_item_bindings()

        self.assertEqual(len(bindings), 29)
        self.assertEqual(
            bindings[7],
            (725945, "Progressive Encrypted Orchid", ("LightSaber", "LightSaber2", "LightSaber3")),
        )
        self.assertEqual(len({item_id for item_id, _display, _levels in bindings}), len(bindings))
        self.assertEqual(
            {display_name for _item_id, display_name, _levels in bindings},
            set(items.PROGRESSIVE_ITEM_LEVELS),
        )

    def test_exports_paid_dlc_entitlement_metadata(self) -> None:
        bindings = _paid_dlc_item_bindings()
        header = render_tracker_data_header(self.data)

        self.assertEqual(len(bindings), 32)
        self.assertEqual(bindings[0], (725704, "SwordWhip", "DLC_0002", "WEAPON", False))
        self.assertIn((725906, "NeverSatisfied", "DLC_0002", "TRIGGERSHARD", True), bindings)
        self.assertIn((725907, "Scythe", "DLC_0009", "WEAPON", False), bindings)
        self.assertIn((725936, "SakuraRain", "DLC_0011", "TRIGGERSHARD", True), bindings)
        self.assertIn("std::array<PaidDlcItemBinding, 32> PAID_DLC_ITEM_BINDINGS", header)
        self.assertIn('IdentifierBinding{725688ull, "N2013_Shard"}', header)

    def test_generated_python_sources_name_their_generator(self) -> None:
        world_directory = Path(__file__).resolve().parent.parent
        generated_sources = {
            world_directory / "generated" / "items.py": "generators/items_generator.py",
            world_directory / "generated" / "locations.py": "generators/locations_generator.py",
            world_directory / "generated" / "regions.py": "generators/regions_generator.py",
            world_directory / "generated" / "rules.py": "generators/rules_generator.py",
            world_directory / "generated" / "enemies.py": "generators/rules_generator.py",
            world_directory / "generated" / "rules_location.py": "generators/rules_generator.py",
            world_directory / "generated" / "enemy_regions.py": "generators/rules_generator.py",
            world_directory / "generators" / "regions_here.py": "generators/regions_generator.py",
        }

        for source_path, generator_name in generated_sources.items():
            with self.subTest(source=source_path.name):
                first_line = source_path.read_text(encoding="utf-8").splitlines()[0]
                self.assertIn(generator_name, first_line)
                self.assertIn("Do not edit by hand", first_line)


if __name__ == "__main__":
    unittest.main()
