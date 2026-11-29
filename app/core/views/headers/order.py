from app.core.schema.TableSchema import HeaderColumn as Col, TableHeader

# GET /order/all — keys are PedidoModel.to_dict() keys.
ORDER_HEADER: TableHeader = {
    "id":             Col(label="ID", type="uuid", hidden=True),
    "numero":         Col(label="Número"),
    "cliente_id":     Col(label="Cliente", type="uuid", hidden=True),
    "produto_codigo": Col(label="Produto"),
    "quantidade":     Col(label="Quantidade", type="number"),
    "data_pedido":    Col(label="Data do pedido", type="date"),
    "data_entrega":   Col(label="Data de entrega", type="date"),
    "prioridade":     Col(label="Prioridade", type="enum"),
    "status":         Col(label="Status", type="enum"),
}
