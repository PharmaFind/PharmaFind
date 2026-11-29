package com.pharmafind.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.pharmafind.dto.BuscaMedicamentosResponse;
import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.dto.ComparacaoResponse;
import com.pharmafind.dto.MedicamentoResponse;
import com.pharmafind.model.Medicamento;
import com.pharmafind.service.ComparacaoService;
import com.pharmafind.service.MedicamentoService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestMethod;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/v1/medicamentos")
@CrossOrigin(
        origins = {"http://localhost:5501", "http://127.0.0.1:5501"},
        methods = {RequestMethod.GET, RequestMethod.POST},
        allowedHeaders = "Content-Type"
)
public class MedicamentoController {

    private final MedicamentoService service;
    private final ComparacaoService comparacaoService;

    public MedicamentoController(MedicamentoService service, ComparacaoService comparacaoService) {
        this.service = service;
        this.comparacaoService = comparacaoService;
    }

    @GetMapping
    public BuscaMedicamentosResponse buscar(@RequestParam(required = false) String termo) {
        MedicamentoService.ResultadoBusca resultado = service.buscar(termo);
        List<MedicamentoResponse> medicamentos = resultado.medicamentos().stream()
                .map(MedicamentoResponse::from)
                .toList();
        return new BuscaMedicamentosResponse(resultado.termo(), medicamentos.size(), medicamentos);
    }

    @GetMapping("/{id}")
    public ResponseEntity<MedicamentoResponse> buscarPorId(@PathVariable String id) {
        return service.buscarPorId(id)
                .map(MedicamentoResponse::from)
                .map(ResponseEntity::ok)
                .orElseThrow(MedicamentoService.MedicamentoNaoEncontradoException::new);
    }

    @PostMapping("/{id}/comparacao")
    public ComparacaoResponse comparar(@PathVariable String id,
                                       @RequestBody(required = false) JsonNode corpo) {
        return comparacaoService.comparar(id, interpretarRequisicao(corpo));
    }

    private ComparacaoRequest interpretarRequisicao(JsonNode corpo) {
        if (corpo == null || corpo.isNull()) return null;
        if (!corpo.isObject()) {
            throw new MedicamentoService.ParametroInvalidoException(
                    "O corpo da comparação deve ser um objeto JSON.");
        }

        JsonNode ordenacaoNode = corpo.get("ordenacao");
        String ordenacao = null;
        if (ordenacaoNode != null && !ordenacaoNode.isNull()) {
            if (!ordenacaoNode.isTextual()) {
                throw new MedicamentoService.ParametroInvalidoException(
                        "A ordenação deve ser um texto.");
            }
            ordenacao = ordenacaoNode.textValue();
        }

        JsonNode localizacaoNode = corpo.get("localizacao");
        if (localizacaoNode == null || localizacaoNode.isNull()) {
            return new ComparacaoRequest(ordenacao, null);
        }
        if (!localizacaoNode.isObject() || localizacaoNode.isEmpty()) {
            throw new MedicamentoService.ParametroInvalidoException(
                    "A localização deve ser um objeto CEP ou GPS não vazio.");
        }

        JsonNode origemNode = localizacaoNode.get("origem");
        if (origemNode == null || !origemNode.isTextual()) {
            throw new MedicamentoService.ParametroInvalidoException(
                    "A origem da localização deve ser 'cep' ou 'gps'.");
        }
        String origem = origemNode.textValue();

        if ("cep".equals(origem)) {
            JsonNode cepNode = localizacaoNode.get("cep");
            if (cepNode == null || !cepNode.isTextual()
                    || localizacaoNode.has("latitude") || localizacaoNode.has("longitude")) {
                throw new MedicamentoService.ParametroInvalidoException(
                        "A localização por CEP exige somente um CEP textual.");
            }
            return new ComparacaoRequest(ordenacao,
                    new ComparacaoRequest.Localizacao(origem, cepNode.textValue(), null, null));
        }

        if ("gps".equals(origem)) {
            JsonNode latitudeNode = localizacaoNode.get("latitude");
            JsonNode longitudeNode = localizacaoNode.get("longitude");
            if (localizacaoNode.has("cep") || latitudeNode == null || !latitudeNode.isNumber()
                    || longitudeNode == null || !longitudeNode.isNumber()
                    || !Double.isFinite(latitudeNode.doubleValue())
                    || !Double.isFinite(longitudeNode.doubleValue())) {
                throw new MedicamentoService.ParametroInvalidoException(
                        "A localização por GPS exige latitude e longitude numéricas.");
            }
            return new ComparacaoRequest(ordenacao,
                    new ComparacaoRequest.Localizacao(origem, null,
                            latitudeNode.decimalValue(), longitudeNode.decimalValue()));
        }

        throw new MedicamentoService.ParametroInvalidoException(
                "A origem da localização deve ser 'cep' ou 'gps'.");
    }
}
