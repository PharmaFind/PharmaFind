package com.pharmafind.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.pharmafind.dto.ComparacaoRequest;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class LocalizacaoServiceTest {

    private final LocalizacaoService service =
            new LocalizacaoService(new ObjectMapper(), new DistanciaService());

    @Test
    void cepComHifenValidoEmapper() {
        var resultado = service.resolver(
                new ComparacaoRequest.Localizacao("cep", "72429-005", null, null));
        assertEquals("calculavel", resultado.status());
        assertEquals(new BigDecimal("-15.9932"), resultado.latitude());
    }

    @Test
    void cepDeFormatoInvalidoEhRejeitado() {
        assertThrows(MedicamentoService.ParametroInvalidoException.class,
                () -> service.resolver(new ComparacaoRequest.Localizacao("cep", "7242900", null, null)));
        assertThrows(MedicamentoService.ParametroInvalidoException.class,
                () -> service.resolver(new ComparacaoRequest.Localizacao("cep", "abc", null, null)));
    }

    @Test
    void cepValidoNaoMapeadoNaoEhErroDeFormato() {
        var resultado = service.resolver(
                new ComparacaoRequest.Localizacao("cep", "99999-999", null, null));
        assertEquals("nao_mapeado", resultado.status());
    }

    @Test
    void gpsForaDosLimitesEhRejeitado() {
        assertThrows(MedicamentoService.ParametroInvalidoException.class,
                () -> service.resolver(new ComparacaoRequest.Localizacao(
                        "gps", null, new BigDecimal("91"), new BigDecimal("0"))));
    }

    @Test
    void gpsParcialEhRejeitado() {
        assertThrows(MedicamentoService.ParametroInvalidoException.class,
                () -> service.resolver(new ComparacaoRequest.Localizacao(
                        "gps", null, new BigDecimal("-15"), null)));
    }
}
