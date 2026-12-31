from __future__ import annotations

import xml.etree.ElementTree as ET
from collections.abc import Iterable

from .core import ProtectedFragment, ValidationError
from .protected_tokens import ProtectedTokenEngine
from .transport import TranslationEntry


_XLIFF_NS_20 = "urn:oasis:names:tc:xliff:document:2.0"
_XLIFF_NS_22 = "urn:oasis:names:tc:xliff:document:2.2"
_MINEAI_NS = "urn:mineai:formatkit:xliff:1"
_XML_NS = "http://www.w3.org/XML/1998/namespace"
_IMPORT_NAMESPACES = {
    "2.0": _XLIFF_NS_20,
    "2.1": _XLIFF_NS_20,
    "2.2": _XLIFF_NS_22,
}
_EXPORT_NAMESPACES = {
    "2.1": _XLIFF_NS_20,
    "2.2": _XLIFF_NS_22,
}


class XliffInterchange:
    """XLIFF interchange for protected ``TranslationEntry`` payloads.

    Export defaults to XLIFF 2.1, the current OASIS Standard. XLIFF 2.2 export
    is explicit because 2.2 is currently an OASIS Committee Specification and
    uses a new core namespace. Import accepts 2.0, 2.1 and 2.2.

    FormatKit exports its already-masked translation transport text. Each
    ``ProtectedFragment`` therefore becomes a standalone XLIFF ``ph`` code with
    the original runtime value stored in ``originalData``. Target import is
    still validated by ``ProtectedTokenEngine`` so missing, duplicated, unknown
    or reordered protected codes fail closed before adapter reconstruction.
    """

    def __init__(self) -> None:
        self._engine = ProtectedTokenEngine()

    def export(
        self,
        entries: Iterable[TranslationEntry],
        *,
        version: str = "2.1",
    ) -> str:
        items = tuple(entries)
        if not items:
            raise ValidationError("Cannot export an empty XLIFF document")
        namespace = _EXPORT_NAMESPACES.get(version)
        if namespace is None:
            raise ValidationError(f"Unsupported XLIFF export version: {version}")

        source_locale = items[0].source_locale
        target_locale = items[0].target_locale
        if any(
            item.source_locale != source_locale or item.target_locale != target_locale
            for item in items
        ):
            raise ValidationError("All XLIFF entries must share source and target locales")
        if len({item.id for item in items}) != len(items):
            raise ValidationError("XLIFF entry ids must be unique")

        ET.register_namespace("", namespace)
        ET.register_namespace("mf", _MINEAI_NS)
        root = ET.Element(
            self._q(namespace, "xliff"),
            {
                "version": version,
                "srcLang": self._to_xliff_locale(source_locale),
                "trgLang": self._to_xliff_locale(target_locale),
            },
        )
        file_element = ET.SubElement(root, self._q(namespace, "file"), {"id": "f1"})

        for index, entry in enumerate(items, start=1):
            self._engine.validate(entry.source, entry.protected)
            if entry.target is not None:
                self._engine.validate(entry.target, entry.protected)

            attributes = {
                "id": f"u{index}",
                self._q(_MINEAI_NS, "entryId"): entry.id,
                self._q(_MINEAI_NS, "sourceHash"): entry.source_hash,
            }
            if entry.format_name:
                attributes[self._q(_MINEAI_NS, "format")] = entry.format_name
            if entry.context:
                attributes[self._q(_MINEAI_NS, "context")] = entry.context
            unit = ET.SubElement(file_element, self._q(namespace, "unit"), attributes)

            if entry.protected:
                original_data = ET.SubElement(unit, self._q(namespace, "originalData"))
                for protected_index, fragment in enumerate(entry.protected):
                    data = ET.SubElement(
                        original_data,
                        self._q(namespace, "data"),
                        {"id": f"d{protected_index}"},
                    )
                    self._write_raw_text(data, fragment.value, namespace)

            segment = ET.SubElement(unit, self._q(namespace, "segment"), {"id": "s1"})
            source = ET.SubElement(
                segment,
                self._q(namespace, "source"),
                {self._q(_XML_NS, "space"): "preserve"},
            )
            self._write_transport_text(source, entry.source, entry.protected, namespace)
            if entry.target is not None:
                target = ET.SubElement(
                    segment,
                    self._q(namespace, "target"),
                    {self._q(_XML_NS, "space"): "preserve"},
                )
                self._write_transport_text(target, entry.target, entry.protected, namespace)

        return ET.tostring(root, encoding="unicode", short_empty_elements=True)

    def import_entries(self, xml_text: str) -> tuple[TranslationEntry, ...]:
        upper = xml_text.upper()
        if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
            raise ValidationError("DTD and entity declarations are not allowed in XLIFF input")
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as exc:
            raise ValidationError("Invalid XLIFF XML") from exc

        namespace, local_name = self._split_tag(root.tag)
        if local_name != "xliff":
            raise ValidationError("XLIFF root element must be <xliff>")
        version = root.attrib.get("version", "")
        expected_namespace = _IMPORT_NAMESPACES.get(version)
        if expected_namespace is None:
            raise ValidationError(f"Unsupported XLIFF version: {version or '<missing>'}")
        if namespace != expected_namespace:
            raise ValidationError("XLIFF version and core namespace do not match")

        src_lang = root.attrib.get("srcLang")
        trg_lang = root.attrib.get("trgLang")
        if not src_lang or not trg_lang:
            raise ValidationError("MineAI XLIFF interchange requires srcLang and trgLang")
        source_locale = self._from_xliff_locale(src_lang)
        target_locale = self._from_xliff_locale(trg_lang)

        # Core unit IDs are file-local, independently of MineAI entry IDs.
        unit_tag = self._q(namespace, "unit")
        group_tag = self._q(namespace, "group")
        scoped_units = set()
        for file in root.findall(self._q(namespace, "file")):
            unit_ids: set[str] = set()
            containers = [file]
            while containers:
                container = containers.pop()
                containers.extend(container.findall(group_tag))
                for unit in container.findall(unit_tag):
                    core_id = unit.get("id", "")
                    if not core_id or any(c.isspace() for c in core_id) or core_id in unit_ids:
                        raise ValidationError("Missing, invalid or duplicate XLIFF unit id")
                    unit_ids.add(core_id)
                    scoped_units.add(unit)

        entries: list[TranslationEntry] = []
        seen_ids: set[str] = set()
        for unit in root.iter(unit_tag):
            if unit not in scoped_units:
                raise ValidationError("XLIFF unit outside file/group scope")
            segments = unit.findall(self._q(namespace, "segment"))
            if len(segments) != 1:
                raise ValidationError("MineAI XLIFF units must contain exactly one segment")
            segment = segments[0]
            sources = segment.findall(self._q(namespace, "source"))
            targets = segment.findall(self._q(namespace, "target"))
            if len(sources) != 1 or len(targets) > 1:
                raise ValidationError("XLIFF segment must contain one source and at most one target")

            data_values = self._read_original_data(unit, namespace)
            source_text, protected, ph_map = self._read_source(
                sources[0], namespace, data_values
            )
            target_text: str | None = None
            if targets:
                target_text = self._read_target(targets[0], namespace, ph_map)
                self._engine.validate(target_text, protected)

            self._engine.validate(source_text, protected)
            unit_id = unit.attrib.get(self._q(_MINEAI_NS, "entryId")) or unit.attrib.get("id")
            if not unit_id:
                raise ValidationError("XLIFF unit id must not be empty")
            if unit_id in seen_ids:
                raise ValidationError(f"Duplicate XLIFF translation entry id: {unit_id}")
            seen_ids.add(unit_id)

            entries.append(
                TranslationEntry(
                    id=unit_id,
                    source_locale=source_locale,
                    target_locale=target_locale,
                    source=source_text,
                    target=target_text,
                    context=unit.attrib.get(self._q(_MINEAI_NS, "context"), ""),
                    format_name=unit.attrib.get(self._q(_MINEAI_NS, "format"), ""),
                    protected=protected,
                    source_hash=unit.attrib.get(self._q(_MINEAI_NS, "sourceHash"), ""),
                )
            )
        return tuple(entries)

    def _write_transport_text(
        self,
        element: ET.Element,
        text: str,
        protected: tuple[ProtectedFragment, ...],
        namespace: str,
    ) -> None:
        self._engine.validate(text, protected)
        by_placeholder = {
            fragment.placeholder: index
            for index, fragment in enumerate(protected)
        }
        index = 0
        while index < len(text):
            placeholder_match = self._engine.placeholder_re.match(text, index)
            if placeholder_match is not None:
                placeholder = placeholder_match.group(0)
                protected_index = by_placeholder.get(placeholder)
                if protected_index is None:
                    raise ValidationError("Unknown protected placeholder in XLIFF payload")
                ph = ET.SubElement(
                    element,
                    self._q(namespace, "ph"),
                    {
                        "id": f"p{protected_index}",
                        "dataRef": f"d{protected_index}",
                        "canCopy": "no",
                        "canDelete": "no",
                        "canReorder": "firstNo" if protected_index == 0 else "no",
                    },
                )
                index = placeholder_match.end()
                continue

            codepoint = ord(text[index])
            if not self._is_xml_char(codepoint):
                ET.SubElement(
                    element,
                    self._q(namespace, "cp"),
                    {"hex": f"{codepoint:04X}"},
                )
                index += 1
                continue

            start = index
            index += 1
            while index < len(text):
                if self._engine.placeholder_re.match(text, index) is not None:
                    break
                if not self._is_xml_char(ord(text[index])):
                    break
                index += 1
            self._append_text(element, text[start:index])

    def _write_raw_text(self, element: ET.Element, text: str, namespace: str) -> None:
        index = 0
        while index < len(text):
            codepoint = ord(text[index])
            if not self._is_xml_char(codepoint):
                ET.SubElement(
                    element,
                    self._q(namespace, "cp"),
                    {"hex": f"{codepoint:04X}"},
                )
                index += 1
                continue
            start = index
            index += 1
            while index < len(text) and self._is_xml_char(ord(text[index])):
                index += 1
            self._append_text(element, text[start:index])

    def _read_original_data(self, unit: ET.Element, namespace: str) -> dict[str, str]:
        values: dict[str, str] = {}
        original_data = unit.find(self._q(namespace, "originalData"))
        if original_data is None:
            return values
        for data in original_data.findall(self._q(namespace, "data")):
            data_id = data.attrib.get("id")
            if not data_id or data_id in values:
                raise ValidationError("XLIFF originalData ids must be unique and non-empty")
            values[data_id] = self._read_raw_text(data, namespace)
        return values

    def _read_source(
        self,
        element: ET.Element,
        namespace: str,
        data_values: dict[str, str],
    ) -> tuple[str, tuple[ProtectedFragment, ...], dict[str, tuple[str, str]]]:
        chunks: list[str] = [element.text or ""]
        protected: list[ProtectedFragment] = []
        ph_map: dict[str, tuple[str, str]] = {}

        for child in element:
            if child.tag == self._q(namespace, "cp"):
                chunks.append(self._decode_cp(child))
            elif child.tag == self._q(namespace, "ph"):
                ph_id = child.attrib.get("id")
                data_ref = child.attrib.get("dataRef")
                if not ph_id or ph_id in ph_map:
                    raise ValidationError("XLIFF source ph ids must be unique and non-empty")
                if not data_ref or data_ref not in data_values:
                    raise ValidationError("XLIFF protected ph must reference originalData")
                placeholder = f"[#{len(protected)}#]"
                protected.append(ProtectedFragment(placeholder, data_values[data_ref]))
                ph_map[ph_id] = (placeholder, data_ref)
                chunks.append(placeholder)
            else:
                raise ValidationError(f"Unsupported XLIFF inline source element: {child.tag}")
            chunks.append(child.tail or "")

        return "".join(chunks), tuple(protected), ph_map

    def _read_target(
        self,
        element: ET.Element,
        namespace: str,
        ph_map: dict[str, tuple[str, str]],
    ) -> str:
        chunks: list[str] = [element.text or ""]
        for child in element:
            if child.tag == self._q(namespace, "cp"):
                chunks.append(self._decode_cp(child))
            elif child.tag == self._q(namespace, "ph"):
                ph_id = child.attrib.get("id")
                if not ph_id or ph_id not in ph_map:
                    raise ValidationError("XLIFF target contains unknown protected ph id")
                placeholder, expected_data_ref = ph_map[ph_id]
                actual_data_ref = child.attrib.get("dataRef")
                if actual_data_ref is not None and actual_data_ref != expected_data_ref:
                    raise ValidationError("XLIFF target ph changed its originalData reference")
                chunks.append(placeholder)
            else:
                raise ValidationError(f"Unsupported XLIFF inline target element: {child.tag}")
            chunks.append(child.tail or "")
        return "".join(chunks)

    def _read_raw_text(self, element: ET.Element, namespace: str) -> str:
        chunks: list[str] = [element.text or ""]
        for child in element:
            if child.tag != self._q(namespace, "cp"):
                raise ValidationError("XLIFF originalData supports only text and cp elements")
            chunks.append(self._decode_cp(child))
            chunks.append(child.tail or "")
        return "".join(chunks)

    @staticmethod
    def _decode_cp(element: ET.Element) -> str:
        value = element.attrib.get("hex")
        try:
            codepoint = int(value or "", 16)
            char = chr(codepoint)
        except (TypeError, ValueError) as exc:
            raise ValidationError("Invalid XLIFF cp code point") from exc
        if XliffInterchange._is_xml_char(codepoint):
            raise ValidationError("XLIFF cp must represent an XML-invalid character")
        return char

    @staticmethod
    def _append_text(element: ET.Element, value: str) -> None:
        if not value:
            return
        if len(element):
            child = element[-1]
            child.tail = (child.tail or "") + value
        else:
            element.text = (element.text or "") + value

    @staticmethod
    def _is_xml_char(codepoint: int) -> bool:
        return (
            codepoint in (0x09, 0x0A, 0x0D)
            or 0x20 <= codepoint <= 0xD7FF
            or 0xE000 <= codepoint <= 0xFFFD
            or 0x10000 <= codepoint <= 0x10FFFF
        )

    @staticmethod
    def _q(namespace: str, local_name: str) -> str:
        return f"{{{namespace}}}{local_name}"

    @staticmethod
    def _split_tag(tag: str) -> tuple[str, str]:
        if tag.startswith("{") and "}" in tag:
            namespace, local_name = tag[1:].split("}", 1)
            return namespace, local_name
        return "", tag

    @staticmethod
    def _to_xliff_locale(locale: str) -> str:
        parts = locale.replace("_", "-").split("-")
        normalized: list[str] = []
        for index, part in enumerate(parts):
            if index == 0:
                normalized.append(part.lower())
            elif len(part) == 4 and part.isalpha():
                normalized.append(part.title())
            elif (len(part) == 2 and part.isalpha()) or (len(part) == 3 and part.isdigit()):
                normalized.append(part.upper())
            else:
                normalized.append(part)
        return "-".join(normalized)

    @staticmethod
    def _from_xliff_locale(locale: str) -> str:
        return locale.replace("-", "_").lower()
