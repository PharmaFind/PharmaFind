package com.pharmafind.controller;

import com.pharmafind.dto.BuscaMedicamentosResponse;
import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.dto.ComparacaoResponse;
import com.pharmafind.dto.MedicamentoResponse;
import com.pharmafind.model.Medicamento;
import com.pharmafind.service.ComparacaoService;
import com.pharmafind.service.MedicamentoService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/v1/medicamentos")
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
                                       @RequestBody(required = false) ComparacaoRequest requisicao) {
        return comparacaoService.comparar(id, requisicao);
    }
}
