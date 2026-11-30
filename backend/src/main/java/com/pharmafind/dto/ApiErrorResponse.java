package com.pharmafind.dto;

import java.util.List;

public record ApiErrorResponse(Erro erro) {
    public record Erro(String codigo, String mensagem, List<Detalhe> detalhes) {
    }

    public record Detalhe(String campo, String motivo) {
    }

    public static ApiErrorResponse of(String codigo, String mensagem) {
        return new ApiErrorResponse(new Erro(codigo, mensagem, List.of()));
    }
}
