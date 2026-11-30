package com.pharmafind.dto;

import com.pharmafind.model.Medicamento;

public record MedicamentoResponse(
        int id,
        String nome,
        String dosagem,
        String apresentacao,
        String categoria,
        String principioAtivo,
        String descricao,
        String imagemUrl) {
    public MedicamentoResponse(int id, String nome, String dosagem, String apresentacao, String categoria, String principioAtivo, String descricao) {
        this(id, nome, dosagem, apresentacao, categoria, principioAtivo, descricao, null);
    }

    public static MedicamentoResponse from(Medicamento medicamento) {
        return new MedicamentoResponse(medicamento.id(), medicamento.nome(), medicamento.dosagem(),
                medicamento.apresentacao(), medicamento.categoria(), medicamento.principioAtivo(), medicamento.descricao(),
                imagemSegura(medicamento.imagemUrl()));
    }

    public static String imagemSegura(String referencia) {
        return referencia != null && referencia.matches("assets/medicamentos/[a-z0-9-]+\\.(svg|webp|png)")
                ? referencia : null;
    }
}
