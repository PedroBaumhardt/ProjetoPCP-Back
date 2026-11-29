import typing

from pydantic import BaseModel, field_serializer, model_validator


def _get_type_name(value: typing.Any) -> str:
    return type(value).__name__


# Column types understood by the frontend tables.
ColumnType = typing.Literal["uuid", "text", "number", "currency", "ratio", "date", "list", "enum"]

class HeaderColumn(BaseModel):
    """Declared settings of one table column (see app/core/views/headers/)."""
    label:  str
    type:   ColumnType = "text"
    hidden: bool = False

# Declared header of a table: { data_key: HeaderColumn }. Its order is the column order.
TableHeader = dict[str, HeaderColumn]

class TableField(BaseModel):
    value:  typing.Any
    type:   str | None = None

    @model_validator(mode="after")
    def _set_type(self) -> "TableField":
        if self.type is None:
            self.type = _get_type_name(self.value)
        return self

    @field_serializer("type")
    def _serialize_type(self, type: str | None) -> str:
        if type is not None: return type
        return _get_type_name(self.value)

class TableColumn(BaseModel):
    name:   str
    label:  str | None = None
    type:   str | None = None
    hidden: bool = False
    values: list[TableField]

    @field_serializer("label")
    def _serialize_label(self, label: str | None) -> str:
        if label is None:
            return self.name.replace("_", " ").title()
        return label

    @field_serializer("type")
    def _serialize_type(self, ctype: str | None) -> str:
        if ctype is not None: return ctype
        for item in self.values:
            if item.value is not None:
                return item.type or _get_type_name(item.value)
        return _get_type_name(self.values[0].value) if self.values else "NoneType"

    @model_validator(mode="after")
    def _validate_values(self) -> "TableColumn":
        # A column with a declared type may be empty (table without rows).
        if len(self.values) == 0 and self.type is None:
            raise ValueError("Table column must have at least one value")

        non_null_types = [v.type for v in self.values if v.value is not None]
        if non_null_types:
            expected_type = non_null_types[0]
            for t in non_null_types:
                if t != expected_type:
                    raise ValueError("All values in a column must have the same type")

        return self

    def append(self, value: typing.Any):
        self.values.append(TableField(value=value))

class Table(BaseModel):
    columns: dict[str, TableColumn]

    @classmethod
    def from_dict_list(cls, data: list[dict[str, typing.Any]]) -> "Table":  # Exameple [{ "name": "John", "age": "18" }, { "name": "David", "age": "19" }]
        temp_columns = {}

        if len(data) == 0: return cls(columns=temp_columns)
        # Inicia coluinas
        for key, value in data[0].items():
            temp_columns[key] = TableColumn(name=key, values=[TableField(value=value)])

        for entry in data[1:]:
            for key, value in entry.items():
                temp_columns[key].append(value)

        return cls(columns=temp_columns)

    @classmethod
    def from_header(cls, data: list[dict[str, typing.Any]], header: TableHeader) -> "Table":
        """
        Build the table from a declared header instead of guessing it from the data.
        Only the header's columns are returned, in its order, even when `data` is empty.
        Keys of `data` not in the header are dropped; keys missing from a row become None.
        """
        columns = {
            key: TableColumn(
                name=key,
                label=column.label,
                type=column.type,
                hidden=column.hidden,
                values=[TableField(value=row.get(key)) for row in data],
            )
            for key, column in header.items()
        }
        return cls(columns=columns)

    def table_dump(self) -> dict:
        dump = self.model_dump()

        tbl = {"headers": {}, "table": {}}

        for key, column in dump["columns"].items():
            tbl["headers"][key] =  {
                "type": column["type"],
                "label": column["label"],
                "hidden": column["hidden"],
            }
            tbl["table"][key] =[ f["value"] for f in column["values"] ]

        return tbl