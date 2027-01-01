# Minecraft terminology · BETAv18.2

## Русский

1. Выберите папку модпака, версию Minecraft (например, 1.21.1) и язык перевода. Установленный клиент не нужен.
2. Выберите **Авто → Загрузить терминологию**. Для первой загрузки нужен доступ к Mojang. Программа проверяет метаданные и файлы, читает английскую локализацию из клиентского архива без запуска игры и получает целевой язык из индекса ресурсов. Дождитесь окончания операции: запуск заданий временно заблокирован.
3. Проверьте источник, версию, язык и число пар. Это число пригодных терминов, а не всех строк игры. В следующем сеансе для той же версии и языка работает локальный кеш. **Обновить терминологию** повторяет загрузку. При ошибке проверьте сеть и выбранную версию; не удаляйте рабочую копию.
4. Для своих файлов выберите **Папка языков Minecraft…** и укажите каталог с `en_us.json` и, например, `ru_ru.json`. Приоритет: `MINEAI_MC_LANG_DIR`, ручная папка, проверенный кеш, выбранная игра, стандартная установка. `MINEAI_MC_LANG_VERSION` переопределяет версию. Пользовательские термины имеют приоритет; замены после перевода учитываются отдельно.

Кеш: `~/.mineai/minecraft/` в профиле пользователя. Отключение кеша переводов не отключает языковые файлы. Загрузчик рассчитан на JSON: старые версии только с `.lang` (например, 1.12.2) не поддерживаются этим способом. Это не ограничение перевода модов с `.lang`. В сборку ресурсы игры не включены.

## English

Select the modpack, game version (e.g. 1.21.1) and target language. Choose **Auto → Download terminology**. No installed client is required. The initial download needs access to Mojang. MineAI checks metadata and files, reads English from the client archive without running it, and retrieves the target language from the asset index. Wait for the download to finish before starting a job.

Check the source, version, locale and usable pair count. The verified pair is available offline for that version and language. **Refresh terminology** downloads again. On failure check connectivity and version; keep the working copy. For manual use select **Minecraft language folder…** with `en_us.json` and the target JSON. Resolution order: `MINEAI_MC_LANG_DIR`, manual folder, verified cache, selected game, default installation. `MINEAI_MC_LANG_VERSION` overrides the version. User terms take priority; post-processing replacements are counted separately.

Language files under `~/.mineai/minecraft/` are separate from translated-string caching. The downloader requires JSON, not legacy `.lang`-only versions such as 1.12.2. Mod `.lang` translation is unaffected. No game assets are bundled.
