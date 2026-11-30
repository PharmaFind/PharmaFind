package com.pharmafind.dto;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;

public record HistoricoResponse(MedicamentoResponse medicamento, int farmaciaId, String farmaciaNome,
        LocalDate inicio, LocalDate fim, String status, List<Mes> meses, Indicadores indicadores) {
    public record Mes(String mes, boolean parcial, BigDecimal preco, BigDecimal media,
            int quantidadeFarmacias, BigDecimal diferencaMonetaria, BigDecimal diferencaPercentual,
            String classificacao) {}
    public record Variacao(String mesInicial, String mesFinal, BigDecimal precoInicial,
            BigDecimal precoFinal, BigDecimal diferencaMonetaria, BigDecimal diferencaPercentual,
            String classificacao) {}
    public record Minimo(BigDecimal preco, LocalDate data) {}
    public record Indicadores(Variacao ultimoMes, Variacao periodo, Minimo menorPreco, Mes diferencaMedia) {}
}
