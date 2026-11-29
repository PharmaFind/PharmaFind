package com.pharmafind.service;

import com.pharmafind.model.Oferta;
import org.springframework.stereotype.Component;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.Comparator;
import java.util.List;

/** Pure price rules; this class has no HTTP or persistence dependencies. */
@Component
public class MotorComparacao {

    private static final Comparator<Oferta> ORDEM_PRECO = Comparator
            .comparing((Oferta oferta) -> !precoValido(oferta))
            .thenComparing(Oferta::preco, Comparator.nullsLast(BigDecimal::compareTo))
            .thenComparingInt(Oferta::farmaciaId);

    public Resultado calcular(List<Oferta> ofertas) {
        List<Oferta> disponiveis = ofertas.stream()
                .filter(Oferta::disponivel)
                .sorted(ORDEM_PRECO)
                .toList();
        List<Oferta> indisponiveis = ofertas.stream()
                .filter(oferta -> !oferta.disponivel())
                .sorted(ORDEM_PRECO)
                .toList();
        List<Oferta> elegiveis = disponiveis.stream()
                .filter(MotorComparacao::precoValido)
                .toList();

        if (elegiveis.isEmpty()) {
            return new Resultado(ofertas.size(), disponiveis.size(), null, null, null,
                    disponiveis, indisponiveis);
        }

        BigDecimal menor = elegiveis.getFirst().preco();
        BigDecimal maior = elegiveis.getLast().preco();
        BigDecimal soma = elegiveis.stream().map(Oferta::preco)
                .reduce(BigDecimal.ZERO, BigDecimal::add);
        BigDecimal media = soma.divide(BigDecimal.valueOf(elegiveis.size()), 2, RoundingMode.HALF_UP);
        BigDecimal economia = maior.subtract(menor);
        return new Resultado(ofertas.size(), disponiveis.size(), menor, media, economia,
                disponiveis, indisponiveis);
    }

    public static boolean precoValido(Oferta oferta) {
        return oferta.preco() != null && oferta.preco().compareTo(BigDecimal.ZERO) > 0;
    }

    public static boolean eMenorPreco(Oferta oferta, BigDecimal menorPreco) {
        return oferta.disponivel() && precoValido(oferta) && menorPreco != null
                && oferta.preco().compareTo(menorPreco) == 0;
    }

    public record Resultado(int totalOfertas, int totalDisponiveis,
                            BigDecimal menorPreco, BigDecimal mediaPreco, BigDecimal economiaPotencial,
                            List<Oferta> ofertasDisponiveis, List<Oferta> ofertasIndisponiveis) {
    }
}
