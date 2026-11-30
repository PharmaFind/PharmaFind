package com.pharmafind.controller;

import com.pharmafind.service.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.test.web.servlet.MockMvc;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@WebMvcTest(HistoricoController.class)
class HistoricoControllerTest {
    @Autowired MockMvc mvc;
    @MockBean HistoricoService service;
    @Test void validaEnvelopeDeErros() throws Exception {
        when(service.consultar("1",null)).thenThrow(new MedicamentoService.ParametroInvalidoException("Os IDs devem ser inteiros positivos."));
        mvc.perform(get("/api/v1/medicamentos/1/historico")).andExpect(status().isBadRequest()).andExpect(jsonPath("$.erro.codigo").value("PARAMETRO_INVALIDO"));
    }
    @Test void ofertaAusente() throws Exception {
        when(service.consultar("1","2")).thenThrow(new HistoricoService.NaoEncontradoException("OFERTA_NAO_ENCONTRADA","Oferta não encontrada."));
        mvc.perform(get("/api/v1/medicamentos/1/historico?farmaciaId=2")).andExpect(status().isNotFound());
    }
    @Test void bancoIndisponivelNaoVazaDetalhes() throws Exception {
        when(service.consultar("1","2")).thenThrow(new DataAccessResourceFailureException("segredo SQL"));
        mvc.perform(get("/api/v1/medicamentos/1/historico?farmaciaId=2")).andExpect(status().isServiceUnavailable()).andExpect(content().string(org.hamcrest.Matchers.not(org.hamcrest.Matchers.containsString("segredo"))));
    }
    @Test void conexaoIndisponivelAoAbrirTransacaoRetorna503() throws Exception {
        when(service.consultar("1","2")).thenThrow(new org.springframework.transaction.CannotCreateTransactionException("segredo JDBC"));
        mvc.perform(get("/api/v1/medicamentos/1/historico?farmaciaId=2")).andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.erro.codigo").value("DADOS_INDISPONIVEIS"));
    }
}
