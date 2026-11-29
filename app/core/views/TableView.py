import typing

from fastapi.encoders import jsonable_encoder
from starlette.responses import JSONResponse

from app.core.schema.TableSchema import Table, TableHeader
from app.core.views.SuccessView import SuccessView


class TableView(SuccessView):
    table: Table

    def __init__(self, message: str, data: list[dict[str, typing.Any]], header: TableHeader | None = None):
        """
        header: declared columns (see app/core/views/headers/). Without it, the
        columns, labels and types are guessed from the data.
        """
        super().__init__(message)
        if header is None:
            self.table = Table.from_dict_list(data)
        else:
            self.table = Table.from_header(data, header)

    def to_response(self):
        content = self.content.copy()
        content.update(self.table.table_dump())
        return JSONResponse(
            content=jsonable_encoder(content),
            status_code=self.status_code
        )
