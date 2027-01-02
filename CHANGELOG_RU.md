# История изменений

[English](CHANGELOG.md) · [Шаблон релиза](docs/release-notes-template.md)

## Unreleased — 10.0.0 - BETAv18.3

### Главное

- Проверка русского глоссария учитывает поддерживаемые формы слов и выявляет ошибки согласования прилагательных. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [f57a216dbfad386ac32dc0a018447f047b30fa38](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/f57a216dbfad386ac32dc0a018447f047b30fa38) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/f57a216dbfad386ac32dc0a018447f047b30fa38/mineai/translation_quality.py)

### Изменения

- В Qt остаются видны сведения о модели, задаче и сборке. Версии приложения и тестовой сборки синхронизированы. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [bec305af8b10870c799ded8f56d8ac3606e776f9](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/bec305af8b10870c799ded8f56d8ac3606e776f9) · [mineai/gui_qt/main_window.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/mineai/gui_qt/main_window.py) · [mineai/gui_qt/widgets.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/mineai/gui_qt/widgets.py) · [mineai/__init__.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/mineai/__init__.py) · [.github/workflows/tests.yml](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/bec305af8b10870c799ded8f56d8ac3606e776f9/.github/workflows/tests.yml)

- Названия модов и количества распознаются с учётом контекста. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [fcac495ab859e21fb6c713f56043b43148d58ad4](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/fcac495ab859e21fb6c713f56043b43148d58ad4) · [mineai/mod_labels.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/mod_labels.py) · [mineai/text_processing.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/text_processing.py)

### Исправления

- Проверка кеша и запись JSON отклоняют лишние аргументы даже после удаления кавычек и сохраняют команды `/team join in` и `/execute if entity Steve run say hello`. Прямой коммит, без PR. [9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5) · [mineai/formatkit_bridge.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5/mineai/formatkit_bridge.py)
- Проверка согласования принимает формы «кирпичною оградою» и «лошадями-скелетами». Прямой коммит, без PR. [9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9119c6097c8da32f7aa76acb2a4dbdc6f992e7d5/mineai/translation_quality.py)

- Проверка русского глоссария выявляет несогласованные падежи и числа в поддерживаемых составных названиях существ. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [d9fad15351110e48942627650c98c1468b85404f](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d9fad15351110e48942627650c98c1468b85404f) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d9fad15351110e48942627650c98c1468b85404f/mineai/translation_quality.py)
- При проверке и записи локализации команда `/omegamute listen all` сохраняется как в кавычках, так и без них. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [03f3254938bfdcfed0209ec125290f173785a57d](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/03f3254938bfdcfed0209ec125290f173785a57d) · [mineai/formatkit_bridge.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/03f3254938bfdcfed0209ec125290f173785a57d/mineai/formatkit_bridge.py)
- При переносе путей к кэшу и идентификаторов моделей на боковой панели виджет возвращает исходный текст без добавленных невидимых символов. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [a9322ad7a5a4c50a01c8e39de9b687f028744960](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/a9322ad7a5a4c50a01c8e39de9b687f028744960) · [widgets.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/a9322ad7a5a4c50a01c8e39de9b687f028744960/mineai/gui_qt/widgets.py)

- При переводе защищены знаки препинания и аргументы команд, маркеры в результатах из кэша проверяются повторно. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [fcac495ab859e21fb6c713f56043b43148d58ad4](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/fcac495ab859e21fb6c713f56043b43148d58ad4) · [mineai/formatkit_bridge.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/formatkit_bridge.py) · [mineai/engines/service.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/engines/service.py) · [mineai/text_processing.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fcac495ab859e21fb6c713f56043b43148d58ad4/mineai/text_processing.py)

- Перевод книг на месте больше не вызывает ошибку ZIP при смещении предыдущих записей во время перезаписи. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [27fbb7786514880a3010dc643346b7db710af64d](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/27fbb7786514880a3010dc643346b7db710af64d) · [mineai/processors/jar.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/27fbb7786514880a3010dc643346b7db710af64d/mineai/processors/jar.py)

### Проверки и ограничения

- Тесты Qt без экрана проверили автопрокрутку журнала после перерисовки, но не поведение в Windows. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [e1b522c2669b11290e69e0bdeda67e7fff581aa4](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/e1b522c2669b11290e69e0bdeda67e7fff581aa4) · [tests/test_qt_windows_ux.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e1b522c2669b11290e69e0bdeda67e7fff581aa4/tests/test_qt_windows_ux.py)
- На тестовом словаре проверено сохранение материала и известных определений в переводе Brick Wall. Правила проверки не изменились. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [9dfa0b5d720d386ecccd44baf4b5acf27c0314c6](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9dfa0b5d720d386ecccd44baf4b5acf27c0314c6) · [tests/test_term_inflections.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9dfa0b5d720d386ecccd44baf4b5acf27c0314c6/tests/test_term_inflections.py)
- Архивы проверены локально с имитацией перевода, без генерации моделью и проверки в игре. [PR #36](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/36). [27fbb7786514880a3010dc643346b7db710af64d](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/27fbb7786514880a3010dc643346b7db710af64d) · [tests/test_jar_inplace_safety.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/27fbb7786514880a3010dc643346b7db710af64d/tests/test_jar_inplace_safety.py)

### Полный список изменений

[PR №36: BETAv18.2 → BETAv18.3 (сборка 89)](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/f0cad01d35b5988d477a3c8464eb324b70403db3...81447f2785d88edee2fbd7da9260946634fa5b60)

## Unreleased — 10.0.0 - BETAv18.2

### Главное

- Загрузите проверенные языковые файлы Mojang без установленной игры. Выберите «Авто», выполните загрузку один раз и работайте без сети. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/minecraft_resources.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/minecraft_resources.py)

### Изменения

- Обновлены стандартные инструкции для модов, книг, квестов и технического текста. Пользовательские промпты сохраняются. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/engines/llm_common.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/engines/llm_common.py)

- Исправлены подписи подключения. Термины и замены после перевода учитываются отдельно. До завершения загрузки запуск заданий заблокирован. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/gui_qt/main_window.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/gui_qt/main_window.py)

### Исправления

- Названия модов защищены в настройках совместимости, распознаются контексты с названием загрузчика. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/mod_labels.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/mod_labels.py)

- Исправлена проверка составных названий мобов и вероятности выпадения яиц. Дополнительные стрелки из подсказок отклоняются и при чтении кеша. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [mineai/translation_quality.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/mineai/translation_quality.py)

### Проверки и ограничения

- 382 офлайн-теста. Отдельно проверены локальная модель и загрузка Mojang 1.21.1. Смысл и грамматику проверяйте вручную. Игра не запускалась. Загрузка версий только с .lang не поддерживается. [#35](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/35) · [d8f95c1](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d8f95c110c588cdd202511ea99cd215b0ddf073e) · [docs/TERMS182.md](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d8f95c110c588cdd202511ea99cd215b0ddf073e/docs/TERMS182.md)

### Полный список изменений

[Кандидат: v9.3.1-beta → BETAv18.2](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/v9.3.1-beta...d8f95c110c588cdd202511ea99cd215b0ddf073e)

## Unreleased — 10.0.0 - BETAv18.1

### Главное

- Приложение ищет языковые файлы Minecraft локально. Папку можно выбрать вручную. Пользовательский словарь приоритетнее; ресурсы игры не входят в EXE. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [mineai/local_terms.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/mineai/local_terms.py)

### Изменения

- В интерфейсе можно отключить кеш. Неучтённые строки отделены от пропусков. Число найденных строк — оценка. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [mineai/runtime/state.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/mineai/runtime/state.py)

### Исправления

- Кеш проверяется повторно с учётом модели. При повторе отклонённых строк сохраняются инструкции и подсказки, в том числе для сложной разметки. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [mineai/engines/service.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/mineai/engines/service.py)

### Проверки и ограничения

- 360 офлайн-тестов, 200 контрольных строк с имитацией ответов. Проверки имён и смысла эвристические. Не меняйте модель во время работы: временную смену между проверками можно пропустить. Генерация и игра не проверены. [#34](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/34) · [3e67363](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3e67363f574517745c18eda37439a880dfc53800) · [docs/QA181_RU.md](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3e67363f574517745c18eda37439a880dfc53800/docs/QA181_RU.md)

### Полный список изменений

[Кандидат: BETAv18 → BETAv18.1](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/32916471338d43a95d72bd48c25246e155300451...3e67363f574517745c18eda37439a880dfc53800)

## Unreleased — 10.0.0 - BETAv18

### Highlights

- Нажмите «Проверить», чтобы отличить введённые настройки от подключения к API с выбранной моделью в списке. Текст на перевод не отправляется. Пока без PR · [d921415](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d921415d402449a5d6ddec3c0b27f572d12392b6) · [mineai/engines/model_check.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d921415d402449a5d6ddec3c0b27f572d12392b6/mineai/engines/model_check.py)

- Подсказки учитывают локальную пару языков Minecraft и контекст мода. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [a362b26](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/a362b261dffff3a411e7cba69623405bc4c03590) · [mineai/local_terms.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/a362b261dffff3a411e7cba69623405bc4c03590/mineai/local_terms.py)

### Changes

- Номер сборки EXE, дата по UTC и Git SHA доступны в подсказке заголовка и журнале запуска. Пока без PR · [fc24694](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/fc2469435a220e9abb932ba6f6f562d8a2792414) · [mineai/gui_qt/main_window.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/fc2469435a220e9abb932ba6f6f562d8a2792414/mineai/gui_qt/main_window.py)

- При загрузке обновляются стандартные промпты Minecraft, а пользовательские правила сохраняются. Пока без PR · [5b7d9ea](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/5b7d9ead96ab949279aae0096513d1723910fd40) · [mineai/engines/llm_common.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/5b7d9ead96ab949279aae0096513d1723910fd40/mineai/engines/llm_common.py)

- CI проверяет версию Windows EXE и заголовок отвечающего окна. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [39e5fda](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/39e5fda3375b1a89914637c29233691a4d702dfc) · [.github/workflows/tests.yml](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/39e5fda3375b1a89914637c29233691a4d702dfc/.github/workflows/tests.yml)

### Fixes

- Разделены таймауты подключения и чтения, ограничены повторы. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [d6e269c](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/d6e269c236b0ba3f6a839f4daedcb7da33ab7a66) · [mineai/engines/openrouter.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/d6e269c236b0ba3f6a839f4daedcb7da33ab7a66/mineai/engines/openrouter.py)

- Сохранены сообщения валидатора формата, повреждённое форматирование отклоняется. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [a362b26](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/a362b261dffff3a411e7cba69623405bc4c03590) · [mineai/engines/service.py](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/a362b261dffff3a411e7cba69623405bc4c03590/mineai/engines/service.py)

- Сохранён порядок неявных аргументов форматирования, исправлен вывод путей Windows. [#32](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/32) · [89869ec](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/89869ecf9461119e341a4165ae6bc285a765f54d) · [validation](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/89869ecf9461119e341a4165ae6bc285a765f54d/mineai/translation_quality.py) · [29eef20](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/29eef2076b607c7700a18ec81e9b81edfaa94f22) · [paths](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/29eef2076b607c7700a18ec81e9b81edfaa94f22/mineai/local_terms.py)

### Validation and limitations

Локально: 336 тестов пройдено (Qt без экрана, имитация HTTP). EXE Windows, реальные провайдеры и игра не проверялись. Список моделей не гарантирует доступ к генерации. FTB Evolution 1.42.0: только имитация.

### Full changelog

[Candidate: BETAv17 → BETAv18](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/9f91189ee0a759df50e5fb0d96d0c05750d10feb...d921415d402449a5d6ddec3c0b27f572d12392b6)

## разработка BETAv17

**Статус:** изменения в `main` по [`144c2da`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/144c2da96f65b128890426aef26dca466bd61549) от 31.12.2026 включительно. Это сводка разработки по PR #25–#30, а не опубликованный релиз или полная история проекта.

### Главное

- Qt-приложение с зафиксированной версией части SDK FormatKit; опциональный перевод старых форматов Vanilla/Forge в JAR через `MINEAI_FORMATKIT_LEGACY_LANG=1`. ([PR #25](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/25) · [commit `e63bed9`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/e63bed92ef0f47b82c564eec3dec45287b629a1b) · [`main_window.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e63bed92ef0f47b82c564eec3dec45287b629a1b/mineai/gui_qt/main_window.py) · [`legacy_lang.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e63bed92ef0f47b82c564eec3dec45287b629a1b/mineai/processors/legacy_lang.py))
- Снимки исходных ключей локализации и сравнение версий сборок без автоматического переиспользования переводов. CLI обрабатывает англоязычные JSON-ресурсы в ZIP/JAR и непосредственно вложенные JAR. ([PR #28](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/28) · [commit `7fcc49f`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/7fcc49fa6151f9cd47ba9df367789d449614879d) · [`snapshots.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/7fcc49fa6151f9cd47ba9df367789d449614879d/mineai/snapshots.py))
- Постоянная SQLite-память для явно утверждённых человеком переводов обычных JAR-локализаций; по умолчанию отключена, неоднозначные и некорректные записи автоматически не принимаются. ([PR #29](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/29) · [commit `9ad170f`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/9ad170fec36feb7b8e5182c1a19323e2df4a6264) · [`approved_memory.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/9ad170fec36feb7b8e5182c1a19323e2df4a6264/mineai/approved_memory.py))

### Изменения

- Автономные API записей перевода, SQLite-памяти и XLIFF в составе встроенного SDK; автоматический доступ к памяти при переводе не включён. ([PR #27](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/27) · [commit `e269901`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/e2699017a5c363332ba0158fc3660a30b67b56aa) · [`translation_memory.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e2699017a5c363332ba0158fc3660a30b67b56aa/mineai_formatkit/translation_memory.py) · [`xliff.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/e2699017a5c363332ba0158fc3660a30b67b56aa/mineai_formatkit/xliff.py))
- Русские подсказки для терминов Minecraft и отдельных модов; жёлтые предупреждения о возможном расхождении с глоссарием, включая попадания в кеш. Предупреждения не заменяют и не отклоняют перевод. ([PR #30](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/30) · [commit `144c2da`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/144c2da96f65b128890426aef26dca466bd61549) · [`glossary.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/144c2da96f65b128890426aef26dca466bd61549/mineai/engines/glossary.py) · [`service.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/144c2da96f65b128890426aef26dca466bd61549/mineai/engines/service.py))

### Исправления

- Кеш локальной LLM разделён по модели и контексту промпта; некорректные ключи запрашиваются повторно; итоговые результаты в журнале отделены от повторов и попаданий в кеш. ([PR #26](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/26) · [commit `3351932`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/3351932ed02d3b06486edc3b4c58d44154c1edf1) · [`service.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/3351932ed02d3b06486edc3b4c58d44154c1edf1/mineai/engines/service.py))
- Англо-русские словарные пары служат подсказками, а не безусловной заменой; технические названия вроде AE2 и подстановки сохраняются. ([PR #30](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/30) · [commit `144c2da`](https://github.com/LifeViwer/MineAI-Modpack-Translator/commit/144c2da96f65b128890426aef26dca466bd61549) · [`text_processing.py`](https://github.com/LifeViwer/MineAI-Modpack-Translator/blob/144c2da96f65b128890426aef26dca466bd61549/mineai/text_processing.py))

### Проверки и ограничения

- В [PR #30](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/30) указаны 293 запущенных теста, 8 пропущенных, без ошибок; провайдеры имитировались. Локальный сервис `localhost:5001` был недоступен.
- [Офлайн-проверка FTB Evolution 1.42.0 в #29](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/29): 379 ожидающих записей без утверждённой памяти, 378 с одной утверждённой записью при обоих запусках. Второго реального архива не было; различия версий и обновление JAR проверены синтетически в [#28](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/28) и [#29](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/29).
- [#25](https://github.com/LifeViwer/MineAI-Modpack-Translator/pull/25) сообщает об идентичном офлайн-экспорте FTB при повторном запуске без новых запросов. Проверки живого платного провайдера и непосредственно в игре не заявлены. Эти PR не подтверждают подписанный релиз.

**Сравнение разработки:** [PR #25–#30](https://github.com/LifeViwer/MineAI-Modpack-Translator/compare/d71b15c016adef5adfcb2835ac415bdc646a72af...144c2da96f65b128890426aef26dca466bd61549).
