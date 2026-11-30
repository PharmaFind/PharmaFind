package com.pharmafind.dto;

import java.math.BigDecimal;

public record ComparacaoRequest(String ordenacao, Localizacao localizacao) {
    public record Localizacao(String origem, String cep, BigDecimal latitude, BigDecimal longitude) {
    }
}
