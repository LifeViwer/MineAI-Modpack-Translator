"""Write a disposable localization-only JAR and a separate human review key. No network."""
import json
import zipfile
from pathlib import Path


def pairs(text):
    return [tuple(s.split('=')) for s in text.split('|')]


def cases():
    items = pairs('Netherite Crossbow=Незеритовый арбалет|Bunny Hoppers=Заячьи ботинки|Kitty Slippers=Кошачьи тапочки|Cyan Dyes=Бирюзовые красители|Magenta Dyes=Пурпурные красители|Charm of Sinking=Амулет погружения|Shaft=Вал|Golden Apple=Золотое яблоко|Redstone Torch=Редстоуновый факел|Water Bucket=Ведро воды')
    for en, ru in pairs('Iron=Железн|Golden=Золот|Diamond=Алмазн|Copper=Медн|Emerald=Изумрудн'):
        for tool, end in pairs('Sword=ый меч|Axe=ый топор|Helmet=ый шлем|Boots=ые ботинки|Plate=ая пластина|Gear=ая шестерня'):
            items.append((f'{en} {tool}', ru + (end.replace("ый ", "ой ") if en == "Golden" else end)))
    mobs = pairs('Glow Squid=Светящийся спрут|Sniffer=Нюхач|Armadillo=Броненосец|Piglin Brute=Брутальный пиглин|Husk Egg Drop Chance=Шанс выпадения яйца кадавра')
    for en, ru in pairs('Blaze=ифрита|Bogged=болотника|Husk=кадавра|Magma Cube=магмового куба|Stray=зимогора|Shulker=шалкера|Warden=хранителя|Horse=лошади|Bee=пчелы|Wolf=волка|Cat=кошки|Fox=лисицы|Cow=коровы|Spider=паука|Creeper=крипера|Skeleton=скелета|Zombie=зомби|Goat=козы|Rabbit=кролика|Slime=слизня'):
        mobs.append((en + ' Egg', 'Яйцо ' + ru))
    names = 'Curios Trinkets Accessories Artifacts FastTransferLib QuarryPlus RebornCore Balm'.split()
    mods = [(n, n) for n in names] + [('Compatible with ' + n + '.', 'Совместимо с ' + n + '.') for n in names]
    mods += pairs('Requires Curios, Trinkets, Accessories and Artifacts.=Требуются Curios, Trinkets, Accessories и Artifacts.|Open Curios, Trinkets, Accessories and Artifacts.=Откройте Curios, Trinkets, Accessories и Artifacts.|Integration with Accessories.=Интеграция с Accessories.|Ancient artifacts=Древние артефакты|Leather accessories=Кожаные аксессуары|Missing Balm dependency=Отсутствует зависимость Balm|Enable QuarryPlus integration=Включить интеграцию с QuarryPlus|Collect rare trinkets=Соберите редкие безделушки|Requires RebornCore=Требуется RebornCore')
    tech = [(f"Whether the {en} change the player's hurt sounds", f'Меняют ли {ru} звуки получения урона игроком') for en, ru in items[1:3]]
    for en, ru in pairs('pump=насоса|crusher=дробилки|engine=двигателя|filter=фильтра|turbine=турбины|battery=батареи|drill=бура'):
        for a, b in pairs('Maximum power of the=Предельная мощность|Remaining durability of the=Оставшаяся прочность|Cooling time of the=Время охлаждения|Input limit of the=Ограничение на входе'):
            tech.append((a + ' ' + en, b + ' ' + ru))
    ui = [(a + ' ' + en, b + ' ' + ru) for a,b in pairs('Enable=Включить|Disable=Отключить|Show=Показать|Hide=Скрыть|Reset=Сбросить') for en,ru in pairs('particles=частицы|tooltips=подсказки|warnings=предупреждения|shadows=тени|subtitles=субтитры')]
    quests = [(a + ' ' + en, b + ' ' + ru) for a,b in pairs('Find=Найдите|Craft=Создайте|Deliver=Доставьте|Place=Поставьте') for en,ru in pairs('a furnace=печь|a lantern=фонарь|a chest=сундук|a beacon=маяк|a campfire=костёр')]
    books = pairs('Read the next page.=Прочтите следующую страницу.|Do not open the gate at night.=Не открывайте ворота ночью.|Water cools the reactor.=Вода охлаждает реактор.|The cave lies below the village.=Пещера находится под деревней.|Light attracts moths.=Свет привлекает мотыльков.|Only iron will work.=Подойдёт только железо.|Wait until dawn.=Дождитесь рассвета.|Snow melts near fire.=Снег тает возле огня.|Two keys unlock the vault.=Два ключа открывают хранилище.|First, remove the lens.=Сначала снимите линзу.|Feed the fox before sunrise.=Накормите лисицу до восхода солнца.|Never mix these fluids.=Никогда не смешивайте эти жидкости.|This recipe requires no fuel.=Для этого рецепта топливо не нужно.|Keep the door closed.=Держите дверь закрытой.|Return to the first chapter.=Вернитесь к первой главе.')
    fmt = [(en + ': ' + mark, ru + ': ' + mark) for en,ru in pairs('Power=Мощность|Level=Уровень|Speed=Скорость|Health=Здоровье|Range=Дальность') for mark in ('%s', '%1$d / %2$d', '§a%d§r', '%s: %d%%')]
    return dict(items=items, mobs=mobs, mods=mods, tech=tech, ui=ui, quests=quests, books=books, fmt=fmt)


def records():
    for category, rows in cases().items():
        for i, (src, ref) in enumerate(rows):
            yield (f'mod.{src.lower()}.name' if category == 'mods' and i < 8 else f'audit.{category}.{i}'), src, ref


if __name__ == '__main__':
    root = Path('control181')
    root.mkdir()
    (root / 'mods').mkdir()
    with zipfile.ZipFile(root / 'mods/audit.jar', 'w') as archive:
        archive.writestr('assets/audit/lang/en_us.json', json.dumps({k:s for k,s,r in records()}, indent=2))
    (root / 'reference.json').write_text(json.dumps({k:r for k,s,r in records()}, ensure_ascii=False, indent=2), encoding='utf8')
