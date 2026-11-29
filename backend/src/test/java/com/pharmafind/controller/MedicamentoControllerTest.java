package com.pharmafind.controller;

import com.pharmafind.dto.ComparacaoResponse;
import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.dto.MedicamentoResponse;
import com.pharmafind.model.Medicamento;
import com.pharmafind.service.ComparacaoService;
import com.pharmafind.service.MedicamentoService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.WebMvcTest;
import org.springframework.boot.test.mock.mockito.MockBean;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.test.web.servlet.MockMvc;

import java.util.List;
import java.util.Optional;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.options;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@WebMvcTest(MedicamentoController.class)
class MedicamentoControllerTest {

    @Autowired
    private MockMvc mvc;

    @MockBean
    private MedicamentoService service;

    @MockBean
    private ComparacaoService comparacaoService;

    @Test
    void buscaPreservaDosagensDistintasESemOfertas() throws Exception {
        Medicamento dipirona500 = new Medicamento(1001, "Dipirona", "Dipirona sódica",
                "Analgésico", "500 mg", "Apresentação fictícia", "20 comprimidos");
        Medicamento dipirona1g = new Medicamento(1002, "Dipirona", "Dipirona sódica",
                "Analgésico", "1 g", "Apresentação fictícia", "10 comprimidos");
        when(service.buscar("Dipi")).thenReturn(new MedicamentoService.ResultadoBusca(
                "Dipi", List.of(dipirona500, dipirona1g)));

        mvc.perform(get("/api/v1/medicamentos").param("termo", "Dipi"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.termo").value("Dipi"))
                .andExpect(jsonPath("$.quantidade").value(2))
                .andExpect(jsonPath("$.medicamentos[0].id").value(1001))
                .andExpect(jsonPath("$.medicamentos[0].dosagem").value("500 mg"))
                .andExpect(jsonPath("$.medicamentos[1].id").value(1002))
                .andExpect(jsonPath("$.medicamentos[1].dosagem").value("1 g"))
                .andExpect(jsonPath("$.ofertas").doesNotExist());
    }

    @Test
    void buscaSemCorrespondenciasRetornaListaVazia() throws Exception {
        when(service.buscar("xyz-inexistente")).thenReturn(
                new MedicamentoService.ResultadoBusca("xyz-inexistente", List.of()));

        mvc.perform(get("/api/v1/medicamentos").param("termo", "xyz-inexistente"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.quantidade").value(0))
                .andExpect(jsonPath("$.medicamentos").isEmpty());
    }

    @Test
    void rejeitaTermoAusenteVazioEAcimaDoLimite() throws Exception {
        when(service.buscar(null)).thenThrow(new MedicamentoService.ParametroInvalidoException("inválido"));
        when(service.buscar(" ")).thenThrow(new MedicamentoService.ParametroInvalidoException("inválido"));
        when(service.buscar("x".repeat(101)))
                .thenThrow(new MedicamentoService.ParametroInvalidoException("inválido"));

        mvc.perform(get("/api/v1/medicamentos"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.erro.codigo").value("PARAMETRO_INVALIDO"));
        mvc.perform(get("/api/v1/medicamentos").param("termo", " "))
                .andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/medicamentos").param("termo", "x".repeat(101)))
                .andExpect(status().isBadRequest());
    }

    @Test
    void consultaIdExatoERetorna404QuandoNaoExiste() throws Exception {
        Medicamento medicamento = new Medicamento(1001, "Dipirona", "Dipirona sódica",
                "Analgésico", "500 mg", "Apresentação fictícia", "20 comprimidos");
        when(service.buscarPorId("1001")).thenReturn(Optional.of(medicamento));
        when(service.buscarPorId("9999")).thenReturn(Optional.empty());

        mvc.perform(get("/api/v1/medicamentos/1001"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.id").value(1001))
                .andExpect(jsonPath("$.dosagem").value("500 mg"))
                .andExpect(jsonPath("$.ofertas").doesNotExist());
        mvc.perform(get("/api/v1/medicamentos/9999"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.erro.codigo").value("MEDICAMENTO_NAO_ENCONTRADO"));
    }

    @Test
    void rejeitaIdMalformadoOuNaoPositivo() throws Exception {
        when(service.buscarPorId("abc"))
                .thenThrow(new MedicamentoService.ParametroInvalidoException("inválido"));
        when(service.buscarPorId("0"))
                .thenThrow(new MedicamentoService.ParametroInvalidoException("inválido"));

        mvc.perform(get("/api/v1/medicamentos/abc"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.erro.codigo").value("PARAMETRO_INVALIDO"));
        mvc.perform(get("/api/v1/medicamentos/0"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void comparacaoRetornaContratoDePrecoSemLocalizacao() throws Exception {
        var resposta = new ComparacaoResponse(
                MedicamentoResponse.from(new Medicamento(1001, "Dipirona", "Dipirona sódica", "Analgésico",
                        "500 mg", "Apresentação fictícia", "20 comprimidos")),
                new ComparacaoResponse.Localizacao(null, "nao_informada"), "preco", "preco",
                new ComparacaoResponse.Resumo(0, 0, null, null, null), List.of(), List.of(), List.of());
        when(comparacaoService.comparar(eq("1001"), any(ComparacaoRequest.class))).thenReturn(resposta);

        mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/medicamentos/1001/comparacao")
                        .contentType("application/json").content("{}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.medicamento.id").value(1001))
                .andExpect(jsonPath("$.localizacao.status").value("nao_informada"))
                .andExpect(jsonPath("$.resumo.totalOfertas").value(0))
                .andExpect(jsonPath("$.resumo.menorPreco").value(org.hamcrest.Matchers.nullValue()))
                .andExpect(jsonPath("$.ofertasDisponiveis").isEmpty());
    }

    @Test
    void comparacaoPreservaErros400E404DoContrato() throws Exception {
        var post = org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                .post("/api/v1/medicamentos/{id}/comparacao", "1001")
                .contentType("application/json");
        when(comparacaoService.comparar(eq("1001"), any(ComparacaoRequest.class)))
                .thenThrow(new MedicamentoService.ParametroInvalidoException("ordenação inválida"));
        when(comparacaoService.comparar("9999", null))
                .thenThrow(new MedicamentoService.MedicamentoNaoEncontradoException());

        mvc.perform(post.content("{\"ordenacao\":\"outra\"}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.erro.codigo").value("PARAMETRO_INVALIDO"));
        mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .post("/api/v1/medicamentos/9999/comparacao"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.erro.codigo").value("MEDICAMENTO_NAO_ENCONTRADO"));
    }

    @Test
    void rejeitaJsonMalformadoInclusiveConteudoAposObjeto() throws Exception {
        for (String corpo : List.of("{", "[]", "{\"ordenacao\":{}}", "{} {}", "{} lixo")) {
            mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                            .post("/api/v1/medicamentos/1001/comparacao")
                            .contentType("application/json").content(corpo))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.erro.codigo").value("PARAMETRO_INVALIDO"));
        }
    }

    @Test
    void rejeitaTiposEObjetosDeLocalizacaoIncoerentes() throws Exception {
        var post = org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                .post("/api/v1/medicamentos/1001/comparacao")
                .contentType("application/json");
        for (String corpo : List.of(
                "{\"ordenacao\":1}",
                "{\"localizacao\":{}}",
                "{\"localizacao\":\"72429005\"}",
                "{\"localizacao\":{\"origem\":1,\"cep\":\"72429005\"}}",
                "{\"localizacao\":{\"origem\":\"cep\",\"cep\":72429005}}",
                "{\"localizacao\":{\"origem\":\"gps\",\"latitude\":\"-15.9\",\"longitude\":-48}}",
                "{\"localizacao\":{\"origem\":\"gps\",\"latitude\":-15.9}}",
                "{\"localizacao\":{\"origem\":\"gps\",\"cep\":\"72429005\",\"latitude\":0,\"longitude\":0}}",
                "{\"localizacao\":{\"origem\":\"cep\",\"cep\":\"72429005\",\"latitude\":0}}")) {
            mvc.perform(post.content(corpo))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.erro.codigo").value("PARAMETRO_INVALIDO"))
                    .andExpect(jsonPath("$.erro.detalhes").isArray());
        }
        verifyNoInteractions(comparacaoService);
    }

    @Test
    void rejeitaGpsQueExcedeRepresentacaoNumericaSemErroInterno() throws Exception {
        for (String coordenadas : List.of(
                "\"latitude\":1e309,\"longitude\":0",
                "\"latitude\":-1e309,\"longitude\":0",
                "\"latitude\":0,\"longitude\":1e309",
                "\"latitude\":0,\"longitude\":-1e309")) {
            mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                            .post("/api/v1/medicamentos/1001/comparacao")
                            .contentType("application/json")
                            .content("{\"localizacao\":{\"origem\":\"gps\"," + coordenadas + "}}"))
                    .andExpect(status().isBadRequest())
                    .andExpect(jsonPath("$.erro.codigo").value("PARAMETRO_INVALIDO"))
                    .andExpect(jsonPath("$.erro.detalhes").isEmpty());
        }
        verifyNoInteractions(comparacaoService);
    }

    @Test
    void falhasDeDadosEInesperadasNaoExibemDetalhesInternos() throws Exception {
        when(service.buscar("Dipi")).thenThrow(new DataAccessResourceFailureException("senha-secreta"));
        when(service.buscar("outro")).thenThrow(new IllegalStateException("sql-interno"));

        mvc.perform(get("/api/v1/medicamentos").param("termo", "Dipi"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.erro.codigo").value("DADOS_INDISPONIVEIS"))
                .andExpect(jsonPath("$.erro.mensagem").value("Não foi possível consultar os dados agora."));
        mvc.perform(get("/api/v1/medicamentos").param("termo", "outro"))
                .andExpect(status().isInternalServerError())
                .andExpect(jsonPath("$.erro.codigo").value("ERRO_INTERNO"))
                .andExpect(jsonPath("$.erro.mensagem").value("Ocorreu um erro inesperado."));
    }

    @Test
    void corsAceitaSomenteAsOrigensLocaisDoFrontend() throws Exception {
        for (String origem : List.of("http://localhost:5501", "http://127.0.0.1:5501")) {
            mvc.perform(options("/api/v1/medicamentos/1001/comparacao")
                            .header("Origin", origem)
                            .header("Access-Control-Request-Method", "POST")
                            .header("Access-Control-Request-Headers", "content-type"))
                    .andExpect(status().isOk())
                    .andExpect(header().string("Access-Control-Allow-Origin", origem));
        }

        mvc.perform(options("/api/v1/medicamentos/1001/comparacao")
                        .header("Origin", "http://example.com")
                        .header("Access-Control-Request-Method", "POST"))
                .andExpect(status().isForbidden());
    }
}
