package com.pharmafind.dto;

/** Location is accepted only as a placeholder until U05; comparison does not resolve it. */
public record ComparacaoRequest(String ordenacao, Object localizacao) {
}
