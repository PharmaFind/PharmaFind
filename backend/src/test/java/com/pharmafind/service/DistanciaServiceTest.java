package com.pharmafind.service;

import org.junit.jupiter.api.Test;

import java.math.BigDecimal;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class DistanciaServiceTest {

    private final DistanciaService service = new DistanciaService();

    @Test
    void calculaDistanciaConhecidaComArredondamentoHalfUp() {
        BigDecimal distancia = service.calcular(
                new BigDecimal("-15.9932"), new BigDecimal("-48.0534"),
                new BigDecimal("-15.9893"), new BigDecimal("-48.0425"));

        assertEquals(new BigDecimal("1.24"), distancia);
    }

    @Test
    void calculaPontoIdenticoComoZero() {
        assertEquals(BigDecimal.ZERO.setScale(2),
                service.calcular(new BigDecimal("-15.9932"), new BigDecimal("-48.0534"),
                        new BigDecimal("-15.9932"), new BigDecimal("-48.0534")));
    }

    @Test
    void calculaDistanciaAntipodalECoordenadasExtremasComResultadoLimitado() {
        assertEquals(new BigDecimal("20015.11"),
                service.calcular(BigDecimal.ZERO, BigDecimal.ZERO,
                        BigDecimal.ZERO, new BigDecimal("180")));
        assertEquals(new BigDecimal("20015.11"),
                service.calcular(new BigDecimal("90"), new BigDecimal("180"),
                        new BigDecimal("-90"), new BigDecimal("-180")));
    }

    @Test
    void rejeitaCoordenadasForaDosLimites() {
        assertFalse(service.coordenadasValidas(new BigDecimal("91"), new BigDecimal("0")));
        assertFalse(service.coordenadasValidas(new BigDecimal("0"), new BigDecimal("-181")));
        assertNull(service.calcular(new BigDecimal("91"), new BigDecimal("0"),
                new BigDecimal("0"), new BigDecimal("0")));
    }

    @Test
    void rejeitaCoordenadasParcialmenteAusentes() {
        assertFalse(service.coordenadasValidas(null, new BigDecimal("0")));
        assertFalse(service.coordenadasValidas(new BigDecimal("0"), null));
        assertNull(service.calcular(null, new BigDecimal("0"),
                new BigDecimal("0"), new BigDecimal("0")));
    }

    @Test
    void aceitaLimitesGeograficos() {
        assertTrue(service.coordenadasValidas(new BigDecimal("-90"), new BigDecimal("-180")));
        assertTrue(service.coordenadasValidas(new BigDecimal("90"), new BigDecimal("180")));
    }
}
