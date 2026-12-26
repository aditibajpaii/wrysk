from dataclasses import dataclass
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, GetCoreSchemaHandler, GetJsonSchemaHandler
from pydantic.json_schema import JsonSchemaValue
from pydantic_core import CoreSchema, core_schema


class Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, json_schema_serialization_defaults_required=True)


@dataclass(frozen=True, slots=True)
class OneForEach:
    members: type[StrEnum]

    def __get_pydantic_core_schema__(
        self, source: type, handler: GetCoreSchemaHandler
    ) -> CoreSchema:
        return core_schema.no_info_after_validator_function(self._require_all, handler(source))

    def __get_pydantic_json_schema__(
        self, schema: CoreSchema, handler: GetJsonSchemaHandler
    ) -> JsonSchemaValue:
        value = handler(schema)["additionalProperties"]
        names = [member.value for member in self.members]
        return {"type": "object", "properties": dict.fromkeys(names, value), "required": names}

    def _require_all[Value](self, values: dict[StrEnum, Value]) -> dict[StrEnum, Value]:
        missing = set(self.members) - values.keys()
        if missing:
            raise ValueError(f"must have an entry for {', '.join(sorted(missing))}")
        return values
