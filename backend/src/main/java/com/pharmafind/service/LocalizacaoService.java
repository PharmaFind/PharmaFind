package com.pharmafind.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.dto.ComparacaoResponse;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;

import java.io.InputStream;
import java.io.IOException;
import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.Map;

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
                    || !(requisicao.cep().matches("\\d{8}") || requisicao.cep().matches("\\d{5}-\\d{3}"))
                    || requisicao.latitude() != null || requisicao.longitude() != null) {
                throw new MedicamentoService.ParametroInvalidoException(
                        "A localização por CEP exige oito dígitos, com ou sem hífen.");
            }
            String cep = requisicao.cep().replace("-", "");
            Ponto ponto = pontosPorCep.get(cep);
            if (ponto == null) {
                return new Resultado("cep", "nao_mapeado", null, null);
            }
            return new Resultado("cep", "calculavel", ponto.latitude(), ponto.longitude());
        }
        if ("gps".equals(requisicao.origem())) {
            if (requisicao.cep() != null
                    || !distanciaService.coordenadasValidas(requisicao.latitude(), requisicao.longitude())) {
                throw new MedicamentoService.ParametroInvalidoException(
                        "Latitude e longitude devem estar dentro dos limites geográficos.");
            }
            return new Resultado("gps", "calculavel", requisicao.latitude(), requisicao.longitude());
        }
        throw new MedicamentoService.ParametroInvalidoException(
                "A origem da localização deve ser 'cep' ou 'gps'.");
    }

    private Map<String, Ponto> carregarPontos(ObjectMapper objectMapper) {
        try (InputStream entrada = new ClassPathResource("ceps-teste.json").getInputStream()) {
            return interpretarMapa(objectMapper.readTree(entrada), distanciaService);
        } catch (IOException exception) {
            throw new IllegalStateException("Não foi possível carregar o mapa de CEPs de teste.", exception);
        }
    }

    static Map<String, Ponto> interpretarMapa(JsonNode raiz, DistanciaService distanciaService) {
        if (raiz == null || !raiz.isObject() || !raiz.path("ceps").isArray()
                || raiz.path("ceps").isEmpty()) {
            throw new IllegalStateException("O mapa de CEPs deve conter uma lista não vazia.");
        }

        Map<String, Ponto> pontos = new LinkedHashMap<>();
        for (JsonNode node : raiz.path("ceps")) {
            JsonNode cepNode = node.path("cep");
            JsonNode latitudeNode = node.path("latitude");
            JsonNode longitudeNode = node.path("longitude");
            if (!node.isObject() || !cepNode.isTextual() || !cepNode.textValue().matches("\\d{8}")
                    || !latitudeNode.isNumber() || !longitudeNode.isNumber()) {
                throw new IllegalStateException("Cada ponto do mapa deve conter CEP e coordenadas numéricas válidas.");
            }

            BigDecimal latitude = latitudeNode.decimalValue();
            BigDecimal longitude = longitudeNode.decimalValue();
            if (!distanciaService.coordenadasValidas(latitude, longitude)
                    || pontos.containsKey(cepNode.textValue())) {
                throw new IllegalStateException("O mapa contém coordenadas inválidas ou CEP duplicado.");
            }
            pontos.put(cepNode.textValue(), new Ponto(latitude, longitude));
        }
        return Map.copyOf(pontos);
    }

    public record Resultado(String origem, String status,
                            BigDecimal latitude, BigDecimal longitude) {
    }

    record Ponto(BigDecimal latitude, BigDecimal longitude) {
    }
}
