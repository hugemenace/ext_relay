#
#     ▗ ▐▖  ▂▏  ▃▅ ▄▇▛▀▔
#    ▕█▁█▏▟▘▓▌▗▓▀▁ █▙▅▏
#    ▟█▜▓▕█▕█▘▓▘▝▒▏█▒▃▄▖ ▂           ▁  ▂▂▃▅▆▇▛
#    ▟▌▟▌▕█▓▀ ▜▅▆▛ ▀▀▔▔ ▟▓▏  ▅▅   ▄▇█▓▀▐██▛▀▀▔
#    ▔▏▓▘▕▃   ▁▂▂▄▄ ▃  ▗█▛  ▟█▓ ▕██▀▔  ▓█▂▃▖
#   ▗▆▖  ▓█▏▗▇█▒▛▀▔▐█▙ ▟▓▏ ▟█▜█▂▟█▏    ██▀▀▔
#   ███▏▟██▏▟█▒▂▂  ▓██▌█▛▗▆███▒▛▜█▄▂▂▃▃█▙▄▄▄▄▏
#  ▗██▒▓███▏██▓▛▘ ▕█████▌▐█▀▔▐█▙ ▀▜▓▛▀▔▀▀▀▀▔▔
#  ▟█▘██▛▓█▏█▙▂▂▃▃▕██░██▏▝▘  ▕██
#  █▌ ▝▘ ██▏▜▛▛▀▀▔ ▔▔ ▐█▏
#  ▝▏    ▜█▖
#        ▝█▏
#
# Relay: Non-destructive hard-surface and game asset modeling toolkit
# Copyright (C) 2026 Tristan S. & Ian J. (Huge Menace)
# ~~~


from typing import Any, NamedTuple, cast
from collections.abc import Callable, Sequence
from bpy.types import BevelModifier, Context, Modifier, Object

from ..lib.audits import MeshAudit
from ..lib.mesh_analysis import MeshAnalysis
from ..config import attributes as attribute_config
from ...common.vertex_groups import vertex_group_names
from ...common.attributes import prefixed_float_attributes
from ..core.property_options_list import Options, OptionsList
from ..core.base_modifier_modal_operator import ModifierModalOperator


VERTEX_GROUP_FIELD = "vertex_group"


# A bevel can be limited by a weight attribute or by a vertex group, and each uses a different limit
# method and modifier field. This holds either kind, so both are read and written the same way.
class LimitSource(NamedTuple):
    label: str
    name: str
    limit_method: str
    field: str


class BevelOperator(ModifierModalOperator):
    recall_modifier_type = "BEVEL"
    RECALL_NOUN = "bevel"
    MESH_ANALYSIS = [MeshAnalysis.WIREFRAMES]
    MESH_AUDITS = [MeshAudit.OVERLAPPING_VERTICES, MeshAudit.UNAPPLIED_SCALE]

    BEVEL_AFFECT: str = ""
    WEIGHT_FIELD = ""
    WEIGHT_ATTRIBUTE_DOMAIN: str = ""
    VERTEX_GROUP_LIMIT = False

    # `_write_attribute` sets `limit_method` and the limit's field directly, outside
    # `MODIFIER_FIELDS`, so these fields are added to the snapshot for a cancel to
    # restore. The list is built from the class settings to keep it in step with them.
    def __init_subclass__(cls, **kwargs: Any) -> None:
        super().__init_subclass__(**kwargs)
        fields = ["limit_method", cls.WEIGHT_FIELD]

        if cls.VERTEX_GROUP_LIMIT:
            fields.append(VERTEX_GROUP_FIELD)

        cls.EXTRA_SNAPSHOT_FIELDS = tuple(fields)

    @classmethod
    def _limit_methods(cls) -> set[str]:
        if cls.VERTEX_GROUP_LIMIT:
            return {"ANGLE", "WEIGHT", "VGROUP"}

        return {"ANGLE", "WEIGHT"}

    @classmethod
    def can_be_recalled(cls, modifier: Modifier, properties: dict[str, Any]) -> bool:
        assert isinstance(modifier, BevelModifier)

        return modifier.affect == cls.BEVEL_AFFECT and modifier.limit_method in cls._limit_methods()

    def _on_invoke(self, context: Context) -> None:
        self._load_attribute_options(context.selected_objects or [])
        super()._on_invoke(context)

        if self.recall_mode:
            self._read_attribute(cast(BevelModifier, self.recall_modifier))

    # Every selected object gets the same limit, so only the
    # attributes and vertex groups that all of them have are listed.
    def _load_attribute_options(self, objects: Sequence[Object]) -> None:
        sources = [self._attribute_source(name) for name in self._common_attributes(objects)]

        if self.VERTEX_GROUP_LIMIT:
            sources.extend(self._vertex_group_source(name) for name in self._common_vertex_groups(objects))

        options: Options = {"None": None}
        options.update({source.label: source for source in sources})

        attribute = cast(OptionsList, self.properties_state["attribute"])
        attribute.set_options(options)

    def _attribute_source(self, name: str) -> LimitSource:
        return LimitSource(self._source_label(name, "Attribute"), name, "WEIGHT", self.WEIGHT_FIELD)

    def _vertex_group_source(self, name: str) -> LimitSource:
        return LimitSource(self._source_label(name, "Group"), name, "VGROUP", VERTEX_GROUP_FIELD)

    # An attribute and a vertex group can have the same name, so if
    # the list holds both kinds, each entry is labelled with its kind.
    def _source_label(self, name: str, kind: str) -> str:
        if not self.VERTEX_GROUP_LIMIT:
            return name

        return f"{name} ({kind})"

    # The Create menu predicts the tool if it would list a limit for the selected objects.
    @classmethod
    def has_shared_limit(cls, objects: Sequence[Object]) -> bool:
        if cls._common_attributes(objects):
            return True

        return cls.VERTEX_GROUP_LIMIT and bool(cls._common_vertex_groups(objects))

    @classmethod
    def _common_attributes(cls, objects: Sequence[Object]) -> list[str]:
        domain = cls.WEIGHT_ATTRIBUTE_DOMAIN
        prefix = attribute_config.ATTRIBUTE_PREFIX

        return cls._common_names(objects, lambda obj: prefixed_float_attributes(obj, domain, prefix))

    @classmethod
    def _common_vertex_groups(cls, objects: Sequence[Object]) -> list[str]:
        return cls._common_names(objects, vertex_group_names)

    @staticmethod
    def _common_names(objects: Sequence[Object], names_for: Callable[[Object], list[str]]) -> list[str]:
        if not objects:
            return []

        shared = set.intersection(*(set(names_for(obj)) for obj in objects))

        return [name for name in names_for(objects[0]) if name in shared]

    def _read_attribute(self, modifier: BevelModifier) -> None:
        source = self._modifier_limit_source(modifier)

        if source is None:
            return

        attribute = cast(OptionsList, self.properties_state["attribute"])

        # A recalled bevel may be limited by an attribute or vertex group that Relay did not create, such as one
        # the user renamed or made by hand. That source is added to the options so the bevel keeps its limit.
        if source not in attribute.values:
            attribute.set_options({**attribute.options, source.label: source})

        self.set_resolved_value("attribute", source)

    def _modifier_limit_source(self, modifier: BevelModifier) -> LimitSource | None:
        weight = getattr(modifier, self.WEIGHT_FIELD)

        if modifier.limit_method == "WEIGHT" and weight:
            return self._attribute_source(weight)

        if self.VERTEX_GROUP_LIMIT and modifier.limit_method == "VGROUP" and modifier.vertex_group:
            return self._vertex_group_source(modifier.vertex_group)

        return None

    def _on_property_change(self, context: Context, changed: set[str]) -> None:
        super()._on_property_change(context, changed)

        for modifier in self._live_modifiers():
            self._write_attribute(cast(BevelModifier, modifier))

    def _write_attribute(self, modifier: BevelModifier) -> None:
        source = cast(LimitSource | None, self._get_property_value("attribute"))

        setattr(modifier, self.WEIGHT_FIELD, "")

        if self.VERTEX_GROUP_LIMIT:
            setattr(modifier, VERTEX_GROUP_FIELD, "")

        if source is None:
            modifier.limit_method = "ANGLE"

            return

        # The stubs type the limit method as a literal enum, and the source holds one of its values.
        modifier.limit_method = source.limit_method  # pyright: ignore[reportAttributeAccessIssue]
        setattr(modifier, source.field, source.name)
