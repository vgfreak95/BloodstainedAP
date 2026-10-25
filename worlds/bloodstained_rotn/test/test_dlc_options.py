from unittest.mock import patch

from .bases import BloodstainedTestBase
from .. import items as ritual_items
from .. import locations as ritual_locations
from ..content_policy import DLC_PACKS, DLC_PACKS_BY_OPTION


def pack_display_names(option_name: str, *, shards: bool) -> set[str]:
    pack = DLC_PACKS_BY_OPTION[option_name]
    native_ids = {
        item.native_id
        for item in pack.items
        if item.is_shard == shards
    }
    return {
        name
        for name, native_id in ritual_items.EXPANDED_NATIVE_ITEM_ID_BY_NAME.items()
        if native_id in native_ids
    }


def pool_replacement_names(item_names: set[str]) -> set[str]:
    result = set(item_names)
    for progressive_name, levels in ritual_items.PROGRESSIVE_ITEM_LEVELS.items():
        if set(levels) <= item_names:
            result.difference_update(levels)
            result.add(progressive_name)
    return result


def player_item_names(test: BloodstainedTestBase) -> set[str]:
    return {
        item.name
        for item in test.multiworld.itempool
        if item.player == test.player
    }


def selectable_starting_weapons(test: BloodstainedTestBase) -> set[str]:
    upper_bounds: list[int] = []
    with patch.object(
        test.world.random,
        "randint",
        side_effect=lambda lower, upper: upper_bounds.append(upper) or lower,
    ):
        ritual_items.get_random_starting_weapon(test.world)

    selected: set[str] = set()
    for index in range(upper_bounds[0] + 1):
        with patch.object(test.world.random, "randint", return_value=index):
            selected.add(ritual_items.get_random_starting_weapon(test.world))
    return selected


class TestDlcDefaults(BloodstainedTestBase):
    def test_default_pool_excludes_every_paid_dlc_item(self) -> None:
        self.assertTrue(ritual_items.DEFAULT_EXCLUDED_ITEM_NAMES.isdisjoint(player_item_names(self)))

    def test_iga_location_is_only_potential_by_default(self) -> None:
        self.assertEqual(ritual_locations.LOCATION_NAME_TO_ID["IGA - Insatiable"], 725688)
        self.assertNotIn(
            "IGA - Insatiable",
            {location.name for location in self.multiworld.get_locations(self.player)},
        )

    def test_starting_weapon_never_selects_disabled_dlc(self) -> None:
        self.assertTrue(
            ritual_items.DEFAULT_EXCLUDED_ITEM_NAMES.isdisjoint(selectable_starting_weapons(self))
        )


class DlcPackEnabledMixin:
    option_name = ""

    def test_enabled_pack_adds_its_equipment_and_shards(self) -> None:
        item_names = player_item_names(self)
        self.assertTrue(pool_replacement_names(pack_display_names(self.option_name, shards=False)) <= item_names)
        self.assertTrue(pack_display_names(self.option_name, shards=True) <= item_names)

        other_names = {
            name
            for pack in DLC_PACKS
            if pack.option_name != self.option_name
            for shards in (False, True)
            for name in pool_replacement_names(pack_display_names(pack.option_name, shards=shards))
        }
        self.assertTrue(other_names.isdisjoint(item_names))

    def test_starting_weapon_only_admits_enabled_pack_weapons(self) -> None:
        selected_paid_weapons = (
            selectable_starting_weapons(self) & ritual_items.DEFAULT_EXCLUDED_ITEM_NAMES
        )
        expected = {
            name
            for name in pool_replacement_names(pack_display_names(self.option_name, shards=False))
            if ritual_items.ALL_RITUAL_ITEMS[name].category == ritual_items.RitualItemCategory.WEAPON
        }
        self.assertEqual(selected_paid_weapons, expected)


class TestIgaBackPack(DlcPackEnabledMixin, BloodstainedTestBase):
    option_name = "iga_back_pack"
    options = {option_name: True}

    def test_iga_shard_location_is_active(self) -> None:
        self.assertIn(
            "IGA - Insatiable",
            {location.name for location in self.multiworld.get_locations(self.player)},
        )

    def test_iga_shard_requires_zangetsuto(self) -> None:
        self.assertAccessDependency(
            ["IGA - Insatiable"],
            [["Zangetsuto"]],
            only_check_listed=True,
        )


class TestSuccubusCosmeticPack(DlcPackEnabledMixin, BloodstainedTestBase):
    option_name = "succubus_cosmetic_pack"
    options = {option_name: True}


class TestMagicalGirlCosmeticPack(DlcPackEnabledMixin, BloodstainedTestBase):
    option_name = "magical_girl_cosmetic_pack"
    options = {option_name: True}


class TestJapanesqueCosmeticPack(DlcPackEnabledMixin, BloodstainedTestBase):
    option_name = "japanesque_cosmetic_pack"
    options = {option_name: True}


class TestAllDlcWithoutShardShuffle(BloodstainedTestBase):
    options = {
        "iga_back_pack": True,
        "succubus_cosmetic_pack": True,
        "magical_girl_cosmetic_pack": True,
        "japanesque_cosmetic_pack": True,
        "shuffle_shards": False,
    }

    def test_equipment_is_added_but_all_dlc_shards_and_iga_location_are_absent(self) -> None:
        item_names = player_item_names(self)
        all_equipment = {
            name
            for pack in DLC_PACKS
            for name in pack_display_names(pack.option_name, shards=False)
        }
        all_shards = {
            name
            for pack in DLC_PACKS
            for name in pack_display_names(pack.option_name, shards=True)
        }

        self.assertTrue(pool_replacement_names(all_equipment) <= item_names)
        self.assertTrue(all_shards.isdisjoint(item_names))
        self.assertNotIn(
            "IGA - Insatiable",
            {location.name for location in self.multiworld.get_locations(self.player)},
        )


class TestAllDlcEnabled(BloodstainedTestBase):
    options = {
        "iga_back_pack": True,
        "succubus_cosmetic_pack": True,
        "magical_girl_cosmetic_pack": True,
        "japanesque_cosmetic_pack": True,
    }

    def test_all_dlc_ids_are_unique_and_append_after_published_content(self) -> None:
        new_ids = sorted(
            data.id
            for name, data in ritual_items.STANDARD_RITUAL_ITEMS.items()
            if name in ritual_items.DEFAULT_EXCLUDED_ITEM_NAMES and data.id > 725906
        )
        self.assertEqual(new_ids, list(range(725907, 725937)))

    def test_enabled_equipment_expands_active_chest_capacity(self) -> None:
        expected_extra_chests = sum(len(pack.equipment) for pack in DLC_PACKS)
        self.assertEqual(
            len(self.world.active_chest_locations),
            ritual_locations.ACTIVE_CHEST_COUNT + expected_extra_chests,
        )

    def test_every_paid_dlc_item_is_in_the_pool(self) -> None:
        expected_names = pool_replacement_names(ritual_items.DEFAULT_EXCLUDED_ITEM_NAMES)
        self.assertTrue(expected_names <= player_item_names(self))
