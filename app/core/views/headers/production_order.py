from app.core.schema.TableSchema import HeaderColumn as Col, TableHeader

# Chaves do OrdemProducaoModel.to_dict()
PRODUCTION_ORDER_HEADER: TableHeader = {
    "id":                    Col(label="ID", type="uuid", hidden=True),
    "numero":                Col(label="Número"),
    "pedido_numero":         Col(label="Pedido"),
    "produto_codigo":        Col(label="Produto"),
    "sequencia_programacao": Col(label="Sequência", type="number"),
    "prioridade":            Col(label="Prioridade", type="enum"),
    "status":                Col(label="Status", type="enum"),
    "quantidade_planejada":  Col(label="Qtd. planejada", type="number"),
    "quantidade_produzida":  Col(label="Qtd. produzida", type="number"),
    "data_emissao":          Col(label="Emissão", type="date", hidden=True),
    "data_inicio_prevista":  Col(label="Início previsto", type="date"),
    "data_fim_prevista":     Col(label="Fim previsto", type="date"),
    "data_conclusao":        Col(label="Conclusão", type="date", hidden=True),
    "observacao":            Col(label="Observação", hidden=True),
    "created_at":            Col(label="Criado em", type="date", hidden=True),
    "updated_at":            Col(label="Atualizado em", type="date", hidden=True),
}
