from app.core.schema.TableSchema import HeaderColumn as Col, TableHeader

# Chaves do ProdutoModel.to_dict()
PRODUCT_HEADER: TableHeader = {
    "id":             Col(label="ID", type="uuid", hidden=True),
    "codigo":         Col(label="Código"),
    "descricao":      Col(label="Descrição"),
    "unidade_medida": Col(label="Unidade"),
    "lote_minimo":    Col(label="Lote mínimo", type="number"),
    "ativo":          Col(label="Ativo", type="enum"),
    "created_at":     Col(label="Criado em", type="date", hidden=True),
    "updated_at":     Col(label="Atualizado em", type="date", hidden=True),
}

# Componentes da estrutura do produto (GET /product/{id}/structure)
PRODUCT_STRUCTURE_HEADER: TableHeader = {
    "id":                 Col(label="ID", type="uuid", hidden=True),
    "material_codigo":    Col(label="Material"),
    "material_descricao": Col(label="Descrição"),
    "unidade_medida":     Col(label="Unidade"),
    "quantidade":         Col(label="Quantidade", type="number"),
    "perda_percentual":   Col(label="Perda (%)", type="number"),
}
