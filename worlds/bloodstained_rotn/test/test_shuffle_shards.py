from .bases import BloodstainedTestBase
from .. import items as ritual_items
from .. import locations as ritual_locations


class TestShuffleShardsDefault(BloodstainedTestBase):
    def test_shards_are_shuffled_by_default(self) -> None:
        item_names = {
            item.name for item in self.multiworld.itempool
            if item.player == self.player
        }
        location_names = {
            location.name for location in self.multiworld.get_locations(self.player)
        }

        self.assertTrue(ritual_items.SHARD_ITEMS.keys() <= item_names)
        expected_locations = ritual_locations.ENEMY_LOCATIONS.keys() - {"IGA - Insatiable"}
        self.assertTrue(expected_locations <= location_names)

    def test_scripted_breeder_reward_is_a_shuffled_location(self) -> None:
        location = self.multiworld.get_location("Breeder - Familiar: Archer", self.player)

        self.assertEqual(location.address, 0xB15B2)
        self.assertEqual(location.parent_region.name, "check:FamiliaArcher_Shard")


class TestShuffleShardsOff(BloodstainedTestBase):
    options = {
        "shuffle_shards": False,
    }

    def test_shard_items_and_locations_are_not_created(self) -> None:
        item_names = {
            item.name for item in self.multiworld.itempool
            if item.player == self.player
        }
        location_names = {
            location.name for location in self.multiworld.get_locations(self.player)
        }

        self.assertTrue(ritual_items.SHARD_ITEMS.keys().isdisjoint(item_names))
        self.assertTrue(ritual_locations.ENEMY_LOCATIONS.keys().isdisjoint(location_names))
