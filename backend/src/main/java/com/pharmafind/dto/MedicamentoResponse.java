package com.pharmafind.dto;

import com.pharmafind.model.Medicamento;

public record MedicamentoResponse(
        int id,
        String nome,
        String dosagem,
        String apresentacao,
        String categoria,
        String principioAtivo,
        String descricao) {

    public static MedicamentoResponse from(Medicamento medicamento) {
        return new MedicamentoResponse(medicamento.id(), medicamento.nome(), medicamento.dosagem(),
                medicamento.apresentacao(), medicamento.categoria(), medicamento.principioAtivo(), medicamento.descricao());
    }
}
