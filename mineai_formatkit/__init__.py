"""Pinned public MineAI-FormatKit slice used by MineAI Pilot v3.4.1.

Every functional parser/reconstruction module vendored in this directory is a
byte-for-byte copy from LifeViwer/MineAI-FormatKit at ``FORMATKIT_SOURCE_SHA``.
This small facade intentionally exports the pilot adapters and standalone translation
APIs so syncing the SDK cannot silently enable unrelated formats.
"""

from .config_locales import CollapsibleGroupsConfigLangJsonAdapter, JaopcaConfigLangJsonAdapter
from .core import ProtectedFragment, TranslationPlan, TranslationUnit, ValidationError
from .ie_manual import ImmersiveEngineeringManualAdapter
from .legacy_lang import LegacyLangAdapter
from .locale_merge import LocaleMergePlan
from .modonomicon import (
    ModonomiconAwareLocaleMergePlanner,
    ModonomiconAwareMinecraftLangJsonAdapter,
    ModonomiconBookJsonAdapter as _SdkModonomiconBookJsonAdapter,
)
from .patchouli_safe import PatchouliBookJsonAdapter
from .translation_memory import SqliteTranslationMemory
from .transport import TranslationEntry
from .xliff import XliffInterchange

FORMATKIT_SOURCE_SHA = "3b07f06dab5806bd5368e8a30bfe995f982e1097"
FORMATKIT_PILOT_HARDENING = (
    "sdk-sync-v3.4.1:current-main+host-exact-order+per-unit-fallback+semantic-anchor+description-id-guards"
)

# Exact upstream Git blob ids for every SDK-owned functional module in the
# active pilot slice.  MineAI host policy is deliberately not stored here.
FORMATKIT_VENDOR_BLOBS = {
    "config_locales.py": "02336a92a06a47514501f76697526c547462031c",
    "core.py": "955b772b6d36dc07b07bb1a56fee550979d60d18",
    "forge_lang.py": "0780bc9e19fa80289e39f3f2d12c7b511905b453",
    "ie_manual.py": "acdc6c671d0dacad3f7c0564f3a9aa459dd430af",
    "ie_manual_base.py": "f5875644a566718bef43e4c40bfd9befe4f29151",
    "legacy_lang.py": "2f35d8bd029ded00c5c23d12f1113e57d2176300",
    "locale_merge.py": "d7548d20e6c8a989ef09d4255ed50c0dfae9623d",
    "locale_safe.py": "2528a63e1041d2d829f503f986c48ff66f35563a",
    "minecraft_lang.py": "ad77aea08584de5e2c61157ebaa1a64bd830ea4b",
    "minecraft_text.py": "82961fffbb2b18fe6ffb55ede96e6bfa313de42b",
    "modonomicon.py": "0c471d1c96edfb13a3ce44396d17624c8fa280d5",
    "modonomicon_gson.py": "3271700b375bc446313fe3ea75fee1aab4f6c663",
    "patchouli.py": "18bf54c9e4128d68f8dd62dc8dd150192fbe0bd0",
    "patchouli_base.py": "27417f507cba377b846972d7b8ea3a87334e1675",
    "patchouli_safe.py": "9d9f4e94103c45a96e41a668bce5680019bc2c7b",
    "properties.py": "c71e33b552a5c99bb59f4fbb14f0dd4ad70252af",
    "protected_tokens.py": "e62fdc5de91b80f45620c276c002f208e5e3f7b5",
    "runtime_locale.py": "aed4cdf34207c6b7cd38f9bf209c3f8113ba441f",
    "structured_locale.py": "37d80a343db24d28adc8c711143813bb384ad3de",
    "translation_memory.py": "3908e5ca258048a027fbff4a3451827c4fa6ffaa",
    "transport.py": "56dfd6169eb1bfee1ad9f09143fecc2a9a544b06",
    "xliff.py": "16aa22e03d57635960e7c96878acd3d857809308",
}

# Long-standing public aliases remain the current upstream public adapters.
MinecraftLangJsonAdapter = ModonomiconAwareMinecraftLangJsonAdapter
LocaleMergePlanner = ModonomiconAwareLocaleMergePlanner


class ModonomiconBookJsonAdapter(_SdkModonomiconBookJsonAdapter):
    """Backward-compatible facade with MineAI's historical candidate hook."""

    def validate_candidate(self, plan, unit_id: str, candidate: str) -> None:
        if unit_id not in plan.by_id():
            raise ValidationError(f"Unknown translation unit id: {unit_id}")
        self.apply(plan, {unit_id: candidate})

__all__ = [
    "CollapsibleGroupsConfigLangJsonAdapter",
    "FORMATKIT_PILOT_HARDENING",
    "FORMATKIT_SOURCE_SHA",
    "FORMATKIT_VENDOR_BLOBS",
    "ImmersiveEngineeringManualAdapter",
    "JaopcaConfigLangJsonAdapter",
    "LegacyLangAdapter",
    "LocaleMergePlan",
    "LocaleMergePlanner",
    "MinecraftLangJsonAdapter",
    "ModonomiconBookJsonAdapter",
    "PatchouliBookJsonAdapter",
    "ProtectedFragment",
    "SqliteTranslationMemory",
    "TranslationEntry",
    "TranslationPlan",
    "TranslationUnit",
    "ValidationError",
    "XliffInterchange",
]
