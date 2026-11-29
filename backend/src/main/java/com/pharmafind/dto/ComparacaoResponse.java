package com.pharmafind.dto;

import java.math.BigDecimal;
import java.time.OffsetDateTime;
import java.util.List;

public record ComparacaoResponse(
        MedicamentoResponse medicamento,
        Localizacao localizacao,
        String ordenacaoSolicitada,
        String ordenacaoAplicada,
        Resumo resumo,
        List<OfertaResponse> ofertasDisponiveis,
        List<OfertaResponse> ofertasIndisponiveis,
        List<String> avisos) {

    public record Localizacao(String origem, String status) {
    }

    public record Resumo(int totalOfertas, int totalDisponiveis,
                         BigDecimal menorPreco, BigDecimal mediaPreco, BigDecimal economiaPotencial) {
    }

    public record FarmaciaResponse(String nome, String endereco, String cep,
                                   String horarioAbertura, String horarioFechamento) {
    }

    public record OfertaResponse(int ofertaId, int farmaciaId, FarmaciaResponse farmacia,
                                 BigDecimal preco, boolean disponivel, OffsetDateTime dataAtualizacao,
                                 BigDecimal distanciaKm, boolean menorPreco) {
    }
}
