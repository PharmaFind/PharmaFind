package com.pharmafind.controller;

import com.pharmafind.dto.HistoricoResponse;
import com.pharmafind.service.HistoricoService;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/api/v1/medicamentos")
@CrossOrigin(origins = {"http://localhost:5501", "http://127.0.0.1:5501"}, methods = RequestMethod.GET)
public class HistoricoController {
    private final HistoricoService service;
    public HistoricoController(HistoricoService service) { this.service = service; }
    @GetMapping("/{id}/historico")
    public HistoricoResponse historico(@PathVariable String id, @RequestParam(required = false) String farmaciaId) {
        return service.consultar(id, farmaciaId);
    }
}
