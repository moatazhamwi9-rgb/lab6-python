"""Interactive console for Lab 4."""
from rpg.lab4 import GameFacade
from rpg.combat import Outcome
from rpg.view import ConsoleView

VIEW = ConsoleView()


def choose(options, prompt="اختر رقم"):
    while True:
        print(prompt)
        for i, option in enumerate(options, 1):
            print(f"{i} - {option}")
        print("0 - رجوع")
        raw = input("> ").strip()
        if raw == "0":
            return None
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return int(raw) - 1
        print("اختيار غير صحيح.")


def main():
    game = GameFacade()
    print("=== لعبة المغامرات — اللابا الرابعة ===")
    while True:
        heroes = game.get_heroes()
        print("\n1 - إنشاء بطل")
        print("2 - اختيار بطل موجود")
        print("3 - عرض الإنجازات")
        print("0 - خروج")
        choice = input("> ").strip()
        if choice == "0":
            break
        if choice == "1":
            name = input("اسم البطل: ").strip()
            class_index = choose(["محارب", "رامي", "ساحر"], "اختر الفئة")
            if class_index is None:
                continue
            try:
                hero = game.create_hero(name, ["warrior", "ranger", "mage"][class_index])
                print("تم إنشاء البطل!")
                VIEW.print_hero(hero)
            except Exception as exc:
                print("خطأ:", exc)
            continue
        if choice == "3":
            for name, achievements in game.achievements.achievements.items():
                print(name + ":", ", ".join(sorted(achievements)) or "لا يوجد")
            continue
        if choice != "2":
            print("اختيار غير صحيح.")
            continue
        heroes = game.get_heroes()
        if not heroes:
            print("لا يوجد أبطال محفوظون. أنشئ بطلاً أولاً.")
            continue
        hero_index = choose([f"{h.name} — المستوى {h.level}" for h in heroes], "اختر بطلاً")
        if hero_index is None:
            continue
        hero_name = heroes[hero_index].name
        while True:
            hero = game.get_hero(hero_name)
            print(f"\n{hero.name} | المستوى {hero.level} | الصحة {hero.health}/{hero.max_health} | الذهب {hero.gold}")
            print("1 - رحلة استكشافية")
            print("2 - عرض الإنجازات")
            print("3 - سجل الرحلات")
            print("0 - رجوع")
            action = input("> ").strip()
            if action == "0":
                break
            if action == "2":
                print(", ".join(sorted(game.achievements.achievements.get(hero_name, set()))) or "لا يوجد إنجازات بعد")
                continue
            if action == "3":
                for entry in game.journal.entries.get(hero_name, []):
                    print(entry)
                continue
            if action != "1":
                print("اختيار غير صحيح.")
                continue
            location_options = [f"{loc.display_name} (مستوى مقترح {loc.recommended_level})"
                                for loc in game.locations.get_all()]
            location_index = choose(location_options, "اختر مكان الرحلة")
            if location_index is None:
                continue
            location = game.locations.get_all()[location_index]
            tactic_index = choose(["متوازنة", "هجومية", "حذرة"], "اختر استراتيجية القتال")
            if tactic_index is None:
                continue
            tactic_code = ["balanced", "aggressive", "cautious"][tactic_index]
            report = game.explore(hero_name, location.code, tactic_code)
            print(f"\nالعدو: {report.battle.enemy.name}")
            print("النتيجة:", "فوز" if report.battle.outcome == Outcome.VICTORY else "خسارة")
            print(f"الخبرة: {report.rewards.experience} | الذهب: {report.rewards.gold}")
            if report.rewards.loot:
                print("الغنيمة:", VIEW.describe(report.rewards.loot))
            VIEW.print_hero(game.get_hero(hero_name))


if __name__ == "__main__":
    main()
