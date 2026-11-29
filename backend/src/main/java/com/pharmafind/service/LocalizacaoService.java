package com.pharmafind.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.dto.ComparacaoResponse;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.math.BigDecimal;
import java.util.Map;
import java.util.stream.Collectors;
import java.util.stream.StreamSupport;

@Service
public class LocalizacaoService {

    private final Map<String, Ponto> pontosPorCep;
    private final DistanciaService distanciaService;

    public LocalizacaoService(ObjectMapper objectMapper, DistanciaService distanciaService) {
        this.distanciaService = distanciaService;
        this.pontosPorCep = carregarPontos(objectMapper);
    }

    public Resultado resolver(ComparacaoRequest.Localizacao requisicao) {
        if (requisicao == null) {
            return new Resultado(null, "nao_informada", null, null);
        }
        if ("cep".equals(requisicao.origem())) {
            if (requisicao.cep() == null
                    || !requisicao.cep().replace("-", "").matches("\\d{8}")
                    || !(requisicao.cep().matches("\\d{8}") || requisicao.cep().matches("\\d{5}-\\d{3}"))) {
                throw new MedicamentoService.ParametroInvalidoException(
                        "O CEP deve conter oito dígitos, com ou sem hífen.");
            }
            String cep = requisicao.cep().replace("-", "");
            Ponto ponto = pontosPorCep.get(cep);
            if (ponto == null) {
                return new Resultado("cep", "nao_mapeado", null, null);
            }
            return new Resultado("cep", "calculavel", ponto.latitude(), ponto.longitude());
        }
        if ("gps".equals(requisicao.origem())) {
            if (!distanciaService.coordenadasValidas(requisicao.latitude(), requisicao.longitude())) {
                throw new MedicamentoService.ParametroInvalidoException(
                        "Latitude e longitude devem estar dentro dos limites geográficos.");
            }
            return new Resultado("gps", "calculavel", requisicao.latitude(), requisicao.longitude());
        }
        throw new MedicamentoService.ParametroInvalidoException(
                "A origem da localização deve ser 'cep' ou 'gps'.");
    }

    private Map<String, Ponto> carregarPontos(ObjectMapper objectMapper) {
        try {
            JsonNode raiz = objectMapper.readTree(
                    new ClassPathResource("ceps-teste.json").getInputStream());
            return StreamSupport.stream(raiz.path("ceps").spliterator(), false)
                    .collect(Collectors.toMap(
                            node -> node.path("cep").asText(),
                            node -> new Ponto(
                                    node.path("latitude").decimalValue(),
                                    node.path("longitude").decimalValue())));
        } catch (IOException exception) {
            throw new IllegalStateException("Não foi possível carregar o mapa de CEPs de teste.", exception);
        }
    }

    public record Resultado(String origem, String status,
                            BigDecimal latitude, BigDecimal longitude) {
    }

    private record Ponto(BigDecimal latitude, BigDecimal longitude) {
    }
}
