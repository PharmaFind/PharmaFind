package com.pharmafind.service;

import com.pharmafind.model.Oferta;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class MotorComparacaoTest {

    private final MotorComparacao motor = new MotorComparacao();

    @Test
    void ct02IgnoraOfertaIndisponivelNosIndicadores() {
        var resultado = motor.calcular(List.of(
                oferta(3001, 1001, 2001, "8.99", true),
                oferta(3002, 1001, 2002, "10.99", true),
                oferta(3003, 1001, 2003, "7.50", false)));

        assertEquals(3, resultado.totalOfertas());
        assertEquals(2, resultado.totalDisponiveis());
        assertEquals(new BigDecimal("8.99"), resultado.menorPreco());
        assertEquals(new BigDecimal("9.99"), resultado.mediaPreco());
        assertEquals(new BigDecimal("2.00"), resultado.economiaPotencial());
        assertEquals(List.of(2001, 2002), resultado.ofertasDisponiveis().stream().map(Oferta::farmaciaId).toList());
        assertEquals(1, resultado.ofertasIndisponiveis().size());
    }

    @Test
    void ct03ListasDeIdsSeparadosNaoSeMisturam() {
        var id1001 = motor.calcular(List.of(oferta(1, 1001, 2001, "8.00", true)));
        var id1002 = motor.calcular(List.of(oferta(2, 1002, 2002, "99.00", true)));

        assertEquals(new BigDecimal("8.00"), id1001.menorPreco());
        assertEquals(new BigDecimal("8.00"), id1001.mediaPreco());
        assertEquals(new BigDecimal("0.00"), id1001.economiaPotencial());
        assertEquals(1, id1001.totalOfertas());
        assertEquals(new BigDecimal("99.00"), id1002.menorPreco());
    }

    @Test
    void ct04UmaOfertaElegivelTemMediaIgualEEconomiaZero() {
        var resultado = motor.calcular(List.of(oferta(1, 1001, 2001, "12.00", true)));

        assertEquals(new BigDecimal("12.00"), resultado.menorPreco());
        assertEquals(new BigDecimal("12.00"), resultado.mediaPreco());
        assertEquals(new BigDecimal("0.00"), resultado.economiaPotencial());
    }

    @Test
    void ct05SemOfertasRetornaMetricasNulas() {
        var resultado = motor.calcular(List.of());

        assertEquals(0, resultado.totalOfertas());
        assertEquals(0, resultado.totalDisponiveis());
        assertNull(resultado.menorPreco());
        assertNull(resultado.mediaPreco());
        assertNull(resultado.economiaPotencial());
        assertTrue(resultado.ofertasDisponiveis().isEmpty());
        assertTrue(resultado.ofertasIndisponiveis().isEmpty());
    }

    @Test
    void ct06TodasIndisponiveisMantemOfertasEMetricasNulas() {
        var resultado = motor.calcular(List.of(
                oferta(1, 1001, 2001, "8.00", false),
                oferta(2, 1001, 2002, "9.00", false),
                oferta(3, 1001, 2003, "10.00", false)));

        assertEquals(3, resultado.totalOfertas());
        assertEquals(0, resultado.totalDisponiveis());
        assertNull(resultado.menorPreco());
        assertNull(resultado.mediaPreco());
        assertNull(resultado.economiaPotencial());
        assertEquals(3, resultado.ofertasIndisponiveis().size());
        assertTrue(resultado.ofertasDisponiveis().isEmpty());
    }

    @Test
    void ct07DesempataPorFarmaciaMasDestacaTodasNoMenorPreco() {
        var resultado = motor.calcular(List.of(
                oferta(1, 1001, 2003, "8.99", true),
                oferta(2, 1001, 2001, "8.99", true),
                oferta(3, 1001, 2002, "9.99", true)));

        assertEquals(List.of(2001, 2003, 2002), resultado.ofertasDisponiveis().stream()
                .map(Oferta::farmaciaId).toList());
        assertTrue(MotorComparacao.eMenorPreco(resultado.ofertasDisponiveis().get(0), resultado.menorPreco()));
        assertTrue(MotorComparacao.eMenorPreco(resultado.ofertasDisponiveis().get(1), resultado.menorPreco()));
        assertFalse(MotorComparacao.eMenorPreco(resultado.ofertasDisponiveis().get(2), resultado.menorPreco()));
    }

    @Test
    void precoInvalidoNaoParticipaDasMetricas() {
        var resultado = motor.calcular(List.of(
                oferta(1, 1001, 2001, "0.00", true),
                oferta(2, 1001, 2002, "-1.00", true),
                new Oferta(3, 1001, 2003, null, true, null),
                oferta(4, 1001, 2004, "12.00", true)));

        assertEquals(4, resultado.totalDisponiveis());
        assertEquals(new BigDecimal("12.00"), resultado.menorPreco());
        assertEquals(new BigDecimal("12.00"), resultado.mediaPreco());
        assertEquals(new BigDecimal("0.00"), resultado.economiaPotencial());
    }

    @Test
    void mediaArredondaEmpateComHalfUp() {
        var resultado = motor.calcular(List.of(
                oferta(1, 1001, 2001, "1.00", true),
                oferta(2, 1001, 2002, "1.01", true)));

        assertEquals(new BigDecimal("1.01"), resultado.mediaPreco());
    }

    private static Oferta oferta(int id, int medicamentoId, int farmaciaId, String preco, boolean disponivel) {
        return new Oferta(id, medicamentoId, farmaciaId, new BigDecimal(preco), disponivel, null);
    }
}
