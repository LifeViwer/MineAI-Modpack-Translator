import os
import tempfile
import threading
import unittest
from importlib.util import find_spec
from unittest.mock import Mock, patch

from mineai.cache import TranslationCache
from mineai.engines.service import TranslationService
from mineai.gui_qt.i18n import translator
from mineai.gui_qt.view_model import outcome_breakdown, stats_from_snapshot
from mineai.runtime.job import TranslationJob
from mineai.runtime.state import JobState


class AccountingTests(unittest.TestCase):
    def test_processed_includes_duplicates_cache_preserved_and_failed_not_extra_fallback(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        config = Mock()
        config.getboolean.side_effect = lambda section, key: key == 'fallback_google'
        cache = TranslationCache(None)
        state = JobState()
        state.start()
        state.set_total_strings(21016)
        job = TranslationJob(config, cache, cache, state, on_log=Mock(), on_status=Mock(), on_row=Mock())
        service = TranslationService('ai', cache, config)
        source = {str(i): 'Open the door' for i in range(332)}
        source.update({f'cache{i}': 'Close the gate' for i in range(6)})
        source.update({f'keep{i}': 'BetterF3' for i in range(3)})
        source.update({'fallback': 'Exit the world', 'error': 'Start the game'})
        def lookup(lang, text):
            return ('Закрыть ворота', True) if text == 'Close the gate' else (None, False)
        with patch.object(service, '_build_engine') as build, patch.object(cache, 'get', lookup), \
                patch('mineai.engines.service.GoogleEngine') as google:
            build.return_value.translate_batch.return_value = {'0': 'Открыть дверь'}
            google.return_value.translate_batch.return_value = {'fallback': 'Выйти из мира'}
            service.translate_dict(source, {'name': 'Russian', 'api': 'ru', 'regex': '[А-Яа-яЁё]'}, job._callbacks())
            self.assertEqual(set(build.return_value.translate_batch.call_args.args[0]), {'0', 'error', 'fallback'})
        snap = state.snapshot()
        self.assertEqual((snap.found_strings, snap.translated_strings), (21016, 343))
        self.assertEqual((snap.successful_strings, snap.protected_strings, snap.rejected_strings,
                          snap.error_strings, snap.skipped_strings), (339, 3, 0, 1, 0))
        stats = stats_from_snapshot(snap)
        self.assertEqual((stats.processed, stats.successful, stats.failed), (343, 333, 1))
        self.assertEqual((snap.cached_strings, snap.protected_strings, snap.fallback_strings), (6, 3, 1))
        self.addCleanup(translator.set_language, translator.language)
        translator.set_language('en')
        self.assertEqual(outcome_breakdown(snap), 'Cache / TM: 6 · Preserved: 3 · Fallback successes: 1')
        state.increment_translated(2)
        self.assertEqual(state.snapshot().skipped_strings, 0)
        self.assertEqual(state.snapshot().unclassified_strings, 2)
        state.mark_skipped(1)
        state.increment_translated(1)
        self.assertEqual(state.snapshot().skipped_strings, 1)
        self.assertIn('Unclassified: 2', outcome_breakdown(state.snapshot()))
        translator.set_language('ru')
        self.assertIn('Без категории: 2', outcome_breakdown(state.snapshot()))

    def test_stop_releases_paused_thread_restart_clears_counters(self):
        state = JobState()
        state.start()
        state.mark_cached(2)
        state.increment_translated(2)
        self.assertTrue(state.toggle_pause())
        waiting = threading.Event()
        ran = []
        def worker():
            waiting.set()
            state.wait_if_paused()
            ran.append(state.should_run())
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()
        self.assertTrue(waiting.wait(2))
        state.stop()
        thread.join(2)
        self.assertEqual(ran, [False])
        state.start()
        snap = state.snapshot()
        self.assertTrue(snap.is_running)
        self.assertFalse(snap.is_paused)
        self.assertEqual((snap.translated_strings, snap.cached_strings), (0, 0))

    @unittest.skipUnless(find_spec('PyQt6'), 'PyQt6 not installed')
    def test_qt_pause_stop_and_restart_after_worker_signal(self):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        from PyQt6.QtWidgets import QApplication
        from mineai.gui_qt.main_window import TranslatorQtWindow
        app = QApplication.instance() or QApplication([])
        window = TranslatorQtWindow()
        self.addCleanup(window.close)
        release = threading.Event()
        self.addCleanup(release.set)
        job = Mock()
        job.run_translation.side_effect = lambda options: release.wait(5)
        job.stop.side_effect = window.job_state.stop
        with patch.object(window, '_new_job', return_value=job):
            window._start_worker('translation')
            window.job_state.set_total_strings(10)
            window.job_state.mark_cached(2)
            window.job_state.increment_translated(2)
            window._refresh_runtime_dashboard()
            self.assertIn('2', window.outcome_details.text())
            window._toggle_pause()
            self.assertTrue(window.job_state.snapshot().is_paused)
            window._stop()
            self.assertFalse(window.pause_button.isEnabled())
            release.set()
            window._worker.join(2)
            window._start_worker('translation')
            self.assertEqual(job.run_translation.call_count, 1)
            app.processEvents()
            self.assertIsNone(window._worker)
            window._start_worker('translation')
            self.assertTrue(window.outcome_details.isHidden())
            window._worker.join(2)
            app.processEvents()
            self.assertEqual(job.run_translation.call_count, 2)
            self.assertFalse(window.job_state.snapshot().is_paused)
