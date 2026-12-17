"""Application service: coordinates API use cases through the existing game facade."""


class GameApiService:
    def __init__(self, facade):
        self.facade = facade

    def get_hero_classes(self):
        return self.facade.get_hero_classes()

    def get_starter_kit(self, hero_class):
        return hero_class.get_starter_kit(self.facade.catalog)

    def get_locations(self):
        return self.facade.get_locations()

    def get_tactics(self):
        return self.facade.tactics.items()

    def get_shop_items(self):
        return self.facade.get_shop_items()

    def get_heroes(self):
        return self.facade.get_heroes()

    def create_hero(self, name, class_code):
        return self.facade.create_hero(name, class_code)

    def get_hero(self, name):
        return self.facade.get_hero(name)

    def purchase(self, hero_name, item_code):
        return self.facade.buy(hero_name, item_code)

    def sale(self, hero_name, inventory_index):
        return self.facade.sell(hero_name, inventory_index)

    def equipment_change(self, hero_name, inventory_index):
        return self.facade.equip(hero_name, inventory_index)

    def expedition(self, hero_name, location_code, tactic_code, seed):
        return self.facade.explore(hero_name, location_code, tactic_code, seed)

    def get_journal(self, hero_name):
        return self.facade.get_journal(hero_name)

    def get_achievements(self, hero_name):
        return self.facade.get_achievements(hero_name)
