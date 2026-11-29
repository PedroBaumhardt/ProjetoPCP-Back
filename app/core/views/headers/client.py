from app.core.schema.TableSchema import HeaderColumn as Col, TableHeader

# Chaves do ClienteModel.to_dict()
CLIENT_HEADER: TableHeader = {
    "id":       Col(label="ID", type="uuid", hidden=True),
    "nome":     Col(label="Nome"),
    "email":    Col(label="E-mail"),
    "telefone": Col(label="Telefone"),
}
