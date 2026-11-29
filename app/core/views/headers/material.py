from app.core.schema.TableSchema import HeaderColumn as Col, TableHeader

# Chaves do MaterialModel.to_dict()
MATERIAL_HEADER: TableHeader = {
    "id":                   Col(label="ID", type="uuid", hidden=True),
    "codigo":               Col(label="Código"),
    "descricao":            Col(label="Descrição"),
    "tipo":                 Col(label="Tipo", type="enum"),
    "unidade_medida":       Col(label="Unidade"),
    "prazo_reposicao_dias": Col(label="Reposição (dias)", type="number"),
    "created_at":           Col(label="Criado em", type="date", hidden=True),
    "updated_at":           Col(label="Atualizado em", type="date", hidden=True),
}
