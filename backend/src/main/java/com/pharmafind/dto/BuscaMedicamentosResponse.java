package com.pharmafind.dto;

import java.util.List;

public record BuscaMedicamentosResponse(String termo, int quantidade, List<MedicamentoResponse> medicamentos) {
}
