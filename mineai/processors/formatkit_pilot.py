from __future__ import annotations

from mineai import approved_memory
from mineai.engines.service import protected_fragment_error
from mineai.mod_labels import is_mod_label
from mineai.text_processing import mask_protected_fragments
from mineai.formatkit_bridge import (
    FORMATKIT_SOURCE_SHA,
    build_locale_output,
    is_formatkit_locale_path,
    plan_locale_work,
    validate_locale_candidate,
)
from mineai.processors import legacy_lang
from mineai.processors.estimator import StringEstimator as LegacyStringEstimator
from mineai.processors.jar import JarProcessor as LegacyJarProcessor
from mineai.processors.selection import skip_threshold_reached


class FormatKitJarProcessor(LegacyJarProcessor):
    """Pilot JAR processor: FormatKit owns recognized Minecraft locale structure."""

    memory = None
    _is_extra_locale = staticmethod(legacy_lang.matches)

    def _process_lang_entry(
        self,
        zin,
        zout,
        item,
        locale_files,
        target_file,
        target_lang,
        mode,
        output_mode,
        pack_writer,
        mod_name,
        written_inplace,
    ) -> bool:
        if self._is_extra_locale(item.filename):
            try:
                tr_path, plan = legacy_lang.prepare(zin, item, target_lang["file"])
                payload = legacy_lang.translate(self, plan, target_lang, mod_name)
            except (OSError, ValueError) as exc:
                self.callbacks.on_log(f"⚠ FormatKit .lang: {item.filename}: {exc}", "yellow")
                return False
            if payload is None:
                return False
            return self._write_locale_bytes(
                tr_path, payload, output_mode, pack_writer, zout, written_inplace
            )

        if not is_formatkit_locale_path(item.filename):
            return super()._process_lang_entry(
                zin,
                zout,
                item,
                locale_files,
                target_file,
                target_lang,
                mode,
                output_mode,
                pack_writer,
                mod_name,
                written_inplace,
            )

        try:
            raw_source = zin.read(item)
            source_bom = raw_source.startswith(b"\xef\xbb\xbf")
            source_text = raw_source.decode("utf-8-sig")

            # Current FormatKit's public Minecraft locale profile is already
            # Modonomicon-aware. v3.4 therefore has one deterministic locale
            # path instead of sniffing the JAR and swapping parser subclasses.
            preliminary = plan_locale_work(
                item.filename,
                source_text,
                target_lang["file"],
                None,
                mode,
            )
            assert preliminary is not None
            tr_path = preliminary.target_path
            tr_key = tr_path.lower()

            target_text = None
            if mode != "force" and tr_key in locale_files:
                try:
                    target_text = zin.read(locale_files[tr_key]).decode("utf-8-sig")
                except (OSError, UnicodeError):
                    target_text = None

            work = plan_locale_work(
                item.filename,
                source_text,
                target_lang["file"],
                target_text,
                mode,
            )
            assert work is not None
        except (OSError, UnicodeError, ValueError) as exc:
            self.callbacks.on_log(
                f"⚠ FormatKit пропустил {item.filename}: {exc}",
                "yellow",
            )
            return False

        if work.target_parse_error:
            self.callbacks.on_log(
                "⚠ FormatKit отбросил повреждённую существующую локализацию "
                f"{work.target_path}: {work.target_parse_error}",
                "yellow",
            )

        if work.total_translatable == 0:
            return False

        if mode == "skip" and skip_threshold_reached(
            work.total_translatable,
            len(work.pending),
        ):
            return self._copy_existing(
                zin,
                locale_files,
                tr_key,
                tr_path,
                output_mode,
                pack_writer,
                {},
                {},
                mode,
            )

        translated: dict[str, str] = {}
        pending = dict(work.pending)
        if pending and self.memory is not None and getattr(self.service, 'bypass_cache', False) is not True:
            try:
                translated = self.memory.recall(
                    item.filename, target_lang['file'], work, self.callbacks.on_log
                )
            except approved_memory.ERRORS as exc:
                self.callbacks.on_log(f'TM disabled: {exc}', 'yellow')
                self.memory = None
            # TM bypasses TranslationService; route stale names back through its normal path.
            for uid, text in list(translated.items()):
                original = pending[uid]
                if (is_mod_label(uid, original, mod_name)
                        or protected_fragment_error(mask_protected_fragments(original)[1], text)):
                    del translated[uid]
                    self.callbacks.on_log(f'TM: повторная проверка защищённой строки {uid}', 'yellow')
            if translated and target_lang['api'] == 'ru':
                from mineai.engines.glossary import glossary
                from mineai.local_terms import local_terms
                from mineai.translation_quality import semantic_review
                version = getattr(self.service, 'mc_version', None)
                local = local_terms(version=version if isinstance(version, str) else None, locale=target_lang['file'])
                terms = glossary(mod_name, local)[0]
                for uid, text in list(translated.items()):
                    reason = semantic_review(pending[uid], text, terms)
                    if reason:
                        del translated[uid]
                        self.callbacks.on_log(f'TM: {reason}', 'yellow')
                        if getattr(self.callbacks, 'on_metric', None):
                            self.callbacks.on_metric('warning', 1)
            for uid in translated:
                del pending[uid]
            if translated and getattr(self.callbacks, "on_metric", None):
                self.callbacks.on_metric("cached", len(translated))
            if translated and self.callbacks.on_progress:
                self.callbacks.on_progress(len(translated))
        if pending:
            self.callbacks.on_log(
                f"⚡ Перевод {mod_name} [Интерфейс/FormatKit] — "
                f"{len(pending)} строк",
                "cyan",
            )
            machine = self.service.translate_dict(
                pending,
                target_lang,
                self.callbacks,
                context=mod_name,
                candidate_validator=lambda unit_id, candidate: validate_locale_candidate(
                    work, unit_id, candidate
                ),
                preserve_source_structure=True,
            )
            translated.update({k: v for k, v in machine.items() if k in pending})

        if not self.state.should_run():
            return False

        try:
            output_text = build_locale_output(work, translated)
        except ValueError as exc:
            self.callbacks.on_log(
                f"❌ FormatKit отклонил реконструкцию {item.filename}: {exc}",
                "red",
            )
            return False

        payload = output_text.encode("utf-8")
        if source_bom:
            payload = b"\xef\xbb\xbf" + payload

        return self._write_locale_bytes(
            tr_path, payload, output_mode, pack_writer, zout, written_inplace
        )

    @staticmethod
    def _write_locale_bytes(tr_path, payload, output_mode, pack_writer, zout, written_inplace):
        if output_mode == "resourcepack" and pack_writer:
            pack_writer.write(tr_path, payload)
            return True
        if zout:
            zout.writestr(tr_path, payload)
            written_inplace.add(tr_path)
            return True
        return False


class FormatKitStringEstimator(LegacyStringEstimator):
    """Estimator counterpart for the exact JAR locale pilot above."""

    _is_extra_locale = staticmethod(legacy_lang.matches)

    def _count_lang(
        self,
        archive,
        item,
        locale,
        target_file,
        mode,
        target_regex,
    ) -> int:
        if self._is_extra_locale(item.filename):
            try:
                _, plan = legacy_lang.prepare(archive, item, target_file.removesuffix(".json"))
            except (OSError, ValueError):
                return 0
            return len(plan.units)

        if not is_formatkit_locale_path(item.filename):
            return super()._count_lang(
                archive,
                item,
                locale,
                target_file,
                mode,
                target_regex,
            )

        try:
            source_text = archive.read(item).decode("utf-8-sig")
            preliminary = plan_locale_work(
                item.filename,
                source_text,
                target_file[:-5],
                None,
                mode,
            )
            assert preliminary is not None
            target_key = preliminary.target_path.lower()

            target_text = None
            if mode != "force" and target_key in locale:
                try:
                    target_text = archive.read(locale[target_key]).decode("utf-8-sig")
                except (OSError, UnicodeError):
                    target_text = None

            work = plan_locale_work(
                item.filename,
                source_text,
                target_file[:-5],
                target_text,
                mode,
            )
            assert work is not None
        except (OSError, UnicodeError, ValueError):
            return 0

        if mode == "skip" and skip_threshold_reached(
            work.total_translatable,
            len(work.pending),
        ):
            return 0
        return len(work.pending)


__all__ = [
    "FORMATKIT_SOURCE_SHA",
    "FormatKitJarProcessor",
    "FormatKitStringEstimator",
]
